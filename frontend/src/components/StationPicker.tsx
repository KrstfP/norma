import { type PointerEvent, type ReactNode, useRef, useState } from "react";
import { type Band, stationAt } from "@/radio/band";
import { besideMouse, type Hover, hoverOf } from "@/signal/hover";

/** A hand may tremble that much, in CSS pixels, during a click. */
const CLICK_REACH = 3;

interface StationPickerProps {
  /** Frequencies from the left to the right of the element, or null while they are unknown. */
  band: Band | null;
  /** Whether the receiver works and can be reached. */
  live: boolean;
  onStation(frequencyHz: number): void;
  /** Accessible name, when the element is more than a frame. */
  name?: string;
  className: string;
  /** Where the frequency under the mouse shows, from the top of the element. */
  readingClassName: string;
  children: ReactNode;
}

interface Press {
  x: number;
  y: number;
  stationHz: number;
}

/** An element where a click chooses the station under the mouse. A drag does nothing. */
export function StationPicker(props: StationPickerProps) {
  const { band, live, onStation, name, className, readingClassName, children } = props;
  const [hover, setHover] = useState<Hover | null>(null);
  const press = useRef<Press | null>(null);
  const active = live && band !== null;

  const start = (event: PointerEvent<HTMLElement>) => {
    const pressed = hoverOf(event);
    if (!active || !pressed || event.button !== 0) return;
    event.currentTarget.setPointerCapture(event.pointerId);
    press.current = {
      x: event.clientX,
      y: event.clientY,
      stationHz: stationAt(pressed, band),
    };
  };
  const checkReach = ({ clientX, clientY }: PointerEvent<HTMLElement>) => {
    if (!press.current) return;
    const { x, y } = press.current;
    if (Math.hypot(clientX - x, clientY - y) > CLICK_REACH) press.current = null;
  };
  const release = (event: PointerEvent<HTMLElement>) => {
    checkReach(event);
    if (press.current && active) onStation(press.current.stationHz);
    press.current = null;
  };

  return (
    <div
      role={name && "group"}
      aria-label={name}
      className={`relative touch-none select-none ${active ? "cursor-pointer" : ""} ${className}`}
      onPointerDown={start}
      onPointerEnter={(event) => setHover(hoverOf(event))}
      onPointerMove={(event) => {
        setHover(hoverOf(event));
        checkReach(event);
      }}
      onPointerLeave={() => setHover(null)}
      onPointerUp={release}
      onPointerCancel={() => {
        press.current = null;
      }}
    >
      {children}
      {active && hover && (
        <div
          role="group"
          aria-label="Fréquence sous le curseur"
          className={`pointer-events-none absolute rounded bg-black/85 px-2 py-0.5 font-sans text-sm whitespace-nowrap text-foreground tabular-nums ${readingClassName}`}
          style={besideMouse(hover)}
        >
          {(stationAt(hover, band) / 1e6).toFixed(1)} MHz
        </div>
      )}
    </div>
  );
}
