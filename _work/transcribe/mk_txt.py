# -*- coding: utf-8 -*-
"""把 out/*.jsonl 转成带时间码的 txt（无条件覆盖）。"""
import os, sys, json

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
TXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "txt")


def fmt(sec):
    sec = int(sec)
    return f"{sec // 60:02d}:{sec % 60:02d}"


def convert(name):
    src = os.path.join(OUT, name)
    if not os.path.exists(src):
        return None
    base = os.path.splitext(name)[0] + ".txt"
    dst = os.path.join(TXT, base)
    lines = []
    with open(src, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                o = json.loads(line)
            except Exception:
                continue
            lines.append(f"[{fmt(o['start'])}] {o['text']}")
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    return dst, len(lines)


if __name__ == "__main__":
    os.makedirs(TXT, exist_ok=True)
    names = sys.argv[1:]
    if not names:
        names = [n for n in sorted(os.listdir(OUT)) if n.endswith(".jsonl")]
    for n in names:
        r = convert(n)
        print(("OK " + str(r[1]) + " lines  " + r[0]) if r else "SKIP " + n)
