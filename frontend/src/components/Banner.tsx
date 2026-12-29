import { FrequencyField } from "@/components/FrequencyField";
import { NativeSelect } from "@/components/ui/native-select";
import { Slider } from "@/components/ui/slider";
import { COLOR_MAX_DBFS, COLOR_MIN_DBFS } from "@/signal/drawing";
import type { ReceiverState } from "@/signal/messages";
import { findPalette, type Palette, PALETTES } from "@/signal/palettes";

const SOURCE_LABELS: Record<string, string> = {
  simulated: "Source simulée",
  rtlsdr: "SDR détectée",
};

const COUNT = new Intl.NumberFormat("fr-FR");

interface BannerProps {
  receiver: ReceiverState | null;
  /** Whether the receiver works and can be reached. */
  live: boolean;
  /** Values asked for, while the receiver does not follow yet. */
  wantedFrequencyHz: number | null;
  wantedGainDb: number | null;
  palette: Palette;
  onFrequency(frequencyHz: number): void;
  onGain(gainDb: number): void;
  onPalette(palette: Palette): void;
}

/** Receiver settings and colours. The active gain is the one that the backend reports (AD-6). */
export function Banner(props: BannerProps) {
  const { receiver, live, wantedFrequencyHz, wantedGainDb, palette } = props;
  const { onFrequency, onGain, onPalette } = props;
  const gains = receiver?.limits.gains_db ?? [];
  const activeGain = receiver ? `${receiver.gain_db.toFixed(1)} dB` : "– dB";
  const gainDb = wantedGainDb ?? receiver?.gain_db;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-3 py-2 text-sm">
      <FrequencyField
        frequencyHz={wantedFrequencyHz ?? receiver?.center_frequency_hz}
        disabled={!live || !receiver}
        onRequest={onFrequency}
      />
      <div className="flex items-center gap-2">
        <span id="gain-label">Gain</span>
        {/* The slider moves over the list of gains, whose steps may be uneven. */}
        <Slider
          className="w-32"
          aria-labelledby="gain-label"
          aria-valuetext={activeGain}
          disabled={!live || !receiver}
          max={Math.max(1, gains.length - 1)}
          value={[Math.max(0, gains.findIndex((gain) => gain === gainDb))]}
          onValueChange={([index]) => onGain(gains[index])}
        />
        <span className="w-16 tabular-nums">{activeGain}</span>
      </div>
      <label className="ml-auto flex items-center gap-2">
        Palette
        <NativeSelect
          disabled={!live || !receiver}
          value={palette.id}
          onChange={(event) => onPalette(findPalette(event.target.value))}
        >
          {PALETTES.map(({ id, label }) => (
            <option key={id} value={id}>
              {label}
            </option>
          ))}
        </NativeSelect>
      </label>
      <div className="flex items-center gap-2 tabular-nums text-muted-foreground">
        <span>{COLOR_MIN_DBFS}</span>
        <span
          role="img"
          aria-label="Échelle de couleurs"
          className="h-2.5 w-32"
          style={{ background: palette.gradient }}
        />
        <span>{COLOR_MAX_DBFS} dBFS</span>
      </div>
      {live && receiver && (
        <div className="flex gap-4 text-muted-foreground">
          <span>{SOURCE_LABELS[receiver.source.kind] ?? receiver.source.kind}</span>
          <span className="tabular-nums">
            Échantillons perdus : {COUNT.format(receiver.lost_samples)}
          </span>
        </div>
      )}
    </div>
  );
}
