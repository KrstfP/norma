import { Slider } from "@/components/ui/slider";
import type { ReceiverState, SourceError } from "@/signal/messages";

const SOURCE_LABELS: Record<string, string> = {
  simulated: "Source simulée",
  rtlsdr: "SDR détectée",
};

const COUNT = new Intl.NumberFormat("fr-FR");

interface GainControlProps {
  receiver: ReceiverState | null;
  live: boolean;
  /** Gain asked for, while the receiver does not follow yet. */
  wantedDb: number | null;
  onGain(gainDb: number): void;
}

/** The active gain is the one that the backend reports (AD-6). */
export function GainControl({ receiver, live, wantedDb, onGain }: GainControlProps) {
  const gains = receiver?.limits.gains_db ?? [];
  const activeGain = receiver ? `${receiver.gain_db.toFixed(1)} dB` : "– dB";
  const gainDb = wantedDb ?? receiver?.gain_db;
  return (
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
  );
}

export function ReceptionStatus({ receiver }: { receiver: ReceiverState }) {
  return (
    <div className="flex gap-4 text-muted-foreground">
      <span>{SOURCE_LABELS[receiver.source.kind] ?? receiver.source.kind}</span>
      <span className="tabular-nums">
        Échantillons perdus : {COUNT.format(receiver.lost_samples)}
      </span>
    </div>
  );
}

/** Why there is no signal. The message of a receiver that does not work is shown as it is. */
export function SourceProblem({ error }: { error: SourceError }) {
  if (error.code !== "absent") return <p>{error.message}</p>;
  return (
    <>
      <p>SDR not found</p>
      <p className="text-base text-muted-foreground">
        Vérifie que la clé est branchée au Raspberry Pi.
      </p>
    </>
  );
}
