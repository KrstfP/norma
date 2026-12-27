// Story 2: the band and the gain, from the gesture to the screen.

import { expect, type Locator, type Page, test } from "@playwright/test";
import {
  Backend,
  brightness,
  curve,
  freePort,
  LOST_MESSAGE,
  MockBackend,
  openInterface,
  POINTS,
  readCanvas,
  readScreen,
  spectrogram,
  visibleTexts,
} from "./harness";

const SETTING_LIMIT_MS = 1000;
const ALERT_LIMIT_MS = 2000;
const FLOOR_DBFS = -100;
const NOISE_DBFS = -70; // clearly not black
const POINT_HZ = 2_400_000 / POINTS;
const SATURATION = "Saturation : baisse le gain. Certains signaux affichés peuvent être faux.";
const OUT_OF_RANGE = "Hors limites : la SDR couvre 24 à 1766 MHz.";

const frequencyField = (page: Page) => page.getByRole("textbox", { name: /fréquence/i });
const gainSlider = (page: Page) => page.getByRole("slider", { name: /gain/i });
const activeGain = (page: Page, db: string) =>
  page.getByText(new RegExp(`(?<!\\d)${db.replace(".", "[.,]")}\\s*dB(?!FS)`));

/** Frequency at the middle of the screen, computed from the labels of the axis. */
async function axisCenterMhz(page: Page): Promise<number> {
  const above = (await curve(page).boundingBox())!;
  const below = (await spectrogram(page).boundingBox())!;
  const labels = (await visibleTexts(page))
    .filter(({ top, bottom }) => top >= above.y + above.height - 1 && bottom <= below.y + 1)
    .map(({ text, left, right }) => ({
      mhz: Number.parseFloat(text.replace(",", ".")),
      x: (left + right) / 2,
    }))
    .filter(({ mhz }) => !Number.isNaN(mhz));
  if (labels.length === 0) return Number.NaN;
  const middle = above.x + above.width / 2;
  const nearest = labels.reduce((a, b) => (Math.abs(b.x - middle) < Math.abs(a.x - middle) ? b : a));
  return nearest.mhz + ((middle - nearest.x) * 2.4) / above.width;
}

const pointOf = (frequencyHz: number, centerHz: number) =>
  POINTS / 2 + Math.round((frequencyHz - centerHz) / POINT_HZ);

/** A line at -70 dBFS everywhere with one strong carrier. */
const carrierLine = (frequencyHz: number, centerHz: number) => (point: number) =>
  Math.abs(point - pointOf(frequencyHz, centerHz)) < 2 ? -20 : NOISE_DBFS;

for (const text of ["100,3", "100.3"]) {
  test(`1.2-COMP-001 [P1] E01-REQ-11 typing ${text} then Enter changes the band`, async ({ page }) => {
    const backend = await MockBackend.start(page);
    await expect(frequencyField(page)).toBeEnabled();
    await frequencyField(page).fill(text);
    expect(backend.commands).toEqual([]);
    await frequencyField(page).press("Enter");
    await expect.poll(() => backend.commands).toEqual([{ center_frequency_hz: 100_300_000 }]);
    backend.setState({ centerFrequencyHz: 100_300_000 });
    await expect(frequencyField(page)).toHaveValue(/^100[.,]300$/);
    await expect.poll(() => axisCenterMhz(page)).toBeCloseTo(100.3, 1);
  });
}

test("1.2-COMP-002 [P1] E01-REQ-11 a text that is not a number restores the frequency", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  for (const text of ["abc", "100 MHz", "100.3.1", "0x64", "1e2", ""]) {
    await frequencyField(page).fill(text);
    await frequencyField(page).press("Enter");
    await expect(frequencyField(page), text).toHaveValue(/^100[.,]000$/);
  }
  expect(backend.commands).toEqual([]);
});

const pictures: [string, (page: Page) => Locator][] = [
  ["curve", curve],
  ["spectrogram", spectrogram],
];
for (const [name, picture] of pictures) {
  test(`1.2-COMP-003 [P1] E01-REQ-12 the picture follows the mouse on the ${name}`, async ({
    page,
  }) => {
    const backend = await MockBackend.start(page);
    // A canvas may move with the picture: the place of the drawing is measured before.
    const area = page.locator("body");
    const box = (await spectrogram(page).boundingBox())!;
    const line = carrierLine(100_000_000, 100_000_000);
    for (let i = 0; i < 100; i++) backend.sendLine(line);
    const row = Math.round(box.y + 5);
    const at = async (fraction: number) =>
      brightness((await readScreen(page, area)).at(Math.round(box.x + fraction * box.width), row));
    await expect.poll(() => at(0.5)).toBeGreaterThan(400);
    expect(await at(0.1)).toBeGreaterThan(100);

    const target = (await picture(page).boundingBox())!;
    const y = target.y + target.height / 2;
    await page.mouse.move(target.x + target.width * 0.4, y);
    await page.mouse.down();
    await page.mouse.move(target.x + target.width * 0.65, y, { steps: 5 });
    // A quarter of the width to the right: the carrier follows, the left quarter is unknown.
    await expect.poll(() => at(0.75)).toBeGreaterThan(400);
    expect(await at(0.1)).toBeLessThan(20);
    expect(await at(0.24)).toBeLessThan(20);
    expect(await at(0.27)).toBeGreaterThan(100);
    expect(backend.commands, "nothing is sent before the release").toEqual([]);

    await page.mouse.up();
    await expect.poll(() => backend.commands.length).toBe(1);
    const pixelHz = 2_400_000 / target.width;
    const { center_frequency_hz: sent } = backend.commands[0];
    expect(Math.abs(sent! - 99_400_000)).toBeLessThanOrEqual(pixelHz);
    expect(Number.isInteger(sent)).toBe(true);

    backend.setState({ centerFrequencyHz: sent! });
    // Enough lines to cover the row that is read.
    for (let i = 0; i < 20; i++) backend.sendLine(carrierLine(100_000_000, sent!));
    await expect.poll(() => axisCenterMhz(page)).toBeCloseTo(99.4, 1);
    await expect.poll(() => at(0.75)).toBeGreaterThan(400);
    expect(await at(0.1), "the new band is known on the newest line").toBeGreaterThan(100);
    expect(backend.commands).toHaveLength(1);
  });
}

test("1.2-COMP-004 [P1] E01-REQ-13 the history keeps its frequencies when the band changes", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  const carrier = 100_600_000;
  const [first, second] = [100_000_000, 100_300_000];
  const row = async (y: number) => {
    const bitmap = await readCanvas(spectrogram(page), y + 1);
    const levels = Array.from({ length: POINTS }, (_, x) => brightness(bitmap.at(x, y)));
    const bright = levels.flatMap((level, x) => (level > 400 ? [x] : []));
    return {
      carrier: bright.length ? (bright[0] + bright.at(-1)!) / 2 : null,
      unknown: levels.flatMap((level, x) => (level === 0 ? [x] : [])),
    };
  };
  const expectCarrier = async (y: number, center: number) => {
    const place = pointOf(carrier, center);
    await expect
      .poll(async () => Math.abs(((await row(y)).carrier ?? Number.NaN) - place))
      .toBeLessThanOrEqual(1);
  };

  for (let i = 0; i < 3; i++) backend.sendLine(carrierLine(carrier, first));
  await expectCarrier(2, first);
  backend.setState({ centerFrequencyHz: second });
  backend.sendLine(carrierLine(carrier, second));
  // Newest line: complete. Older lines: same frequencies, and 0.3 MHz unknown on the right.
  for (const y of [0, 1, 3]) await expectCarrier(y, second);
  expect((await row(0)).unknown).toEqual([]);
  const { unknown } = await row(3);
  expect(Math.abs(unknown.length - 300_000 / POINT_HZ)).toBeLessThanOrEqual(1);
  expect(unknown.at(-1)).toBe(POINTS - 1);
  expect(unknown[0]).toBe(POINTS - unknown.length);

  // A band with nothing in common: the whole history is unknown there.
  backend.setState({ centerFrequencyHz: 200_000_000 });
  backend.sendLine(() => NOISE_DBFS);
  await expect.poll(async () => (await row(1)).unknown.length).toBe(POINTS);
  expect((await row(0)).unknown).toEqual([]);
});

test("1.2-COMP-005 [P1] E01-REQ-14 an out-of-range frequency is explained until the next change", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  const message = page.getByText(OUT_OF_RANGE);
  backend.refusal = OUT_OF_RANGE;
  await frequencyField(page).fill("23,999");
  await frequencyField(page).press("Enter");
  await expect(message).toBeVisible();
  await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
  expect(backend.commands).toEqual([{ center_frequency_hz: 23_999_000 }]);
  // The state repeats every second: it must not erase the message.
  await page.waitForTimeout(1500);
  await expect(message).toBeVisible();

  backend.refusal = null;
  await frequencyField(page).fill("24");
  await frequencyField(page).press("Enter");
  backend.setState({ centerFrequencyHz: 24_000_000 });
  await expect(message).toBeHidden();
  await expect(frequencyField(page)).toHaveValue(/^24[.,]000$/);
});

test("1.2-COMP-010 [P1] E01-REQ-14 an old refusal does not come back with its band", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  const message = page.getByText(OUT_OF_RANGE);
  backend.refusal = OUT_OF_RANGE;
  await frequencyField(page).fill("5");
  await frequencyField(page).press("Enter");
  await expect(message).toBeVisible();
  // Another page changes the band, then comes back.
  backend.setState({ centerFrequencyHz: 101_000_000 });
  await expect(message).toBeHidden();
  backend.setState({ centerFrequencyHz: 100_000_000 });
  await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
  await expect(message).toBeHidden();
});

test("1.2-COMP-011 [P1] E01-REQ-14 a refusal shows even right after an accepted change", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await page.route("**/api/receiver", async (route) => {
    await new Promise((resolve) => setTimeout(resolve, 300)); // a slow network
    const { center_frequency_hz: asked } = route.request().postDataJSON();
    if (asked < 24_000_000) backend.refusal = OUT_OF_RANGE;
    await route.fallback();
  });
  for (const text of ["101", "5"]) {
    await frequencyField(page).fill(text);
    await frequencyField(page).press("Enter");
  }
  await expect.poll(() => backend.commands.length).toBe(2);
  // The source follows the first command after the second one was refused.
  await expect(page.getByText(OUT_OF_RANGE)).toBeVisible();
  backend.setState({ centerFrequencyHz: 101_000_000 });
  await expect(frequencyField(page)).toHaveValue(/^101[.,]000$/);
  await expect(page.getByText(OUT_OF_RANGE)).toBeVisible();
});

test("1.2-COMP-006 [P1] E01-REQ-15 the gain takes the values of the source and shows the active one", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await expect(gainSlider(page)).toBeEnabled();
  await gainSlider(page).press("ArrowRight");
  await expect.poll(() => backend.commands).toEqual([{ gain_db: 33.8 }]);
  await expect(activeGain(page, "28.0"), "the source has not followed yet").toBeVisible();
  backend.setState({ gainDb: 33.8 });
  await expect(activeGain(page, "33.8")).toBeVisible();
  await gainSlider(page).press("ArrowLeft");
  await gainSlider(page).press("ArrowLeft");
  await expect.poll(() => backend.commands.at(-1)).toEqual({ gain_db: 19.7 });
});

test("1.2-COMP-007 [P1] E01-REQ-17 the saturation alert follows the state", async ({ page }) => {
  const backend = await MockBackend.start(page);
  const alert = page.getByText(SATURATION);
  await expect(gainSlider(page)).toBeEnabled();
  await expect(alert).toBeHidden();
  backend.setState({ saturated: true });
  await expect(alert).toBeVisible();
  await expect(gainSlider(page), "the sponsor can lower the gain").toBeEnabled();
  backend.setState({ saturated: false });
  await expect(alert).toBeHidden();
});

async function tryToDrag(page: Page): Promise<void> {
  const box = (await spectrogram(page).boundingBox())!;
  await page.mouse.move(box.x + 300, box.y + 50);
  await page.mouse.down();
  await page.mouse.move(box.x + 500, box.y + 50, { steps: 3 });
  await page.mouse.up();
}

test("1.2-COMP-008 [P1] E01-REQ-05 the controls are disabled before the first connection", async ({
  page,
}) => {
  const commands: string[] = [];
  page.on("request", (request) => {
    if (request.method() !== "GET") commands.push(request.url());
  });
  await openInterface(page);
  await expect(page.getByText("Connexion au Raspberry Pi…")).toBeVisible();
  await expect(frequencyField(page)).toBeDisabled();
  await expect(gainSlider(page)).toBeDisabled();
  await tryToDrag(page);
  await page.waitForTimeout(300);
  expect(commands).toEqual([]);
});

test("1.2-COMP-009 [P1] E01-REQ-06 the controls are disabled while the link is lost", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  backend.sendLine(() => FLOOR_DBFS);
  await expect(frequencyField(page)).toBeEnabled();
  await backend.cutLink(page);
  await expect(page.getByText(LOST_MESSAGE)).toBeVisible();
  await expect(frequencyField(page)).toBeDisabled();
  await expect(gainSlider(page)).toBeDisabled();
  await tryToDrag(page);
  await page.waitForTimeout(300);
  expect(backend.commands).toEqual([]);
});

/** Level of brightness of the strongest pixel near a frequency, on one row of the spectrogram. */
async function brightestOffset(page: Page, frequencyHz: number, centerHz: number, y: number) {
  const rows = await readCanvas(spectrogram(page), y + 1);
  const place = pointOf(frequencyHz, centerHz);
  const columns = Array.from({ length: 101 }, (_, i) => place - 50 + i);
  const best = columns.reduce((a, b) => (brightness(rows.at(b, y)) > brightness(rows.at(a, y)) ? b : a));
  return Math.abs(best - place);
}

test("1.2-E2E-001 [P1] E01-REQ-11 to 17 the whole journey, up to saturation and back", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(page.getByText("Source simulée")).toBeVisible();
    await page.waitForTimeout(1500); // a history in the first band

    await frequencyField(page).fill("100,3");
    await frequencyField(page).press("Enter");
    const centered = async () => Math.abs((await axisCenterMhz(page)) - 100.3) < 0.01;
    await expect.poll(centered, { timeout: SETTING_LIMIT_MS }).toBe(true);
    for (const carrier of [99_700_000, 100_600_000])
      // A new line, then one of the first band.
      for (const y of [0, 45])
        await expect
          .poll(() => brightestOffset(page, carrier, 100_300_000, y))
          .toBeLessThanOrEqual(1);

    await frequencyField(page).fill("1766,001");
    await frequencyField(page).press("Enter");
    await expect(page.getByText(OUT_OF_RANGE)).toBeVisible();
    await expect.poll(centered).toBe(true);

    const alert = page.getByText(SATURATION);
    await gainSlider(page).press("End");
    await expect(alert).toBeVisible({ timeout: ALERT_LIMIT_MS });
    await expect(activeGain(page, "80.0")).toBeVisible();
    await gainSlider(page).press("Home");
    await expect(alert).toBeHidden({ timeout: ALERT_LIMIT_MS });
    await expect(activeGain(page, "0.0")).toBeVisible();
  } finally {
    await backend.stop();
  }
});

test("1.2-E2E-002 [P1] AD-6 a second page follows the settings of the first", async ({
  page,
  context,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    const other = await context.newPage();
    for (const tab of [page, other]) {
      await tab.goto(`http://localhost:${backend.port}/`);
      await expect(tab.getByText("Source simulée")).toBeVisible();
    }
    await frequencyField(page).fill("99.5");
    await frequencyField(page).press("Enter");
    await gainSlider(page).press("ArrowRight");
    await expect(frequencyField(other)).toHaveValue(/^99[.,]500$/);
    await expect(activeGain(other, "30.0")).toBeVisible();
  } finally {
    await backend.stop();
  }
});

test("1.2-E2E-003 [P1] story limits: the display goes on while the gain keeps moving", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    const lineTimes: number[] = [];
    page.on("websocket", (socket) =>
      socket.on("framereceived", ({ payload }) => {
        if (typeof payload !== "string") lineTimes.push(performance.now());
      }),
    );
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(gainSlider(page)).toBeEnabled();
    await expect.poll(() => lineTimes.length).toBeGreaterThan(10);

    const track = (await page.locator('[data-slot="slider"]').boundingBox())!;
    const y = track.y + track.height / 2;
    await page.mouse.move(track.x + 10, y);
    await page.mouse.down();
    const start = performance.now();
    for (let i = 0; performance.now() - start < 3000; i++) {
      await page.mouse.move(track.x + 10 + 60 * (1 + Math.sin(i / 5)), y);
      await page.waitForTimeout(15);
    }
    await page.mouse.up();
    const during = lineTimes.filter((time) => time >= start && time <= start + 3000);
    // Each setting may cost one line or two, never the flow: 60 lines without any gesture.
    expect(during.length).toBeGreaterThanOrEqual(30);
    const gaps = during.slice(1).map((time, i) => time - during[i]);
    expect(Math.max(...gaps)).toBeLessThan(500);
  } finally {
    await backend.stop();
  }
});
