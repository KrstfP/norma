import { type PointerEvent, type Ref, useEffect, useImperativeHandle, useRef, useState } from "react";
import { FrequencyAxis } from "@/components/FrequencyAxis";
import type { ReceiverState, SpectrumLine } from "@/signal/messages";
import { SignalPlot } from "@/signal/plot";

export interface SignalViewHandle {
  addLine(line: SpectrumLine): void;
}

interface SignalViewProps {
  ref: Ref<SignalViewHandle>;
  receiver: ReceiverState | null;
  live: boolean;
  /** Frequency asked for, while the receiver does not follow yet. */
  wantedFrequencyHz: number | null;
  onFrequency(frequencyHz: number): void;
}

interface Drag {
  startX: number;
  /** Frequency that the picture is centred on. */
  centerHz: number;
  released: boolean;
}

/** The curve, the axis and the spectrogram. Dragging them changes the band on release. */
export function SignalView(props: SignalViewProps) {
  const { ref, receiver, live, wantedFrequencyHz, onFrequency } = props;
  const curve = useRef<HTMLCanvasElement>(null);
  const spectrogram = useRef<HTMLCanvasElement>(null);
  const plot = useRef<SignalPlot>(null);
  const [drag, setDrag] = useState<Drag | null>(null);

  useEffect(() => {
    plot.current = new SignalPlot(curve.current!, spectrogram.current!);
  }, []);
  useImperativeHandle(ref, () => ({ addLine: (line) => plot.current!.addLine(line) }), []);

  // After the release, the picture stays in place until the receiver follows or refuses.
  if (drag && (!live || (drag.released && wantedFrequencyHz === null))) setDrag(null);
  const draggedHz = drag?.centerHz ?? null;
  useEffect(() => plot.current!.centerOn(draggedHz), [draggedHz]);

  const start = (event: PointerEvent<HTMLElement>) => {
    if (!live || !receiver || event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    setDrag({
      startX: event.clientX,
      centerHz: receiver.center_frequency_hz,
      released: false,
    });
  };
  const centerAt = (event: PointerEvent<HTMLElement>, startX: number) => {
    const moved = (event.clientX - startX) / event.currentTarget.clientWidth;
    return Math.round(receiver!.center_frequency_hz - moved * receiver!.sample_rate_hz);
  };
  const move = (event: PointerEvent<HTMLElement>) => {
    if (!drag || drag.released) return;
    setDrag({ ...drag, centerHz: centerAt(event, drag.startX) });
  };
  const release = (event: PointerEvent<HTMLElement>) => {
    if (!drag || drag.released) return;
    const centerHz = centerAt(event, drag.startX);
    if (centerHz === receiver!.center_frequency_hz) {
      setDrag(null); // a simple click
      return;
    }
    setDrag({ ...drag, centerHz, released: true });
    onFrequency(centerHz);
  };

  return (
    <div
      className="flex min-h-0 flex-1 cursor-grab touch-none flex-col select-none active:cursor-grabbing"
      onPointerDown={start}
      onPointerMove={move}
      onPointerUp={release}
      onPointerCancel={() => setDrag(null)}
    >
      <canvas
        ref={curve}
        role="img"
        aria-label="Courbe de spectre"
        className="h-0 min-h-0 w-full flex-[35]"
      />
      <div className="relative h-6 shrink-0 overflow-hidden text-xs tabular-nums text-muted-foreground">
        {receiver && (
          <FrequencyAxis
            centerFrequencyHz={draggedHz ?? receiver.center_frequency_hz}
            sampleRateHz={receiver.sample_rate_hz}
          />
        )}
        <span className="absolute top-1 right-1">MHz</span>
      </div>
      <div className="min-h-0 flex-[65] overflow-hidden bg-black">
        <canvas
          ref={spectrogram}
          role="img"
          aria-label="Spectrogramme"
          width={2048}
          className="block size-full"
        />
      </div>
    </div>
  );
}
