// Commands of the backend. Format: _bmad-output/arch-sdr-lab/contrat-interface.md

import type { Mode } from "./messages";

const ANSWER_LIMIT_MS = 2000;

export interface ReceiverCommand {
  center_frequency_hz?: number;
  gain_db?: number;
}

export type Answer = { accepted: true } | { accepted: false; code?: string; message?: string };

/** Ask for new settings. An accepted command shows in the state, once the source follows. */
export const sendCommand = (command: ReceiverCommand) => send("PATCH", "/api/receiver", command);

export const changeMode = (mode: Mode) => send("PUT", "/api/mode", { mode });

export const chooseStation = (frequencyHz: number) =>
  send("PUT", "/api/radio/station", { frequency_hz: frequencyHz });

async function send(method: string, address: string, command: object): Promise<Answer> {
  try {
    const response = await fetch(address, {
      method,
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

const STATION_STEP_HZ = 100_000;

/** Return the nearest frequency where an FM station can be. */
export const roundStation = (frequencyHz: number): number =>
  Math.round(frequencyHz / STATION_STEP_HZ) * STATION_STEP_HZ;
