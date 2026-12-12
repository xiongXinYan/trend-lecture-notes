#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
从课程视频按时间点抽帧，并自动裁掉录屏上方的讲者视频框 / 左右黑边，
只保留幻灯片区域。

用法：
    python shot.py <视频文件> <输出目录> <秒> [秒 ...]

输出：<输出目录>/<秒>.png
"""
import os, sys
import av
from PIL import Image

def detect_slide_box(im):
    """自动探测幻灯片区域：找连续的白底/浅底行，去掉顶部视频框与左右黑边。"""
    g = im.convert("L")
    W, H = g.size
    px = g.load()

    def row_light_ratio(y, x0, x1, step=7):
        n = t = 0
        for x in range(x0, x1, step):
            t += 1
            if px[x, y] > 225:
                n += 1
        return n / max(1, t)

    # 顶部：从上往下，找第一处"整行大部分是浅色"
    top = 0
    for y in range(0, int(H * 0.45)):
        if row_light_ratio(y, int(W * 0.1), int(W * 0.9)) > 0.55:
            top = y
            break
    # 底部
    bottom = H
    for y in range(H - 1, int(H * 0.55), -1):
        if row_light_ratio(y, int(W * 0.1), int(W * 0.9)) > 0.55:
            bottom = y + 1
            break
    # 左右：在 top..bottom 之间找第一列/最后一列大部分浅色
    def col_light_ratio(x):
        n = t = 0
        for y in range(top, bottom, max(1, (bottom - top) // 60)):
            t += 1
            if px[x, y] > 225:
                n += 1
        return n / max(1, t)

    left, right = 0, W
    for x in range(0, int(W * 0.25)):
        if col_light_ratio(x) > 0.6:
            left = x
            break
    for x in range(W - 1, int(W * 0.75), -1):
        if col_light_ratio(x) > 0.6:
            right = x + 1
            break

    # 兜底：探测不到就按录屏常见布局裁
    if bottom - top < H * 0.35:
        top, bottom = int(H * 0.19), int(H * 0.99)
    if right - left < W * 0.5:
        left, right = int(W * 0.09), int(W * 0.92)
    return (left, top, right, bottom)


def grab(video, outdir, seconds, min_gap=0):
    os.makedirs(outdir, exist_ok=True)
    made = []
    c = av.open(video)
    vs = c.streams.video[0]
    tb = float(vs.time_base)
    for sec in sorted(seconds):
        sec = float(sec)
        c.seek(int(sec / tb), stream=vs, backward=True)
        frame = None
        for f in c.decode(vs):
            if f.time is None:
                continue
            if f.time >= sec - 0.05:
                frame = f
                break
        if frame is None:
            sys.stderr.write("no frame at %s\n" % sec)
            continue
        im = frame.to_image()
        box = detect_slide_box(im)
        crop = im.crop(box)
        out = os.path.join(outdir, "%d.png" % int(sec))
        crop.save(out)
        made.append((int(sec), out, crop.size, box))
        print("  %5ds -> %s  %s  box=%s" % (int(sec), out, crop.size, box))
    c.close()
    return made


if __name__ == "__main__":
    video, outdir = sys.argv[1], sys.argv[2]
    secs = [float(x) for x in sys.argv[3:]]
    grab(video, outdir, secs)
