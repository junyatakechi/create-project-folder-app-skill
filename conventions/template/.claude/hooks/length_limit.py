"""UserPromptSubmit: 答える前に、答えの長さの上限を additionalContext で文脈に入れる。

上限は、回答の形式の判断定数【書き直す回答の長さ】を実行時に読む。読めなければ何もしない。
一覧・解説・長さを決めた文章を頼まれた指示には入れない。
"""
import json
import os
import re
import sys

RULE = ".agents/skills/agent-operation-jayt-core-logic-skill/references/answer-format.md"
ASKED = re.compile(r"一覧|整理|解説|説明|詳し|詳細|くわし|まとめて|全部|すべて|列挙|リスト|文字以上|文字程度|文字で|長め|長く|文章を|原稿|下書き")


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    # 引用した行は、頼みごとではない
    prompt = "\n".join(x for x in (data.get("prompt") or "").split("\n") if not x.lstrip().startswith(">"))
    if ASKED.search(prompt):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    try:
        rule = open(os.path.join(root, RULE), encoding="utf-8").read()
    except OSError:
        return
    m = re.search(r"^\| 書き直す回答の長さ \| (\d+) \|", rule, re.M)
    if not m:
        return
    limit = int(m.group(1))
    text = (f"この指示への最後の答えは、リンク先のURLを除いて{limit}文字以内にする。"
            "結論と、指示者に判断・実行してほしいことだけを書く。")
    out = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}
    sys.stdout.write(json.dumps(out))


main()
