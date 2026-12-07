#!/bin/sh
# 作る場所に、新しいプロジェクトのフォルダを作る。
# このスキルの conventions/template/ の中身（hooks のスクリプト）を写し、空の _archived/ と .agents/skills/ を置く。
# 置いたスキルで変わる導入先の設定（skills.txt・.claude/settings.json・.codex/config.toml・AGENTS.md・.env）は、ここでは作らない。
# スキルを置いてから、scripts/reflect.py apply で、このスキルを置いたプロジェクトのものから作る。
# skills.txt のスキルの clone と .claude/skills のリンクも、ここではしない。
# 作る先がすでにあるか、使えない名前なら、何も作らずに終了コード1を返す。
# 出力: 最後に「完了: <フォルダ>」。
# 使い方: sh scripts/create.sh <作る場所> <プロジェクト名>
set -u

if [ $# -ne 2 ]; then
  echo "使い方: sh scripts/create.sh <作る場所> <プロジェクト名>" >&2
  exit 2
fi

skill=$(cd "$(dirname "$0")/.." && pwd)
template="$skill/conventions/template"

if [ ! -d "$1" ]; then
  echo "作る場所がありません: $1" >&2
  exit 1
fi

workspace=$(cd "$1" && pwd)
name=$2
project="$workspace/$name"

case "$name" in
  ""|.*|*/*|*\*|_archived)
    echo "使えないプロジェクト名です: $name" >&2
    exit 1
    ;;
esac

if [ -e "$project" ] || [ -L "$project" ]; then
  echo "すでにあります: $project" >&2
  exit 1
fi

mkdir -p "$project/.agents/skills" "$project/_archived" || exit 1

# テンプレートの直下を1つずつ写す。ドットで始まる名前も含める
for src in "$template"/* "$template"/.[!.]* "$template"/..?*; do
  [ -e "$src" ] || continue
  cp -R "$src" "$project/$(basename "$src")" || exit 1
done

echo "完了: $project"
