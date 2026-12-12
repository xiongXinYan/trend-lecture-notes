#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""把已生成的配图拼成复核用 contact sheet（3×3，每格带编号与文件名）。

用法：python review.py   -> _work/qa/review/sheet_NN.jpg + 清单 review_index.json
"""
import os, json, glob
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUTDIR = os.path.join(ROOT, "_work", "qa", "review")
CW, CH, COLS = 396, 240, 3


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    picked = json.load(open(os.path.join(os.path.dirname(__file__), "picked.json"), encoding="utf-8"))
    picked.sort(key=lambda r: (r["key"], r["name"]))
    pages, manifest = [], []
    for start in range(0, len(picked), 9):
        batch = picked[start:start + 9]
        rows = (len(batch) + COLS - 1) // COLS
        sheet = Image.new("RGB", (CW * COLS, CH * rows), "white")
        d = ImageDraw.Draw(sheet)
        items = []
        for k, it in enumerate(batch):
            p = os.path.join(ROOT, it["path"])
            im = Image.open(p).convert("RGB")
            im.thumbnail((CW - 4, CH - 24))
            x, y = (k % COLS) * CW, (k // COLS) * CH
            sheet.paste(im, (x + 2, y + 22))
            lbl = "%02d %s" % (start + k + 1, it["name"])
            d.rectangle([x, y, x + CW - 1, y + 21], fill="#111111")
            d.text((x + 5, y + 5), lbl, fill="#ffffff")
            d.rectangle([x, y, x + CW - 1, y + CH - 1], outline="#999999")
            items.append({"no": start + k + 1, "key": it["key"], "name": it["name"], "cap": it["cap"]})
        n = start // 9 + 1
        out = os.path.join(OUTDIR, "sheet_%02d.jpg" % n)
        sheet.save(out, quality=90)
        pages.append(out)
        manifest.append({"sheet": os.path.relpath(out, ROOT), "items": items})
        print(out, len(batch))
    json.dump(manifest, open(os.path.join(OUTDIR, "review_index.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)
    print("共 %d 页 / %d 图" % (len(pages), len(picked)))


if __name__ == "__main__":
    main()
