#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把配图按「节」插入各篇 md：图放在该节（时间区间包含抽帧时刻）末尾。

用法：python insert.py [--dry]
"""
import os, re, sys, json
import plan3

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PICKED = os.path.join(os.path.dirname(os.path.abspath(__file__)), "picked.json")
BESTSEC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bestsec.json")
CAPS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "caps.json")
HEAD = re.compile(r"^(#{2,4})\s+(.*)$")
TRANGE = re.compile(r"[（(]\s*(?:约\s*)?(\d{1,2}:\d{2}(?::\d{2})?)\s*[–—\-~～]\s*(\d{1,2}:\d{2}(?::\d{2})?)")

DUR = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "durations.json"),
                    encoding="utf-8")) if os.path.exists(os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "durations.json")) else []

MD = {
    "h01": "历史专题/geopolitics-lecture-notes/lectures/01-iran.md",
    "h02": "历史专题/geopolitics-lecture-notes/lectures/02-japan.md",
    "h03": "历史专题/geopolitics-lecture-notes/lectures/03-russia-ukraine.md",
    "h04": "历史专题/geopolitics-lecture-notes/lectures/04-immigration-and-whites.md",
    "h05": "历史专题/geopolitics-lecture-notes/lectures/05-midterms.md",
    "h06": "历史专题/geopolitics-lecture-notes/lectures/06-france.md",
    "h07": "历史专题/geopolitics-lecture-notes/lectures/07-post-midterms-two.md",
    "b03": "投资行为学/investor-behavior-notes/03-A股市场回顾2009-2026-涅槃之路.md",
    "b08": "投资行为学/investor-behavior-notes/08-A股市场回顾下-潮起潮落研鉴时代.md",
    "b13": "投资行为学/investor-behavior-notes/13-投资行为决策解析-四类心理偏差.md",
    "b18": "投资行为学/investor-behavior-notes/18-知易行难-四类心理偏好.md",
    "b23": "投资行为学/investor-behavior-notes/23-那些非理性时刻-市场异象与因子模型.md",
    "b28": "投资行为学/investor-behavior-notes/28-神奇的日历效应-市场的时间密码.md",
    "p01": "政策与理论/policy-theory-notes/lectures/01-five-year-plans.md",
    "p02": "政策与理论/policy-theory-notes/lectures/02-state-owned-economy.md",
    "p03": "政策与理论/policy-theory-notes/lectures/03-century-change.md",
    "p04": "政策与理论/policy-theory-notes/lectures/04-effective-market-1.md",
    "p05": "政策与理论/policy-theory-notes/lectures/05-effective-market-2.md",
    "p06": "政策与理论/policy-theory-notes/lectures/06-china-collapse.md",
    "t01": "新技术新产业/tech-industry-notes/lectures/01-ai-evolution.md",
    "t02": "新技术新产业/tech-industry-notes/lectures/02-semiconductors.md",
    "t03": "新技术新产业/tech-industry-notes/lectures/03-commercial-space.md",
    "t04": "新技术新产业/tech-industry-notes/lectures/04-waic-ai.md",
    "m01": "宏观与市场/macro-market-notes/lectures/01-where-did-bad-news-go.md",
    "m02": "宏观与市场/macro-market-notes/lectures/02-japan-lesson.md",
    "m03": "宏观与市场/macro-market-notes/lectures/03-market-divergence.md",
    "m04": "宏观与市场/macro-market-notes/lectures/04-red-flag.md",
    "m05": "宏观与市场/macro-market-notes/lectures/05-inflation.md",
    "m06": "宏观与市场/macro-market-notes/lectures/06-observation.md",
    "m07": "宏观与市场/macro-market-notes/lectures/07-cognition-and-market.md",
}


def to_sec(t, mode="ss"):
    p = [int(x) for x in t.split(":")]
    if len(p) == 3:
        return p[0] * 3600 + p[1] * 60 + p[2]
    total = p[0] * 60 + p[1]
    return total * 60 if mode == "hm" else total


def pick_mode(lines, video_sec):
    """判断标题里的时间码是「分:秒」还是「时:分」：看哪种解释更贴合视频总长。"""
    mx = 0
    for line in lines:
        m = HEAD.match(line)
        if not m:
            continue
        for r in TRANGE.finditer(m.group(2)):
            for tok in (r.group(1), r.group(2)):
                p = [int(x) for x in tok.split(":")]
                if len(p) == 2:
                    mx = max(mx, p[0] * 60 + p[1])
    if not mx or not video_sec:
        return "ss"
    r_ss, r_hm = mx / video_sec, mx * 60.0 / video_sec
    return "hm" if abs(r_hm - 0.85) < abs(r_ss - 0.85) else "ss"


def heads(lines, mode="ss"):
    out = []
    for i, line in enumerate(lines):
        m = HEAD.match(line)
        if not m:
            continue
        ranges = []
        for r in TRANGE.finditer(m.group(2)):
            a, b = to_sec(r.group(1), mode), to_sec(r.group(2), mode)
            if b > a:
                ranges.append((a, b))
        out.append({"line": i, "lvl": len(m.group(1)), "title": m.group(2), "ranges": ranges})
    return out


def target_head(hs, sec):
    """时间区间包含 sec 的最深标题；否则取区间中点最接近的。"""
    hit = [h for h in hs if any(a <= sec < b for a, b in h["ranges"])]
    if not hit:      # 恰好落在全篇最后一节的收尾处
        hit = [h for h in hs if any(a <= sec <= b for a, b in h["ranges"])]
    if hit:
        return max(hit, key=lambda h: h["lvl"])
    best, bd = None, 1e9
    for h in hs:
        for a, b in h["ranges"]:
            d = 0 if a <= sec <= b else min(abs(sec - a), abs(sec - b))
            if d < bd:
                bd, best = d, h
    return best


def main():
    dry = "--dry" in sys.argv
    picked = json.load(open(PICKED, encoding="utf-8"))
    caps, skip = {}, set()
    if os.path.exists(CAPS):
        _c = json.load(open(CAPS, encoding="utf-8"))
        caps, skip = _c.get("caps", {}), set(_c.get("_skip", []))
    plan = plan3.DATA
    by_key = {}
    for r in picked:
        by_key.setdefault(r["key"], []).append(r)

    total = 0
    for key, rows in by_key.items():
        mdrel = MD[key]
        mdp = os.path.join(ROOT, mdrel)
        lines = open(mdp, encoding="utf-8").read().split("\n")
        vname = os.path.basename(plan[key]["video"])
        vsec = next((r["min"] * 60 for r in DUR if r["file"] == vname and r["min"]), 0)
        mode = pick_mode(lines, vsec)
        hs = heads(lines, mode)
        inserts = []          # (line_index, order, text)
        for r in rows:
            if r["name"] in skip:
                continue
            cap = caps.get(r["name"]) or r["cap"]
            fig = os.path.join(ROOT, r["path"])
            if not os.path.exists(fig):
                print("MISSING FIG", r["path"])
                continue
            if r["name"] + ".jpg" in "\n".join(lines):
                print("  skip (exists)", r["name"])
                continue
            spec = next(i for i in plan[key]["items"] if i["name"] == r["name"])
            h = target_head(hs, spec["a"])
            if h is None:
                print("  no head", r["name"])
                continue
            end = len(lines)
            for h2 in hs:
                if h2["line"] > h["line"] and h2["lvl"] <= h["lvl"]:
                    end = h2["line"]
                    break
            j = end - 1
            while j > h["line"] and (lines[j].strip() == "" or lines[j].strip() == "---"):
                j -= 1
            rel = os.path.relpath(fig, os.path.dirname(mdp)).replace("\\", "/")
            block = "\n\n![图｜%s](%s)" % (cap, rel)
            inserts.append((j + 1, len(inserts), block, r["name"], h["title"][:28]))
        inserts.sort(key=lambda x: (-x[0], x[1]))
        for pos, _, block, name, title in inserts:
            lines.insert(pos, block)
            print("  %-24s -> %s" % (name, title))
        total += len(inserts)
        if not dry and inserts:
            open(mdp, "w", encoding="utf-8").write("\n".join(lines))
    print("\n插入 %d 张%s" % (total, "（dry run）" if dry else ""))


if __name__ == "__main__":
    main()
