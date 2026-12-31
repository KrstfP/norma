"""Name and text of an FM station, from the data it sends with its sound (RDS, IEC 62106)."""

from collections import deque

import numpy as np

SUBCARRIER_HZ = 57_000
SYMBOL_RATE_HZ = 12_000  # rate of the samples that RdsDecoder takes

_BIT_RATE_HZ = 1_187.5
_BIT_SAMPLES = SYMBOL_RATE_HZ / _BIT_RATE_HZ
_CYCLE = 192  # samples: exactly 19 bits
_KEPT = 24  # samples of the previous call, more than the clock can go back
_CLOCK_MEMORY = 0.9  # what each call keeps of the former ones

_BLOCK_BITS = 26
_GENERATOR = 0b101_1011_1001  # x^10 + x^8 + x^7 + x^5 + x^4 + x^3 + 1
# What is added to the check of a block gives its place in the group. The third has two forms.
_PLACES = {0x0FC: 0, 0x198: 1, 0x168: 2, 0x350: 2, 0x1B4: 3}
_WRONG_BLOCKS_TO_LOSE = 20  # in a row, 0.4 s

_END_OF_TEXT = 0x0D
# The Latin table of the standard, from 0x20 to 0xFE. It differs from ASCII in 0x24, 0x5E, 0x60
# and 0x7E.
_CHARACTERS = (
    " !\"#¤%&'()*+,-./0123456789:;<=>?"
    "@ABCDEFGHIJKLMNOPQRSTUVWXYZ[\\]―_"
    "‖abcdefghijklmnopqrstuvwxyz{|}¯ "
    "áàéèíìóòúùÑÇŞβ¡Ĳâäêëîïôöûüñçşǧıĳ"
    "ªα©‰Ǧěňőπ€£$←↑→↓º¹²³±İńűµ¿÷°¼½¾§"
    "ÁÀÉÈÍÌÓÒÚÙŘČŠŽÐĿÂÄÊËÎÏÔÖÛÜřčšžđŀ"
    "ÃÅÆŒŷÝÕØÞŊŔĆŚŹŦðãåæœŵýõøþŋŕćśźŧ"
)


def symbol_filter(taps: int, rate_hz: int) -> np.ndarray:
    """Return the filter that suits the symbols: its output is the highest in their middle.

    A symbol is two opposite impulses, half a bit apart, shaped by cos(pi f T / 4) up to 2 / T,
    where T lasts one bit.
    """
    times = (np.arange(taps) - (taps - 1) / 2) * _BIT_RATE_HZ / rate_hz  # in bits
    frequency = np.linspace(0, 2, 201)  # per bit
    response = np.cos(np.pi * frequency / 4) * np.sin(np.pi * frequency / 2)
    waves = np.sin(2 * np.pi * np.outer(times, frequency))
    return waves @ response / rate_hz


class _BitReader:
    """Read the bits of the symbols, whatever the phase of their carrier."""

    def __init__(self) -> None:
        self._kept = np.zeros(_KEPT, complex)
        self._position = 0  # of the next sample, within a cycle
        self._clock = 0j  # its phase shows where the energy is the highest
        self._next = 0.0  # middle of the next symbol, in samples from the next one
        self._last = 0j

    def add(self, samples: np.ndarray) -> np.ndarray:
        turns = (self._position + np.arange(len(samples))) % _CYCLE / _BIT_SAMPLES
        energy = np.sum(np.abs(samples) ** 2 * np.exp(-2j * np.pi * turns))
        self._clock = _CLOCK_MEMORY * self._clock + energy
        # Move to the nearest middle: a slow drift never skips a bit, nor reads one twice.
        middle = -np.angle(self._clock) / (2 * np.pi)
        error = (self._position + self._next) / _BIT_SAMPLES - middle
        start = self._next - (error - round(error)) * _BIT_SAMPLES

        times = np.arange(start, len(samples) - 1, _BIT_SAMPLES)
        stream = np.concatenate([self._kept, samples])
        symbols = np.interp(times + _KEPT, np.arange(len(stream)), stream)
        self._kept = stream[-_KEPT:]
        self._position = (self._position + len(samples)) % _CYCLE
        self._next = start + len(times) * _BIT_SAMPLES - len(samples)

        joined = np.concatenate([[self._last], symbols])
        self._last = joined[-1]
        # A 1 inverts the symbol, a 0 repeats it.
        return (joined[1:] * np.conj(joined[:-1])).real < 0


def _place(block: int) -> int | None:
    """Return the place of these 26 bits in their group, or None when they are wrong."""
    for bit in range(_BLOCK_BITS - 1, 9, -1):
        if block >> bit & 1:
            block ^= _GENERATOR << (bit - 10)
    return _PLACES.get(block)


class _BlockReader:
    """Find the blocks among the bits. A wrong block is thrown away, never corrected."""

    def __init__(self) -> None:
        self._bits = 0  # the last 26
        self._found: deque[tuple[int | None, int]] = deque(maxlen=_BLOCK_BITS)
        self._place: int | None = None  # of the block being received; None while searching
        self._missing = 0  # bits before the end of this block
        self._wrong = 0  # blocks in a row

    def add(self, bit: bool) -> list[tuple[int, int | None]]:
        """Return the blocks that end here: their place, and their word if it is right."""
        self._bits = (self._bits << 1 | bool(bit)) & ((1 << _BLOCK_BITS) - 1)
        if self._place is None:
            return self._search()
        self._missing -= 1
        if self._missing:
            return []
        place = self._place
        right = _place(self._bits) == place
        self._wrong = 0 if right else self._wrong + 1
        self._place, self._missing = (place + 1) % 4, _BLOCK_BITS
        if self._wrong == _WRONG_BLOCKS_TO_LOSE:
            self._place = None
            self._found.clear()
        return [(place, self._bits >> 10 if right else None)]

    def _search(self) -> list[tuple[int, int | None]]:
        """Two right blocks that follow each other are enough."""
        place, word = _place(self._bits), self._bits >> 10
        if len(self._found) == _BLOCK_BITS and place is not None:
            former, former_word = self._found[0]
            if former is not None and (former + 1) % 4 == place:
                self._place, self._missing, self._wrong = (place + 1) % 4, _BLOCK_BITS, 0
                return [(former, former_word), (place, word)]
        self._found.append((place, word))
        return []


class _Message:
    """Characters that come in pairs, in any order and again and again."""

    def __init__(self, pairs: int, has_end: bool) -> None:
        self._count = pairs
        self._has_end = has_end
        self._pairs: dict[int, tuple[bytes, int, int]] = {}  # with first and last reception
        self._now = 0

    def add(self, address: int, word: int) -> str | None:
        """Return the message if it is whole, without the spaces around it.

        It is whole when all of its pairs were received before some instant, and received again
        after it, the same. So a new message is never mixed with the end of the former one.
        """
        self._now += 1
        characters = word.to_bytes(2)
        first = self._now
        if address in self._pairs:
            former, former_first, former_last = self._pairs[address]
            if characters == former:
                first = former_first
            else:
                # The message has changed. What came along with the former characters is no proof
                # any more, even if it comes back: the station may alternate two messages.
                self._pairs = {k: pair for k, pair in self._pairs.items() if pair[1] > former_last}
        self._pairs[address] = (characters, first, self._now)

        content, latest_first, earliest_last = b"", 0, self._now
        for place in range(self._count):
            if place not in self._pairs:
                return None
            characters, first, last = self._pairs[place]
            latest_first, earliest_last = max(latest_first, first), min(earliest_last, last)
            content += characters
            if self._has_end and _END_OF_TEXT in characters:
                content = content[: content.index(_END_OF_TEXT)]
                break
        if latest_first >= earliest_last:
            return None
        return "".join(map(_character, content)).strip(" ")


def _character(code: int) -> str:
    index = code - 0x20
    return _CHARACTERS[index] if 0 <= index < len(_CHARACTERS) else " "


class GroupReader:
    """Read the name and the text of the station from its bits."""

    def __init__(self) -> None:
        self.name: str | None = None
        self.text: str | None = None
        self._name = _Message(4, has_end=False)
        self._texts = (_Message(32, has_end=True), _Message(16, has_end=True))  # versions A, B
        self.restart()

    def restart(self) -> None:
        """The next bits do not follow the previous ones."""
        self._blocks = _BlockReader()
        self._group: dict[int, int] = {}  # the right words, by place

    def add(self, bits: np.ndarray) -> None:
        for bit in bits.tolist():
            for place, word in self._blocks.add(bit):
                if place == 0:
                    self._group.clear()
                if word is not None:
                    self._group[place] = word
                if place == 3:
                    self._read_group()
                    self._group.clear()

    def _read_group(self) -> None:
        second, third, fourth = map(self._group.get, (1, 2, 3))
        if second is None:
            return
        kind, version, address = second >> 12, second >> 11 & 1, second & 0xF
        if kind == 0 and fourth is not None:
            name = self._name.add(address & 0b11, fourth)
            self.name = self.name if name is None else name or None
        elif kind == 2:
            # A group holds two pairs of the text in version A, and only one in version B.
            pairs = (
                [(address, fourth)]
                if version
                else [(2 * address, third), (2 * address + 1, fourth)]
            )
            for place, word in pairs:
                if word is not None:
                    text = self._texts[version].add(place, word)
                    self.text = self.text if text is None else text or None


class RdsDecoder(GroupReader):
    """Read the same from the subcarrier: shifted to zero, through `symbol_filter`."""

    def restart(self) -> None:
        super().restart()
        self._bits = _BitReader()

    def add_samples(self, samples: np.ndarray) -> None:
        self.add(self._bits.add(samples))
