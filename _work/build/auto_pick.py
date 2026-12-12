#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""在每张图对应的时间区间内扫多个候选点，挑「最像幻灯片、最不像人脸」的一帧。

输出 bestsec.json：{name: sec 或 null}。null 表示该区间内没有可用幻灯片（跳过）。
"""
import os, sys, json
import av
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shot import detect_slide_box
import plan3

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "bestsec.json")
N = 12


def score(im):
    """越像幻灯片得分越高；人脸/纯色/黑屏得分低。"""
    g = im.convert("RGB").resize((240, 135), Image.BILINEAR)
    px = g.load()
    W, H = g.size
    light = skin = edge = 0
    n = 0
    prev_row = None
    for y in range(H):
        row = []
        for x in range(W):
            r, gg, b = px[x, y]
            n += 1
            lum = (r + gg + b) / 3.0
            if lum > 205:
                light += 1
            mx, mn = max(r, gg, b), min(r, gg, b)
            if r > 95 and gg > 40 and b > 20 and r > gg and r > b and r - mn > 15 and mx - mn > 20:
                skin += 1
            row.append(lum)
        if prev_row:
            edge += sum(abs(row[i] - prev_row[i]) for i in range(0, W, 2)) / (W / 2.0)
        prev_row = row
    light /= n
    skin /= n
    edge /= max(1, H - 1)
    return light * 1.0 + min(edge / 12.0, 1.0) * 0.75 - min(skin * 3.2, 1.0), light, skin, edge


def fingerprint(im):
    g = im.convert("L").resize((8, 8), Image.BILINEAR)
    px = g.load()
    vals = [px[x, y] for y in range(8) for x in range(8)]
    m = sum(vals) / 64.0
    return [1 if v > m else 0 for v in vals]


def fdist(a, b):
    return sum(1 for x, y in zip(a, b) if x != y)


def frame_score(video, sec):
    with av.open(video) as c:
        vs = c.streams.video[0]
        tb = float(vs.time_base)
        c.seek(int(sec / tb), stream=vs, backward=True)
        for f in c.decode(vs):
            if f.time is not None and f.time >= sec - 0.05:
                im = f.to_image()
                box = detect_slide_box(im)
                cr = im.crop(box)
                sc, light, skin, edge = score(cr)
                return {"score": sc, "light": light, "skin": skin, "edge": edge,
                        "fp": fingerprint(cr)}, cr.size
    return None, (0, 0)


def main():
    keys = sys.argv[1:] or list(plan3.DATA)
    out = {}
    if os.path.exists(OUT):
        out = json.load(open(OUT, encoding="utf-8"))
    for k in keys:
        spec = plan3.DATA[k]
        video = os.path.join(ROOT, spec["video"])
        seen = []
        for it in spec["items"]:
            a, b = it["a"], it["b"]
            cands = []
            for i in range(N):
                sec = int(a + (b - a) * (i + 0.5) / N)
                st, size = frame_score(video, sec)
                if st is None or size[0] < 600:
                    continue
                cands.append((sec, st))
            if not cands:
                continue
            min_skin = min(c[1]["skin"] for c in cands)
            # 同篇内去重：跳过与本篇已选图几乎一样的候选
            cands = [c for c in cands if all(fdist(c[1]["fp"], f) > 8 for f in seen)]
            if not cands:
                continue
            if min_skin < 0.04:      # 整段没有人脸特写：取信息量（边缘）最大的
                best, bs = max(cands, key=lambda c: c[1]["edge"])[0], 1.0
            else:
                b = max(cands, key=lambda c: c[1]["score"])
                best, bs = b[0], b[1]["score"]
            ok = bs >= 0.42
            if ok:
                seen.append(next(c[1]["fp"] for c in cands if c[0] == best))
            out[it["name"]] = {"sec": best if ok else None, "score": round(bs, 3), "key": k,
                               "a": a, "b": b}
            print("%-24s best=%s score=%.2f %s" % (it["name"], best, bs, "" if ok else "SKIP"))
    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
