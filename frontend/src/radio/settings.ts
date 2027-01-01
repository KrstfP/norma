// What the user chooses for the sound of this page, kept in the browser (AD-19).
// Format: _bmad-output/arch-sdr-lab/contrat-interface.md

export interface SoundSettings {
  /** From 0 to 100. */
  volume: number;
  /** In dB, up to TONE_LIMIT_DB each way. */
  bass: number;
  treble: number;
  muted: boolean;
  mono: boolean;
}

export const TONE_LIMIT_DB = 10;

const START: SoundSettings = { volume: 60, bass: 0, treble: 0, muted: false, mono: false };
const STORAGE_KEY = "sdrlab.sound";

/** Return the settings in `text`. Each one that is missing or wrong takes its first value. */
export function parseSettings(text: string | null): SoundSettings {
  let stored: Partial<Record<keyof SoundSettings, unknown>>;
  try {
    stored = JSON.parse(text ?? "{}") ?? {};
  } catch {
    return START;
  }
  const level = (name: "volume" | "bass" | "treble", min: number, max: number) => {
    const value = stored[name];
    return Number.isInteger(value) && (value as number) >= min && (value as number) <= max
      ? (value as number)
      : START[name];
  };
  const choice = (name: "muted" | "mono") => {
    const value = stored[name];
    return typeof value === "boolean" ? value : START[name];
  };
  return {
    volume: level("volume", 0, 100),
    bass: level("bass", -TONE_LIMIT_DB, TONE_LIMIT_DB),
    treble: level("treble", -TONE_LIMIT_DB, TONE_LIMIT_DB),
    muted: choice("muted"),
    mono: choice("mono"),
  };
}

/** Return the last settings chosen in this browser. */
export function loadSettings(): SoundSettings {
  try {
    return parseSettings(localStorage.getItem(STORAGE_KEY));
  } catch {
    return START; // the browser may refuse any storage
  }
}

export function saveSettings(settings: SoundSettings): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(settings));
  } catch {
    // The settings still apply until the page is closed.
  }
}
