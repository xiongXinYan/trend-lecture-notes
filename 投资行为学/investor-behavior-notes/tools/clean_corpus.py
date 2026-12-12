#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 raw/*.jsonl 转写结果清洗为可读的纯文本（去广告噪声、合并碎句）。

作者：小浣熊肖恩 ｜ 许可：MIT-0
"""
from __future__ import annotations

import glob
import json
import os
import re

NOISE = re.compile(r"请不吝点赞|订阅 转发 打赏|中文字幕志愿者|明镜与点点")
SHORT_NOISE = 6


def ts(sec: float) -> str:
    s = int(sec)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def clean(path: str) -> tuple[str, dict]:
    recs = [json.loads(l) for l in open(path, encoding="utf-8")]
    out = []
    dropped = 0
    chars = 0
    for r in recs:
        t = r["text"].strip()
        t = NOISE.sub("", t).strip()
        if len(t) < SHORT_NOISE:
            dropped += 1
            continue
        out.append(f"[{ts(r['start'])}] {t}")
        chars += len(t)
    meta = {"segments_raw": len(recs), "segments_kept": len(out),
            "dropped": dropped, "chars": chars,
            "minutes": round(recs[-1]["end"] / 60, 1) if recs else 0}
    return "\n".join(out) + "\n", meta


def main() -> int:
    root = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    raw = os.path.join(root, "raw")
    corp = os.path.join(root, "corpus")
    os.makedirs(corp, exist_ok=True)
    report = []
    for f in sorted(glob.glob(os.path.join(raw, "*.jsonl"))):
        stem = os.path.splitext(os.path.basename(f))[0]
        text, meta = clean(f)
        dst = os.path.join(corp, stem + ".txt")
        with open(dst, "w", encoding="utf-8") as g:
            g.write(text)
        report.append({"file": stem, **meta})
        print(f"{stem[:34]:36s} segs {meta['segments_kept']:4d} chars {meta['chars']:6d} "
              f"min {meta['minutes']:6.1f} drop {meta['dropped']}")
    with open(os.path.join(corp, "_corpus-report.json"), "w", encoding="utf-8") as g:
        json.dump(report, g, ensure_ascii=False, indent=2)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
