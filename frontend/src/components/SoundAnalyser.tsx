import { useEffect, useRef } from "react";
import {
  analyserPicture,
  barLevels,
  drawAnalyser,
  NO_PEAKS,
  nextPeaks,
  placeOfSound,
  type Tone,
} from "@/radio/analyser";
import type { SoundSpectrum } from "@/radio/sound";

const PICTURE_INTERVAL_MS = 30;

const MARKS = [
  { hz: 40, text: "Graves" },
  { hz: 250, text: "250" },
  { hz: 1_000, text: "1k" },
  { hz: 4_000, text: "4k" },
  { hz: 15_000, text: "Aigus" },
];

interface SoundAnalyserProps {
  tone: Tone;
  /** Returns the sound being played, or null without any. */
  listen(): SoundSpectrum | null;
}

/** The level of the sound from bass to treble, drawn outside of React (AD-10). */
export function SoundAnalyser({ tone, listen }: SoundAnalyserProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const latest = useRef({ tone, listen });
  useEffect(() => {
    latest.current = { tone, listen };
  });

  useEffect(() => {
    const canvas = canvasRef.current!;
    let peaks = NO_PEAKS;
    let drawn = "";
    let last = performance.now();
    const show = (now: number) => {
      request = requestAnimationFrame(show);
      if (now - last < PICTURE_INTERVAL_MS) return;
      const sound = latest.current.listen();
      const levels = sound ? barLevels(sound.levels, sound.stepHz) : NO_PEAKS;
      peaks = nextPeaks(peaks, levels, (now - last) / 1000);
      last = now;
      const picture = analyserPicture(levels, peaks, latest.current.tone);
      const size: [number, number, number] = [
        canvas.clientWidth,
        canvas.clientHeight,
        window.devicePixelRatio,
      ];
      const wanted = JSON.stringify([picture, size]);
      if (wanted === drawn) return;
      drawn = wanted;
      drawAnalyser(canvas, picture, size);
    };
    let request = requestAnimationFrame(show);
    return () => cancelAnimationFrame(request);
  }, []);

  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1 self-stretch pl-6">
      <div className="relative min-h-0 flex-1">
        <canvas
          ref={canvasRef}
          role="img"
          aria-label="Analyseur du son"
          className="absolute inset-0 size-full"
        />
      </div>
      <div aria-hidden className="relative h-4 font-mono text-xs text-display-label">
        {MARKS.map(({ hz, text }) => (
          <span
            key={hz}
            className="absolute -translate-x-1/2"
            style={{ left: `${100 * placeOfSound(hz)}%` }}
          >
            {text}
          </span>
        ))}
      </div>
    </div>
  );
}
