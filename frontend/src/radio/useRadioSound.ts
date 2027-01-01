import { useEffect, useRef, useState } from "react";
import type { RadioState } from "@/signal/messages";
import { loadSettings, type SoundSettings, saveSettings } from "./settings";
import { RadioSound } from "./sound";

/**
 * The sound of this page. `radio` is null when the radio does not show, or cannot be reached.
 * `failed` tells that the receiver does not work.
 */
export function useRadioSound(radio: RadioState | null, failed: boolean) {
  // Read once: another page may change what the browser keeps.
  const [settings, setSettings] = useState(loadSettings);
  const [blocked, setBlocked] = useState(false);
  const [sound] = useState(() => new RadioSound(settings, setBlocked));
  const stationHz = radio?.station_frequency_hz;
  const open = radio !== null;

  useEffect(() => sound.apply(settings), [sound, settings]);

  useEffect(() => {
    if (!open) return;
    sound.open(window.location.host);
    return () => sound.close();
  }, [sound, open]);

  const played = useRef(stationHz);
  useEffect(() => {
    if (failed || stationHz !== played.current) sound.silence();
    played.current = stationHz;
  }, [sound, stationHz, failed]);

  return {
    settings,
    change: (changed: Partial<SoundSettings>) => {
      const next = { ...settings, ...changed };
      setSettings(next);
      saveSettings(next);
    },
    blocked,
    /** To call from a click, which allows the sound. */
    unlock: () => sound.unlock(),
    listen: () => sound.listen(),
  };
}

export type PageSound = ReturnType<typeof useRadioSound>;
