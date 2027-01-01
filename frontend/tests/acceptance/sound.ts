// Black-box tools for the sound of the radio: what the loudspeakers get, what the analyser shows.
// The analyser follows _bmad-output/arch-sdr-lab/contrat-interface.md, never the product code.

import type { BrowserContext, Locator, Page } from "@playwright/test";

/** Listen to what the page sends to the loudspeakers, whatever comes before. */
export async function tapLoudspeakers(context: BrowserContext): Promise<void> {
  await context.addInitScript(() => {
    const taps = new Map<BaseAudioContext, AnalyserNode[]>();
    const connect = AudioNode.prototype.connect as (...args: unknown[]) => unknown;
    function patched(this: AudioNode, target: unknown, ...rest: unknown[]) {
      if (target instanceof AudioDestinationNode) {
        const audio = target.context;
        if (!taps.has(audio)) {
          const both = new GainNode(audio, { channelCount: 2, channelCountMode: "explicit" });
          const split = new ChannelSplitterNode(audio, { numberOfOutputs: 2 });
          connect.call(both, split);
          const ears = [0, 1].map((side) => {
            const ear = new AnalyserNode(audio, { fftSize: 32768 });
            connect.call(split, ear, side);
            return ear;
          });
          taps.set(audio, ears);
          Object.assign(ears, { both });
        }
        connect.call(this, (taps.get(audio) as unknown as { both: GainNode }).both);
      }
      return connect.call(this, target, ...rest);
    }
    AudioNode.prototype.connect = patched as typeof AudioNode.prototype.connect;
    Object.assign(window, { taps });
  });
}

/** Block the sound until a real click or key, as a browser does on a page that nobody touched.
 *
 * Chromium cannot show its own rule here: Playwright reads a page with a simulated gesture. */
export async function blockSound(page: Page): Promise<void> {
  await page.addInitScript(() => {
    let touched = false;
    for (const event of ["pointerdown", "keydown"])
      addEventListener(event, () => (touched = true), { capture: true });
    window.AudioContext = class extends AudioContext {
      constructor(options?: AudioContextOptions) {
        super(options);
        if (!touched) void super.suspend();
      }
      resume(): Promise<void> {
        return touched ? super.resume() : new Promise(() => {}); // it waits, without any error
      }
    };
  });
}

/** Levels in dBFS of a few tones over the last 0.5 s, on the left then on the right. */
export const hearTones = (page: Page, tones: number[]): Promise<number[][]> =>
  page.evaluate((tones) => {
    const { taps } = window as unknown as { taps: Map<BaseAudioContext, AnalyserNode[]> };
    const running = [...taps].find(([audio]) => audio.state === "running");
    if (!running) return [0, 1].map(() => tones.map(() => -120));
    const [audio, ears] = running;
    return ears.map((ear) => {
      const samples = new Float32Array(ear.fftSize);
      ear.getFloatTimeDomainData(samples);
      const last = samples.subarray(samples.length - audio.sampleRate / 2);
      return tones.map((hz) => {
        let [re, im] = [0, 0];
        last.forEach((value, i) => {
          const angle = (2 * Math.PI * hz * i) / audio.sampleRate;
          re += value * Math.cos(angle);
          im += value * Math.sin(angle);
        });
        return 20 * Math.log10(Math.max((2 * Math.hypot(re, im)) / last.length, 1e-6));
      });
    });
  }, tones);

export const BARS = 28;
export const SEGMENTS = 16;
export const SEGMENT_DB = 60 / SEGMENTS;

/** Bar whose centre is the closest to a frequency. */
export const barOf = (hz: number) =>
  Math.round(((BARS - 1) * Math.log(hz / 40)) / Math.log(15_000 / 40));

export interface Bars {
  /** Time of the picture in the page, in ms. */
  at: number;
  /** For each bar, how many segments high it is: 0 when it is empty. */
  heights: number[];
  /** For each bar, the same for its peak, or 0 when none shows above the bar. */
  peaks: number[];
}

/** Read the analyser at each picture of the screen during `ms`; once for 0. */
export const watchBars = (analyser: Locator, ms = 0): Promise<Bars[]> =>
  analyser.evaluate(
    async (element, { ms, bars, segments }) => {
      const canvas = element as HTMLCanvasElement;
      const near = (data: Uint8ClampedArray, color: number[]) =>
        color.every((value, channel) => Math.abs(data[channel] - value) <= 40);
      const read = (at: number) => {
        // On black, like the screen: a segment that is off is only almost transparent.
        const copy = new OffscreenCanvas(canvas.width, canvas.height).getContext("2d")!;
        copy.fillRect(0, 0, canvas.width, canvas.height);
        copy.drawImage(canvas, 0, 0);
        const highest = (bar: number, color: number[]) => {
          for (let row = segments; row > 0; row--) {
            const x = Math.floor(((bar + 0.5) / bars) * canvas.width);
            const y = Math.floor((1 - (row - 0.5) / segments) * canvas.height);
            if (near(copy.getImageData(x, y, 1, 1).data, color)) return row;
          }
          return 0;
        };
        const all = Array.from({ length: bars }, (_, bar) => bar);
        return {
          at,
          heights: all.map((bar) => highest(bar, [0x5f, 0xf2, 0xd2])),
          peaks: all.map((bar) => highest(bar, [0xd6, 0xff, 0xf6])),
        };
      };
      const seen = [];
      const end = performance.now() + ms;
      do {
        await new Promise(requestAnimationFrame);
        seen.push(read(performance.now()));
      } while (performance.now() < end);
      return seen;
    },
    { ms, bars: BARS, segments: SEGMENTS },
  );

/** Height of the line of the settings at the centre of a few bars: 0 at the bottom, 1 at the top. */
export const toneLine = (analyser: Locator, bars: number[]): Promise<number[]> =>
  analyser.evaluate(
    (element, { bars, count }) => {
      const canvas = element as HTMLCanvasElement;
      const copy = new OffscreenCanvas(canvas.width, canvas.height).getContext("2d")!;
      copy.drawImage(canvas, 0, 0);
      return bars.map((bar) => {
        const x = Math.floor(((bar + 0.5) / count) * canvas.width);
        const { data } = copy.getImageData(x, 0, 1, canvas.height);
        const rows = Array.from({ length: canvas.height }, (_, y) => y).filter((y) =>
          [0xff, 0xb3, 0x47, 0xff].every((value, k) => Math.abs(data[4 * y + k] - value) <= 40),
        );
        if (!rows.length) return Number.NaN;
        return 1 - (rows.reduce((sum, y) => sum + y + 0.5, 0) / rows.length) / canvas.height;
      });
    },
    { bars, count: BARS },
  );
