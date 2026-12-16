"""失敗する書き方の clone を見つける。

`gh repo clone <所有者>/<名前>` と `git clone git@github.com:…` は、所有者に関わらず1つ目のアカウントの鍵でつなぐので、
別のアカウントでしか読めない非公開のリポジトリで失敗する。`https://` のURLを渡す clone は通す。
"""
import re

# コミットの文や検索の言葉に書いた clone を拾わないように、ヒアドキュメントの中身と、空白を含む引用を外してから見る
HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1([^\n]*)\n.*?^\s*\2[ \t]*$", re.S | re.M)
QUOTED = re.compile(r"""'[^']*'|"(?:\\.|[^"\\])*\"""", re.S)
GH = re.compile(r"(?<![\w./-])gh(?:\.exe)?\s+repo\s+clone(?![\w-])([^;&|\n]*)")
GIT = re.compile(r"(?<![\w./-])git(?:\.exe)?(?:\s+(?:-[Cc]\s+\S+|--?[\w-]+(?:=\S+)?))*\s+clone(?![\w-])([^;&|\n]*)")

REASON = (
    "この書き方の clone は、所有者に関わらず1つ目のアカウントの鍵でつなぐので、"
    "別のアカウントでしか読めない非公開のリポジトリで失敗する。"
    "`git clone https://github.com/<所有者>/<リポジトリ>.git` に書き直して実行する。"
)


def problem(command):
    """失敗する書き方の clone があれば、止めるわけを返す。無ければ None。コマンドが引数の並びでも見る。"""
    if isinstance(command, list):
        command = " ".join(map(str, command))
    text = HEREDOC.sub(r"\3", command or "")
    text = QUOTED.sub(lambda m: "''" if re.search(r"\s", m.group()) else m.group(), text)
    if any("https://" not in args for args in GH.findall(text)):
        return REASON
    if any("git@github.com:" in args for args in GIT.findall(text)):
        return REASON
    return None
