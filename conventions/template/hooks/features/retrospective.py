"""作業の振り返りを求める文を返す。判断ファイルの全文は入れず、場所を示して読ませる。

どう確かめ、何を書くかは判断ファイルが持つ。ここには書かない。
"""
import os


def reason(root, path):
    """振り返りの判断ファイルの場所を示し、その答え方のとおりにするよう求める文を返す。"""
    if not os.path.exists(os.path.join(root, path)):
        raise FileNotFoundError(path)
    return f"報告を出す前に、{path} を読み、この回に行ったこと・決めたことを、その答え方のとおりに確かめて、書く。"
