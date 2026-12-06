"""道具を使ったあと（PostToolUse）の入口。道具を使ったと状態に書き、git push のときだけ判断ファイルを文脈に入れる。

呼び方: python post_tool_use_main.py <プロジェクトからの相対パス>...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import inject, turn_state  # noqa: E402


def main():
    data = read_input()
    safe("turn_state", turn_state.mark_tools, data.get("session_id"))
    files = sys.argv[1:]
    command = (data.get("tool_input") or {}).get("command", "")
    if not files or not safe("inject", inject.is_push, command, default=False):
        return
    text = safe("inject", inject.read_text, ROOT, files)
    if text:
        write_json({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": text}})


main()
