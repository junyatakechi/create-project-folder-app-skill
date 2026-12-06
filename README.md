# create-project-folder-app-skill

スキルに入れたテンプレートから、新しいプロジェクトのフォルダを作り、テンプレートを更新したら既存のプロジェクトのフォルダにも反映するアプリケーションスキル。
テンプレートの指示のファイルと hooks・`.env`・スキルを、Claude Code と Codex のどちらでもすぐ使える形にそろえる。

## 必要なもの

- `git`
- `sh`（WindowsではGit Bash）
- `uv`（Python 3.11 以上）
- `SKILL.md` の frontmatter の `metadata.dependencies` に書いてある依存するスキル

## インストール

プロジェクトのフォルダで、Claude Code では `.claude/skills/` に、Codex では `.agents/skills/` にクローンする。

```bash
git clone https://github.com/junyatakechi/create-project-folder-app-skill.git .claude/skills/create-project-folder-app-skill
```

## セットアップ

1. 依存するスキルを、このスキルと同じ `skills/` フォルダに並べて置く。
2. `conventions/template.md` の作る場所と、`conventions/template/` を、自分の環境に合わせて書き替える。
3. 新しいプロジェクトの `.env` に写す値を、このスキルを置いたプロジェクトのフォルダ直下の `.env` に書く。キーは `conventions/template/.env.example` にある。
4. 新しいプロジェクトに置くスキルのリポジトリURLを、このスキルを置いたプロジェクトのフォルダ直下の `skills.txt` に書く。書き方は `conventions/skills.txt.example` にある。
5. 新しいプロジェクトに写す hooks の設定を、このスキルを置いたプロジェクトの `.claude/settings.json` と `.codex/config.toml` に書く。書き方は `conventions/settings.json.example` と `conventions/config.toml.example` にある。
6. 非公開のリポジトリのスキルを clone するなら、gitの認証を済ませる（例：`gh auth login`）。

## 使い方

スキル名だけを指定して呼ぶ。指名しないと、このスキルは読み込まれない。

```
/create-project-folder-app-skill
```
