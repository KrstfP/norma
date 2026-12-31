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

export interface SourceError {
  /** "absent" without any receiver, "failed" when it does not work. */
  code: "absent" | "failed";
  message: string;
}

export type Mode = "spectrum" | "fm_radio";

export interface RadioState {
  station_frequency_hz: number;
  stereo_pilot: boolean;
  /** What the station sends about itself. Null until it is received whole. */
  rds: { name: string | null; text: string | null };
}

interface CommonState {
  source: { kind: string; error: SourceError | null };
  /** Changes when the source fails: the lines received before are those of a signal that is over. */
  reception: number;
  saturated: boolean;
  /** Total since the backend started. */
  lost_samples: number;
  /** The same for every page (AD-16). */
  mode: Mode;
  /** Null in spectrum mode. */
  radio: RadioState | null;
}

/** State of a backend that has not received any signal yet. */
export interface SilentState extends CommonState {
  center_frequency_hz: null;
  sample_rate_hz: null;
  gain_db: null;
  limits: null;
}

export interface ReceiverState extends CommonState {
  center_frequency_hz: number;
  sample_rate_hz: number;
  gain_db: number;
  limits: {
    min_center_frequency_hz: number;
    max_center_frequency_hz: number;
    /** Ascending, with uneven steps on a real receiver. */
    gains_db: number[];
  };
}

export type BackendState = SilentState | ReceiverState;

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

/** Return the state in `text`, or null for a message of another kind. */
export function decodeState(text: string): BackendState | null {
  const message = JSON.parse(text);
  return message.type === "state" ? message : null;
}

export const encodeAck = (lineNumber: number): string =>
  JSON.stringify({ type: "ack", line_number: lineNumber });
