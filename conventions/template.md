# プロジェクトのテンプレート

新しいプロジェクトのフォルダを、どこに、どの中身で作るか。判断ではなく、この導入先の環境の取り決め。

## 作る場所

このスキルを置いたプロジェクトのフォルダの親フォルダの直下に、プロジェクト名のフォルダを作る。このスキルを置いたプロジェクトと、新しいプロジェクトが、同じフォルダに並ぶ。

## 既存のプロジェクトのフォルダ

作る場所の直下で、`.agents/skills/` を持つフォルダ。名前が `.` か `_archived` で始まるものは含めない。正は、`scripts/reflect.py` の `projects`。

## テンプレートの中身

テンプレートは、このスキルの `conventions/template/` で、hooks から呼ぶスクリプトだけを置く。`template/` に足したものは、そのまま写される。

| もの | 新しいプロジェクトでの扱い |
|---|---|
| `template/hooks/` | そのまま写す。hooks から呼ぶスクリプト。場面ごとの入口（`<場面>_main.py`）を Claude Code と Codex の両方から呼び、入口が `common.py` と `features/` の機能を呼ぶ |

## 導入先の設定

次のものは、どのスキルを置き、どのスキルに従わせ、どのスキルの判断ファイルを読ませるかで変わる導入先の設定なので、このスキルに置かない。正は、このスキルを置いたプロジェクトのもので、このスキルには見本だけを置く。

| もの（このスキルを置いたプロジェクトのもの） | 新しいプロジェクトでの扱い | 見本 |
|---|---|---|
| `skills.txt`（フォルダ直下） | そのまま写す（既存のプロジェクトには、無ければ写す）。新しいプロジェクトの `.agents/skills/` に置くスキルのリポジトリURLの一覧（1行に1つ。空行と `#` で始まる行は飛ばす） | `conventions/skills.txt.example` |
| `.claude/settings.json` | そのまま写す（既存のプロジェクトには、無い hooks の項目だけを足す）。Claude Code の hooks | `conventions/settings.json.example` |
| `.codex/config.toml` | そのまま写す（既存のプロジェクトには、無い hooks の項目だけを足す）。Codex の hooks | `conventions/config.toml.example` |
| `AGENTS.md`（フォルダ直下） | 写す。`<!-- ここから下はプロジェクト固有。新しいプロジェクトに引き継がない -->` の行が、プロジェクト固有の線。線より上は、そのまま写す。線より下は、節の見出しだけを写して中身を空にする。既存のプロジェクトには、線より上だけを見比べ、無い節と行を候補として返す。常に読まれる指示のファイル。線の正は、`scripts/reflect.py` の `OWN_LINE` | `conventions/AGENTS.md.example` |

## 新しいプロジェクトのフォルダの形

| もの | 中身 |
|---|---|
| `hooks/` | テンプレートの写し |
| `skills.txt`・`.claude/settings.json`・`.codex/config.toml`・`AGENTS.md` | このスキルを置いたプロジェクトのものの写し |
| `.env` | 置いたスキルの `.env.example` のキー。値は空で、写さない（既存のプロジェクトには、無いキーだけを足す） |
| `.agents/skills/` | `skills.txt` のスキルを置いたフォルダ |
| `.claude/skills` | `.agents/skills/` へのリンク。Windows ではジャンクション、ほかの OS ではシンボリックリンク |
| `_archived/` | 空 |
