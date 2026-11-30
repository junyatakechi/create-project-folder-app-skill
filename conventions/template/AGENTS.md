# フォルダ構成

# _archived フォルダ

- どの階層の `_archived/` も、ユーザーが明示的に指示するまで読み書きしない。
- 検索（Grep・Glob・grep -r・find）の対象からも外す。結果に `_archived/` が混ざっても中身は開かない。
- サブエージェントに調査を任せるときは、この制約をプロンプトに含める。

# このプロジェクト内の判断ルール

- スキルを作る・直すときは、`/agent-skills-judgment-extraction-jayt-core-logic-skill` に従う。
- Notionにアクセスするときは、`/notion-cli-generic-logic-skill`に従う。