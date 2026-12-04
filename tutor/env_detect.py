"""Streamlit Cloud で動いているか、ローカルの PC で動いているかを判定する。"""

from pathlib import Path

# Streamlit Community Cloud では、リポジトリが /mount/src/<リポジトリ名>/ に置かれる
CLOUD_ROOT = Path("/mount/src")
APP_ROOT = Path(__file__).resolve().parent.parent

CLOUD = "cloud"
LOCAL = "local"


def detect_mode(app_mode_setting: str = "", app_root: Path = APP_ROOT) -> str:
    """設定(APP_MODE)があればそれを優先し、なければ置き場所から判定する。"""
    setting = app_mode_setting.strip().lower()
    if setting in (CLOUD, LOCAL):
        return setting
    return CLOUD if app_root.is_relative_to(CLOUD_ROOT) else LOCAL
