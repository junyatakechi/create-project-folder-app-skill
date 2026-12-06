"""指示者が書いたとき（UserPromptSubmit）の入口。この回の状態を数え直す。何も出さない。

呼び方: python user_prompt_submit_main.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import turn_state  # noqa: E402


def main():
    data = read_input()
    safe("turn_state", turn_state.reset, data.get("session_id"))


main()
