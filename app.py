"""パイソンおばちゃん — 小学生向け Python 学習チューター(Streamlit アプリ)。

フェーズ2: 最小のチャット(パイソンおばちゃんと会話できる)。
"""

import logging

import streamlit as st

from tutor.gemini_client import make_client, stream_reply
from tutor.prompts import BOT_NAME, build_system_prompt
from tutor.settings import SettingsError, load_settings

APP_ICON = "👵"
USER_ICON = "🧒"
ERROR_REPLY = "ごめんやで、おばちゃん今ちょっと調子わるいみたいや…。少し待ってから、もう一回送ってみてな。"

logger = logging.getLogger(__name__)

st.set_page_config(page_title=BOT_NAME, page_icon=APP_ICON, layout="centered")


_MD_SPECIAL = set("\\`*_{}[]()#+-.!|<>~")


def as_plain_text(text: str) -> str:
    """生徒の入力をマークダウンとして解釈させずに、そのまま表示できる形にする。

    例: `1*1, 1*2` の `*` が斜体の記号として消えるのを防ぐ。改行もそのまま残す。
    """
    escaped = "".join("\\" + c if c in _MD_SPECIAL else c for c in text)
    return escaped.replace("\n", "  \n")


def show_message(role: str, content: str) -> None:
    with st.chat_message(role, avatar=APP_ICON if role == "assistant" else USER_ICON):
        # bot の返事はマークダウン(コードブロック等)を使うのでそのまま、生徒の入力は文字どおり表示する
        st.markdown(content if role == "assistant" else as_plain_text(content))


@st.cache_resource
def get_client(api_key: str):
    return make_client(api_key)


# ---- 設定の読み込み(APIキーが無ければここで止める) ----
try:
    settings = load_settings()
except SettingsError as e:
    st.error(str(e))
    st.stop()

client = get_client(settings.gemini_api_key)
system_prompt = build_system_prompt()

if "messages" not in st.session_state:
    st.session_state.messages = []

# ---- サイドバー ----
with st.sidebar:
    st.header(f"{APP_ICON} {BOT_NAME}")
    if st.button("🔄 さいしょからやりなおす", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

# ---- メイン画面 ----
st.title(f"{APP_ICON} {BOT_NAME}")
st.caption("Python でこまったら、おばちゃんに聞いてや〜!")

for m in st.session_state.messages:
    show_message(m["role"], m["content"])

if question := st.chat_input("しつもんを書いてね(例:エラーが出て動かへん)"):
    st.session_state.messages.append({"role": "user", "content": question})
    show_message("user", question)

    with st.chat_message("assistant", avatar=APP_ICON):
        try:
            reply = st.write_stream(
                stream_reply(client, settings.gemini_model, system_prompt, st.session_state.messages)
            )
        except Exception:
            logger.exception("Gemini API の呼び出しに失敗しました")
            reply = ERROR_REPLY
            st.markdown(reply)

    # 失敗したときは履歴に残さない(次の送信で同じ質問をやり直せるように)
    if reply == ERROR_REPLY:
        st.session_state.messages.pop()
    else:
        st.session_state.messages.append({"role": "assistant", "content": reply})
