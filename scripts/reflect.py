# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""プロジェクトのフォルダに、テンプレートと導入先の設定を反映する。新しく作ったフォルダの仕上げにも使う。

テンプレートは、このスキルの conventions/template/（hooks のスクリプト）。
導入先の設定は、置いたスキルで変わるので、このスキルを置いたプロジェクトのものを使う。
  skills.txt・.claude/settings.json・.codex/config.toml・AGENTS.md
.env には、プロジェクトに置いた各スキルの .env.example のキーを、値を空にして置く。値は写さない。

呼び方:
  uv run scripts/reflect.py check <作る場所>
  uv run scripts/reflect.py apply <作る場所> [--project <プロジェクト名>]...

AGENTS.md は、線（OWN_LINE の行）で上下に分ける。線より上は引き継ぎ、線より下はプロジェクト固有で引き継がない。

対象のプロジェクトは、<作る場所> の直下で `.agents/skills/` を持つフォルダ。名前が `.` か `_archived` で始まるものは見ない。

check : 何も書き換えず、プロジェクトごとに、足すものとぶつかるものを JSON で返す。
        AGENTS.md は、線より上だけを見比べ、写し元にあってプロジェクトに無い節と行を返す（書き換えない）。
        プロジェクトの AGENTS.md に線が無ければ、「テンプレートと違うもの」に出す。
apply : AGENTS.md と、テンプレートと中身が違うファイルを除き、足すものを足す。プロジェクトにあるものは消さず、書き換えない。
        - .env に、置いた各スキルの .env.example のキーのうち無いものを、値を空にして足す
        - .claude/settings.json と .codex/config.toml に、写し元にあって無い hooks の項目を、重複しないように足す。
          プロジェクトに無ければ、そのまま写す
        - AGENTS.md がプロジェクトに無ければ、写し元を写す。線より下は、節の見出しだけを写す。写し元に線が無ければ、写さない
        - skills.txt がプロジェクトに無ければ、そのまま写す。あって中身が違えば、check の「テンプレートと違うもの」に出し、書き換えない
        - テンプレートにあってプロジェクトに無いファイルと _archived/ を置く
        skills.txt のスキルの clone と .claude/skills のリンクは、apply ではしない。check の「置くスキル」と「張るリンク」を見て、
        スキルを置くアプリケーションスキルに頼む。.env のキーはスキルから取るので、スキルを置いてから apply する。
        1つでも失敗したら、終了コード1を返す。
"""
import json
import os
import re
import shutil
import sys
import tomllib

SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEMPLATE = os.path.join(SKILL, "conventions", "template")
# このスキルを置いたプロジェクトは、スキルのフォルダの2つ上（.agents/skills/ の親）。
# skills.txt・hooks の設定・AGENTS.md は、置いたスキルで変わる導入先の設定なので、
# スキルではなく、そのプロジェクトのものを使う
SOURCE = os.path.normpath(os.path.join(SKILL, "..", "..", ".."))
SKILLS_TXT = os.path.join(SOURCE, "skills.txt")
SOURCE_AGENTS = os.path.join(SOURCE, "AGENTS.md")
# AGENTS.md で、この行より下はプロジェクト固有として、写し元の中身を写さない
OWN_LINE = "<!-- ここから下はプロジェクト固有。新しいプロジェクトに引き継がない -->"
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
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
    if not os.path.isfile(SKILLS_TXT):
        return None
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


def env_additions(project):
    """プロジェクトに置いた各スキルの .env.example のキーのうち、プロジェクトの .env に無いものと、その上に置く見出し。
    同じキーが2つのスキルにあれば、名前順で先のスキルに置く。"""
    project_env = os.path.join(project, ".env")
    have = set(env_keys(read(project_env))) if os.path.isfile(project_env) else set()
    skills_dir = os.path.join(project, ".agents", "skills")
    out = []
    for skill in sorted(os.listdir(skills_dir)) if os.path.isdir(skills_dir) else []:
        example = os.path.join(skills_dir, skill, ".env.example")
        if not os.path.isfile(example):
            continue
        heading = [f"# ---- {skill}"]
        for key in env_keys(read(example)):
            if key in have:
                continue
            have.add(key)
            out.append((key, heading))
            heading = []
    return out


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
    tpl = json.loads(read(os.path.join(SOURCE, ".claude", "settings.json")))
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
    tpl_text = read(os.path.join(SOURCE, ".codex", "config.toml"))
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


def marked_lines(text):
    """行と、その行が節の見出し（`# ` で始まる行）かどうか。コードブロックの中の `# ` は見出しにしない。"""
    fence = None
    for line in text.split("\n"):
        m = FENCE.match(line)
        if m and fence is None:
            fence = m.group(1)
        elif m and m.group(1).startswith(fence) and not line.strip().strip(fence[0]):
            fence = None
        yield line, fence is None and line.startswith("# ")


def sections(text):
    out, name = {"": []}, ""
    for line, heading in marked_lines(text):
        if heading:
            name = line[2:].strip()
        out.setdefault(name, []).append(line)
    return out


def split_agents(text):
    """AGENTS.md を、線（OWN_LINE の行）の上（引き継ぐ）と下（プロジェクト固有）に分ける。線が無ければ、下は None。"""
    lines = text.split("\n")
    for i, line in enumerate(lines):
        if line.strip() == OWN_LINE:
            return "\n".join(lines[:i]), "\n".join(lines[i + 1 :])
    return text, None


def agents_problem():
    """写し元の AGENTS.md を使えないわけ。使えるなら None。線が無いと、固有の中身まで写るので使わない。"""
    if not os.path.isfile(SOURCE_AGENTS):
        return f"写し元が無い（{SOURCE_AGENTS}）"
    if split_agents(read(SOURCE_AGENTS))[1] is None:
        return f"写し元に、プロジェクト固有の線「{OWN_LINE}」が無い（{SOURCE_AGENTS}）"
    return None


def agents_source():
    """新しいプロジェクトに置く AGENTS.md。線より上はそのまま、下は節の見出しだけにする。"""
    upper, lower = split_agents(read(SOURCE_AGENTS))
    heads = [line for line, heading in marked_lines(lower) if heading]
    return "\n\n".join(x for x in [upper.strip("\n"), OWN_LINE, *heads] if x) + "\n"


def agents_candidates(path):
    """写し元の線より上にあって、プロジェクトの線より上に無い節と行。プロジェクトに線が無ければ、全体と見比べる。"""
    if not os.path.isfile(path):
        return []
    proj = sections(split_agents(read(path))[0])
    out = []
    for name, lines in sections(split_agents(read(SOURCE_AGENTS))[0]).items():
        if name == "" and not any(x.strip() for x in lines):
            continue
        if name not in proj:
            out.append({"節": name, "足す節": "\n".join(lines).strip()})
            continue
        have = {x.strip() for x in proj[name]}
        missing = [x for x in lines if x.strip() and x.strip() not in have]
        if missing:
            out.append({"節": name, "足す行": missing, "プロジェクトの節": "\n".join(proj[name]).strip()})
    return out


# ---- まとめ


def plan(workspace, name):
    p = os.path.join(workspace, name)
    r = {"プロジェクト": name}
    urls = skill_urls()
    if urls is None:
        r["置くスキル"] = []
        r["skills.txt が無い"] = os.path.normpath(SKILLS_TXT)
    else:
        r["置くスキル"] = [u for u in urls
                        if not any(os.path.lexists(os.path.join(p, ".agents", d, skill_name(u))) for d in ("skills", "repos"))]
    r[".env に足すキー"] = [k for k, _ in env_additions(p)]
    copy, differ, missing = [], [], []
    for rel, merge, key in ((".claude/settings.json", merge_settings, "settings.json に足す項目"),
                            (".codex/config.toml", merge_config, "config.toml に足す項目")):
        r[key] = []
        if not os.path.isfile(os.path.join(SOURCE, rel)):
            missing.append(rel)
        elif not os.path.exists(os.path.join(p, rel)):
            copy.append(rel)
        else:
            _, r[key], c = merge(os.path.join(p, rel))
            differ += c
    agents = os.path.join(p, "AGENTS.md")
    problem = agents_problem()
    if problem:
        missing.append(f"AGENTS.md: {problem}")
    elif not os.path.exists(agents):
        copy.append("AGENTS.md")
    elif split_agents(read(agents))[1] is None:
        differ.append("AGENTS.md（プロジェクト固有の線が無い）")
    if missing:
        r["写し元が無い"] = missing
    if urls is not None:
        dst = os.path.join(p, "skills.txt")
        if not os.path.exists(dst):
            copy.append("skills.txt")
        elif read(dst) != read(SKILLS_TXT):
            differ.append("skills.txt")
    for rel in template_files():
        dst = os.path.join(p, rel)
        if not os.path.exists(dst):
            copy.append(rel)
        elif read(dst) != read(os.path.join(TEMPLATE, rel)):
            differ.append(rel)
    if not os.path.exists(os.path.join(p, "_archived")):
        copy.append("_archived")
    r["写すもの"] = copy
    r["張るリンク"] = [] if os.path.lexists(os.path.join(p, ".claude", "skills")) else [".claude/skills"]
    r["テンプレートと違うもの"] = differ
    r["AGENTS.md に足す候補"] = [] if problem else agents_candidates(agents)
    return r


def apply(workspace, name):
    p = os.path.join(workspace, name)
    done, failed = [], []
    adds = env_additions(p)
    if adds:
        path = os.path.join(p, ".env")
        text = read(path) if os.path.isfile(path) else ""
        lines = [""] if text.strip() else []
        for k, comments in adds:
            lines += comments + [f"{k}="]
        write(path, (text.rstrip("\n") + "\n" if text.strip() else "") + "\n".join(lines) + "\n")
        done.append(".env に足したキー（値は空）: " + "・".join(k for k, _ in adds))
    for rel, merge in ((".claude/settings.json", merge_settings), (".codex/config.toml", merge_config)):
        path = os.path.join(p, rel)
        src = os.path.join(SOURCE, rel)
        if not os.path.isfile(src):
            failed.append(f"{rel}: 写し元が無い（{src}）")
            continue
        if not os.path.exists(path):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            shutil.copy2(src, path)
            done.append(f"写した: {rel}")
            continue
        try:
            result, added, conflicts = merge(path)
        except (ValueError, tomllib.TOMLDecodeError) as e:
            failed.append(f"{rel}: 読めない（{e}）")
            continue
        if result is not None:
            write(path, result)
            done.append(f"{rel}: {len(added)}項目を足した")
        failed += [x for x in conflicts if "足せない" in x]
    agents = os.path.join(p, "AGENTS.md")
    problem = agents_problem()
    if problem:
        failed.append(f"AGENTS.md: {problem}")
    elif not os.path.exists(agents):
        write(agents, agents_source())
        done.append("写した: AGENTS.md（プロジェクト固有の線より下は、見出しだけ）")
    skills_txt = os.path.join(p, "skills.txt")
    if not os.path.isfile(SKILLS_TXT):
        failed.append(f"skills.txt: 写し元が無い（{SKILLS_TXT}）")
    elif not os.path.exists(skills_txt):
        shutil.copy2(SKILLS_TXT, skills_txt)
        done.append("写した: skills.txt")
    for rel in template_files():
        if os.path.exists(os.path.join(p, rel)):
            continue
        os.makedirs(os.path.dirname(os.path.join(p, rel)), exist_ok=True)
        shutil.copy2(os.path.join(TEMPLATE, rel), os.path.join(p, rel))
        done.append(f"写した: {rel}")
    if not os.path.exists(os.path.join(p, "_archived")):
        os.makedirs(os.path.join(p, "_archived"))
        done.append("置いた: _archived/")
    return {"プロジェクト": name, "したこと": done, "できなかったこと": failed}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if len(args) < 2 or args[0] not in ("check", "apply"):
        print(__doc__, file=sys.stderr)
        return 2
    mode, workspace, rest = args[0], args[1], args[2:]
    only = []
    while rest:
        flag = rest.pop(0)
        if flag == "--project" and rest and mode == "apply":
            only.append(rest.pop(0))
        else:
            print(f"知らない引数です: {flag}", file=sys.stderr)
            return 2
    if not os.path.isdir(workspace):
        print(f"作る場所がありません: {workspace}", file=sys.stderr)
        return 1
    names = projects(workspace, only)
    if mode == "check":
        print(json.dumps([plan(workspace, n) for n in names], ensure_ascii=False, indent=2))
        return 0
    results = [apply(workspace, n) for n in names]
    print(json.dumps(results, ensure_ascii=False, indent=2))
    return 1 if any(r["できなかったこと"] for r in results) else 0


sys.exit(main())
