"""Check a running SDR Lab: the page answers and one spectrum line arrives.

Usage: python3 deploy/smoke_test.py [host:port]
"""

import base64
import os
import socket
import struct
import sys
import time
import urllib.request

LINE_BYTES = 2080
START_TIMEOUT_S = 30


def fetch_page(host: str) -> None:
    deadline = time.monotonic() + START_TIMEOUT_S
    while True:
        try:
            with urllib.request.urlopen(f"http://{host}/", timeout=2) as response:
                body = response.read()
            break
        except urllib.error.HTTPError:
            raise
        except OSError:
            if time.monotonic() > deadline:
                raise
            time.sleep(0.5)
    if b"<html" not in body.lower():
        raise RuntimeError("the page is not HTML")


def read_exactly(stream, size: int) -> bytes:
    data = stream.read(size)
    if len(data) != size:
        raise RuntimeError("connection closed before a spectrum line")
    return data


def receive_line(host: str) -> bytes:
    name, port = host.rsplit(":", 1)
    with socket.create_connection((name, int(port)), timeout=5) as connection:
        key = base64.b64encode(os.urandom(16)).decode()
        connection.sendall(
            (
                f"GET /ws?page=smoke-test&attempt=0 HTTP/1.1\r\nHost: {host}\r\nOrigin: http://{host}\r\n"
                "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n"
            ).encode()
        )
        stream = connection.makefile("rb")
        status = stream.readline().decode().strip()
        if " 101 " not in f"{status} ":
            raise RuntimeError(f"WebSocket refused: {status}")
        while stream.readline() not in (b"\r\n", b""):
            pass
        deadline = time.monotonic() + 5
        while time.monotonic() < deadline:
            first, length = read_exactly(stream, 2)
            if length == 126:
                (length,) = struct.unpack("!H", read_exactly(stream, 2))
            elif length == 127:
                (length,) = struct.unpack("!Q", read_exactly(stream, 8))
            payload = read_exactly(stream, length)
            if first & 0x0F == 2:
                return payload
    raise RuntimeError("no spectrum line within 5 s")


def main() -> None:
    host = sys.argv[1] if len(sys.argv) > 1 else "localhost:8000"
    fetch_page(host)
    line = receive_line(host)
    version, kind, points = struct.unpack_from("<BBH", line)
    if (len(line), version, kind, points) != (LINE_BYTES, 1, 1, 2048):
        raise RuntimeError(f"unexpected line: {len(line)} bytes, header {(version, kind, points)}")
    print(f"OK: page served and one {LINE_BYTES}-byte spectrum line received from {host}")


if __name__ == "__main__":
    main()
