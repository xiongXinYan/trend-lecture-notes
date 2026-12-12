# -*- coding: utf-8 -*-
"""把已落地的配图从「整屏幻灯片」收紧到「有效信息区」。

做法：
1) 以画面边环的中位亮度当背景，算 ink mask；
2) 行/列投影切成「内容带（band）」，按间隙聚类；
3) 丢掉远离主内容、且又细又轻的孤立带（页码、页脚水印、播放器残留）；
4) 四周留少量呼吸边距后重裁。几乎没有留白可收时原样保留。

原图备份到 _work/figs_orig/，可随时回滚。

用法：
    python recrop.py --dry     只出报告，不动文件
    python recrop.py           执行重裁并覆盖 figs/*.jpg
"""
import os
import sys
import glob
import shutil

from PIL import Image
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
BACKUP = os.path.join(ROOT, "_work", "figs_orig")

PAD = 14          # 呼吸边距（像素）
INK = 26          # 与背景亮度差超过多少算内容
PROF = 0.004      # 行/列上内容像素占比阈值
MIN_GAIN = 0.10   # 至少省 10% 面积才值得裁
MIN_W = 0.50      # 裁完宽度不低于原宽 50%
MIN_H = 0.20      # 裁完高度不低于原高 20%
GAP_R = 0.020     # 行带合并间隙（占高比例）
GAP_C = 0.020     # 列带合并间隙（占宽比例）
DROP_H = 0.035    # 孤立带高度阈值（页面高占比）：页码 ~1.5%
DROP_W = 0.15     # 孤立带宽度阈值（页面宽占比）：页码 ~3%
DROP_SIZE = 0.14  # 列方向：孤立带小于主带的这个尺寸比例，且够轻，则丢弃
DROP_WEIGHT = 0.22


def bg_reference(a):
    h, w = a.shape
    ring = np.concatenate([a[:4].ravel(), a[-4:].ravel(),
                           a[:, :4].ravel(), a[:, -4:].ravel()])
    return float(np.median(ring))


def bands(prof, gap, thr=PROF):
    """把 1D 投影切成带，返回 [(start, end, weight)]，相邻带按 gap 合并。"""
    idx = np.where(prof > thr)[0]
    if not len(idx):
        return [(0, len(prof) - 1, 0.0)]
    out = []
    s = idx[0]
    prev = idx[0]
    for i in idx[1:]:
        if i - prev > gap:
            out.append((s, prev))
            s = i
        prev = i
    out.append((s, prev))
    return [(a, b, float(prof[a:b + 1].sum())) for a, b in out]


def keep_main(bs, total):
    """保留主带与它附近的大带，丢掉又细又轻的孤立带。"""
    bs = [b for b in bs if b[1] > b[0]]
    if not bs:
        return None
    main_i = max(range(len(bs)), key=lambda i: (bs[i][2], bs[i][1] - bs[i][0]))
    m = bs[main_i]
    mw = max(m[2], 1e-6)
    lo, hi = m[0], m[1]
    for i, b in enumerate(bs):
        if i == main_i:
            continue
        thin = (b[1] - b[0]) < total * DROP_SIZE
        light = b[2] < mw * DROP_WEIGHT
        if thin and light:
            continue                      # 页码、水印一类
        # 靠得近就合并，远也保留（可能是并列面板）
        lo = min(lo, b[0])
        hi = max(hi, b[1])
    return lo, hi


def strip_rules(ink):
    """把 1–3 像素粗、横贯画面的装饰横线从 mask 里去掉。

    这类「页脚分隔线」会把内容外框撑到整幅宽，是收紧裁切的主要障碍；
    而实心色块（图卡）虽然覆盖率也高，但连续几十行，不会被误删。
    """
    h, w = ink.shape
    dense = ink.mean(1) > 0.5
    out = ink.copy()
    i = 0
    while i < h:
        if not dense[i]:
            i += 1
            continue
        j = i
        while j + 1 < h and dense[j + 1]:
            j += 1
        if j - i + 1 <= 3:          # 细线：清掉
            out[i:j + 1] = False
        i = j + 1
    return out


def keep_rows(ink, gap):
    """行方向取内容带，剔掉「又矮又窄」的孤立带（页码、水印、播放器残留）。

    判据：高度 < 7% 画面 且 该带内内容横向跨度 < 30% 画面 —— 页码/水印符合，
    而图注来源行虽然矮，但一行字跨得很宽，会被保留。
    """
    h, w = ink.shape
    rp = ink.mean(1)
    bs = bands(rp, gap)
    if not bs:
        return None, None
    keep = []
    for a, b, wt in bs:
        hh = (b - a + 1) / float(h)
        cols = ink[a:b + 1].mean(0)
        idx = np.where(cols > PROF)[0]
        ww = (idx.max() - idx.min() + 1) / float(w) if len(idx) else 0.0
        if hh < DROP_H and ww < DROP_W:
            continue
        keep.append((a, b))
    if not keep:
        keep = [(bs[0][0], bs[-1][1])]
    return keep[0][0], keep[-1][1]


def content_box(im):
    g = np.asarray(im.convert("L"), dtype=np.int16)
    h, w = g.shape
    bg = bg_reference(g)
    ink = strip_rules(np.abs(g - bg) > INK)

    y0, y1 = keep_rows(ink, max(3, int(h * GAP_R)))
    if y0 is None:
        return 0, 0, w - 1, h - 1

    # 列方向只看选中的行，避免被远处页码拉宽
    cpb = ink[y0:y1 + 1].mean(0)
    cb = keep_main(bands(cpb, max(3, int(w * GAP_C))), w)
    x0, x1 = cb if cb else (0, w - 1)
    return x0, y0, x1, y1


def recrop(path, dry=False):
    im = Image.open(path).convert("RGB")
    w, h = im.size
    x0, y0, x1, y1 = content_box(im)

    nx0, ny0 = max(0, x0 - PAD), max(0, y0 - PAD)
    nx1, ny1 = min(w, x1 + PAD + 1), min(h, y1 + PAD + 1)
    nw, nh = nx1 - nx0, ny1 - ny0
    gain = 1.0 - (nw * nh) / float(w * h)

    if gain < MIN_GAIN or nw < w * MIN_W or nh < h * MIN_H:
        return None

    if not dry:
        os.makedirs(BACKUP, exist_ok=True)
        book = os.path.basename(os.path.dirname(os.path.dirname(path)))
        dst = os.path.join(BACKUP, book, os.path.basename(path))
        if not os.path.exists(dst):
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(path, dst)
        im.crop((nx0, ny0, nx1, ny1)).save(
            path, "JPEG", quality=68, optimize=True, subsampling=1)
    return (w, h), (nw, nh), gain


def main():
    dry = "--dry" in sys.argv
    paths = sorted(glob.glob(os.path.join(ROOT, "*", "*", "figs", "*.jpg")))
    rows, skip = [], 0
    for p in paths:
        r = recrop(p, dry)
        if r is None:
            skip += 1
            continue
        (ow, oh), (nw, nh), gain = r
        rows.append((gain, os.path.relpath(p, ROOT), ow, oh, nw, nh))

    rows.sort(reverse=True)
    for gain, rel, ow, oh, nw, nh in rows[:20]:
        print("  %-52s %dx%d -> %dx%d  省 %.0f%%" % (rel, ow, oh, nw, nh, gain * 100))
    print("裁切 %d / 原样 %d / 共 %d %s" %
          (len(rows), skip, len(paths), "（dry run）" if dry else ""))


if __name__ == "__main__":
    main()
