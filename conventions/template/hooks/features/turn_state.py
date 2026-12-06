"""この回（指示者の1回の発言から、応答を書き終えるまで）の状態を、セッションごとのファイルに読み書きする。

状態: blocks＝Stop で止めた回数、tools＝道具を使ったか。
ファイルは OS の一時フォルダの下に置き、プロジェクトには置かない。
"""
import json
import os
import re
import tempfile

DIR = os.path.join(tempfile.gettempdir(), "agent-hooks")
EMPTY = {"blocks": 0, "tools": False}


def _path(session_id):
    name = re.sub(r"[^\w.-]", "_", str(session_id or "unknown"))
    return os.path.join(DIR, f"{name}.json")


def load(session_id):
    """状態を返す。ファイルが無い・読めないときは、止めた回数0・道具を使っていないとする。"""
    try:
        with open(_path(session_id), encoding="utf-8") as f:
            data = json.load(f)
        return {"blocks": int(data.get("blocks", 0)), "tools": bool(data.get("tools", False))}
    except (OSError, ValueError, AttributeError):
        return dict(EMPTY)


def _save(session_id, state):
    os.makedirs(DIR, exist_ok=True)
    path = _path(session_id)
    tmp = f"{path}.{os.getpid()}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)


def reset(session_id):
    _save(session_id, dict(EMPTY))


def mark_tools(session_id):
    state = load(session_id)
    if not state["tools"]:
        state["tools"] = True
        _save(session_id, state)


def add_block(session_id):
    state = load(session_id)
    state["blocks"] += 1
    _save(session_id, state)
