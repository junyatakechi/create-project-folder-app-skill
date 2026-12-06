"""判断ファイルの中身を返す。"""
import os
import re

# 同じコマンドの中の `git push`・`git -C <dir> push` を拾い、`git commit -m "push"` は拾わない
PUSH = re.compile(r"""(?<![\w./-])git(?:\s+(?:-[Cc]\s+(?:"[^"]*"|'[^']*'|\S+)|--?[\w-]+(?:=\S+)?))*\s+push(?![\w-])""")


def is_push(command):
    """コマンドに git push があるか。コマンドが引数の並びでも見る。"""
    if isinstance(command, list):
        command = " ".join(map(str, command))
    return bool(PUSH.search(command or ""))


def read_bytes(root, path):
    """1ファイルのバイト列を返す。"""
    with open(os.path.join(root, path), "rb") as f:
        return f.read()


def read_text(root, paths):
    """ファイルの中身を、空行を挟んでつないで返す。"""
    return "\n\n".join(read_bytes(root, p).decode("utf-8") for p in paths)
