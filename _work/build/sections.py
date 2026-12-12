#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""提取每篇笔记的章节及其标注的时间范围，供"按节配图"使用。

用法：python sections.py  -> 控制台打印
"""
import os, re, json, sys, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

HEAD = re.compile(r"^(#{2,3})\s+(.*)$")
TRANGE = re.compile(r"[（(]\s*(?:约\s*)?(\d{1,2}:\d{2}(?::\d{2})?)\s*[–—\-~～]\s*(\d{1,2}:\d{2}(?::\d{2})?)")


def to_sec(t):
    parts = [int(x) for x in t.split(":")]
    if len(parts) == 3:
        return parts[0] * 3600 + parts[1] * 60 + parts[2]
    return parts[0] * 60 + parts[1]


def parse(md):
    secs = []
    cur = None
    for line in md.split("\n"):
        m = HEAD.match(line)
        if m:
            cur = {"lvl": len(m.group(1)), "title": m.group(2).strip(), "ranges": []}
            for r in TRANGE.finditer(m.group(2)):
                a, b = to_sec(r.group(1)), to_sec(r.group(2))
                if b > a:
                    cur["ranges"].append((a, b))
            if cur["ranges"]:
                secs.append(cur)
        # 只在标题行取时间范围，正文里的时间引用不参与
    return secs


def main():
    files = []
    files += glob.glob(os.path.join(ROOT, "历史专题/geopolitics-lecture-notes/lectures/*.md"))
    files += glob.glob(os.path.join(ROOT, "政策与理论/policy-theory-notes/lectures/*.md"))
    files += glob.glob(os.path.join(ROOT, "新技术新产业/tech-industry-notes/lectures/*.md"))
    files += glob.glob(os.path.join(ROOT, "宏观与市场/macro-market-notes/lectures/*.md"))
    files += [p for p in glob.glob(os.path.join(ROOT, "投资行为学/investor-behavior-notes/*.md"))
              if re.match(r"\d{2}-", os.path.basename(p)) and not os.path.basename(p).startswith("00")]
    out = {}
    for p in sorted(files):
        rel = os.path.relpath(p, ROOT).replace("\\", "/")
        md = open(p, encoding="utf-8").read()
        secs = parse(md)
        out[rel] = secs
        print("\n== %s  (%d 节带时间)" % (rel, len(secs)))
        for s in secs:
            a, b = s["ranges"][0]
            print("  %s %-46s %d-%d" % ("###" if s["lvl"] == 3 else "## ", s["title"][:46], a, b))
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "sections.json"),
                        "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
