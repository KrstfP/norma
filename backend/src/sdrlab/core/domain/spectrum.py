"""Spectrum lines computed from IQ samples."""

from dataclasses import dataclass

import numpy as np

from .iq import IqBlock, to_complex

POINTS = 2048
LINES_PER_SECOND = 20

_FLOOR_POWER = 1e-20  # -200 dBFS, so that silence has a level


def _blackman_harris(length: int) -> np.ndarray:
    """4-term Blackman-Harris window: a carrier between two points loses at most 0.83 dB."""
    phase = 2 * np.pi * np.arange(length) / length
    return (
        0.35875
        - 0.48829 * np.cos(phase)
        + 0.14128 * np.cos(2 * phase)
        - 0.01168 * np.cos(3 * phase)
    )


_WINDOW = _blackman_harris(POINTS)


def spectrum_dbfs(segments: np.ndarray) -> np.ndarray:
    """Return the mean power spectrum of `segments` (n x POINTS), frequencies ascending.

    0 dBFS is a complex sinusoid at full scale.
    """
    spectra = np.fft.fftshift(np.fft.fft(segments * _WINDOW, axis=1), axes=1) / _WINDOW.sum()
    power = np.mean(spectra.real**2 + spectra.imag**2, axis=0)
    return 10 * np.log10(np.maximum(power, _FLOOR_POWER))


@dataclass(frozen=True)
class SpectrumLine:
    number: int
    time_s: float  # POSIX time of the last sample
    center_frequency_hz: int
    sample_rate_hz: int
    gain_db: float
    levels_dbfs: np.ndarray


class LineBuilder:
    """Cut a stream of IQ blocks into spectrum lines of equal duration.

    Each line averages `ffts_per_line` FFTs spread evenly over its duration (AD-11). Lost samples
    count as elapsed time, and no FFT ever spans a loss.
    """

    def __init__(self, ffts_per_line: int) -> None:
        if ffts_per_line < 1:
            raise ValueError("at least one FFT per line is required")
        self._ffts_per_line = ffts_per_line
        self._next_number = 0
        self._settings: tuple[int, int, float, str] | None = None

    def add(self, block: IqBlock, end_time_s: float) -> list[SpectrumLine]:
        """Add a block whose last sample was taken at `end_time_s`. Return the completed lines."""
        settings = (
            block.center_frequency_hz,
            block.sample_rate_hz,
            block.gain_db,
            block.sample_format,
        )
        if settings != self._settings or block.restarted:
            self._start_stream(settings, block)
        elif block.lost_samples:
            # Positions are counted in samples from the start of the current line.
            self._start = self._end + block.lost_samples
            self._end = self._start
            self._samples = block.samples[:0]
        self._samples = np.concatenate([self._samples, block.samples])
        self._end += block.sample_count

        lines = []
        while True:
            self._take_segments()
            if self._end < self._line_length:
                break
            if self._segments:
                last_sample_time_s = (
                    end_time_s - (self._end - self._line_length) / block.sample_rate_hz
                )
                lines.append(self._finish_line(block, last_sample_time_s))
            self._start -= self._line_length
            self._end -= self._line_length
            self._segment_index = 0
        self._drop_used_samples()
        return lines

    def _start_stream(self, settings: tuple[int, int, float, str], block: IqBlock) -> None:
        line_length = block.sample_rate_hz // LINES_PER_SECOND
        if line_length < POINTS:
            raise ValueError(f"a line of {line_length} samples is too short for one FFT")
        self._settings = settings
        self._line_length = line_length
        # The FFTs overlap when their number exceeds what fits side by side.
        self._spacing = min(
            line_length // self._ffts_per_line,
            (line_length - POINTS) // max(1, self._ffts_per_line - 1),
        )
        self._start = self._end = 0
        self._samples = block.samples[:0]
        self._segments: list[np.ndarray] = []
        self._segment_index = 0

    def _take_segments(self) -> None:
        while self._segment_index < self._ffts_per_line:
            offset = self._segment_index * self._spacing - self._start
            if self._start + offset + POINTS > self._end:
                break
            if offset >= 0:
                self._segments.append(self._samples[2 * offset : 2 * (offset + POINTS)])
            self._segment_index += 1

    def _finish_line(self, block: IqBlock, time_s: float) -> SpectrumLine:
        segments = np.stack([to_complex(s, block.sample_format) for s in self._segments])
        line = SpectrumLine(
            number=self._next_number,
            time_s=time_s,
            center_frequency_hz=block.center_frequency_hz,
            sample_rate_hz=block.sample_rate_hz,
            gain_db=block.gain_db,
            levels_dbfs=spectrum_dbfs(segments),
        )
        self._next_number += 1
        self._segments = []
        return line

    def _drop_used_samples(self) -> None:
        if self._segment_index < self._ffts_per_line:
            needed_from = self._segment_index * self._spacing
        else:
            needed_from = self._line_length
        used = min(max(0, needed_from - self._start), len(self._samples) // 2)
        self._samples = self._samples[2 * used :]
        self._start += used
