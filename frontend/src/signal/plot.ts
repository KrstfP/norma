import { drawCurve, drawHistory, drawSpectrogramLine } from "./drawing";
import type { SpectrumLine } from "./messages";

const HISTORY_LINES = 600; // 30 seconds

/** The curve and the spectrogram, drawn outside of React (AD-10). */
export class SignalPlot {
  /** Newest first. */
  private history: SpectrumLine[] = [];
  private centerHz: number | null = null;
  private readonly curve: HTMLCanvasElement;
  private readonly spectrogram: HTMLCanvasElement;

  constructor(curve: HTMLCanvasElement, spectrogram: HTMLCanvasElement) {
    this.curve = curve;
    this.spectrogram = spectrogram;
    spectrogram.height = HISTORY_LINES;
  }

  addLine(line: SpectrumLine): void {
    const [previous] = this.history;
    this.history.unshift(line);
    this.history.length = Math.min(this.history.length, HISTORY_LINES);
    const sameBand =
      previous?.centerFrequencyHz === line.centerFrequencyHz &&
      previous.sampleRateHz === line.sampleRateHz &&
      previous.levels.length === line.levels.length;
    if (sameBand) drawSpectrogramLine(this.spectrogram, line);
    else drawHistory(this.spectrogram, this.history);
    this.place();
  }

  /** Show the picture as if the band were centred there, or on the newest line for null. */
  centerOn(frequencyHz: number | null): void {
    this.centerHz = frequencyHz;
    this.place();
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
