"""入口が共通に使う道具。プロジェクトの場所・標準入力の読み方・機能のエラーの受け止め。

Claude Code と Codex のどちらから呼ばれても、同じに動く。
"""
import json
import os
import sys
import traceback

# このファイルは <プロジェクト>/hooks/common.py に置く
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_input():
    """標準入力の JSON を読む。空や壊れた入力は {} にする。"""
    raw = sys.stdin.buffer.read().decode("utf-8", errors="replace")
    try:
        data = json.loads(raw) if raw.strip() else {}
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def safe(name, fn, *args, default=None):
    """機能を呼ぶ。例外が出たら標準エラーに書き、default を返して、入口の残りを続ける。"""
    try:
        return fn(*args)
    except Exception:
        sys.stderr.write(f"hooks: {name} で失敗したので飛ばした\n")
        traceback.print_exc(file=sys.stderr)
        return default


def write_json(obj):
    """JSON を標準出力に出す。文字は ASCII に逃がし、端末の文字コードに左右されないようにする。"""
    sys.stdout.write(json.dumps(obj))
