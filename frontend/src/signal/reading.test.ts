import { expect, test } from "vitest";
import type { SpectrumLine } from "./messages";
import { type Pointer, readSignal } from "./reading";

/** A line around 100 MHz at -100 dBFS, except at the given points. */
function lineWith(levels: Record<number, number>): SpectrumLine {
  const line: SpectrumLine = {
    lineNumber: 1,
    centerFrequencyHz: 100_000_000,
    sampleRateHz: 2_400_000,
    levels: new Uint8Array(2048).fill(200),
  };
  for (const [point, dbfs] of Object.entries(levels)) line.levels[Number(point)] = -2 * dbfs;
  return line;
}
const at = (pixel: number, change: Partial<Pointer> = {}): Pointer => ({
  pixel,
  width: 1280,
  centerFrequencyHz: 100_000_000,
  sampleRateHz: 2_400_000,
  ...change,
});

test("a carrier is read at its frequency and level", () => {
  // Point 1536 is 100.600 MHz; its column starts at pixel 960.
  expect(readSignal(lineWith({ 1536: -40 }), at(960))).toBe("100.601 MHz · -40 dBFS");
});

test("the first and last pixels are inside the band", () => {
  const line = lineWith({ 0: -30, 2047: -50 });
  expect(readSignal(line, at(0))).toBe("98.801 MHz · -30 dBFS");
  expect(readSignal(line, at(1279))).toBe("101.199 MHz · -50 dBFS");
});

test("the highest of the points under a pixel wins, wherever it is", () => {
  // At 512 pixels, pixel 100 covers points 400 to 403 and nothing else.
  for (const point of [400, 401, 402, 403]) {
    expect(readSignal(lineWith({ [point]: -20 }), at(100, { width: 512 }))).toMatch(/ -20 dBFS$/);
  }
  const neighbours = lineWith({ 399: -20, 404: -20 });
  expect(readSignal(neighbours, at(100, { width: 512 }))).toMatch(/ -100 dBFS$/);
});

test("a wide screen, with several pixels per point, still reads each point", () => {
  const line = lineWith({ 1000: -20 });
  const levels = [1999, 2000, 2001, 2002].map((pixel) => readSignal(line, at(pixel, { width: 4096 })));
  expect(levels.map((text) => text.split(" · ")[1])).toEqual([
    "-100 dBFS",
    "-20 dBFS",
    "-20 dBFS",
    "-100 dBFS",
  ]);
});

test("a dragged picture keeps the level of each frequency, and its black side has none", () => {
  // Dragged right by a quarter of the width: the band shown starts at 98.2 MHz.
  const centerFrequencyHz = 99_400_000;
  const line = lineWith({ 1536: -40 });
  expect(readSignal(line, at(1279, { centerFrequencyHz }))).toBe("100.599 MHz · -100 dBFS");
  expect(readSignal(line, at(319, { centerFrequencyHz }))).toBe("98.799 MHz · – dBFS");
  expect(readSignal(line, at(320, { centerFrequencyHz }))).toBe("98.801 MHz · -100 dBFS");
});

test("without any line, the level is unknown", () => {
  expect(readSignal(undefined, at(640))).toBe("100.001 MHz · – dBFS");
});
