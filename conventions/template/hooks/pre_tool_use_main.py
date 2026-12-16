"""道具を使う前（PreToolUse）の入口。失敗する書き方の clone なら、実行を止める。

呼び方: python pre_tool_use_main.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import read_input, safe, write_json  # noqa: E402
from features import check_clone  # noqa: E402


def main():
    command = (read_input().get("tool_input") or {}).get("command", "")
    reason = safe("check_clone", check_clone.problem, command)
    if reason:
        write_json({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }})


main()
