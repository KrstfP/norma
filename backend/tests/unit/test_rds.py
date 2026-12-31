import numpy as np
import pytest

from sdrlab.core.domain.fm import FmReceiver
from sdrlab.core.domain.rds import GroupReader

NAME = "SDR LAB "
TEXT = "Soixante-quatre lettres exactement, pour remplir tout le texte.."
RATE_HZ = 2_400_000
OFFSET_HZ = 300_050

# The checks of the words with a single bit, from the highest (EN 50067, annex B).
CHECKS = [
    *(0b0001110111, 0b1011100111, 0b1110101111, 0b1100001011, 0b1101011001, 0b1101110000),
    *(0b0110111000, 0b0011011100, 0b0001101110, 0b0000110111, 0b1011000111, 0b1110111111),
    *(0b1100000011, 0b1101011101, 0b1101110010, 0b0110111001),
]
OFFSETS = {"A": 0x0FC, "B": 0x198, "C": 0x168, "C'": 0x350, "D": 0x1B4}


def group(second: int, third: int, fourth: int, wrong: str = "") -> list[int]:
    """Return the 104 bits of a group. The blocks named in `wrong` arrive with an error."""
    bits = []
    names = ("A", "B", "C'" if second >> 11 & 1 else "C", "D")
    for name, word in zip(names, (0xF201, second, third, fourth), strict=True):
        check = OFFSETS[name]
        for place, value in enumerate(CHECKS):
            if word >> (15 - place) & 1:
                check ^= value
        block = word << 10 | check
        if name[0] in wrong:
            block ^= 0b1011 << 12
        bits += [block >> bit & 1 for bit in range(25, -1, -1)]
    return bits


def name_group(name: str, address: int, wrong: str = "") -> list[int]:
    word = int.from_bytes(name.encode()[2 * address : 2 * address + 2])
    return group(address, 0xE0CD, word, wrong)


def text_group(text: bytes, address: int, wrong: str = "") -> list[int]:
    part = text[4 * address : 4 * address + 4].ljust(4)
    third, fourth = int.from_bytes(part[:2]), int.from_bytes(part[2:])
    return group(0x2000 | address, third, fourth, wrong)


def whole_name(name: str) -> list[int]:
    return [bit for address in range(4) for bit in name_group(name, address)]


def whole_text(text: bytes) -> list[int]:
    return [bit for address in range(-(-len(text) // 4)) for bit in text_group(text, address)]


def read(reader: GroupReader, bits: list[int]) -> tuple[str | None, str | None]:
    reader.add(np.array(bits))
    return reader.name, reader.text


def test_a_name_and_a_text_must_come_twice() -> None:
    reader = GroupReader()
    once = whole_name(NAME) + whole_text(TEXT.encode())
    assert read(reader, once) == (None, None)
    assert read(reader, once) == ("SDR LAB", TEXT)


def test_a_second_name_is_never_mixed_with_a_first_one_received_in_part() -> None:
    reader = GroupReader()
    # The end of the first name is lost, then the beginning of the second one.
    first = [name_group("RADIO UN", address) for address in (0, 1, 2)]
    second = [name_group("RADIO 42", address) for address in (3,)]
    for bits in 3 * first + 3 * second:
        assert read(reader, bits)[0] is None
    assert read(reader, 2 * whole_name("RADIO 42"))[0] == "RADIO 42"


def test_a_name_that_comes_back_is_not_mixed_with_the_other_one() -> None:
    reader = GroupReader()
    read(reader, 2 * whole_name("SDR LAB "))
    # The first two letters of the other name are always lost.
    other = [bit for k in range(4) for bit in name_group("JAZZ FM ", k, "" if k else "D")]
    assert read(reader, 2 * other)[0] == "SDR LAB"
    for address in 2 * list(range(4)):
        assert read(reader, name_group("SDR LAB ", address))[0] == "SDR LAB"


def test_a_change_waits_for_the_whole_new_message() -> None:
    reader = GroupReader()
    former, new = b"Bonjour a tous\r", b"Bonjour, voici la meteo du jour\r"
    assert read(reader, 2 * whole_text(former))[1] == "Bonjour a tous"
    seen = [read(reader, text_group(new, address))[1] for address in 3 * list(range(8))]
    # Both begin with "Bonjou", over two groups: they count only once the text is known to be new.
    assert seen == 17 * ["Bonjour a tous"] + 7 * ["Bonjour, voici la meteo du jour"]


@pytest.mark.parametrize("wrong", ["B", "D"])
def test_a_wrong_block_gives_nothing(wrong: str) -> None:
    reader = GroupReader()
    read(reader, whole_name(NAME))
    for _ in range(4):
        damaged = [b for address in range(4) for b in name_group("ABCDEFGH", address, wrong)]
        assert read(reader, damaged)[0] is None
    assert read(reader, whole_name(NAME))[0] == "SDR LAB"


def test_the_right_half_of_a_text_group_counts() -> None:
    reader = GroupReader()
    text = b"Bonjour\r"
    halves = [
        bit for wrong in "CD" for address in (0, 1) for bit in text_group(text, address, wrong)
    ]
    assert read(reader, 2 * halves)[1] == "Bonjour"


def test_the_blocks_are_found_again_after_a_missing_bit() -> None:
    reader = GroupReader()
    read(reader, whole_name(NAME))
    assert read(reader, whole_name("AUTRE FM")[1:])[0] is None
    assert read(reader, 3 * whole_name("AUTRE FM"))[0] == "AUTRE FM"


def test_a_restart_keeps_what_was_received() -> None:
    reader = GroupReader()
    read(reader, whole_name(NAME))
    reader.restart()
    assert read(reader, whole_name(NAME)[33:] + whole_name(NAME)[:104])[0] == "SDR LAB"
    reader.restart()
    assert reader.name == "SDR LAB"


@pytest.mark.parametrize(
    ("sent", "text"),
    [
        (b"  \x82t\x82 \xa9 5\r  ", "été € 5"),
        (b"\x00a\x0ab\xff\r", "a b"),  # these three codes give no character
        (b"\r", None),
        (b" " * 64, None),
    ],
)
def test_characters(sent: bytes, text: str | None) -> None:
    reader = GroupReader()
    read(reader, 2 * whole_text(b"Avant\r"))
    assert read(reader, 2 * whole_text(sent))[1] == text


def test_version_b_and_other_groups() -> None:
    reader = GroupReader()
    text = b"32 lettres dans cette version B."
    pairs = [int.from_bytes(text[k : k + 2]) for k in range(0, 32, 2)]
    bits = [bit for k, pair in enumerate(pairs) for bit in group(0x2800 | k, 0xF201, pair)]
    other = [bit for k in range(4) for bit in group(0xE000 | k, 0x4142, 0x4344)]
    assert read(reader, 2 * (bits + other)) == (None, text.decode())


@pytest.mark.parametrize("seed", range(3))
def test_random_bits_are_nothing(seed: int) -> None:
    bits = np.random.default_rng(seed).integers(0, 2, 120_000)
    assert read(GroupReader(), bits.tolist()) == (None, None)


def station(bits: list[int], pilot: float, clock_ppm: float = 0, noise: float = 0) -> np.ndarray:
    """An FM station with a sound at 1 kHz. Each symbol is one period of a sine."""
    bit_rate = 1187.5 * (1 + clock_ppm * 1e-6)
    t = np.arange(int(len(bits) / bit_rate * RATE_HZ)) / RATE_HZ
    levels = np.cumprod(1 - 2 * np.array(bits))
    place = t * bit_rate
    symbols = levels[place.astype(int)] * np.sin(2 * np.pi * place)
    multiplex = 0.8 * np.sin(2 * np.pi * 1000 * t) + pilot * np.sin(2 * np.pi * 19_000 * t)
    multiplex += 0.03 * symbols * np.cos(2 * np.pi * 57_000 * (1 + clock_ppm * 1e-6) * t + 1)
    phase = 2 * np.pi * np.cumsum(75_000 * multiplex + OFFSET_HZ) / RATE_HZ
    hiss = np.random.default_rng(1).normal(0, noise, (2, len(t)))
    return (0.4 * np.exp(1j * phase) + hiss[0] + 1j * hiss[1]).astype(np.complex64)


@pytest.mark.parametrize(
    ("pilot", "clock_ppm", "noise"), [(0.1, 0, 0.05), (0, 0, 0), (0.1, 100, 0), (0.1, -100, 0)]
)
def test_the_signal_of_a_station(pilot: float, clock_ppm: float, noise: float) -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    bits = 4 * (whole_name(NAME) + whole_text(b"Bonjour \x85 tous\r"))
    for part in np.array_split(station(bits, pilot, clock_ppm, noise), 77):
        receiver.add(part)
    assert (receiver.name, receiver.text) == ("SDR LAB", "Bonjour ì tous")


def test_lost_samples_do_not_clear_the_name() -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    samples = station(6 * whole_name(NAME), 0.1)
    receiver.add(samples)
    assert receiver.name == "SDR LAB"
    receiver.restart()
    receiver.add(samples[:1_234_567])
    assert receiver.name == "SDR LAB"
