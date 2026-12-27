"""Print each jump of the wall clock against the monotonic clock, until interrupted."""
import signal, sys, time
signal.signal(signal.SIGTERM, lambda *_: sys.exit())
base = time.time() - time.monotonic(); start = time.monotonic(); jumps = 0
print("start", time.strftime("%FT%TZ", time.gmtime()), flush=True)
try:
    while True:
        time.sleep(0.05)
        now = time.time() - time.monotonic()
        if abs(now - base) > 0.02:
            jumps += 1
            print(f"jump {now - base:+.3f} s at", time.strftime("%FT%TZ", time.gmtime()), flush=True)
        base = now
finally:
    print("end", time.strftime("%FT%TZ", time.gmtime()), f"- watched {time.monotonic() - start:.0f} s, {jumps} jump(s) above 20 ms")
