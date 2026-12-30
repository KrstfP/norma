import { afterEach, beforeEach, expect, test, vi } from "vitest";
import { decodeSound, openSoundLink, Schedule } from "./sound";

const PACKET_S = 0.05;

function packet(number: number, frames: [number, number][], version = 1, type = 2): ArrayBuffer {
  const view = new DataView(new ArrayBuffer(8 + 4 * frames.length));
  view.setUint8(0, version);
  view.setUint8(1, type);
  view.setUint16(2, frames.length, true);
  view.setUint32(4, number, true);
  frames.flat().forEach((value, i) => view.setInt16(8 + 2 * i, value, true));
  return view.buffer;
}

test("a packet holds the left and right channels in turn", () => {
  const sound = decodeSound(packet(70_000, [[-32768, 16384], [0, 8192]]))!;
  expect(sound.number).toBe(70_000);
  expect([...sound.left]).toEqual([-1, 0]);
  expect([...sound.right]).toEqual([0.5, 0.25]);
});

test.each([
  ["another version", packet(1, [[0, 0]], 2)],
  ["another type", packet(1, [[0, 0]], 1, 1)],
  ["a cut packet", packet(1, [[0, 0]]).slice(0, 10)],
  ["an empty message", new ArrayBuffer(0)],
])("%s is not a sound", (_name, message) => {
  expect(decodeSound(message)).toBeNull();
});

test("packets follow each other without a gap, 300 ms ahead", () => {
  const schedule = new Schedule();
  const starts = Array.from({ length: 20 }, (_, i) => schedule.place(10 + i * PACKET_S, PACKET_S)!);
  starts.forEach((start, i) => expect(start).toBeCloseTo(10.3 + i * PACKET_S));
});

test("a late sound starts again 300 ms ahead", () => {
  const schedule = new Schedule();
  schedule.place(10, PACKET_S); // until 10.35
  expect(schedule.place(10.26, PACKET_S)).toBeCloseTo(10.56);
});

test("a sound too far ahead drops packets until 300 ms, never two at a time", () => {
  const schedule = new Schedule();
  const burst = Array.from({ length: 10 }, () => schedule.place(10, PACKET_S));
  const kept = burst.filter((start) => start !== null);
  expect(burst.at(-1)).toBeNull();
  expect(kept.at(-1)! + PACKET_S).toBeLessThanOrEqual(10.7);
  const end = kept.at(-1)! + PACKET_S;
  expect(schedule.place(end - 0.4, PACKET_S)).toBeNull();
  expect(schedule.place(end - 0.29, PACKET_S)).toBeCloseTo(end);
});

class FakeSocket {
  static all: FakeSocket[] = [];
  onopen: (() => void) | null = null;
  onclose: (() => void) | null = null;
  onmessage: ((event: { data: unknown }) => void) | null = null;
  sent: string[] = [];
  closed = false;
  readonly url: string;
  constructor(url: string) {
    this.url = url;
    FakeSocket.all.push(this);
  }
  send(text: string) {
    this.sent.push(text);
  }
  close() {
    this.closed = true;
  }
}

beforeEach(() => {
  vi.useFakeTimers();
  vi.stubGlobal("WebSocket", FakeSocket);
  FakeSocket.all = [];
});
afterEach(() => {
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

test("each packet is confirmed, then handed over", () => {
  const numbers: number[] = [];
  const stop = openSoundLink("pi:8000", ({ number }) => numbers.push(number));
  const [socket] = FakeSocket.all;
  expect(socket.url).toBe("ws://pi:8000/ws/audio");
  socket.onmessage!({ data: packet(12, [[0, 0]]) });
  expect(socket.sent.map((text) => JSON.parse(text))).toEqual([{ type: "ack", packet_number: 12 }]);
  expect(numbers).toEqual([12]);
  stop();
  expect(socket.closed).toBe(true);
});

test("a lost or silent connection is tried again, until the end", () => {
  const stop = openSoundLink("pi:8000", () => {});
  FakeSocket.all[0].onclose!();
  vi.advanceTimersByTime(1000);
  expect(FakeSocket.all).toHaveLength(2);
  vi.advanceTimersByTime(2000); // never opens
  expect(FakeSocket.all[1].closed).toBe(true);
  vi.advanceTimersByTime(1000);
  expect(FakeSocket.all).toHaveLength(3);
  FakeSocket.all[2].onopen!();
  vi.advanceTimersByTime(60_000);
  expect(FakeSocket.all).toHaveLength(3);
  stop();
  vi.advanceTimersByTime(60_000);
  expect(FakeSocket.all).toHaveLength(3);
});
