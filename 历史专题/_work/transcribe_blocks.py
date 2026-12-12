import sys, os, json, time
import numpy as np
from faster_whisper import WhisperModel
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from audio_reader import read_audio

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); sec = t % 60
    return f"{h:02d}:{m:02d}:{sec:05.2f}"

def main():
    video, out, key = sys.argv[1], sys.argv[2], sys.argv[3]
    total = float(sys.argv[4])
    chunk = 900.0
    threads = int(os.environ.get('TW_THREADS', '4'))
    model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=threads)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    t0 = time.time()
    n_total = 0
    with open(out, 'w', encoding='utf-8') as f:
        start = 0.0
        while start < total:
            dur = min(chunk, total - start)
            audio, ok = read_audio(video, start, dur)
            if not ok or len(audio) == 0:
                print(f'[{key}] no audio at {start}', flush=True)
                break
            audio = audio.astype(np.float32) / 32768.0
            segs, info = model.transcribe(
                audio, language='zh', beam_size=5, vad_filter=True,
                vad_parameters=dict(min_silence_duration_ms=500),
                condition_on_previous_text=False,
                initial_prompt='以下是普通话的句子，讨论国际政治、历史、经济与选举。',
            )
            n = 0
            for seg in segs:
                rec = {'start': round(start + seg.start, 2), 'end': round(start + seg.end, 2),
                       't': ts(start + seg.start), 'text': seg.text.strip(),
                       'avg_logprob': round(seg.avg_logprob, 3),
                       'no_speech_prob': round(seg.no_speech_prob, 3)}
                f.write(json.dumps(rec, ensure_ascii=False) + '\n')
                n += 1
            f.flush()
            n_total += n
            print(f'[{key}] block {start/60:.0f}-{start/60+dur/60:.0f}min: {n} segs, total {n_total}, elapsed {time.time()-t0:.0f}s', flush=True)
            start += dur
    print(f'[{key}] DONE {n_total} segs in {time.time()-t0:.0f}s', flush=True)

if __name__ == '__main__':
    main()
