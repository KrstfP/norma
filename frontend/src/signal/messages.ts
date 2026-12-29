// Messages exchanged with the backend.
// Format: _bmad-output/arch-sdr-lab/contrat-interface.md

const HEADER_BYTES = 32;
const FORMAT_VERSION = 1;
const SPECTRUM_LINE = 1;

export interface SpectrumLine {
  lineNumber: number;
  centerFrequencyHz: number;
  sampleRateHz: number;
  /** One byte per point, frequencies ascending: dBFS = -byte / 2. */
  levels: Uint8Array;
}

export interface ReceiverState {
  source: { kind: string; error: string | null };
  center_frequency_hz: number;
  sample_rate_hz: number;
  gain_db: number;
  limits: {
    min_center_frequency_hz: number;
    max_center_frequency_hz: number;
    /** Ascending, with uneven steps on a real receiver. */
    gains_db: number[];
  };
  saturated: boolean;
  /** Total since the backend started. */
  lost_samples: number;
}

/** Return the spectrum line in `message`, or null for a message of another kind. */
export function decodeLine(message: ArrayBuffer): SpectrumLine | null {
  if (message.byteLength < HEADER_BYTES) return null;
  const header = new DataView(message);
  if (header.getUint8(0) !== FORMAT_VERSION || header.getUint8(1) !== SPECTRUM_LINE) return null;
  const points = header.getUint16(2, true);
  if (message.byteLength !== HEADER_BYTES + points) return null;
  return {
    lineNumber: header.getUint32(4, true),
    centerFrequencyHz: header.getFloat64(16, true),
    sampleRateHz: header.getUint32(24, true),
    levels: new Uint8Array(message, HEADER_BYTES, points),
  };
}

/** Return the receiver state in `text`, or null for a message of another kind. */
export function decodeState(text: string): ReceiverState | null {
  const message = JSON.parse(text);
  return message.type === "state" ? message : null;
}

export const encodeAck = (lineNumber: number): string =>
  JSON.stringify({ type: "ack", line_number: lineNumber });
