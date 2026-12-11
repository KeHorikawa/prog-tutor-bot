"""パイソンおばちゃん — 小学生向け Python 学習チューター(Streamlit アプリ)。

- 入口: 先生用・生徒用のパスワード → ニックネーム(フェーズ4)
- コード欄(行番号付き表示)・エラー欄、Colab / VS Code の選択(フェーズ3)
- 5段階ヒント(tutor/hint_levels.toml)と「わかった! / まだわからない / べつの質問」ボタン(フェーズ3)
- 文字数と回数の制限(tutor/app_config.toml)、Cloud / ローカルの判定(フェーズ4)
- ローカルでは会話ログを logs/YYYY-MM-DD.jsonl に保存(フェーズ5)
"""

import logging
import random
import time
import uuid
from datetime import datetime
from zoneinfo import ZoneInfo

import streamlit as st

from tutor.gemini_client import make_client, stream_reply
from tutor.hints import load_hint_levels
from tutor.logger import ConversationLogger
from tutor.auth import ROLE_LABELS, TEACHER, check_password, validate_nickname
from tutor.display import as_plain_text, fix_bold
from tutor.env_detect import CLOUD, LOCAL
from tutor.prompts import BOT_NAME, EDITOR_GUIDES, WAKATTA_REPLIES, build_system_prompt, build_user_turn
from tutor.settings import SettingsError, load_settings

APP_ICON = "👵"
USER_ICON = "🧒"
TEACHER_ICON = "👩‍🏫"
ERROR_REPLY = "ごめんやで、おばちゃん今ちょっと調子わるいみたいや…。少し待ってから、もう一回送ってみてな。"
MORE_LABEL = "まだわからない 🤔"
WAKATTA_LABEL = "わかった! 😊"
NEW_TOPIC_LABEL = "🆕 べつの質問"
NEW_TOPIC_REPLY = "ほな、次いこか!新しい質問、なんでも書いてや〜。コードやエラーも、あたらしいのを貼ってな。"
JST = ZoneInfo("Asia/Tokyo")

logger = logging.getLogger(__name__)

st.set_page_config(page_title=BOT_NAME, page_icon=APP_ICON, layout="centered")

# コード欄・エラー欄を等幅フォントにする
st.html(
    """
    <style>
    .st-key-code_input textarea, .st-key-error_input textarea {
        font-family: "Source Code Pro", ui-monospace, Menlo, Consolas, monospace;
    }
    </style>
    """
)


# ---------------------------------------------------------------------------
# 表示まわりの小さな関数
# ---------------------------------------------------------------------------
@st.cache_resource
def get_client(api_key: str):
    return make_client(api_key)


@st.cache_data
def get_hint_levels():
    return load_hint_levels()


def today() -> str:
    return datetime.now(JST).date().isoformat()


# ---------------------------------------------------------------------------
# 設定の読み込み(APIキーが無ければここで止める)
# ---------------------------------------------------------------------------
try:
    settings = load_settings()
except SettingsError as e:
    st.error(str(e))
    st.stop()

client = get_client(settings.gemini_api_key)
convo_log = ConversationLogger(settings.log_dir, enabled=settings.mode == LOCAL)
LOCAL_LOG_NOTICE = "💾 この会話は、先生があとで見られるように記録されるよ。"
levels = get_hint_levels()
TOTAL_LEVELS = len(levels)

# ---------------------------------------------------------------------------
# 状態の初期化
# ---------------------------------------------------------------------------
# messages の1件: {"role": "user"|"assistant", "content": 画面に出す文, "api": bot に送る文,
#                  "kind": "question"|"more"|"wakatta"|"new_topic"|"hint"|"praise"|"notice",
#                  "level": ヒントの段階(hint のみ), "turn_id": ログ用のID(hint のみ),
#                  "question"/"code"/"error": 子どもが入れたそのままの文(question / more のみ。ログ用)}
defaults = {
    "messages": [],
    "hint_level": 1,
    "pending": False,  # True のとき、次の描画で bot の返事を作る
    "celebrate": False,
    "last_sent_code": "",
    "last_sent_error": "",
    "wakatta_date": today(),
    "wakatta_count": 0,
    "editor": "Colab",
    "code_input": "",
    "error_input": "",
    "clear_error": False,
    "role": None,  # "teacher" / "student"(パスワードで決まる)
    "nickname": None,
    "session_id": None,  # 入口から「おわる」まで(ログ用)
    "conversation_id": None,  # 「やりなおす」まで(ログ用)
}
for key, value in defaults.items():
    st.session_state.setdefault(key, value)

# ---------------------------------------------------------------------------
# 入口: パスワード → ニックネーム(済むまで、ここから先は表示しない)
# ---------------------------------------------------------------------------
if st.session_state.role is None or st.session_state.nickname is None:
    st.title(f"{APP_ICON} {BOT_NAME}")
    st.caption("Python でこまったら、おばちゃんに聞いてや〜!")

    if st.session_state.role is None:
        with st.form("login_form"):
            entered = st.text_input("あいことば(パスワード)を入れてね", type="password")
            submitted = st.form_submit_button("はいる", type="primary")
        if submitted:
            role = check_password(entered, settings.teacher_password, settings.student_password)
            if role:
                st.session_state.role = role
                st.rerun()
            time.sleep(1)  # 何度も試されにくくする
            st.error("あいことばがちがうみたいやで。先生に確認してな。")
    else:
        st.write(f"{ROLE_LABELS[st.session_state.role]} として入ったで。")
        with st.form("nickname_form"):
            raw = st.text_input(
                f"ニックネームを入れてね({settings.limits.nickname_chars} 文字まで)",
                max_chars=settings.limits.nickname_chars,
                placeholder="例:パイソンくん、ねこずき",
            )
            st.caption("⚠️ 本名(ほんとうの名前)は書かないでね。")
            if settings.mode == LOCAL:
                st.caption(LOCAL_LOG_NOTICE)
            submitted = st.form_submit_button("はじめる", type="primary")
        if submitted:
            nickname, problem = validate_nickname(raw, settings.limits.nickname_chars)
            if problem:
                st.error(problem)
            else:
                st.session_state.nickname = nickname
                st.session_state.session_id = uuid.uuid4().hex
                st.session_state.conversation_id = uuid.uuid4().hex
                st.rerun()
    st.stop()

# エラー欄は送ったら消す(コード欄は直しながら使うので残す)
if st.session_state.clear_error:
    st.session_state.error_input = ""
    st.session_state.clear_error = False

# 日付が変わったら「わかった!」の回数を0に戻す
if st.session_state.wakatta_date != today():
    st.session_state.wakatta_date = today()
    st.session_state.wakatta_count = 0


# ---------------------------------------------------------------------------
# ボタンの動作(コールバック)
# ---------------------------------------------------------------------------
def turns_used() -> int:
    """この会話で bot に送った回数(質問と「まだわからない」)。"""
    return sum(1 for m in st.session_state.messages if m.get("kind") in ("question", "more"))


def out_of_turns() -> bool:
    return turns_used() >= settings.limits.turns_per_conversation


def log_common() -> dict:
    """どのログの行にも入れる項目。"""
    ss = st.session_state
    return {
        "session_id": ss.session_id,
        "conversation_id": ss.conversation_id,
        "nickname": ss.nickname,
        "role": ss.role,
    }


def log_feedback(feedback: str) -> None:
    """いちばん新しいヒント(ボタンが付いている返事)への評価を記録する。"""
    last = next((m for m in reversed(st.session_state.messages) if m.get("kind") == "hint"), None)
    convo_log.feedback(
        log_common(),
        turn_id=last.get("turn_id") if last else None,
        feedback=feedback,
        hint_level=last["level"] if last else st.session_state.hint_level,
    )


def on_more() -> None:
    """まだわからない → 次の段階のヒントをもらう。"""
    if out_of_turns():
        return
    log_feedback("mada")
    st.session_state.hint_level = min(st.session_state.hint_level + 1, TOTAL_LEVELS)
    st.session_state.messages.append(
        {
            "role": "user",
            "content": MORE_LABEL,
            "api": "【しつもん】\nまだわからない。もう少しヒントがほしい。",
            "kind": "more",
            "question": MORE_LABEL,
            "code": "",
            "error": "",
        }
    )
    st.session_state.pending = True


def on_wakatta() -> None:
    """わかった → お祝いして、ヒントの段階を1に戻す。"""
    log_feedback("wakatta")
    st.session_state.messages.append(
        {"role": "user", "content": WAKATTA_LABEL, "api": "【しつもん】\nわかった!", "kind": "wakatta"}
    )
    reply = random.choice(WAKATTA_REPLIES)
    st.session_state.messages.append({"role": "assistant", "content": reply, "api": reply, "kind": "praise"})
    st.session_state.wakatta_count += 1
    st.session_state.hint_level = 1
    st.session_state.celebrate = True


def on_new_topic() -> None:
    """べつの質問 → 会話は残したまま、ヒントの段階だけ1に戻す。"""
    log_feedback("new_topic")
    st.session_state.messages.append(
        {
            "role": "user",
            "content": NEW_TOPIC_LABEL,
            "api": "【しつもん】\n(ここから別の質問にうつります。前の問題とは分けて考えてください)",
            "kind": "new_topic",
        }
    )
    st.session_state.messages.append(
        {"role": "assistant", "content": NEW_TOPIC_REPLY, "api": NEW_TOPIC_REPLY, "kind": "notice"}
    )
    st.session_state.hint_level = 1


def on_reset() -> None:
    """さいしょからやりなおす(きょうの「わかった!」の回数は残す)。"""
    st.session_state.messages = []
    st.session_state.hint_level = 1
    st.session_state.pending = False
    st.session_state.last_sent_code = ""
    st.session_state.last_sent_error = ""
    st.session_state.code_input = ""
    st.session_state.error_input = ""
    st.session_state.conversation_id = uuid.uuid4().hex


def on_logout() -> None:
    """おわる → 入口にもどる(会話もニックネームも消す)。"""
    for key in list(st.session_state.keys()):
        del st.session_state[key]


# ---------------------------------------------------------------------------
# サイドバー
# ---------------------------------------------------------------------------
limits = settings.limits
is_teacher = st.session_state.role == TEACHER
user_icon = TEACHER_ICON if is_teacher else USER_ICON

with st.sidebar:
    st.header(f"{APP_ICON} {BOT_NAME}")
    st.write(f"{ROLE_LABELS[st.session_state.role]}:**{st.session_state.nickname}**")
    st.radio("どこでプログラムを書いてる?", list(EDITOR_GUIDES), key="editor", horizontal=True)
    st.metric("きょうの「わかった!」", f"🌟 {st.session_state.wakatta_count} かい")
    st.caption(f"この会話で聞ける回数:のこり {max(0, limits.turns_per_conversation - turns_used())} かい")
    st.button("🔄 さいしょからやりなおす", on_click=on_reset, use_container_width=True)
    st.divider()
    if settings.mode == CLOUD:
        st.caption("☁️ この環境では、会話の記録は保存されません。")
    else:
        st.caption(LOCAL_LOG_NOTICE)
    st.caption("⚠️ 名前や学校など、自分のことは書かないでね。")
    if is_teacher:
        st.caption(f"先生用の情報:モード `{settings.mode}` / モデル `{settings.gemini_model}`")
    st.button("👋 おわる", on_click=on_logout, use_container_width=True)

# ---------------------------------------------------------------------------
# メイン画面
# ---------------------------------------------------------------------------
st.title(f"{APP_ICON} {BOT_NAME}")
st.caption("Python でこまったら、おばちゃんに聞いてや〜!")

if st.session_state.celebrate:
    st.balloons()
    st.session_state.celebrate = False

messages = st.session_state.messages
for i, m in enumerate(messages):
    is_bot = m["role"] == "assistant"
    with st.chat_message(m["role"], avatar=APP_ICON if is_bot else user_icon):
        st.markdown(fix_bold(m["content"]) if is_bot else as_plain_text(m["content"]))

        # いちばん新しいヒントの下にだけ、いまの段階とボタンを出す
        is_latest_hint = i == len(messages) - 1 and m.get("kind") == "hint" and not st.session_state.pending
        if is_latest_hint:
            lv = levels[m["level"] - 1]
            at_max = lv.number >= TOTAL_LEVELS
            if at_max:
                st.caption(f"💡 いまのヒント {lv.number}/{TOTAL_LEVELS}:{lv.name} — ヒントはここまでや。むずかしかったら、先生を呼んでみてな!🙋")
            else:
                st.caption(f"💡 いまのヒント {lv.number}/{TOTAL_LEVELS}:{lv.name} — 「まだわからない」で次のヒントが出るで")
            col1, col2, col3 = st.columns(3)
            col1.button(WAKATTA_LABEL, on_click=on_wakatta, use_container_width=True, type="primary", key=f"wakatta_{i}")
            col2.button(
                MORE_LABEL, on_click=on_more, use_container_width=True, disabled=at_max or out_of_turns(), key=f"more_{i}"
            )
            col3.button(NEW_TOPIC_LABEL, on_click=on_new_topic, use_container_width=True, key=f"new_{i}")

# ---- bot の返事を作る ----
if st.session_state.pending:
    level = levels[st.session_state.hint_level - 1]
    system_prompt = build_system_prompt(level, TOTAL_LEVELS, st.session_state.editor)
    history = [{"role": m["role"], "content": m["api"]} for m in messages]
    sent = messages[-1]  # いま送った子どもの入力(question / more)
    started = time.monotonic()
    with st.chat_message("assistant", avatar=APP_ICON):
        try:
            placeholder = st.empty()
            reply = ""
            for chunk in stream_reply(client, settings.gemini_model, system_prompt, history):
                reply += chunk
                placeholder.markdown(fix_bold(reply))
        except Exception as e:
            logger.exception("Gemini API の呼び出しに失敗しました")
            convo_log.api_error(log_common(), kind=sent.get("kind", ""), error_type=type(e).__name__, hint_level=level.number)
            reply = None
            st.markdown(ERROR_REPLY)

    st.session_state.pending = False
    if reply:
        turn_id = uuid.uuid4().hex
        convo_log.turn(
            log_common(),
            turn_id=turn_id,
            kind=sent.get("kind", ""),
            question=sent.get("question", ""),
            code=sent.get("code", ""),
            error=sent.get("error", ""),
            editor=st.session_state.editor,
            hint_level=level.number,
            reply=reply,
            model=settings.gemini_model,
            latency_ms=int((time.monotonic() - started) * 1000),
        )
        messages.append(
            {"role": "assistant", "content": reply, "api": reply, "kind": "hint", "level": level.number, "turn_id": turn_id}
        )
        st.rerun()  # ボタン付きで表示し直す
    else:
        # 失敗した送信は取り消して、もう一度送れるようにする
        failed = messages.pop()
        if failed.get("kind") == "more":
            st.session_state.hint_level = max(1, st.session_state.hint_level - 1)
        # bot にコード・エラーが届いていないので、次の送信では省略せずに送る
        st.session_state.last_sent_code = ""
        st.session_state.last_sent_error = ""

# ---- コード欄・エラー欄(チャットの入力欄のすぐ上) ----
with st.expander("📝 コードを貼る(ひらく ▼)"):
    st.text_area(
        "Colab や VS Code に書いたコードを、コピーして貼りつけてね",
        key="code_input",
        height=180,
        max_chars=limits.code_chars,
        placeholder="例:\nfor i in range(3):\n    print(i)",
    )
    if st.session_state.code_input.strip():
        st.caption("おばちゃんには、こんなふうに見えてるで(左の数字が行番号)")
        st.code(st.session_state.code_input.rstrip(), language="python", line_numbers=True)

with st.expander("⚠️ エラーを貼る(ひらく ▼)"):
    where = "セルのすぐ下" if st.session_state.editor == "Colab" else "下のターミナル"
    st.text_area(
        f"{where}に出た赤い文字(エラー)を、コピーして貼りつけてね",
        key="error_input",
        height=120,
        max_chars=limits.error_chars,
        placeholder="例:\nNameError: name 'scor' is not defined",
    )
    st.caption("エラーは、送ったら消えるで。コードを直してまたエラーが出たら、新しいエラーを貼ってな。")

# ---- チャットの入力欄 ----
if out_of_turns():
    st.info(
        f"ちょっと休憩しよか〜☕ この会話では {limits.turns_per_conversation} 回聞いたで。"
        "続けるときは、左の「🔄 さいしょからやりなおす」を押してな。"
    )

question = st.chat_input(
    "しつもんを書いてね(例:エラーが出て動かへん)",
    max_chars=limits.question_chars,
    disabled=out_of_turns(),
)
if question and not out_of_turns():
    # 画面の文字数制限をすり抜けた入力に備えて、ここでも切りつめる
    question = question[: limits.question_chars]
    code = st.session_state.code_input[: limits.code_chars]
    error = st.session_state.error_input[: limits.error_chars]
    api_text = build_user_turn(
        question,
        code,
        error,
        code_unchanged=bool(code.strip()) and code == st.session_state.last_sent_code,
        error_unchanged=bool(error.strip()) and error == st.session_state.last_sent_error,
    )
    st.session_state.last_sent_code = code
    st.session_state.last_sent_error = error
    st.session_state.clear_error = True
    messages.append(
        {"role": "user", "content": question, "api": api_text, "kind": "question",
         "question": question, "code": code, "error": error}
    )
    st.session_state.pending = True
    st.rerun()
