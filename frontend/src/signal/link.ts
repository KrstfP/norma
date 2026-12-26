import {
  decodeLine,
  decodeState,
  encodeAck,
  type ReceiverState,
  type SpectrumLine,
} from "./messages";

export const SILENCE_LIMIT_MS = 3000;
export const ATTEMPT_LIMIT_MS = 2000;
export const RETRY_INTERVAL_MS = 1000;

/** "connecting" only before the first success; afterwards a missing link is "lost". */
export type LinkStatus = "connecting" | "live" | "lost";

export interface LinkListener {
  onStatus(status: LinkStatus): void;
  onState(state: ReceiverState): void;
  onLine(line: SpectrumLine): void;
}

/** Random page identifier. `crypto.randomUUID` is missing here: the Raspberry Pi serves plain HTTP. */
function randomPageId(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

/** Keep a page connected to the backend, whatever happens to the link. Return a stop function. */
export function openLink(host: string, listener: LinkListener): () => void {
  const page = randomPageId();
  let successes = 0;
  let socket: WebSocket;
  let deadline: ReturnType<typeof setTimeout>;
  let retry: ReturnType<typeof setTimeout>;

  function attempt(): void {
    const startedAt = performance.now();
    const current = new WebSocket(`ws://${host}/ws?page=${page}&attempt=${successes}`);
    current.binaryType = "arraybuffer";
    socket = current;
    let live = false;

    const giveUp = () => {
      release(current);
      listener.onStatus(successes > 0 ? "lost" : "connecting");
      retry = setTimeout(attempt, Math.max(0, startedAt + RETRY_INTERVAL_MS - performance.now()));
    };
    const waitAtMost = (delayMs: number) => {
      clearTimeout(deadline);
      deadline = setTimeout(giveUp, delayMs);
    };

    current.onclose = giveUp;
    current.onmessage = ({ data }: MessageEvent<string | ArrayBuffer>) => {
      waitAtMost(SILENCE_LIMIT_MS);
      if (!live) {
        live = true;
        successes += 1;
        listener.onStatus("live");
      }
      if (typeof data === "string") {
        const state = decodeState(data);
        if (state) listener.onState(state);
      } else {
        const line = decodeLine(data);
        if (!line) return;
        current.send(encodeAck(line.lineNumber));
        listener.onLine(line);
      }
    };
    waitAtMost(ATTEMPT_LIMIT_MS);
  }

  /** Forget a socket. Without a close code, the backend does not take it for a closed page. */
  function release(old: WebSocket): void {
    clearTimeout(deadline);
    old.onclose = null;
    old.onmessage = null;
    old.close();
  }

  listener.onStatus("connecting");
  attempt();
  return () => {
    clearTimeout(retry);
    release(socket);
  };
}
