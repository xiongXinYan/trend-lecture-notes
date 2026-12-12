#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""移除笔记中的「整理 / 版本 / 许可」类署名元信息。

处理对象：
  1. md 中以 ">" 开头、含「整理：」或「版本 x.x ｜ 许可」的引用行；
  2. md 文末裸的「整理：xxx ｜ 版本 x.x」段落（连同其前的 --- 分隔线）；
  3. notebook.json 的 editor 键；
  4. report.html 中同款 blockquote / 页眉署名。

用法：python meta_clean.py [--dry]
"""
import os, re, sys, json, glob

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DRY = "--dry" in sys.argv

META_PAT = re.compile(r"整理\s*[:：].*?(版本|许可)|版本\s*\d+(\.\d+)?\s*[｜|].*?许可")


def clean_md(text):
    lines = text.split("\n")
    out, removed = [], 0
    i = 0
    while i < len(lines):
        s = lines[i]
        st = s.strip()
        if st.startswith(">") and META_PAT.search(st):
            removed += 1
            i += 1
            continue
        if re.match(r"^整理\s*[:：].*版本", st) or re.match(r"^整理\s*[:：]\s*\S+\s*[｜|]\s*版本", st):
            removed += 1
            # 若上面是 --- 分隔线，一并去掉
            while out and out[-1].strip() in ("", "---"):
                out.pop()
            i += 1
            continue
        out.append(s)
        i += 1
    new = "\n".join(out)
    new = re.sub(r"\n{3,}", "\n\n", new)
    return new, removed


def main():
    changed = []
    # 1) md
    for p in glob.glob(os.path.join(ROOT, "**", "*.md"), recursive=True):
        if "_work" in p or ".workbuddy" in p:
            continue
        raw = open(p, encoding="utf-8").read()
        new, n = clean_md(raw)
        if n:
            changed.append((os.path.relpath(p, ROOT), n))
            if not DRY:
                open(p, "w", encoding="utf-8").write(new)
    # 2) notebook.json editor
    for p in glob.glob(os.path.join(ROOT, "**", "notebook.json"), recursive=True):
        if "_work" in p:
            continue
        cfg = json.load(open(p, encoding="utf-8"))
        if "editor" in cfg:
            cfg.pop("editor")
            changed.append((os.path.relpath(p, ROOT), 1))
            if not DRY:
                json.dump(cfg, open(p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    # 3) report.html
    for p in glob.glob(os.path.join(ROOT, "投资行为学", "**", "report.html"), recursive=True):
        raw = open(p, encoding="utf-8").read()
        s = re.sub(r"<blockquote>(整理：小浣熊肖恩[^<]*)</blockquote>", "", raw)
        s = re.sub(r"整理：小浣熊肖恩\s*[｜|]\s*v?1\.0\s*[｜|]\s*MIT-0", "", s)
        s = re.sub(r"<br\s*/?>?\s*整理：[^<]*", "", s) if "整理：" in s else s
        if s != raw:
            changed.append((os.path.relpath(p, ROOT), 1))
            if not DRY:
                open(p, "w", encoding="utf-8").write(s)
    for rel, n in changed:
        print("%-60s -%d" % (rel, n))
    print("\n共 %d 个文件%s" % (len(changed), "（dry run）" if DRY else ""))


if __name__ == "__main__":
    main()
