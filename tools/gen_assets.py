"""自制无版权音频素材：一段 WAV（和弦琶音）与一段 MP3（旋律）。"""
from __future__ import annotations

import math
import os
import struct
import wave

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
SR = 22050


def synth(notes: list[tuple[float, float, list[float]]], duration: float) -> list[int]:
    """notes: (start_sec, len_sec, [freq,...])，叠加正弦与轻柔二次谐波。"""
    buf = [0.0] * int(SR * duration)
    for start, length, freqs in notes:
        i0, i1 = int(start * SR), min(len(buf), int((start + length) * SR))
        for i in range(i0, i1):
            t = (i - i0) / SR
            env = min(1.0, t / 0.03) * min(1.0, (length - t) / 0.12)
            val = 0.0
            for f in freqs:
                val += (math.sin(2 * math.pi * f * t)
                        + 0.22 * math.sin(2 * math.pi * 2 * f * t)) / len(freqs)
            buf[i] += val * env * 0.24
    return [max(-32767, min(32767, round(s * 32767))) for s in buf]


def write_wav(path: str, samples: list[int]) -> None:
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(struct.pack("<%dh" % len(samples), *samples))


def main() -> None:
    os.makedirs(ASSETS, exist_ok=True)
    # WAV：8 秒 C 大调分解和弦
    chords = [
        [261.63, 329.63, 392.00],  # C
        [220.00, 261.63, 329.63],  # Am
        [174.61, 220.00, 261.63],  # F
        [196.00, 246.94, 293.66],  # G
    ]
    notes = []
    for bar in range(4):
        for k, f in enumerate(chords[bar]):
            notes.append((bar * 2.0 + k * 0.5, 0.52, [f]))
        notes.append((bar * 2.0, 1.9, [chords[bar][0] / 2]))
    wav_path = os.path.join(ASSETS, "demo_chord.wav")
    write_wav(wav_path, synth(notes, 8.0))
    print("WAV:", wav_path, os.path.getsize(wav_path), "bytes")

    # MP3：10 秒 C 大调旋律
    melody = [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 880.00, 783.99,
              523.25, 659.25, 783.99, 1046.50, 987.77, 880.00, 783.99, 523.25,
              587.33, 698.46, 880.00, 783.99]
    mnotes = [(i * 0.5, 0.46, [f]) for i, f in enumerate(melody)]
    mnotes += [(i * 2.0, 1.9, [melody[i * 4] / 2]) for i in range(5)]
    samples = synth(mnotes, 10.0)

    mp3_path = os.path.join(ASSETS, "demo_melody.mp3")
    try:
        import lameenc
        enc = lameenc.Encoder()
        enc.set_bit_rate(128)
        enc.set_in_sample_rate(SR)
        enc.set_channels(1)
        enc.set_quality(2)
        raw = struct.pack("<%dh" % len(samples), *samples)
        data = enc.encode(raw) + enc.flush()
        with open(mp3_path, "wb") as f:
            f.write(data)
        print("MP3:", mp3_path, os.path.getsize(mp3_path), "bytes")
    except ImportError:
        print("lameenc 未安装，MP3 暂未生成")


if __name__ == "__main__":
    main()
