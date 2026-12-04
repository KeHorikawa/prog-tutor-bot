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

`.streamlit/secrets.toml` を開いて、APIキーやパスワードを入れます。
このファイルは `.gitignore` で除外されているので、Git には入りません。

### 4. 起動する

```bash
uv run streamlit run app.py
```

ブラウザで http://localhost:8501 が開きます。

## パッケージを追加・更新したとき

Streamlit Cloud は `requirements.txt` を読むので、パッケージを変えたら書き出し直します。

```bash
uv add <パッケージ名>
uv export --no-hashes --no-dev --no-emit-project -o requirements.txt
```

## Streamlit Cloud へのデプロイ

フェーズ6で手順を追記します。
