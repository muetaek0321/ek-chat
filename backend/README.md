# ek-chat Backend

[![Python](https://img.shields.io/badge/Python-3.13+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Pydantic](https://img.shields.io/badge/Pydantic-v2-E92063?logo=pydantic&logoColor=white)](https://docs.pydantic.dev/)
[![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=astral&logoColor=white)](https://astral.sh/uv)
[![PyTorch](https://img.shields.io/badge/PyTorch-2.11+--cu128-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Ruff](https://img.shields.io/badge/Ruff-0.15+-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)
[![Pytest](https://img.shields.io/badge/pytest-9.1+-0A9EDC?logo=pytest&logoColor=white)](https://docs.pytest.org/)

ek-chat アプリケーションのバックエンド API サーバーです。FastAPI を利用して構築されており、各種 LLM による返答生成、Chroma を用いた RAG（検索拡張生成）、曲名抽出、チャット履歴・システムプロンプト管理、および楽曲データベース情報の提供を行います。

---

## 主な機能

- **ルーター構成の RESTful API**: `routers/chat.py`（`/chat`）と `routers/database.py`（`/database`）による型安全なエンドポイント提供
- **マルチ LLM サポート**:
  - **Gemini(API)**: `langchain-google-genai`（Thinking パラメータ調整可能、モデル自動選択・エラー時フォールバック機能付き）
  - **Ollama(cloud)**: Ollama Cloud 経由でのリモート推論
  - **Sarashina**: `langchain-openai` 経由での `sarashina3-mini` 推論
  - **Plamo**: `langchain-openai` 経由での `plamo-3.1-prime` 推論
  - **Gemma4:E2B**: Hugging Face `transformers` + `accelerate`（Speculative Decoding: 補助モデル連携）
  - **Gemma4:12B**: `llama-cpp-python`（`ChatLlamaCpp`）による量子化 GGUF モデル推論
  - **Qwen3.8:27B / Muse-Glimmer:30B**: Ollama ローカル推論連携（`langchain-ollama`）
- **RAG（検索拡張生成）と曲名抽出機能**:
  - `SongsExtractor`（`pyahocorasick`）により入力テキストから楽曲名を検出し、対応 ID のドキュメントを優先取得
  - Chroma ベクトルデータベースと類似度検索を組み合わせてプロンプトへコンテキストを注入（リクエストの `isRagEnabled` で有効/無効を制御可能）
  - Embedding バックエンドの切り替え（Hugging Face ローカルモデル `ruri-v3-310m` / Gemini `gemini-embedding-2`）
- **楽曲データベース情報提供**:
  - `DatabaseInfoManager` により `songs.parquet` から楽曲一覧および楽曲詳細 JSON（基本情報、収録作品、制作背景、音楽的特徴、評価・受容、関連情報、YouTube 動画 ID）を取得・配信
- **チャット履歴・システムプロンプト管理**:
  - JSON ファイルによる会話履歴の永続化
  - Markdown ファイル（`system_prompt.md`）によるシステムプロンプトの永続化・動的更新
- **モデルパラメータ動的反映**:
  - Temperature、Thinking の設定およびモデル切り替え時のメモリ・GPU キャッシュ解放

---

## ディレクトリ構成

```text
backend/
├── modules/
│   ├── extractor/
│   │   └── songs_extractor.py          # Aho-Corasick による曲名抽出器
│   ├── response_generator/
│   │   ├── base.py                     # 返答生成基底クラス (ResponseGenerator)
│   │   ├── gemini_api.py               # Gemini API アダプタ
│   │   ├── gemma4_12b.py               # Gemma 4 12B (llama-cpp-python) アダプタ
│   │   ├── gemma4_e2b.py               # Gemma 4 E2B (Transformers) アダプタ
│   │   ├── muse_glimmer.py             # Muse-Glimmer (Ollama) アダプタ
│   │   ├── ollama_cloud.py             # Ollama Cloud アダプタ
│   │   ├── plamo_api.py                # Plamo API アダプタ
│   │   ├── qwen.py                     # Qwen 3.8 (Ollama) アダプタ
│   │   └── sarashina_api.py            # Sarashina API アダプタ
│   ├── vectorstore/
│   │   ├── create_database_chroma.py   # Chroma ベクトルDB 構築スクリプト
│   │   ├── embedding_models.py         # Embedding モデル取得
│   │   ├── get_database_context.py     # RAG コンテキスト検索 (SearchVectorDB)
│   │   └── json_to_markdown.py         # 楽曲 JSON -> Markdown Document 変換
│   ├── chat_manager.py                 # チャット履歴・モデル・生成管理
│   ├── database_info.py                # 楽曲DB読み込み・参照マネージャ
│   └── logger.py                       # ロギング設定
├── routers/
│   ├── chat.py                         # /chat ルーター
│   └── database.py                     # /database ルーター
├── schemas/
│   ├── chat.py                         # チャット関連 Pydantic モデル
│   ├── common.py                       # EndpointModel (snake_case <-> camelCase 変換)
│   └── database.py                     # 楽曲DB関連 Pydantic モデル
├── tests/                              # Pytest 単体テスト群
├── main.py                             # FastAPI アプリケーションエントリポイント
├── pyproject.toml                      # 依存関係・Ruff 設定
└── .env.example                        # 環境変数テンプレート
```

---

## セットアップ

### 必要要件

- Python >= 3.13（`.python-version`: `3.13`）
- パッケージマネージャ [uv](https://github.com/astral-sh/uv)
- (推奨) CUDA 12.8 対応の NVIDIA GPU（ローカルモデル実行時）

### 依存関係のインストール

`backend` ディレクトリへ移動し、`uv` で依存関係を同期します。

```bash
cd backend
uv sync
```

### 環境変数の設定

`.env.example` をコピーして `.env` ファイルを作成し、必要な設定を記述します。

```bash
# Linux/macOS
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env

# Windows (Command Prompt)
copy .env.example .env
```

| 変数名 | 説明 | 既定値（コード / `.env.example`） |
|---|---|---|
| `ENVIRON` | 実行環境設定（`dev` でデバッグログ有効） | `prod` / `.env.example`: `dev` |
| `DATA_DIR` | チャット履歴・モデル・Chroma DB などの保存先ディレクトリ | `./develop`（一部処理では `data`） |
| `SONGS_DATA_PATH` | 楽曲一覧・詳細 JSON パスを格納した Parquet ファイルパス | `./develop/songs.parquet` |
| `CUDA_VISIBLE_DEVICES` | 使用する GPU デバイス番号 | `.env.example`: `0` |
| `HF_HOME` | Hugging Face モデルキャッシュ先パス | `.env.example`: `./develop/models` |
| `CHAT_MODEL` | 起動時に初期選択されるモデル名 | `Gemini(API)` |
| `GOOGLE_API_KEY` | Gemini API / Gemini Embeddings 用 API キー | なし（`.env.example` に設定例あり） |
| `OLLAMA_API_KEY` | Ollama Cloud を使用する場合の API キー | なし（`.env.example` に設定例あり） |
| `OLLAMA_CLOUD_MODEL` | Ollama Cloud で使用するモデル名 | `gpt-oss:120b` |
| `SARASHINA_API_KEY` | Sarashina API 用 API キー（`.env.example` 未記載・利用時は追記） | なし |
| `PLAMO_API_KEY` | Plamo API 用 API キー（`.env.example` 未記載・利用時は追記） | なし |
| `EMBEDDING_MODE` | Embedding モデルの指定（`huggingface` または `gemini`） | `gemini` / `.env.example`: `huggingface` |

---

## 起動方法

### 開発サーバーの起動

```bash
uv run uvicorn main:app --reload
```

または `main.py` を直接実行します。

```bash
uv run python main.py
```

サーバーはデフォルトで `http://localhost:8000` にて起動します。
API 仕様書（Swagger UI）は `http://localhost:8000/docs` で確認できます。

---

## API エンドポイント一覧

### ルート

| メソッド | パス | 説明 | リクエスト | レスポンス |
|---|---|---|---|---|
| `GET` | `/` | Swagger UI (`/docs`) へリダイレクト | - | `RedirectResponse` |

### Chat (`/chat`)

| メソッド | パス | 説明 | リクエストパラメータ / Body | レスポンス |
|---|---|---|---|---|
| `GET` | `/chat/init` | 保存済みチャット一覧の取得 | - | `ChatInfoList` |
| `PUT` | `/chat/new` | 新規チャットの作成 | - | `ChatInfo` |
| `DELETE` | `/chat/delete` | 指定チャットの削除 | `chatId` (Query) | 204 No Content |
| `GET` | `/chat/history` | 指定チャットの履歴を取得 | `chatId` (Query) | `ChatHistory` |
| `GET` | `/chat/settings` | システムプロンプトおよびモデル一覧設定を取得 | - | `SettingsResponse` |
| `PATCH` | `/chat/system_prompt` | システムプロンプトの作成・更新 | `SystemPromptText` (Body) | 204 No Content |
| `PATCH` | `/chat/model` | チャットモデルおよびパラメータの変更 | `SelectedChatModel` (Body) | 204 No Content |
| `POST` | `/chat/generate` | ユーザー入力に対する応答生成（RAG オプション含む） | `GenerateChatRequest` (Body) | `GenerateChatResponse` |

### Database (`/database`)

| メソッド | パス | 説明 | リクエストパラメータ / Body | レスポンス |
|---|---|---|---|---|
| `GET` | `/database/list` | データベース一覧（楽曲・リリース概要）を取得 | - | `DatabaseListResponse` |
| `GET` | `/database/song_data` | 楽曲 ID 指定で楽曲の詳細情報を取得 | `songId` (Query) | `SongData` |

---

## データ保存構造

`DATA_DIR`（`.env.example` 既定値: `./develop`）および `SONGS_DATA_PATH` を基準としたディレクトリ構成です。

```text
develop/
├── songs.parquet              # 楽曲一覧・詳細 JSON パス (title, db 列)
├── chat_history/              # チャット履歴 JSON（<chat_id>.json）
├── system_prompt.md           # システムプロンプト
├── chroma/                    # Chroma ベクトルストア
├── models/                    # ローカルモデル・Embedding モデル
└── elephantkashimashi/        # RAG・DB 投入元データ (songs/ 配下の JSON、other/ 配下の cp932 テキスト)
```

---

## 開発・運用コマンド

```bash
# 静的コードチェック (Ruff)
uv run ruff check .

# コードフォーマット (Ruff)
uv run ruff format .

# テスト実行 (Pytest)
uv run pytest

# RAG ベクトルデータベースの作成
uv run python modules/vectorstore/create_database_chroma.py
```

---

## 注意点

- **GPU メモリ管理**:
  - モデル切り替え時には明示的にメモリ解放（`gc.collect()`, `torch.cuda.empty_cache()`）を行っていますが、複数の大型ローカルモデルを扱う場合は VRAM 容量にご注意ください。
- **RAG データベース作成と楽曲データ**:
  - `create_database_chroma.py` の実行には `SONGS_DATA_PATH`（`songs.parquet`）と各楽曲 JSON、および `DATA_DIR/elephantkashimashi/other` 配下のテキストデータが必要です。
- **API キーの追加設定**:
  - `Sarashina` / `Plamo` を使用する場合は、`backend/.env` に `SARASHINA_API_KEY` / `PLAMO_API_KEY` を設定してください。

---

### Author
- *[muetaek0321](https://github.com/muetaek0321)*
- *Gemini 4 Hydrogen*
