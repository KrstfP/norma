import { useEffect, useRef, useState } from "react";
import type { RadioState } from "@/signal/messages";
import { RadioSound } from "./sound";

const FIRST_VOLUME = 60;

/**
 * The sound of this page. `radio` is null when the radio does not show, or cannot be reached.
 * `failed` tells that the receiver does not work.
 */
export function useRadioSound(radio: RadioState | null, failed: boolean) {
  const [volume, setVolume] = useState(FIRST_VOLUME);
  const [muted, setMuted] = useState(false);
  const [blocked, setBlocked] = useState(false);
  const [sound] = useState(() => new RadioSound(setBlocked));
  const stationHz = radio?.station_frequency_hz;
  const open = radio !== null;

  useEffect(() => sound.setVolume(volume, muted), [sound, volume, muted]);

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
    volume,
    setVolume,
    muted,
    setMuted,
    blocked,
    /** To call from a click, which allows the sound. */
    unlock: () => sound.unlock(),
  };
}

export type SoundSettings = ReturnType<typeof useRadioSound>;
