// Story 4: reading the frequency and the level under the mouse.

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
  spectrogram,
  visibleTexts,
  whiteShare,
} from "./harness";

const SPAN_MHZ = 2.4;
const LEFT_MHZ = 98.8; // band of the simulated source at start-up
// Tolerances of the story.
const FREQUENCY_TOLERANCE_MHZ = 0.002 + 1e-9; // 1e-9: rounding of decimal numbers only
const LEVEL_TOLERANCE_DB = 2;
const NOISE_DBFS = -70;
const FLOOR_DBFS = -100;

const reading = (page: Page) => page.getByRole("group", { name: "Lecture" });
const gainSlider = (page: Page) => page.getByRole("slider", { name: /gain/i });

const pictures: [string, (page: Page) => Locator][] = [
  ["curve", curve],
  ["spectrogram", spectrogram],
];

/** CSS pixel, counted from the left of the picture, that shows a frequency. */
const pixelOf = (mhz: number, width: number) => {
  // In whole kHz: with decimal MHz, 100.6 would fall at 959.999 instead of 960.
  const fromLeftKhz = Math.round((mhz - LEFT_MHZ) * 1000);
  return Math.floor((fromLeftKhz * width) / (SPAN_MHZ * 1000));
};

/** Put the mouse on one CSS pixel column of a picture, at a fraction of its height. */
async function hover(page: Page, picture: Locator, pixel: number, height = 0.5): Promise<void> {
  const box = (await picture.boundingBox())!;
  await page.mouse.move(box.x + pixel + 0.5, box.y + height * box.height);
}

/** The two numbers of the reading. A text of another form gives NaN. */
async function readNumbers(page: Page): Promise<{ mhz: number; dbfs: number }> {
  const text = await reading(page).innerText();
  const [, mhz, dbfs] = /^(\d+\.\d{3}) MHz · (-?\d+) dBFS$/.exec(text) ?? [];
  return { mhz: Number(mhz), dbfs: Number(dbfs) };
}

for (const [name, picture] of pictures) {
  test(`1.4-E2E-001 [P1] E01-REQ-22 the carriers are read on the ${name}`, async ({ page }) => {
    const backend = new Backend(await freePort());
    try {
      await backend.start();
      await page.goto(`http://localhost:${backend.port}/`);
      await expect(page.getByText("Source simulée")).toBeVisible();
      const { width } = (await picture(page).boundingBox())!;
      expect(width, "the tolerance of the story assumes 1280 pixels").toBe(1280);

      for (const [mhz, dbfs] of [
        [100.6, -40],
        [99.7, -60],
      ]) {
        const pixel = pixelOf(mhz, width);
        await hover(page, picture(page), pixel);
        await expect(async () => {
          const shown = await readNumbers(page);
          expect(Math.abs(shown.mhz - mhz)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
          expect(Math.abs(shown.dbfs - dbfs)).toBeLessThanOrEqual(LEVEL_TOLERANCE_DB);
        }).toPass({ timeout: 5000 });
        // The line crosses both pictures, whichever one the mouse is on.
        for (const crossed of [curve(page), spectrogram(page)]) {
          expect(await whiteShare(page, crossed, pixel)).toBe(1);
          for (const beside of [pixel - 1, pixel + 1])
            expect(await whiteShare(page, crossed, beside), "one pixel wide").toBeLessThan(0.5);
        }
      }
    } finally {
      await backend.stop();
    }
  });
}

test("1.4-E2E-002 [P1] E01-REQ-22 the level follows the gain while the mouse stays still", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(gainSlider(page)).toBeEnabled();
    await hover(page, curve(page), pixelOf(100.6, 1280));
    await expect(async () => {
      expect(Math.abs((await readNumbers(page)).dbfs + 40)).toBeLessThanOrEqual(LEVEL_TOLERANCE_DB);
    }).toPass({ timeout: 5000 });

    // From 28 to 40 dB in steps of 2 dB, with the keyboard only.
    for (let gainDb = 30; gainDb <= 40; gainDb += 2) {
      await gainSlider(page).press("ArrowRight");
      await expect(page.getByText(`${gainDb}.0 dB`, { exact: true })).toBeVisible();
    }
    await expect(async () => {
      const shown = await readNumbers(page);
      expect(Math.abs(shown.dbfs + 28)).toBeLessThanOrEqual(LEVEL_TOLERANCE_DB);
      expect(Math.abs(shown.mhz - 100.6)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
    }).toPass({ timeout: 5000 });
  } finally {
    await backend.stop();
  }
});

test("1.4-COMP-001 [P1] E01-REQ-22 an old line under the mouse does not change the level", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  const carrier = (dbfs: number) => (point: number) =>
    Math.abs(point - 1536) <= 2 ? dbfs : FLOOR_DBFS;
  // The history fills the picture, so that the mouse really is on an old line.
  const { height: rows } = await readCanvas(spectrogram(page));
  for (let i = 0; i < rows; i++) backend.sendLine(carrier(-40));
  const oldLine = async () =>
    brightness((await readCanvas(spectrogram(page))).at(1536, rows - 10));
  await expect.poll(oldLine).toBeGreaterThan(300);
  const before = await oldLine();

  await hover(page, spectrogram(page), pixelOf(100.6, 1280), 0.98);
  await expect(reading(page)).toHaveText(/ -40 dBFS$/);
  backend.setState({ gainDb: 40 });
  backend.sendLine(carrier(-28));
  await expect(reading(page)).toHaveText(/ -28 dBFS$/);
  expect(await oldLine(), "the line under the mouse is still an old one").toBe(before);
});

test("1.4-COMP-002 [P1] E01-REQ-22 a pixel shows the highest of its points", async ({ page }) => {
  const backend = await MockBackend.start(page);
  const { width } = (await curve(page).boundingBox())!;
  // Consecutive points fall at different places inside their pixel.
  for (let peak = 1000; peak < 1008; peak++) {
    backend.sendLine((point) => (point === peak ? -20 : FLOOR_DBFS));
    const pixel = Math.floor(((peak + 0.5) / POINTS) * width);
    await hover(page, curve(page), pixel);
    await expect(reading(page), `point ${peak}`).toHaveText(/ -20 dBFS$/);
    for (const away of [pixel - 2, pixel + 2]) {
      await hover(page, curve(page), away);
      await expect(reading(page), `beside point ${peak}`).toHaveText(/ -100 dBFS$/);
    }
  }
});

test("1.4-COMP-003 [P1] E01-REQ-22 the text stays whole from the first to the last pixel", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  backend.sendLine(() => NOISE_DBFS);
  const box = (await curve(page).boundingBox())!;
  for (const picture of [curve(page), spectrogram(page)]) {
    // The ends, and both sides of the middle.
    for (const pixel of [0, 639, 640, box.width - 1]) {
      await hover(page, picture, pixel);
      const expected = LEFT_MHZ + ((pixel + 0.5) / box.width) * SPAN_MHZ;
      await expect(async () => {
        const { mhz } = await readNumbers(page);
        expect(Math.abs(mhz - expected)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
      }).toPass({ timeout: 5000 });
      const texts = (await visibleTexts(page)).filter(({ text }) => /MHz · /.test(text));
      expect(texts).toHaveLength(1);
      expect(texts[0].left).toBeGreaterThanOrEqual(box.x);
      expect(texts[0].right).toBeLessThanOrEqual(box.x + box.width);
      expect(texts[0].top).toBeGreaterThanOrEqual(0);
      expect(texts[0].bottom).toBeLessThanOrEqual(page.viewportSize()!.height);
    }
  }
  // Values of the story for both ends.
  await hover(page, curve(page), 0);
  await expect(async () => {
    expect(Math.abs((await readNumbers(page)).mhz - 98.8)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
  }).toPass({ timeout: 5000 });
  await hover(page, curve(page), box.width - 1);
  await expect(async () => {
    expect(Math.abs((await readNumbers(page)).mhz - 101.2)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
  }).toPass({ timeout: 5000 });
});

test("1.4-COMP-004 [P1] E01-REQ-22 the black border has no level until the new band arrives", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  backend.sendLine(() => NOISE_DBFS);
  const box = (await spectrogram(page).boundingBox())!;
  const y = box.y + box.height / 2;
  const at = (fraction: number) => box.x + fraction * box.width + 0.5;

  await page.mouse.move(at(0.4), y);
  await page.mouse.down();
  await page.mouse.move(at(0.65), y, { steps: 5 });
  expect(backend.commands, "the band does not change before the release").toEqual([]);
  await page.mouse.up();
  await expect.poll(() => backend.commands.length).toBe(1);
  const { center_frequency_hz: sent } = backend.commands[0];
  expect(Math.abs(sent! - 99_400_000)).toBeLessThanOrEqual(2_400_000 / box.width);

  // The backend has not followed yet: the left quarter of the picture is unknown.
  await page.mouse.move(at(0.1), y);
  await expect(reading(page)).toHaveText(/^\d+\.\d{3} MHz · – dBFS$/);
  const border = Number.parseFloat(await reading(page).innerText());
  // At 10 % of a band that now starts at 98.200 MHz.
  expect(Math.abs(border - 98.44)).toBeLessThanOrEqual(FREQUENCY_TOLERANCE_MHZ);
  await page.mouse.move(at(0.5), y);
  await expect(reading(page), "the rest of the picture is known").toHaveText(/ -70 dBFS$/);

  await page.mouse.move(at(0.1), y);
  await expect(reading(page)).toHaveText(/ – dBFS$/);
  backend.setState({ centerFrequencyHz: sent! });
  backend.sendLine(() => NOISE_DBFS);
  await expect(reading(page)).toHaveText(/ -70 dBFS$/);
});

test("1.4-COMP-005 [P1] E01-REQ-22 the line and the text leave with the mouse", async ({ page }) => {
  const backend = await MockBackend.start(page);
  backend.sendLine(() => NOISE_DBFS);
  const pixel = 700;
  for (const picture of [curve(page), spectrogram(page)]) {
    await hover(page, picture, pixel);
    await expect(reading(page)).toBeVisible();
    await expect.poll(() => whiteShare(page, spectrogram(page), pixel)).toBe(1);

    await page.mouse.move(pixel, 2); // the tabs, above the picture
    await expect(reading(page)).toBeHidden();
    for (const crossed of [curve(page), spectrogram(page)])
      expect(await whiteShare(page, crossed, pixel)).toBeLessThan(0.5);
  }
});

test("1.4-COMP-006 [P1] E01-REQ-22 nothing is read while the link is lost", async ({ page }) => {
  const backend = await MockBackend.start(page);
  backend.sendLine(() => NOISE_DBFS);
  const pixel = 300;
  await hover(page, spectrogram(page), pixel);
  await expect(reading(page)).toBeVisible();
  await expect.poll(() => whiteShare(page, spectrogram(page), pixel)).toBe(1);

  await backend.cutLink(page);
  await expect(page.getByText(LOST_MESSAGE)).toBeVisible();
  await expect(reading(page)).toBeHidden();
  // Moving again does not bring them back.
  await hover(page, spectrogram(page), pixel + 1);
  await hover(page, spectrogram(page), pixel);
  await expect(reading(page)).toBeHidden();
  for (const crossed of [curve(page), spectrogram(page)])
    expect(await whiteShare(page, crossed, pixel)).toBeLessThan(0.5);
});

test("1.4-COMP-007 [P1] E01-REQ-22 nothing is read before the first connection", async ({ page }) => {
  await openInterface(page);
  await expect(page.getByText("Connexion au Raspberry Pi…")).toBeVisible();
  const pixel = 300;
  await hover(page, curve(page), pixel);
  await hover(page, spectrogram(page), pixel);
  await expect(reading(page)).toBeHidden();
  expect(await whiteShare(page, spectrogram(page), pixel)).toBeLessThan(0.5);
});
