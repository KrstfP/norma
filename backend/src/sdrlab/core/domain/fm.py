"""Stereo sound, name and text of one FM station, computed from IQ samples (AD-15).

Every filter works by overlap-save: one FFT of the input, then one small inverse FFT for each
channel that is taken out of it.
"""

import numpy as np

from .rds import SUBCARRIER_HZ, SYMBOL_RATE_HZ, RdsDecoder, symbol_filter

AUDIO_RATE_HZ = 48_000
PACKET_SAMPLES = 2_400  # 50 ms

_MULTIPLEX_RATE_HZ = 240_000
_MIN_SAMPLE_RATE_HZ = 1_200_000
_DEVIATION_HZ = 75_000  # full scale of the sound
_STATION_HALF_WIDTH_HZ = 100_000
_DEEMPHASIS_S = 50e-6  # Europe

# Sizes at the multiplex rate. The 19, 38 and 57 kHz carriers turn by whole cycles from one frame of
# the second stage to the next (45 ms), so its frames join without any phase correction.
_STATION_SIZE, _STATION_OVERLAP = 1_536, 128
_SOUND_SIZE, _SOUND_OVERLAP = 12_000, 1_200
_SOUND_DECIMATION = _MULTIPLEX_RATE_HZ // AUDIO_RATE_HZ
_SOUND_TAPS = 1_001
_RDS_DECIMATION = _MULTIPLEX_RATE_HZ // SYMBOL_RATE_HZ

# The pilot is a steady tone at 8 to 10 % of the full deviation. The noise of an empty frequency
# can be as strong, but it is not steady.
_MIN_PILOT_LEVEL = 0.03
_STEADY_ENOUGH, _STILL_STEADY = 0.8, 0.5
_FRAMES_TO_DETECT, _FRAMES_TO_LOSE = 3, 5


def can_play_fm(sample_rate_hz: int) -> bool:
    return sample_rate_hz >= _MIN_SAMPLE_RATE_HZ and sample_rate_hz % _MULTIPLEX_RATE_HZ == 0


def fm_center_frequency(station_hz: int, center_hz: int, sample_rate_hz: int) -> int:
    """Return the centre of a band that suits the station: `center_hz` whenever possible (AD-17).

    Receivers have a false carrier at the centre of their band, and are weak at its edges.
    """
    distance = abs(station_hz - center_hz)
    if 150_000 <= distance <= sample_rate_hz / 2 - 200_000:
        return center_hz
    return station_hz - 300_000


def is_station_received(station_hz: int, center_hz: int, sample_rate_hz: int) -> bool:
    return abs(station_hz - center_hz) + _STATION_HALF_WIDTH_HZ <= sample_rate_hz / 2


def _lowpass(taps: int, cutoff_hz: float, rate_hz: int) -> np.ndarray:
    k = np.arange(taps) - (taps - 1) / 2
    response = np.sinc(2 * cutoff_hz / rate_hz * k) * np.blackman(taps)
    return response / response.sum()


class _Channel:
    """Shift to zero, filter and decimate, from the FFT of a frame of `size` samples."""

    def __init__(self, response: np.ndarray, decimation: int, shift: int) -> None:
        size = len(response)
        kept = size // decimation
        baseband = np.fft.fftfreq(kept, 1 / kept).astype(int)
        self._bins = (baseband + shift) % size
        self._response = (response[baseband] / decimation).astype(np.complex64)

    def take(self, spectrum: np.ndarray) -> np.ndarray:
        return np.fft.ifft(spectrum[self._bins] * self._response)


class _Frames:
    """Cut a stream into frames of `size` samples that overlap."""

    def __init__(self, size: int, overlap: int, dtype: type) -> None:
        self._size, self._overlap = size, overlap
        self._samples = np.zeros(overlap, dtype)

    def add(self, samples: np.ndarray) -> list[np.ndarray]:
        stream = np.concatenate([self._samples, samples])
        hop = self._size - self._overlap
        count = max(0, (len(stream) - self._overlap) // hop)
        self._samples = stream[count * hop :]
        return [stream[k * hop : k * hop + self._size] for k in range(count)]


class _Demodulator:
    """Take one station out of the band and follow its frequency: this gives the multiplex."""

    def __init__(self, sample_rate_hz: int, offset_hz: int) -> None:
        decimation = sample_rate_hz // _MULTIPLEX_RATE_HZ
        size, overlap = _STATION_SIZE * decimation, _STATION_OVERLAP * decimation
        taps = _lowpass(12 * decimation + 1, _STATION_HALF_WIDTH_HZ, sample_rate_hz)
        shift = round(offset_hz * size / sample_rate_hz)
        self._channel = _Channel(np.fft.fft(taps, size), decimation, shift)
        self._frames = _Frames(size, overlap, np.complex64)
        # The shift is a whole number of FFT points: what is left of the offset is constant.
        self._remainder_hz = offset_hz - shift * sample_rate_hz / size
        # It turns by whole cycles over a frame, not from one frame to the next.
        self._turn = np.exp(2j * np.pi * (shift * (size - overlap) % size) / size)
        self._last = np.complex64(0)

    def add(self, samples: np.ndarray) -> np.ndarray:
        parts = [np.zeros(0, np.float32)]
        for frame in self._frames.add(samples):
            station = self._channel.take(np.fft.fft(frame))[_STATION_OVERLAP:]
            joined = np.concatenate([[self._last], station])
            parts.append(np.angle(joined[1:] * np.conj(joined[:-1])))
            self._last = station[-1] * self._turn
        frequency_hz = np.concatenate(parts) * (_MULTIPLEX_RATE_HZ / (2 * np.pi))
        return ((frequency_hz - self._remainder_hz) / _DEVIATION_HZ).astype(np.float32)


class _MultiplexDecoder:
    """Turn the multiplex into the left and right channels, and read the RDS."""

    def __init__(self) -> None:
        def response(cutoff_hz: float) -> np.ndarray:
            # As many taps everywhere: the pilot has the delay of what it demodulates.
            return np.fft.fft(_lowpass(_SOUND_TAPS, cutoff_hz, _MULTIPLEX_RATE_HZ), _SOUND_SIZE)

        frequency_hz = np.fft.fftfreq(_SOUND_SIZE, 1 / _MULTIPLEX_RATE_HZ)
        sound = response(16_500) / (1 + 2j * np.pi * frequency_hz * _DEEMPHASIS_S)
        point_hz = _MULTIPLEX_RATE_HZ // _SOUND_SIZE
        self._sum = _Channel(sound, _SOUND_DECIMATION, 0)
        self._pilot = _Channel(response(500), _SOUND_DECIMATION, 19_000 // point_hz)
        self._difference = _Channel(sound, _SOUND_DECIMATION, 38_000 // point_hz)
        symbols = np.fft.fft(symbol_filter(_SOUND_TAPS, _MULTIPLEX_RATE_HZ), _SOUND_SIZE)
        self._symbols = _Channel(symbols, _RDS_DECIMATION, SUBCARRIER_HZ // point_hz)
        self.rds = RdsDecoder()
        self.restart()
        self.stereo = False
        self._contradictions = 0  # frames in a row that disagree with `stereo`

    def restart(self) -> None:
        self._frames = _Frames(_SOUND_SIZE, _SOUND_OVERLAP, np.float32)
        self.rds.restart()

    def add(self, multiplex: np.ndarray) -> np.ndarray:
        """Return the sound (n x 2), where 1.0 is the full deviation."""
        parts = [np.zeros((0, 2))]
        for frame in self._frames.add(multiplex):
            spectrum = np.fft.fft(frame)
            symbols = self._symbols.take(spectrum)
            self.rds.add_samples(symbols[_SOUND_OVERLAP // _RDS_DECIMATION :])
            first = _SOUND_OVERLAP // _SOUND_DECIMATION
            total = self._sum.take(spectrum)[first:].real
            pilot = self._pilot.take(spectrum)[first:]
            self._look_for_stereo(pilot)
            if self.stereo:
                # The square of the pilot is the missing carrier of the difference, at 38 kHz.
                carrier = pilot / np.maximum(np.abs(pilot), 1e-9)
                difference = self._difference.take(spectrum)[first:]
                side = 2 * (difference * np.conj(carrier**2) * -1j).real
                parts.append(np.stack([total + side, total - side], axis=1))
            else:
                parts.append(np.stack([total, total], axis=1))
        return np.concatenate(parts)

    def _look_for_stereo(self, pilot: np.ndarray) -> None:
        power = np.mean(np.abs(pilot) ** 2) + 1e-20
        steadiness = np.abs(np.mean(pilot)) ** 2 / power
        level = 2 * np.sqrt(power)  # the channel holds half of a real tone
        needed = _STILL_STEADY if self.stereo else _STEADY_ENOUGH
        if (level >= _MIN_PILOT_LEVEL and steadiness >= needed) == self.stereo:
            self._contradictions = 0
            return
        self._contradictions += 1
        if self._contradictions >= (_FRAMES_TO_LOSE if self.stereo else _FRAMES_TO_DETECT):
            self.stereo = not self.stereo
            self._contradictions = 0


class FmReceiver:
    """Play one station, `offset_hz` away from the centre of the band."""

    def __init__(self, sample_rate_hz: int, offset_hz: int) -> None:
        if not can_play_fm(sample_rate_hz):
            raise ValueError(f"no FM sound at {sample_rate_hz} samples per second")
        self._sample_rate_hz = sample_rate_hz
        self._offset_hz = offset_hz
        self._decoder = _MultiplexDecoder()
        self.restart()

    @property
    def stereo(self) -> bool:
        """Whether the station sends a stereo signal."""
        return self._decoder.stereo

    @property
    def name(self) -> str | None:
        """The last name received whole from the station (RDS)."""
        return self._decoder.rds.name

    @property
    def text(self) -> str | None:
        """The last text received whole from the station (RDS)."""
        return self._decoder.rds.text

    def restart(self) -> None:
        """The next samples do not follow the previous ones. The name and the text stay."""
        self._demodulator = _Demodulator(self._sample_rate_hz, self._offset_hz)
        self._decoder.restart()
        self._sound = np.zeros((0, 2))

    def add(self, samples: np.ndarray) -> list[np.ndarray]:
        """Add complex samples. Return the completed packets (PACKET_SAMPLES x 2, int16)."""
        sound = self._decoder.add(self._demodulator.add(samples))
        self._sound = np.concatenate([self._sound, sound])
        count = len(self._sound) // PACKET_SAMPLES
        ready, self._sound = np.split(self._sound, [count * PACKET_SAMPLES])
        clipped = np.clip(np.round(ready * 32_768), -32_768, 32_767).astype("<i2")
        return list(clipped.reshape(count, PACKET_SAMPLES, 2))
