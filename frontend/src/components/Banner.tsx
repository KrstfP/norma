import { FrequencyField } from "@/components/FrequencyField";
import { GainControl, ReceptionStatus } from "@/components/Reception";
import { NativeSelect } from "@/components/ui/native-select";
import { COLOR_MAX_DBFS, COLOR_MIN_DBFS } from "@/signal/drawing";
import type { ReceiverState } from "@/signal/messages";
import { findPalette, type Palette, PALETTES } from "@/signal/palettes";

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

/** Receiver settings and colours. */
export function Banner(props: BannerProps) {
  const { receiver, live, wantedFrequencyHz, wantedGainDb, palette } = props;
  const { onFrequency, onGain, onPalette } = props;
  return (
    <div className="flex flex-wrap items-center gap-x-4 gap-y-2 px-3 py-2 text-sm">
      <FrequencyField
        label="Fréquence"
        digits={3}
        frequencyHz={wantedFrequencyHz ?? receiver?.center_frequency_hz}
        disabled={!live || !receiver}
        onRequest={onFrequency}
      />
      <GainControl receiver={receiver} live={live} wantedDb={wantedGainDb} onGain={onGain} />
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
      {live && receiver && <ReceptionStatus receiver={receiver} />}
    </div>
  );
}
