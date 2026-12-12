#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""读取项目内全部视频的真实时长，输出 JSON 供核对。

用法：python probe.py       -> _work/build/durations.json
"""
import os, json, glob
import av

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "durations.json")

VIDEO_EXT = (".mp4", ".mov", ".mkv", ".flv", ".ts")


def duration_min(path):
    try:
        with av.open(path) as c:
            if c.duration:
                sec = c.duration / 1e6
            else:
                vs = c.streams.video[0]
                sec = float(vs.duration * vs.time_base) if vs.duration else 0.0
    except Exception as e:  # noqa
        return None, str(e)
    return round(sec / 60.0, 1), None


def main():
    rows = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "node_modules", ".workbuddy")]
        for fn in sorted(filenames):
            if not fn.lower().endswith(VIDEO_EXT):
                continue
            p = os.path.join(dirpath, fn)
            mins, err = duration_min(p)
            rows.append({
                "file": fn,
                "rel": os.path.relpath(p, ROOT),
                "size_mb": round(os.path.getsize(p) / 1048576.0, 1),
                "min": mins,
                "err": err,
            })
            print("%7s  %6.1fMB  %s" % (("%.1f" % mins) if mins else "??", os.path.getsize(p) / 1048576.0, fn))
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print("\n共 %d 个视频 -> %s" % (len(rows), OUT))


if __name__ == "__main__":
    main()
