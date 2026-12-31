"""The RDS signal of the test station, made from the broadcasting standard (IEC 62106, EN 50067).

It never reads the decoder of SDR Lab. The station sends its groups in this order, without end:
its name (0A), its text (2A), and from time to time the name of another network (14A), which is not
the name of the station.
"""

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np

SAMPLE_RATE_HZ = 2_400_000
DEVIATION_HZ = 2_000  # usual level of the RDS, for 75 kHz in all
SUBCARRIER_HZ = 57_000
# 1187.5 bits per second: 19 bits last exactly 38,400 samples.
BITS, SAMPLES = 19, 38_400

GENERATOR = 0b101_1011_1001  # x^10 + x^8 + x^7 + x^5 + x^4 + x^3 + 1
OFFSET_WORDS = {"A": 0x0FC, "B": 0x198, "C": 0x168, "C'": 0x350, "D": 0x1B4}
PROGRAMME = 0xF201
OTHER_PROGRAMME = 0xF202
OTHER_NAME = "AUTRE FM"
# The part of the character table that the tests use. The ASCII characters used keep their code.
CODES = {"é": 0x82, "è": 0x83, "à": 0x81, "ç": 0x9B, "ê": 0x92, "É": 0xC2}


@dataclass(frozen=True)
class Broadcast:
    """What the station sends. A name fills 8 characters and a text 64: spaces complete them."""

    name: str | None = None
    text: str | None = None
    version_b: bool = False  # groups 0B and 2B; the text then holds 32 characters
    text_flag: bool = False  # a station inverts it to announce a new text
    errors: float = 0.0  # share of the blocks that arrive wrong; their check shows it
    forged: bool = False  # half of the characters are wrong, with a right check


def encode(text: str) -> bytes:
    return bytes(CODES.get(character, ord(character)) for character in text)


def block(word: int, offset: str) -> int:
    """Return the 26 bits of a block: the word, then its check."""
    rest = word << 10
    for bit in range(25, 9, -1):
        if rest >> bit & 1:
            rest ^= GENERATOR << (bit - 10)
    return word << 10 | (rest ^ OFFSET_WORDS[offset])


class Station:
    """The bits of the station. They depend on `broadcast` when their group begins."""

    def __init__(self) -> None:
        self.broadcast: Broadcast | None = None
        self._random = np.random.default_rng(1)
        self._levels = np.zeros(0)  # +1 or -1 for each bit, after the differential coding
        self._first_bit = 0
        self._last_level = 1.0
        self._groups = self._schedule()
        self._forged = 0
        self._sent = {"name": 0, "text": 0, "other": 0}  # groups of each kind

    def _schedule(self) -> Iterator[list[int]]:
        while True:
            for index in range(8):
                now = self.broadcast or Broadcast()
                if index == 7 or (now.name is None and now.text is None):
                    yield self._other_network(now)
                elif now.text is None or (index % 2 == 0 and now.name is not None):
                    yield self._name(now)
                else:
                    yield self._text(now)

    def _next(self, kind: str, count: int) -> int:
        """Return the address of the next piece, out of `count`."""
        self._sent[kind] += 1
        return (self._sent[kind] - 1) % count

    def _characters(self, now: Broadcast, characters: bytes) -> int:
        """Return a piece of a name or of a text. No forged piece ever comes twice."""
        if now.forged and self._random.random() < 0.5:
            self._forged += 1
            number = self._forged
            characters = bytes(65 + number // 26**k % 26 for k in range(len(characters)))
        return int.from_bytes(characters)

    def _name(self, now: Broadcast) -> list[int]:
        address = self._next("name", 4)
        characters = encode(now.name).ljust(8)[2 * address : 2 * address + 2]
        second = 0x0 << 12 | now.version_b << 11 | 1 << 3 | address
        third = PROGRAMME if now.version_b else 0xE0CD  # no other frequency
        return self._group(now, second, third, self._characters(now, characters))

    def _text(self, now: Broadcast) -> list[int]:
        width = 2 if now.version_b else 4
        text = encode(now.text)
        if b"\r" not in text:
            text = text.ljust(16 * width)
        address = self._next("text", -(-len(text) // width))
        characters = text[width * address : width * (address + 1)].ljust(width)
        value = self._characters(now, characters)
        second = 0x2 << 12 | now.version_b << 11 | now.text_flag << 4 | address
        third = PROGRAMME if now.version_b else value >> 16
        return self._group(now, second, third, value & 0xFFFF)

    def _other_network(self, now: Broadcast) -> list[int]:
        address = self._next("other", 4)
        third = int.from_bytes(encode(OTHER_NAME)[2 * address : 2 * address + 2])
        return self._group(now, 0xE << 12 | address, third, OTHER_PROGRAMME)

    def _group(self, now: Broadcast, second: int, third: int, fourth: int) -> list[int]:
        offsets = ("A", "B", "C'" if second >> 11 & 1 else "C", "D")
        blocks = []
        for word, offset in zip((PROGRAMME, second, third, fourth), offsets, strict=True):
            value = block(word, offset)
            if self._random.random() < now.errors:
                # The check sees every burst of 10 bits at most.
                burst = int(self._random.integers(1, 1 << 10)) | 1
                value ^= burst << int(self._random.integers(0, 17))
            blocks.append(value)
        return blocks

    def _level(self, first: int, last: int) -> np.ndarray:
        """Return the levels of the bits `first` to `last`, not included."""
        while self._first_bit + len(self._levels) < last:
            bits = [value >> bit & 1 for value in next(self._groups) for bit in range(25, -1, -1)]
            # Differential coding: a 1 inverts the level, a 0 keeps it.
            levels = self._last_level * np.cumprod(1 - 2 * np.array(bits, float))
            self._last_level = levels[-1]
            self._levels = np.concatenate([self._levels, levels])
        kept = max(0, first - 1_000 - self._first_bit)
        self._levels, self._first_bit = self._levels[kept:], self._first_bit + kept
        return self._levels[first - self._first_bit : last - self._first_bit]

    def multiplex(self, position: int, count: int) -> np.ndarray:
        """Return the RDS from sample `position`, where 1 is its highest level."""
        step = 8  # the envelope is slow: it is drawn at 300 kHz
        places = np.arange(0, count + step, step)
        cycles, rest = divmod(position, SAMPLES)
        times = (rest + places) * BITS / SAMPLES  # in bits
        first = int(times[0]) - REACH
        last = int(times[-1]) + REACH + 2
        origin = cycles * BITS + REACH  # no bit before the first one
        levels = self._level(origin + first, origin + last)
        whole = times.astype(int)
        envelope = np.zeros(len(places))
        for shift in range(-REACH, REACH + 1):
            distance = times - whole - shift
            envelope += levels[whole + shift - first] * PULSE[np.rint(distance * GRID).astype(int)]
        samples = np.interp(np.arange(count), places, envelope)
        # In phase with the third harmonic of the pilot. 57 kHz turns by whole cycles in 1 ms.
        turns = (position + np.arange(count)) % 2_400 * SUBCARRIER_HZ / SAMPLE_RATE_HZ
        return samples * np.sin(2 * np.pi * turns)


def _pulse() -> np.ndarray:
    """Return the symbol of a 1, on GRID points per bit; negative times are at the end.

    The standard makes it from two opposite impulses, half a bit apart, and gives the filter:
    cos(pi f T / 4) up to 2 / T, where T lasts one bit. The first impulse is a quarter of a bit
    after the start of the bit.
    """
    frequency = np.linspace(0, 2, 2_001)  # in 1 / T
    response = np.cos(np.pi * frequency / 4)
    points = (REACH + 1) * GRID
    times = np.concatenate([np.arange(points + 1), np.arange(-points, 0)]) / GRID

    def impulse(at: np.ndarray) -> np.ndarray:
        waves = response * np.cos(2 * np.pi * np.outer(at, frequency))
        return np.trapezoid(waves, frequency, axis=1)

    pulse = impulse(times - 0.25) - impulse(times - 0.75)
    return pulse / np.abs(pulse).max()


REACH = 4  # bits on each side; the symbol has vanished there
GRID = 64  # points per bit
PULSE = _pulse()
