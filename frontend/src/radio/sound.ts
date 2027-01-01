// Sound of the radio, from the backend to the loudspeakers (AD-18, AD-19).
// Format: _bmad-output/arch-sdr-lab/contrat-interface.md

import type { SoundSettings } from "./settings";

const HEADER_BYTES = 8;
const FORMAT_VERSION = 1;
const SOUND = 2;
const SAMPLE_RATE_HZ = 48_000;

const LEAD_S = 0.3;
const MIN_LEAD_S = 0.1;
const MAX_LEAD_S = 0.6;
const FADE_S = 0.005; // time constant: a sudden change of level clicks

/** Middle of the slope of each tone setting: it is complete about one octave further. */
export const BASS_HZ = 200;
export const TREBLE_HZ = 3_000;
/** About 6 Hz per point: the first bar of the analyser is only 9 Hz wide. */
const SPECTRUM_SIZE = 8192;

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

export interface SoundSpectrum {
  /** In dB, from 0 Hz up. */
  levels: Float32Array;
  /** Between two levels. */
  stepHz: number;
}

/** What the sound goes through, in this order. */
interface Chain {
  mixer: GainNode;
  bass: BiquadFilterNode;
  treble: BiquadFilterNode;
  /** After the tone and before the volume: it still shows a muted sound (AD-19). */
  analyser: AnalyserNode;
  output: GainNode;
}

function buildChain(context: AudioContext): Chain {
  const chain = {
    mixer: new GainNode(context, { channelCountMode: "explicit" }),
    // Always two channels: going from one to two would reset the filters, with a click.
    bass: new BiquadFilterNode(context, {
      type: "lowshelf",
      frequency: BASS_HZ,
      channelCountMode: "explicit",
    }),
    treble: new BiquadFilterNode(context, { type: "highshelf", frequency: TREBLE_HZ }),
    analyser: new AnalyserNode(context, { fftSize: SPECTRUM_SIZE, smoothingTimeConstant: 0 }),
    output: new GainNode(context, { gain: 0 }),
  };
  chain.mixer
    .connect(chain.bass)
    .connect(chain.treble)
    .connect(chain.analyser)
    .connect(chain.output)
    .connect(context.destination);
  return chain;
}

/** Change a level without a click. */
function glide(param: AudioParam, value: number, now: number): void {
  param.cancelScheduledValues(now);
  // It starts from the current level by itself: not every browser tells it in `param.value`.
  param.setTargetAtTime(value, now, FADE_S);
}

/** Plays the radio of the backend in this page. */
export class RadioSound {
  private context: AudioContext | null = null;
  private chain: Chain | null = null;
  private settings: SoundSettings;
  private readonly spectrum = new Float32Array(SPECTRUM_SIZE / 2);
  private readonly schedule = new Schedule();
  private readonly placed = new Set<AudioBufferSourceNode>();
  private stopLink: (() => void) | null = null;
  private startLimit: ReturnType<typeof setTimeout> | undefined;
  private readonly onBlocked: (blocked: boolean) => void;

  constructor(settings: SoundSettings, onBlocked: (blocked: boolean) => void) {
    this.settings = settings;
    this.onBlocked = onBlocked;
  }

  /** Let the sound out. Browsers may need this to come from a click. */
  unlock(): void {
    if (!this.context) {
      this.context = new AudioContext({ sampleRate: SAMPLE_RATE_HZ });
      this.chain = buildChain(this.context);
      this.apply(this.settings);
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

  apply(settings: SoundSettings): void {
    this.settings = settings;
    if (!this.chain) return;
    const { mixer, bass, treble, output } = this.chain;
    const now = this.context!.currentTime;
    mixer.channelCount = settings.mono ? 1 : 2; // one channel is the average of both
    glide(bass.gain, settings.bass, now);
    glide(treble.gain, settings.treble, now);
    glide(output.gain, settings.muted ? 0 : levelOf(settings.volume), now);
  }

  /** Return the sound being played, before the volume, or null while the browser blocks it. */
  listen(): SoundSpectrum | null {
    if (this.context?.state !== "running") return null; // the last sound would stay there
    this.chain!.analyser.getFloatFrequencyData(this.spectrum);
    return { levels: this.spectrum, stepHz: SAMPLE_RATE_HZ / SPECTRUM_SIZE };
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
    node.connect(this.chain!.mixer);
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
