#!/bin/sh
# 作る場所に、新しいプロジェクトのフォルダを作る。
# このスキルの conventions/template/ の中身を写し、.env.example からは .env を作って、
# このスキルを置いたプロジェクトのフォルダ直下の .env から、同じキーの値を写す。
# 空の _archived/ と .agents/skills/ を置き、conventions/skills.txt のスキルを .agents/skills/ に clone して、
# .claude/skills から .agents/skills へのリンクを張る。
# 作る先がすでにあるか、使えない名前なら、何も作らずに終了コード1を返す。
# 出力: 1行に1項目。「env: 値が無いキー: <キー>...」「clone: <スキル名>: ok|失敗」「link: .claude/skills: ok|失敗」と、
#   最後に「完了: <フォルダ>」か「未完了: <フォルダ>」。
#   clone かリンクに1つでも失敗したら、作ったものは消さずに残し、終了コード1を返す。
# 使い方: sh scripts/create.sh <作る場所> <プロジェクト名>
set -u

if [ $# -ne 2 ]; then
  echo "使い方: sh scripts/create.sh <作る場所> <プロジェクト名>" >&2
  exit 2
fi

skill=$(cd "$(dirname "$0")/.." && pwd)
template="$skill/conventions/template"
skills_txt="$skill/conventions/skills.txt"
# このスキルを置いたプロジェクトは、スキルのフォルダの2つ上（.agents/skills/ の親）
source_env="$skill/../../../.env"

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

# 認証が要るときに、入力待ちで止まらないようにする
GIT_TERMINAL_PROMPT=0
export GIT_TERMINAL_PROMPT

status=0
# skills.txt のスキルを clone する。空行と # で始まる行は飛ばす
urls=$(tr -d '\r' < "$skills_txt" | grep -v -e '^[[:space:]]*#' -e '^[[:space:]]*$')
for url in $urls; do
  name_of=$(basename "$url" .git)
  if git clone --quiet "$url" "$project/.agents/skills/$name_of" < /dev/null; then
    echo "clone: $name_of: ok"
  else
    echo "clone: $name_of: 失敗"
    status=1
  fi
done

mkdir -p "$project/.claude" || exit 1
if [ -e "$project/.claude/skills" ]; then
  echo "link: .claude/skills: すでにある"
  status=1
else
  case "$(uname -s)" in
    MINGW*|MSYS*|CYGWIN*)
      # Windows はジャンクションにする。管理者権限も開発者モードも要らない。
      # Git Bash が /c や /J をパスに書き換えないよう、MSYS_NO_PATHCONV を立てる
      MSYS_NO_PATHCONV=1 cmd /c mklink /J "$(cygpath -w "$project/.claude/skills")" "$(cygpath -w "$project/.agents/skills")" > /dev/null
      ;;
    *)
      ln -s ../.agents/skills "$project/.claude/skills"
      ;;
  esac
  if [ -d "$project/.claude/skills" ]; then
    echo "link: .claude/skills: ok"
  else
    echo "link: .claude/skills: 失敗"
    status=1
  fi
fi

if [ $status -eq 0 ]; then
  echo "完了: $project"
else
  echo "未完了: $project"
fi
exit $status
