"""The finishing step for spoken lines: livelier melody, livelier speed, a clear and close studio tone, dense and even loudness. It makes a good try better; it cannot repair a wrong word or act a feeling.
python finish.py IN OUT.wav [--lively 0..1.5] [--no-tone]     needs numpy, scipy, praat-parselmouth, ffmpeg"""
import os, sys
import numpy as np
from scipy.signal import butter, firwin2, fftconvolve, sosfiltfilt, welch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import polish
SR = 24000
# a close, clear narrator: normal speech (polish.SHAPE) with a little more presence from 2 to 6 kHz
PRESENCE = np.interp(np.log2(polish.BAND), np.log2([125, 1000, 2000, 3150, 5000, 8000]), [0, 0, 1.5, 3, 3, 1.5])


def move(x, melody=1.25, speed=1.08, lift=.4):
    """Wider ups and downs (melody), faster (speed), a little higher (lift, semitones), by moving the pulses of the voice itself; the colour of the voice stays."""
    import parselmouth
    from parselmouth.praat import call
    s = parselmouth.Sound(np.asarray(x, np.float64), SR); lo, hi = 60, 400; f = s.to_pitch_ac(time_step=.01, pitch_floor=lo, pitch_ceiling=hi).selected_array['frequency']; f = f[f > 0]
    if len(f) < 20: return np.asarray(x, np.float32)
    a, b = np.percentile(f, [25, 75]); lo, hi = max(50, .7 * a), min(500, 1.9 * b); M = call(s, 'To Manipulation', .01, lo, hi); P = call(M, 'Extract pitch tier'); mid = float(np.median(f)); n = call(P, 'Get number of points'); Q = [(call(P, 'Get time from index', i), call(P, 'Get value at index', i)) for i in range(1, n + 1)]; call(P, 'Remove points between', 0, s.duration)
    v = np.array([12 * np.log2(q[1] / mid) for q in Q]); w = np.where(np.abs(v) < 9, v * melody, v); w = np.clip(w, min(v.min(), -9), max(v.max(), 11)) + lift
    for (t, _), k in zip(Q, w): call(P, 'Add point', t, mid * 2 ** (k / 12))
    call([P, M], 'Replace pitch tier'); D = call(M, 'Extract duration tier'); call(D, 'Add point', 0, 1 / speed); call([D, M], 'Replace duration tier'); return call(M, 'Get resynthesis (overlap-add)').values[0].astype(np.float32)
def tone(X, strength=.75, most=7.):
    """One correction for all lines of a voice (a list), so that every line sounds the same. Returns the gains in dB for every band."""
    x = np.concatenate(X); n = SR // 50; e = polish.frames(x, n); on = np.repeat(e > np.percentile(e, 95) * .15, n); f, a = welch(x[:len(on)][on], SR, nperseg=4096); own = np.array([10 * np.log10(a[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-20) for c in polish.BAND]); d = polish.SHAPE + PRESENCE - own; d -= np.median(d[4:11]); d = np.convolve(np.pad(d, 1, 'edge'), [.25, .5, .25], 'valid') * strength
    return np.clip(d, -4, most)
def colour(x, g):
    F = np.r_[0, 60, polish.BAND, 10500, SR / 2]; G = np.r_[g[0] - 6, g[0], g, g[-1] * .6, 0]; return fftconvolve(x, firwin2(1023, F, 10 ** (G / 20), fs=SR), 'same').astype(np.float32)
def soften(x):
    """Only the hiss of an s that sticks out."""
    n = SR // 200; s = sosfiltfilt(butter(4, [5000, 11000], 'band', fs=SR, output='sos'), x).astype(np.float32); es, ea = polish.frames(s, n), polish.frames(x, n); lim = .16 * np.percentile(ea, 95); return x - s * (1 - polish.spread(polish.smooth(np.minimum(1, (lim / es) ** .7), .6, .12), n, len(x)))
def dense(x, ratio=2.5):
    """Quiet ends of words come forward: a gentle compressor, then a limiter; speech ends at -19 dB, peaks at -1.5 dB."""
    n = SR // 200; e = polish.frames(x, n); ref = np.sqrt((e[e > np.percentile(e, 95) * .15] ** 2).mean()); over = np.clip(20 * np.log10(e / ref) + 6, 0, None); x = x * polish.spread(polish.smooth(10 ** (-over * (1 - 1 / ratio) / 20), .5, .06), n, len(x)); e = polish.frames(x, n); x = x * (10 ** (-19 / 20) / np.sqrt((e[e > np.percentile(e, 95) * .15] ** 2).mean())); top = 10 ** (-1.5 / 20); p = np.abs(x[:len(x) // n * n].reshape(-1, n)).max(1); g = np.minimum(1, top / np.maximum(1e-9, p)); g = np.minimum.reduce([g, np.r_[g[1:], 1], np.r_[1, g[:-1]]]); return np.clip(x * polish.spread(g, n, len(x)), -top, top)
def finish(X, lively=1., gains=None, tone_too=True):
    """X: list of lines (24 kHz) of one voice. lively 0 leaves melody and speed as they are; gains: the stored tone of the voice."""
    if lively: X = [move(x, 1 + .25 * lively, 1 + .08 * lively, .4 * lively) for x in X]
    g = None if not tone_too else np.asarray(gains, float) if gains is not None else tone(X); return [dense(soften(colour(x, g)) if tone_too else x) for x in X]
if __name__ == '__main__':
    import argparse, hear, wave
    a = argparse.ArgumentParser(); a.add_argument('src'); a.add_argument('out'); a.add_argument('--lively', type=float, default=1.); a.add_argument('--no-tone', action='store_true'); o = a.parse_args(); y = finish([hear.decode(o.src, SR)], o.lively, None, not o.no_tone)[0]
    with wave.open(o.out, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype('<i2').tobytes())
