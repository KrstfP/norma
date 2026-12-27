import { useEffect, useRef, useState } from "react";

const FOLLOW_LIMIT_MS = 1000;
// Each new setting drops the spectrum line in progress: a faster flow would freeze the display.
const COMMAND_INTERVAL_MS = 200;

/**
 * One receiver setting that the user changes and the backend decides (AD-6).
 *
 * `wanted` is the last value asked for, until the receiver follows or refuses it. While a command
 * is on its way, and shortly after, only the latest value waits: a moving slider never builds a
 * queue.
 */
export function useSetting(active: number | undefined, send: (value: number) => Promise<boolean>) {
  const [wanted, setWanted] = useState<number | null>(null);
  const waiting = useRef<number | null>(null);
  const sending = useRef(false);

  if (wanted !== null && wanted === active) setWanted(null);

  // An accepted value may never show, when another page changes it at once.
  useEffect(() => {
    if (wanted === null) return;
    const timer = setTimeout(() => setWanted(null), FOLLOW_LIMIT_MS);
    return () => clearTimeout(timer);
  }, [wanted]);

  async function request(value: number): Promise<void> {
    setWanted(value);
    waiting.current = value;
    if (sending.current) return;
    sending.current = true;
    while (waiting.current !== null) {
      const next: number = waiting.current;
      waiting.current = null;
      const pause = new Promise((resolve) => setTimeout(resolve, COMMAND_INTERVAL_MS));
      const accepted = await send(next);
      if (!accepted && waiting.current === null) setWanted(null);
      await pause;
    }
    sending.current = false;
  }

  return { wanted, request };
}
