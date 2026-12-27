import type { SpectrumLine } from "./messages";

/** A pixel of the picture, with the band that the axis shows. */
export interface Pointer {
  /** Whole CSS pixel, counted from the left of the picture. */
  pixel: number;
  /** Width of the picture in CSS pixels. */
  width: number;
  centerFrequencyHz: number;
  sampleRateHz: number;
}

/** Return the frequency under the pointer and its level on `line`, as text. */
export function readSignal(line: SpectrumLine | undefined, pointer: Pointer): string {
  const { pixel, width, centerFrequencyHz, sampleRateHz } = pointer;
  const frequencyHz = centerFrequencyHz + ((pixel + 0.5) / width - 0.5) * sampleRateHz;
  const level = line && highestLevel(line, pointer);
  return `${(frequencyHz / 1e6).toFixed(3)} MHz · ${level?.toFixed(0) ?? "–"} dBFS`;
}

/** Highest level, in dBFS, of the points that the pixel covers. */
function highestLevel(line: SpectrumLine, pointer: Pointer): number | undefined {
  const { pixel, width, centerFrequencyHz, sampleRateHz } = pointer;
  const points = line.levels.length;
  const leftHz = centerFrequencyHz - sampleRateHz / 2;
  const lineLeftHz = line.centerFrequencyHz - line.sampleRateHz / 2;
  // Same places as on the spectrogram, where each point is one column.
  const pointAt = (edge: number) =>
    ((leftHz - lineLeftHz + (edge / width) * sampleRateHz) / line.sampleRateHz) * points;
  const first = Math.max(0, Math.floor(pointAt(pixel)));
  const end = Math.min(points, Math.ceil(pointAt(pixel + 1)));
  if (first >= end) return undefined;
  return -Math.min(...line.levels.subarray(first, end)) / 2;
}
