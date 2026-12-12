#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""本地离线转写：视频 -> 16k 单声道 -> faster-whisper large-v3 -> 带时间戳的 JSONL。

仅在本机运行，不做任何上传。音频按窗口切块，避免整段解码占用过多内存。
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time

CUDA_DLL_DIR = r"C:\Users\10921\.box-agent\sandbox\cuda_dll"
if os.path.isdir(CUDA_DLL_DIR):
    os.add_dll_directory(CUDA_DLL_DIR)
    os.environ["PATH"] = CUDA_DLL_DIR + os.pathsep + os.environ["PATH"]

import av  # noqa: E402
import numpy as np  # noqa: E402
from faster_whisper import BatchedInferencePipeline, WhisperModel  # noqa: E402

SR = 16000
MODEL_DIR = r"C:\Users\10921\.box-agent\sandbox\hf"
PROMPT = "以下是一节关于投资行为学的中文课程，涉及行为金融、投资者情绪、A股市场、指数与基金。"


def decode_window(path: str, start_s: float, dur_s: float) -> np.ndarray:
    """解码 [start_s, start_s+dur_s) 区间的音频，返回 16k 单声道 float32。"""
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


def transcribe(path: str, out_jsonl: str, window_s: float = 600.0) -> dict:
    total = duration(path)
    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16", download_root=MODEL_DIR)
    pipe = BatchedInferencePipeline(model=model)
    done = 0.0
    n = 0
    t_start = time.time()
    with open(out_jsonl, "w", encoding="utf-8") as f:
        pos = 0.0
        while pos < total:
            audio = decode_window(path, pos, window_s)
            if audio.size == 0:
                break
            segs, _info = pipe.transcribe(
                audio,
                language="zh",
                batch_size=8,
                vad_filter=True,
                condition_on_previous_text=False,
                initial_prompt=PROMPT,
                no_speech_threshold=0.6,
            )
            for s in segs:
                rec = {
                    "i": n,
                    "start": round(pos + s.start, 2),
                    "end": round(pos + s.end, 2),
                    "text": s.text.strip(),
                    "avg_logprob": round(getattr(s, "avg_logprob", 0.0), 3),
                }
                if rec["text"]:
                    f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                    n += 1
            pos += len(audio) / SR
            done = pos
            print(f"  {os.path.basename(path)[:28]} {done/60:6.1f}/{total/60:.1f} min  "
                  f"segs={n}  {time.time()-t_start:.0f}s", flush=True)
    return {"file": path, "minutes": round(total / 60, 2), "segments": n,
            "covered_minutes": round(done / 60, 2), "elapsed_s": round(time.time() - t_start, 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--window", type=float, default=600.0)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)
    report = []
    for p in args.inputs:
        stem = os.path.splitext(os.path.basename(p))[0]
        out = os.path.join(args.outdir, stem + ".jsonl")
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            print(f"skip {stem}", flush=True)
            report.append({"file": p, "skipped": True, "out": out})
            continue
        print(f"== {stem}", flush=True)
        report.append({**transcribe(p, out, args.window), "out": out})
        with open(os.path.join(args.outdir, "_progress.json"), "w", encoding="utf-8") as f:
            json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
