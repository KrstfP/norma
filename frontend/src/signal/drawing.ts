import { COLORS, INFERNO } from "./inferno";
import type { SpectrumLine } from "./messages";

export const COLOR_MIN_DBFS = -100;
export const COLOR_MAX_DBFS = -10;

const CURVE_MIN_DBFS = -110;
const CURVE_GRID_DB = 20;

/** Opaque RGBA colour of every possible level byte, on the fixed colour scale. */
const COLOR_OF_LEVEL = new Uint8ClampedArray(256 * 4);
for (let level = 0; level < 256; level++) {
  const place = (-level / 2 - COLOR_MIN_DBFS) / (COLOR_MAX_DBFS - COLOR_MIN_DBFS);
  const color = Math.round(Math.min(1, Math.max(0, place)) * (COLORS - 1));
  COLOR_OF_LEVEL.set(INFERNO.subarray(3 * color, 3 * color + 3), 4 * level);
  COLOR_OF_LEVEL[4 * level + 3] = 255;
}

/** Add a line at the top of the spectrogram: one pixel per point, one row per line. */
export function drawSpectrogramLine(canvas: HTMLCanvasElement, { levels }: SpectrumLine): void {
  if (canvas.width !== levels.length) canvas.width = levels.length; // also clears it
  const context = canvas.getContext("2d")!;
  context.drawImage(canvas, 0, 1);
  const row = context.createImageData(levels.length, 1);
  levels.forEach((level, point) => {
    row.data.set(COLOR_OF_LEVEL.subarray(4 * level, 4 * level + 4), 4 * point);
  });
  context.putImageData(row, 0, 0);
}

/** Redraw the curve at the resolution of the screen. */
export function drawCurve(canvas: HTMLCanvasElement, { levels }: SpectrumLine): void {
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
    context.lineTo(((point + 0.5) / levels.length) * width, y(-level / 2));
  });
  context.stroke();
}
