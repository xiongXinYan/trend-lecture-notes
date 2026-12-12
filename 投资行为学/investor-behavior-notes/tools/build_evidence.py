# -*- coding: utf-8 -*-
"""按锚点检索转写原文，生成可核验的 evidence-ledger.json。

每条节点的 timecode 与 quote 都来自转写原文的实际段落，不做改写。
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from anchors import ANCHORS  # noqa: E402

FILES = {
    "13": "13.【趋势知识圈儿】 2026年7月21日  投资行为决策解析.mp4",
    "18": "18.【趋势知识圈儿】 2026年8月25日 知易行难：投资中的偏好解析.mp4",
    "23": "23.【趋势知识圈儿】 2026年9月29日 那些非理性时刻.mov",
    "28": "28.【趋势知识圈儿】 2026年11月10日 神奇的日历效应：市场的时间密码.mp4",
    "3": "3.【趋势知识圈】 2026年5月12日A股市场回顾（2009-2026）：涅槃之路，新生之机.mp4",
    "8": "8.【趋势知识圈儿】 2026年6月16日 A股市场回顾（下）：潮起潮落，研鉴时代.mp4",
}
RAW = os.path.join(ROOT, "raw")


def ts(sec):
    s = int(sec)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


cache = {}
def recs(key):
    if key not in cache:
        stem = os.path.splitext(FILES[key])[0]
        cache[key] = [json.loads(l) for l in open(os.path.join(RAW, stem + ".jsonl"), encoding="utf-8")]
    return cache[key]


def find(key, anchor):
    hits = [r for r in recs(key) if anchor in r["text"]]
    if not hits:
        return None
    r = hits[0]
    q = r["text"]
    idx = q.find(anchor)
    lo = max(0, idx - 20)
    q = q[lo:lo + 110]
    return r, q


nodes, misses = [], []
for nid, title, src, key, anchor in ANCHORS:
    got = find(key, anchor)
    if not got:
        misses.append((nid, title, anchor))
        continue
    r, quote = got
    nodes.append({
        "id": nid,
        "title": title,
        "evidence_source": src,
        "evidence_locator": {
            "type": "timecode",
            "file": FILES[key],
            "timecode": ts(r["start"]),
            "quote": quote,
        },
        "confidence": 0.9 if src == "source_text" else 0.85,
    })

counts = {}
for n in nodes:
    counts[n["evidence_source"]] = counts.get(n["evidence_source"], 0) + 1
payload = {
    "session_id": "invest-behavior-20261115",
    "course": "投资行为学（趋势知识圈儿，6 讲）",
    "source": "本地视频离线 ASR（faster-whisper large-v3），未上传音视频",
    "quote_policy": "timecode 与 quote 均取自转写原文段落，逐字可核验",
    "nodes": nodes,
}
out = os.path.join(ROOT, "evidence-ledger.json")
json.dump(payload, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"nodes={len(nodes)} {counts}")
print(f"over150={[n['id'] for n in nodes if len(n['evidence_locator']['quote'])>150]}")
print(f"misses={misses}")
