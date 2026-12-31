// Sound of the radio, from the backend to the loudspeakers (AD-18, AD-19).
// Format: _bmad-output/arch-sdr-lab/contrat-interface.md

const HEADER_BYTES = 8;
const FORMAT_VERSION = 1;
const SOUND = 2;
const SAMPLE_RATE_HZ = 48_000;

const LEAD_S = 0.3;
const MIN_LEAD_S = 0.1;
const MAX_LEAD_S = 0.6;
const FADE_S = 0.005; // time constant: a sudden change of level clicks

const RETRY_INTERVAL_MS = 1000;
const ATTEMPT_LIMIT_MS = 2000;
/** A context that may play starts well within this time. */
const START_LIMIT_MS = 500;

export interface SoundPacket {
  number: number;
  left: Float32Array<ArrayBuffer>;
  right: Float32Array<ArrayBuffer>;
}

/** Return the sound in `message`, or null for a message of another kind. */
export function decodeSound(message: ArrayBuffer): SoundPacket | null {
  if (message.byteLength < HEADER_BYTES) return null;
  const view = new DataView(message);
  if (view.getUint8(0) !== FORMAT_VERSION || view.getUint8(1) !== SOUND) return null;
  const count = view.getUint16(2, true);
  if (message.byteLength !== HEADER_BYTES + 4 * count) return null;
  const left = new Float32Array(count);
  const right = new Float32Array(count);
  for (let i = 0; i < count; i++) {
    left[i] = view.getInt16(HEADER_BYTES + 4 * i, true) / 32768;
    right[i] = view.getInt16(HEADER_BYTES + 4 * i + 2, true) / 32768;
  }
  return { number: view.getUint32(4, true), left, right };
}

/** Choose when each packet plays, so that the sound neither stops nor falls behind. */
export class Schedule {
  private next = 0;
  private skipping = false;

  /** Return the start of a packet that arrives at `now`, or null to drop it. */
  place(now: number, duration: number): number | null {
    const lead = this.next - now;
    if (lead > MAX_LEAD_S) this.skipping = true;
    if (this.skipping && lead > LEAD_S) return null; // what is already placed goes on meanwhile
    this.skipping = false;
    const start = lead < MIN_LEAD_S ? now + LEAD_S : this.next;
    this.next = start + duration;
    return start;
  }

  reset(): void {
    this.next = 0;
    this.skipping = false;
  }
}

/** The ear hears ratios: a plain proportion would act mostly near 0. */
const levelOf = (volume: number) => (volume / 100) ** 2;

/** Plays the radio of the backend in this page. */
export class RadioSound {
  private context: AudioContext | null = null;
  private output: GainNode | null = null;
  private level = 0;
  private readonly schedule = new Schedule();
  private readonly placed = new Set<AudioBufferSourceNode>();
  private stopLink: (() => void) | null = null;
  private startLimit: ReturnType<typeof setTimeout> | undefined;
  private readonly onBlocked: (blocked: boolean) => void;

  constructor(onBlocked: (blocked: boolean) => void) {
    this.onBlocked = onBlocked;
  }

  /** Let the sound out. Browsers may need this to come from a click. */
  unlock(): void {
    if (!this.context) {
      this.context = new AudioContext({ sampleRate: SAMPLE_RATE_HZ });
      this.output = new GainNode(this.context, { gain: this.level });
      this.output.connect(this.context.destination);
      this.context.onstatechange = () => this.watch();
    }
    if (this.context.state !== "running") void this.context.resume().catch(() => {});
    this.watch();
  }

  /** Tell whether the browser blocks the sound, once a normal start had time to end. */
  private watch(): void {
    clearTimeout(this.startLimit);
    if (this.context!.state === "running") this.onBlocked(false);
    else this.startLimit = setTimeout(() => this.onBlocked(true), START_LIMIT_MS);
  }

  /** Ask the backend for its sound, until `close`. */
  open(host: string): void {
    this.close();
    this.unlock();
    this.stopLink = openSoundLink(host, (packet) => this.play(packet));
  }

  close(): void {
    this.stopLink?.();
    this.stopLink = null;
    this.silence();
  }

  /** Forget the sound that is not played yet: it belongs to a signal that is over. */
  silence(): void {
    for (const node of this.placed) node.stop();
    this.placed.clear();
    this.schedule.reset();
  }

  /** `volume` goes from 0 to 100. */
  setVolume(volume: number, muted: boolean): void {
    this.level = muted ? 0 : levelOf(volume);
    if (!this.output) return;
    const { gain, context } = this.output;
    gain.cancelScheduledValues(context.currentTime);
    // It starts from the current level by itself: not every browser tells it in `gain.value`.
    gain.setTargetAtTime(this.level, context.currentTime, FADE_S);
  }

  private play({ left, right }: SoundPacket): void {
    const context = this.context!;
    if (context.state !== "running") return;
    const start = this.schedule.place(context.currentTime, left.length / SAMPLE_RATE_HZ);
    if (start === null) return;
    const buffer = context.createBuffer(2, left.length, SAMPLE_RATE_HZ);
    buffer.copyToChannel(left, 0);
    buffer.copyToChannel(right, 1);
    const node = new AudioBufferSourceNode(context, { buffer });
    node.connect(this.output!);
    node.onended = () => this.placed.delete(node);
    node.start(start);
    this.placed.add(node);
  }
}

/** Keep a sound connection, and confirm each packet. Return a stop function. */
export function openSoundLink(host: string, onPacket: (packet: SoundPacket) => void): () => void {
  let release: () => void;
  let retry: ReturnType<typeof setTimeout>;

  function attempt(): void {
    const socket = new WebSocket(`ws://${host}/ws/audio`);
    socket.binaryType = "arraybuffer";
    const giveUp = () => {
      release();
      retry = setTimeout(attempt, RETRY_INTERVAL_MS);
    };
    const deadline = setTimeout(giveUp, ATTEMPT_LIMIT_MS);
    release = () => {
      clearTimeout(deadline);
      socket.onclose = null;
      socket.onmessage = null;
      socket.close();
    };
    socket.onopen = () => clearTimeout(deadline);
    socket.onclose = giveUp;
    socket.onmessage = ({ data }: MessageEvent<ArrayBuffer>) => {
      const packet = decodeSound(data);
      if (!packet) return;
      socket.send(JSON.stringify({ type: "ack", packet_number: packet.number }));
      onPacket(packet);
    };
  }

  attempt();
  return () => {
    clearTimeout(retry);
    release();
  };
}
