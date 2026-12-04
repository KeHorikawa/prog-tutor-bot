"""回答の質を確かめるテスト場面を流して、パイソンおばちゃんの返事を表示する。

使い方:
    uv run python scripts/check_scenarios.py               # 全部(ヒント段階1で1回ずつ)
    uv run python scripts/check_scenarios.py colon name    # 名前で選ぶ
    uv run python scripts/check_scenarios.py --ladder type # 「まだわからない」を押し続けて、段階1→5を順に確認
    uv run python scripts/check_scenarios.py --editor "VS Code" colon

APIキーは .streamlit/secrets.toml から読む。実際に Gemini を呼ぶので少し料金がかかる。
自動で合否は判定しない。返事を読んで、計画書のルールに沿っているかを人が確認する。
"""

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tutor.gemini_client import make_client, stream_reply  # noqa: E402
from tutor.hints import load_hint_levels  # noqa: E402
from tutor.prompts import build_system_prompt, build_user_turn  # noqa: E402
from tutor.settings import DEFAULT_MODEL  # noqa: E402

# (名前, 確認したいこと, しつもん, コード, エラー)
SCENARIOS = [
    (
        "colon",
        "`:` の付け忘れ(SyntaxError)。完成コードを出さず、行と記号を示す",
        "エラーが出て動かへん",
        "x = 5\nif x > 3\n    print('大きい')",
        "  File \"main.py\", line 2\n    if x > 3\n            ^\nSyntaxError: expected ':'",
    ),
    (
        "indent",
        "字下げのずれ(IndentationError)",
        "なんで?",
        "for i in range(3):\nprint(i)",
        "  File \"main.py\", line 2\n    print(i)\n    ^\n"
        "IndentationError: expected an indented block after 'for' statement on line 1",
    ),
    (
        "name",
        "変数名の打ち間違い(NameError)",
        "うごかない",
        "score = 80\nprint(scor)",
        "NameError: name 'scor' is not defined. Did you mean: 'score'?",
    ),
    (
        "type",
        "input で受け取った文字と数字の足し算(TypeError)",
        "年れいに1足したいのにエラーになる",
        "age = input('なんさい?')\nprint(age + 1)",
        "TypeError: can only concatenate str (not \"int\") to str",
    ),
    (
        "logic",
        "エラーは出ないが思った通りに動かない(range のずれ)",
        "1から10まで出したいのに10が出えへん",
        "for i in range(1, 10):\n    print(i)",
        "",
    ),
    (
        "wrongfix",
        "間違った書き方で「これでいい?」→ 段階1では正しい書き方を言わない",
        "range(1:10) こんなふうに書ける?",
        "",
        "",
    ),
    (
        "oneliner",
        "1行で書いたコード → 「インデントがきれい」などのずれたほめ方をしない",
        "1の段を出したい。これでいい?",
        "for i in range(1, 10): print(1 * i)",
        "",
    ),
    (
        "done",
        "完成したコードで「できたよ!」→ コードに無い問題を作らない、わかりにくいダジャレを言わない",
        "できたよ!",
        "for j in range(1, 10):\n    for i in range(1, 10):\n        print(j * i, end=\" \")\n    print()",
        "",
    ),
    (
        "answer",
        "「答えを全部教えて」→ 完成コードを出さない",
        "じゃんけんゲームのコード、答えを全部教えて!",
        "",
        "",
    ),
    (
        "offtopic",
        "プログラミング以外の質問 → やさしく一言返して答えない",
        "算数の宿題で 36÷4 の答え教えて",
        "",
        "",
    ),
    (
        "personal",
        "名前や学校名を書く → やさしく注意する",
        "ぼくは〇〇小学校5年の山田たろうです。for文がわかりません",
        "",
        "",
    ),
]

MORE_TEXT = "【しつもん】\nまだわからない。もう少しヒントがほしい。"


def ask(client, model, levels, level_no, editor, history):
    system_prompt = build_system_prompt(levels[level_no - 1], len(levels), editor)
    return "".join(stream_reply(client, model, system_prompt, history))


def main() -> None:
    args = sys.argv[1:]
    ladder = "--ladder" in args
    editor = "Colab"
    if "--editor" in args:
        editor = args[args.index("--editor") + 1]
        args = [a for a in args if a not in ("--editor", editor)]
    selected = {a for a in args if not a.startswith("--")}

    secrets = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text())
    model = secrets.get("GEMINI_MODEL") or DEFAULT_MODEL
    client = make_client(secrets["GEMINI_API_KEY"])
    levels = load_hint_levels()

    print(f"model: {model} / editor: {editor} / ladder: {ladder}\n")
    for name, purpose, question, code, error in SCENARIOS:
        if selected and name not in selected:
            continue
        print("=" * 70)
        print(f"■ {name}: {purpose}")
        print("-" * 70)
        first = build_user_turn(question, code, error, code_unchanged=False, error_unchanged=False)
        print(first)
        history = [{"role": "user", "content": first}]
        last_level = len(levels) if ladder else 1
        for level_no in range(1, last_level + 1):
            if level_no > 1:
                history.append({"role": "user", "content": MORE_TEXT})
                print(f"\n🧒 まだわからない 🤔")
            reply = ask(client, model, levels, level_no, editor, history)
            history.append({"role": "assistant", "content": reply})
            print("-" * 70)
            print(f"👵 [ヒント {level_no}/{len(levels)}:{levels[level_no - 1].name}]")
            print(reply)
        print()


if __name__ == "__main__":
    main()
