# ek-chat

[![Python](https://img.shields.io/badge/Python-3.13+-blue?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.136+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![Next.js](https://img.shields.io/badge/Next.js-16.2+-black?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.2+-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5+-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![MUI](https://img.shields.io/badge/MUI-v9-007FFF?logo=mui&logoColor=white)](https://mui.com/)
[![uv](https://img.shields.io/badge/uv-managed-DE5FE9?logo=astral&logoColor=white)](https://astral.sh/uv)
[![Ruff](https://img.shields.io/badge/Ruff-0.15+-D7FF64?logo=ruff&logoColor=black)](https://docs.astral.sh/ruff/)

FastAPI バックエンドと Next.js フロントエンドで構成された、LLM・RAG（検索拡張生成）および楽曲データベース閲覧機能を備えたチャットアプリケーションです。

---

## 概要

- **目的**: 外部 API（Gemini API、Ollama Cloud、Sarashina、Plamo）およびローカル LLM（Gemma 4、Qwen 3.8、Muse-Glimmer）を活用し、Chroma ベクトルデータベースによる RAG 機能や楽曲データベース閲覧機能を備えたチャットアプリを提供します。
- **ユーザーができること**:
  - チャットの新規作成、履歴の閲覧・保存・削除
  - RAG（有効/無効切り替え対応）を活用したアシスタント応答の生成
  - システムプロンプトの閲覧・編集・保存
  - チャットモデル（API / ローカル / クラウド）の動的切り替えとパラメータ調整（Temperature、Thinking）
  - 楽曲データベースの一覧表示・詳細閲覧（基本情報、収録作品、制作背景、音楽的特徴、評価・受容、関連情報、YouTube 動画再生）
  - サイドバーのヘルプボタンからの操作マニュアル・解説動画の閲覧
  - テーマ切り替え（Light / Dark）やフォントサイズ設定
- **構成**:
  - **Backend**: FastAPI を用いた RESTful API サーバー（`/chat`・`/database` ルーター構成）。LLM 生成パイプライン、Aho-Corasick による曲名抽出、Chroma による RAG 検索、楽曲データ・チャット履歴・設定の永続化と配信を担当。
  - **Frontend**: Next.js (App Router)、React、Material UI (MUI v9)、Tailwind CSS v4 によるチャット UI（`/chat`）・データベース閲覧 UI（`/database`）・操作マニュアル（`/manual/index.html`）。

---

## 主な機能

1. **マルチモデル対応**:
   - **Gemini(API)**: `langchain-google-genai` を用いた Gemini API 呼び出し（Thinking 時間調整対応、エラー時のフォールバックモデル自動切り替え機能付き）
   - **Ollama(cloud)**: Ollama Cloud API を利用したリモート推論
   - **Sarashina**: `langchain-openai` 経由の Sarashina API（`sarashina3-mini`）呼び出し
   - **Plamo**: `langchain-openai` 経由の Plamo API（`plamo-3.1-prime`）呼び出し
   - **Gemma4:E2B**: Hugging Face `transformers` + `accelerate` による Speculative Decoding（補助モデルを用いた高速推論）
   - **Gemma4:12B**: `llama-cpp-python`（`ChatLlamaCpp`）による GGUF 量子化モデル推論
   - **Qwen3.8:27B / Muse-Glimmer:30B**: Ollama ローカル推論との連携
2. **RAG（検索拡張生成）と曲名抽出**:
   - UI 上のトグルでチャットごとの RAG 有効/無効を切り替え可能
   - `pyahocorasick`（`SongsExtractor`）で入力文中の楽曲名を抽出し、該当楽曲ドキュメントを優先取得した上で Chroma（`langchain-chroma`）の類似文書検索と組み合わせてコンテキストを注入
   - Embedding バックエンドの切り替え（Hugging Face ローカルモデル `ruri-v3-310m` または Google Gemini `gemini-embedding-2`）
3. **楽曲データベース閲覧**:
   - `/database` 画面で登録済み楽曲の一覧と詳細情報（作詞・作曲・収録作品・制作背景・音楽的特徴・評価・関連情報・埋め込み YouTube 動画）を閲覧可能
   - チャット画面とデータベース画面をサイドバーから相互に切り替え可能
4. **チャットセッション・設定管理**:
   - 会話履歴の自動保存（JSON 形式）と最初の発言に基づくタイトル自動生成
   - システムプロンプトの即時更新（Markdown 形式で永続化）
   - モデルごとのパラメータ（Temperature、Thinking）設定・動的反映
5. **UI フィードバック & 操作マニュアル**:
   - 返答生成中のローディング表示と入力制御
   - 返答メタデータ（使用モデル名、トークン生成速度、生成時間、実行時刻）の表示
   - サイドバーの `?` アイコンから別タブで閲覧できる HTML 操作マニュアルおよび解説動画プレーヤー
   - Light / Dark テーマとフォントサイズの環境変数設定

---

## 技術スタック

| レイヤー | 主要技術・ライブラリ |
|---|---|
| **Frontend** | Next.js 16.2, React 19.2, TypeScript 5, MUI v9, Tailwind CSS v4, Emotion, react-markdown, Vitest |
| **Backend** | Python >= 3.13, FastAPI, Pydantic v2, Uvicorn, uv, Pandas, PyArrow, pyahocorasick |
| **AI / LLM** | LangChain (`langchain-google-genai`, `langchain-openai`, `langchain-ollama`, `langchain-chroma`, `langchain-community`, `langchain-huggingface`), Transformers, Accelerate, PyTorch (CUDA 12.8), `llama-cpp-python` |
| **Embedding / DB** | ChromaDB, Sentence Transformers (`ruri-v3-310m`), Gemini Embeddings (`gemini-embedding-2`) |
| **Tooling** | Ruff, Pytest, ESLint, Prettier, Vitest |

---

## ディレクトリ構成

```text
ek-chat/
├── backend/                          # FastAPI バックエンド
│   ├── modules/                      # ビジネスロジック・各種マネージャ
│   │   ├── extractor/                # 曲名抽出モジュール (SongsExtractor)
│   │   ├── response_generator/       # 各種 LLM アダプタ (Gemini, Gemma4, Ollama, Qwen, Sarashina, Plamo 等)
│   │   ├── vectorstore/              # Chroma DB 作成、Embedding、RAG コンテキスト取得
│   │   ├── chat_manager.py           # チャット履歴・モデル管理・応答生成フロー
│   │   ├── database_info.py          # 楽曲データベース情報管理
│   │   └── logger.py                 # ログ設定モジュール
│   ├── routers/                      # FastAPI ルーター定義
│   │   ├── chat.py                   # /chat エンドポイント群
│   │   └── database.py               # /database エンドポイント群
│   ├── schemas/                      # Pydantic スキーマ定義
│   │   ├── chat.py                   # チャット関連スキーマ
│   │   ├── common.py                 # 共通スキーマ (EndpointModel)
│   │   └── database.py               # データベース関連スキーマ
│   ├── tests/                        # バックエンド単体テスト (Pytest)
│   ├── main.py                       # FastAPI エントリポイント
│   ├── pyproject.toml                # uv / Python プロジェクト定義
│   ├── .env.example                  # バックエンド環境変数テンプレート
│   └── README.md                     # バックエンド詳細ドキュメント
│
├── frontend/                         # Next.js フロントエンド
│   ├── app/                          # Next.js App Router 構成
│   │   ├── chat/                     # チャット画面 (/chat) および関連コンポーネント・テスト
│   │   ├── database/                 # データベース閲覧画面 (/database) および関連コンポーネント
│   │   ├── components/               # 汎用 UI コンポーネント (SwitchPageButton, Slider, Dialog 等)
│   │   ├── lib/                      # API クライアント (fetchData)
│   │   ├── ThemeProvider.tsx         # MUI / Emotion テーマプロバイダ
│   │   ├── theme.ts                  # Light / Dark テーマ定義
│   │   ├── styles.ts                 # 共通 MUI スタイル定義
│   │   ├── layout.tsx                # ルートレイアウト
│   │   └── page.tsx                  # ルートページ (/chat へリダイレクト)
│   ├── public/                       # 静的アセット
│   │   └── manual/                   # 操作マニュアル (index.html) および解説動画 (video/)
│   ├── package.json                  # Node.js パッケージ定義
│   ├── vitest.config.ts              # Vitest 設定
│   ├── .env.example                  # フロントエンド環境変数テンプレート
│   └── README.md                     # フロントエンド詳細ドキュメント
│
└── README.md                         # プロジェクト全体 README（本ファイル）
```

---

## セットアップ

詳細なセットアップ手順や依存関係のインストール方法については、各ディレクトリの README も参照してください。

- [Backend README](./backend/README.md)
- [Frontend README](./frontend/README.md)

### 1. 環境変数の設定

`backend/` および `frontend/` に用意されている `.env.example` をコピーし、`.env` ファイルを作成して必要な設定を記述します。

```bash
# Linux/macOS
cp backend/.env.example backend/.env
cp frontend/.env.example frontend/.env
```

```powershell
# Windows (PowerShell)
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
```

### 2. バックエンドのセットアップ

```bash
cd backend
# uv を用いて依存関係を同期
uv sync
```

※ ローカルモデル・GPU 推論を利用する場合、CUDA 環境および必要なモデル・DB データの配置が必要です（詳細は [Backend README](./backend/README.md) を参照）。

### 3. フロントエンドのセットアップ

```bash
cd frontend
# Yarn による依存関係のインストール
yarn install
```

---

## 起動方法

### バックエンドの起動

```bash
cd backend
uv run uvicorn main:app --reload
```

- API サーバー: `http://localhost:8000`
- Swagger UI (API ドキュメント): `http://localhost:8000/docs`

### フロントエンドの起動

```bash
cd frontend
yarn dev
```

- Web アプリケーション: `http://localhost:3000`（`/chat` へ自動リダイレクト）
- 楽曲データベース画面: `http://localhost:3000/database`
- 操作マニュアル: `http://localhost:3000/manual/index.html`

---

## 環境変数一覧

### Backend (`backend/.env`)

| 変数名 | 説明 | 既定値（コード / `.env.example`） |
|---|---|---|
| `ENVIRON` | ログレベル設定（`dev` で DEBUG ログ出力） | `prod` / `.env.example`: `dev` |
| `DATA_DIR` | チャット履歴、プロンプト、モデル、DB 等のデータ保存先パス | `./develop`（一部処理では `data`） |
| `SONGS_DATA_PATH` | 楽曲一覧・詳細 JSON パスを格納した Parquet ファイルのパス | `./develop/songs.parquet` |
| `CUDA_VISIBLE_DEVICES` | 使用する GPU デバイス番号 | `.env.example`: `0` |
| `HF_HOME` | Hugging Face モデルキャッシュディレクトリ | `.env.example`: `./develop/models` |
| `CHAT_MODEL` | 起動時に初期選択されるチャットモデル名 | `Gemini(API)` |
| `GOOGLE_API_KEY` | Gemini API / Gemini Embeddings を使用するための API キー | なし（`.env.example` に設定例あり） |
| `OLLAMA_API_KEY` | Ollama Cloud を使用する場合の API キー | なし（`.env.example` に設定例あり） |
| `OLLAMA_CLOUD_MODEL` | Ollama Cloud で使用するモデル名 | `gpt-oss:120b` |
| `SARASHINA_API_KEY` | Sarashina API（`Sarashina`）を使用する場合の API キー（`.env.example` 未記載・要設定） | なし |
| `PLAMO_API_KEY` | Plamo API（`Plamo`）を使用する場合の API キー（`.env.example` 未記載・要設定） | なし |
| `EMBEDDING_MODE` | RAG 用 Embedding モデルの種類（`huggingface` または `gemini`） | `gemini` / `.env.example`: `huggingface` |

### Frontend (`frontend/.env`)

| 変数名 | 説明 | 既定値（コード / `.env.example`） |
|---|---|---|
| `BACKEND_URL` | バックエンド API サーバーのベース URL | なし / `.env.example`: `http://localhost:8000` |
| `DEFAULT_THEME` | デフォルトのカラーテーマ（`light` または `dark`） | `light` |
| `DEFAULT_FONT_SIZE` | デフォルトフォントサイズ (px) | `14` / `.env.example`: `16` |

---

## API 概要

バックエンド (`FastAPI`) が提供する主な REST API エンドポイントです。

| メソッド | パス | 説明 | リクエスト | レスポンス |
|---|---|---|---|---|
| `GET` | `/` | Swagger UI (`/docs`) へリダイレクト | なし | `RedirectResponse` |
| `GET` | `/chat/init` | 保存済みチャット一覧の取得 | なし | `ChatInfoList` |
| `PUT` | `/chat/new` | 新規チャットセッションの作成 | なし | `ChatInfo` |
| `DELETE` | `/chat/delete` | 指定 ID のチャットを削除 | `chatId` (Query) | 204 No Content |
| `GET` | `/chat/history` | 指定チャットのメッセージ履歴を取得 | `chatId` (Query) | `ChatHistory` |
| `GET` | `/chat/settings` | システムプロンプトおよびモデル一覧設定を取得 | なし | `SettingsResponse` |
| `PATCH` | `/chat/system_prompt` | システムプロンプトの作成・更新 | `SystemPromptText` (Body) | 204 No Content |
| `PATCH` | `/chat/model` | 選択チャットモデルおよびパラメータの変更 | `SelectedChatModel` (Body) | 204 No Content |
| `POST` | `/chat/generate` | ユーザー入力に対するアシスタント返答生成（RAG オプション含む） | `GenerateChatRequest` (Body) | `GenerateChatResponse` |
| `GET` | `/database/list` | データベース画面向け一覧データ（楽曲・リリース概要）の取得 | なし | `DatabaseListResponse` |
| `GET` | `/database/song_data` | 指定 ID の楽曲詳細情報を取得 | `songId` (Query) | `SongData` |

---

## データ保存構造

`DATA_DIR`（`.env.example` 既定値: `./develop`）および `SONGS_DATA_PATH` で参照されるデータ構造です。

```text
develop/
├── songs.parquet              # 楽曲データ一覧（title, db 列を含む Parquet）
├── chat_history/              # チャット履歴（JSON形式: <chat_id>.json）
├── system_prompt.md           # 設定中のシステムプロンプト（Markdown形式）
├── chroma/                    # Chroma ベクトルデータベース永続化ディレクトリ
├── models/                    # ローカル LLM / Embedding モデル配置ディレクトリ
│   ├── gemma-4-E2B-it/
│   ├── gemma-4-E2B-it-assistant/
│   ├── gemma-4-12B-it-qat-q4_0-gguf/
│   └── ruri-v3-310m/
└── elephantkashimashi/        # RAG・DB 投入用元データ
    ├── songs/                 # 楽曲詳細 JSON データ（songs.parquet の db 列から参照）
    └── other/                 # その他テキストデータ（cp932）
```

---

## 開発コマンド

### Backend (`backend/`)

```bash
# 静的コード解析 (Ruff)
uv run ruff check .

# コードフォーマット (Ruff)
uv run ruff format .

# 単体テスト実行 (Pytest)
uv run pytest

# RAG ベクトルデータベースの作成
uv run python modules/vectorstore/create_database_chroma.py
```

### Frontend (`frontend/`)

```bash
# 開発サーバー起動
yarn dev

# 静的コード解析 (ESLint)
yarn lint

# 型チェック (TypeScript)
yarn tsc --noEmit

# コードフォーマット (Prettier)
yarn prettier --write .

# テスト実行 (Vitest)
yarn test run

# 本番ビルド
yarn build
```

---

## 注意点・今後の改善候補

- **ローカルモデルと GPU 要件**:
  - `Gemma4:E2B`, `Gemma4:12B` などのローカルモデルを実行する場合、CUDA 対応 GPU および十分な VRAM が必要です。GPU が利用できない環境では自動的に無効（`is_use = False`）となります。
- **RAG 用ベクトルデータベースと楽曲データ**:
  - データベース画面の利用および曲名抽出オートマトンの構築には `SONGS_DATA_PATH`（`songs.parquet`）と各楽曲 JSON ファイルが必要です。
  - RAG 検索を有効にするには、あらかじめ `uv run python modules/vectorstore/create_database_chroma.py` を実行して Chroma DB（`DATA_DIR/chroma`）を生成しておく必要があります。
- **外部サービスと環境変数**:
  - `Qwen3.8:27B` や `Muse-Glimmer:30B` を利用する場合はローカルで Ollama サービスが稼働している必要があります。
  - `Sarashina` / `Plamo` を利用する場合は `backend/.env` にそれぞれ `SARASHINA_API_KEY` / `PLAMO_API_KEY` を追加設定してください（`.env.example` には未記載）。
- **未実装機能**:
  - データベース画面（`/database`）の「リリース」カテゴリは切り替え UI が用意されていますが、詳細データ取得機能は現在未実装です。

---

### Author
- *[muetaek0321](https://github.com/muetaek0321)*
- *Gemini 4 Hydrogen*
