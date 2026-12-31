import { StationPicker } from "@/components/StationPicker";
import { type Band, cutTo, FM_BAND, placeOf } from "@/radio/band";

const TICK_STEP_HZ = 500_000;
const LABEL_STEP_HZ = 2_000_000;
const TICKS_HZ = Array.from(
  { length: (FM_BAND.highHz - FM_BAND.lowHz) / TICK_STEP_HZ + 1 },
  (_, i) => FM_BAND.lowHz + i * TICK_STEP_HZ,
);

interface FmScaleProps {
  stationHz: number;
  /** Band that the receiver gets, or null while it is unknown. */
  received: Band | null;
  live: boolean;
  onStation(frequencyHz: number): void;
}

/** Every FM frequency, with the station and the received band. */
export function FmScale({ stationHz, received, live, onStation }: FmScaleProps) {
  const shown = received && cutTo(received, FM_BAND);
  return (
    <StationPicker
      name="Échelle FM"
      band={FM_BAND}
      live={live}
      onStation={onStation}
      className="mt-3.5 h-11 font-mono text-xs text-display-label"
      readingClassName="-top-2.5"
    >
      <div aria-hidden>
        {TICKS_HZ.map((hz) => {
          const labelled = hz % LABEL_STEP_HZ === 0;
          return (
            <div
              key={hz}
              className="absolute top-4 -translate-x-1/2"
              style={{ left: placeOf(hz, FM_BAND) }}
            >
              <div
                className={`mx-auto w-px ${labelled ? "h-3 bg-display-lit" : "h-[7px] bg-display-lit/50"}`}
              />
              {labelled && <div className="mt-0.5">{hz / 1e6}</div>}
            </div>
          );
        })}
      </div>
      {shown && (
        <div
          role="img"
          aria-label="Bande reçue"
          className="pointer-events-none absolute top-3.5 h-4 bg-display-band"
          style={{
            left: placeOf(shown.lowHz, FM_BAND),
            width: placeOf(FM_BAND.lowHz + shown.highHz - shown.lowHz, FM_BAND),
          }}
        />
      )}
      <div
        role="img"
        aria-label="Aiguille"
        className="pointer-events-none absolute top-1.5 h-6 w-[3px] -translate-x-1/2 bg-display-pointer"
        style={{ left: placeOf(stationHz, FM_BAND) }}
      />
    </StationPicker>
  );
}
