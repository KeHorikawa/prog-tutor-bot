"""秘密の値(Streamlit secrets)の読み込み。"""

from dataclasses import dataclass

import streamlit as st

DEFAULT_MODEL = "gemini-3.5-flash-lite"


@dataclass(frozen=True)
class Settings:
    gemini_api_key: str
    gemini_model: str


class SettingsError(Exception):
    """設定が足りないときのエラー。メッセージはそのまま画面に出す。"""


def _get_secret(key: str) -> str:
    try:
        value = st.secrets.get(key, "")
    except Exception:  # secrets.toml が無いときなど
        return ""
    return str(value).strip()


def load_settings() -> Settings:
    api_key = _get_secret("GEMINI_API_KEY")
    if not api_key:
        raise SettingsError(
            "Gemini の APIキーが設定されていません。"
            "ローカルでは `.streamlit/secrets.toml` の `GEMINI_API_KEY`、"
            "Streamlit Cloud ではアプリの Settings → Secrets に設定してください。"
        )
    return Settings(
        gemini_api_key=api_key,
        gemini_model=_get_secret("GEMINI_MODEL") or DEFAULT_MODEL,
    )
