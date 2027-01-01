import type { ReactNode, RefCallback } from "react";
import { FmScale } from "@/components/FmScale";
import { FrequencyField } from "@/components/FrequencyField";
import { RadioSpectrogram } from "@/components/RadioSpectrogram";
import { GainControl, ReceptionStatus } from "@/components/Reception";
import { StationDisplay } from "@/components/StationDisplay";
import { SoundAnalyser } from "@/components/SoundAnalyser";
import { SoundSlider, ToneSlider } from "@/components/SoundSliders";
import type { PageSound } from "@/radio/useRadioSound";
import type { RadioState, ReceiverState } from "@/signal/messages";

interface RadioViewProps {
  radio: RadioState;
  receiver: ReceiverState | null;
  /** Whether the receiver works and can be reached. */
  live: boolean;
  sound: PageSound;
  /** Why the radio does not play. */
  problem: ReactNode;
  /** Why the station asked for is refused. */
  refusal: string | null;
  /** Values asked for, while the receiver does not follow yet. */
  wantedStationHz: number | null;
  wantedGainDb: number | null;
  /** Hands over the canvas of the spectrogram, which is drawn outside of React (AD-10). */
  spectrogramRef: RefCallback<HTMLCanvasElement>;
  onStation(frequencyHz: number): void;
  onGain(gainDb: number): void;
}

interface ToggleProps {
  name: string;
  active: boolean;
  onChange(active: boolean): void;
}

function Toggle({ name, active, onChange }: ToggleProps) {
  return (
    <button
      type="button"
      aria-pressed={active}
      className="h-10 rounded-[5px] border border-white/19 bg-display-control aria-pressed:bg-display-lit aria-pressed:text-display-on-lit"
      onClick={() => onChange(!active)}
    >
      {name}
    </button>
  );
}

/** The radio. The sound settings belong to this page, the rest to the backend (AD-19). */
export function RadioView(props: RadioViewProps) {
  const { radio, receiver, live, sound, problem, refusal } = props;
  const { wantedStationHz, wantedGainDb, spectrogramRef, onStation, onGain } = props;
  const { settings } = sound;
  const stationHz = radio.station_frequency_hz;
  const received = receiver && {
    lowHz: receiver.center_frequency_hz - receiver.sample_rate_hz / 2,
    highHz: receiver.center_frequency_hz + receiver.sample_rate_hz / 2,
  };
  return (
    <div className="flex flex-1 flex-col gap-3 p-3">
      <div className="grid grid-cols-[1fr_300px] rounded-lg border bg-display-surface">
        <StationDisplay
          frequencyHz={stationHz}
          stereo={live && radio.stereo_pilot && !settings.mono}
          mono={live && settings.mono}
          muted={live && settings.muted}
          name={radio.rds.name}
          text={radio.rds.text}
          refusal={refusal}
          problem={problem}
          analyser={<SoundAnalyser tone={settings} listen={sound.listen} />}
        >
          <FmScale stationHz={stationHz} received={received} live={live} onStation={onStation} />
        </StationDisplay>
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
              frequencyHz={wantedStationHz ?? stationHz}
              disabled={!live}
              onRequest={onStation}
            />
          </div>
          <SoundSlider
            name="Volume"
            value={settings.volume}
            onChange={(volume) => sound.change({ volume })}
          />
          <ToneSlider
            name="Graves"
            value={settings.bass}
            onChange={(bass) => sound.change({ bass })}
          />
          <ToneSlider
            name="Aigus"
            value={settings.treble}
            onChange={(treble) => sound.change({ treble })}
          />
          <div className="grid grid-cols-2 gap-2">
            {sound.blocked ? (
              <button
                type="button"
                className="h-10 rounded-[5px] bg-display-lit text-display-on-lit"
                onClick={() => {
                  sound.unlock();
                  sound.change({ muted: false });
                }}
              >
                ▶ Écouter
              </button>
            ) : (
              <Toggle
                name="Muet"
                active={settings.muted}
                onChange={(muted) => sound.change({ muted })}
              />
            )}
            <Toggle name="Mono" active={settings.mono} onChange={(mono) => sound.change({ mono })} />
          </div>
        </div>
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        {live && receiver && (
          <>
            <p className="text-muted-foreground">Clique sur un signal pour l'écouter</p>
            <ReceptionStatus receiver={receiver} />
          </>
        )}
        <div className="ml-auto">
          <GainControl receiver={receiver} live={live} wantedDb={wantedGainDb} onGain={onGain} />
        </div>
      </div>
      <RadioSpectrogram
        canvasRef={spectrogramRef}
        stationHz={stationHz}
        receiver={receiver}
        received={received}
        live={live}
        onStation={onStation}
      />
    </div>
  );
}
