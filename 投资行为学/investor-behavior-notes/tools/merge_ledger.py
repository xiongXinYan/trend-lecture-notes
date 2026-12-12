# -*- coding: utf-8 -*-
"""生成 evidence-ledger.json：quote 字段按时间码从转写原文自动抽取逐字片段。

- quote        : 该时间码对应转写段落的逐字片段（<=120 字），可核验
- summary      : 本笔记对该节点的改写式要点（非逐字）
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import build_ledger as P1  # noqa: E402
import _ledger_part2 as P2  # noqa: E402

ROWS = list(P1.DATA) + list(P2.DATA)
RAW = os.path.join(ROOT, "raw")


def load_raw(key: str):
    name = P1.F[key]
    stem = os.path.splitext(name)[0]
    path = os.path.join(RAW, stem + ".jsonl")
    recs = [json.loads(l) for l in open(path, encoding="utf-8")]
    return recs


def tc_to_sec(tc: str) -> int:
    parts = [int(x) for x in tc.split(":")]
    if len(parts) == 2:
        return parts[0] * 60 + parts[1]
    return parts[0] * 3600 + parts[1] * 60 + parts[2]


cache = {}
nodes = []
missing = []
for nid, title, src, key, tc, summary, conf in ROWS:
    if key not in cache:
        cache[key] = load_raw(key)
    sec = tc_to_sec(tc)
    # 取覆盖该时间码的段落（start <= sec < end），找不到则取最近的 start
    hit = None
    for r in cache[key]:
        if r["start"] <= sec <= r["end"] + 1:
            hit = r
            break
    if hit is None:
        hit = min(cache[key], key=lambda r: abs(r["start"] - sec))
        missing.append((nid, tc, round(hit["start"], 1)))
    quote = hit["text"].strip()
    if len(quote) > 120:
        quote = quote[:120]
    nodes.append({
        "id": nid,
        "title": title,
        "evidence_source": src,
        "evidence_locator": {
            "type": "timecode",
            "file": P1.F[key],
            "timecode": tc,
            "quote": quote,
        },
        "summary": summary,
        "confidence": conf,
    })

payload = {
    "session_id": "invest-behavior-20261115",
    "course": "投资行为学（趋势知识圈儿，6 讲）",
    "asr": "faster-whisper large-v3（本地离线，未上传音视频）",
    "quote_policy": "quote 为按时间码抽取的逐字转写片段（<=120字），summary 为改写式要点",
    "nodes": nodes,
}
out = os.path.join(ROOT, "evidence-ledger.json")
with open(out, "w", encoding="utf-8") as f:
    json.dump(payload, f, ensure_ascii=False, indent=1)

counts = {}
for n in nodes:
    counts[n["evidence_source"]] = counts.get(n["evidence_source"], 0) + 1
over = [n["id"] for n in nodes if len(n["evidence_locator"]["quote"]) > 150]
print(f"nodes={len(nodes)} {counts} over150={over}")
print(f"timecode fallback (最近段落): {missing}")
print(f"written -> {out}")
