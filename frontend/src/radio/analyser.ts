// The sound analyser: 28 bars with their peaks, and the line of the tone settings.
// Geometry and colours: _bmad-output/arch-sdr-lab/contrat-interface.md

import type { SoundSettings } from "./settings";
import { BASS_HZ, TREBLE_HZ } from "./sound";

const BARS = 28;
const SEGMENTS = 16;
const LOW_HZ = 40;
const HIGH_HZ = 15_000;
const RANGE_DB = 60;
/** A full scale sine reads -13.6 dB, and the strongest notes of a station about -20 dB. */
const TOP_DB = -20;
const PEAK_FALL_DB_PER_S = 27;
/** Height of the line at 0 dB: between two segments, where it hides the centre of none. */
const LINE_HEIGHT = 11 / SEGMENTS;

/** Return where a frequency is, in bars from the centre of the first one. */
const barAt = (hz: number) => ((BARS - 1) * Math.log(hz / LOW_HZ)) / Math.log(HIGH_HZ / LOW_HZ);

const centerOf = (bar: number) => LOW_HZ * (HIGH_HZ / LOW_HZ) ** (bar / (BARS - 1));

/** Return the place of a frequency on the analyser, from 0 on the left to 1 on the right. */
export const placeOfSound = (hz: number): number => (barAt(hz) + 0.5) / BARS;

/** Return the highest level of each bar, from `spectrum`, whose points are `stepHz` apart. */
export function barLevels(spectrum: Float32Array, stepHz: number): number[] {
  return Array.from({ length: BARS }, (_, bar) => {
    const end = Math.min(spectrum.length, Math.ceil(centerOf(bar + 0.5) / stepHz));
    let level = -Infinity;
    for (let point = Math.ceil(centerOf(bar - 0.5) / stepHz); point < end; point++) {
      level = Math.max(level, spectrum[point]);
    }
    return level;
  });
}

/** Return the peaks `elapsedS` later: each one comes down, unless its bar holds it up. */
export const nextPeaks = (peaks: number[], levels: number[], elapsedS: number): number[] =>
  // From the top of the bars at most, or a loud sound would hold its peak there.
  peaks.map((peak, bar) =>
    Math.min(TOP_DB, Math.max(levels[bar], peak - PEAK_FALL_DB_PER_S * elapsedS)),
  );

export const NO_PEAKS: number[] = Array.from({ length: BARS }, () => -Infinity);

/** Return how many segments a level lights. */
const segmentsOf = (level: number) =>
  Math.round(SEGMENTS * Math.min(1, Math.max(0, (level - TOP_DB) / RANGE_DB + 1)));

/** Return the change that the tone settings make at a frequency, in dB, close to the real filters. */
export const toneAt = (hz: number, { bass, treble }: Tone): number =>
  bass / (1 + (hz / BASS_HZ) ** 4) + treble / (1 + (TREBLE_HZ / hz) ** 4);

export type Tone = Pick<SoundSettings, "bass" | "treble">;

export interface AnalyserPicture {
  /** Segments lit in each bar. */
  heights: number[];
  /** Segment of each peak, counted from 1 at the bottom, or 0 when none shows above the bar. */
  peaks: number[];
  tone: Tone;
}

export function analyserPicture(levels: number[], peaks: number[], tone: Tone): AnalyserPicture {
  const heights = levels.map(segmentsOf);
  const tops = peaks.map(segmentsOf);
  return { heights, peaks: tops.map((top, bar) => (top > heights[bar] ? top : 0)), tone };
}

/** Draw over the whole canvas, `width` by `height` CSS pixels at `scale`. */
export function drawAnalyser(
  canvas: HTMLCanvasElement,
  { heights, peaks, tone }: AnalyserPicture,
  [width, height, scale]: [number, number, number],
): void {
  canvas.width = Math.round(width * scale); // also clears it
  canvas.height = Math.round(height * scale);
  const context = canvas.getContext("2d")!;
  context.scale(scale, scale);

  const [column, row] = [width / BARS, height / SEGMENTS];
  const fillSegments = (color: string, matches: (bar: number, segment: number) => boolean) => {
    context.fillStyle = color;
    for (let bar = 0; bar < BARS; bar++) {
      for (let segment = 1; segment <= SEGMENTS; segment++) {
        if (!matches(bar, segment)) continue;
        context.fillRect((bar + 0.14) * column, height - segment * row + 1, 0.72 * column, row - 2);
      }
    }
  };
  fillSegments("#5ff2d212", (bar, segment) => segment > heights[bar] && segment !== peaks[bar]);
  fillSegments("#5ff2d2", (bar, segment) => segment <= heights[bar]);
  fillSegments("#d6fff6", (bar, segment) => segment === peaks[bar]);

  // On the scale of the bars: the line moves as much as they do.
  context.beginPath();
  for (let place = 0; place <= BARS - 1; place += 0.25) {
    const y = height * (1 - LINE_HEIGHT - toneAt(centerOf(place), tone) / RANGE_DB);
    context.lineTo((place + 0.5) * column, y);
  }
  for (const [color, thickness] of [["#000", 6], ["#ffb347", 2]] as const) {
    context.strokeStyle = color;
    context.lineWidth = thickness;
    context.stroke();
  }
}
