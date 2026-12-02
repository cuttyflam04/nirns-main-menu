"""Decode frames the way Main Menu Video does (OpenCV + Media Foundation + hardware decode)
and compare them with ffmpeg's decode of the same frames.

Usage: python msmf_check.py video.mp4 t1 t2 ... [--save dir]
Prints PSNR (dB) MSMF vs ffmpeg for each time; low values mean the game sees a damaged picture.
"""
import sys, subprocess, os
import numpy as np
import cv2

args = sys.argv[1:]
save = None
if "--save" in args:
    i = args.index("--save"); save = args[i + 1]; del args[i:i + 2]; os.makedirs(save, exist_ok=True)
path, times = args[0], [float(t) for t in args[1:]]

cap = cv2.VideoCapture(path, cv2.CAP_MSMF, [cv2.CAP_PROP_HW_ACCELERATION, cv2.VIDEO_ACCELERATION_ANY])
assert cap.isOpened(), "MSMF n'ouvre pas la video"
fps = cap.get(cv2.CAP_PROP_FPS)
targets = sorted(int(round(t * fps)) for t in times)
n, got = 0, {}
while targets and n <= targets[-1]:
    ok, fr = cap.read()
    if not ok: break
    if n in targets: got[n] = fr
    n += 1
cap.release()

name = os.path.basename(path)
for idx in sorted(got):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-vf", f"select=eq(n\\,{idx})",
                          "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "bgr24", "-"], capture_output=True).stdout
    h, w = got[idx].shape[:2]
    ref = np.frombuffer(raw, np.uint8).reshape(h, w, 3)
    mse = np.mean((ref.astype(np.float32) - got[idx].astype(np.float32)) ** 2)
    psnr = 99 if mse == 0 else 10 * np.log10(255 ** 2 / mse)
    print(f"{name} image {idx} ({idx / fps:.1f}s): PSNR MSMF/ffmpeg = {psnr:.1f} dB, luminosite moy {ref.mean():.1f} / {got[idx].mean():.1f}")
    if save:
        cv2.imwrite(f"{save}/{name}_{idx}_msmf.png", got[idx]); cv2.imwrite(f"{save}/{name}_{idx}_ffmpeg.png", ref)
