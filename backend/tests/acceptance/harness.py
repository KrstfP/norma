"""Black-box tools for the acceptance tests: a running SDR Lab process and a simulated browser page.

Everything here follows _bmad-output/arch-sdr-lab/contrat-interface.md, never the product code.
"""

import http.client
import json
import os
import socket
import struct
import subprocess
import sys
import tempfile
import time
import uuid
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from websockets.sync.client import connect

HEADER = struct.Struct("<BBHIddIf")
POINTS = 2048
LINE_BYTES = HEADER.size + POINTS
LINES_PER_SECOND = 20
AUDIO_HZ = 48_000
AUDIO_HEADER = struct.Struct("<BBHI")
AUDIO_INSTANTS = 2_400
AUDIO_BYTES = AUDIO_HEADER.size + 4 * AUDIO_INSTANTS
PACKETS_PER_SECOND = AUDIO_HZ // AUDIO_INSTANTS
START_TIMEOUT_S = 15


@dataclass(frozen=True)
class Line:
    number: int
    time_s: float
    center_frequency_hz: float
    sample_rate_hz: int
    gain_db: float
    levels_dbfs: np.ndarray
    received_s: float

    @property
    def age_s(self) -> float:
        return self.received_s - self.time_s

    def frequency_hz(self, point: int) -> float:
        return self.center_frequency_hz + (point - POINTS // 2) * self.sample_rate_hz / POINTS


def parse_line(message: bytes) -> Line:
    received_s = time.time()
    assert len(message) == LINE_BYTES
    version, kind, points, number, time_ms, center, rate, gain = HEADER.unpack_from(message)
    assert (version, kind, points) == (1, 1, POINTS)
    levels = np.frombuffer(message, np.uint8, offset=HEADER.size) / -2.0
    return Line(number, time_ms / 1000, center, rate, gain, levels, received_s)


@dataclass(frozen=True)
class Packet:
    """50 ms of sound: one column on the left, one on the right, where 1.0 is full scale."""

    number: int
    sound: np.ndarray
    received_s: float  # monotonic


def parse_packet(message: bytes) -> Packet:
    received_s = time.monotonic()
    assert isinstance(message, bytes), f"/ws/audio only carries sound: {message!r}"
    assert len(message) == AUDIO_BYTES
    version, kind, instants, number = AUDIO_HEADER.unpack_from(message)
    assert (version, kind, instants) == (1, 2, AUDIO_INSTANTS)
    sound = np.frombuffer(message, "<i2", offset=AUDIO_HEADER.size).reshape(-1, 2) / 32768
    return Packet(number, sound, received_s)


def parse_utc(text: str) -> float:
    """Return the POSIX time of a journal timestamp, which must be ISO 8601 in UTC."""
    assert text.endswith("Z"), f"not a UTC timestamp: {text}"
    moment = datetime.fromisoformat(text)
    assert moment.tzinfo is not None and moment.utcoffset() == UTC.utcoffset(None)
    return moment.timestamp()


class SdrLab:
    """An SDR Lab process on a free port, observed through its network interface and its stdout.

    With `test_source`, the application runs on the scripted source of serve_with_test_source.py.
    With `test_station`, it receives the FM station of serve_with_test_station.py.
    With `test_dongle`, it runs on the simulated RTL-SDR driver of serve_with_test_dongle.py, which
    first runs `dongle_command`.
    """

    def __init__(
        self,
        *,
        test_source: bool = False,
        test_station: bool = False,
        test_dongle: bool = False,
        dongle_command: str | None = None,
        extra_host: str | None = None,
        sample_rate_hz: int | None = None,
    ) -> None:
        with socket.create_server(("127.0.0.1", 0)) as probe:
            self.port = probe.getsockname()[1]
        self.host = f"127.0.0.1:{self.port}"
        self.extra_host = f"{extra_host}:{self.port}" if extra_host else None
        self._script = None
        if test_source:
            self._script = "serve_with_test_source.py"
        elif test_station:
            self._script = "serve_with_test_station.py"
        elif test_dongle:
            self._script = "serve_with_test_dongle.py"
        self._sample_rate_hz = sample_rate_hz
        self._dongle_command = dongle_command

    def __enter__(self) -> "SdrLab":
        self._folder = tempfile.TemporaryDirectory()
        folder = Path(self._folder.name)
        static = folder / "static"
        static.mkdir()
        (static / "index.html").write_text("<!doctype html><title>SDR Lab</title>")
        self._stdout, self._stderr = folder / "stdout", folder / "stderr"

        env = {name: value for name, value in os.environ.items() if not name.startswith("SDRLAB_")}
        env |= {
            "SDRLAB_BIND_ADDRESS": "127.0.0.1",
            "SDRLAB_PORT": str(self.port),
            "SDRLAB_ALLOWED_HOSTS": ",".join(filter(None, [self.host, self.extra_host])),
            "SDRLAB_STATIC_DIR": str(static),
            "PYTHONUNBUFFERED": "1",
            # Nine hours away from UTC: a local time written as UTC is caught.
            "TZ": "JST-9",
        }
        if self._sample_rate_hz:
            env["SDRLAB_SAMPLE_RATE_HZ"] = str(self._sample_rate_hz)
        if self._dongle_command:
            env["TEST_DONGLE_COMMAND"] = self._dongle_command
        script = self._script and str(Path(__file__).with_name(self._script))
        target = [script] if script else ["-m", "sdrlab"]
        with self._stdout.open("wb") as out, self._stderr.open("wb") as err:
            self._process = subprocess.Popen(
                [sys.executable, *target], env=env, stdin=subprocess.PIPE, stdout=out, stderr=err
            )
        try:
            assert self._wait_ready(), f"SDR Lab did not start:\n{self._stderr.read_text()[-2000:]}"
        except BaseException:
            self.__exit__()
            raise
        return self

    def __exit__(self, *_exc: object) -> None:
        self._process.terminate()
        try:
            self._process.wait(10)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        with suppress(BrokenPipeError):
            self._process.stdin.close()
        self._folder.cleanup()

    def _wait_ready(self) -> bool:
        deadline = time.monotonic() + START_TIMEOUT_S
        while time.monotonic() < deadline and self._process.poll() is None:
            try:
                self.request()
                return True
            except OSError:
                time.sleep(0.1)
        return False

    @property
    def running(self) -> bool:
        """Whether the process started by `with` still runs."""
        return self._process.poll() is None

    def command(self, text: str) -> None:
        """Send one command to the test source or to the simulated driver."""
        self._process.stdin.write(f"{text}\n".encode())
        self._process.stdin.flush()

    def dongle(self, field: str) -> list:
        """Return what the simulated driver reports: "lost", "open", or ("set") name and value."""
        reports = [
            json.loads(line.removeprefix("dongle "))
            for line in self._stderr.read_text().splitlines()
            if line.startswith("dongle ")
        ]
        if field == "set":
            return [(entry["set"], entry["value"]) for entry in reports if "set" in entry]
        return [entry[field] for entry in reports if field in entry]

    def request(
        self,
        path: str = "/",
        *,
        method: str = "GET",
        body: bytes | None = None,
        host: str | None = None,
        origin: str | None = None,
        websocket: bool = False,
    ) -> tuple[int, bytes]:
        """Send one request with exactly these headers. Return the status and the body."""
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=5)
        connection.putrequest(method, path, skip_host=True, skip_accept_encoding=True)
        connection.putheader("Host", host or self.host)
        if origin is not None:
            connection.putheader("Origin", origin)
        if websocket:
            connection.putheader("Connection", "Upgrade")
            connection.putheader("Upgrade", "websocket")
            connection.putheader("Sec-WebSocket-Version", "13")
            connection.putheader("Sec-WebSocket-Key", "dGhlIHNhbXBsZSBub25jZQ==")
        if body is not None:
            connection.putheader("Content-Type", "application/json")
            connection.putheader("Content-Length", str(len(body)))
        connection.endheaders(body)
        try:
            response = connection.getresponse()
            # An opened WebSocket has no HTTP body to read: its status already tells the outcome.
            return response.status, b"" if response.status == 101 else response.read()
        finally:
            connection.close()

    def tune(self, body: dict | bytes, **headers: str) -> tuple[int, dict]:
        """Send one receiver command, as the page does. Return the status and the JSON answer."""
        headers = {"origin": f"http://{self.host}"} | headers
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        status, answer = self.request("/api/receiver", method="PATCH", body=data, **headers)
        return status, json.loads(answer)

    def put(self, path: str, body: dict | bytes) -> tuple[int, dict]:
        """Send one PUT command, as the page does. Return the status and the JSON answer."""
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        origin = f"http://{self.host}"
        status, answer = self.request(path, method="PUT", body=data, origin=origin)
        try:
            return status, json.loads(answer)
        except ValueError:
            raise AssertionError(f"PUT {path}: {status}, not JSON: {answer[:200]!r}") from None

    def set_mode(self, mode: str) -> tuple[int, dict]:
        return self.put("/api/mode", {"mode": mode})

    def set_station(self, frequency_hz: object) -> tuple[int, dict]:
        return self.put("/api/radio/station", {"frequency_hz": frequency_hz})

    def broadcast_rds(self, **fields: object) -> None:
        """Make the test station send these fields of rds_signal.Broadcast, or no RDS for none."""
        self.command(f"rds {json.dumps(fields or None)}")

    def journal(self, event: str | None = None, page: str | None = None) -> list[dict]:
        """Return the journal entries. Every stdout line must be a JSON object."""
        entries = [json.loads(line) for line in self._stdout.read_text().splitlines()]
        return [
            entry
            for entry in entries
            if event in (None, entry["event"]) and page in (None, entry.get("page"))
        ]


class Display:
    """A browser page showing the spectrum: it acknowledges each line as soon as it reads it."""

    def __init__(self, app: SdrLab, *, host: str | None = None) -> None:
        self.page = uuid.uuid4().hex
        self.state: dict = {}  # last state received
        self.states: list[dict] = []  # every state received, oldest first
        host = host or app.host
        self._connection = connect(
            f"ws://{host}/ws?page={self.page}&attempt=0",
            sock=socket.create_connection(("127.0.0.1", app.port), timeout=5),
            origin=f"http://{host}",
            ping_interval=None,
            close_timeout=1,
            proxy=None,
        )

    def __enter__(self) -> "Display":
        self._socket = self._connection.__enter__()
        return self

    def __exit__(self, *exc: object) -> None:
        self._connection.__exit__(*exc)

    def read(self, *, seconds: float, count: int | None = None) -> list[Line]:
        """Read for `seconds`, or until `count` lines have arrived."""
        lines: list[Line] = []
        deadline = time.monotonic() + seconds
        while count is None or len(lines) < count:
            try:
                line = self._receive(deadline)
            except TimeoutError:
                break
            if line:
                lines.append(line)
            if time.monotonic() >= deadline:
                break
        return lines

    def _receive(self, deadline: float) -> Line | None:
        """Take one message: return a line, or keep a state."""
        message = self._socket.recv(timeout=max(0, deadline - time.monotonic()))
        if not isinstance(message, bytes):
            self.state = json.loads(message)
            self.states.append(self.state)
            return None
        line = parse_line(message)
        self._socket.send(json.dumps({"type": "ack", "line_number": line.number}))
        return line

    def wait_state(self, reached: Callable[[dict], bool], *, seconds: float) -> None:
        """Read until the state satisfies `reached`, and nothing of what follows."""
        deadline = time.monotonic() + seconds
        while not (self.state and reached(self.state)):
            try:
                self._receive(deadline)
            except TimeoutError:
                raise AssertionError(
                    f"not reached within {seconds} s; last state: {self.state}"
                ) from None

    def wait(self, reached: Callable[["Display", Line], bool], *, seconds: float) -> Line:
        """Read until a line, with the state known at that moment, satisfies `reached`."""
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            for line in self.read(seconds=max(0, deadline - time.monotonic()), count=1):
                if reached(self, line):
                    return line
        raise AssertionError(f"not reached within {seconds} s; last state: {self.state}")

    def close_page(self) -> None:
        """Close the way a browser does when its page is closed."""
        self._socket.close(code=1001)

    def cut(self) -> None:
        """Break the connection without a WebSocket close code."""
        self._socket.socket.shutdown(socket.SHUT_RDWR)


class Listener:
    """The sound connection of a browser page: it acknowledges each packet when it reads it."""

    def __init__(self, app: SdrLab) -> None:
        self._connection = connect(
            f"ws://{app.host}/ws/audio",
            origin=f"http://{app.host}",
            ping_interval=None,
            close_timeout=1,
            proxy=None,
        )

    def __enter__(self) -> "Listener":
        self._socket = self._connection.__enter__()
        return self

    def __exit__(self, *exc: object) -> None:
        self._connection.__exit__(*exc)

    def read(self, *, seconds: float, count: int | None = None) -> list[Packet]:
        """Read for `seconds`, or until `count` packets have arrived."""
        packets: list[Packet] = []
        deadline = time.monotonic() + seconds
        while (count is None or len(packets) < count) and time.monotonic() < deadline:
            try:
                message = self._socket.recv(timeout=max(0, deadline - time.monotonic()))
            except TimeoutError:
                break
            packets.append(parse_packet(message))
            ack = {"type": "ack", "packet_number": packets[-1].number}
            self._socket.send(json.dumps(ack))
        return packets


def tone_dbfs(packets: list[Packet], frequency_hz: int) -> np.ndarray:
    """Return the level of a tone on the left and on the right, 0 dBFS being a full-scale sine.

    Over 0.5 s, an even number of hertz turns by whole cycles: no window is needed.
    """
    sound = np.concatenate([packet.sound for packet in packets])
    assert len(sound) >= AUDIO_HZ // 2, "less than 0.5 s of sound"
    sound = sound[-AUDIO_HZ // 2 :]
    turns = np.arange(len(sound)) * frequency_hz / AUDIO_HZ
    amplitude = 2 * np.abs(np.exp(-2j * np.pi * turns) @ sound) / len(sound)
    return 20 * np.log10(np.maximum(amplitude, 1e-6))
