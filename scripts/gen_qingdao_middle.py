#!/usr/bin/env python3
"""生成 data/editions/qingdao-math-middle.json（青岛版初中数学 63制 落点映射）。

输入：scripts/qd_middle_map.py 的 MAPPING（id -> (grade, term, unit, chapter|None, seq)）
     + data/topics.json（校验 id 存在且为初中数学）
     + scratch 的青岛版目录（排序用；没有时退化为按 (grade, term, unit, seq) 排）。
输出：data/editions/qingdao-math-middle.json（条目按青岛版教学顺序书写）。

运行：python3 scripts/gen_qingdao_middle.py   （在仓库根目录）
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from qd_middle_map import MAPPING  # noqa: E402

TOC_CANDIDATES = [
    os.path.join(ROOT, "docs/qingdao-middle-toc-63.json"),
]


def load_toc():
    for p in TOC_CANDIDATES:
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
    return None


def main():
    with open(os.path.join(ROOT, "data/topics.json"), encoding="utf-8") as f:
        t = json.load(f)
    topics = t["topics"] if isinstance(t, dict) and "topics" in t else t
    by_id = {x["id"]: x for x in topics if str(x["id"]).startswith("cnm_") and x.get("grade") in (7, 8, 9)}

    missing = [k for k in MAPPING if k not in by_id]
    uncovered = [k for k in by_id if k not in MAPPING]
    if missing:
        sys.exit(f"MAPPING 里有 {len(missing)} 个 id 不在初中数学知识点里（编造?）: {missing[:5]}")
    if uncovered:
        print(f"WARN: {len(uncovered)} 个初中知识点没落点: {uncovered[:5]}", file=sys.stderr)

    # 单元序号表（用于排序）：从 toc 提取 (grade, term) -> [unit 字符串...]；没有 toc 就按出现顺序
    unit_rank = {}
    toc = load_toc()
    if toc:
        for vol in toc["volumes"]:
            g, tm = vol["grade"], vol["term"]
            unit_rank[(g, tm)] = {}
            for idx, ch in enumerate(vol["chapters"]):
                # toc 的章名形如 "第8章 角"；unit 字符串形如 "八 角"
                title = ch[0].split(" ", 1)[1] if " " in ch[0] else ch[0]
                num_cn = {"1": "一", "2": "二", "3": "三", "4": "四", "5": "五", "6": "六",
                          "7": "七", "8": "八", "9": "九", "10": "十", "11": "十一",
                          "12": "十二", "13": "十三", "14": "十四"}
                chap_no = ch[0].split("第")[1].split("章")[0]
                unit_rank[(g, tm)][f'{num_cn.get(chap_no, chap_no)} {title}'] = idx
    else:
        print("WARN: 没找到青岛版目录文件，排序退化为 (grade, term, seq)", file=sys.stderr)

    def order_key(item):
        kid, (g, tm, unit, chap, seq) = item
        rank = unit_rank.get((g, tm), {}).get(unit, 999)
        return (g, tm, rank, seq)

    entries = {}
    for kid, (g, tm, unit, chap, seq) in sorted(MAPPING.items(), key=order_key):
        e = {"grade": g, "term": tm, "unit": unit}
        if chap:
            e["chapter"] = chap
        entries[kid] = e

    out = {
        "version": "qingdao",
        "subject": "math",
        "stage": "middle",
        "label": "青岛版（青岛出版社）数学 · 初中（六三制）",
        "status": "draft",
        "source": "对照依据：青岛版初中数学（六三制）七上至九下共 6 册教材目录（第1章~第8章连续编号），取自教材 PDF（ChinaTextbook 仓库：TapXWorld/ChinaTextbook 初中/数学/青岛版-青岛出版社，青岛出版社 2012–2014 年版）。知识点为本站人教版初中数学 315 个，按内容就近落到青岛版单元/节；青岛版与人教册次错位较大（如整式乘除在七下、一次函数在八下、相似在九上），落点以青岛版教学顺序为准。2026-11-29 深度复核：6 组内容校对（对照教材全文）+ 5 轮规则审计，修正 9 条单元级错位与 18 条节名；约 20 个人教专属栏目知识点（「综合与实践」课题、四分位数/箱线图、进位制等）青岛版无对应专题，按就近单元落点并在此留痕。",
        "contributor": "李彦明（本镜像）",
        "note": "六三制初中（七、八、九年级）；青岛本地实行五四制，本站知识点按六三制年级组织，五四制读者请以册次对照。",
        "entries": entries,
    }
    dest = os.path.join(ROOT, "data/editions/qingdao-math-middle.json")
    with open(dest, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print(f"WROTE {dest}  entries={len(entries)}")
    # 分布统计
    from collections import Counter
    dist = Counter(f"{g}{['','上','下'][0]}{'上' if tm == 1 else '下'}" for g, tm, _, _, _ in MAPPING.values())
    for k in sorted(dist):
        print(f"  {k}: {dist[k]}")


if __name__ == "__main__":
    main()
