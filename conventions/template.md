# プロジェクトのテンプレート

新しいプロジェクトのフォルダを、どこに、どの中身で作るか。判断ではなく、この導入先の環境の取り決め。

## 作る場所

ホームディレクトリの `workspace` フォルダ（Git Bash では `~/workspace`）の直下に、プロジェクト名のフォルダを作る。

## 既存のプロジェクトのフォルダ

作る場所の直下で、`.agents/skills/` を持つフォルダ。名前が `.` か `_archived` で始まるものは含めない。正は、`scripts/reflect.py` の `projects`。

## テンプレートの中身

正は、このスキルの `conventions/template/` と、このスキルを置いたプロジェクトの `skills.txt`・`.claude/settings.json`・`.codex/config.toml`。この3つは、`.env` と同じく導入先の設定で、どのスキルを置き、どのスキルの判断ファイルを読ませるかで変わる。このスキルには見本（`conventions/skills.txt.example`・`conventions/settings.json.example`・`conventions/config.toml.example`）だけを置く。

| もの | 新しいプロジェクトでの扱い |
|---|---|
| `template/AGENTS.md` | そのまま写す。常に読まれる指示のファイル |
| `template/hooks/` | そのまま写す。hooks から呼ぶスクリプト。場面ごとの入口（`<場面>_main.py`）を Claude Code と Codex の両方から呼び、入口が `common.py` と `features/` の機能を呼ぶ |
| `template/.env.example` | `.env` にして置く（既存のプロジェクトには、無いキーだけを足す）。キーごとの値は、このスキルを置いたプロジェクトのフォルダ直下の `.env` から写す。値はこのスキルに置かない |
| `.claude/settings.json`（このスキルを置いたプロジェクトのもの） | そのまま写す（既存のプロジェクトには、無い hooks の項目だけを足す）。Claude Code の hooks。書き方は `conventions/settings.json.example` にある |
| `.codex/config.toml`（このスキルを置いたプロジェクトのもの） | そのまま写す（既存のプロジェクトには、無い hooks の項目だけを足す）。Codex の hooks。書き方は `conventions/config.toml.example` にある |
| `skills.txt`（このスキルを置いたプロジェクトのフォルダ直下） | 写さない。新しいプロジェクトの `.agents/skills/` に置くスキルのリポジトリURLの一覧（1行に1つ。空行と `#` で始まる行は飛ばす）。書き方は `conventions/skills.txt.example` にある。一覧はこのスキルに置かない |

`template/` に足したものは、そのまま写される。

## 新しいプロジェクトのフォルダの形

| もの | 中身 |
|---|---|
| `AGENTS.md`・`hooks/` | テンプレートの写し |
| `.claude/settings.json`・`.codex/config.toml` | このスキルを置いたプロジェクトのものの写し |
| `.env` | `template/.env.example` のキー。値が無いキーは空 |
| `.agents/skills/` | `skills.txt` のスキルを置いたフォルダ |
| `.claude/skills` | `.agents/skills/` へのリンク。Windows ではジャンクション、ほかの OS ではシンボリックリンク |
| `_archived/` | 空 |
