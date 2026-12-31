import type { ReactNode } from "react";
import { FrequencyField } from "@/components/FrequencyField";
import { GainControl, ReceptionStatus } from "@/components/Reception";
import { StationDisplay } from "@/components/StationDisplay";
import { Slider } from "@/components/ui/slider";
import type { SoundSettings } from "@/radio/useRadioSound";
import type { RadioState, ReceiverState } from "@/signal/messages";

interface RadioViewProps {
  radio: RadioState;
  receiver: ReceiverState | null;
  /** Whether the receiver works and can be reached. */
  live: boolean;
  sound: SoundSettings;
  /** Why the radio does not play. */
  problem: ReactNode;
  /** Why the station asked for is refused. */
  refusal: string | null;
  /** Values asked for, while the receiver does not follow yet. */
  wantedStationHz: number | null;
  wantedGainDb: number | null;
  onStation(frequencyHz: number): void;
  onGain(gainDb: number): void;
}

/** The radio. The volume and mute belong to this page, the rest to the backend (AD-19). */
export function RadioView(props: RadioViewProps) {
  const { radio, receiver, live, sound, problem, refusal } = props;
  const { wantedStationHz, wantedGainDb, onStation, onGain } = props;
  return (
    <div className="flex flex-col gap-3 p-3">
      <div className="grid grid-cols-[1fr_300px] rounded-lg border bg-display-surface">
        <StationDisplay
          frequencyHz={radio.station_frequency_hz}
          stereo={live && radio.stereo_pilot}
          muted={live && sound.muted}
          name={radio.rds.name}
          text={radio.rds.text}
          refusal={refusal}
          problem={problem}
        />
        <div className="grid content-center gap-4 border-l p-5.5">
          <div
            onKeyDown={(event) => {
              // Leaving the field gives it back the active station.
              if (event.key === "Escape") (event.target as HTMLElement).blur();
            }}
          >
            <FrequencyField
              label="Station"
              name="Fréquence de la station en MHz"
              digits={1}
              frequencyHz={wantedStationHz ?? radio.station_frequency_hz}
              disabled={!live}
              onRequest={onStation}
            />
          </div>
          <div className="flex items-center gap-2">
            <span id="volume-label">Volume</span>
            <Slider
              className="[&_[data-slot=slider-range]]:bg-display-lit"
              aria-labelledby="volume-label"
              value={[sound.volume]}
              onValueChange={([volume]) => sound.setVolume(volume)}
            />
            <span className="w-8 text-right tabular-nums text-muted-foreground">{sound.volume}</span>
          </div>
          {sound.blocked ? (
            <button
              type="button"
              className="h-10 rounded-[5px] bg-display-lit text-display-on-lit"
              onClick={() => {
                sound.unlock();
                sound.setMuted(false);
              }}
            >
              ▶ Écouter
            </button>
          ) : (
            <button
              type="button"
              aria-pressed={sound.muted}
              className="h-10 rounded-[5px] border border-white/19 bg-display-control aria-pressed:bg-display-lit aria-pressed:text-display-on-lit"
              onClick={() => sound.setMuted(!sound.muted)}
            >
              Muet
            </button>
          )}
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        {live && receiver && <ReceptionStatus receiver={receiver} />}
        <div className="ml-auto">
          <GainControl receiver={receiver} live={live} wantedDb={wantedGainDb} onGain={onGain} />
        </div>
      </div>
    </div>
  );
}
