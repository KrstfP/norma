# /// script
# requires-python = ">=3.12"
# dependencies = ["fastapi==0.168.5", "uvicorn==0.58.0", "websockets"]
# ///
"""Prototype of the acknowledged-line window (AD-12). A client process is frozen for 30 s."""
import asyncio, json, multiprocessing as mp, os, signal, struct, sys, time

RATE, WINDOW, FREEZE_S = 20, 10, 30


def server(port, ping_timeout, use_ack):
    import uvicorn
    from fastapi import FastAPI, WebSocket
    app = FastAPI()

    @app.websocket("/ws")
    async def ws(sock: WebSocket):
        await sock.accept()
        acked, sent, last_ack, cut, dropped = 0, 0, time.time(), False, 0

        async def acks():
            nonlocal acked, last_ack
            while True:
                acked = json.loads(await sock.receive_text())["line"]; last_ack = time.time()

        task = asyncio.create_task(acks()); n = 0; inflight = []
        try:
            while not task.done():
                n += 1; inflight = [i for i in inflight if i > acked]
                if use_ack and len(inflight) >= WINDOW: dropped += 1
                else:
                    await sock.send_bytes(struct.pack("<Id", n, time.time()) + bytes(2068)); inflight.append(n)
                if not cut and time.time() - last_ack > 1:
                    cut = True; print(f"  [{port}] interruption logged {time.time() - last_ack:.1f} s after last ack", flush=True)
                elif cut and time.time() - last_ack < .5:
                    cut = False; print(f"  [{port}] resumed, {dropped} lines dropped", flush=True)
                await asyncio.sleep(1 / RATE)
        except Exception as e: print(f"  [{port}] send failed: {type(e).__name__}", flush=True)
        if task.done(): print(f"  [{port}] connection ended: {task.exception()!r}", flush=True)
    uvicorn.run(app, port=port, log_level="error", ws_ping_timeout=ping_timeout)


def client(port, q):
    from websockets.sync.client import connect
    with connect(f"ws://127.0.0.1:{port}/ws") as c:
        while True:
            n, t = struct.unpack_from("<Id", c.recv()); q.put((time.time(), n, time.time() - t)); c.send(json.dumps({"line": n}))


def scenario(port, ping_timeout, use_ack):
    q = mp.Queue(); s = mp.Process(target=server, args=(port, ping_timeout, use_ack), daemon=True); s.start(); time.sleep(3)
    c = mp.Process(target=client, args=(port, q), daemon=True); c.start(); time.sleep(3)
    os.kill(c.pid, signal.SIGSTOP); time.sleep(FREEZE_S); back = time.time(); os.kill(c.pid, signal.SIGCONT); time.sleep(4)
    rows = []
    while not q.empty(): rows.append(q.get())
    ages = [a for t, _, a in rows if t >= back]
    print(f"port {port} ack={use_ack} ping_timeout={ping_timeout}: after the freeze {len(ages)} lines, "
          f"{sum(a > 1 for a in ages)} older than 1 s, client alive={c.is_alive()}", flush=True)
    c.kill(); s.kill()


if __name__ == "__main__":
    ps = [mp.Process(target=scenario, args=a) for a in ((8101, 20, True), (8102, 60, True), (8103, 60, False))]
    [p.start() for p in ps]; [p.join() for p in ps]
