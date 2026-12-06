"""会話の開始時（SessionStart）の入口。読ませるファイル1つの中身を、そのまま標準出力に出す。

呼び方: python session_start_main.py <プロジェクトからの相対パス>
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import ROOT, read_input, safe, write_json  # noqa: E402
from features import inject  # noqa: E402


def main():
    read_input()
    data = safe("inject", inject.read_bytes, ROOT, sys.argv[1])
    if data:
        sys.stdout.buffer.write(data)


main()
