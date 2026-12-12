#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""清理 figs 目录里不再被引用的 JPG（上一版清单遗留）。

用法：python clean_figs.py [--apply]
"""
import os, sys, json, glob, re

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
APPLY = "--apply" in sys.argv
FIGDIRS = [
    "历史专题/geopolitics-lecture-notes/figs",
    "投资行为学/investor-behavior-notes/figs",
    "政策与理论/policy-theory-notes/figs",
    "新技术新产业/tech-industry-notes/figs",
    "宏观与市场/macro-market-notes/figs",
]


def referenced():
    names = set()
    for p in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
        if "_work" in p:
            continue
        txt = open(p, encoding="utf-8", errors="ignore").read()
        for m in re.finditer(r"\]\(([^)\s]*\.jpg)\)", txt):
            names.add(os.path.basename(m.group(1)))
    picked = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "picked.json"),
                            encoding="utf-8"))
    for r in picked:
        names.add(os.path.basename(r["path"]))
    return names


def main():
    keep = referenced()
    total = 0
    for d in FIGDIRS:
        p = os.path.join(ROOT, d)
        if not os.path.isdir(p):
            continue
        for f in sorted(os.listdir(p)):
            if not f.lower().endswith(".jpg"):
                continue
            if f in keep:
                continue
            fp = os.path.join(p, f)
            total += os.path.getsize(fp)
            print("DEL %-60s %5.0fKB" % (os.path.join(d, f), os.path.getsize(fp) / 1024.0))
            if APPLY:
                os.remove(fp)
    print("\n可删 %d 个文件 / %.1f MB%s" % (len([1]), total / 1048576.0, "" if APPLY else "（dry run）"))


if __name__ == "__main__":
    main()
