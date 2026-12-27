"""Check that this machine can receive from an RTL-SDR without losing samples."""

import argparse
import os
import queue
import re
import resource
import signal
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np

BLOCK_SAMPLES = 65_536
FFT_SIZE = 2_048
QUEUE_BLOCKS = 32
STALL_SECONDS = 5
PASSABLE_LOSS = 0.01  # PRD OKR-4
GOOD_LOSS = 0.001  # PRD OKR-4


def report(ok, title, detail):
    print(f"[{'OK' if ok else 'ÉCHEC'}] {title} : {detail}", flush=True)
    return ok


def check_usb_counter(rate, seconds):
    """Run rtl_test: the dongle sends a counter, so any gap is a real USB loss."""
    process = subprocess.Popen(
        ["rtl_test", "-s", str(rate)],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    try:
        output, _ = process.communicate(timeout=seconds)
        print(output)
        return report(False, "Compteur USB", "rtl_test s'est arrêté tout seul, voir ci-dessus")
    except subprocess.TimeoutExpired:
        process.send_signal(signal.SIGINT)
    try:
        output, _ = process.communicate(timeout=10)
    except subprocess.TimeoutExpired:
        process.kill()
        process.communicate()
        return report(False, "Compteur USB", "rtl_test ne répond plus")
    lost = sum(int(n) for n in re.findall(r"lost at least (\d+) bytes", output))
    ratio = lost / (rate * 2 * seconds)
    return report(
        ratio <= PASSABLE_LOSS,
        "Compteur USB",
        f"au moins {lost} octets perdus en {seconds} s ({ratio:.4%})",
    )


def check_capture(rate, frequency):
    """Run rtl_sdr: some setups detect the dongle but never deliver data."""
    samples = rate * 2
    with tempfile.TemporaryDirectory() as folder:
        path = os.path.join(folder, "capture.cu8")
        command = ["rtl_sdr", "-f", str(frequency), "-s", str(rate), "-n", str(samples), path]
        try:
            result = subprocess.run(
                command, check=False, capture_output=True, text=True, errors="replace", timeout=20
            )
        except subprocess.TimeoutExpired:
            return report(False, "Capture", "rtl_sdr n'a pas fini en 20 s : aucune donnée ou flux bloqué")
        data = np.fromfile(path, dtype=np.uint8) if os.path.exists(path) else np.empty(0, np.uint8)
    if data.size < samples * 2:
        print(result.stderr)
        return report(False, "Capture", f"{data.size} octets reçus sur {samples * 2}")
    return report(data.std() > 0, "Capture", f"{data.size} octets, écart type {data.std():.1f}")


def spectrum_dbfs(raw, window):
    """Return the mean power spectrum of one interleaved unsigned 8-bit IQ block."""
    values = (raw.astype(np.float32) - 127.5) / 127.5
    iq = (values[0::2] + 1j * values[1::2]).astype(np.complex64).reshape(-1, FFT_SIZE)
    bins = np.fft.fftshift(np.fft.fft(iq * window, axis=1), axes=1) / window.sum()
    return 10 * np.log10((np.abs(bins) ** 2).mean(axis=0) + 1e-20)


def check_sustained(rate, frequency, seconds):
    """Receive through pyrtlsdr and compute FFTs, as the application will do."""
    from rtlsdr import RtlSdr

    try:
        sdr = RtlSdr()
        sdr.sample_rate = rate
        sdr.center_freq = frequency
        gains = sdr.get_gains()  # tenths of dB
        sdr.gain = 28
    except OSError as error:
        return report(False, "Réception continue", f"ouverture impossible : {error}")
    print(f"Gains acceptés (dB) : {[g / 10 for g in gains]}", flush=True)

    blocks = queue.Queue(maxsize=QUEUE_BLOCKS)
    state = {"first": None, "last": None, "received": 0, "dropped": 0, "error": None}

    def on_block(values, _context):
        now = time.monotonic()
        raw = np.frombuffer(values, dtype=np.uint8).copy()  # the driver reuses its buffer
        state["last"] = now
        if state["first"] is None:
            state["first"] = now  # the clock starts at the end of the first block
            return
        state["received"] += raw.size // 2
        try:
            blocks.put_nowait(raw)
        except queue.Full:
            state["dropped"] += raw.size // 2

    def acquire():
        try:
            sdr.read_bytes_async(on_block, BLOCK_SAMPLES * 2)
        except Exception as error:  # report any driver failure to the main thread
            state["error"] = error

    window = np.hanning(FFT_SIZE).astype(np.float32)
    cpu_start = time.process_time()
    started = time.monotonic()
    next_message = started + 60
    stopped_early = False
    line = None
    thread = threading.Thread(target=acquire, daemon=True)
    thread.start()
    while time.monotonic() - started < seconds:
        try:
            line = spectrum_dbfs(blocks.get(timeout=0.5), window)
        except queue.Empty:
            silent_for = time.monotonic() - (state["last"] or started)
            if not thread.is_alive() or silent_for > STALL_SECONDS:
                stopped_early = True
                break
        if time.monotonic() >= next_message:
            print(f"  {(time.monotonic() - started) / 60:.0f} min, {state['dropped']} échantillons jetés", flush=True)
            next_message += 60

    # Read the counters before stopping, so that shutdown does not count as a loss.
    first, last = state["first"], state["last"]
    received, dropped = state["received"], state["dropped"]
    cpu = (time.process_time() - cpu_start) / (time.monotonic() - started)
    if stopped_early:
        reason = state["error"] or "la SDR n'envoie plus rien"
        return report(False, "Réception continue", f"arrêt après {time.monotonic() - started:.0f} s : {reason}")
    sdr.cancel_read_async()
    thread.join(timeout=5)
    if not thread.is_alive():
        sdr.close()

    if line is None or not received:
        return report(False, "Réception continue", "aucun bloc reçu")
    expected = rate * (last - first)
    late = max(0.0, 1 - received / expected)
    loss = late + dropped / expected
    memory = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
    level = "good" if loss <= GOOD_LOSS else "passable" if loss <= PASSABLE_LOSS else "insuffisant"
    print(f"  Processeur : {cpu:.0%} d'un cœur ; mémoire maximale : {memory:.0f} Mo")
    print(f"  Signal le plus fort : {line.max():.0f} dBFS ; niveau médian : {np.median(line):.0f} dBFS")
    return report(
        loss <= PASSABLE_LOSS,
        "Réception continue",
        f"{loss:.4%} de pertes estimées en {seconds / 60:g} min, niveau {level}"
        f" ({dropped} échantillons jetés par le calcul)",
    )


def main():
    parser = argparse.ArgumentParser(description="Test de la SDR sur le Raspberry Pi")
    parser.add_argument("--minutes", type=float, default=1, help="durée de la réception continue")
    parser.add_argument("--rate", type=int, default=2_400_000, help="échantillons par seconde")
    parser.add_argument("--frequency", type=int, default=100_000_000, help="fréquence centrale en Hz")
    args = parser.parse_args()

    ok = check_usb_counter(args.rate, 20)
    time.sleep(1)
    ok = check_capture(args.rate, args.frequency) and ok
    time.sleep(1)
    ok = check_sustained(args.rate, args.frequency, args.minutes * 60) and ok
    print("\nRésultat :", "tout est bon" if ok else "au moins un test a échoué")
    # A stuck driver thread must not block the exit.
    sys.stdout.flush()
    os._exit(0 if ok else 1)


if __name__ == "__main__":
    main()
