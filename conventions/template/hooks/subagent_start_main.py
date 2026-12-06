"""サブエージェントの開始時（SubagentStart）の入口。判断ファイルを文脈に入れる。

呼び方: python subagent_start_main.py <プロジェクトからの相対パス>...
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import inject  # noqa: E402


def main():
    read_input()
    text = safe("inject", inject.read_text, ROOT, sys.argv[1:])
    if text:
        write_json({"hookSpecificOutput": {"hookEventName": "SubagentStart", "additionalContext": text}})


main()
