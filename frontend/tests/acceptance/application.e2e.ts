// Story 1: the whole application, from the simulated source to the screen.

import { expect, type Page, test } from "@playwright/test";
import {
  Backend,
  brightness,
  curve,
  freePort,
  LOST_MESSAGE,
  readCanvas,
  Relay,
  spectrogram,
} from "./harness";

const LIMIT_MS = 5000;
const OUTAGE_MS = 10_000;

/** Column of the brightest pixel near `center`, on row `y` of the spectrogram. */
async function brightestColumn(page: Page, center: number, y: number): Promise<number> {
  const rows = await readCanvas(spectrogram(page), y + 1);
  const columns = Array.from({ length: 201 }, (_, i) => center - 100 + i);
  return columns.reduce((best, x) =>
    brightness(rows.at(x, y)) > brightness(rows.at(best, y)) ? x : best,
  );
}

/** Text form of the newest lines: it changes as soon as a line is added. */
async function newestLines(page: Page): Promise<string> {
  const rows = await readCanvas(spectrogram(page), 1);
  return Array.from({ length: rows.width }, (_, x) => rows.at(x, 0).join()).join(" ");
}

/** Cut the link for 10 s and check both delays of E01-REQ-06, without reloading the page. */
async function checkOutage(
  page: Page,
  cutLink: () => Promise<void> | void,
  restoreLink: () => Promise<void> | void,
): Promise<void> {
  const lostMessage = page.getByText(LOST_MESSAGE);
  await expect(page.getByText("Source simulée")).toBeVisible();
  const beforeLive = await newestLines(page);
  await expect.poll(() => newestLines(page)).not.toBe(beforeLive);
  await expect(lostMessage).toBeHidden();
  await page.evaluate(() => Object.assign(window, { sameDocument: true }));

  const cutAt = Date.now();
  const cutting = cutLink(); // stopping takes time: the 5 s count from the request
  await expect(lostMessage).toBeVisible({ timeout: LIMIT_MS });
  await cutting;
  // The outage lasts 10 s by definition.
  await page.waitForTimeout(Math.max(0, OUTAGE_MS - (Date.now() - cutAt)));
  await expect(lostMessage).toBeVisible();
  const frozenLines = await newestLines(page);

  await restoreLink();
  const restoredAt = Date.now();
  await expect(lostMessage).toBeHidden({ timeout: LIMIT_MS });
  await expect
    .poll(() => newestLines(page), { timeout: Math.max(1, LIMIT_MS - (Date.now() - restoredAt)) })
    .not.toBe(frozenLines);
  expect(await page.evaluate(() => "sameDocument" in window), "the page was not reloaded").toBe(true);
}

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-E2E-001 [P1] E01-REQ-01 E01-REQ-04 the simulated signal shows without any setting", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(page.getByText("Source simulée")).toBeVisible();

    // 99.700 and 100.600 MHz, on the newest line and on a line drawn one second earlier.
    for (const carrier of [768, 1536]) {
      for (const row of [0, 20]) {
        await expect
          .poll(async () => Math.abs((await brightestColumn(page, carrier, row)) - carrier))
          .toBeLessThanOrEqual(1);
      }
    }

    // The curve is alive: the noise redraws it differently.
    const drawing = async () => {
      const bitmap = await readCanvas(curve(page));
      let sum = 0;
      for (let y = 0; y < bitmap.height; y++)
        for (let x = 0; x < bitmap.width; x += 7) sum = (sum * 31 + brightness(bitmap.at(x, y))) % 1e9;
      return sum;
    };
    const first = await drawing();
    await expect.poll(drawing).not.toBe(first);
  } finally {
    await backend.stop();
  }
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-E2E-002 [P1] E01-REQ-06 the display comes back after the backend restarts", async ({
  page,
}) => {
  const backend = new Backend(await freePort());
  try {
    await backend.start();
    await page.goto(`http://localhost:${backend.port}/`);
    await checkOutage(
      page,
      () => backend.stop(),
      () => backend.start(),
    );
  } finally {
    await backend.stop();
  }
});

// Red scaffold: awaiting the implementation of story 1.
test.skip("1.1-E2E-003 [P1] E01-REQ-06 the display comes back after a silent link failure", async ({
  page,
}) => {
  const relayPort = await freePort();
  const backend = new Backend(await freePort(), relayPort);
  const relay = new Relay(relayPort, backend.port);
  try {
    await backend.start();
    await relay.start();
    await page.goto(`http://localhost:${relayPort}/`);
    await checkOutage(
      page,
      () => relay.freeze(),
      () => relay.thaw(),
    );
  } finally {
    relay.stop();
    await backend.stop();
  }
});
