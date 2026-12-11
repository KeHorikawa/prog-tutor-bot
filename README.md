# パイソンおばちゃん 👵

小学校高学年の Python 入門者向けの、自習用チューターチャットボットです。
すぐに答えのコードを渡さず、大阪のおばちゃん風の話し方で、考え方のヒントを段階的に伝えます。

- 計画: [Plans/plan_tutor_bot.md](Plans/plan_tutor_bot.md)
- 実装ログ: [DevLogs/](DevLogs/)
- 使う技術: Python 3.12 / Streamlit / Gemini API(`google-genai`)/ uv

## 開発の流れ

- `main` は保護されています(GitHub のルールセット `protect-main`)。
  - `main` へ直接プッシュはできません。ブランチを作り、プルリクエストを取り込む形で変更します
  - 強制プッシュと `main` の削除も禁止です
- `main` に取り込むと、Streamlit Cloud のアプリが自動で更新されます。取り込む前にローカルで動作を確かめます
- 変更したいことがある人は、リポジトリをフォークするか、Issue で知らせてください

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

```bash
uv add <パッケージ名>      # 追加
uv lock --upgrade         # 全部を新しいバージョンに更新
```

`pyproject.toml` と `uv.lock` が変わるので、両方をコミットします。
Streamlit Cloud も `uv.lock` を読むので、プッシュすればローカルと同じバージョンが入ります(`requirements.txt` は使いません)。

## Streamlit Cloud へのデプロイ

手順は 2026-12 時点の [公式ドキュメント](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy) にもとづきます。画面の名前が変わっていたら、公式ドキュメントを確認してください。

### 1. GitHub アカウントでログインし、非公開リポジトリへのアクセスを許可する

1. https://share.streamlit.io を開き、GitHub アカウントでログインする
2. ワークスペースの設定で、非公開リポジトリへのアクセスを許可する(GitHub の確認画面が出たら承認する)
   - デプロイする人は、そのリポジトリの管理者権限(admin)が必要

### 2. アプリを作る

1. 「Create app」→「Yup, I have an app」
2. 次のように入れる

| 項目 | 値 |
|---|---|
| Repository | `KeHorikawa/prog-tutor-bot` |
| Branch | `main` |
| Main file path | `app.py` |
| App URL | 好きなサブドメイン(あとから変えられる) |

3. 「Advanced settings」を開く
   - **Python version**: `3.12`(初期設定のまま。あとから変えるには、アプリを消して作り直す必要がある)
   - **Secrets**: `.streamlit/secrets.toml` と同じ形で貼り付ける。`APP_MODE` は空のまま(自動で `cloud` と判定される)

```toml
GEMINI_API_KEY = "..."
GEMINI_MODEL = "gemini-3.5-flash-lite"
TEACHER_PASSWORD = "..."
STUDENT_PASSWORD = "..."
APP_MODE = ""
```

4. 「Save」→ 起動を待つ(初回は依存パッケージのインストールで数分かかる)

### 3. 動作を確認する

- あいことばの画面が出る
- 先生用で入ると、サイドバーの「先生用の情報」が `モード cloud` になっている
- サイドバーに「☁️ この環境では、会話の記録は保存されません。」が出る
- 質問すると、パイソンおばちゃんが答える

### 4. 公開範囲(段階に合わせて切りかえる)

非公開リポジトリから作ったアプリは、**最初は非公開**(招待した人だけが見られる)。非公開アプリは1つまでしか持てない。

| 段階 | 公開範囲 | 設定のしかた |
|---|---|---|
| ① 先生仲間のデモ | 非公開のまま | アプリの「Share」、または App settings → Sharing で、先生のメールアドレスを招待する。招待された人は Google アカウントか、メールで届くリンクでサインインする |
| ② 生徒の試用 | 公開 | App settings → Sharing → 「This app is public and searchable」。リポジトリは非公開のまま。URL を見つけた人もあいことばの画面までは来られるので、生徒用のあいことばを推測されにくいものに変えておく |

### 知っておくこと

- `main` にプッシュ(プルリクエストを取り込む)と、自動でアプリが更新される
- 12時間だれも使わないとアプリが眠る。開くと起こすボタンが出る(起きるまで1分ほど)。授業の前に一度開いておくと安心
- Secrets(APIキー、あいことば)は、アプリの Settings → Secrets からいつでも変えられる
- Cloud のサーバーはアメリカにある。会話はそこを通るが、Cloud では会話ログを保存しない
