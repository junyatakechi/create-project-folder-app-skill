# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""既存のプロジェクトのフォルダに、テンプレート（conventions/template/ と conventions/skills.txt）を反映する。

呼び方:
  uv run scripts/reflect.py check <作る場所> [--keep-section <節の名前>]...
  uv run scripts/reflect.py apply <作る場所> [--project <プロジェクト名>]...

対象のプロジェクトは、<作る場所> の直下で `.agents/skills/` を持つフォルダ。名前が `.` か `_archived` で始まるものは見ない。

check : 何も書き換えず、プロジェクトごとに、足すものとぶつかるものを JSON で返す。
        AGENTS.md は、--keep-section の節を除き、テンプレートにあってプロジェクトに無い節と行を返す（書き換えない）。
apply : AGENTS.md と、テンプレートと中身が違うファイルを除き、足すものを足す。プロジェクトにあるものは消さず、書き換えない。
        - skills.txt のスキルのうち、無いものを clone する
        - .env に、.env.example のキーのうち無いものを足す。値は、このスキルを置いたプロジェクトの .env から写す
        - .claude/settings.json と .codex/config.toml に、無い hooks の項目を、重複しないように足す
        - テンプレートにあってプロジェクトに無いファイル・_archived/・.claude/skills のリンクを置く
        1つでも失敗したら、終了コード1を返す。
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tomllib

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(SKILL, "conventions", "template")
SKILLS_TXT = os.path.join(SKILL, "conventions", "skills.txt")
# このスキルを置いたプロジェクトは、スキルのフォルダの2つ上（.agents/skills/ の親）
SOURCE_ENV = os.path.join(SKILL, "..", "..", "..", ".env")
# ファイルを写すのではなく、中身を足すもの
MERGED = {"AGENTS.md", ".claude/settings.json", ".codex/config.toml", ".env.example"}
HEADER = re.compile(r"^\s*(\[\[?)\s*([^\]]+?)\s*\]\]?\s*(#.*)?$")
ENV_KEY = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=")


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read().replace("\r\n", "\n")


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def projects(workspace, only=None):
    out = []
    for name in sorted(os.listdir(workspace)):
        if name.startswith((".", "_archived")):
            continue
        if only and name not in only:
            continue
        if os.path.isdir(os.path.join(workspace, name, ".agents", "skills")):
            out.append(name)
    return out


def template_files():
    out = []
    for root, dirs, names in os.walk(TEMPLATE):
        dirs[:] = [d for d in dirs if d != ".git"]
        for n in names:
            out.append(os.path.relpath(os.path.join(root, n), TEMPLATE).replace(os.sep, "/"))
    return sorted(out)


def skill_urls():
    urls = []
    for line in read(SKILLS_TXT).split("\n"):
        line = line.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


def skill_name(url):
    base = url.rstrip("/").rsplit("/", 1)[-1]
    return base[:-4] if base.endswith(".git") else base


# ---- .env


def env_keys(text):
    return [m.group(1) for m in (ENV_KEY.match(x) for x in text.split("\n")) if m]


def env_value(key):
    if not os.path.isfile(SOURCE_ENV):
        return ""
    for line in read(SOURCE_ENV).split("\n"):
        m = ENV_KEY.match(line)
        if m and m.group(1) == key:
            return line.split("=", 1)[1].strip()
    return ""


def env_additions(project_env):
    """.env.example のキーのうち、プロジェクトの .env に無いものと、その上のコメント。"""
    example = os.path.join(TEMPLATE, ".env.example")
    if not os.path.isfile(example):
        return []
    have = set(env_keys(read(project_env))) if os.path.isfile(project_env) else set()
    out, comments = [], []
    for line in read(example).split("\n"):
        m = ENV_KEY.match(line)
        if m:
            if m.group(1) not in have:
                out.append((m.group(1), list(comments)))
            comments = []
        elif line.startswith("#"):
            comments.append(line)
        else:
            comments = []
    # ファイルの冒頭の説明は、キーの上のコメントとして写さない
    return [(k, [c for c in cs if c.startswith("# ----")]) for k, cs in out]


# ---- hooks の項目の合わせ方（settings.json と config.toml で同じ）


def merge_hooks(project, template):
    """template の hooks を project に足した結果と、足した項目の一覧を返す。project は書き換えない。"""
    merged = json.loads(json.dumps(project))
    added = []
    for event, groups in (template or {}).items():
        pgroups = merged.setdefault(event, [])
        for g in groups:
            matcher = g.get("matcher")
            pg = next((x for x in pgroups if x.get("matcher") == matcher), None)
            if pg is None:
                pgroups.append(json.loads(json.dumps(g)))
                added += [(event, matcher, h, None) for h in g.get("hooks", [])]
                continue
            plist = pg.setdefault("hooks", [])
            last = None
            for h in g.get("hooks", []):
                if h in plist:
                    last = plist.index(h)
                    continue
                pos = len(plist) if last is None else last + 1
                plist.insert(pos, h)
                after = plist[pos - 1] if pos > 0 else None
                added.append((event, matcher, h, after))
                last = pos
    return merged, added


def describe(added):
    return [f"{e}（{m or 'matcher なし'}）: {h.get('command', h)}" for e, m, h, _ in added]


def merge_settings(path):
    tpl = json.loads(read(os.path.join(TEMPLATE, ".claude", "settings.json")))
    if not os.path.isfile(path):
        return None, [], []
    proj = json.loads(read(path))
    conflicts = []
    merged_all = json.loads(json.dumps(proj))
    for k, v in tpl.items():
        if k == "hooks":
            continue
        if k not in merged_all:
            merged_all[k] = v
        elif merged_all[k] != v:
            conflicts.append(f"settings.json の {k}")
    merged, added = merge_hooks(proj.get("hooks", {}), tpl.get("hooks", {}))
    if added:
        merged_all["hooks"] = merged
    extra = [k for k in tpl if k != "hooks" and k not in proj]
    changed = bool(added or extra)
    return (json.dumps(merged_all, indent=2, ensure_ascii=False) + "\n") if changed else None, describe(added) + extra, conflicts


# ---- config.toml は、コメントを残すため、文として足す


def toml_blocks(text):
    """見出しごとの塊。(見出しの名前, 二重括弧か, 始まりの行, 終わりの行) を返す。直上のコメントは塊に含める。"""
    lines = text.split("\n")
    heads = []
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m:
            heads.append((i, m.group(2), m.group(1) == "[["))
    blocks = []
    for k, (i, name, arr) in enumerate(heads):
        start = i
        while start > 0 and lines[start - 1].startswith("#"):
            start -= 1
        blocks.append([name, arr, start, i])
    for k, b in enumerate(blocks):
        end = blocks[k + 1][2] if k + 1 < len(blocks) else len(lines)
        while end > b[3] + 1 and not lines[end - 1].strip():
            end -= 1
        b.append(end)
    return lines, blocks


def block_value(lines, b):
    body = "\n".join(["[[x]]"] + lines[b[3] + 1 : b[4]])
    return tomllib.loads(body)["x"][0]


def toml_groups(text):
    """hooks の塊を、イベントと matcher ごとに分ける。{(event, matcher): {"start", "end", "hooks": [(値, 始まり, 終わり)]}}"""
    lines, blocks = toml_blocks(text)
    groups, current = {}, {}
    for b in blocks:
        name, arr = b[0], b[1]
        parts = name.split(".")
        if arr and len(parts) == 2 and parts[0] == "hooks":
            matcher = block_value(lines, b).get("matcher")
            current[parts[1]] = (parts[1], matcher)
            groups[(parts[1], matcher)] = {"start": b[2], "end": b[4], "hooks": []}
        elif arr and len(parts) == 3 and parts[0] == "hooks" and parts[2] == "hooks" and parts[1] in current:
            g = groups[current[parts[1]]]
            g["hooks"].append((block_value(lines, b), b[2], b[4]))
            g["end"] = b[4]
    return lines, groups


def merge_config(path):
    tpl_text = read(os.path.join(TEMPLATE, ".codex", "config.toml"))
    if not os.path.isfile(path):
        return None, [], []
    text = read(path)
    tpl, proj = tomllib.loads(tpl_text), tomllib.loads(text)
    conflicts = [f"config.toml の {k}" for k in tpl if k != "hooks" and proj.get(k) != tpl[k]]
    expected, added = merge_hooks(proj.get("hooks", {}), tpl.get("hooks", {}))
    if not added:
        return None, [], conflicts
    tlines, tgroups = toml_groups(tpl_text)
    lines, pgroups = toml_groups(text)
    inserts, tail = [], []
    for event, matcher, h, after in added:
        tg = tgroups[(event, matcher)]
        if (event, matcher) not in pgroups:
            seg = tlines[tg["start"] : tg["end"]]
            if seg not in tail:
                tail.append(seg)
            continue
        th = next(x for x in tg["hooks"] if x[0] == h)
        seg = tlines[th[1] : th[2]]
        pg = pgroups[(event, matcher)]
        pos = pg["end"]
        if after is not None:
            for v, s, e in pg["hooks"]:
                if v == after:
                    pos = e
            for v, _, p, _ in inserts:
                if v == after:
                    pos = p
        inserts.append((h, seg, pos, len(inserts)))
    out = list(lines)
    # 同じ所に足すものは、あとのものから入れて、テンプレートの順に並べる
    for _, seg, pos, _ in sorted(inserts, key=lambda x: (x[2], x[3]), reverse=True):
        out[pos:pos] = [""] + seg
    while out and not out[-1].strip():
        out.pop()
    for seg in tail:
        out += [""] + seg
    result = "\n".join(out) + "\n"
    got = tomllib.loads(result)
    if got.get("hooks") != expected or {k: v for k, v in got.items() if k != "hooks"} != {k: v for k, v in proj.items() if k != "hooks"}:
        return None, [], conflicts + ["config.toml: hooks の項目を文として足せない（手で足す）"]
    return result, describe(added), conflicts


# ---- AGENTS.md は、足す候補を返すだけで書き換えない


def sections(text):
    out, name = {}, ""
    out[name] = []
    for line in text.split("\n"):
        if line.startswith("# "):
            name = line[2:].strip()
            out[name] = [line]
        else:
            out[name].append(line)
    return out


def agents_candidates(path, keep):
    tpl = sections(read(os.path.join(TEMPLATE, "AGENTS.md")))
    if not os.path.isfile(path):
        return []
    proj = sections(read(path))
    out = []
    for name, lines in tpl.items():
        if name in keep or (name == "" and not any(x.strip() for x in lines)):
            continue
        if name not in proj:
            out.append({"節": name, "足す節": "\n".join(lines).strip()})
            continue
        have = {x.strip() for x in proj[name]}
        missing = [x for x in lines[1:] if x.strip() and x.strip() not in have]
        if missing:
            out.append({"節": name, "足す行": missing, "プロジェクトの節": "\n".join(proj[name]).strip()})
    return out


# ---- まとめ


def plan(workspace, name, keep):
    p = os.path.join(workspace, name)
    r = {"プロジェクト": name}
    r["clone するスキル"] = [skill_name(u) for u in skill_urls() if not os.path.exists(os.path.join(p, ".agents", "skills", skill_name(u)))]
    r[".env に足すキー"] = [k for k, _ in env_additions(os.path.join(p, ".env"))]
    _, r["settings.json に足す項目"], c1 = merge_settings(os.path.join(p, ".claude", "settings.json"))
    _, r["config.toml に足す項目"], c2 = merge_config(os.path.join(p, ".codex", "config.toml"))
    copy, differ = [], c1 + c2
    for rel in template_files():
        if rel in MERGED and os.path.exists(os.path.join(p, rel)):
            continue
        if rel == ".env.example":
            continue
        dst = os.path.join(p, rel)
        if not os.path.exists(dst):
            copy.append(rel)
        elif read(dst) != read(os.path.join(TEMPLATE, rel)):
            differ.append(rel)
    for d in ("_archived", ".claude/skills"):
        if not os.path.exists(os.path.join(p, d)):
            copy.append(d)
    r["写すもの"] = copy
    r["テンプレートと違うもの"] = differ
    r["AGENTS.md に足す候補"] = agents_candidates(os.path.join(p, "AGENTS.md"), keep)
    return r


def link_skills(p):
    p = os.path.normpath(os.path.abspath(p))
    link, target = os.path.join(p, ".claude", "skills"), os.path.join(p, ".agents", "skills")
    os.makedirs(os.path.dirname(link), exist_ok=True)
    if os.name == "nt":
        # ジャンクションにする。管理者権限も開発者モードも要らない。cmd は / 区切りのパスを読めない
        r = subprocess.run(["cmd", "/c", "mklink", "/J", link, target], capture_output=True)
        if r.returncode != 0:
            raise OSError(r.stderr.decode("cp932", "replace").strip() or f"mklink の終了コード {r.returncode}")
    else:
        os.symlink("../.agents/skills", link)


def apply(workspace, name):
    p = os.path.join(workspace, name)
    done, failed = [], []
    env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
    for u in skill_urls():
        n = skill_name(u)
        if os.path.exists(os.path.join(p, ".agents", "skills", n)):
            continue
        ok = subprocess.run(["git", "clone", "--quiet", u, os.path.join(p, ".agents", "skills", n)], env=env, stdin=subprocess.DEVNULL).returncode == 0
        (done if ok else failed).append(f"clone: {n}")
    adds = env_additions(os.path.join(p, ".env"))
    if adds:
        path = os.path.join(p, ".env")
        text = read(path) if os.path.isfile(path) else ""
        lines = [""]
        empty = []
        for k, comments in adds:
            v = env_value(k)
            if not v:
                empty.append(k)
            lines += comments + [f"{k}={v}"]
        write(path, text.rstrip("\n") + "\n" + "\n".join(lines) + "\n")
        done.append(".env: " + "・".join(k for k, _ in adds) + (f"（値が無いキー: {'・'.join(empty)}）" if empty else ""))
    for rel, merge in ((".claude/settings.json", merge_settings), (".codex/config.toml", merge_config)):
        path = os.path.join(p, rel)
        try:
            result, added, conflicts = merge(path)
        except (ValueError, tomllib.TOMLDecodeError) as e:
            failed.append(f"{rel}: 読めない（{e}）")
            continue
        if result is not None:
            write(path, result)
            done.append(f"{rel}: {len(added)}項目を足した")
        failed += [x for x in conflicts if "足せない" in x]
    for rel in template_files():
        if rel == ".env.example" or os.path.exists(os.path.join(p, rel)):
            continue
        os.makedirs(os.path.dirname(os.path.join(p, rel)), exist_ok=True)
        shutil.copy2(os.path.join(TEMPLATE, rel), os.path.join(p, rel))
        done.append(f"写した: {rel}")
    if not os.path.exists(os.path.join(p, "_archived")):
        os.makedirs(os.path.join(p, "_archived"))
        done.append("置いた: _archived/")
    if not os.path.exists(os.path.join(p, ".claude", "skills")):
        try:
            link_skills(p)
            done.append("置いた: .claude/skills")
        except (OSError, subprocess.CalledProcessError) as e:
            failed.append(f".claude/skills: リンクを張れない（{e}）")
    return {"プロジェクト": name, "したこと": done, "できなかったこと": failed}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("check", "apply"):
        print(__doc__, file=sys.stderr)
        return 2
    mode, workspace, rest = args[0], args[1], args[2:]
    keep, only = [], []
    while rest:
        flag = rest.pop(0)
        if flag == "--keep-section" and rest and mode == "check":
            keep.append(rest.pop(0))
        elif flag == "--project" and rest and mode == "apply":
            only.append(rest.pop(0))
        else:
            print(f"知らない引数です: {flag}", file=sys.stderr)
            return 2
    if not os.path.isdir(workspace):
        print(f"作る場所がありません: {workspace}", file=sys.stderr)
        return 1
    names = projects(workspace, only)
    if mode == "check":
        print(json.dumps([plan(workspace, n, keep) for n in names], ensure_ascii=False, indent=2))
        return 0
    results = [apply(workspace, n) for n in names]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if any(r["できなかったこと"] for r in results) else 0


sys.exit(main())
