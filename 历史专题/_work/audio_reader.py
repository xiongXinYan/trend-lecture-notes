import av
import numpy as np

def read_audio(path, start=0.0, dur=None, sr=16000):
    """Decode a time window of audio into 16k mono int16 samples. Streams once through the file."""
    c = av.open(path)
    s = c.streams.audio[0]
    r = av.AudioResampler(format='s16', layout='mono', rate=sr)
    chunks = []
    end = None if dur is None else start + dur
    total = 0

    def drain(frames):
        nonlocal total
        for fr in frames:
            arr = fr.to_ndarray().reshape(-1)
            chunks.append(arr)
            total += arr.shape[0]

    stop = False
    for frame in c.decode(s):
        t = frame.time
        if t is not None and t < start:
            continue
        stop = drain(r.resample(frame)) or stop
        if end is not None:
            # total samples decoded since start
            if total >= int((end - start) * sr):
                break
    if not stop:
        drain(r.resample(None))
    c.close()
    if not chunks:
        return np.zeros(0, dtype=np.int16), False
    data = np.concatenate(chunks)
    if end is not None:
        data = data[:max(0, int((end - start) * sr))]
    return data, True
