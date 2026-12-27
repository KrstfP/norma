import { FrequencyField } from "@/components/FrequencyField";
import { Slider } from "@/components/ui/slider";
import { COLOR_MAX_DBFS, COLOR_MIN_DBFS } from "@/signal/drawing";
import { INFERNO_GRADIENT } from "@/signal/inferno";
import type { ReceiverState } from "@/signal/messages";

const SOURCE_LABELS: Record<string, string> = {
  simulated: "Source simulée",
};

interface BannerProps {
  receiver: ReceiverState | null;
  live: boolean;
  /** Values asked for, while the receiver does not follow yet. */
  wantedFrequencyHz: number | null;
  wantedGainDb: number | null;
  onFrequency(frequencyHz: number): void;
  onGain(gainDb: number): void;
}

/** Receiver settings. The active gain is the one that the backend reports (AD-6). */
export function Banner(props: BannerProps) {
  const { receiver, live, wantedFrequencyHz, wantedGainDb, onFrequency, onGain } = props;
  const gains = receiver?.limits.gains_db ?? [];
  const activeGain = receiver ? `${receiver.gain_db.toFixed(1)} dB` : "– dB";
  const gainDb = wantedGainDb ?? receiver?.gain_db;
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-2 px-3 py-2 text-sm">
      <FrequencyField
        frequencyHz={wantedFrequencyHz ?? receiver?.center_frequency_hz}
        disabled={!live || !receiver}
        onRequest={onFrequency}
      />
      <div className="flex items-center gap-2">
        <span id="gain-label">Gain</span>
        {/* The slider moves over the list of gains, whose steps may be uneven. */}
        <Slider
          className="w-36"
          aria-labelledby="gain-label"
          aria-valuetext={activeGain}
          disabled={!live || !receiver}
          max={Math.max(1, gains.length - 1)}
          value={[Math.max(0, gains.findIndex((gain) => gain === gainDb))]}
          onValueChange={([index]) => onGain(gains[index])}
        />
        <span className="w-16 tabular-nums">{activeGain}</span>
      </div>
      <div className="ml-auto flex items-center gap-2 tabular-nums text-muted-foreground">
        <span>{COLOR_MIN_DBFS}</span>
        <span className="h-2.5 w-32 rounded-xs" style={{ background: INFERNO_GRADIENT }} />
        <span>{COLOR_MAX_DBFS} dBFS</span>
      </div>
      {live && receiver && (
        <span className="text-muted-foreground">
          {receiver.source.error ?? SOURCE_LABELS[receiver.source.kind] ?? receiver.source.kind}
        </span>
      )}
    </div>
  );
}
