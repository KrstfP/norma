import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { type LinkStatus, openLink } from "./link";
import type { SpectrumLine } from "./messages";

const STATE = JSON.stringify({
  type: "state",
  source: { kind: "simulated", error: null },
  center_frequency_hz: 100_000_000,
  sample_rate_hz: 2_400_000,
  gain_db: 28,
});

class FakeSocket {
  static all: FakeSocket[] = [];
  onclose: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  sent: string[] = [];
  closedWith: unknown[] | null = null;
  readonly url: URL;

  constructor(url: string) {
    this.url = new URL(url);
    FakeSocket.all.push(this);
  }
  send(text: string) {
    this.sent.push(text);
  }
  close(...args: unknown[]) {
    this.closedWith = args;
  }
}

const statuses: LinkStatus[] = [];
const lines: SpectrumLine[] = [];
let stop: () => void;
const latest = () => FakeSocket.all.at(-1)!;

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("WebSocket", FakeSocket);
  FakeSocket.all = [];
  statuses.length = lines.length = 0;
  stop = openLink("pi:8000", {
    onStatus: (status) => statuses.push(status),
    onState: () => {},
    onLine: (line) => lines.push(line),
  });
});

afterEach(() => {
  stop();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("a refused first connection is retried every second and stays 'connecting'", () => {
  for (let i = 0; i < 3; i++) {
    latest().onclose!();
    vi.advanceTimersByTime(1000);
  }
  expect(FakeSocket.all).toHaveLength(4);
  expect(new Set(statuses)).toEqual(new Set(["connecting"]));
  expect(latest().url.searchParams.get("attempt")).toBe("0");
});

test("an attempt without an answer is abandoned after 2 s", () => {
  vi.advanceTimersByTime(1999);
  expect(FakeSocket.all).toHaveLength(1);
  vi.advanceTimersByTime(1);
  expect(FakeSocket.all[0].closedWith).not.toBeNull();
  vi.advanceTimersByTime(1);
  expect(FakeSocket.all).toHaveLength(2);
});

test("3 s of silence lose the link, then the same page comes back with a new attempt number", () => {
  const first = latest();
  first.onmessage!({ data: STATE });
  vi.advanceTimersByTime(2999);
  expect(statuses.at(-1)).toBe("live");
  vi.advanceTimersByTime(1);
  expect(statuses.at(-1)).toBe("lost");
  // No close code: the backend must not record a closed page.
  expect(first.closedWith).toEqual([]);

  vi.advanceTimersByTime(1);
  expect(latest()).not.toBe(first);
  expect(latest().url.searchParams.get("attempt")).toBe("1");
  expect(latest().url.searchParams.get("page")).toBe(first.url.searchParams.get("page"));
  latest().onmessage!({ data: STATE });
  expect(statuses.at(-1)).toBe("live");
});

test("each line is acknowledged and handed over", () => {
  const message = new ArrayBuffer(32 + 4);
  const header = new DataView(message);
  header.setUint8(0, 1);
  header.setUint8(1, 1);
  header.setUint16(2, 4, true);
  header.setUint32(4, 1234, true);
  header.setFloat64(16, 100_000_000, true);
  header.setUint32(24, 2_400_000, true);
  new Uint8Array(message, 32).set([20, 80, 120, 200]);
  latest().onmessage!({ data: message });

  expect(latest().sent.map((text) => JSON.parse(text))).toEqual([
    { type: "ack", line_number: 1234 },
  ]);
  expect(lines).toEqual([
    {
      lineNumber: 1234,
      centerFrequencyHz: 100_000_000,
      sampleRateHz: 2_400_000,
      levels: Uint8Array.of(20, 80, 120, 200),
    },
  ]);
});

test("messages of an unknown kind are ignored", () => {
  latest().onmessage!({ data: new ArrayBuffer(8) });
  latest().onmessage!({ data: JSON.stringify({ type: "future" }) });
  expect(lines).toEqual([]);
  expect(latest().sent).toEqual([]);
});

test("stopping the link ends the attempts", () => {
  latest().onclose!();
  stop();
  vi.advanceTimersByTime(10_000);
  expect(FakeSocket.all).toHaveLength(1);
});
