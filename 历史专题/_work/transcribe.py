import sys, os, json, time, glob
import av
import numpy as np
from faster_whisper import WhisperModel

from audio_reader import read_audio

def ts(t):
    h = int(t // 3600); m = int(t % 3600 // 60); sec = t % 60
    return f"{h:02d}:{m:02d}:{sec:05.2f}"

def main():
    video = sys.argv[1]
    out = sys.argv[2]
    start = float(sys.argv[3])
    dur = float(sys.argv[4])
    model = WhisperModel('small', device='cpu', compute_type='int8', cpu_threads=12)
    audio, ok = read_audio(video, start, dur)
    if not ok:
        print('no audio', flush=True)
        return
    audio = audio.astype(np.float32) / 32768.0
    print(f'audio samples {len(audio)/16000:.1f}s, starting decode', flush=True)
    t0 = time.time()
    segs, info = model.transcribe(
        audio, language='zh', beam_size=5, vad_filter=True,
        vad_parameters=dict(min_silence_duration_ms=500),
        condition_on_previous_text=False, initial_prompt='以下是普通话的句子，讨论国际政治、经济与历史。',
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    n = 0
    with open(out, 'w', encoding='utf-8') as f:
        for seg in segs:
            rec = {'start': round(start + seg.start, 2), 'end': round(start + seg.end, 2),
                   't': ts(start + seg.start), 'text': seg.text.strip(),
                   'avg_logprob': round(seg.avg_logprob, 3),
                   'no_speech_prob': round(seg.no_speech_prob, 3)}
            f.write(json.dumps(rec, ensure_ascii=False) + '\n')
            n += 1
            if n % 50 == 0:
                print(f'{n} segs, audio_pos {seg.end:.0f}s, elapsed {time.time()-t0:.0f}s', flush=True)
    print(f'done {n} segs in {time.time()-t0:.0f}s', flush=True)

if __name__ == '__main__':
    main()
