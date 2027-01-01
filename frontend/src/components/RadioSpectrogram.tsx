import type { RefCallback } from "react";
import { FrequencyAxis } from "@/components/FrequencyAxis";
import { StationPicker } from "@/components/StationPicker";
import { type Band, placeOf } from "@/radio/band";
import type { ReceiverState } from "@/signal/messages";

const STATION_WIDTH_HZ = 200_000;

interface RadioSpectrogramProps {
  /** Hands over the canvas, which is drawn outside of React (AD-10). */
  canvasRef: RefCallback<HTMLCanvasElement>;
  stationHz: number;
  receiver: ReceiverState | null;
  received: Band | null;
  live: boolean;
  onStation(frequencyHz: number): void;
}

/** The signals of the received band, with a marker around the station. */
export function RadioSpectrogram(props: RadioSpectrogramProps) {
  const { canvasRef, stationHz, receiver, received, live, onStation } = props;
  return (
    <div className="flex flex-1 flex-col">
      <StationPicker
        band={received}
        live={live}
        onStation={onStation}
        className="min-h-[170px] flex-1 overflow-hidden bg-black"
        readingClassName="top-1.5"
      >
        <canvas
          ref={canvasRef}
          role="img"
          aria-label="Spectrogramme de la radio"
          width={2048}
          className="absolute inset-0 size-full"
        />
        {received && (
          <div
            role="img"
            aria-label="Station écoutée"
            className="pointer-events-none absolute inset-y-0 border-x border-white bg-white/11"
            style={{
              left: placeOf(stationHz - STATION_WIDTH_HZ / 2, received),
              width: placeOf(received.lowHz + STATION_WIDTH_HZ, received),
            }}
          />
        )}
      </StationPicker>
      <div className="relative h-6 shrink-0 overflow-hidden text-xs tabular-nums text-muted-foreground">
        {receiver && (
          <FrequencyAxis
            centerFrequencyHz={receiver.center_frequency_hz}
            sampleRateHz={receiver.sample_rate_hz}
          />
        )}
        <span className="absolute top-1 right-1">MHz</span>
      </div>
    </div>
  );
}
