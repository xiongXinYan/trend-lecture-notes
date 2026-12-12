# -*- coding: utf-8 -*-
"""整段离线转写：视频 -> 16k 单声道 -> faster-whisper large-v3 -> JSONL（带时间戳）。

特性：
- 600 秒窗口解码，避免整段占内存；
- 过滤已知的幻听字幕（"请不吝点赞…"等）；
- 已存在且足够大的输出自动跳过，可断点续跑。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time

CUDA_DLL_DIR = r"C:\Users\10921\.box-agent\sandbox\cuda_dll"
if os.path.isdir(CUDA_DLL_DIR):
    os.add_dll_directory(CUDA_DLL_DIR)
    os.environ["PATH"] = CUDA_DLL_DIR + os.pathsep + os.environ["PATH"]

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import av
import numpy as np
from faster_whisper import BatchedInferencePipeline, WhisperModel

SR = 16000
MODEL_DIR = r"C:\Users\10921\.box-agent\sandbox\hf"
PROMPT = "以下是趋势知识圈的中文课程，涉及宏观经济、政策解读、资本市场、新技术新产业与国际关系。"

JUNK = re.compile(r"请不吝点赞|订阅.{0,4}转发|打赏支持|明镜与点点")


def decode_window(path: str, start_s: float, dur_s: float) -> np.ndarray:
    c = av.open(path)
    st = c.streams.audio[0]
    tb = float(st.time_base) if st.time_base else 1.0 / SR
    if start_s > 0:
        c.seek(int(start_s / tb), stream=st)
    res = av.AudioResampler(format="s16", layout="mono", rate=SR)
    chunks = []
    for frame in c.decode(st):
        if frame.time is not None and frame.time > start_s + dur_s:
            break
        if frame.time is not None and frame.time + (frame.samples / SR) < start_s - 0.05:
            continue
        for rf in res.resample(frame):
            chunks.append(rf.to_ndarray().reshape(-1))
    for rf in res.resample(None):
        chunks.append(rf.to_ndarray().reshape(-1))
    c.close()
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def duration(path: str) -> float:
    c = av.open(path)
    d = (c.duration or 0) / av.time_base
    c.close()
    return d


def transcribe(pipe, path: str, out_jsonl: str, window_s: float = 600.0) -> dict:
    total = duration(path)
    n = 0
    t0 = time.time()
    pos = 0.0
    with open(out_jsonl, "w", encoding="utf-8") as f:
        while pos < total - 1:
            audio = decode_window(path, pos, window_s)
            if audio.size == 0:
                break
            segs, _ = pipe.transcribe(audio, language="zh", batch_size=8, vad_filter=True,
                                      condition_on_previous_text=False, initial_prompt=PROMPT,
                                      no_speech_threshold=0.6)
            for s in segs:
                txt = s.text.strip()
                if not txt or JUNK.search(txt):
                    continue
                f.write(json.dumps({"i": n, "start": round(pos + s.start, 2),
                                    "end": round(pos + s.end, 2), "text": txt},
                                   ensure_ascii=False) + "\n")
                n += 1
            pos += len(audio) / SR
            print(f"  {os.path.basename(path)[:26]} {pos/60:6.1f}/{total/60:.1f} min segs={n} "
                  f"{time.time()-t0:.0f}s", flush=True)
    return {"file": os.path.basename(path), "minutes": round(total / 60, 2),
            "segments": n, "elapsed_s": round(time.time() - t0, 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--window", type=float, default=600.0)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16",
                         download_root=MODEL_DIR, local_files_only=True)
    pipe = BatchedInferencePipeline(model=model)

    report = []
    for p in args.inputs:
        stem = os.path.splitext(os.path.basename(p))[0]
        out = os.path.join(args.outdir, stem + ".jsonl")
        if os.path.exists(out) and os.path.getsize(out) > 50000:
            print(f"skip {stem}", flush=True)
            report.append({"file": stem, "skipped": True})
            continue
        print(f"== {stem}", flush=True)
        report.append(transcribe(pipe, p, out, args.window))
        json.dump(report, open(os.path.join(args.outdir, "_progress.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
