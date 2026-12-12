# -*- coding: utf-8 -*-
"""对未整理的课程视频做「开头采样转写」，用于识别讲者与主题。

只解码前 N 分钟，输出 txt，供人工/模型判断讲者。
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

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")

import av
import numpy as np
from faster_whisper import BatchedInferencePipeline, WhisperModel

SR = 16000
MODEL_DIR = r"C:\Users\10921\.box-agent\sandbox\hf"
PROMPT = "以下是趋势知识圈的中文课程，涉及宏观经济、投资市场、产业发展与国际关系。"


def decode_head(path: str, dur_s: float) -> np.ndarray:
    c = av.open(path)
    st = c.streams.audio[0]
    res = av.AudioResampler(format="s16", layout="mono", rate=SR)
    chunks = []
    for frame in c.decode(st):
        if frame.time is not None and frame.time > dur_s:
            break
        for rf in res.resample(frame):
            chunks.append(rf.to_ndarray().reshape(-1))
        if frame.time is not None and frame.time > dur_s:
            break
    for rf in res.resample(None):
        chunks.append(rf.to_ndarray().reshape(-1))
    c.close()
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("inputs", nargs="+")
    ap.add_argument("--outdir", required=True)
    ap.add_argument("--minutes", type=float, default=9.0)
    args = ap.parse_args()
    os.makedirs(args.outdir, exist_ok=True)

    model = WhisperModel("large-v3", device="cuda", compute_type="int8_float16",
                         download_root=MODEL_DIR, local_files_only=True)
    pipe = BatchedInferencePipeline(model=model)

    report = []
    for p in args.inputs:
        stem = os.path.splitext(os.path.basename(p))[0]
        dst = os.path.join(args.outdir, stem + ".txt")
        if os.path.exists(dst) and os.path.getsize(dst) > 200:
            print(f"skip {stem}", flush=True)
            continue
        t0 = time.time()
        audio = decode_head(p, args.minutes * 60)
        segs, _ = pipe.transcribe(audio, language="zh", batch_size=8, vad_filter=True,
                                  condition_on_previous_text=False, initial_prompt=PROMPT,
                                  no_speech_threshold=0.6)
        lines = [f"[{s.start/60:5.1f}m] {s.text.strip()}" for s in segs if s.text.strip()]
        open(dst, "w", encoding="utf-8").write("\n".join(lines))
        print(f"== {stem}  {len(lines)} segs  {time.time()-t0:.0f}s", flush=True)
        report.append({"file": stem, "segs": len(lines), "elapsed": round(time.time() - t0, 1)})
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
