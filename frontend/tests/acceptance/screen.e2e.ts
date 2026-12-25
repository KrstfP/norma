// Story 1: what the interface draws, with a mocked backend sending chosen lines.

import { expect, type Page, test } from "@playwright/test";
import {
  brightness,
  type Color,
  colorDistance,
  curve,
  LOST_MESSAGE,
  MockBackend,
  openInterface,
  POINTS,
  readCanvas,
  spectrogram,
  visibleTexts,
} from "./harness";

const FLOOR_DBFS = -100;
// Reference signal of the story, as points of the spectrum: 99.700 and 100.600 MHz.
const CARRIER_POINTS = [768, 1536];
const reference = (point: number) =>
  point === CARRIER_POINTS[0] ? -60 : point === CARRIER_POINTS[1] ? -40 : FLOOR_DBFS;

/** Place on the screen, in CSS pixels, of a fraction of the spectrogram width. */
async function screenX(page: Page, fraction: number): Promise<number> {
  const box = (await spectrogram(page).boundingBox())!;
  return box.x + fraction * box.width;
}

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-001 [P1] E01-REQ-01 the newest line is at the top", async ({ page }) => {
  const backend = await MockBackend.start(page);
  const [older, newer] = [320, 1700];
  for (const center of [older, newer]) {
    backend.sendLine((point) => (Math.abs(point - center) < 20 ? -10 : FLOOR_DBFS));
  }

  const brightPlaces = async () => {
    const lines = await readCanvas(spectrogram(page), 2);
    return [0, 1].map((y) =>
      [older, newer].filter((x) => brightness(lines.at(x, y)) > brightness(lines.at(1000, y)) + 300),
    );
  };
  await expect.poll(brightPlaces).toEqual([[newer], [older]]);
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-002 [P1] E01-REQ-02 the axis and the carriers share the right frequencies", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);

  // Spectrogram: one pixel per point, so a carrier has exactly one column.
  backend.sendLine(() => FLOOR_DBFS);
  await expect
    .poll(async () => colorDistance((await readCanvas(spectrogram(page), 1)).at(0, 0), [0, 0, 4]))
    .toBeLessThanOrEqual(8);
  const flatCurve = await readCanvas(curve(page));
  backend.sendLine(reference);
  await expect
    .poll(async () => {
      const line = await readCanvas(spectrogram(page), 1);
      expect(line.width).toBe(POINTS);
      return Array.from({ length: POINTS }, (_, x) => x).filter(
        (x) => brightness(line.at(x, 0)) > 100,
      );
    })
    .toEqual(CARRIER_POINTS);

  // Curve: only the surroundings of the carriers differ from a flat line.
  const box = (await curve(page).boundingBox())!;
  const changedPlaces = async () => {
    const bitmap = await readCanvas(curve(page));
    const places: { from: number; to: number; top: number }[] = [];
    for (let x = 0; x < bitmap.width; x++) {
      for (let y = 0; y < bitmap.height; y++) {
        if (colorDistance(bitmap.at(x, y), flatCurve.at(x, y)) <= 30) continue;
        const last = places.at(-1);
        if (last && x - last.to < 20) {
          last.to = x;
          last.top = Math.min(last.top, y);
        } else places.push({ from: x, to: x, top: y });
        break;
      }
    }
    return places.map(({ from, to, top }) => ({
      x: box.x + (((from + to + 1) / 2) * box.width) / bitmap.width,
      top,
    }));
  };
  await expect.poll(async () => (await changedPlaces()).length).toBe(2);
  const [weak, strong] = await changedPlaces();
  expect(Math.abs(weak.x - (await screenX(page, 768.5 / POINTS)))).toBeLessThanOrEqual(3);
  expect(Math.abs(strong.x - (await screenX(page, 1536.5 / POINTS)))).toBeLessThanOrEqual(3);
  expect(strong.top, "-40 dBFS is drawn above -60 dBFS").toBeLessThan(weak.top);

  // Axis: every frequency written between the two drawings stands at its place.
  const spectrogramTop = (await spectrogram(page).boundingBox())!.y;
  const labels = (await visibleTexts(page))
    .filter(({ top, bottom }) => top >= box.y + box.height - 1 && bottom <= spectrogramTop + 1)
    .map((label) => ({ ...label, mhz: Number.parseFloat(label.text.replace(",", ".")) }))
    .filter(({ mhz }) => !Number.isNaN(mhz));
  expect(labels.length).toBeGreaterThanOrEqual(2);
  for (const { text, mhz, left, right } of labels) {
    const expected = await screenX(page, (mhz - 98.8) / (101.2 - 98.8));
    expect(left, `${text} is too far right`).toBeLessThanOrEqual(expected + 3);
    expect(right, `${text} is too far left`).toBeGreaterThanOrEqual(expected - 3);
  }
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-003 [P1] E01-REQ-03 levels are drawn in Inferno on a fixed scale", async ({
  page,
}) => {
  // Reference colours: Matplotlib "inferno" at 0, 0.5 and 1.
  const [low, middle, high]: Color[] = [
    [0, 0, 4],
    [188, 55, 84],
    [252, 255, 164],
  ];
  const backend = await MockBackend.start(page);
  const worstDistance = async (expected: Color[]) => {
    const line = await readCanvas(spectrogram(page), 1);
    return Math.max(...expected.map((color, i) => colorDistance(line.at([300, 1000, 1700][i], 0), color)));
  };

  backend.sendLine((point) => (point < 700 ? -100 : point < 1400 ? -55 : -10));
  await expect.poll(() => worstDistance([low, middle, high])).toBeLessThanOrEqual(8);

  // The scale does not follow the signal: a line at -55 dBFS alone keeps its colour.
  backend.sendLine(() => -55);
  await expect.poll(() => worstDistance([middle, middle, middle])).toBeLessThanOrEqual(8);

  const curveTop = (await curve(page).boundingBox())!.y;
  const banner = (await visibleTexts(page))
    .filter(({ bottom }) => bottom <= curveTop + 1)
    .map(({ text }) => text)
    .join(" ");
  expect(banner).toMatch(/[-−]\s?100\b.*[-−]\s?10\b.*dBFS/);
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-004 [P1] E01-REQ-05 the first connection is announced until it succeeds", async ({
  page,
}) => {
  // Nothing answers at this address: each attempt fails.
  let attempts = 0;
  page.on("websocket", () => attempts++);
  await openInterface(page);

  await expect(page.getByText("Connexion au Raspberry Pi…")).toBeVisible();
  await expect.poll(() => attempts, { timeout: 10_000 }).toBeGreaterThanOrEqual(3);
  await expect(page.getByText("Connexion au Raspberry Pi…")).toBeVisible();
  await expect(page.getByText(LOST_MESSAGE)).toBeHidden();
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-005 [P2] story limits: Spectre is the only tab", async ({ page }) => {
  await MockBackend.start(page);
  await expect(page.getByRole("tab")).toHaveText(["Spectre"]);
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-COMP-006 [P2] story limits: frequency and gain are shown but disabled", async ({
  page,
}) => {
  // Values other than the defaults: the screen must show the state sent by the backend (AD-6).
  const backend = await MockBackend.start(page, { centerFrequencyHz: 433_920_000, gainDb: 19.7 });
  backend.sendLine(() => FLOOR_DBFS);

  const frequency = page.getByRole("textbox", { name: /fréquence/i });
  await expect(frequency).toHaveValue(/^433[.,]920?$/);
  await expect(frequency).toBeDisabled();
  await expect(page.getByRole("slider", { name: /gain/i })).toBeDisabled();
  await expect(page.getByText(/19[.,]7\s*dB(?!FS)/)).toBeVisible();
  await expect(page.getByRole("button", { name: /REC/, disabled: false })).toHaveCount(0);
});
