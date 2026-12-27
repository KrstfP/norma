"""Feasibility of the story 1 reference signal: 20 lines/s, 8 FFTs per line, 2048 points."""
import numpy as np
N, K, FS, LINES = 2048, 8, 2_400_000, 200
rng = np.random.default_rng(1)
WIN = {"rect": np.ones(N), "hann": np.hanning(N + 1)[:N],
       "blackman-harris": sum(a * np.cos(2 * np.pi * k * np.arange(N) / N) * (-1) ** k for k, a in enumerate((.35875, .48829, .14128, .01168)))}
OFF = (600_000, -300_000); LVL = (-40, -60)

def run(fmt, noise_dbfs_per_bin, win, shift_bins=0.0):
    w = WIN[win]; s = w.sum(); enbw = N * (w**2).sum() / s**2
    sigma = np.sqrt(10 ** (noise_dbfs_per_bin / 10) * N / enbw / 2)
    n = np.arange(N * K); lines = []
    for i in range(LINES):
        x = sigma * (rng.standard_normal(N * K) + 1j * rng.standard_normal(N * K)) if sigma else np.zeros(N * K, complex)
        for f, l in zip(OFF, LVL):
            x = x + 10 ** (l / 20) * np.exp(1j * (2 * np.pi * (f / FS + shift_bins / N) * n + i))
        if fmt == "cu8":
            q = lambda v: (np.clip(np.round(v * 127.5 + 127.5), 0, 255) - 127.5) / 127.5
            x = q(x.real) + 1j * q(x.imag)
        if fmt == "cs16":
            q = lambda v: np.round(v * 32767) / 32767
            x = q(x.real) + 1j * q(x.imag)
        X = np.fft.fftshift(np.fft.fft(x.reshape(K, N) * w, axis=1), axes=1) / s
        lines.append(10 * np.log10((abs(X) ** 2).mean(0) + 1e-20))
    L = np.array(lines); c = [N // 2 + round(f * N / FS + shift_bins) for f in OFF]
    err = [np.abs(L[:, b - 1:b + 2].max(1) - l).max() for b, l in zip(c, LVL)]
    m = np.ones(N, bool)
    for b in c: m[b - 5:b + 6] = False
    return err, np.median(L[:, m]), L[:, m].max()

for fmt, nz, win, sh in [("float", -85, "hann", 0), ("float", -90, "hann", 0), ("cs16", -90, "hann", 0), ("float", -90, "hann", .5), ("float", -90, "rect", .5),
                         ("float", -90, "blackman-harris", .5), ("cu8", -300, "hann", 0), ("cu8", -90, "hann", 0), ("cu8", -85, "hann", 0)]:
    e, med, mx = run(fmt, nz, win, sh)
    print(f"{fmt:5} noise={nz:5} {win:15} offset={sh} | err -40:{e[0]:.2f} dB -60:{e[1]:.2f} dB | floor median {med:.1f} max other {mx:.1f} dBFS")
