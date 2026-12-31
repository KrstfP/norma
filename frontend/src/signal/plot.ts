import { drawCurve, drawHistory, drawSpectrogramLine, levelColors } from "./drawing";
import type { SpectrumLine } from "./messages";
import type { Palette } from "./palettes";
import { type Pointer, readSignal } from "./reading";

const HISTORY_LINES = 600; // 30 seconds

/** The curve, the spectrograms and the reading under the mouse, drawn outside of React (AD-10). */
export class SignalPlot {
  /** Newest first. */
  private history: SpectrumLine[] = [];
  private centerHz: number | null = null;
  private pointer: Pointer | null = null;
  private colorOfLevel: Uint32Array;
  private readonly curve: HTMLCanvasElement;
  private readonly spectrogram: HTMLCanvasElement;
  /** Every place that shows the history, the one above included. */
  private readonly spectrograms = new Set<HTMLCanvasElement>();
  private readonly reading: HTMLElement;

  constructor(
    curve: HTMLCanvasElement,
    spectrogram: HTMLCanvasElement,
    reading: HTMLElement,
    palette: Palette,
  ) {
    this.curve = curve;
    this.spectrogram = spectrogram;
    this.reading = reading;
    this.colorOfLevel = levelColors(palette);
    this.addSpectrogram(spectrogram);
  }

  /** Show the history there too, until the returned function is called. */
  addSpectrogram(canvas: HTMLCanvasElement): () => void {
    canvas.height = HISTORY_LINES;
    this.spectrograms.add(canvas);
    if (this.history.length) drawHistory(canvas, this.history, this.colorOfLevel);
    return () => this.spectrograms.delete(canvas);
  }

  addLine(line: SpectrumLine): void {
    const [previous] = this.history;
    this.history.unshift(line);
    this.history.length = Math.min(this.history.length, HISTORY_LINES);
    const sameBand =
      previous?.centerFrequencyHz === line.centerFrequencyHz &&
      previous.sampleRateHz === line.sampleRateHz &&
      previous.levels.length === line.levels.length;
    if (sameBand) {
      for (const canvas of this.spectrograms) drawSpectrogramLine(canvas, line, this.colorOfLevel);
    } else this.drawSpectrograms();
    this.place();
    this.read();
  }

  /** Forget every line: the next one starts a new picture. */
  clear(): void {
    this.history = [];
    for (const canvas of [this.curve, ...this.spectrograms]) {
      const context = canvas.getContext("2d")!;
      context.resetTransform();
      context.clearRect(0, 0, canvas.width, canvas.height);
    }
    this.read();
  }

  /** Colour every line again. The levels are kept, so nothing is lost. */
  setPalette(palette: Palette): void {
    this.colorOfLevel = levelColors(palette);
    if (this.history.length) this.drawSpectrograms();
  }

  /** Read the signal there from now on, or stop reading for null. */
  pointAt(pointer: Pointer | null): void {
    this.pointer = pointer;
    this.read();
  }

  /** Show the picture as if the band were centred there, or on the newest line for null. */
  centerOn(frequencyHz: number | null): void {
    this.centerHz = frequencyHz;
    this.place();
  }

  private drawSpectrograms(): void {
    for (const canvas of this.spectrograms) drawHistory(canvas, this.history, this.colorOfLevel);
  }

  private read(): void {
    if (this.pointer) this.reading.textContent = readSignal(this.history[0], this.pointer);
  }

  private place(): void {
    const [newest] = this.history;
    if (!newest) return;
    const shift =
      this.centerHz === null
        ? 0
        : (newest.centerFrequencyHz - this.centerHz) / newest.sampleRateHz;
    this.spectrogram.style.transform = shift ? `translateX(${100 * shift}%)` : "";
    drawCurve(this.curve, newest, shift);
  }
}
