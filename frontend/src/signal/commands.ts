// Receiver commands. Format: _bmad-output/arch-sdr-lab/contrat-interface.md

const ANSWER_LIMIT_MS = 2000;

export interface ReceiverCommand {
  center_frequency_hz?: number;
  gain_db?: number;
}

export type Answer = { accepted: true } | { accepted: false; code?: string; message?: string };

/** Ask for new settings. An accepted command shows in the state, once the source follows. */
export async function sendCommand(command: ReceiverCommand): Promise<Answer> {
  try {
    const response = await fetch("/api/receiver", {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(command),
      signal: AbortSignal.timeout(ANSWER_LIMIT_MS),
    });
    return response.ok ? { accepted: true } : { accepted: false, ...(await response.json()) };
  } catch {
    return { accepted: false }; // the state of the link already tells the reason
  }
}

const NUMBER = /^[+-]?(\d+([.,]\d*)?|[.,]\d+)$/;

/** Return the frequency typed in MHz as whole Hz, or null when it is not a number. */
export function parseMhz(text: string): number | null {
  const typed = text.trim();
  if (!NUMBER.test(typed)) return null;
  const hz = Math.round(Number(typed.replace(",", ".")) * 1e6);
  // Beyond the safe integers, JSON would no longer carry a whole number.
  return Math.max(-Number.MAX_SAFE_INTEGER, Math.min(Number.MAX_SAFE_INTEGER, hz));
}
