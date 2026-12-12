#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""均匀抽帧 + 拼 contact sheet，用于人工挑选值得配图的幻灯片。

用法：
    python survey.py <视频> <输出目录> [帧数] [--nocrop]

输出：
    <输出目录>/sheet.jpg      4 列网格，每格左上角标注时间码
    <输出目录>/f_0001.jpg ... 单帧（已裁切幻灯片区域）
    <输出目录>/index.json     时间码清单
"""
import os, sys, json
import av
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot import detect_slide_box

CW, CH = 384, 216          # 单格尺寸
COLS = 4


def grab_all(video, outdir, n=24, crop=True, lead=60, tail=90):
    os.makedirs(outdir, exist_ok=True)
    frames = []
    with av.open(video) as c:
        vs = c.streams.video[0]
        tb = float(vs.time_base)
        total = (c.duration or 0) / 1e6
        if not total:
            total = float(vs.duration * vs.time_base)
        start, end = lead, max(lead + 600, total - max(tail, total * 0.10))
        step = (end - start) / float(n)
        for i in range(n):
            sec = start + step * i + step * 0.35
            c.seek(int(sec / tb), stream=vs, backward=True)
            frame = None
            for f in c.decode(vs):
                if f.time is not None and f.time >= sec - 0.05:
                    frame = f
                    break
            if frame is None:
                continue
            im = frame.to_image()
            if crop:
                im = im.crop(detect_slide_box(im))
            im = im.convert("RGB")
            p = os.path.join(outdir, "f_%04d.jpg" % (i + 1))
            im.save(p, quality=88)
            frames.append({"i": i + 1, "sec": int(sec), "w": im.size[0], "h": im.size[1], "path": p})
    return frames


def make_sheet(frames, out):
    if not frames:
        return None
    rows = (len(frames) + COLS - 1) // COLS
    sheet = Image.new("RGB", (CW * COLS, CH * rows), "white")
    d = ImageDraw.Draw(sheet)
    for k, fr in enumerate(frames):
        im = Image.open(fr["path"]).convert("RGB")
        im.thumbnail((CW - 4, CH - 22))
        x, y = (k % COLS) * CW, (k // COLS) * CH
        sheet.paste(im, (x + 2, y + 20))
        lbl = "#%02d %02d:%02d" % (fr["i"], fr["sec"] // 60, fr["sec"] % 60)
        d.rectangle([x, y, x + CW - 1, y + 19], fill="#111111")
        d.text((x + 4, y + 4), lbl, fill="#ffffff")
        d.rectangle([x, y, x + CW - 1, y + CH - 1], outline="#888888")
    sheet.save(out, quality=92)
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:]]
    crop = True
    if "--nocrop" in args:
        crop = False
        args.remove("--nocrop")
    video, outdir = args[0], args[1]
    n = int(args[2]) if len(args) > 2 else 24
    frames = grab_all(video, outdir, n=n, crop=crop)
    sheet = make_sheet(frames, os.path.join(outdir, "sheet.jpg"))
    with open(os.path.join(outdir, "index.json"), "w", encoding="utf-8") as f:
        json.dump(frames, f, ensure_ascii=False, indent=1)
    print("%d frames -> %s" % (len(frames), sheet))
