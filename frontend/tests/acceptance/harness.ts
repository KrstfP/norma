// Black-box tools for the browser acceptance tests.
// Everything here follows _bmad-output/arch-sdr-lab/contrat-interface.md, never the product code.

import { expect, type Locator, type Page, test, type WebSocketRoute } from "@playwright/test";
import { type ChildProcess, spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { createServer, type Server, type Socket, connect } from "node:net";
import path from "node:path";

export const POINTS = 2048;
export const LOST_MESSAGE = "Connexion au Raspberry Pi perdue. Nouvelle tentative…";

export const curve = (page: Page) => page.getByLabel("Courbe de spectre");
export const spectrogram = (page: Page) => page.getByLabel("Spectrogramme");

const repositoryPath = (...parts: string[]) =>
  path.resolve(test.info().project.testDir, "../../..", ...parts);

// ---- Interface alone, with a mocked backend ----

// A plain-HTTP name, like the Raspberry Pi on the local network: the browser does not treat it
// as a secure context, unlike localhost.
export const PLAIN_HOST = "sdrlab.test";
const SCREEN_ORIGIN = `http://${PLAIN_HOST}`;

/** Open the built interface without any backend. */
export async function openInterface(page: Page): Promise<void> {
  const dist = repositoryPath("frontend/dist");
  await page.route(`${SCREEN_ORIGIN}/**`, async (route) => {
    const { pathname } = new URL(route.request().url());
    const file = path.join(dist, pathname === "/" ? "index.html" : pathname);
    if (existsSync(file)) await route.fulfill({ path: file });
    else await route.fulfill({ status: 404 });
  });
  await page.goto(SCREEN_ORIGIN);
}

export interface ReceiverState {
  centerFrequencyHz: number;
  gainDb: number;
  saturated?: boolean;
  lostSamples?: number;
  /** Station of the radio: the mode is then `fm_radio`. */
  stationHz?: number;
  /** Whether this station broadcasts in stereo. */
  stereo?: boolean;
  /** Why the SDR does not work. */
  error?: { code: "absent" | "failed"; message: string } | null;
}

// Uneven steps, like a real receiver: the interface must read them, not assume them (AD-3).
export const GAINS_DB = [0, 9, 19.7, 28, 33.8, 49.6];

/** Body of a receiver command. */
export interface Command {
  center_frequency_hz?: number;
  gain_db?: number;
}

/** Frequency in Hz and amplitude, where 1 is full scale. */
export type Tone = [hz: number, amplitude: number];

const SOUND_RATE_HZ = 48_000;
const PACKET_FRAMES = 2_400; // 50 ms

/** A backend that sends its state every second, and only the lines a test chooses.
 *
 * It accepts every command, but a test decides when the state changes. */
export class MockBackend {
  readonly commands: Command[] = [];
  /** Message of the refusal given to the next commands, or null to accept them. */
  refusal: string | null = null;
  /** Stations asked for, oldest first. */
  readonly stations: number[] = [];
  private lineNumber = 0;
  private socket?: WebSocketRoute;
  private soundSocket?: WebSocketRoute;
  private tones: Tone[][] | null = null;
  private packetNumber = 0;

  private constructor(private readonly state: ReceiverState) {}

  static async start(
    page: Page,
    state: ReceiverState = { centerFrequencyHz: 100_000_000, gainDb: 28 },
  ): Promise<MockBackend> {
    const backend = new MockBackend(state);
    await page.routeWebSocket(/\/ws\?/, (socket) => {
      backend.socket = socket;
      backend.sendState();
    });
    // Silent until `play`.
    await page.routeWebSocket(/\/ws\/audio$/, (socket) => {
      backend.soundSocket = socket;
    });
    const heartbeat = setInterval(() => backend.sendState(), 1000);
    const started = Date.now();
    const sound = setInterval(() => {
      // By the clock: a late timer sends what it owes, and the sound never drifts.
      while (backend.packetNumber < (Date.now() - started) / 50) backend.sendSound();
    }, 25);
    page.once("close", () => {
      clearInterval(heartbeat);
      clearInterval(sound);
    });
    await openInterface(page);
    // Playwright asks the latest route first: this one must come after those of the page.
    await page.route("**/api/receiver", async (route) => {
      expect(route.request().method()).toBe("PATCH");
      const command: Command = route.request().postDataJSON();
      backend.commands.push(command);
      await (backend.refusal
        ? route.fulfill({
            status: 422,
            json: { code: "frequency_out_of_range", message: backend.refusal },
          })
        : route.fulfill({
            json: {
              center_frequency_hz: backend.state.centerFrequencyHz,
              gain_db: backend.state.gainDb,
              ...command,
            },
          }));
    });
    await page.route("**/api/radio/station", async (route) => {
      expect(route.request().method()).toBe("PUT");
      const command: { frequency_hz: number } = route.request().postDataJSON();
      backend.stations.push(command.frequency_hz);
      await (backend.refusal
        ? route.fulfill({
            status: 422,
            json: { code: "frequency_out_of_range", message: backend.refusal },
          })
        : route.fulfill({ json: command }));
    });
    await expect.poll(() => backend.socket !== undefined, "the page opens /ws").toBe(true);
    return backend;
  }

  /** Change the active settings, as the real backend does once the source follows. */
  setState(change: Partial<ReceiverState>): void {
    Object.assign(this.state, change);
    this.sendState();
  }

  /** Send these tones from now on, or no sound at all for null. */
  play(left: Tone[] | null, right = left): void {
    this.tones = left && [left, right!];
  }

  private sendSound(): void {
    const number = this.packetNumber++;
    if (!this.tones) return;
    const packet = Buffer.alloc(8 + 4 * PACKET_FRAMES);
    packet.writeUInt8(1, 0);
    packet.writeUInt8(2, 1);
    packet.writeUInt16LE(PACKET_FRAMES, 2);
    packet.writeUInt32LE(number, 4);
    this.tones.forEach((tones, side) => {
      for (let i = 0; i < PACKET_FRAMES; i++) {
        const seconds = (number * PACKET_FRAMES + i) / SOUND_RATE_HZ;
        const value = tones.reduce((sum, [hz, a]) => sum + a * Math.sin(2 * Math.PI * hz * seconds), 0);
        packet.writeInt16LE(Math.round(32767 * value), 8 + 4 * i + 2 * side);
      }
    });
    this.soundSocket?.send(packet);
  }

  /** Drop the connection. The page then tries to connect again. */
  async cutLink(page: Page): Promise<void> {
    await page.routeWebSocket(/\/ws\?/, (socket) => socket.close());
    await this.socket!.close();
  }

  private sendState(): void {
    const { stationHz, error = null } = this.state;
    this.socket?.send(
      JSON.stringify({
        type: "state",
        source: { kind: "simulated", error },
        center_frequency_hz: this.state.centerFrequencyHz,
        sample_rate_hz: 2_400_000,
        gain_db: this.state.gainDb,
        limits: {
          min_center_frequency_hz: 24_000_000,
          max_center_frequency_hz: 1_766_000_000,
          gains_db: GAINS_DB,
        },
        saturated: this.state.saturated ?? false,
        lost_samples: this.state.lostSamples ?? 0,
        mode: stationHz ? "fm_radio" : "spectrum",
        radio: stationHz
          ? {
              station_frequency_hz: stationHz,
              stereo_pilot: this.state.stereo ?? false,
              rds: { name: null, text: null },
            }
          : null,
      }),
    );
  }

  /** Send one line whose level in dBFS at each point is given by `levelAt`. */
  sendLine(levelAt: (point: number) => number): void {
    const line = Buffer.alloc(32 + POINTS);
    line.writeUInt8(1, 0);
    line.writeUInt8(1, 1);
    line.writeUInt16LE(POINTS, 2);
    line.writeUInt32LE(this.lineNumber++, 4);
    line.writeDoubleLE(Date.now(), 8);
    line.writeDoubleLE(this.state.centerFrequencyHz, 16);
    line.writeUInt32LE(2_400_000, 24);
    line.writeFloatLE(this.state.gainDb, 28);
    for (let point = 0; point < POINTS; point++) line.writeUInt8(-2 * levelAt(point), 32 + point);
    this.socket!.send(line);
  }
}

// ---- What the screen shows ----

export type Color = [number, number, number];

export interface Bitmap {
  width: number;
  height: number;
  at(x: number, y: number): Color;
}

/** Read the pixels of a canvas, or only its first `rows` rows. */
export async function readCanvas(canvas: Locator, rows?: number): Promise<Bitmap> {
  const { width, height, pixels } = await canvas.evaluate((element, rows) => {
    const source = element as HTMLCanvasElement;
    const height = Math.min(rows ?? source.height, source.height);
    const copy = new OffscreenCanvas(source.width, source.height).getContext("2d")!;
    copy.drawImage(source, 0, 0);
    const { data } = copy.getImageData(0, 0, source.width, height);
    let bytes = "";
    for (let i = 0; i < data.length; i += 8192)
      bytes += String.fromCharCode(...data.subarray(i, i + 8192));
    return { width: source.width, height, pixels: btoa(bytes) };
  }, rows);
  const data = Buffer.from(pixels, "base64");
  return {
    width,
    height,
    at: (x, y) => {
      const i = 4 * (y * width + x);
      return [data[i], data[i + 1], data[i + 2]];
    },
  };
}

/** Read what the user sees at the place of an element, in CSS pixels. */
export async function readScreen(page: Page, element: Locator): Promise<Bitmap> {
  const clip = (await element.boundingBox())!;
  const png = (await page.screenshot({ clip, scale: "css" })).toString("base64");
  const { width, height, pixels } = await page.evaluate(async (png) => {
    const bytes = Uint8Array.from(atob(png), (c) => c.charCodeAt(0));
    const image = await createImageBitmap(new Blob([bytes], { type: "image/png" }));
    const context = new OffscreenCanvas(image.width, image.height).getContext("2d")!;
    context.drawImage(image, 0, 0);
    const { data } = context.getImageData(0, 0, image.width, image.height);
    let text = "";
    for (let i = 0; i < data.length; i += 8192)
      text += String.fromCharCode(...data.subarray(i, i + 8192));
    return { width: image.width, height: image.height, pixels: btoa(text) };
  }, png);
  const data = Buffer.from(pixels, "base64");
  return {
    width,
    height,
    at: (x, y) => {
      const i = 4 * (y * width + x);
      return [data[i], data[i + 1], data[i + 2]];
    },
  };
}

/** Share of the rows of an element, from 0 to 1, that the user sees white at one CSS pixel column. */
export async function whiteShare(page: Page, element: Locator, column: number): Promise<number> {
  const seen = await readScreen(page, element);
  const rows = Array.from({ length: seen.height }, (_, y) => seen.at(column, y));
  return rows.filter((color) => colorDistance(color, [255, 255, 255]) <= 2).length / rows.length;
}

/** Largest difference between two colours on one channel, from 0 to 255. */
export const colorDistance = (a: Color, b: Color): number =>
  Math.max(...a.map((value, channel) => Math.abs(value - b[channel])));

export const brightness = (color: Color): number => color[0] + color[1] + color[2];

export interface VisibleText {
  text: string;
  left: number;
  right: number;
  top: number;
  bottom: number;
}

/** Return every piece of text drawn by the page, with its place on the screen. */
export function visibleTexts(page: Page): Promise<VisibleText[]> {
  return page.evaluate(() => {
    const found = [];
    const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const text = walker.currentNode.textContent!.trim();
      const visible = walker.currentNode.parentElement!.checkVisibility({
        opacityProperty: true,
        visibilityProperty: true,
      });
      if (!text || !visible) continue;
      const range = document.createRange();
      range.selectNodeContents(walker.currentNode);
      const { left, right, top, bottom, width } = range.getBoundingClientRect();
      if (width > 0) found.push({ text, left, right, top, bottom });
    }
    return found;
  });
}

// ---- Whole application ----

export async function freePort(): Promise<number> {
  const server = createServer();
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address() as { port: number };
  await new Promise((resolve) => server.close(resolve));
  return port;
}

/** Where the samples come from: see the scripts of the same name in backend/tests/acceptance. */
export type TestServer = "serve_with_test_source.py" | "serve_with_test_dongle.py" | "serve_with_test_station.py";

/** The real backend, serving the built interface.
 *
 * It uses its simulated source, or the test source or driver of a `testServer`. */
export class Backend {
  private process?: ChildProcess;
  private errors = "";
  private output = "";

  constructor(
    readonly port: number,
    private readonly browserPort = port,
    private readonly testServer?: TestServer,
    /** Command that the simulated driver runs before the application starts. */
    private readonly firstCommand?: string,
    private readonly sampleRateHz?: number,
  ) {}

  /** Start, and return once the page can be reached. */
  async start(): Promise<void> {
    const python = repositoryPath("backend/.venv/bin/python");
    const target = this.testServer
      ? [repositoryPath("backend/tests/acceptance", this.testServer)]
      : ["-m", "sdrlab"];
    const child = spawn(python, target, {
      cwd: repositoryPath(),
      env: {
        ...process.env,
        SDRLAB_BIND_ADDRESS: "0.0.0.0",
        SDRLAB_PORT: String(this.port),
        SDRLAB_ALLOWED_HOSTS: [this.port, this.browserPort]
          .flatMap((p) => [`localhost:${p}`, `${PLAIN_HOST}:${p}`])
          .join(","),
        SDRLAB_STATIC_DIR: repositoryPath("frontend/dist"),
        ...(this.firstCommand && { TEST_DONGLE_COMMAND: this.firstCommand }),
        ...(this.sampleRateHz && { SDRLAB_SAMPLE_RATE_HZ: String(this.sampleRateHz) }),
      },
      stdio: ["pipe", "pipe", "pipe"],
    });
    this.process = child;
    child.on("error", (error) => (this.errors += error.message));
    child.stdout!.on("data", (chunk) => (this.output += chunk));
    child.stderr!.on("data", (chunk) => (this.errors += chunk));
    const deadline = Date.now() + 15_000;
    let ready = false;
    while (!ready && Date.now() < deadline && child.exitCode === null && child.pid) {
      ready = await fetch(`http://localhost:${this.port}/`).then((r) => r.ok, () => false);
      if (!ready) await new Promise((resolve) => setTimeout(resolve, 50));
    }
    expect(ready, `SDR Lab did not start: ${this.errors.slice(-2000)}`).toBe(true);
  }

  /** Whether the process of the last `start` still runs. */
  get running(): boolean {
    return this.process?.exitCode === null && this.process.signalCode === null;
  }

  /** Send one command to the test source or to the simulated driver. */
  command(text: string): void {
    this.process!.stdin!.write(`${text}\n`);
  }

  /** Settings that the simulated driver has made active, oldest first. */
  dongleSettings(): { set: string; value: number }[] {
    const complete = this.errors.slice(0, this.errors.lastIndexOf("\n") + 1);
    return complete
      .split("\n")
      .filter((line) => line.startsWith("dongle "))
      .map((line) => JSON.parse(line.slice("dongle ".length)))
      .filter((report) => "set" in report);
  }

  /** Names of the events written so far to the standard output, oldest first. */
  journalEvents(): string[] {
    const complete = this.output.slice(0, this.output.lastIndexOf("\n") + 1);
    return complete
      .split("\n")
      .filter((line) => line.startsWith("{"))
      .map((line) => JSON.parse(line).event);
  }

  /** Stop as `docker stop` does: SIGTERM, then SIGKILL after 10 s. */
  async stop(): Promise<void> {
    const child = this.process;
    if (!child?.pid || child.exitCode !== null || child.signalCode !== null) return;
    const exited = new Promise((resolve) => child.once("exit", resolve));
    child.kill("SIGTERM");
    const timer = setTimeout(() => child.kill("SIGKILL"), 10_000);
    await exited;
    clearTimeout(timer);
  }
}

/** A TCP relay that can stop forwarding without closing anything, like a Wi-Fi link that drops. */
export class Relay {
  private readonly sockets = new Set<Socket>();
  private readonly server: Server;
  private frozen = false;

  constructor(
    readonly port: number,
    targetPort: number,
  ) {
    this.server = createServer((client) => {
      const target = connect(targetPort, "127.0.0.1");
      for (const [from, to] of [
        [client, target],
        [target, client],
      ]) {
        this.sockets.add(from);
        if (this.frozen) from.pause();
        from.on("data", (chunk) => to.write(chunk));
        from.on("error", () => to.destroy());
        // While frozen, the other side cannot learn that this one has closed.
        from.on("close", () => {
          this.sockets.delete(from);
          if (!this.frozen) to.destroy();
        });
      }
    });
  }

  async start(): Promise<void> {
    await new Promise<void>((resolve) => this.server.listen(this.port, "127.0.0.1", resolve));
  }

  freeze(): void {
    this.frozen = true;
    for (const socket of this.sockets) socket.pause();
  }

  thaw(): void {
    this.frozen = false;
    for (const socket of this.sockets) socket.resume();
  }

  stop(): void {
    for (const socket of this.sockets) socket.destroy();
    this.server.close();
  }
}
