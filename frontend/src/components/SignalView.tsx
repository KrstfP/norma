import {
  type PointerEvent,
  type Ref,
  useEffect,
  useImperativeHandle,
  useLayoutEffect,
  useRef,
  useState,
} from "react";
import { FrequencyAxis } from "@/components/FrequencyAxis";
import type { ReceiverState, SpectrumLine } from "@/signal/messages";
import type { Palette } from "@/signal/palettes";
import { SignalPlot } from "@/signal/plot";

export interface SignalViewHandle {
  addLine(line: SpectrumLine): void;
  /** Forget every line: the next one starts a new picture. */
  clear(): void;
}

interface SignalViewProps {
  ref: Ref<SignalViewHandle>;
  receiver: ReceiverState | null;
  live: boolean;
  palette: Palette;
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

/** Place of the mouse, in whole CSS pixels from the left of the picture. */
interface Hover {
  pixel: number;
  width: number;
}

/** The curve, the axis and the spectrogram. Dragging them changes the band on release. */
export function SignalView(props: SignalViewProps) {
  const { ref, receiver, live, palette, wantedFrequencyHz, onFrequency } = props;
  const curve = useRef<HTMLCanvasElement>(null);
  const spectrogram = useRef<HTMLCanvasElement>(null);
  const reading = useRef<HTMLDivElement>(null);
  const plot = useRef<SignalPlot>(null);
  const [drag, setDrag] = useState<Drag | null>(null);
  const [hover, setHover] = useState<Hover | null>(null);

  useLayoutEffect(() => {
    if (plot.current) plot.current.setPalette(palette);
    else plot.current = new SignalPlot(curve.current!, spectrogram.current!, reading.current!, palette);
  }, [palette]);
  useImperativeHandle(
    ref,
    () => ({
      addLine: (line) => plot.current!.addLine(line),
      clear: () => plot.current!.clear(),
    }),
    [],
  );

  // After the release, the picture stays in place until the receiver follows or refuses.
  if (drag && (!live || (drag.released && wantedFrequencyHz === null))) setDrag(null);
  const draggedHz = drag?.centerHz ?? null;
  useEffect(() => plot.current!.centerOn(draggedHz), [draggedHz]);

  // The axis and the reading share one band: they never disagree.
  const centerFrequencyHz = draggedHz ?? receiver?.center_frequency_hz;
  const sampleRateHz = receiver?.sample_rate_hz;
  const shownHover = live && receiver ? hover : null;
  // Before the browser paints, so that an old reading never shows.
  useLayoutEffect(() => {
    plot.current!.pointAt(
      shownHover && { ...shownHover, centerFrequencyHz: centerFrequencyHz!, sampleRateHz: sampleRateHz! },
    );
  }, [shownHover, centerFrequencyHz, sampleRateHz]);

  const follow = (event: PointerEvent<HTMLElement>) => {
    const { left, top, width, height } = event.currentTarget.getBoundingClientRect();
    const pixel = Math.floor(event.clientX - left);
    const y = event.clientY - top;
    // While dragging, the mouse is still followed outside of the picture.
    const inside = pixel >= 0 && pixel < width && y >= 0 && y < height;
    setHover(inside ? { pixel, width } : null);
  };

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
    follow(event);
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
      className="relative flex min-h-0 flex-1 cursor-grab touch-none flex-col select-none active:cursor-grabbing"
      onPointerDown={start}
      onPointerEnter={follow}
      onPointerMove={move}
      onPointerLeave={() => setHover(null)}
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
            centerFrequencyHz={centerFrequencyHz!}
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
      {shownHover && (
        <div
          className="pointer-events-none absolute inset-y-0 w-px bg-white"
          style={{ left: shownHover.pixel }}
        />
      )}
      {/* Its text is written by the plot at each line, outside of React (AD-10). */}
      <div
        ref={reading}
        role="group"
        aria-label="Lecture"
        hidden={!shownHover}
        className="pointer-events-none absolute top-1.5 rounded bg-black/85 px-2 py-1 text-sm whitespace-nowrap tabular-nums"
        style={shownHover ? besideLine(shownHover) : undefined}
      />
    </div>
  );
}

/** Put the text on the side of the line that has the most room. */
function besideLine({ pixel, width }: Hover) {
  const gap = 8;
  return pixel < width / 2 ? { left: pixel + 1 + gap } : { right: width - pixel + gap };
}
