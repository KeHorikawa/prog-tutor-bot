"""チャットのふきだしに出す文の整形。"""

import re

_MD_SPECIAL = set("\\`*_{}[]()#+-.!|<>~")

# ```...``` のコードブロックと、** を含むインラインコード(`2**3` など)は、中を書きかえない
# (** を含まないインラインコードは、**`int()`** のように太字の中に入ることがあるので切り分けない)
_CODE_SPLIT = re.compile(r"(```.*?```|`[^`\n]*\*\*[^`\n]*`)", re.DOTALL)
_BOLD = re.compile(r"\*\*(.+?)\*\*", re.DOTALL)


def as_plain_text(text: str) -> str:
    """生徒の入力をマークダウンとして解釈させずに、そのまま表示できる形にする。

    例: `1*1, 1*2` の `*` が斜体の記号として消えるのを防ぐ。改行もそのまま残す。
    """
    escaped = "".join("\\" + c if c in _MD_SPECIAL else c for c in text)
    return escaped.replace("\n", "  \n")


def _bold_to_highlight(match: re.Match) -> str:
    inner = match.group(1)
    if "[" in inner or "]" in inner:
        # :orange[...] の中に [ ] があると表示が崩れるので、太字をやめて文字だけ残す
        return inner
    return f":orange[**{inner}**]"


def fix_bold(text: str) -> str:
    """bot の返事の太字(**...**)が、日本語の中でも正しく表示されるようにする。

    「**カンマ(,)**で」のように、閉じる ** の前が記号で後ろが文字だと、
    マークダウンの規則で太字にならず ** がそのまま出てしまう。
    Streamlit の色付き表示 :orange[...] で囲むと、** の前後が [ ] になり、正しく太字になる。
    ついでにオレンジ色で目立たせる。
    """
    parts = _CODE_SPLIT.split(text)
    # 偶数番目がコード以外、奇数番目がコード
    return "".join(p if i % 2 else _BOLD.sub(_bold_to_highlight, p) for i, p in enumerate(parts))
