// Epic 8, story 2: the Radio tab, from the station made for the tests up to the loudspeakers.
//
// The station plays 1 kHz on the left and 3 kHz on the right. The page is served under a plain-HTTP
// name, like on the Raspberry Pi: what the browser keeps for secure contexts is missing (AD-18).

import { type BrowserContext, expect, type Page, test, type WebSocket } from "@playwright/test";
import { Backend, freePort, LOST_MESSAGE, PLAIN_HOST, Relay } from "./harness";

test.use({
  actionTimeout: 5_000, // a missing control fails now, not at the end of the test
  launchOptions: {
    args: [`--host-resolver-rules=MAP ${PLAIN_HOST} 127.0.0.1`],
  },
});

const STATION = "serve_with_test_station.py";
const DONGLE = "serve_with_test_dongle.py";
const SETTING_LIMIT = { timeout: 3_000 };
const FAILURE_LIMIT = { timeout: 6_000 };
const RETURN_LIMIT = { timeout: 12_000 };
const OUT_OF_BAND = "Une station FM va de 87,5 à 108 MHz.";
const SATURATION = "Saturation : baisse le gain. Certains signaux affichés peuvent être faux.";
const LISTEN = "▶ Écouter";
// Awkward on purpose: the page must show it as it is.
const DRIVER_MESSAGE = '<LIBUSB_ERROR_PIPE (-9)>: "Pipe error" é & 100 %';
const SILENCE_DBFS = -80;
const MIN_SEPARATION_DB = 20;

const tab = (page: Page, name: string) => page.getByRole("tab", { name, exact: true });
const frequency = (page: Page, mhz: string) =>
  page.getByRole("img", { name: `${mhz} MHz`, exact: true });
const stationField = (page: Page) =>
  page.getByRole("textbox", { name: "Fréquence de la station en MHz", exact: true });
const volume = (page: Page) => page.getByRole("slider", { name: "Volume", exact: true });
const gain = (page: Page) => page.getByRole("slider", { name: /gain/i });
const mute = (page: Page) => page.getByRole("button", { name: "Muet", exact: true });
const lamp = (page: Page, name: "STEREO" | "MUET") =>
  page.getByRole("img", { name, exact: true });
const shown = (page: Page, text: string) => page.getByText(text, { exact: true });

/** Value of a slider, made of an input or of any element with its ARIA attributes. */
const valueOf = (page: Page) =>
  volume(page).evaluate((e) => Number(e.getAttribute("aria-valuenow") ?? (e as HTMLInputElement).value));

/** Listen to what the page sends to the loudspeakers, whatever comes before. */
async function tapLoudspeakers(context: BrowserContext): Promise<void> {
  await context.addInitScript(() => {
    const taps = new Map<BaseAudioContext, AnalyserNode[]>();
    const connect = AudioNode.prototype.connect as (...args: unknown[]) => unknown;
    function patched(this: AudioNode, target: unknown, ...rest: unknown[]) {
      if (target instanceof AudioDestinationNode) {
        const audio = target.context;
        if (!taps.has(audio)) {
          const both = new GainNode(audio, { channelCount: 2, channelCountMode: "explicit" });
          const split = new ChannelSplitterNode(audio, { numberOfOutputs: 2 });
          connect.call(both, split);
          const ears = [0, 1].map((side) => {
            const ear = new AnalyserNode(audio, { fftSize: 32768 });
            connect.call(split, ear, side);
            return ear;
          });
          taps.set(audio, ears);
          Object.assign(ears, { both });
        }
        connect.call(this, (taps.get(audio) as unknown as { both: GainNode }).both);
      }
      return connect.call(this, target, ...rest);
    }
    AudioNode.prototype.connect = patched as typeof AudioNode.prototype.connect;
    Object.assign(window, { taps });
  });
}

/** Block the sound until a real click or key, as a browser does on a page that nobody touched.
 *
 * Chromium cannot show its own rule here: Playwright reads a page with a simulated gesture. */
async function blockSound(page: Page): Promise<void> {
  await page.addInitScript(() => {
    let touched = false;
    for (const event of ["pointerdown", "keydown"])
      addEventListener(event, () => (touched = true), { capture: true });
    window.AudioContext = class extends AudioContext {
      constructor(options?: AudioContextOptions) {
        super(options);
        if (!touched) void super.suspend();
      }
      resume(): Promise<void> {
        return touched ? super.resume() : new Promise(() => {}); // it waits, without any error
      }
    };
  });
}

interface Sound {
  contexts: number;
  /** Levels in dBFS, on the left then on the right, over the last 0.5 s. */
  total: number[];
  left: number[]; // 1 kHz
  right: number[]; // 3 kHz
}

const hear = (page: Page): Promise<Sound> =>
  page.evaluate(() => {
    const { taps } = window as unknown as { taps: Map<BaseAudioContext, AnalyserNode[]> };
    const db = (amplitude: number) => 20 * Math.log10(Math.max(amplitude, 1e-6));
    const running = [...taps].filter(([audio]) => audio.state === "running");
    const silence = [db(0), db(0)];
    if (!running.length) return { contexts: taps.size, total: silence, left: silence, right: silence };
    const [audio, ears] = running[0];
    const count = Math.floor(audio.sampleRate / 2);
    const sides = ears.map((ear) => {
      const samples = new Float32Array(ear.fftSize);
      ear.getFloatTimeDomainData(samples);
      return samples.subarray(samples.length - count);
    });
    const tone = (samples: Float32Array, hz: number) => {
      let re = 0;
      let im = 0;
      samples.forEach((value, i) => {
        const angle = (2 * Math.PI * hz * i) / audio.sampleRate;
        re += value * Math.cos(angle);
        im += value * Math.sin(angle);
      });
      return db((2 * Math.hypot(re, im)) / samples.length);
    };
    return {
      contexts: taps.size,
      total: sides.map((s) => db(Math.sqrt(s.reduce((sum, v) => sum + v * v, 0) / s.length))),
      left: sides.map((s) => tone(s, 1000)),
      right: sides.map((s) => tone(s, 3000)),
    };
  });

const hearsStation = ({ left, right }: Sound) =>
  left[0] > SILENCE_DBFS &&
  right[1] > SILENCE_DBFS &&
  left[0] - left[1] >= MIN_SEPARATION_DB &&
  right[1] - right[0] >= MIN_SEPARATION_DB;

const expectStation = (page: Page, limit = SETTING_LIMIT) =>
  expect.poll(async () => hearsStation(await hear(page)), { message: "station heard", ...limit }).toBe(true);

const expectSilence = (page: Page, limit = SETTING_LIMIT) =>
  expect
    .poll(async () => Math.max(...(await hear(page)).total), { message: "silence", ...limit })
    .toBeLessThan(SILENCE_DBFS);

async function withPage(
  page: Page,
  backend: Backend,
  run: () => Promise<void>,
  browserPort = backend.port,
): Promise<void> {
  try {
    await backend.start();
    await tapLoudspeakers(page.context());
    await page.goto(`http://${PLAIN_HOST}:${browserPort}/`);
    expect(await page.evaluate(() => isSecureContext)).toBe(false);
    await run();
  } finally {
    await backend.stop();
  }
}

const withStation = async (page: Page, run: (backend: Backend) => Promise<void>) => {
  const port = await freePort();
  const backend = new Backend(port, port, STATION);
  await withPage(page, backend, () => run(backend));
};

async function openRadio(page: Page, mhz = "100.0"): Promise<void> {
  await expect(shown(page, "Source simulée").or(shown(page, "SDR détectée"))).toBeVisible();
  await tab(page, "Radio").click();
  await expect(tab(page, "Radio")).toHaveAttribute("aria-selected", "true", SETTING_LIMIT);
  await expect(frequency(page, mhz)).toBeVisible(SETTING_LIMIT);
}

async function choose(page: Page, text: string): Promise<void> {
  await stationField(page).fill(text);
  await stationField(page).press("Enter");
}

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-001 [P1] E08-REQ-05 E08-REQ-08 E08-REQ-14 the last station plays when the radio opens", async ({
  page,
}) => {
  const sounds: WebSocket[] = [];
  page.on("websocket", (socket) => {
    if (new URL(socket.url()).pathname === "/ws/audio") sounds.push(socket);
  });
  const open = () => sounds.filter((socket) => !socket.isClosed()).length;
  await withStation(page, async (backend) => {
    await openRadio(page);
    await expectStation(page);
    expect(open()).toBe(1);
    backend.command("station 105500000");
    await choose(page, "105.5");
    await expect(frequency(page, "105.5")).toBeVisible(SETTING_LIMIT);
    await expect(frequency(page, "100.0")).toBeHidden();
    await expectStation(page);

    await tab(page, "Spectre").click();
    await expect(tab(page, "Spectre")).toHaveAttribute("aria-selected", "true", SETTING_LIMIT);
    await expectSilence(page);
    await expect.poll(open, { message: "no sound is asked for a hidden tab" }).toBe(0);

    await openRadio(page, "105.5");
    await expectStation(page);
    expect(open()).toBe(1);
    expect((await hear(page)).contexts, "a single AudioContext").toBe(1);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-002 [P1] E08-REQ-07 every page shows the tab of the active mode", async ({ page }) => {
  await withStation(page, async () => {
    const other = await page.context().newPage();
    await other.goto(page.url());
    await openRadio(page);
    await expect(tab(other, "Radio")).toHaveAttribute("aria-selected", "true", SETTING_LIMIT);
    await expect(frequency(other, "100.0")).toBeVisible();
    await tab(page, "Spectre").click();
    await expect(tab(other, "Spectre")).toHaveAttribute("aria-selected", "true", SETTING_LIMIT);
  });
});

for (const [name, rate, before] of [
  ["without SDR", undefined, "unplug"],
  ["when the SDR refuses the band", undefined, `refuse ${DRIVER_MESSAGE}`],
  ["at another sample rate", 2_048_000, undefined],
] as const) {
  // Red: the FM radio is not implemented yet.
  test.skip(`8.2-E2E-003 [P1] E08-REQ-10 the radio is refused ${name}`, async ({ page }) => {
    const port = await freePort();
    const backend = new Backend(port, port, DONGLE, undefined, rate);
    await withPage(page, backend, async () => {
      await expect(shown(page, "SDR détectée")).toBeVisible();
      if (before) backend.command(before);
      if (before === "unplug") await expect(shown(page, "SDR not found")).toBeVisible(FAILURE_LIMIT);
      else await page.waitForTimeout(500);
      const answer = page.waitForResponse("**/api/mode");
      await tab(page, "Radio").click();
      const { message } = await (await answer).json();
      expect(message).toBeTruthy();
      await expect(page.getByRole("alert").filter({ hasText: message })).toBeVisible(SETTING_LIMIT);
      await expect(tab(page, "Spectre")).toHaveAttribute("aria-selected", "true");
      await expect(stationField(page)).toBeHidden();
    });
  });
}

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-004 [P1] E08-REQ-11 a typed station plays at the nearest 0.1 MHz", async ({ page }) => {
  await withStation(page, async (backend) => {
    backend.command("station 105500000");
    await openRadio(page);
    const asked: unknown[] = [];
    page.on("request", (request) => {
      if (request.url().endsWith("/api/radio/station")) asked.push(request.postDataJSON());
    });
    for (const text of ["105,54", "105.5"]) {
      await choose(page, "98.5");
      await expect(frequency(page, "98.5")).toBeVisible(SETTING_LIMIT);
      await expect.poll(async () => hearsStation(await hear(page))).toBe(false);
      await choose(page, text);
      await expect(frequency(page, "105.5")).toBeVisible(SETTING_LIMIT);
      await expectStation(page);
    }
    const [low, high] = [{ frequency_hz: 98_500_000 }, { frequency_hz: 105_500_000 }];
    expect(asked).toEqual([low, high, low, high]);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-005 [P1] E08-REQ-12 a frequency out of the FM band keeps the station", async ({
  page,
}) => {
  await withStation(page, async () => {
    await openRadio(page);
    await expectStation(page);
    for (const text of ["87.4", "108.1"]) {
      await choose(page, text);
      await expect(shown(page, OUT_OF_BAND)).toBeVisible(SETTING_LIMIT);
      await expect(frequency(page, "100.0")).toBeVisible();
      await expectStation(page);
      await choose(page, "100");
      await expect(shown(page, OUT_OF_BAND), "until the next accepted station").toBeHidden();
    }
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-006 [P1] E08-REQ-15 the STEREO lamp follows the station", async ({ page }) => {
  await withStation(page, async (backend) => {
    await openRadio(page);
    await expect(lamp(page, "STEREO")).toBeVisible(SETTING_LIMIT);
    backend.command("mono");
    await expect(lamp(page, "STEREO")).toBeHidden(SETTING_LIMIT);
    backend.command("stereo");
    await expect(lamp(page, "STEREO")).toBeVisible(SETTING_LIMIT);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-007 [P1] E08-REQ-16 the volume goes from silence to the highest level", async ({
  page,
}) => {
  await withStation(page, async () => {
    await openRadio(page);
    await expectStation(page);
    expect(await valueOf(page)).toBe(60);
    const [start] = (await hear(page)).total;
    await volume(page).press("Home");
    expect(await valueOf(page)).toBe(0);
    await expectSilence(page);
    await volume(page).press("End");
    expect(await valueOf(page)).toBe(100);
    await expect.poll(async () => (await hear(page)).total[0]).toBeGreaterThan(start + 1);
    await expectStation(page);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-008 [P1] E08-REQ-17 E08-REQ-18 mute keeps the volume", async ({ page }) => {
  await withStation(page, async () => {
    await openRadio(page);
    await expectStation(page);
    await expect(mute(page)).toHaveAttribute("aria-pressed", "false");
    await expect(lamp(page, "MUET")).toBeHidden();
    await page.waitForTimeout(1000); // the 0.5 s that are measured hold only this volume
    const [before] = (await hear(page)).total;

    await mute(page).click();
    await expect(mute(page)).toHaveAttribute("aria-pressed", "true");
    await expect(lamp(page, "MUET")).toBeVisible();
    await expectSilence(page);
    expect(await valueOf(page)).toBe(60);

    await mute(page).click();
    await expect(mute(page)).toHaveAttribute("aria-pressed", "false");
    await expect(lamp(page, "MUET")).toBeHidden();
    await expect
      .poll(async () => Math.abs((await hear(page)).total[0] - before), SETTING_LIMIT)
      .toBeLessThan(1);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-009 [P1] E08-REQ-19 a click starts the sound that the browser blocks", async ({
  page,
}) => {
  await withStation(page, async () => {
    const other = await page.context().newPage();
    await blockSound(other);
    await other.goto(page.url());
    await openRadio(page);
    await expectStation(page);
    // Nobody touched the other page: its browser lets no sound out.
    const listen = other.getByRole("button", { name: LISTEN, exact: true });
    await expect(listen).toBeVisible(SETTING_LIMIT);
    await expect(mute(other)).toBeHidden();
    await expectSilence(other);
    await listen.click();
    await expectStation(other);
    await expect(mute(other)).toHaveAttribute("aria-pressed", "false");
    await expect(listen).toBeHidden();
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-010 [P1] E08-REQ-20 the gain takes the next value of the SDR", async ({ page }) => {
  const port = await freePort();
  const backend = new Backend(port, port, DONGLE);
  await withPage(page, backend, async () => {
    await openRadio(page);
    await gain(page).press("ArrowRight");
    await expect
      .poll(() => backend.dongleSettings().at(-1), SETTING_LIMIT)
      .toEqual({ set: "gain_db", value: 0.9 });
    await expect(page.getByText(/(?<!\d)0[.,]9\s*dB(?!FS)/)).toBeVisible(SETTING_LIMIT);
  });
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-011 [P1] E08-REQ-21 the tab shows the source, the losses and the saturation", async ({
  page,
}) => {
  await withStation(page, async (backend) => {
    await openRadio(page);
    await expect(shown(page, "Source simulée")).toBeVisible();
    backend.command("skip 240777");
    await expect(page.getByText("Échantillons perdus : 240\u202f777")).toBeVisible(SETTING_LIMIT);
    await expect(page.getByText(SATURATION)).toBeHidden();
    backend.command("clip 0.05");
    await expect(page.getByText(SATURATION)).toBeVisible(SETTING_LIMIT);
    await expect(gain(page), "the sponsor can lower the gain").toBeEnabled();
    backend.command("clip 0");
    await expect(page.getByText(SATURATION)).toBeHidden(SETTING_LIMIT);
  });
});

/** The controls of the SDR are off, those of the sound are not, and every lamp is out. */
async function expectOutage(page: Page, texts: string[]): Promise<void> {
  for (const text of texts) await expect(shown(page, text)).toBeVisible(FAILURE_LIMIT);
  await expectSilence(page);
  await expect(tab(page, "Radio")).toHaveAttribute("aria-selected", "true");
  await expect(frequency(page, "105.5"), "the last frequency stays").toBeVisible();
  await expect(stationField(page)).toBeDisabled();
  await expect(gain(page)).toBeDisabled();
  for (const name of ["STEREO", "MUET"] as const) await expect(lamp(page, name)).toBeHidden();
  await expect(volume(page)).toBeEnabled();
  await expect(mute(page)).toBeEnabled();
  await mute(page).click();
  await expect(mute(page)).toHaveAttribute("aria-pressed", "true");
  await expect(lamp(page, "MUET"), "even when the sound is muted").toBeHidden();
  await mute(page).click();
}

async function expectReturn(page: Page, texts: string[]): Promise<void> {
  await expectStation(page, RETURN_LIMIT); // without any click
  for (const text of texts) await expect(shown(page, text)).toBeHidden();
  await expect(frequency(page, "105.5")).toBeVisible();
  await expect(lamp(page, "STEREO")).toBeVisible();
  await expect(stationField(page)).toBeEnabled();
  await expect(gain(page)).toBeEnabled();
}

async function listenTo105(page: Page, backend: Backend): Promise<void> {
  backend.command("station 105500000");
  await openRadio(page);
  await choose(page, "105.5");
  await expectStation(page);
  await expect(lamp(page, "STEREO")).toBeVisible();
}

for (const [command, texts] of [
  ["unplug", ["SDR not found", "Vérifie que la clé est branchée au Raspberry Pi."]],
  [`fail ${DRIVER_MESSAGE}`, [DRIVER_MESSAGE]],
] as const) {
  // Red: the FM radio is not implemented yet.
  test.skip(`8.2-E2E-012 [P1] E08-REQ-22 E08-REQ-24 E08-REQ-25 E08-REQ-26 the SDR fails and returns: ${command.split(" ")[0]}`, async ({
    page,
  }) => {
    await withStation(page, async (backend) => {
      await listenTo105(page, backend);
      backend.command(command);
      await expectOutage(page, [...texts]);
      backend.command("plug");
      await expectReturn(page, [...texts]);
    });
  });
}

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-013 [P1] E08-REQ-23 E08-REQ-24 E08-REQ-25 E08-REQ-26 the link fails and returns", async ({
  page,
}) => {
  const [port, browserPort] = [await freePort(), await freePort()];
  const relay = new Relay(browserPort, port);
  await relay.start();
  try {
    const backend = new Backend(port, browserPort, STATION);
    await withPage(
      page,
      backend,
      async () => {
        await listenTo105(page, backend);
        relay.freeze();
        await expectOutage(page, [LOST_MESSAGE]);
        relay.thaw();
        await expectReturn(page, [LOST_MESSAGE]);
      },
      browserPort,
    );
  } finally {
    relay.stop();
  }
});

// Red: the FM radio is not implemented yet.
test.skip("8.2-E2E-014 [P1] E08-REQ-23 E08-REQ-24 E08-REQ-25 the backend stops during the sound", async ({
  page,
}) => {
  await withStation(page, async (backend) => {
    await listenTo105(page, backend);
    await backend.stop();
    await expectOutage(page, [LOST_MESSAGE]);
  });
});
