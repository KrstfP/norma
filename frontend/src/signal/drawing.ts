import type { SpectrumLine } from "./messages";
import { COLORS, type Palette } from "./palettes";

export const COLOR_MIN_DBFS = -100;
export const COLOR_MAX_DBFS = -10;

const CURVE_MIN_DBFS = -110;
const CURVE_GRID_DB = 20;

/** Opaque RGBA colour of every possible level byte, on the fixed colour scale. */
export function levelColors({ colors }: Palette): Uint32Array {
  const rgba = new Uint8ClampedArray(256 * 4);
  for (let level = 0; level < 256; level++) {
    const place = (-level / 2 - COLOR_MIN_DBFS) / (COLOR_MAX_DBFS - COLOR_MIN_DBFS);
    const color = Math.round(Math.min(1, Math.max(0, place)) * (COLORS - 1));
    rgba.set(colors.subarray(3 * color, 3 * color + 3), 4 * level);
    rgba[4 * level + 3] = 255;
  }
  return new Uint32Array(rgba.buffer);
}

/** Add a line at the top of the spectrogram: one pixel per point, one row per line. */
export function drawSpectrogramLine(
  canvas: HTMLCanvasElement,
  { levels }: SpectrumLine,
  colorOfLevel: Uint32Array,
): void {
  if (canvas.width !== levels.length) canvas.width = levels.length; // also clears it
  const context = canvas.getContext("2d")!;
  // Replace instead of blending: what is unknown must stay unknown.
  context.globalCompositeOperation = "copy";
  context.drawImage(canvas, 0, 1);
  context.globalCompositeOperation = "source-over";
  const row = context.createImageData(levels.length, 1);
  const colors = new Uint32Array(row.data.buffer);
  levels.forEach((level, point) => {
    colors[point] = colorOfLevel[level];
  });
  context.putImageData(row, 0, 0);
}

/**
 * Redraw every line, newest first, on the band of the newest one: each signal keeps its frequency.
 * What a line does not know stays transparent, over a black background.
 */
export function drawHistory(
  canvas: HTMLCanvasElement,
  lines: SpectrumLine[],
  colorOfLevel: Uint32Array,
): void {
  const [newest] = lines;
  const points = newest.levels.length;
  if (canvas.width !== points) canvas.width = points;
  const context = canvas.getContext("2d")!;
  const image = context.createImageData(points, canvas.height);
  const colors = new Uint32Array(image.data.buffer);
  lines.forEach((line, row) => {
    if (line.sampleRateHz !== newest.sampleRateHz || line.levels.length !== points) return;
    const shiftHz = line.centerFrequencyHz - newest.centerFrequencyHz;
    const shift = Math.round((shiftHz * points) / newest.sampleRateHz);
    const end = Math.min(points, points + shift);
    for (let x = Math.max(0, shift); x < end; x++) {
      colors[row * points + x] = colorOfLevel[line.levels[x - shift]];
    }
  });
  context.putImageData(image, 0, 0);
}

/** Redraw the curve at the resolution of the screen, moved right by `shift` times its width. */
export function drawCurve(
  canvas: HTMLCanvasElement,
  { levels }: SpectrumLine,
  shift: number,
): void {
  const { clientWidth: width, clientHeight: height } = canvas;
  const scale = window.devicePixelRatio;
  const [pixelWidth, pixelHeight] = [Math.round(width * scale), Math.round(height * scale)];
  if (canvas.width !== pixelWidth) canvas.width = pixelWidth;
  if (canvas.height !== pixelHeight) canvas.height = pixelHeight;

  const context = canvas.getContext("2d")!;
  context.setTransform(scale, 0, 0, scale, 0, 0);
  context.clearRect(0, 0, width, height);
  const y = (dbfs: number) => (dbfs / CURVE_MIN_DBFS) * height;

  context.font = "11px system-ui, sans-serif";
  context.fillStyle = "#a3a3a3";
  context.strokeStyle = "#333333";
  context.lineWidth = 1;
  context.beginPath();
  for (let dbfs = 0; dbfs > CURVE_MIN_DBFS; dbfs -= CURVE_GRID_DB) {
    context.moveTo(0, y(dbfs));
    context.lineTo(width, y(dbfs));
    context.fillText(`${dbfs} dBFS`, 4, y(dbfs) + 12);
  }
  context.stroke();

  context.strokeStyle = "#e5e5e5";
  context.beginPath();
  levels.forEach((level, point) => {
    context.lineTo(((point + 0.5) / levels.length + shift) * width, y(-level / 2));
  });
  context.stroke();
}
