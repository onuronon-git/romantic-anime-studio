"""Studio sound for a voice recording, careful enough for training: rumble out, tone balanced, sharp "s" softened, loudness even, pauses quieter. It cannot add a feeling or remove strong echo.   python polish.py IN OUT.wav"""
import os, sys
import numpy as np
from scipy.signal import butter, firwin2, fftconvolve, sosfiltfilt, welch
# long-term spectrum of speech in bands of a third octave (after Byrne and others, 1994, rounded): only its shape is used
BAND = np.array([125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150, 4000, 5000, 6300, 8000]); SHAPE = np.array([57.5, 57, 60, 60.3, 59, 62, 62, 60.5, 57, 54, 53, 52, 49, 48, 47, 46, 45, 44, 43.5])


def frames(x, n): return np.sqrt((x[:len(x) // n * n].reshape(-1, n) ** 2).mean(1)) + 1e-8
def smooth(g, up, down):
    o = np.empty_like(g); s = g[0]
    for i, v in enumerate(g): s += (v - s) * (up if v < s else down); o[i] = s
    return o
def spread(g, n, size): return np.interp(np.arange(size), (np.arange(len(g)) + .5) * n, g).astype(np.float32)
def curve(x, sr):
    """The correction in dB for every band: half to two thirds of the way to normal speech, at most 5 dB, and never a boost of noise."""
    n = sr // 50; e = frames(x, n); on = np.repeat(e > np.percentile(e, 95) * .15, n); m = x[:len(on)]; f, a = welch(m[on], sr, nperseg=8192); q = np.repeat(e < np.percentile(e, 12), n); _, b = welch(m[q], sr, nperseg=8192)
    k = [(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6)) for c in BAND]; own = np.array([10 * np.log10(a[i].sum() + 1e-20) for i in k]); noise = np.array([10 * np.log10(b[i].sum() + 1e-20) for i in k]); d = SHAPE - own; d -= np.median(d[4:12]); d = np.convolve(np.pad(d, 2, 'edge'), np.ones(5) / 5, 'valid') * .65
    return np.clip(np.where((own - noise < 18) & (d > 0), 0, d), -4, 5)
def polish(x, sr):
    x = sosfiltfilt(butter(2, 70, 'high', fs=sr, output='sos'), x).astype(np.float32); g = curve(x, sr); top = sr / 2; F = np.r_[0, 60, BAND[BAND < top * .95], top]; G = np.r_[g[0], g[0], g[BAND < top * .95], g[-1] * .5]; x = fftconvolve(x, firwin2(1023 if sr < 30000 else 2047, F, 10 ** (G / 20), fs=sr), 'same').astype(np.float32)
    n = sr // 200; s = sosfiltfilt(butter(4, [5200, min(11000, top * .92)], 'band', fs=sr, output='sos'), x).astype(np.float32); es, ea = frames(s, n), frames(x, n); loud = np.percentile(ea, 95); r = es / ea; lim = max(.32, np.percentile(r[ea > loud * .1], 90)) if (ea > loud * .1).any() else 1
    x = x - s * (1 - spread(smooth(np.minimum(1, np.where(es > loud * .08, lim / r, 1)), .6, .12), n, len(x)))      # only the hiss of an s that sticks out
    e = frames(x, n * 2); speech = e > np.percentile(e, 95) * .12; ref = np.sqrt((e[speech] ** 2).mean()); w = np.convolve(np.where(speech, e ** 2, 0), np.ones(120), 'same') / np.maximum(1, np.convolve(speech, np.ones(120), 'same')); slow = np.where(w > 0, np.clip((ref / np.sqrt(w + 1e-12)) ** .4, .7, 1.4), 1)      # loudness of whole phrases, gently
    gate = np.where(e < np.percentile(e, 95) * .02, .5, 1.); return x * spread(np.convolve(slow, np.ones(25) / 25, 'same') * smooth(gate, .05, .5), n * 2, len(x)), dict(zip(BAND.tolist(), np.round(g, 1).tolist()))
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import hear, wave
    x, info = polish(hear.decode(sys.argv[1], 48000), 48000); x = x * min(.1 / np.sqrt((x[np.abs(x) > .02 * np.abs(x).max()] ** 2).mean()), .9 / np.abs(x).max())
    with wave.open(sys.argv[2], 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000); w.writeframes((x * 32767).astype('<i2').tobytes())
    print('tone, dB:', info)
