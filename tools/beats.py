"""Tempo / beat analysis without librosa: onset strength (spectral flux) + autocorrelation.

Usage: python beats.py track.mp3 [--start s --dur s] [--beats]
Prints duration, loudness per 10 s, tempo estimate; --beats prints beat times.
"""
import argparse, subprocess
import numpy as np

p = argparse.ArgumentParser(); p.add_argument("src")
p.add_argument("--start", type=float, default=0); p.add_argument("--dur", type=float, default=0)
p.add_argument("--beats", action="store_true")
a = p.parse_args()
SR = 22050
cmd = ["ffmpeg", "-v", "error", "-ss", str(a.start)] + (["-t", str(a.dur)] if a.dur else []) + ["-i", a.src, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
x = np.frombuffer(subprocess.run(cmd, capture_output=True).stdout, np.float32)
hop, n = 512, 2048
frames = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
S = np.abs(np.fft.rfft(frames, axis=1)); S = np.log1p(S * 10)
flux = np.maximum(np.diff(S, axis=0), 0).sum(1); flux = (flux - flux.mean()) / (flux.std() + 1e-9)
fps = SR / hop
rms = np.sqrt(np.convolve(x ** 2, np.ones(SR * 10) / (SR * 10), "valid")[::SR * 10] + 1e-12)
print(f"duree {len(x)/SR:.1f}s | dB par 10s: " + " ".join(f"{20*np.log10(v):.0f}" for v in rms))
# tempo: autocorrelation of onset strength, 60-180 BPM, with octave weighting toward ~100
ac = np.correlate(flux, flux, "full")[len(flux) - 1:]
lags = np.arange(len(ac)); bpm = 60 * fps / np.maximum(lags, 1)
ok = (bpm > 60) & (bpm < 180)
w = np.exp(-0.5 * (np.log2(bpm / 100) / 0.9) ** 2)
score = ac * w * ok
lag = int(np.argmax(score)); tempo = 60 * fps / lag
# refine with parabolic interpolation
if 1 <= lag < len(ac) - 1:
    y0, y1, y2 = score[lag - 1], score[lag], score[lag + 1]; d = 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-9); tempo = 60 * fps / (lag + d)
strength = ac[lag] / ac[0]
print(f"tempo ~{tempo:.1f} BPM (force {strength:.2f}) | densite d'attaques {np.mean(flux > 1.5):.3f}")
if a.beats:
    period = 60 / tempo * fps
    # phase: best comb alignment
    best = max(range(int(period)), key=lambda ph: flux[np.arange(ph, len(flux), period).astype(int)].sum())
    bt = (best + np.arange(0, len(flux) - best, period)) / fps + a.start
    print("beats:", " ".join(f"{t:.2f}" for t in bt[:64]))
