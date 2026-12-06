"""作業の振り返りを求める文を返す。判断ファイルの全文は入れず、場所を示して読ませる。"""
import os


def reason(root, path):
    """振り返りの判断ファイルの場所を示し、確かめて直してから報告を書き直すよう求める文を返す。"""
    if not os.path.exists(os.path.join(root, path)):
        raise FileNotFoundError(path)
    return (
        f"報告を出す前に、作業の振り返り（{path}）を読み、この回に行ったこと・決めたことを、"
        "その答え方のとおりに確かめる。合理性が無かった所は直してから、報告を書き直す。"
        "直す所が無ければ、報告を繰り返さずに終える。"
    )
