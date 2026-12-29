import { useState } from "react";
import { Input } from "@/components/ui/input";
import { parseMhz } from "@/signal/commands";

interface FrequencyFieldProps {
  /** Frequency to show while nothing is being typed. */
  frequencyHz: number | undefined;
  disabled: boolean;
  onRequest(frequencyHz: number): void;
}

export function FrequencyField({ frequencyHz, disabled, onRequest }: FrequencyFieldProps) {
  const [typed, setTyped] = useState<string | null>(null);
  const shown = frequencyHz === undefined ? "" : (frequencyHz / 1e6).toFixed(3);
  return (
    <form
      onSubmit={(event) => {
        event.preventDefault();
        const requestedHz = typed === null ? null : parseMhz(typed);
        setTyped(null);
        if (requestedHz !== null) onRequest(requestedHz);
      }}
    >
      <label className="flex items-center gap-2">
        Fréquence
        <Input
          className="w-24 tabular-nums"
          inputMode="decimal"
          autoComplete="off"
          disabled={disabled}
          value={disabled ? shown : (typed ?? shown)}
          onChange={(event) => setTyped(event.target.value)}
          // A frequency that was never sent must not look active.
          onBlur={() => setTyped(null)}
        />
        <span aria-hidden>MHz</span>
      </label>
    </form>
  );
}
