import { Input } from "@/components/ui/input";
import { Slider } from "@/components/ui/slider";
import { COLOR_MAX_DBFS, COLOR_MIN_DBFS } from "@/signal/drawing";
import { INFERNO_GRADIENT } from "@/signal/inferno";
import type { ReceiverState } from "@/signal/messages";

const GAIN_MAX_DB = 50;

const SOURCE_LABELS: Record<string, string> = {
  simulated: "Source simulée",
};

interface BannerProps {
  receiver: ReceiverState | null;
  live: boolean;
}

/** Receiver settings, as the backend reports them (AD-6). The controls come with story 2. */
export function Banner({ receiver, live }: BannerProps) {
  const gainDb = receiver?.gain_db;
  return (
    <div className="flex flex-wrap items-center gap-x-6 gap-y-2 px-3 py-2 text-sm">
      <label className="flex items-center gap-2">
        Fréquence
        <Input
          className="w-28 tabular-nums"
          disabled
          readOnly
          value={receiver ? (receiver.center_frequency_hz / 1e6).toFixed(3) : ""}
        />
        <span aria-hidden>MHz</span>
      </label>
      <div className="flex items-center gap-2">
        <span id="gain-label">Gain</span>
        <Slider
          className="w-36"
          aria-labelledby="gain-label"
          disabled
          max={GAIN_MAX_DB}
          step={0.1}
          value={[gainDb ?? 0]}
        />
        <span className="w-16 tabular-nums">{gainDb?.toFixed(1) ?? "–"} dB</span>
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
