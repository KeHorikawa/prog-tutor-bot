"""パイソンおばちゃん — 小学生向け Python 学習チューター(Streamlit アプリ)。

フェーズ1: 起動確認用の土台だけ。チャット機能はフェーズ2以降で追加する。
"""

import streamlit as st

APP_TITLE = "パイソンおばちゃん"
APP_ICON = "👵"

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout="centered")

st.title(f"{APP_ICON} {APP_TITLE}")
st.write("Python でこまったら、おばちゃんに聞いてや〜!")
st.info("いまは準備中やで。もうちょっと待っててな。")
