#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""清理配图里的推广内容：二维码 / 加好友 / 群号水印。

背景：113 张配图里混进了 2 张带微信二维码的幻灯片、4 张带「趋势交流圈QQ:xxx」
斜向水印的幻灯片。处理方式：
- 二维码：裁掉二维码那一半，保留有信息的一侧；
- 水印：裁掉水印所在的底部条带（只丢页脚提示行）；
- 若同一张幻灯片在视频里另有「无二维码」的时刻，直接换用那一帧（b23）。
"""
import os
import sys

import av
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import pick  # noqa: E402  detect_slide_box / strip_top
import recrop  # noqa: E402  content_box

MARGIN = 14


def trim(im):
    """按内容外框裁一圈，留 MARGIN 呼吸边距。"""
    w, h = im.size
    x0, y0, x1, y1 = recrop.content_box(im)
    nx0, ny0 = max(0, x0 - MARGIN), max(0, y0 - MARGIN)
    nx1, ny1 = min(w, x1 + 15), min(h, y1 + 15)
    return im.crop((nx0, ny0, nx1, ny1))


def save(im, rel):
    p = os.path.join(ROOT, rel)
    im.convert("RGB").save(p, "JPEG", quality=66, optimize=True)
    return p, im.size, os.path.getsize(p)


def frame_at(video, sec):
    c = av.open(os.path.join(ROOT, video))
    vs = c.streams.video[0]
    c.seek(int(sec / vs.time_base), stream=vs, backward=True)
    got = None
    for f in c.decode(vs):
        if f.time is not None and f.time >= sec - 0.4:
            got = f
            break
    im = got.to_image().convert("RGB")
    c.close()
    return im


def slide_of(im):
    """整帧 -> 幻灯片区域（去掉顶部讲师条 / 黑边）。"""
    box = pick.detect_slide_box(im)
    w, h = im.size
    full = box[0] <= 3 and box[1] <= 3 and box[2] >= w - 3 and box[3] >= h - 3
    out = im.crop(box)
    if full:
        out, _ = pick.strip_top(out)
    return out


TASKS = []


def crop_existing(rel, box):
    """直接对现有配图再裁一刀。"""
    p = os.path.join(ROOT, rel)
    im = Image.open(p).convert("RGB")
    TASKS.append(("crop", rel, im.crop(box)))


def replace_from_video(rel, video, sec, extra_crop=None):
    im = slide_of(frame_at(video, sec))
    if extra_crop:
        im = im.crop(extra_crop)
    TASKS.append(("new", rel, im))


def main():
    dry = "--dry" in sys.argv

    # 1) 宏观 01《为什么会这样（二）》——右半幅整块是微信二维码（占 33%）
    crop_existing("宏观与市场/macro-market-notes/figs/m01-two-frames.jpg", (0, 0, 472, 583))

    # 2) 行为 23《我们做投资，做的是什么？》——同一页在 422 秒处是无二维码版本
    replace_from_video(
        "投资行为学/investor-behavior-notes/figs/b23-hundred.jpg",
        "23.【趋势知识圈儿】 2026年9月29日 那些非理性时刻.mov",
        422,
    )

    # 3) 技术 01《Ai进化》——整片带「趋势交流圈QQ:2767592718」水印
    #    这几张的水印压住页脚条带，按水印上边缘裁掉即可
    crop_existing("新技术新产业/tech-industry-notes/figs/t01-china-us.jpg", (0, 0, 942, 378))
    crop_existing("新技术新产业/tech-industry-notes/figs/t01-transformer.jpg", (0, 0, 1120, 356))
    crop_existing("新技术新产业/tech-industry-notes/figs/t01-five-layer.jpg", (0, 0, 940, 312))
    crop_existing("新技术新产业/tech-industry-notes/figs/t01-three-waves.jpg", (0, 150, 706, 434))

    for kind, rel, im in TASKS:
        out = trim(im) if kind == "crop" else trim(im)
        if dry:
            print("[dry] %-52s -> %dx%d" % (rel, *out.size))
            continue
        p, size, n = save(out, rel)
        print("%-52s %dx%d  %d KB" % (rel, size[0], size[1], n // 1024))

if __name__ == "__main__":
    main()
