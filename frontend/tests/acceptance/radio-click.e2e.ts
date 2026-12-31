// Epic 8, story 4: choosing a station with a click, on the spectrogram or on the FM scale.

import { expect, type Locator, type Page, test } from "@playwright/test";
import {
  Backend,
  brightness,
  type Color,
  colorDistance,
  freePort,
  LOST_MESSAGE,
  MockBackend,
  POINTS,
  readCanvas,
  readScreen,
  spectrogram as spectrumPicture,
  visibleTexts,
} from "./harness";

const VIEWPORT = { width: 1280, height: 720 };
test.use({ actionTimeout: 5_000, viewport: VIEWPORT });

const STATION = "serve_with_test_station.py";
const SETTING_LIMIT = { timeout: 3_000 };
const OUT_OF_BAND = "Une station FM va de 87,5 à 108 MHz.";
const BAND_HZ = 2_400_000;
const [FM_LOW_HZ, FM_HIGH_HZ] = [87_500_000, 108_000_000];
const NOISE_DBFS = -70; // clearly not black
const MARKER_HZ = 200_000;
const PLACE_TOLERANCE_PX = 1.5; // half a pixel of rounding on each side, and a border
// The station is 300 kHz above the centre, where the backend puts it (AD-17).
const [CENTER_HZ, STATION_HZ] = [99_700_000, 100_000_000];
const RADIO = { centerFrequencyHz: CENTER_HZ, stationHz: STATION_HZ, gainDb: 28 };

const image = (page: Page, name: string) => page.getByRole("img", { name, exact: true });
const spectrogram = (page: Page) => image(page, "Spectrogramme de la radio");
const marker = (page: Page) => image(page, "Station écoutée");
const needle = (page: Page) => image(page, "Aiguille");
const receivedBand = (page: Page) => image(page, "Bande reçue");
const scale = (page: Page) => page.getByRole("group", { name: "Échelle FM", exact: true });
const reading = (page: Page) =>
  page.getByRole("group", { name: "Fréquence sous le curseur", exact: true });

/** An element that shows the frequencies from `low` to `high`, from its left to its right. */
interface Ruler {
  element: Locator;
  low: number;
  high: number;
}
const bandRuler = (page: Page, centerHz = CENTER_HZ): Ruler => ({
  element: spectrogram(page),
  low: centerHz - BAND_HZ / 2,
  high: centerHz + BAND_HZ / 2,
});
const scaleRuler = (page: Page): Ruler => ({ element: scale(page), low: FM_LOW_HZ, high: FM_HIGH_HZ });

/** Place on the screen of the CSS pixel that covers a frequency. */
async function placeOf({ element, low, high }: Ruler, hz: number): Promise<{ x: number; y: number }> {
  const { x, y, width, height } = (await element.boundingBox())!;
  const pixel = Math.floor(((hz - low) / (high - low)) * width);
  return { x: x + Math.min(Math.max(pixel, 0), Math.ceil(width) - 1) + 0.5, y: y + height / 2 };
}

async function clickAt(page: Page, ruler: Ruler, hz: number): Promise<void> {
  const { x, y } = await placeOf(ruler, hz);
  await page.mouse.click(x, y);
}

/** Distance in CSS pixels between the edges of an element and two frequencies: the worst one. */
async function edgeError(shown: Locator, { element, low, high }: Ruler, from: number, to: number) {
  const [box, frame] = [await shown.boundingBox(), await element.boundingBox()];
  if (!box || !frame) return Number.NaN;
  const place = (hz: number) => frame.x + ((hz - low) / (high - low)) * frame.width;
  return Math.max(Math.abs(box.x - place(from)), Math.abs(box.x + box.width - place(to)));
}

/** Same for the middle of an element. */
async function middleError(shown: Locator, { element, low, high }: Ruler, hz: number) {
  const [box, frame] = [await shown.boundingBox(), await element.boundingBox()];
  if (!box || !frame) return Number.NaN;
  const place = frame.x + ((hz - low) / (high - low)) * frame.width;
  return Math.abs(box.x + box.width / 2 - place);
}

const expectClose = (error: () => Promise<number>, what: string) =>
  expect.poll(error, { message: what, ...SETTING_LIMIT }).toBeLessThanOrEqual(PLACE_TOLERANCE_PX);

const pointOf = (hz: number, centerHz: number) =>
  POINTS / 2 + Math.round((hz - centerHz) / (BAND_HZ / POINTS));

/** A line at -70 dBFS everywhere with one strong carrier, 7 points wide. */
const carrierLine = (hz: number, centerHz: number) => (point: number) =>
  Math.abs(point - pointOf(hz, centerHz)) <= 3 ? -20 : NOISE_DBFS;

/** The commands had time to leave: none did. */
async function expectNoCommand(page: Page, backend: MockBackend): Promise<void> {
  await page.waitForTimeout(300);
  expect(backend.stations, "stations asked for").toEqual([]);
  expect(backend.commands, "bands asked for").toEqual([]);
}

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-001 [P1] E08-REQ-35 the radio shows the band in the palette of the Spectrum tab", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await page
    .getByRole("combobox", { name: "Palette", exact: true })
    .selectOption({ label: "Viridis" });
  backend.setState(RADIO);
  await expect(spectrogram(page)).toBeVisible();
  // Matplotlib's Viridis at 0, 0.4 and 1, for -100, -64 and -10 dBFS.
  const parts: [number, Color][] = [
    [-100, [0x44, 0x01, 0x54]],
    [-64, [0x2a, 0x78, 0x8e]],
    [-10, [0xfd, 0xe7, 0x25]],
  ];
  backend.sendLine((point) => parts[Math.min(2, Math.floor((3 * point) / POINTS))][0]);
  await expect
    .poll(async () => {
      const row = await readCanvas(spectrogram(page), 1);
      return Math.max(
        ...parts.map(([, color], i) =>
          colorDistance(row.at(Math.floor(((i + 0.5) / 3) * row.width), 0), color),
        ),
      );
    })
    .toBeLessThanOrEqual(2);
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-002 [P1] E08-REQ-36 the marker frames the station that plays", async ({ page }) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(marker(page)).toBeVisible();
  for (const station of [100_600_000, 99_100_000]) {
    backend.setState({ stationHz: station });
    const error = () =>
      edgeError(marker(page), bandRuler(page), station - MARKER_HZ / 2, station + MARKER_HZ / 2);
    await expectClose(error, `marker around ${station}`);
  }
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-003 [P1] E08-REQ-37 a click on the spectrogram asks for the nearest 0.1 MHz", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(spectrogram(page)).toBeVisible();
  await clickAt(page, bandRuler(page), 100_570_000);
  await expect.poll(() => backend.stations).toEqual([100_600_000]);
  // The station asked for is not the one that plays, until the backend says so.
  const around = (hz: number) => () => middleError(marker(page), bandRuler(page), hz);
  await page.waitForTimeout(300);
  await expectClose(around(STATION_HZ), "marker on the former station");
  backend.setState({ stationHz: 100_600_000 });
  await expectClose(around(100_600_000), "marker on the new station");

  await clickAt(page, bandRuler(page), 98_830_000);
  await expect.poll(() => backend.stations).toEqual([100_600_000, 98_800_000]);
  expect(backend.commands, "the band belongs to the backend (AD-17)").toEqual([]);
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-004 [P1] E08-REQ-38 a click on the FM scale, from one end to the other", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(scale(page)).toBeVisible();
  for (const hz of [FM_LOW_HZ, 103_200_000, FM_HIGH_HZ]) {
    await clickAt(page, scaleRuler(page), hz);
    await expect.poll(() => backend.stations.at(-1)).toBe(hz);
    backend.setState({ stationHz: hz, centerFrequencyHz: hz - 300_000 });
  }
  expect(backend.stations).toHaveLength(3);
  expect(backend.commands).toEqual([]);
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-005 [P1] E08-REQ-39 E08-REQ-40 the needle shows the station, the clear zone the band", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(needle(page)).toBeVisible();
  for (const [station, center, from, to] of [
    [STATION_HZ, CENTER_HZ, 98_500_000, 100_900_000],
    [100_600_000, CENTER_HZ, 98_500_000, 100_900_000], // in the band: only the needle moves
    [105_500_000, 105_200_000, 104_000_000, 106_400_000],
    [88_000_000, 87_700_000, FM_LOW_HZ, 88_900_000], // cut at the end of the scale
    [FM_HIGH_HZ, 107_700_000, 106_500_000, FM_HIGH_HZ],
  ]) {
    backend.setState({ stationHz: station, centerFrequencyHz: center });
    await expectClose(() => middleError(needle(page), scaleRuler(page), station), `needle, ${station}`);
    await expectClose(() => edgeError(receivedBand(page), scaleRuler(page), from, to), `band, ${station}`);
  }
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-006 [P1] E08-REQ-41 the frequency under the mouse, as a click would ask for it", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(scale(page)).toBeVisible();
  await expect(reading(page)).toBeHidden();
  for (const [ruler, hz, text] of [
    [bandRuler(page), 100_570_000, "100.6 MHz"],
    [bandRuler(page), 98_501_000, "98.5 MHz"],
    [bandRuler(page), 100_899_000, "100.9 MHz"],
    [scaleRuler(page), FM_LOW_HZ, "87.5 MHz"],
    [scaleRuler(page), 103_200_000, "103.2 MHz"],
    [scaleRuler(page), FM_HIGH_HZ, "108.0 MHz"],
  ] as const) {
    const { x, y } = await placeOf(ruler, hz);
    await page.mouse.move(x, y);
    await expect(reading(page)).toHaveText(text);
    const box = (await reading(page).boundingBox())!;
    expect(box.x, `${text} is whole`).toBeGreaterThanOrEqual(0);
    expect(box.x + box.width, `${text} is whole`).toBeLessThanOrEqual(VIEWPORT.width);
  }
  await page.mouse.move(2, 2);
  await expect(reading(page)).toBeHidden();
  await expectNoCommand(page, backend);
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-007 [P1] E08-REQ-42 the history keeps its frequencies when the band changes", async ({
  page,
}) => {
  const carrier = 100_600_000;
  const next = 100_300_000;
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(spectrogram(page)).toBeVisible();
  const row = async (y: number) => {
    const bitmap = await readCanvas(spectrogram(page), y + 1);
    const levels = Array.from({ length: POINTS }, (_, x) => brightness(bitmap.at(x, y)));
    const bright = levels.flatMap((level, x) => (level > 400 ? [x] : []));
    return {
      carrier: bright.length ? (bright[0] + bright.at(-1)!) / 2 : Number.NaN,
      unknown: levels.flatMap((level, x) => (level === 0 ? [x] : [])),
    };
  };
  const expectCarrier = (y: number, center: number) =>
    expect
      .poll(async () => Math.abs((await row(y)).carrier - pointOf(carrier, center)))
      .toBeLessThanOrEqual(1);

  for (let i = 0; i < 3; i++) backend.sendLine(carrierLine(carrier, CENTER_HZ));
  await expectCarrier(2, CENTER_HZ);
  backend.setState({ stationHz: 100_600_000, centerFrequencyHz: next });
  backend.sendLine(carrierLine(carrier, next));
  for (const y of [0, 1, 3]) await expectCarrier(y, next);
  expect((await row(0)).unknown, "the new line is whole").toEqual([]);
  const { unknown } = await row(3);
  expect(Math.abs(unknown.length - (next - CENTER_HZ) / (BAND_HZ / POINTS))).toBeLessThanOrEqual(1);
  expect(unknown[0], "the right of an old line is black").toBe(POINTS - unknown.length);
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-008 [P1] E08-REQ-43 dragging the spectrogram changes neither the band nor the station", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(spectrogram(page)).toBeVisible();
  const signal = 99_200_000;
  for (let i = 0; i < 100; i++) backend.sendLine(carrierLine(signal, CENTER_HZ));
  const { x: column } = await placeOf(bandRuler(page), signal);
  const isBright = async () => {
    const { y } = (await spectrogram(page).boundingBox())!;
    const seen = await readScreen(page, page.locator("body"));
    return brightness(seen.at(Math.floor(column), Math.ceil(y) + 5)) > 400;
  };
  await expect.poll(isBright).toBe(true);

  const start = await placeOf(bandRuler(page), 99_600_000);
  for (const [name, end] of [
    ["to the right", 200],
    ["to the left", -200],
    ["and back", 0],
  ] as const) {
    await page.mouse.move(start.x, start.y);
    await page.mouse.down();
    await page.mouse.move(start.x + 200, start.y, { steps: 4 });
    await page.mouse.move(start.x + end, start.y, { steps: 4 });
    expect(await isBright(), `the picture stays while dragging ${name}`).toBe(true);
    await page.mouse.up();
    await expectNoCommand(page, backend);
    expect(await isBright(), `the picture stays after dragging ${name}`).toBe(true);
  }
});

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-009 [P2] E08-REQ-37 E08-REQ-38 a hand that trembles still clicks, a drag never does", async ({
  page,
}) => {
  const backend = await MockBackend.start(page, { ...RADIO });
  await expect(scale(page)).toBeVisible();
  const press = async (ruler: Ruler, hz: number, dx: number, dy: number) => {
    const { x, y } = await placeOf(ruler, hz);
    await page.mouse.move(x, y);
    await page.mouse.down();
    await page.mouse.move(x + dx, y + dy);
    await page.mouse.up();
  };
  await press(scaleRuler(page), 103_200_000, 10, 0);
  await press(bandRuler(page), 100_600_000, 0, 10);
  await expectNoCommand(page, backend);
  await press(bandRuler(page), 100_600_000, 2, 1);
  await expect.poll(() => backend.stations).toEqual([100_600_000]);
  // The place of the press counts: here, 2 pixels further would be another station.
  await press(scaleRuler(page), 103_230_000, 2, 1);
  await expect.poll(() => backend.stations).toEqual([100_600_000, 103_200_000]);
  // Only the main button chooses.
  const { x, y } = await placeOf(scaleRuler(page), 95_000_000);
  await page.mouse.click(x, y, { button: "right" });
  await page.waitForTimeout(300);
  expect(backend.stations).toHaveLength(2);
});

for (const problem of ["the link is lost", "the SDR is missing"] as const) {
  // red: the click on a station is not implemented yet
  test.skip(`8.4-COMP-010 [P1] contract: no click and no reading while ${problem}`, async ({ page }) => {
    const backend = await MockBackend.start(page, { ...RADIO });
    const places = [];
    for (const [ruler, hz] of [
      [bandRuler(page), 100_600_000],
      [scaleRuler(page), 103_200_000],
    ] as const) {
      await expect(ruler.element).toBeVisible();
      places.push(await placeOf(ruler, hz));
    }
    if (problem === "the link is lost") {
      await backend.cutLink(page);
      await expect(page.getByText(LOST_MESSAGE)).toBeVisible();
    } else {
      backend.setState({ error: { code: "absent", message: "SDR not found" } });
      await expect(page.getByText("SDR not found")).toBeVisible();
    }
    for (const { x, y } of places) {
      await page.mouse.click(x, y);
      await expect(reading(page)).toBeHidden();
    }
    await expectNoCommand(page, backend);
  });
}

// red: the click on a station is not implemented yet
test.skip("8.4-COMP-011 [P2] UX the whole radio fits on the screen, with its axis in MHz", async ({
  page,
}) => {
  await MockBackend.start(page, { ...RADIO });
  await expect(spectrogram(page)).toBeVisible();
  const box = (await spectrogram(page).boundingBox())!;
  expect(box.height).toBeGreaterThanOrEqual(170);
  expect(box.y + box.height).toBeLessThanOrEqual(VIEWPORT.height);
  expect(await page.evaluate(() => document.documentElement.scrollHeight)).toBeLessThanOrEqual(
    VIEWPORT.height,
  );
  // The labels of the axis, just above or just below the picture, at their own frequency.
  const labels = (await visibleTexts(page)).filter(
    ({ text, top, bottom }) =>
      /^\d+[.,]\d+$/.test(text) && top > box.y - 40 && bottom < box.y + box.height + 40,
  );
  expect(labels.length).toBeGreaterThanOrEqual(2);
  for (const { text, left, right } of labels) {
    const mhz = Number(text.replace(",", "."));
    const place = box.x + ((mhz * 1e6 - (CENTER_HZ - BAND_HZ / 2)) / BAND_HZ) * box.width;
    expect(Math.abs((left + right) / 2 - place), text).toBeLessThanOrEqual(2);
  }
});

test("8.4-COMP-012 [P1] regression: a simple click in the Spectrum tab does nothing", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await expect(page.getByRole("textbox", { name: /fréquence/i })).toBeEnabled();
  const { x, y, width, height } = (await spectrumPicture(page).boundingBox())!;
  await page.mouse.click(x + 0.7 * width, y + height / 2);
  await expectNoCommand(page, backend);
});

/** Run on the test station, with the Radio tab open at 100 MHz. */
async function withRadio(page: Page, run: (backend: Backend, asked: number[]) => Promise<void>) {
  const backend = new Backend(await freePort(), undefined, STATION);
  const asked: number[] = [];
  page.on("request", (request) => {
    if (request.url().endsWith("/api/radio/station")) asked.push(request.postDataJSON().frequency_hz);
  });
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(page.getByText("Source simulée")).toBeVisible();
    await page.getByRole("tab", { name: "Radio", exact: true }).click();
    await expect(image(page, "100.0 MHz")).toBeVisible(SETTING_LIMIT);
    await run(backend, asked);
  } finally {
    await backend.stop();
  }
}

// red: the click on a station is not implemented yet
test.skip("8.4-E2E-001 [P1] E08-REQ-36 to 40 from one signal to the next, with the mouse only", async ({
  page,
}) => {
  await withRadio(page, async (backend, asked) => {
    await expect(spectrogram(page)).toBeVisible();
    // The lamp tells that the station is really received: elsewhere, there is only noise.
    backend.command("station 100600000");
    await expect(image(page, "STEREO")).toBeHidden(SETTING_LIMIT);
    await clickAt(page, bandRuler(page), 100_570_000);
    await expect(image(page, "100.6 MHz")).toBeVisible(SETTING_LIMIT);
    await expect(image(page, "STEREO")).toBeVisible(SETTING_LIMIT);
    await expectClose(() => middleError(marker(page), bandRuler(page), 100_600_000), "marker");

    backend.command("station 105500000");
    await expect(image(page, "STEREO")).toBeHidden(SETTING_LIMIT);
    await clickAt(page, scaleRuler(page), 105_500_000);
    await expect(image(page, "105.5 MHz")).toBeVisible(SETTING_LIMIT);
    await expect(image(page, "STEREO")).toBeVisible(SETTING_LIMIT);
    await expectClose(() => middleError(needle(page), scaleRuler(page), 105_500_000), "needle");
    await expectClose(
      () => edgeError(receivedBand(page), scaleRuler(page), 104_000_000, 106_400_000),
      "clear zone",
    );
    await expectClose(
      () => middleError(marker(page), bandRuler(page, 105_200_000), 105_500_000),
      "marker in the new band",
    );
    expect(asked).toEqual([100_600_000, 105_500_000]);
  });
});

// red: the click on a station is not implemented yet
test.skip("8.4-E2E-002 [P1] E08-REQ-37 a click below the FM band keeps the station and tells why", async ({
  page,
}) => {
  await withRadio(page, async (_, asked) => {
    await expect(scale(page)).toBeVisible();
    await clickAt(page, scaleRuler(page), 88_000_000);
    await expect(image(page, "88.0 MHz")).toBeVisible(SETTING_LIMIT);
    const low = bandRuler(page, 87_700_000);
    await expectClose(() => middleError(marker(page), low, 88_000_000), "marker at 88 MHz");
    await clickAt(page, low, 87_000_000);
    await expect(page.getByText(OUT_OF_BAND, { exact: true })).toBeVisible(SETTING_LIMIT);
    expect(asked).toEqual([88_000_000, 87_000_000]);
    await expect(image(page, "88.0 MHz")).toBeVisible();
    await clickAt(page, low, 88_300_000);
    await expect(image(page, "88.3 MHz")).toBeVisible(SETTING_LIMIT);
    await expect(page.getByText(OUT_OF_BAND, { exact: true })).toBeHidden();
  });
});
