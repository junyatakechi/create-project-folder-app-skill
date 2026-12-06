"""書き終えたとき（Stop）の入口。1回の応答で止めるのを MAX_BLOCKS 回までにする。

呼び方: python stop_main.py <作業の振り返りの判断ファイルの、プロジェクトからの相対パス>
  止めた回数0: 道具を使っていれば作業の振り返りを求め、開けないリンクがあればそれも求める
  止めた回数1: 開けないリンクがあるときだけ止める
  それ以上   : 止めない
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import check_links, retrospective, turn_state  # noqa: E402

MAX_BLOCKS = 2


def main():
    data = read_input()
    session = data.get("session_id")
    state = safe("turn_state", turn_state.load, session, default={"blocks": 0, "tools": False})
    if state["blocks"] >= MAX_BLOCKS:
        return
    reasons = []
    if state["blocks"] == 0 and state["tools"] and len(sys.argv) > 1:
        text = safe("retrospective", retrospective.reason, ROOT, sys.argv[1])
        if text:
            reasons.append(text)
    found = safe("check_links", check_links.problems, data.get("last_assistant_message") or "", ROOT, default=[])
    if found:
        reasons.append(check_links.describe(found, ROOT))
    if not reasons:
        return
    safe("turn_state", turn_state.add_block, session)
    write_json({"decision": "block", "reason": "\n\n".join(reasons)})


main()
