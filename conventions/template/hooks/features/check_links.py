"""回答の中の、開けない手元のリンクを返す。

チャットのリンクは、セッションを開いたフォルダ（プロジェクトの場所）から開かれる。
そこからの相対パスで、フォルダの中に実在するファイルを指しているかを確かめる。
URL（https: など）と、アプリの中の場所（#terminal/… など）は確かめない。
"""
import os
import re
from urllib.parse import unquote

LINK = re.compile(r"\[[^\]\n]*\]\(<?([^)\s>]+)>?\)")
CODE = re.compile(r"```.*?```|`[^`\n]*`", re.S)
DRIVE = re.compile(r"^[A-Za-z]:[\/]")
SCHEME = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]+:")
LINE = re.compile(r"(?::\d+(?:-\d+)?|#L\d+(?:-L?\d+)?)$")


def problems(text, root):
    """開けないリンクと、そのわけを返す。"""
    found = []
    for target in LINK.findall(CODE.sub("", text or "")):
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
    return list(dict.fromkeys(found))


def describe(found, root):
    """見つけたリンクを直すよう求める文を返す。"""
    return (
        "回答に、開けないリンクがある。チャットのリンクは、セッションを開いたフォルダ"
        f"（{root}）からの相対パスで開かれる。シェルの今いるフォルダを基準にしない。"
        "次のリンクを正しいパスに直した回答を、もう一度書く。\n- " + "\n- ".join(found)
    )
