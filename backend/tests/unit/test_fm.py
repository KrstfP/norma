import numpy as np
import pytest

from sdrlab.core.domain.fm import FmReceiver, can_play_fm, fm_center_frequency

RATE_HZ = 2_400_000
OFFSET_HZ = 300_050  # between two points of the FFT
BLOCK = 60_000


def station(
    seconds: float, left_hz: float, right_hz: float, pilot: float = 0.1, noise: float = 0.0
) -> np.ndarray:
    """The multiplex of the FM broadcast standard, 0.9 for the sound and 0.1 for the pilot."""
    t = np.arange(int(seconds * RATE_HZ)) / RATE_HZ
    left, right = np.sin(2 * np.pi * left_hz * t), np.sin(2 * np.pi * right_hz * t)
    multiplex = 0.45 * (left + right)
    if pilot:
        multiplex += 0.45 * (left - right) * np.sin(2 * np.pi * 38_000 * t)
        multiplex += pilot * np.sin(2 * np.pi * 19_000 * t)
    phase = 2 * np.pi * np.cumsum(75_000 * multiplex + OFFSET_HZ) / RATE_HZ
    hiss = np.random.default_rng(1).normal(0, noise, (2, len(t)))
    return (0.4 * np.exp(1j * phase) + hiss[0] + 1j * hiss[1]).astype(np.complex64)


def play(receiver: FmReceiver, samples: np.ndarray) -> np.ndarray:
    packets = [
        packet
        for start in range(0, len(samples), BLOCK)
        for packet in receiver.add(samples[start : start + BLOCK])
    ]
    return np.concatenate(packets) / 32_768


def amplitude(sound: np.ndarray, hz: int) -> np.ndarray:
    last = sound[-24_000:]  # 0.5 s
    t = np.arange(len(last)) / 48_000
    return 2 * np.abs(np.mean(last * np.exp(-2j * np.pi * hz * t)[:, None], axis=0))


def deemphasis(hz: float) -> float:
    return 1 / np.hypot(1, 2 * np.pi * hz * 50e-6)


@pytest.mark.parametrize("noise", [0, 0.1])
def test_each_channel_keeps_its_level_and_stays_apart(noise: float) -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    sound = play(receiver, station(1.2, 1000, 5000, noise=noise))
    assert receiver.stereo
    low, high = amplitude(sound, 1000), amplitude(sound, 5000)
    assert low[0] == pytest.approx(0.9 * deemphasis(1000), rel=0.05)
    assert high[1] == pytest.approx(0.9 * deemphasis(5000), rel=0.05)
    assert low[1] < low[0] / 10
    assert high[0] < high[1] / 10


def test_a_mono_station_is_the_same_on_both_sides() -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    sound = play(receiver, station(0.8, 1000, 1000, pilot=0))
    assert not receiver.stereo
    assert np.array_equal(sound[:, 0], sound[:, 1])
    assert amplitude(sound, 1000)[0] == pytest.approx(0.9 * deemphasis(1000), rel=0.05)


@pytest.mark.parametrize("seed", range(3))
def test_noise_is_not_stereo(seed: int) -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    noise = np.random.default_rng(seed).normal(0, 0.05, (RATE_HZ, 2))
    for block in np.split(noise @ [1, 1j], 40):
        receiver.add(block.astype(np.complex64))
        assert not receiver.stereo


def test_the_sound_does_not_depend_on_the_blocks() -> None:
    samples = station(0.4, 1000, 3000)
    whole = np.concatenate(FmReceiver(RATE_HZ, OFFSET_HZ).add(samples))
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    parts = [p for part in np.array_split(samples, 77) for p in receiver.add(part)]
    assert np.abs(np.concatenate(parts).astype(int) - whole).max() <= 1


def test_a_restart_keeps_the_stereo() -> None:
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    samples = station(0.6, 1000, 5000)
    play(receiver, samples)
    receiver.restart()
    sound = play(receiver, samples[123_457:])
    assert receiver.stereo
    assert amplitude(sound, 1000)[1] < amplitude(sound, 1000)[0] / 10


def test_a_sound_too_loud_is_clipped() -> None:
    t = np.arange(RATE_HZ // 2) / RATE_HZ
    deviation = 110_000 * np.sin(2 * np.pi * 50 * t)
    samples = np.exp(2j * np.pi * np.cumsum(deviation + OFFSET_HZ) / RATE_HZ)
    receiver = FmReceiver(RATE_HZ, OFFSET_HZ)
    sound = play(receiver, samples.astype(np.complex64))[4_800:, 0]
    assert sound.max() > 0.99
    assert np.abs(np.diff(sound)).max() < 0.1  # an overflow would jump from one end to the other


@pytest.mark.parametrize(
    ("rate", "accepted"),
    [(1_200_000, True), (2_400_000, True), (960_000, False), (2_048_000, False)],
)
def test_sample_rates(rate: int, accepted: bool) -> None:
    assert can_play_fm(rate) is accepted


@pytest.mark.parametrize(
    ("station_hz", "center_hz"),
    [
        (100_150_000, 100_000_000),
        (101_000_000, 100_000_000),
        (99_000_000, 100_000_000),
        (100_149_999, 99_849_999),
        (101_000_001, 100_700_001),
    ],
)
def test_the_band_moves_only_when_needed(station_hz: int, center_hz: int) -> None:
    assert fm_center_frequency(station_hz, 100_000_000, RATE_HZ) == center_hz
