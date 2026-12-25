"""How many seconds of spectrum lines the kernel absorbs when a loopback client stops reading."""
import socket
for rcv in (None, 4096):
    s = socket.socket(); s.bind(("127.0.0.1", 0)); s.listen()
    c = socket.socket()
    if rcv: c.setsockopt(socket.SOL_SOCKET, socket.SO_RCVBUF, rcv)
    c.connect(s.getsockname()); a, _ = s.accept(); a.settimeout(1); total = 0
    try:
        while total < 50_000_000: total += a.send(b"x" * 2052)
    except TimeoutError: pass
    print("client SO_RCVBUF", rcv, "absorbed", total, "bytes =", round(total / (2052 * 20), 1), "s of lines")
