#!/bin/sh
# 作る場所に、新しいプロジェクトのフォルダを作る。
# このスキルの conventions/template/ の中身を写し、.env.example からは .env を作って、
# このスキルを置いたプロジェクトのフォルダ直下の .env から、同じキーの値を写す。
# hooks の設定（.claude/settings.json と .codex/config.toml）は、置いたスキルで変わる導入先の設定なので、
# テンプレートではなく、このスキルを置いたプロジェクトのものを写す。
# 空の _archived/ と .agents/skills/ を置く。skills.txt のスキルの clone と .claude/skills のリンクは、ここではしない。
# 作る先がすでにあるか、使えない名前なら、何も作らずに終了コード1を返す。
# 出力: 1行に1項目。「env: 値が無いキー: <キー>...」「hooks: 写し元が無い: <ファイル>」と、最後に「完了: <フォルダ>」。
# 使い方: sh scripts/create.sh <作る場所> <プロジェクト名>
set -u

if [ $# -ne 2 ]; then
  echo "使い方: sh scripts/create.sh <作る場所> <プロジェクト名>" >&2
  exit 2
fi

skill=$(cd "$(dirname "$0")/.." && pwd)
template="$skill/conventions/template"
# このスキルを置いたプロジェクトは、スキルのフォルダの2つ上（.agents/skills/ の親）
source="$skill/../../.."
source_env="$source/.env"

if [ ! -d "$1" ]; then
  echo "作る場所がありません: $1" >&2
  exit 1
fi

workspace=$(cd "$1" && pwd)
name=$2
project="$workspace/$name"

case "$name" in
  ""|.*|*/*|*\\*|_archived)
    echo "使えないプロジェクト名です: $name" >&2
    exit 1
    ;;
esac

if [ -e "$project" ] || [ -L "$project" ]; then
  echo "すでにあります: $project" >&2
  exit 1
fi

mkdir -p "$project/.agents/skills" "$project/_archived" || exit 1

# テンプレートの直下を1つずつ写す。ドットで始まる名前も含める。.env.example は .env にする
for src in "$template"/* "$template"/.[!.]* "$template"/..?*; do
  [ -e "$src" ] || continue
  base=$(basename "$src")
  [ "$base" = ".env.example" ] && continue
  cp -R "$src" "$project/$base" || exit 1
done

# hooks の設定は、このスキルを置いたプロジェクトのものを写す
for rel in .claude/settings.json .codex/config.toml; do
  if [ -f "$source/$rel" ]; then
    mkdir -p "$project/$(dirname "$rel")" || exit 1
    cp "$source/$rel" "$project/$rel" || exit 1
  else
    echo "hooks: 写し元が無い: $rel"
  fi
done

if [ -f "$template/.env.example" ]; then
  missing=""
  tr -d '\r' < "$template/.env.example" > "$project/.env.tmp" || exit 1
  : > "$project/.env"
  while IFS= read -r line; do
    case "$line" in
      [A-Za-z_]*=*)
        key=${line%%=*}
        value=""
        if [ -f "$source_env" ]; then
          value=$(tr -d '\r' < "$source_env" | grep -m1 "^$key=" | cut -d= -f2-)
        fi
        [ -z "$value" ] && missing="$missing $key"
        printf '%s=%s\n' "$key" "$value" >> "$project/.env"
        ;;
      *)
        printf '%s\n' "$line" >> "$project/.env"
        ;;
    esac
  done < "$project/.env.tmp"
  rm -f "$project/.env.tmp"
  [ -n "$missing" ] && echo "env: 値が無いキー:$missing"
fi

echo "完了: $project"
