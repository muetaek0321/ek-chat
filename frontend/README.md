# ek-chat Frontend

[![Next.js](https://img.shields.io/badge/Next.js-16.2+-black?logo=nextdotjs&logoColor=white)](https://nextjs.org/)
[![React](https://img.shields.io/badge/React-19.2+-61DAFB?logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5+-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![MUI](https://img.shields.io/badge/MUI-v9-007FFF?logo=mui&logoColor=white)](https://mui.com/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind_CSS-v4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com/)
[![Vitest](https://img.shields.io/badge/Vitest-4.1+-FCC72B?logo=vitest&logoColor=black)](https://vitest.dev/)
[![ESLint](https://img.shields.io/badge/ESLint-9+-4B32C3?logo=eslint&logoColor=white)](https://eslint.org/)
[![Prettier](https://img.shields.io/badge/Prettier-3.8+-F7B93E?logo=prettier&logoColor=black)](https://prettier.io/)

ek-chat アプリケーションのフロントエンド UI です。Next.js (App Router) と React を用いて構築されており、FastAPI バックエンドと連携したチャットインターフェースおよび楽曲データベース閲覧画面を提供します。

---

## 主な機能

- **チャット UI (`/chat`)**:
  - メッセージ送受信（`react-markdown` による Markdown レンダリング対応）
  - 入力欄での RAG（検索拡張生成）有効/無効トグル切り替え
  - 新規チャット作成、履歴一覧のサイドバー表示、履歴の切り替え・削除
  - 送信中のローディング表示および操作制御
  - 返答メタデータ（使用モデル名、トークン生成速度、生成時間、実行時刻）の表示
- **設定モーダル**:
  - **システムプロンプトの編集**: リアルタイム取得・更新（`PATCH /chat/system_prompt`）
  - **チャットモデル設定**: 利用可能なモデルの選択（利用不可モデルは選択不可として表示）
  - **パラメータ調整**: Temperature（スライダー）、Thinking（トグルボタン）
- **楽曲データベース閲覧 UI (`/database`)**:
  - サイドバーのページ切り替えボタン（`SwitchPageButton`）によるチャット画面・データベース画面間の遷移
  - 登録済み楽曲の一覧表示（`OutlineListPanel`）と詳細表示（`SongsInfoPanel`）
  - 楽曲の基本情報、収録作品、制作背景、音楽的特徴、評価・受容、関連情報、および YouTube 動画埋め込み再生（`YoutubeVideoPanel`）
  - ※「リリース」カテゴリは切り替え UI のみ実装済みで、詳細データ取得は今後対応予定
- **操作マニュアル・解説動画 (`/manual/index.html`)**:
  - チャット画面サイドバーのヘルプボタン（`?`）から別タブで起動可能
  - スクリーンショット付き HTML 操作マニュアルと、ブラウザ上で再生可能な解説動画（`/manual/video/index.html`）を同梱
- **テーマ & デザイン**:
  - Material UI (MUI v9) と Tailwind CSS v4 を組み合わせたレスポンシブデザイン
  - Light / Dark テーマ切り替え対応（`AppThemeProvider`）
  - 環境変数によるデフォルトフォントサイズ設定

---

## セットアップ

### 必要要件

- Node.js (v20 以上推奨)
- パッケージマネージャ: Yarn（`yarn.lock` を利用）

### 依存関係のインストール

```bash
cd frontend
yarn install
```

### 環境変数の設定

`.env.example` をコピーして `.env` ファイルを作成し、設定を記述します。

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
| `BACKEND_URL` | バックエンド API サーバーのベース URL | なし / `.env.example`: `http://localhost:8000` |
| `DEFAULT_THEME` | デフォルトのカラーテーマ（`light` または `dark`） | `light` |
| `DEFAULT_FONT_SIZE` | デフォルトフォントサイズ (px) | `14` / `.env.example`: `16` |

---

## 起動方法

### 開発用サーバーの起動

```bash
yarn dev
```

ブラウザで [http://localhost:3000](http://localhost:3000) にアクセスすると `/chat` へリダイレクトされます。

- チャット画面: [http://localhost:3000/chat](http://localhost:3000/chat)
- データベース画面: [http://localhost:3000/database](http://localhost:3000/database)
- 操作マニュアル: [http://localhost:3000/manual/index.html](http://localhost:3000/manual/index.html)

---

## 開発コマンド

`package.json` およびフロントエンド開発ガイドラインに基づく主要コマンドです。

| コマンド | 説明 |
|---|---|
| `yarn dev` | Next.js 開発サーバーの起動 |
| `yarn build` | 本番環境向けビルドの実行 |
| `yarn start` | ビルド済み本番サーバーの起動 |
| `yarn lint` | ESLint によるコードの静的解析 |
| `yarn tsc --noEmit` | TypeScript の型チェック |
| `yarn prettier --write .` | Prettier によるコードフォーマット |
| `yarn test` | Vitest ウォッチモード起動 |
| `yarn test run` | Vitest / React Testing Library による単体テストの一括実行 |

---

## ディレクトリ構成

```text
frontend/
├── app/
│   ├── chat/                         # チャット画面 (/chat)
│   │   ├── components/               # チャット個別コンポーネント (ChatList, SettingButton, UserInput 等)
│   │   │   ├── ChatInput/            # 入力欄・RAG トグルアイコン定義
│   │   │   ├── __tests__/            # チャット画面コンポーネント単体テスト
│   │   │   └── chat-types.ts         # チャット関連 TypeScript 型定義
│   │   └── page.tsx                  # チャットページ
│   ├── database/                     # データベース閲覧画面 (/database)
│   │   ├── components/               # DB コンポーネント (CategoryItemButton, OutlineListPanel, SongsInfoPanel, YoutubeVideoPanel 等)
│   │   │   └── database-types.ts     # データベース関連 TypeScript 型定義
│   │   └── page.tsx                  # データベースページ
│   ├── components/                   # 汎用 UI コンポーネント (SwitchPageButton, NumberInputSlider, TabPanel, LoadingDialog 等)
│   │   └── __tests__/                # 汎用コンポーネント単体テスト
│   ├── lib/                          # API 呼び出しモジュール (fetchData)
│   ├── ThemeProvider.tsx             # テーマプロバイダ
│   ├── theme.ts                      # MUI テーマ定義 (Light / Dark)
│   ├── styles.ts                     # 共通 MUI スタイル定義
│   ├── globals.css                   # グローバル CSS
│   ├── layout.tsx                    # ルートレイアウト
│   └── page.tsx                      # ルートページ (/chat へリダイレクト)
├── public/                           # 静的アセット
│   ├── favicon/                      # ファビコン・Web マニフェスト
│   └── manual/                       # 操作マニュアル (index.html, images/) および解説動画 (video/)
├── package.json                      # パッケージ定義
├── tsconfig.json                     # TypeScript 設定・パスエイリアス
├── vitest.config.ts                  # Vitest 設定
└── .env.example                      # 環境変数テンプレート
```

---

### Author

- *[muetaek0321](https://github.com/muetaek0321)*
- *Gemini 4 Hydrogen*
