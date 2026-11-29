#!/usr/bin/env python3
"""把 6 个内容复核子代理的 audit_out_*.json 应用到 scripts/qd_middle_map.py 的 MAPPING。

- moves：改单元（unit）与节（chapter），seq 保留原值
- refines：只补准节名
- flags：只打印，人工看
应用前做白名单校验：to_unit 必须是目标册目录里的精确单元串；to_chapter 必须是该单元里的节名（或 null）。
不合法的条目跳过并报告，不污染 MAPPING。
"""
import ast, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.expanduser("~/.hermes/cache/scratch/qdb-pdf")
MAP_PY = os.path.join(ROOT, "scripts/qd_middle_map.py")
GROUPS = ["7上", "7下", "8上", "8下", "9上", "9下"]

def load_mapping():
    src = open(MAP_PY, encoding="utf-8").read()
    i = src.index("_RAW = {")
    # _RAW 块结束于第一个独立成行的 "}"
    j = src.index("\n}\n", i) + 2
    block = src[i:j]
    tree = ast.parse(block)
    raw = ast.literal_eval(tree.body[0].value)
    return raw, i, j, src

def load_whitelist():
    num_cn = {str(i): n for i, n in enumerate(["零", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十", "十一", "十二", "十三", "十四"], 0)}
    toc = json.load(open(os.path.join(os.path.expanduser("~"), ".hermes/cache/scratch/qdb-pdf/qingdao-middle-toc.json"), encoding="utf-8"))
    wl = {}
    for v in toc["volumes"]:
        key = (v["grade"], v["term"])
        for ch in v["chapters"]:
            no = ch[0].split("第")[1].split("章")[0]
            title = ch[0].split(" ", 1)[1]
            wl.setdefault(key, {})[f"{num_cn.get(no, no)} {title}"] = ch[1]
    return wl

def main():
    raw, i, j, src = load_mapping()
    wl = load_whitelist()
    moves, refines, flags = {}, {}, []
    for g in GROUPS:
        p = os.path.join(BASE, f"audit_out_{g}.json")
        if not os.path.exists(p):
            print(f"WARN 缺 {p}", file=sys.stderr); continue
        d = json.load(open(p, encoding="utf-8"))
        for mv in d.get("moves", []):
            moves[mv["id"]] = mv
        for rf in d.get("refines", []):
            refines[rf["id"]] = rf
        for fl in d.get("flags", []):
            fl["group"] = g
            flags.append(fl)

    applied, skipped = 0, []
    for kid, mv in moves.items():
        cur = raw.get(kid)
        if cur is None:
            skipped.append((kid, "_RAW 里不存在")); continue
        g, t, unit, chap = cur
        to_u = mv["to_unit"].strip()
        hit = [k for k, units in wl.items() if to_u in units]
        if not hit:
            skipped.append((kid, f"to_unit 不在目录白名单: {to_u!r}")); continue
        kg, kt = hit[0]
        ok_chap = mv.get("to_chapter")
        if ok_chap:
            secs = wl[(kg, kt)][to_u]
            if ok_chap not in secs:
                skipped.append((kid, f"to_chapter {ok_chap!r} 不在 {to_u} 节名白名单")); continue
        new4 = (kg, kt, to_u, ok_chap)
        src2 = patch_line(src, kid, new4, keep_gtu=False)
        if src2 is None:
            skipped.append((kid, "行没匹配上")); continue
        src = src2; raw[kid] = new4; applied += 1
    for kid, rf in refines.items():
        cur = raw.get(kid)
        if cur is None:
            skipped.append((kid, "refine: 不存在")); continue
        g, t, unit, chap = cur
        ok_chap = rf.get("to_chapter")
        if ok_chap:
            secs = wl.get((g, t), {}).get(unit, [])
            if ok_chap not in secs:
                skipped.append((kid, f"refine: to_chapter {ok_chap!r} 不在 {unit} 节名白名单")); continue
        new4 = (g, t, unit, ok_chap)
        src2 = patch_line(src, kid, new4, keep_gtu=True)
        if src2 is None:
            skipped.append((kid, "refine 行没匹配上")); continue
        src = src2; raw[kid] = new4; applied += 1
    open(MAP_PY, "w", encoding="utf-8").write(src)
    print(f"APPLIED {applied}（moves {len(moves)} + refines {len(refines)}，跳过 {len(skipped)}）")
    for kid, why in skipped:
        print(f"  SKIP {kid}: {why}")
    print("FLAGS（人工看）:")
    for fl in flags:
        print(f"  [{fl['group']}] {fl['id']} {fl.get('issue','')[:80]}")

def patch_line(src, kid, new4, keep_gtu):
    """把 _RAW 里 kid 那一行的元组替换为 new4=(g,t,unit,chap)，保留行内注释。"""
    g, t, unit, chap = new4
    chap_lit = "None" if chap is None else json.dumps(chap, ensure_ascii=False)
    tup = f"({g}, {t}, {json.dumps(unit, ensure_ascii=False)}, {chap_lit})"
    m = re.search(rf'^[ ]*"{re.escape(kid)}"\s*:\s*\([^)]*\)\s*,?\s*(#.*)?$', src, re.M)
    if not m:
        return None
    comment = m.group(1) or ""
    return src[:m.start()] + f'    "{kid}": {tup},  {comment}'.rstrip() + "\n" + src[m.end():]

if __name__ == "__main__":
    main()
