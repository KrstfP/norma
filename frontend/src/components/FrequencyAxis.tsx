import { frequencyTicks } from "@/signal/axis";

interface FrequencyAxisProps {
  centerFrequencyHz: number;
  sampleRateHz: number;
}

/** Axis in MHz, shared by the curve above and the spectrogram below. */
export function FrequencyAxis({ centerFrequencyHz, sampleRateHz }: FrequencyAxisProps) {
  return frequencyTicks(centerFrequencyHz, sampleRateHz).map(({ label, place }) => (
    <span
      key={label}
      className="absolute top-1 -translate-x-1/2"
      style={{ left: `${100 * place}%` }}
    >
      {label}
    </span>
  ));
}
