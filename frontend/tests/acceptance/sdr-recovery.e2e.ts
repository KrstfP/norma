// Epic 2, story 2: why the SDR does not work, and its return, on a simulated driver, up to the
// screen.

import { expect, type Page, test } from "@playwright/test";
import {
  Backend,
  brightness,
  curve,
  freePort,
  LOST_MESSAGE,
  POINTS,
  readCanvas,
  spectrogram,
} from "./harness";

const FAILURE_LIMIT = { timeout: 5_000 };
const RETURN_LIMIT = { timeout: 10_000 };
const NOT_FOUND = "SDR not found";
const ADVICE = "Vérifie que la clé est branchée au Raspberry Pi.";
// Awkward on purpose: the page must show it as it is.
const DRIVER_MESSAGE = '<LIBUSB_ERROR_BUSY (-6)>: "Resource busy" é & 100 %';

const frequencyField = (page: Page) => page.getByRole("textbox", { name: /fréquence/i });
const gainSlider = (page: Page) => page.getByRole("slider", { name: /gain/i });
const paletteList = (page: Page) => page.getByRole("combobox", { name: "Palette" });
const shown = (page: Page, text: string) => page.getByText(text, { exact: true });
const activeGain = (page: Page, db: string) =>
  page.getByText(new RegExp(`(?<!\\d)${db.replace(".", "[.,]")}\\s*dB(?!FS)`));

async function withDongle(
  page: Page,
  firstCommand: string | undefined,
  run: (backend: Backend) => Promise<void>,
): Promise<void> {
  const port = await freePort();
  const backend = new Backend(port, port, "serve_with_test_dongle.py", firstCommand);
  try {
    await backend.start();
    await page.goto(`http://localhost:${port}/`);
    await run(backend);
  } finally {
    await backend.stop();
  }
}

/** The cause is at the place of the picture, and nothing says that the SDR works. */
async function expectCause(page: Page, texts: string[]): Promise<void> {
  for (const text of texts) await expect(shown(page, text)).toBeVisible(FAILURE_LIMIT);
  for (const canvas of [curve(page), spectrogram(page)]) await expect(canvas).toBeHidden();
  await expect(shown(page, "SDR détectée")).toBeHidden();
  await expect(shown(page, LOST_MESSAGE)).toBeHidden();
  const top = (await curve(page).boundingBox())!;
  const bottom = (await spectrogram(page).boundingBox())!;
  let previous = top.y;
  for (const text of texts) {
    const box = (await shown(page, text).boundingBox())!;
    expect(box.y, "in this order, from the top of the picture").toBeGreaterThanOrEqual(previous);
    previous = box.y + box.height;
  }
  expect(previous).toBeLessThanOrEqual(bottom.y + bottom.height);
}

async function expectAbsent(page: Page): Promise<void> {
  await expectCause(page, [NOT_FOUND, ADVICE]);
}

async function expectFailed(page: Page): Promise<void> {
  await expectCause(page, [DRIVER_MESSAGE]);
  await expect(page.getByText(NOT_FOUND)).toBeHidden();
}

async function expectControlsDisabled(page: Page): Promise<void> {
  await expect(frequencyField(page)).toBeDisabled();
  await expect(gainSlider(page)).toBeDisabled();
  await expect(paletteList(page)).toBeDisabled();
}

async function expectSignal(page: Page): Promise<void> {
  await expect(shown(page, "SDR détectée")).toBeVisible(RETURN_LIMIT);
  for (const canvas of [curve(page), spectrogram(page)]) await expect(canvas).toBeVisible();
  await expect(shown(page, NOT_FOUND)).toBeHidden();
  await expect(shown(page, DRIVER_MESSAGE)).toBeHidden();
  await expect(frequencyField(page)).toBeEnabled();
  await expect(gainSlider(page)).toBeEnabled();
  await expect(paletteList(page)).toBeEnabled();
}

/** Column of the strongest signal of each line in the spectrogram, newest first. */
async function peakColumns(page: Page): Promise<number[]> {
  const bitmap = await readCanvas(spectrogram(page));
  const columns = [];
  for (let y = 0; y < bitmap.height; y++) {
    const levels = Array.from({ length: POINTS }, (_, x) => brightness(bitmap.at(x, y)));
    const strongest = Math.max(...levels);
    if (strongest > 0) columns.push(levels.indexOf(strongest)); // otherwise nothing is drawn there
  }
  return columns;
}

const columnOf = (carrierHz: number, centerHz: number) =>
  POINTS / 2 + ((carrierHz - centerHz) / 2_400_000) * POINTS;

/** Mark the page: the mark goes away when it is loaded again. */
const mark = (page: Page) => page.evaluate(() => void Object.assign(window, { marked: true }));
const isMarked = (page: Page) => page.evaluate(() => "marked" in window);

test("2.2-E2E-001 [P1] E02-REQ-18 E02-REQ-21 E02-REQ-23 the SDR is plugged after the start", async ({
  page,
}) => {
  await withDongle(page, "unplug", async (backend) => {
    await expectAbsent(page);
    await expectControlsDisabled(page);
    await page.reload();
    await expectAbsent(page);
    await expectControlsDisabled(page);
    expect(backend.running).toBe(true);

    await mark(page);
    backend.command("plug");
    await expectSignal(page);
    await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
    await expect(activeGain(page, "0.0")).toBeVisible();
    await expect.poll(async () => (await peakColumns(page)).length).toBeGreaterThan(10);
    expect(await isMarked(page), "without loading the page again").toBe(true);
    expect(backend.journalEvents().filter((event) => event === "app_started")).toHaveLength(1);
  });
});

test("2.2-E2E-002 [P1] E02-REQ-19 E02-REQ-21 E02-REQ-22 the message of the SDR shows as it is", async ({
  page,
}) => {
  await withDongle(page, `fail ${DRIVER_MESSAGE}`, async (backend) => {
    await expectFailed(page);
    await expect(shown(page, ADVICE)).toBeHidden();
    await expectControlsDisabled(page);
    await page.reload();
    await expectFailed(page);
    await expectControlsDisabled(page);
    expect(backend.running).toBe(true);

    backend.command("plug");
    await expectSignal(page);
    expect(backend.journalEvents().filter((event) => event === "app_started")).toHaveLength(1);
  });
});

for (const [id, name, command, expectShown] of [
  ["003", "absent", "unplug", expectAbsent],
  ["004", "in error", `fail ${DRIVER_MESSAGE}`, expectFailed],
] as const)
  test(`2.2-E2E-${id} [P1] E02-REQ-20 E02-REQ-22 no gesture reaches an SDR that becomes ${name}`, async ({
    page,
  }) => {
    await withDongle(page, undefined, async (backend) => {
      await expectSignal(page);
      const commands: string[] = [];
      page.on("request", (request) => {
        if (request.method() === "PATCH") commands.push(request.postData() ?? "");
      });
      backend.command(command);
      await expectShown(page);
      await expectControlsDisabled(page);

      for (const canvas of [curve(page), spectrogram(page)]) {
        const box = (await canvas.boundingBox())!;
        const y = box.y + box.height / 2;
        await page.mouse.move(box.x + box.width * 0.4, y);
        await page.mouse.down();
        await page.mouse.move(box.x + box.width * 0.65, y, { steps: 5 });
        await page.mouse.up();
      }
      await page.reload();
      await expectShown(page);
      await expectControlsDisabled(page);
      expect(backend.running).toBe(true);
      backend.command("plug");
      await expectSignal(page);
      await expect(frequencyField(page)).toHaveValue(/^100[.,]000$/);
      expect(commands).toEqual([]);
    });
  });

test("2.2-E2E-005 [P1] E02-REQ-20 E02-REQ-23 an SDR that falls silent is in error, then comes back", async ({
  page,
}) => {
  await withDongle(page, undefined, async (backend) => {
    await expectSignal(page);
    await mark(page);
    backend.command("mute");
    // The contract gives the message of a silent SDR.
    await expectCause(page, ["the RTL-SDR sent nothing for 3 s"]);
    await expectControlsDisabled(page);
    expect(backend.running).toBe(true);
    backend.command("plug");
    await expectSignal(page);
    expect(await isMarked(page), "without loading the page again").toBe(true);
  });
});

test("2.2-E2E-006 [P1] E02-REQ-24 E02-REQ-26 the same band comes back in an empty spectrogram, twice", async ({
  page,
}) => {
  const centerHz = 101_300_000;
  await withDongle(page, undefined, async (backend) => {
    await expectSignal(page);
    await frequencyField(page).fill("101,3");
    await frequencyField(page).press("Enter");
    await expect(frequencyField(page)).toHaveValue(/^101[.,]300$/);
    for (const db of ["0.9", "1.4", "2.7"]) {
      await gainSlider(page).press("ArrowRight");
      await expect(activeGain(page, db)).toBeVisible();
    }

    // The station moves during each absence: a line from before would show it at its former place.
    for (const [formerHz, newHz] of [
      [100_300_000, 101_900_000],
      [101_900_000, 100_900_000],
    ]) {
      const former = columnOf(formerHz, centerHz);
      await expect
        .poll(async () => (await peakColumns(page)).filter((x) => Math.abs(x - former) < 2).length)
        .toBeGreaterThan(40);
      backend.command("unplug");
      await expectAbsent(page);
      backend.command(`carrier ${newHz}`);
      const sent = backend.dongleSettings().length;
      backend.command("plug");
      await expectSignal(page);

      let columns: number[] = [];
      await expect
        .poll(async () => {
          columns = await peakColumns(page);
          for (const column of columns)
            expect(Math.abs(column - columnOf(newHz, centerHz))).toBeLessThan(2);
          return columns.length;
        })
        .toBeGreaterThan(20);
      await expect(frequencyField(page)).toHaveValue(/^101[.,]300$/);
      await expect(activeGain(page, "2.7")).toBeVisible();
      const applied = backend.dongleSettings().slice(sent);
      expect(applied).toHaveLength(2);
      expect(applied).toContainEqual({ set: "center_frequency_hz", value: centerHz });
      expect(applied).toContainEqual({ set: "gain_db", value: 2.7 });
    }
  });
});

test("2.2-E2E-007 [P2] the lost link with the Raspberry Pi hides the cause of the SDR", async ({
  page,
}) => {
  await withDongle(page, "unplug", async (backend) => {
    await expectAbsent(page);
    await backend.stop();
    await expect(shown(page, LOST_MESSAGE)).toBeVisible(FAILURE_LIMIT);
    await expect(shown(page, NOT_FOUND)).toBeHidden();
    await expectControlsDisabled(page);
  });
});
