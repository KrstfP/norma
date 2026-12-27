import { frequencyTicks } from "@/signal/axis";
import type { ReceiverState } from "@/signal/messages";

/** Axis in MHz, shared by the curve above and the spectrogram below. */
export function FrequencyAxis({ receiver }: { receiver: ReceiverState | null }) {
  const ticks = receiver
    ? frequencyTicks(receiver.center_frequency_hz, receiver.sample_rate_hz)
    : [];
  return (
    <div className="relative h-6 shrink-0 text-xs tabular-nums text-muted-foreground">
      {ticks.map(({ label, place }) => (
        <span
          key={label}
          className="absolute top-1 -translate-x-1/2"
          style={{ left: `${100 * place}%` }}
        >
          {label}
        </span>
      ))}
      <span className="absolute top-1 right-1">MHz</span>
    </div>
  );
}
