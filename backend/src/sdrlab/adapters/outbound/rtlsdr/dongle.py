"""The RTL-SDR dongle, through pyrtlsdr. Nothing else opens it (AD-9), and it only receives."""

from collections.abc import Callable
from typing import Protocol

from ....core.domain import ReceiverLimits
from ....core.ports import SourceAbsent


class Dongle(Protocol):
    """What the source needs from the driver.

    Any failure is an OSError with its message, or SourceAbsent when there is no dongle any more.
    """

    limits: ReceiverLimits
    sample_rate_hz: int  # the active one

    def set_center_frequency(self, frequency_hz: int) -> int:
        """Return the active frequency."""
        ...

    def set_gain(self, gain_db: float) -> float:
        """Return the active gain."""
        ...

    def read(self, on_samples: Callable[[bytes], None], size: int) -> None:
        """Hand over buffers of `size` bytes, valid during the call only, until `cancel`."""
        ...

    def cancel(self) -> None:
        """End `read`. Without effect when it has not started, or has ended."""
        ...

    def close(self) -> None: ...


# librtlsdr gives the type of the tuner, not its limits: these come from its documentation.
_TUNER_LIMITS_HZ = {
    1: (52_000_000, 2_200_000_000),  # E4000
    2: (22_000_000, 948_600_000),  # FC0012
    3: (22_000_000, 1_100_000_000),  # FC0013
    4: (146_000_000, 924_000_000),  # FC2580
    5: (24_000_000, 1_766_000_000),  # R820T, R820T2, R860
    6: (24_000_000, 1_766_000_000),  # R828D
}


_NOT_FOUND = "SDR not found"


class RtlSdrDongle:
    def __init__(self, sample_rate_hz: int) -> None:
        # Imported here: it needs librtlsdr, which only the machine with the dongle has (INV-4).
        from rtlsdr import RtlSdr, librtlsdr
        from rtlsdr.rtlsdr import LibUSBError

        class Device(RtlSdr):
            """pyrtlsdr closes a device that fails, or forgets one that fails to open.

            A closed device must not be used, and a forgotten one stays busy: only RtlSdrDongle
            closes it.
            """

            dev_p = None

            def __init__(self) -> None: ...

            def close(self) -> None: ...

        self._library = librtlsdr
        self._error = LibUSBError
        self._device = Device()
        try:
            if not librtlsdr.rtlsdr_get_device_count():
                raise SourceAbsent(_NOT_FOUND)
            self._device.open()
            self._set_up(sample_rate_hz)
        except OSError as error:
            self.close()
            raise self._cause(error) from error

    def _set_up(self, sample_rate_hz: int) -> None:
        self._device.sample_rate = sample_rate_hz
        self.sample_rate_hz = round(self._device.sample_rate)
        tuner = self._device.get_tuner_type()
        if tuner not in _TUNER_LIMITS_HZ:
            raise OSError(f"unknown RTL-SDR tuner type: {tuner}")
        self._gains = {tenths / 10: tenths for tenths in self._device.gain_values}
        if not self._gains:
            raise OSError("the RTL-SDR gives no gain")
        self.limits = ReceiverLimits(*_TUNER_LIMITS_HZ[tuner], tuple(sorted(self._gains)))
        self._device.set_manual_gain_enabled(True)
        # The samples received so far have other settings.
        self._check(self._library.rtlsdr_reset_buffer(self._handle), "Could not reset buffer")

    # The setters of pyrtlsdr close the device when it refuses a setting, and its getter rounds
    # the frequency to 1 kHz: the settings go through the library itself.

    @property
    def _handle(self) -> object:
        return self._device.dev_p

    def _check(self, result: int, message: str) -> None:
        if result < 0:
            raise self._cause(self._error(result, message))

    def _cause(self, error: OSError) -> OSError:
        """Return what to say about `error`: the driver has many messages for a missing dongle."""
        return error if self._library.rtlsdr_get_device_count() else SourceAbsent(_NOT_FOUND)

    def set_center_frequency(self, frequency_hz: int) -> int:
        self._check(
            self._library.rtlsdr_set_center_freq(self._handle, frequency_hz),
            f"Could not set center_freq to {frequency_hz} Hz",
        )
        return self._library.rtlsdr_get_center_freq(self._handle)

    def set_gain(self, gain_db: float) -> float:
        self._check(
            self._library.rtlsdr_set_tuner_gain(self._handle, self._gains[gain_db]),
            f"Could not set gain to {gain_db}",
        )
        return self._library.rtlsdr_get_tuner_gain(self._handle) / 10

    def read(self, on_samples: Callable[[bytes], None], size: int) -> None:
        try:
            self._device.read_bytes_async(lambda values, _context: on_samples(values), size)
        except OSError as error:
            raise self._cause(error) from error
        # librtlsdr also ends the reading without any error when the dongle is unplugged.
        if not self._library.rtlsdr_get_device_count():
            raise SourceAbsent(_NOT_FOUND)

    def cancel(self) -> None:
        self._library.rtlsdr_cancel_async(self._handle)  # fails when nothing is being read

    def close(self) -> None:
        if self._handle:
            self._library.rtlsdr_close(self._handle)
            self._device.dev_p = None
