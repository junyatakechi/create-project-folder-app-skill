"""書き終えたとき（Stop）の入口。開けないリンクがあれば止める。1回の応答で止めるのを MAX_BLOCKS 回までにする。

呼び方: python stop_main.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import check_links, turn_state  # noqa: E402

MAX_BLOCKS = 2


def main():
    data = read_input()
    session = data.get("session_id")
    state = safe("turn_state", turn_state.load, session, default={"blocks": 0})
    if state["blocks"] >= MAX_BLOCKS:
        return
    found = safe("check_links", check_links.problems, data.get("last_assistant_message") or "", ROOT, default=[])
    if not found:
        return
    safe("turn_state", turn_state.add_block, session)
    write_json({"decision": "block", "reason": check_links.describe(found, ROOT)})


main()
