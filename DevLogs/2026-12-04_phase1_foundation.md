# 実装ログ フェーズ1:土台

- 日付: 2026-12-04
- 計画: [Plans/plan_tutor_bot.md](../Plans/plan_tutor_bot.md) の「7. 実装の手順・動作確認」フェーズ1
- 結果: ✅ 完了

## このフェーズの目的

チャット機能を作り始める前に、**誰の PC でも同じ環境を作れて、アプリが起動する状態**を作る。

## やったこと

| 作ったもの | 内容 |
|---|---|
| `.python-version` | Python のバージョンを 3.12 に固定 |
| `pyproject.toml` / `uv.lock` | uv で管理する依存パッケージ。`uv.lock` に正確なバージョンが記録される |
| `requirements.txt` | Streamlit Cloud 用。`uv.lock` から書き出したもの |
| `.streamlit/config.toml` | 画面の色(オレンジ系)、メニューの最小化、利用統計の送信オフ |
| `.streamlit/secrets.toml.example` | APIキー・パスワードなど秘密の値のひな形(本物は Git に入れない) |
| `app.py` | タイトルと「準備中」の表示だけの最小の画面 |
| `tutor/__init__.py` | 今後チューターの中身を入れるフォルダ |
| `README.md` | 起動手順、パッケージ更新手順 |
| `DevLogs/` | この実装ログの置き場所 |

### 入ったパッケージ

| パッケージ | バージョン | 用途 |
|---|---|---|
| Python | 3.12.16 | 本体(uv で管理。PC 内で共有) |
| streamlit | 1.68.0 | 画面 |
| google-genai | 3.7.0 | Gemini API(フェーズ2で使う) |
| watchdog | 7.1.1 | 開発用。ファイル保存時に画面を自動で再読み込みする(Cloud には入れない) |

## 決めたこと・その理由

- **秘密の値の項目を先に決めた**:`GEMINI_API_KEY`、`GEMINI_MODEL`、`TEACHER_PASSWORD`、`STUDENT_PASSWORD`、`APP_MODE`。後のフェーズで使う値を最初にそろえておくことで、Cloud に設定し忘れるのを防ぐ。
- **モデル名も秘密の値で変えられるようにした**:コードを書きかえずにモデルを切り替えられるようにするため。どのモデルにするかはフェーズ2で決める。
- **画面右上のメニューを最小限にした**(`toolbarMode = "minimal"`):生徒が開発者向けのメニューを触って混乱しないようにするため。
- **`requirements.txt` は uv から書き出す**:普段は uv で管理し、Streamlit Cloud には `requirements.txt` を読ませる。パッケージを変えたら書き出し直す(手順は README に記載)。

## 動作確認

| 確認したこと | 結果 |
|---|---|
| `uv sync` 相当で Python 3.12 とパッケージが入る | ✅ Python 3.12.16、streamlit 1.68.0、google-genai 3.7.0 |
| `uv run streamlit run app.py` でサーバーが起動する | ✅ ヘルスチェック `ok` |
| 画面がエラーなく表示される(Streamlit のテスト機能 AppTest で確認) | ✅ タイトル「👵 パイソンおばちゃん」と準備中メッセージが表示、エラーなし |
| `.streamlit/secrets.toml` が Git に入らない | ✅ `.gitignore` で除外済み |

## 気づいたこと・メモ

- 起動時に「watchdog を入れると速くなる」と表示されたため、開発用に追加した。
- `watchdog` が `requirements.txt` に出てくるが、これは Streamlit 本体が Mac 以外で使うためのもので、問題はない。
- この段階では APIキーがなくても起動する。APIキーがないときのエラー表示はフェーズ2で作る。

## 次のフェーズ

**フェーズ2:最小のチャット**
- Gemini API の呼び出しと、パイソンおばちゃんのシステムプロンプトを作る
- APIキーがないときに、わかりやすいエラーを出して止める
- 使うモデルを、最新のモデル一覧と料金を確認して決める
- 事前に必要なもの: Gemini の APIキー(有料枠)を `.streamlit/secrets.toml` に入れておく
