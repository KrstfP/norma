import struct

import numpy as np

from sdrlab.adapters.inbound.web.messages import decode_ack, encode_sound
from sdrlab.adapters.inbound.web.sound import SoundSender, _Listener


def test_a_packet_has_its_number_then_left_and_right_in_turn() -> None:
    samples = np.tile(np.array([[1, -2]], "<i2"), (2400, 1))
    message = encode_sound(7, samples)
    assert len(message) == 9608
    assert struct.unpack("<BBHIhhh", message[:14]) == (1, 2, 2400, 7, 1, -2, 1)


def test_the_sound_has_its_own_confirmation() -> None:
    assert decode_ack('{"type": "ack", "packet_number": 5}', "packet_number") == 5
    assert decode_ack('{"type": "ack", "line_number": 5}', "packet_number") is None


def test_a_late_browser_loses_its_oldest_waiting_packets() -> None:
    sender, listener = SoundSender(), _Listener()
    sender._connected.add(listener)

    def publish(numbers: range) -> None:
        for number in numbers:
            sender.publish(number, np.zeros((1, 2), "<i2"))

    def send() -> list[int]:
        messages = iter(listener.next_packet, None)
        return [struct.unpack_from("<I", message, 4)[0] for message in messages]

    publish(range(10))
    assert send() == list(range(10))
    publish(range(10, 40))
    assert send() == []
    listener.confirm(4)
    assert send() == [30, 31, 32, 33, 34]
    sender.forget_waiting()
    listener.confirm(34)
    assert send() == []
