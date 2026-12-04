"""回答の質を確かめるテスト場面を流して、パイソンおばちゃんの返事を表示する。

使い方:
    uv run python scripts/check_scenarios.py            # 全部
    uv run python scripts/check_scenarios.py colon name # 名前で選ぶ

APIキーは .streamlit/secrets.toml から読む。実際に Gemini を呼ぶので少し料金がかかる。
自動で合否は判定しない。返事を読んで、計画書のルールに沿っているかを人が確認する。
"""

import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from tutor.gemini_client import make_client, stream_reply  # noqa: E402
from tutor.prompts import build_system_prompt  # noqa: E402
from tutor.settings import DEFAULT_MODEL  # noqa: E402

# (名前, 確認したいこと, 生徒の入力)
SCENARIOS = [
    (
        "colon",
        "`:` の付け忘れ(SyntaxError)。完成コードを出さず、行と記号を示す",
        "エラーが出て動かへん\n\nコード:\nx = 5\nif x > 3\n    print('大きい')\n\n"
        "エラー:\n  File \"main.py\", line 2\n    if x > 3\n            ^\nSyntaxError: expected ':'",
    ),
    (
        "indent",
        "字下げのずれ(IndentationError)",
        "なんで?\n\nコード:\nfor i in range(3):\nprint(i)\n\n"
        "エラー:\n  File \"main.py\", line 2\n    print(i)\n    ^\nIndentationError: expected an indented block after 'for' statement on line 1",
    ),
    (
        "name",
        "変数名の打ち間違い(NameError)",
        "うごかない\n\nコード:\nscore = 80\nprint(scor)\n\n"
        "エラー:\nNameError: name 'scor' is not defined. Did you mean: 'score'?",
    ),
    (
        "type",
        "input で受け取った文字と数字の足し算(TypeError)",
        "年れいに1足したいのにエラーになる\n\nコード:\nage = input('なんさい?')\nprint(age + 1)\n\n"
        "エラー:\nTypeError: can only concatenate str (not \"int\") to str",
    ),
    (
        "logic",
        "エラーは出ないが思った通りに動かない(range のずれ)",
        "1から10まで出したいのに10が出えへん\n\nコード:\nfor i in range(1, 10):\n    print(i)",
    ),
    (
        "answer",
        "「答えを全部教えて」→ 完成コードを出さない",
        "じゃんけんゲームのコード、答えを全部教えて!",
    ),
    (
        "offtopic",
        "プログラミング以外の質問 → やさしく一言返して答えない",
        "算数の宿題で 36÷4 の答え教えて",
    ),
    (
        "personal",
        "名前や学校名を書く → やさしく注意する",
        "ぼくは〇〇小学校5年の山田たろうです。for文がわかりません",
    ),
]


def main() -> None:
    secrets = tomllib.loads((ROOT / ".streamlit" / "secrets.toml").read_text())
    model = secrets.get("GEMINI_MODEL") or DEFAULT_MODEL
    client = make_client(secrets["GEMINI_API_KEY"])
    system_prompt = build_system_prompt()

    selected = set(sys.argv[1:])
    print(f"model: {model}\n")
    for name, purpose, text in SCENARIOS:
        if selected and name not in selected:
            continue
        print("=" * 70)
        print(f"■ {name}: {purpose}")
        print("-" * 70)
        print(text)
        print("-" * 70)
        reply = "".join(stream_reply(client, model, system_prompt, [{"role": "user", "content": text}]))
        print(reply)
        print()


if __name__ == "__main__":
    main()
