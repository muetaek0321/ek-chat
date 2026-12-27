---
name: pi-implement
description: "親エージェント（Antigravity / Codex / GitHub Copilot 等）で確定した実装計画をもとに、テスト作成・実装・再テストをローカルの pi エージェント（デフォルトモデル: Qwen4-35B-A3B-Compact）へ委譲するスキル。pi 未インストール時やモデル利用不可時は親エージェント自身で直接実装へフォールバックします。"
user-invocable: true
---

# pi エージェント実装委譲スキル

親エージェントが確定した実装計画（変更対象ファイル・変更方針・テスト観点・完了条件）をローカルの `pi` エージェント（`@earendil-works/pi-coding-agent`）に渡し、TDD フローを含むテスト作成とコード実装を委譲します。

---

## 基本方針

- **デフォルトモデル**: `Qwen4-35B-A3B-Compact`
- **案A（テスト＋実装の一括委譲）**: 親エージェントは計画とレビュー・最終確認に専念し、テスト作成・実装前テスト実行・実装・再テストは `pi` に委譲する。
- **フォールバック**: `pi` が未インストール、または `Qwen4-35B-A3B-Compact` が利用できない／実行エラーになった場合は、`pi` を無理に再試行せず、理由を簡潔に報告したうえで親エージェント自身が直接実装する。
- **再帰防止**: 委譲プロンプトには必ず「あなたは `pi` として直接実装すること（再度 `pi` を呼び出さない）」を含める。すでに `pi` として実行中の場合は、このスキルをスキップして直接実装する。

---

## 手順

### 1. `pi` とモデルの利用可否を確認する

Windows（PowerShell）では `pi.ps1` が実行ポリシーでブロックされる場合があるため、`pi.cmd` を優先して確認します。macOS / Linux では `pi` を使用します。

```powershell
# Windows (PowerShell)
Get-Command pi.cmd -ErrorAction SilentlyContinue
pi.cmd --list-models Qwen4-35B-A3B-Compact
```

```bash
# macOS / Linux
command -v pi
pi --list-models Qwen4-35B-A3B-Compact
```

次のいずれかに該当する場合は、**`pi` を使用せず手順 4（フォールバック）** へ進みます。

- `pi.cmd` / `pi` コマンドが見つからない
- `--list-models Qwen4-35B-A3B-Compact` の結果に対象モデルが含まれない、またはコマンドが失敗する
- 認証エラー・接続エラー・権限エラー（例: サンドボックス内で `~/.pi/agent/` のロック作成が `EPERM` になる等）で実行できない
  - ※ サンドボックス外実行が許可されている環境では、ユーザー承認のもと再試行してよい。許可されない場合はそのままフォールバックする。

### 2. 実装計画を確定する

`pi` を呼び出す前に、親エージェント側で以下を明確にします。

1. **変更対象ファイル**（パスを具体的に指定）
2. **変更方針**（要件、エッジケース、既存 API との互換性）
3. **参照規約**（`backend/AGENTS.md` または `frontend/AGENTS.md`）
4. **テスト観点と検証コマンド**（例: `uv run ruff format` / `uv run ruff check` / `uv run pytest`、`yarn lint` / `yarn tsc --noEmit` / `yarn test run`）
5. **完了条件**（何をもって完了とするか）

### 3. `pi` に実装を委譲する

`--print`（非対話モード）、`--model Qwen4-35B-A3B-Compact`、`--no-session` を指定して実行します。

> **重要（Windows / 非対話実行時の注意）**: `pi.cmd` を標準入力（stdin）が開いたまま実行すると、入力待ちで応答が返らなくなります。**必ず stdin からプロンプトを渡す（または引数指定時は `$null |` で stdin を閉じる）** ようにしてください。あわせて PowerShell 5.1 では日本語の文字化けを防ぐため UTF-8（BOM なし）を設定します。

```powershell
# Windows (PowerShell)
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$prompt = @"
あなたは pi エージェントとして直接実装を担当します。
再帰的に pi を呼び出さず、以下の実装計画に従って直接ファイル編集とテスト実行を行ってください。

## 参照ルール
- AGENTS.md
- <backend/AGENTS.md または frontend/AGENTS.md>

## 変更対象ファイル
- <ファイルパスを列挙>

## 実装内容・変更方針
- <具体的な要件と方針>

## テスト観点（TDD フロー）
1. 最初にテストコードを作成する
2. 実装前にテストを実行する（失敗確認で可）
3. 実装を行う
4. 再度テストと必要な検証コマンドを実行する

## 検証コマンド（対象ディレクトリで実行）
- <例: backend なら uv run ruff format <対象> / uv run ruff check <対象> / uv run pytest <対象>>
- <例: frontend なら yarn lint / yarn tsc --noEmit / yarn test run <対象>>

## 完了条件
- 計画外のファイルを変更していないこと
- 指定したテスト・検証コマンドの結果を報告すること
- 未実行の検証がある場合は、その理由を報告すること
"@

$prompt | pi.cmd --model Qwen4-35B-A3B-Compact --no-session --print
```

短いプロンプトを引数で渡す場合も、必ず `$null |` で stdin を閉じて実行します。

```powershell
$null | pi.cmd --model Qwen4-35B-A3B-Compact --no-session --print "プロンプト"
```

```bash
# macOS / Linux
pi --model Qwen4-35B-A3B-Compact --no-session --print <<'EOF'
<上記と同じプロンプト本文>
EOF
```

### 4. フォールバック（親エージェント自身で実装）

手順 1 または手順 3 で次に該当した場合は、親エージェント自身が直接実装へ切り替えます。

- `pi` がインストールされていない
- `Qwen4-35B-A3B-Compact` が見つからない、または利用できない
- 認証・ネットワーク・実行環境エラー、タイムアウト等で `pi` が正常終了しない

フォールバック時は、どの条件で切り替えたかをユーザーに簡潔に伝え、`AGENTS.md` および対象ディレクトリの `AGENTS.md` に従って親エージェントがそのままテスト作成・実装・検証まで完了させます。

### 5. 実行後の確認（親エージェント）

`pi` の実行が終わったら、親エージェントが必ず次を確認します。

1. `git status` と `git diff` を確認し、計画外の差分・意図しない変更がないこと
2. 必要な formatter / linter / type checker / test が通っていること（未確認の項目があれば親エージェント側で実行する）
3. 不足や問題があれば、修正方針を整理して再度 `pi` に渡すか、軽微であれば親エージェントで補修して再検証する
