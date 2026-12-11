"""設定の読み込み。

- 秘密の値(APIキー、パスワード): Streamlit secrets(.streamlit/secrets.toml / Cloud の Secrets)
- 秘密ではない値(文字数の上限など): tutor/app_config.toml
"""

import tomllib
from dataclasses import dataclass
from pathlib import Path

import streamlit as st

from tutor.env_detect import APP_ROOT, detect_mode

DEFAULT_MODEL = "gemini-3.5-flash-lite"
APP_CONFIG_PATH = Path(__file__).with_name("app_config.toml")


@dataclass(frozen=True)
class Limits:
    question_chars: int
    code_chars: int
    error_chars: int
    turns_per_conversation: int
    nickname_chars: int


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str
    teacher_password: str
    student_password: str
    mode: str  # "cloud" または "local"
    limits: Limits
    log_dir: Path


class SettingsError(Exception):
    """設定が足りないときのエラー。メッセージはそのまま画面に出す。"""


def _get_secret(key: str) -> str:
    try:
        value = st.secrets.get(key, "")
    except Exception:  # secrets.toml が無いときなど
        return ""
    return str(value).strip()


def _load_app_config(path: Path = APP_CONFIG_PATH) -> dict:
    return tomllib.loads(path.read_text(encoding="utf-8"))


def load_log_dir(path: Path = APP_CONFIG_PATH) -> Path:
    return APP_ROOT / _load_app_config(path)["logging"]["dir"]


def load_limits(path: Path = APP_CONFIG_PATH) -> Limits:
    data = _load_app_config(path)
    lim = data["limits"]
    return Limits(
        question_chars=int(lim["question_chars"]),
        code_chars=int(lim["code_chars"]),
        error_chars=int(lim["error_chars"]),
        turns_per_conversation=int(lim["turns_per_conversation"]),
        nickname_chars=int(data["nickname"]["max_chars"]),
    )


def load_settings() -> Settings:
    where = "ローカルでは `.streamlit/secrets.toml`、Streamlit Cloud ではアプリの Settings → Secrets"

    api_key = _get_secret("GEMINI_API_KEY")
    if not api_key:
        raise SettingsError(f"Gemini の APIキー(`GEMINI_API_KEY`)が設定されていません。{where} に設定してください。")

    teacher_pw = _get_secret("TEACHER_PASSWORD")
    student_pw = _get_secret("STUDENT_PASSWORD")
    if not teacher_pw or not student_pw:
        raise SettingsError(
            f"入口のパスワード(`TEACHER_PASSWORD` と `STUDENT_PASSWORD`)が設定されていません。{where} に設定してください。"
        )
    if teacher_pw == student_pw:
        raise SettingsError("先生用と生徒用のパスワードが同じです。別々のパスワードにしてください。")

    return Settings(
        gemini_api_key=api_key,
        gemini_model=_get_secret("GEMINI_MODEL") or DEFAULT_MODEL,
        teacher_password=teacher_pw,
        student_password=student_pw,
        mode=detect_mode(_get_secret("APP_MODE")),
        limits=load_limits(),
        log_dir=load_log_dir(),
    )
