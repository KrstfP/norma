"""Cost and correctness of a stereo FM chain in NumPy. Needs no SDR.

On the Pi, from the Mac, with the SDR Lab image that is already installed:
    ssh pi@raspberrypi.local docker run --rm -i sdrlab:local python - < fm_cost.py

A cost is the share of one core needed to follow the signal in real time.
"""

import os

os.environ["OPENBLAS_NUM_THREADS"] = "1"

import time  # noqa: E402

import numpy as np  # noqa: E402

MPX_HZ = 240_000
AUDIO_HZ = 48_000
SECONDS = 2.0
LUT = ((np.arange(256) - 127.5) / 127.5).astype(np.float32)


def lowpass(taps, cutoff, rate):
    k = np.arange(taps) - (taps - 1) / 2
    h = 2 * cutoff / rate * np.sinc(2 * cutoff / rate * k) * np.blackman(taps)
    return h / h.sum()


class Channel:
    """Shift, filter and decimate a stream by overlap-save: one FFT, one small inverse FFT."""

    def __init__(self, rate, center, cutoff, taps, size, decimation, real=False):
        self.size, self.dec, self.real = size, decimation, real
        self.out = size // decimation
        self.shift = round(center * size / rate)
        response = np.fft.fft(lowpass(taps, cutoff, rate), size)
        self.bins = np.fft.fftfreq(self.out, 1 / self.out).astype(int)
        self.response = (response[self.bins] / decimation).astype(np.complex64)

    def take(self, spectrum):
        bins = self.bins + self.shift
        part = spectrum[bins] if not self.real else np.where(
            bins >= 0, spectrum[np.abs(bins)], np.conj(spectrum[np.abs(bins)]))
        return np.fft.ifft(part * self.response)


def frames(stream, size, overlap):
    hop = size - overlap
    for start in range(0, len(stream) - size + 1, hop):
        yield stream[start : start + size]


def signal(rate, offset):
    """1 kHz on the left, 3 kHz on the right, a pilot, and a carrier in place of RDS."""
    t = np.arange(int(rate * SECONDS)) / rate
    left, right = np.sin(2 * np.pi * 1000 * t), np.sin(2 * np.pi * 3000 * t)
    pilot = 2 * np.pi * 19000 * t
    mpx = 0.4 * (left + right) + 0.4 * (left - right) * np.sin(2 * pilot) + 0.1 * np.sin(pilot)
    mpx += 0.05 * np.sin(3 * pilot)
    phase = 2 * np.pi * np.cumsum(75_000 * mpx + offset) / rate
    noise = np.random.default_rng(1).normal(0, 0.02, 2 * len(t))
    iq = np.empty(2 * len(t))
    iq[0::2], iq[1::2] = 0.4 * np.cos(phase), 0.4 * np.sin(phase)
    return np.clip(np.round((iq + noise) * 127.5 + 127.5), 0, 255).astype(np.uint8)


def front_end(raw, rate, offset):
    dec = rate // MPX_HZ
    size, overlap = 1536 * dec, 128 * dec
    channel = Channel(rate, offset, 100_000, 12 * dec + 1, size, dec)
    parts, last = [], 1 + 0j
    for part in frames(raw.reshape(-1, 2), size, overlap):
        samples = LUT[part].view(np.complex64)[:, 0]
        base = channel.take(np.fft.fft(samples))[overlap // dec :]
        # The shift turns by a whole number of cycles only over one FFT: put the phase back.
        shifted = np.concatenate([[last], base])
        parts.append(np.angle(shifted[1:] * np.conj(shifted[:-1])))
        last = base[-1]
        turn = np.exp(-2j * np.pi * channel.shift * (size - overlap) / size)
        last = last * np.conj(turn)
    return np.concatenate(parts).astype(np.float32) * (MPX_HZ / (2 * np.pi * 75_000))


SIZE, OVERLAP = 12_000, 1_200


def mpx_channels(mpx, channels):
    outs = [[] for _ in channels]
    for part in frames(mpx, SIZE, OVERLAP):
        spectrum = np.fft.rfft(part)
        for out, channel in zip(outs, channels, strict=True):
            out.append(channel.take(spectrum)[OVERLAP // channel.dec :])
    return [np.concatenate(out) for out in outs]


def mono(mpx):
    return mpx_channels(mpx, [Channel(MPX_HZ, 0, 16_500, 1001, SIZE, 5, True)])[0].real


def stereo(mpx, with_rds=False):
    # Same number of taps everywhere: the pilot must have the delay of what it demodulates.
    # 19, 38 and 57 kHz turn by whole cycles over one hop, so the frames join without correction.
    channels = [Channel(MPX_HZ, 0, 16_500, 1001, SIZE, 5, True),
                Channel(MPX_HZ, 19_000, 500, 1001, SIZE, 5, True),
                Channel(MPX_HZ, 38_000, 16_500, 1001, SIZE, 5, True)]
    if with_rds:
        channels.append(Channel(MPX_HZ, 57_000, 2_400, 1001, SIZE, 20, True))
    total, pilot, difference = mpx_channels(mpx, channels)[:3]
    carrier = pilot / np.maximum(np.abs(pilot), 1e-9)
    side = 2 * (difference * np.conj(carrier**2) * -1j).real
    return (total.real + side) / 2, (total.real - side) / 2


def spectrum_lines(raw, rate, per_line):
    window = np.hanning(2048)
    line = rate // 20
    for start in range(0, len(raw) // 2 - line + 1, line):
        s = raw[2 * start : 2 * (start + line)]
        pick = np.stack([s[2 * k * (line // per_line) :][:4096] for k in range(per_line)])
        v = (pick.astype(np.float32) - 127.5) / 127.5
        bins = np.fft.fftshift(np.fft.fft((v[:, 0::2] + 1j * v[:, 1::2]) * window, axis=1), axes=1)
        10 * np.log10((np.abs(bins) ** 2).mean(axis=0) + 1e-20)


def pi_check(raw):
    """The load of deploy/pi-check: every sample goes through an FFT."""
    window = np.hanning(2048).astype(np.float32)
    for start in range(0, len(raw) - 131_072 + 1, 131_072):
        v = (raw[start : start + 131_072].astype(np.float32) - 127.5) / 127.5
        iq = (v[0::2] + 1j * v[1::2]).astype(np.complex64).reshape(-1, 2048)
        bins = np.fft.fftshift(np.fft.fft(iq * window, axis=1), axes=1) / window.sum()
        10 * np.log10((np.abs(bins) ** 2).mean(axis=0) + 1e-20)


def cost(work, repeats=5):
    work()
    times = []
    for _ in range(repeats):
        start = time.process_time()
        work()
        times.append(time.process_time() - start)
    return min(times) / SECONDS


def tone_db(audio, hz):
    part = audio[len(audio) // 4 :][:48_000]
    t = np.arange(len(part)) / AUDIO_HZ
    return 20 * np.log10(abs(np.mean(part * np.exp(-2j * np.pi * hz * t))) * 2 + 1e-9)


print(f"NumPy {np.__version__}, {os.uname().machine}")
for rate in (2_400_000, 1_200_000):
    offset = 240_000
    raw = signal(rate, offset)
    mpx = front_end(raw, rate, offset)
    left, right = stereo(mpx)
    print(f"\n{rate / 1e6} MS/s")
    print(f"  separation: left {tone_db(left, 1000) - tone_db(right, 1000):.0f} dB, "
          f"right {tone_db(right, 3000) - tone_db(left, 3000):.0f} dB")
    if rate == 2_400_000:
        print(f"  reference, pi-check load : {cost(lambda: pi_check(raw)):.1%}")
    front = cost(lambda: front_end(raw, rate, offset))
    one, two = cost(lambda: mono(mpx)), cost(lambda: stereo(mpx))
    rds = cost(lambda: stereo(mpx, True))
    print(f"  front end and discriminator : {front:.1%}")
    print(f"  audio, mono / stereo / stereo and RDS channel : {one:.1%} / {two:.1%} / {rds:.1%}")
    for per_line in (8, 59 if rate == 2_400_000 else 29):  # 59 and 29 cover the whole signal
        lines = cost(lambda n=per_line: spectrum_lines(raw, rate, n))
        print(f"  spectrum, {per_line} FFT per line : {lines:.1%}")
        print(f"  total, {per_line} FFT per line : {front + rds + lines:.1%}")
