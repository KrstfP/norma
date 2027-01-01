import { expect, test } from "vitest";
import { analyserPicture, barLevels, NO_PEAKS, nextPeaks, placeOfSound, toneAt } from "./analyser";

const STEP_HZ = 48_000 / 8192;
const FLAT = { bass: 0, treble: 0 };

/** A spectrum with one level at the point nearest to `hz`. */
function spectrumOf(hz: number, level: number) {
  return new Float32Array(4096).fill(-Infinity).fill(level, Math.round(hz / STEP_HZ), Math.round(hz / STEP_HZ) + 1);
}

// Centres from the formula of the contract: 40 × 375^(i / 27).
test.each([
  [40, 0],
  [62, 2],
  [1_042, 15],
  [9_650, 25],
  [15_000, 27],
])("a sound of %i Hz raises bar %i alone", (hz, bar) => {
  const levels = barLevels(spectrumOf(hz, -30), STEP_HZ);
  expect(levels).toHaveLength(28);
  expect(levels.flatMap((level, i) => (level > -Infinity ? [i] : []))).toEqual([bar]);
});

test("every bar has a level, and sounds outside of 35 Hz to 17 kHz have none", () => {
  const all = new Float32Array(4096).fill(-40);
  expect(barLevels(all, STEP_HZ)).toEqual(Array(28).fill(-40));
  for (const hz of [25, 18_000]) {
    expect(Math.max(...barLevels(spectrumOf(hz, 0), STEP_HZ))).toBe(-Infinity);
  }
});

test("a peak follows its bar up at once, then comes down 27 dB per second", () => {
  const loud = Array(28).fill(-30);
  const peaks = nextPeaks(NO_PEAKS, loud, 0.03);
  expect(peaks).toEqual(loud);
  expect(nextPeaks(peaks, NO_PEAKS, 0.5)[0]).toBeCloseTo(-43.5);
  // The same after many short pictures as after a long one.
  let later = peaks;
  for (let i = 0; i < 50; i++) later = nextPeaks(later, NO_PEAKS, 0.01);
  expect(later[0]).toBeCloseTo(-43.5);
  expect(nextPeaks(peaks, Array(28).fill(-35), 1)[0]).toBe(-35);
});

test("60 dB fill the 16 segments, and a peak only shows above its bar", () => {
  const levels = [-Infinity, -80, -50, -20, 0, ...Array(23).fill(-Infinity)];
  const peaks = [-Infinity, -50, -50, -20, 0, ...Array(23).fill(-35)];
  const picture = analyserPicture(levels, peaks, FLAT);
  expect(picture.heights.slice(0, 6)).toEqual([0, 0, 8, 16, 16, 0]);
  expect(picture.peaks.slice(0, 6)).toEqual([0, 8, 0, 0, 0, 12]);
});

// Responses of the lowshelf and highshelf filters of the Web Audio specification, at 48 kHz.
test.each([
  [60, { bass: 10, treble: 0 }, 9.9],
  [200, { bass: -10, treble: 0 }, -5],
  [400, { bass: 10, treble: 0 }, 0.7],
  [1_000, { bass: 10, treble: 10 }, 0.16],
  [2_000, { bass: 0, treble: 10 }, 1.8],
  [12_000, { bass: 0, treble: -10 }, -9.98],
])("the line at %i Hz is close to the filters", (hz, tone, expected) => {
  expect(Math.abs(toneAt(hz, tone) - expected)).toBeLessThan(0.25);
});

test("the marks are at the centre of their bars", () => {
  expect(placeOfSound(40)).toBeCloseTo(0.5 / 28);
  expect(placeOfSound(15_000)).toBeCloseTo(27.5 / 28);
});
