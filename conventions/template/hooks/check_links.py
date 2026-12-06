"""Stop のとき、この回の回答に書いた手元のファイルへのリンクのうち、開けないものを見つけ、1回だけ書き直させる。

呼び方: python check_links.py（Stop）
  チャットのリンクは、セッションを開いたフォルダ（CLAUDE_PROJECT_DIR）から開かれる。
  そこからの相対パスで、フォルダの中に実在するファイルを指しているかを確かめる。
  URL（https: など）と、アプリの中の場所（#terminal/… など）は確かめない。
"""
import json
import os
import re
import sys
from urllib.parse import unquote

LINK = re.compile(r"\[[^\]\n]*\]\(<?([^)\s>]+)>?\)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
DRIVE = re.compile(r"^[A-Za-z]:[\\/]")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:")
LINE = re.compile(r"(?::\d+(?:-\d+)?|#L\d+(?:-L?\d+)?)$")


def is_prompt(row):
    """指示者の発言の行か（道具の結果の行ではないか）。"""
    if row.get("type") != "user":
        return False
    content = (row.get("message") or {}).get("content")
    if isinstance(content, str):
        return True
    return isinstance(content, list) and any(c.get("type") == "text" for c in content)


def turn_texts(path):
    """会話記録から、最後の指示者の発言のあとに書いた回答の文を返す。"""
    try:
        rows = [json.loads(line) for line in open(path, encoding="utf-8") if line.strip()]
    except (OSError, ValueError):
        return []
    start = max((i for i, r in enumerate(rows) if is_prompt(r)), default=-1)
    texts = []
    for row in rows[start + 1:]:
        if row.get("type") != "assistant":
            continue
        for c in (row.get("message") or {}).get("content") or []:
            if isinstance(c, dict) and c.get("type") == "text":
                texts.append(c.get("text", ""))
    return texts


def problems(text, root):
    found = []
    for target in LINK.findall(CODE.sub("", text)):
        if target.startswith("#") or (SCHEME.match(target) and not DRIVE.match(target)):
            continue
        path = LINE.sub("", unquote(target))
        if DRIVE.match(path) or path.startswith(("/", "\\")):
            found.append(f"{target}：絶対パスになっている")
            continue
        full = os.path.normpath(os.path.join(root, path))
        if os.path.relpath(full, root).startswith(".."):
            found.append(f"{target}：セッションを開いたフォルダの外を指している")
        elif not os.path.exists(full):
            found.append(f"{target}：セッションを開いたフォルダから辿ると、ファイルが無い")
    return found


def main():
    data = json.loads(sys.stdin.buffer.read().decode("utf-8") or "{}")
    if data.get("stop_hook_active"):
        return
    root = os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    texts = turn_texts(data.get("transcript_path") or "")
    if data.get("last_assistant_message"):
        texts.append(data["last_assistant_message"])
    found = list(dict.fromkeys(p for t in texts for p in problems(t, root)))
    if not found:
        return
    reason = (
        "回答に、開けないリンクがある。チャットのリンクは、セッションを開いたフォルダ"
        f"（{root}）からの相対パスで開かれる。シェルの今いるフォルダを基準にしない。"
        "次のリンクを正しいパスに直した回答を、もう一度書く。\n- " + "\n- ".join(found)
    )
    sys.stdout.write(json.dumps({"decision": "block", "reason": reason}))


main()
