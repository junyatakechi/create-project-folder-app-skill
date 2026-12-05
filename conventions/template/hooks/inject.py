"""hooks の場面に合わせて、ファイルの中身を additionalContext で文脈に入れる。

呼び方: python inject.py <push|subagent> <プロジェクトからの相対パス>...
  push     : 標準入力のコマンドに git push があるときだけ入れる（PostToolUse）
  subagent : いつも入れる（SubagentStart）
"""
import json
import os
import re
import sys

EVENTS = {"push": "PostToolUse", "subagent": "SubagentStart"}
# 同じコマンドの中の `git push`・`git -C <dir> push` を拾い、`git commit -m "push"` は拾わない
PUSH = re.compile(r"""(?<![\w./-])git(?:\s+(?:-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+)|--?[\w-]+(?:=\S+)?))*\s+push(?![\w-])""")


def main():
    kind, files = sys.argv[1], sys.argv[2:]
    data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    if kind == "push" and not PUSH.search((data.get("tool_input") or {}).get("command", "")):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    text = "\n\n".join(open(os.path.join(root, f), encoding="utf-8").read() for f in files)
    out = {"hookSpecificOutput": {"hookEventName": EVENTS[kind], "additionalContext": text}}
    sys.stdout.write(json.dumps(out))


main()
