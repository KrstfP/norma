// Story 4: choosing the colours of the spectrogram.

import { expect, type Locator, type Page, test } from "@playwright/test";
import {
  Backend,
  type Bitmap,
  type Color,
  colorDistance,
  curve,
  freePort,
  LOST_MESSAGE,
  MockBackend,
  openInterface,
  readCanvas,
  readScreen,
  spectrogram,
  visibleTexts,
} from "./harness";

const RECOLOR_LIMIT_MS = 1000;
const HISTORY_COLOR_TOLERANCE = 2; // rounding only
const LEGEND_COLOR_TOLERANCE = 16; // the bar shows about two colours per pixel

// Six levels at equal intervals from -100 to -10 dBFS, and their colours: Matplotlib 0, 0.2 ... 1
// for Inferno and Viridis, the values of the interface contract for the others.
const LEVELS_DBFS = [-100, -82, -64, -46, -28, -10];
const PALETTES: Record<string, Color[]> = {
  Inferno: colors("000004 420a68 932667 dd513a fca50a fcffa4"),
  Viridis: colors("440154 414487 2a788e 22a884 7ad151 fde725"),
  "Classique SDR": colors("000020 0000a0 00a0ff ffff00 ff4000 ffffff"),
  Gris: colors("000000 333333 666666 999999 cccccc ffffff"),
};
const NAMES = Object.keys(PALETTES);

function colors(text: string): Color[] {
  return text
    .split(" ")
    .map((hex) => [0, 2, 4].map((i) => Number.parseInt(hex.slice(i, i + 2), 16)) as Color);
}

const paletteList = (page: Page) => page.getByRole("combobox", { name: "Palette", exact: true });
const chosenPalette = (page: Page) => paletteList(page).locator("option:checked");
const legend = (page: Page) => page.getByRole("img", { name: "Échelle de couleurs" });
const reading = (page: Page) => page.getByRole("group", { name: "Lecture" });

const worstDistance = (shown: Color[], expected: Color[]) =>
  Math.max(...expected.map((color, i) => colorDistance(shown[i], color)));

/** Colours of the legend at the six levels. */
async function legendColors(page: Page): Promise<Color[]> {
  const bar = await readScreen(page, legend(page));
  return LEVELS_DBFS.map((_, i) => {
    const x = Math.floor((i / 5) * bar.width);
    // The outer pixels may be blended with the background.
    return bar.at(Math.min(Math.max(x, 1), bar.width - 2), Math.floor(bar.height / 2));
  });
}

// Each level fills 0.2 MHz around its own frequency, known in both bands.
const [OLD_BAND_HZ, NEW_BAND_HZ] = [100_000_000, 100_300_000];
const frequencyOf = (i: number) => 99_300_000 + i * 300_000;
const columnOf = (hz: number, centerHz: number) => 1024 + Math.round((hz - centerHz) / (2_400_000 / 2048));
const sixLevels = (centerHz: number) => (point: number) => {
  const i = LEVELS_DBFS.findIndex(
    (_, i) => Math.abs(point - columnOf(frequencyOf(i), centerHz)) <= 85,
  );
  return i < 0 ? -73 : LEVELS_DBFS[i];
};
const rowColors = (bitmap: Bitmap, y: number) =>
  LEVELS_DBFS.map((_, i) => bitmap.at(columnOf(frequencyOf(i), NEW_BAND_HZ), y));

/** Choose a palette and return the time until one pixel of the canvas has another colour. */
async function timeRecoloring(page: Page, canvas: Locator, x: number, y: number, name: string) {
  const elapsed = await canvas.evaluateHandle((element, [x, y]) => {
    const context = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true })!;
    const color = () => {
      context.clearRect(0, 0, 1, 1);
      context.drawImage(element as HTMLCanvasElement, x, y, 1, 1, 0, 0, 1, 1);
      return context.getImageData(0, 0, 1, 1).data.join();
    };
    const before = color();
    const result = new Promise<number>((resolve) => {
      const start = () => {
        const startedAt = performance.now();
        const check = () => {
          if (color() === before) requestAnimationFrame(check);
          else resolve(performance.now() - startedAt);
        };
        requestAnimationFrame(check);
      };
      document.addEventListener("change", start, { capture: true, once: true });
    });
    return { result }; // wrapped: a bare promise would be awaited here
  }, [x, y] as const);
  await paletteList(page).selectOption({ label: name });
  return elapsed.evaluate(({ result }) => result);
}

for (const stored of [null, "jet"]) {
  test(`1.4-COMP-008 [P1] E01-REQ-23 Inferno is the default with ${stored ?? "nothing"} stored`, async ({
    page,
  }) => {
    if (stored)
      await page.addInitScript((value) => localStorage.setItem("sdrlab.palette", value), stored);
    const backend = await MockBackend.start(page);
    await expect(paletteList(page).locator("option")).toHaveText(NAMES);
    await expect(chosenPalette(page)).toHaveText("Inferno");
    backend.sendLine(sixLevels(OLD_BAND_HZ));
    await expect
      .poll(async () => {
        const line = await readCanvas(spectrogram(page), 1);
        const shown = LEVELS_DBFS.map((_, i) => line.at(columnOf(frequencyOf(i), OLD_BAND_HZ), 0));
        return worstDistance(shown, PALETTES.Inferno);
      })
      .toBeLessThanOrEqual(HISTORY_COLOR_TOLERANCE);
    expect(worstDistance(await legendColors(page), PALETTES.Inferno)).toBeLessThanOrEqual(
      LEGEND_COLOR_TOLERANCE,
    );
  });
}

test("1.4-COMP-009 [P1] E01-REQ-24 each palette colours the legend and the whole history", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  const { height: rows } = await readCanvas(spectrogram(page));
  const half = rows / 2;
  for (let i = 0; i < half; i++) backend.sendLine(sixLevels(OLD_BAND_HZ));
  backend.setState({ centerFrequencyHz: NEW_BAND_HZ });
  for (let i = 0; i < half; i++) backend.sendLine(sixLevels(NEW_BAND_HZ));
  const picture = () => readCanvas(spectrogram(page));
  // Full history: the oldest line of the first band is on the last row.
  await expect
    .poll(async () => worstDistance(rowColors(await picture(), rows - 1), PALETTES.Inferno))
    .toBeLessThanOrEqual(HISTORY_COLOR_TOLERANCE);
  await expect
    .poll(async () => worstDistance(rowColors(await picture(), half - 1), PALETTES.Inferno))
    .toBeLessThanOrEqual(HISTORY_COLOR_TOLERANCE);
  const curveBefore = await curve(page).evaluate((c) => (c as HTMLCanvasElement).toDataURL());

  // Inferno last: it is active at the start.
  for (const name of [...NAMES.slice(1), "Inferno"]) {
    const strongest = columnOf(frequencyOf(3), NEW_BAND_HZ);
    const elapsed = await timeRecoloring(page, spectrogram(page), strongest, rows - 1, name);
    expect(elapsed, `${name}: time to colour ${rows} lines`).toBeLessThan(RECOLOR_LIMIT_MS);

    const shown = await picture();
    for (const y of [0, half - 1, half, rows - 1])
      expect(worstDistance(rowColors(shown, y), PALETTES[name]), `${name}, row ${y}`).toBeLessThanOrEqual(
        HISTORY_COLOR_TOLERANCE,
      );
    expect(worstDistance(await legendColors(page), PALETTES[name]), `${name}, legend`).toBeLessThanOrEqual(
      LEGEND_COLOR_TOLERANCE,
    );

    // The old lines know nothing of the last 0.3 MHz: black for the user, in every palette.
    const screen = await readScreen(page, spectrogram(page));
    for (const x of [0.89, 0.95, 0.99])
      expect(
        screen.at(Math.floor(x * screen.width), screen.height - 3),
        `${name}, unknown part`,
      ).toEqual([0, 0, 0]);

    // The scale and the curve do not change.
    const curveTop = (await curve(page).boundingBox())!.y;
    const banner = (await visibleTexts(page))
      .filter(({ bottom }) => bottom <= curveTop + 1)
      .map(({ text }) => text)
      .join(" ");
    expect(banner).toMatch(/[-−]\s?100\b.*[-−]\s?10\b.*dBFS/);
    expect(await curve(page).evaluate((c) => (c as HTMLCanvasElement).toDataURL())).toBe(curveBefore);
  }
});

test("1.4-COMP-010 [P1] E01-REQ-25 Viridis is still active after a reload", async ({ page }) => {
  const backend = await MockBackend.start(page);
  await expect(paletteList(page)).toBeEnabled();
  await paletteList(page).selectOption({ label: "Viridis" });
  await page.reload();
  await expect(paletteList(page)).toBeEnabled();
  await expect(chosenPalette(page)).toHaveText("Viridis");
  backend.sendLine(sixLevels(OLD_BAND_HZ));
  await expect
    .poll(async () => {
      const line = await readCanvas(spectrogram(page), 1);
      const shown = LEVELS_DBFS.map((_, i) => line.at(columnOf(frequencyOf(i), OLD_BAND_HZ), 0));
      return worstDistance(shown, PALETTES.Viridis);
    })
    .toBeLessThanOrEqual(HISTORY_COLOR_TOLERANCE);
  expect(worstDistance(await legendColors(page), PALETTES.Viridis)).toBeLessThanOrEqual(
    LEGEND_COLOR_TOLERANCE,
  );
});

test("1.4-COMP-011 [P1] E01-REQ-05 the palette is disabled before the first connection", async ({
  page,
}) => {
  await openInterface(page);
  await expect(page.getByText("Connexion au Raspberry Pi…")).toBeVisible();
  await expect(paletteList(page)).toBeDisabled();
});

test("1.4-COMP-012 [P1] E01-REQ-06 the palette is disabled while the link is lost", async ({
  page,
}) => {
  const backend = await MockBackend.start(page);
  await expect(paletteList(page)).toBeEnabled();
  await backend.cutLink(page);
  await expect(page.getByText(LOST_MESSAGE)).toBeVisible();
  await expect(paletteList(page)).toBeDisabled();
});

test("1.4-E2E-003 [P1] E01-REQ-24 the palette changes neither the frequency nor the level", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(paletteList(page)).toBeEnabled();
    const box = (await spectrogram(page).boundingBox())!;
    await page.mouse.move(box.x + 960.5, box.y + box.height / 2); // 100.600 MHz
    await expect(reading(page)).toHaveText(/ -\d+ dBFS$/);
    const parse = async () =>
      (await reading(page).innerText()).split(" MHz · ").map((part) => Number.parseFloat(part));
    const [mhz, dbfs] = await parse();
    for (const name of [...NAMES.slice(1), "Inferno"]) {
      await paletteList(page).selectOption({ label: name });
      await expect(chosenPalette(page)).toHaveText(name);
      const [newMhz, newDbfs] = await parse();
      expect(newMhz, name).toBe(mhz);
      expect(Math.abs(newDbfs - dbfs), name).toBeLessThanOrEqual(2);
    }
  } finally {
    await backend.stop();
  }
});

test("1.4-E2E-004 [P1] story limits: reading and colouring never interrupt the display", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(paletteList(page)).toBeEnabled();
    await expect.poll(() => backend.journalEvents()).toContain("display_opened");
    const box = (await spectrogram(page).boundingBox())!;
    const start = Date.now();
    let changes = 0;
    // 10 s of hovering by definition, with a palette change every second.
    for (let step = 0; Date.now() - start < 10_000; step++) {
      const x = box.width * (0.5 + 0.45 * Math.sin(step / 10));
      await page.mouse.move(box.x + x, box.y + box.height / 2);
      if (changes < 10 && Date.now() - start >= changes * 1000)
        await paletteList(page).selectOption({ label: NAMES[++changes % NAMES.length] });
      await page.waitForTimeout(20);
    }
    expect(changes).toBe(10);
    await expect(reading(page)).toBeVisible();
    // An interruption is written 1 s after the last confirmation.
    await page.waitForTimeout(1500);
    expect(backend.journalEvents()).not.toContain("display_interrupted");
  } finally {
    await backend.stop();
  }
});
