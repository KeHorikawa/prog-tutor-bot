"""段階的ヒントの設定(hint_levels.toml)の読み込み。"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

HINT_LEVELS_PATH = Path(__file__).with_name("hint_levels.toml")


@dataclass(frozen=True)
class HintLevel:
    number: int  # 1 から始まる
    name: str
    instruction: str
    code: str


def load_hint_levels(path: Path = HINT_LEVELS_PATH) -> list[HintLevel]:
    data = tomllib.loads(path.read_text(encoding="utf-8"))
    levels = [
        HintLevel(
            number=i,
            name=lv["name"],
            instruction=lv["instruction"].strip(),
            code=lv["code"].strip(),
        )
        for i, lv in enumerate(data["levels"], start=1)
    ]
    if not levels:
        raise ValueError(f"{path} にヒントの段階が1つもありません")
    return levels
