# パイソンおばちゃん 👵

小学校高学年の Python 入門者向けの、自習用チューターチャットボットです。
すぐに答えのコードを渡さず、大阪のおばちゃん風の話し方で、考え方のヒントを段階的に伝えます。

- 計画: [Plans/plan_tutor_bot.md](Plans/plan_tutor_bot.md)
- 実装ログ: [DevLogs/](DevLogs/)
- 使う技術: Python 3.12 / Streamlit / Gemini API(`google-genai`)/ uv

## フォルダ構成

| フォルダ・ファイル | 内容 |
|---|---|
| `app.py` | Streamlit の画面 |
| `tutor/` | チューターの中身(プロンプト、API 呼び出し、ログなど) |
| `.streamlit/` | Streamlit の設定と、秘密の値のひな形 |
| `scripts/` | 開発用のスクリプト(回答の質の確認など) |
| `Ideas/` | アイデアの草案 |
| `Plans/` | 壁打ちで固めた計画 |
| `DevLogs/` | フェーズごとの実装記録 |

## ローカルでの起動手順

### 1. uv を入れる(未インストールの場合)

```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

### 2. 環境を作る

```bash
uv sync
```

`.python-version` に書かれた Python 3.12 と、`uv.lock` に記録されたパッケージが `.venv/` に入ります。
Python 3.12 が PC になければ、uv が自動でダウンロードします。

### 3. 秘密の値を設定する

```bash
cp .streamlit/secrets.toml.example .streamlit/secrets.toml
```

`.streamlit/secrets.toml` を開いて、次の値を入れます。

| 項目 | 内容 |
|---|---|
| `GEMINI_API_KEY` | Gemini の APIキー(有料枠) |
| `GEMINI_MODEL` | 使うモデル名(空なら `gemini-3.5-flash-lite`) |
| `TEACHER_PASSWORD` | 先生用のあいことば |
| `STUDENT_PASSWORD` | 生徒用のあいことば(先生用と別にする) |
| `APP_MODE` | 空なら自動判定。`cloud` / `local` で強制できる |

このファイルは `.gitignore` で除外されているので、Git には入りません。

### 4. 起動する

```bash
uv run streamlit run app.py
```

ブラウザで http://localhost:8501 が開きます。

## 回答の質を確かめる

よくあるつまずき(`:` の付け忘れ、字下げのずれ、「答えを全部教えて」など)を流して、パイソンおばちゃんの返事をまとめて表示します。
プロンプトを変えたときに実行して、返事が方針どおりかを目で確認します(実際に Gemini を呼ぶので少し料金がかかります)。

```bash
uv run python scripts/check_scenarios.py            # 全部の場面
uv run python scripts/check_scenarios.py colon name # 場面を選ぶ
uv run python scripts/check_scenarios.py --ladder type # 「まだわからない」を押し続けて段階1→5を確認
uv run python scripts/check_scenarios.py --editor "VS Code" colon # VS Code を使っている想定
```

## 会話ログ(ローカルのみ)

ローカルの PC で動かしているときだけ、会話を `logs/YYYY-MM-DD.jsonl`(日本時間の日付)に保存します。
Streamlit Cloud では保存しません。`logs/` は `.gitignore` で除外しているので、Git には入りません。

1行に1つの出来事が JSON で入っています。

| event | 内容 | おもな項目 |
|---|---|---|
| `turn` | 子どもの送信と bot の返事の1往復 | `kind`(question / more)、`question`、`code`、`error`、`editor`、`hint_level`、`reply`、`latency_ms` |
| `feedback` | ボタンでの評価 | `feedback`(wakatta / mada / new_topic)、`turn_id`(どの返事への評価か)、`hint_level` |
| `api_error` | bot の呼び出しに失敗 | `kind`、`error_type` |

どの行にも `ts`(時刻)、`session_id`(入口から「おわる」まで)、`conversation_id`(「やりなおす」まで)、`nickname`、`role`(teacher / student)が入ります。
保存先は `tutor/app_config.toml` の `[logging] dir` で変えられます。

## 制限の数字を変える

`tutor/app_config.toml` の `[limits]` で、質問・コード・エラーの文字数の上限、1回の会話で bot に送れる回数、ニックネームの文字数を変えられます。

## ヒントの段階を変える

`tutor/hint_levels.toml` の `[[levels]]` ブロックを足したり消したり書きかえたりすると、段数と各段階の中身が変わります。
書きかえたら `scripts/check_scenarios.py --ladder <場面名>` で、段階1から最後まで順に返事を確認できます。

## パッケージを追加・更新したとき

Streamlit Cloud は `requirements.txt` を読むので、パッケージを変えたら書き出し直します。

```bash
uv add <パッケージ名>
uv export --no-hashes --no-dev --no-emit-project -o requirements.txt
```

## Streamlit Cloud へのデプロイ

フェーズ6で手順を追記します。
