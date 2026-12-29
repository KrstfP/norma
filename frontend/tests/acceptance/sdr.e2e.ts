// Epic 2, story 1: the FM band received by the SDR, on a simulated driver, up to the screen.

import { expect, type Page, test } from "@playwright/test";
import {
  Backend,
  brightness,
  curve,
  freePort,
  MockBackend,
  POINTS,
  readCanvas,
  spectrogram,
  type TestServer,
  visibleTexts,
} from "./harness";

const POINT_MHZ = 2.4 / POINTS;
const CARRIER_MHZ = 100.3; // only signal of the simulated driver
const OUT_OF_RANGE = "Hors limites : la SDR couvre 22 à 1100 MHz.";

const frequencyField = (page: Page) => page.getByRole("textbox", { name: /fréquence/i });
const gainSlider = (page: Page) => page.getByRole("slider", { name: /gain/i });
const activeGain = (page: Page, db: string) =>
  page.getByText(new RegExp(`(?<!\\d)${db.replace(".", "[.,]")}\\s*dB(?!FS)`));
/** The thousands are separated by a narrow no-break space (contract). */
const lostSamples = (page: Page, count: string) =>
  page.getByText(`Échantillons perdus : ${count.replace(" ", "\u202f")}`, { exact: true });

async function shownCenterMhz(page: Page): Promise<number> {
  return Number((await frequencyField(page).inputValue()).replace(",", "."));
}

/** Frequency of the brightest pixel of the newest line, from the frequency shown on the screen. */
async function stationMhz(page: Page): Promise<number> {
  const newest = await readCanvas(spectrogram(page), 1);
  const levels = Array.from({ length: POINTS }, (_, x) => brightness(newest.at(x, 0)));
  const column = levels.indexOf(Math.max(...levels));
  return (await shownCenterMhz(page)) + (column - POINTS / 2) * POINT_MHZ;
}

async function expectStationInPlace(page: Page): Promise<void> {
  // One point of the spectrum, and the field rounds to 1 kHz.
  await expect
    .poll(async () => Math.abs((await stationMhz(page)) - CARRIER_MHZ))
    .toBeLessThanOrEqual(POINT_MHZ + 0.0005 + 1e-9);
}

/** All the pixels of a canvas, in short: it changes with the drawing. */
async function drawing(canvas: ReturnType<typeof curve>): Promise<number> {
  const bitmap = await readCanvas(canvas);
  let sum = 0;
  for (let y = 0; y < bitmap.height; y++)
    for (let x = 0; x < bitmap.width; x += 7) sum = (sum * 31 + brightness(bitmap.at(x, y))) % 1e9;
  return sum;
}

async function withBackend(
  page: Page,
  server: TestServer,
  run: (backend: Backend) => Promise<void>,
): Promise<void> {
  const port = await freePort();
  const backend = new Backend(port, port, server);
  try {
    await backend.start();
    await page.goto(`http://localhost:${port}/`);
    await expect(frequencyField(page)).toBeEnabled();
    await run(backend);
  } finally {
    await backend.stop();
  }
}

test("2.1-E2E-001 [P1] E02-REQ-01 E02-REQ-03 E02-REQ-04 the band shows without any setting", async ({
  page,
}) => {
  await withBackend(page, "serve_with_test_dongle.py", async () => {
    await expect(page.getByText("SDR détectée", { exact: true })).toBeVisible();
    await expect(page.getByText("Source simulée")).toBeHidden();
    await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
    await expect(activeGain(page, "0.0")).toBeVisible();
    await expectStationInPlace(page);

    // The band goes from 98.8 to 101.2 MHz: the axis gives the scale of the picture.
    const picture = (await spectrogram(page).boundingBox())!;
    const above = (await curve(page).boundingBox())!;
    const labels = (await visibleTexts(page))
      .filter(({ top, bottom }) => top >= above.y + above.height - 1 && bottom <= picture.y + 1)
      .map(({ text, left, right }) => ({
        mhz: Number.parseFloat(text.replace(",", ".")),
        x: (left + right) / 2,
      }))
      .filter(({ mhz }) => !Number.isNaN(mhz));
    expect(labels.length).toBeGreaterThanOrEqual(2);
    const [first, last] = [labels[0], labels.at(-1)!];
    const mhzPerPixel = (last.mhz - first.mhz) / (last.x - first.x);
    const left = first.mhz - (first.x - picture.x) * mhzPerPixel;
    expect(left).toBeCloseTo(98.8, 1);
    expect(left + picture.width * mhzPerPixel).toBeCloseTo(101.2, 1);

    for (const canvas of [curve(page), spectrogram(page)]) {
      const before = await drawing(canvas);
      await expect.poll(() => drawing(canvas), "the picture is alive").not.toBe(before);
    }
  });
});

test("2.1-E2E-002 [P1] E02-REQ-05 the losses add up since the start, even after a reload", async ({
  page,
}) => {
  await withBackend(page, "serve_with_test_source.py", async (backend) => {
    await expect(lostSamples(page, "0")).toBeVisible();
    backend.command("lose 1000");
    await expect(lostSamples(page, "1 000")).toBeVisible();
    backend.command("lose 500");
    await expect(lostSamples(page, "1 500")).toBeVisible();
    await page.reload();
    await expect(lostSamples(page, "1 500")).toBeVisible();
  });
});

test("2.1-COMP-001 [P2] E02-REQ-05 the counter of an hour of losses stays readable", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await expect(lostSamples(page, "0")).toBeVisible();
  const picture = await curve(page).boundingBox();
  backend.setState({ lostSamples: 86_400_000 }); // 1 % of an hour at 2.4 MS/s
  await expect(page.getByText("Échantillons perdus : 86\u202f400\u202f000")).toBeVisible();
  expect(await curve(page).boundingBox(), "the picture does not move").toEqual(picture);
});

test("2.1-E2E-003 [P1] E02-REQ-09 E02-REQ-12 the band changes with the keyboard and the mouse", async ({
  page,
}) => {
  await withBackend(page, "serve_with_test_dongle.py", async (backend) => {
    await frequencyField(page).fill("101,3");
    await frequencyField(page).press("Enter");
    await expect
      .poll(() => backend.dongleSettings().at(-1))
      .toEqual({ set: "center_frequency_hz", value: 101_300_000 });
    await expect(frequencyField(page)).toHaveValue(/^101[.,]300$/);
    await expectStationInPlace(page);

    // A quarter of the width to the right: the centre goes 0.6 MHz down.
    const box = (await spectrogram(page).boundingBox())!;
    const y = box.y + box.height / 2;
    await page.mouse.move(box.x + box.width * 0.4, y);
    await page.mouse.down();
    await page.mouse.move(box.x + box.width * 0.65, y, { steps: 5 });
    await page.mouse.up();
    await expect.poll(() => backend.dongleSettings().length).toBe(4); // two of them at the start
    const { set, value } = backend.dongleSettings().at(-1)!;
    expect(set).toBe("center_frequency_hz");
    expect(Math.abs(value - 100_700_000)).toBeLessThanOrEqual(2_400_000 / box.width);
    await expect.poll(() => shownCenterMhz(page)).toBeCloseTo(value / 1e6, 3);
    await expectStationInPlace(page);
  });
});

test("2.1-E2E-004 [P1] E02-REQ-10 a frequency out of the limits of the SDR is explained", async ({
  page,
}) => {
  await withBackend(page, "serve_with_test_dongle.py", async (backend) => {
    const message = page.getByText(OUT_OF_RANGE, { exact: true });
    for (const [refused, accepted] of [
      ["21,999", "22"],
      ["1100,001", "1100"],
    ]) {
      const before = await frequencyField(page).inputValue();
      const sent = backend.dongleSettings();
      await frequencyField(page).fill(refused);
      await frequencyField(page).press("Enter");
      await expect(message).toBeVisible();
      await expect(frequencyField(page)).toHaveValue(before);
      expect(backend.dongleSettings()).toEqual(sent);
      await frequencyField(page).fill(accepted);
      await frequencyField(page).press("Enter");
      await expect(message).toBeHidden();
      await expect(frequencyField(page)).toHaveValue(new RegExp(`^${accepted}[.,]000$`));
    }
  });
});

test("2.1-E2E-005 [P1] E02-REQ-11 E02-REQ-12 an arrow key takes the next gain of the SDR", async ({
  page,
}) => {
  await withBackend(page, "serve_with_test_dongle.py", async (backend) => {
    for (const [key, gainDb] of [
      ["ArrowRight", 0.9],
      ["ArrowRight", 1.4],
      ["ArrowRight", 2.7],
      ["ArrowLeft", 1.4],
    ] as const) {
      await gainSlider(page).press(key);
      await expect
        .poll(() => backend.dongleSettings().at(-1))
        .toEqual({ set: "gain_db", value: gainDb });
      await expect(activeGain(page, gainDb.toFixed(1))).toBeVisible();
    }
  });
});

test("2.1-E2E-006 [P1] E02-REQ-14 the message of the SDR shows when it refuses a setting", async ({
  page,
}) => {
  const refusal = 'Error code -9: "Pipe error" <LIBUSB_ERROR_PIPE>';
  await withBackend(page, "serve_with_test_dongle.py", async (backend) => {
    const message = page.getByText(refusal, { exact: true });
    await gainSlider(page).press("ArrowRight");
    await expect(activeGain(page, "0.9")).toBeVisible();
    const settings = backend.dongleSettings().length;

    backend.command(`refuse ${refusal}`);
    // The command travels on another way than the click: the driver must have read it first.
    await page.waitForTimeout(300);
    await frequencyField(page).fill("101.3");
    await frequencyField(page).press("Enter");
    await expect(message).toBeVisible();
    await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
    await expect(activeGain(page, "0.9")).toBeVisible();
    // The former settings are sent again, and nothing else.
    expect(backend.dongleSettings().slice(settings)).toEqual([
      { set: "center_frequency_hz", value: 100_000_000 },
      { set: "gain_db", value: 0.9 },
    ]);
    await expectStationInPlace(page);

    await frequencyField(page).fill("100.5");
    await frequencyField(page).press("Enter");
    await expect(message, "an accepted setting ends the explanation").toBeHidden();
    await expect(frequencyField(page)).toHaveValue(/^100[.,]500$/);

    backend.command(`refuse ${refusal}`);
    await page.waitForTimeout(300);
    await gainSlider(page).press("ArrowRight");
    await expect(message).toBeVisible();
    await expect(activeGain(page, "0.9")).toBeVisible();
    await expect(frequencyField(page)).toHaveValue(/^100[.,]500$/);
    await expectStationInPlace(page);
  });
});
