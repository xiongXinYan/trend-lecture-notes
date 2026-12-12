#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""按清单抽帧、裁切、压缩，输出配图 JPG。

清单格式（_work/build/plan.json）：
{
  "h01": {"video": "5.…mp4", "figs": "历史专题/geopolitics-lecture-notes/figs",
          "items": [{"sec": 1207, "name": "h01-pre-revolution", "cap": "…"}, …]},
  …
}

用法：python pick.py [h01 …]
"""
import os, sys, json
import av
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot import detect_slide_box

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PLAN = os.path.join(os.path.dirname(os.path.abspath(__file__)), "plan.json")
MAXW = 1120
QUALITY = 66


def row_means(im):
    """每行的平均 RGB，用于检测顶部叠加的视频条。"""
    small = im.resize((64, im.size[1]), Image.BILINEAR).convert("RGB")
    px = small.load()
    W = 64
    rows = []
    for y in range(small.size[1]):
        r = g = b = 0
        for x in range(W):
            p = px[x, y]
            r += p[0]; g += p[1]; b += p[2]
        rows.append((r / W, g / W, b / W))
    return rows


def _segments(flags, min_len):
    """把布尔序列切成连续 True 段，返回 [(start, end)]（end 不含）。"""
    segs, start = [], None
    for i, v in enumerate(flags):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append((start, i))
            start = None
    if start is not None:
        segs.append((start, len(flags)))
    return [s for s in segs if s[1] - s[0] >= min_len]


def detect_slide_box2(im):
    """基于「非黑内容段」找幻灯片区域。

    录屏里幻灯片以外的部分是纯黑（黑边 / 间隙），幻灯片本身非黑。
    顶部叠加的讲师视频条虽然也非黑，但被一条黑间隙与幻灯片隔开，
    因此取最长连续非黑段即幻灯片（比 shot.detect_slide_box 的浅色判据稳健得多）。
    """
    g = im.convert("L").resize((160, 90), Image.BILINEAR)
    W, H = g.size
    px = g.load()
    rows = []
    for y in range(H):
        n = sum(1 for x in range(W) if px[x, y] > 24)
        rows.append(n / float(W) > 0.28)
    segs = _segments(rows, int(H * 0.25))
    if not segs:
        return None
    top, bottom = max(segs, key=lambda s: s[1] - s[0])
    cols = []
    for x in range(W):
        n = sum(1 for y in range(top, bottom) if px[x, y] > 24)
        cols.append(n / float(bottom - top) > 0.28)
    csegs = _segments(cols, int(W * 0.4))
    if csegs:
        left, right = max(csegs, key=lambda s: s[1] - s[0])
    else:
        left, right = 0, W

    def up(v, tot):
        return int(round(v * tot / float(H if tot is H else W)))

    sy = im.size[1] / float(H)
    sx = im.size[0] / float(W)
    box = (int(left * sx), int(top * sy), int(right * sx), int(bottom * sy))
    if box[3] - box[1] < im.size[1] * 0.35 or box[2] - box[0] < im.size[0] * 0.45:
        return None
    return box


def strip_top(im):
    """检测顶部叠加的讲师视频条（灰底/彩色，与下方幻灯片有明显水平分界），裁掉。"""
    import statistics
    H, W = im.size[1], im.size[0]
    rows = row_means(im)
    lo, hi = int(H * 0.08), int(H * 0.32)
    diffs = []
    for y in range(lo, hi):
        a, b = rows[y - 1], rows[y]
        diffs.append((abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])) / 3.0)
    if not diffs:
        return im, 0
    peak = max(diffs)
    y_peak = lo + diffs.index(peak)
    rest = []
    for y in range(int(H * 0.45), int(H * 0.95)):
        a, b = rows[y - 1], rows[y]
        rest.append((abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])) / 3.0)
    med_rest = statistics.median(rest) or 1e-6

    def lum(p):
        return (p[0] + p[1] + p[2]) / 3.0
    above = sum(lum(rows[y]) for y in range(max(0, y_peak - 8), max(1, y_peak))) / 8.0
    below = sum(lum(rows[y]) for y in range(y_peak, min(H, y_peak + 8))) / 8.0

    if peak >= 16 and peak >= 6.0 * med_rest and abs(above - below) >= 8:
        cut = y_peak + 2
        return im.crop((0, cut, W, H)), cut
    return im, 0


def pick_one(video, outdir, sec, name, extra_top=0.0):
    c = av.open(video)
    vs = c.streams.video[0]
    tb = float(vs.time_base)
    c.seek(int(sec / tb), stream=vs, backward=True)
    frame = None
    for f in c.decode(vs):
        if f.time is not None and f.time >= sec - 0.05:
            frame = f
            break
    c.close()
    if frame is None:
        raise RuntimeError("no frame at %s" % sec)
    im = frame.to_image().convert("RGB")
    W0, H0 = im.size
    box = detect_slide_box(im)
    full = box[0] <= 3 and box[1] <= 3 and box[2] >= W0 - 3 and box[3] >= H0 - 3
    im = im.crop(box)
    if extra_top > 0:
        im = im.crop((0, int(im.size[1] * extra_top), im.size[0], im.size[1]))
    cut = 0
    if full:                      # 检测失败、整帧当幻灯片时，才尝试剥掉顶部叠加的视频条
        im, cut = strip_top(im)
    if im.size[0] > MAXW:
        h = int(im.size[1] * MAXW / float(im.size[0]))
        im = im.resize((MAXW, h), Image.LANCZOS)
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, name + ".jpg")
    im.save(out, "JPEG", quality=QUALITY, optimize=True, subsampling=2)
    return out, im.size, box, cut


def main():
    best = {}
    bp = os.path.join(os.path.dirname(PLAN), "bestsec.json")
    if os.path.exists(bp):
        best = json.load(open(bp, encoding="utf-8"))
    plan = {}
    for mod in ("plan3",):
        try:
            m = __import__(mod)
        except ImportError:
            continue
        plan.update(m.DATA)
    keys = sys.argv[1:] or list(plan)
    rows = []
    for k in keys:
        spec = plan[k]
        video = os.path.join(ROOT, spec["video"])
        outdir = os.path.join(ROOT, spec["figs"])
        idxpath = os.path.join(ROOT, "_work", "qa", "survey", k, "index.json")
        idx = {}
        if os.path.exists(idxpath):
            idx = {f["i"]: f["sec"] for f in json.load(open(idxpath, encoding="utf-8"))}
        for it in spec["items"]:
            if it["name"] in best:
                if best[it["name"]]["sec"] is None:
                    print("%-4s        %-28s SKIP(no slide)" % (k, it["name"]))
                    continue
                sec = int(best[it["name"]]["sec"])
            elif "a" in it:
                sec = int(it["a"] + (it["b"] - it["a"]) * it.get("at", 0.5))
            elif "sec" in it:
                sec = int(it["sec"])
            else:
                sec = int(idx[it["idx"]])
            out, size, box, cut = pick_one(video, outdir, sec, it["name"], spec.get("extra_top", 0.0))
            kb = os.path.getsize(out) / 1024.0
            print("%-4s %6ds %-28s %-4dx%-4d top=%2d %5.0fKB  %s"
                  % (k, sec, it["name"], size[0], size[1], cut, kb, os.path.basename(out)))
            rows.append({"key": k, "sec": sec, "name": it["name"], "cap": it["cap"],
                         "path": os.path.relpath(out, ROOT), "kb": round(kb)})
    with open(os.path.join(os.path.dirname(PLAN), "picked.json"), "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print("\n%d 张，合计 %.1f MB" % (len(rows), sum(r["kb"] for r in rows) / 1024.0))


if __name__ == "__main__":
    main()
