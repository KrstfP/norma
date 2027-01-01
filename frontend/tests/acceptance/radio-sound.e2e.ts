// Epic 8, story 5: the sound settings of the Radio tab and the analyser that shows them.
//
// The sound comes from the mocked backend, which plays the tones that each test chooses. What the
// loudspeakers get is measured just before them.

import { expect, type Page, test } from "@playwright/test";
import { Backend, freePort, LOST_MESSAGE, MockBackend, type Tone, visibleTexts } from "./harness";
import {
  BARS,
  barOf,
  blockSound,
  hearTones,
  SEGMENT_DB,
  tapLoudspeakers,
  toneLine,
  watchBars,
} from "./sound";

const VIEWPORT = { width: 1280, height: 720 };
test.use({
  actionTimeout: 5_000,
  viewport: VIEWPORT,
  launchOptions: { args: ["--autoplay-policy=no-user-gesture-required"] },
});

const STATION = "serve_with_test_station.py";
const SETTING_LIMIT = { timeout: 4_000 };
/** 3 s to empty the bars, after the sound that the page already holds (0.6 s at most). */
const EMPTY_LIMIT = { timeout: 3_600 };
const RETURN_LIMIT = { timeout: 12_000 };
const SAME_DB = 1;
const CLEARLY_DB = 3; // "higher" and "lower" in the ticket: more than any error of measure
const LISTEN = "▶ Écouter";
const STORE = "sdrlab.sound";
const START = { volume: 60, bass: 0, treble: 0, muted: false, mono: false };
type Settings = typeof START;
const RADIO = { centerFrequencyHz: 99_700_000, stationHz: 100_000_000, gainDb: 28 };

const slider = (page: Page, name: "Volume" | "Graves" | "Aigus") =>
  page.getByRole("slider", { name, exact: true });
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });
const lamp = (page: Page, name: "STEREO" | "MONO" | "MUET") =>
  page.getByRole("img", { name, exact: true });
const analyser = (page: Page) => page.getByRole("img", { name: "Analyseur du son", exact: true });
const shown = (page: Page, text: string) => page.getByText(text, { exact: true });

/** Open the Radio tab on a mocked station that plays these tones. */
async function listen(page: Page, left: Tone[] | null, right = left, stereo = true) {
  await tapLoudspeakers(page.context());
  const backend = await MockBackend.start(page, { ...RADIO, stereo });
  backend.play(left, right);
  return backend;
}

const valueOf = (page: Page, name: "Volume" | "Graves" | "Aigus") =>
  slider(page, name).evaluate((e) =>
    Number(e.getAttribute("aria-valuenow") ?? (e as HTMLInputElement).value),
  );

/** Everything that the controls show. */
const settingsOf = async (page: Page): Promise<Settings> => ({
  volume: await valueOf(page, "Volume"),
  bass: await valueOf(page, "Graves"),
  treble: await valueOf(page, "Aigus"),
  muted: (await button(page, "Muet").getAttribute("aria-pressed")) === "true",
  mono: (await button(page, "Mono").getAttribute("aria-pressed")) === "true",
});

const expectSettings = (page: Page, settings: Settings) =>
  expect.poll(() => settingsOf(page), SETTING_LIMIT).toEqual(settings);

/** Wait until the tones, on the left, stay at the same level for half a second. */
async function steadyLevels(page: Page, tones: number[]): Promise<number[]> {
  let last = [-120];
  await expect
    .poll(
      async () => {
        const before = last;
        last = (await hearTones(page, tones))[0];
        return last.every((level, i) => level > -80 && Math.abs(level - before[i]) < 0.2);
      },
      { message: "a steady sound", intervals: [600], timeout: 8_000 },
    )
    .toBe(true);
  return last;
}

const lastBars = async (page: Page) => (await watchBars(analyser(page)))[0];
/** Height of one bar: the highest over 0.3 s, because the line of the settings may hide a segment. */
const heightOf = async (page: Page, hz: number) =>
  Math.max(...(await watchBars(analyser(page), 300)).map(({ heights }) => heights[barOf(hz)]));
const expectEmpty = (page: Page, limit = EMPTY_LIMIT) =>
  expect
    .poll(
      async () => {
        const { heights, peaks } = await lastBars(page);
        return Math.max(...heights, ...peaks);
      },
      { message: "empty bars, without peaks", ...limit },
    )
    .toBe(0);

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-001 [P1] E08-REQ-44 Mono plays both channels on each side", async ({ page }) => {
  await listen(page, [[1_000, 0.2]], [[3_000, 0.2]]);
  await expect(button(page, "Mono")).toHaveAttribute("aria-pressed", "false");
  await steadyLevels(page, [1_000]);
  const [[left]] = await hearTones(page, [1_000]);
  const separated = async () => {
    const [[a, b], [c, d]] = await hearTones(page, [1_000, 3_000]);
    return a - c > 20 && d - b > 20;
  };
  expect(await separated()).toBe(true);

  await button(page, "Mono").click();
  await expect(button(page, "Mono")).toHaveAttribute("aria-pressed", "true");
  // The average of both channels: each tone loses half of its level, 6 dB.
  await expect
    .poll(
      async () =>
        Math.max(
          ...(await hearTones(page, [1_000, 3_000])).flat().map((db) => Math.abs(db - (left - 6.02))),
        ),
      { message: "both tones, at the same level on each side", ...SETTING_LIMIT },
    )
    .toBeLessThanOrEqual(SAME_DB);

  await button(page, "Mono").click();
  await expect.poll(separated, SETTING_LIMIT).toBe(true);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-002 [P1] E08-REQ-45 MONO takes the place of STEREO", async ({ page }) => {
  const backend = await listen(page, null);
  await expect(lamp(page, "STEREO")).toBeVisible();
  await expect(lamp(page, "MONO")).toBeHidden();
  await button(page, "Mono").click();
  await expect(lamp(page, "MONO")).toBeVisible();
  await expect(lamp(page, "STEREO")).toBeHidden();

  backend.setState({ stereo: false });
  await page.waitForTimeout(300);
  await expect(lamp(page, "MONO"), "whatever the station").toBeVisible();
  await button(page, "Mono").click();
  await expect(lamp(page, "MONO")).toBeHidden();
  await expect(lamp(page, "STEREO"), "the station is not in stereo").toBeHidden();
  backend.setState({ stereo: true });
  await expect(lamp(page, "STEREO")).toBeVisible();
});

for (const [id, requirement, name, hz] of [
  ["003", "E08-REQ-46", "Graves", 60],
  ["004", "E08-REQ-47", "Aigus", 12_000],
] as const) {
  // red: the sound settings are not implemented yet
  test.skip(`8.5-COMP-${id} [P1] ${requirement} ${name} changes ${hz} Hz and not 1 kHz`, async ({
    page,
  }) => {
    const tones = [hz, 1_000];
    await listen(page, [[hz, 0.1], [1_000, 0.1]]);
    await expect(slider(page, name)).toBeVisible();
    expect(await valueOf(page, name)).toBe(0);
    const [before, middle] = await steadyLevels(page, tones);
    for (const [key, value, text, sign] of [
      ["End", 10, "+10 dB", 1],
      ["Home", -10, "-10 dB", -1],
    ] as const) {
      await slider(page, name).press(key);
      expect(await valueOf(page, name)).toBe(value);
      await expect(shown(page, text)).toBeVisible();
      await expect
        .poll(async () => sign * ((await hearTones(page, tones))[0][0] - before), {
          message: `${hz} Hz at ${text}`,
          ...SETTING_LIMIT,
        })
        .toBeGreaterThan(CLEARLY_DB);
      const [, now] = await steadyLevels(page, tones);
      expect(Math.abs(now - middle), `1 kHz at ${text}`).toBeLessThanOrEqual(SAME_DB);
    }
    await slider(page, name).press("ArrowRight");
    expect(await valueOf(page, name), "steps of 1").toBe(-9);
  });
}

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-005 [P1] E08-REQ-48 a double click puts one setting back to 0 dB", async ({
  page,
}) => {
  await listen(page, [[60, 0.1], [12_000, 0.1]]);
  await expect(slider(page, "Graves")).toBeVisible();
  const before = await steadyLevels(page, [60, 12_000]);
  await slider(page, "Graves").press("End");
  await slider(page, "Aigus").press("Home");
  await slider(page, "Graves").dblclick();
  await expectSettings(page, { ...START, treble: -10 });
  await expect(shown(page, "0 dB")).toBeVisible();
  await expect(shown(page, "-10 dB")).toBeVisible();
  await slider(page, "Aigus").dblclick();
  await expectSettings(page, START);
  await expect
    .poll(
      async () => {
        const [now] = await hearTones(page, [60, 12_000]);
        return Math.max(...now.map((level, i) => Math.abs(level - before[i])));
      },
      { message: "the sound of the start", ...SETTING_LIMIT },
    )
    .toBeLessThanOrEqual(SAME_DB);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-006 [P1] E08-REQ-49 the five settings are there after a reload", async ({ page }) => {
  await listen(page, [[60, 0.1]], [[12_000, 0.1]]);
  await expect(slider(page, "Graves")).toBeVisible();
  await expectSettings(page, START);
  for (const name of ["Graves", "Graves", "Graves"] as const)
    await slider(page, name).press("ArrowRight");
  for (const name of ["Aigus", "Aigus"] as const) await slider(page, name).press("ArrowLeft");
  await slider(page, "Volume").press("End");
  await slider(page, "Volume").press("ArrowLeft");
  await button(page, "Muet").click();
  await button(page, "Mono").click();
  const chosen = { volume: 99, bass: 3, treble: -2, muted: true, mono: true };
  await expectSettings(page, chosen);
  await expect(shown(page, "+3 dB")).toBeVisible();
  await expect(shown(page, "-2 dB")).toBeVisible();
  expect(JSON.parse((await page.evaluate((key) => localStorage.getItem(key), STORE))!)).toEqual(
    chosen,
  );

  await page.reload();
  await expect(slider(page, "Graves")).toBeVisible();
  await expectSettings(page, chosen);
  await expect(lamp(page, "MUET")).toBeVisible();
  await expect(lamp(page, "MONO")).toBeVisible();
  // The sound follows them too, not only the controls.
  await expect.poll(async () => (await lastBars(page)).heights[barOf(60)], SETTING_LIMIT).toBeGreaterThan(0);
  expect(Math.max(...(await hearTones(page, [60, 12_000])).flat()), "muted").toBeLessThan(-80);
  await button(page, "Muet").click();
  await expect
    .poll(
      async () => {
        const [[left], [right]] = await hearTones(page, [60]);
        return left > -60 && Math.abs(left - right) <= SAME_DB;
      },
      { message: "mono sound", ...SETTING_LIMIT },
    )
    .toBe(true);
});

for (const [what, stored, expected] of [
  ["a cut text", '{"volume": 30', START],
  ["null", "null", START],
  ["a list", "[30, 2, 3, true, true]", START],
  [
    "wrong fields among right ones",
    '{"volume": 30, "bass": 11, "treble": "3", "muted": 1, "mono": true}',
    { ...START, volume: 30, mono: true },
  ],
  [
    "missing and fractional fields",
    '{"volume": -1, "bass": -10, "treble": 2.5, "muted": true}',
    { ...START, bass: -10, muted: true },
  ],
] as const) {
  // red: the sound settings are not implemented yet
  test.skip(`8.5-COMP-007 [P1] E08-REQ-49 the page opens with ${what} in its memory`, async ({ page }) => {
    await page.addInitScript(([key, value]) => localStorage.setItem(key, value), [STORE, stored]);
    await listen(page, null);
    await expect(slider(page, "Graves")).toBeVisible();
    await expectSettings(page, expected);
  });
}

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-008 [P1] E08-REQ-49 a page that is already open keeps its settings", async ({
  page,
}) => {
  await listen(page, null);
  await expect(slider(page, "Graves")).toBeVisible();
  const other = await page.context().newPage();
  await MockBackend.start(other, { ...RADIO });
  await expectSettings(other, START);
  await slider(page, "Graves").press("End");
  await button(page, "Mono").click();
  await other.waitForTimeout(500);
  await expectSettings(other, START);
  await other.reload();
  await expect(slider(other, "Graves")).toBeVisible();
  await expectSettings(other, { ...START, bass: 10, mono: true });
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-009 [P1] E08-REQ-50 each sound raises its own bar, from left to right", async ({
  page,
}) => {
  const backend = await listen(page, [[100, 0.2]]);
  await expect(analyser(page)).toBeVisible();
  for (const hz of [100, 1_000, 10_000]) {
    backend.play([[hz, 0.2]]);
    await expect
      .poll(
        async () => {
          const { heights } = await lastBars(page);
          const others = heights.filter((_, bar) => Math.abs(bar - barOf(hz)) > 2);
          return heights[barOf(hz)] - Math.max(...others);
        },
        { message: `bar of ${hz} Hz above the others`, ...SETTING_LIMIT },
      )
      .toBeGreaterThanOrEqual(5);
    const { heights } = await lastBars(page);
    expect(heights[barOf(hz)], "the highest of all").toBe(Math.max(...heights));
  }
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-010 [P1] E08-REQ-51 the peak stays above, then comes down", async ({ page }) => {
  const bar = barOf(1_000);
  // Loud enough to hold the peak above the line of the settings, which could hide it.
  const backend = await listen(page, [[1_000, 0.9]]);
  await expect(analyser(page)).toBeVisible();
  await expect.poll(() => heightOf(page, 1_000), SETTING_LIMIT).toBeGreaterThanOrEqual(8);
  await page.waitForTimeout(500);
  const top = await heightOf(page, 1_000);
  const watched = watchBars(analyser(page), 4_500);
  await page.waitForTimeout(200);
  backend.play([[1_000, 0.003]]); // 50 dB lower
  const seen = await watched;
  // A segment hidden by the line of the settings shows no peak for a moment: it is left out.
  const falling = seen
    .map(({ at, heights, peaks }) => ({ at, height: heights[bar], peak: peaks[bar] }))
    .filter(({ peak }) => peak > 0);
  expect(falling.length, "pictures with a peak").toBeGreaterThan(5);
  const gaps = falling.map(({ height, peak }) => peak - height);
  expect(Math.max(...gaps), "segments between the bar and its peak").toBeGreaterThanOrEqual(3);
  falling.forEach(({ peak }, i) => {
    if (i) expect(peak, "the peak only comes down").toBeLessThanOrEqual(falling[i - 1].peak);
  });
  // Speed between the first picture of a high row and the first picture of a low one.
  const [high, low] = [top - 2, top - 8];
  const reached = (row: number) => falling.find(({ peak }) => peak <= row)!;
  expect(reached(low), "the peak comes down").toBeTruthy();
  const [from, to] = [reached(high), reached(low)];
  const speed = ((from.peak - to.peak) * SEGMENT_DB) / ((to.at - from.at) / 1000);
  expect(speed, "dB per second, about 27").toBeGreaterThan(18);
  expect(speed, "dB per second, about 27").toBeLessThan(40);
  const { heights, peaks } = seen.at(-1)!;
  expect(peaks[bar] - heights[bar], "the peak is back on its bar").toBeLessThanOrEqual(1);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-011 [P1] E08-REQ-52 the bars follow Graves, and neither Muet nor Volume", async ({
  page,
}) => {
  await listen(page, [[60, 0.1], [3_000, 0.1]]);
  await expect(analyser(page)).toBeVisible();
  await expect.poll(() => heightOf(page, 60), SETTING_LIMIT).toBeGreaterThan(3);
  await page.waitForTimeout(1_000);
  const heights = async () => [await heightOf(page, 60), await heightOf(page, 3_000)];
  const before = await heights();
  const silent = () =>
    expect
      .poll(async () => Math.max(...(await hearTones(page, [60, 3_000])).flat()), SETTING_LIMIT)
      .toBeLessThan(-80);
  const expectSame = async (what: string) => {
    const now = await heights();
    now.forEach((height, i) =>
      expect(Math.abs(height - before[i]), `segments, ${what}`).toBeLessThanOrEqual(1),
    );
  };
  await button(page, "Muet").click();
  await silent();
  await expectSame("muted");
  await button(page, "Muet").click();
  await slider(page, "Volume").press("Home");
  await silent();
  await expectSame("without volume");
  await slider(page, "Graves").press("End"); // 10 dB are 2.7 segments
  await expect.poll(() => heightOf(page, 60), SETTING_LIMIT).toBeGreaterThanOrEqual(before[0] + 2);
  expect(Math.abs((await heightOf(page, 3_000)) - before[1])).toBeLessThanOrEqual(1);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-012 [P1] E08-REQ-53 no bar without any sound", async ({ page }) => {
  const backend = await listen(page, [[1_000, 0.5]]);
  await expect(analyser(page)).toBeVisible();
  await expect.poll(() => heightOf(page, 1_000), SETTING_LIMIT).toBeGreaterThan(3);
  backend.play(null);
  await expectEmpty(page);
  await page.waitForTimeout(500);
  await expectEmpty(page);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-013 [P1] E08-REQ-53 no bar while the browser blocks the sound", async ({ page }) => {
  await blockSound(page);
  await listen(page, [[1_000, 0.5]]);
  await expect(button(page, LISTEN)).toBeVisible();
  await expect(analyser(page)).toBeVisible();
  await expectEmpty(page);
  await button(page, LISTEN).click();
  await expect.poll(() => heightOf(page, 1_000), SETTING_LIMIT).toBeGreaterThan(3);
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-014 [P1] E08-REQ-54 the line shows Graves on the left and Aigus on the right", async ({
  page,
}) => {
  await listen(page, null); // it shows without any sound
  await expect(analyser(page)).toBeVisible();
  const places = [1, 14, 26];
  const line = () => toneLine(analyser(page), places);
  await expect.poll(async () => (await line()).every(Number.isFinite), SETTING_LIMIT).toBe(true);
  const flat = await line();
  expect(Math.max(...flat) - Math.min(...flat), "flat").toBeLessThanOrEqual(0.02);

  const expectMoves = (signs: number[], what: string) =>
    expect
      .poll(
        async () =>
          (await line()).map((height, i) => {
            const move = height - flat[i];
            return Math.abs(move) <= 0.03 ? 0 : Math.abs(move) >= 0.05 ? Math.sign(move) : move;
          }),
        { message: what, ...SETTING_LIMIT },
      )
      .toEqual(signs);
  await slider(page, "Graves").press("End");
  await expectMoves([1, 0, 0], "Graves +10");
  await slider(page, "Graves").press("Home");
  await expectMoves([-1, 0, 0], "Graves -10");
  await slider(page, "Aigus").press("End");
  await expectMoves([-1, 0, 1], "Graves -10, Aigus +10");
  await slider(page, "Graves").dblclick();
  await slider(page, "Aigus").press("Home");
  await expectMoves([0, 0, -1], "Aigus -10");
});

// red: the sound settings are not implemented yet
test.skip("8.5-COMP-015 [P1] E08-REQ-55 the whole tab shows without scrolling", async ({ page }) => {
  await listen(page, null);
  await expect(analyser(page)).toBeVisible();
  const seen = [
    analyser(page),
    slider(page, "Volume"),
    slider(page, "Graves"),
    slider(page, "Aigus"),
    button(page, "Muet"),
    button(page, "Mono"),
    page.getByRole("textbox", { name: "Fréquence de la station en MHz", exact: true }),
    page.getByRole("slider", { name: /gain/i }),
    page.getByRole("img", { name: "100.0 MHz", exact: true }),
    page.getByRole("group", { name: "Nom de la station", exact: true }),
    page.getByRole("group", { name: "Échelle FM", exact: true }),
    page.getByRole("img", { name: "Spectrogramme de la radio", exact: true }),
  ];
  for (const element of seen) await expect(element).toBeInViewport({ ratio: 1 });
  const picture = (await seen.at(-1)!.boundingBox())!;
  expect(picture.height).toBeGreaterThanOrEqual(170);
  const size = await page.evaluate(() => {
    const { scrollHeight, scrollWidth } = document.documentElement;
    return [scrollWidth, scrollHeight];
  });
  expect(size[0]).toBeLessThanOrEqual(VIEWPORT.width);
  expect(size[1]).toBeLessThanOrEqual(VIEWPORT.height);
  // Nothing is drawn over the analyser, and no text leaves the screen.
  const box = (await analyser(page).boundingBox())!;
  expect(box.width, "one bar needs some room").toBeGreaterThanOrEqual(4 * BARS);
  for (const { text, left, right, top, bottom } of await visibleTexts(page)) {
    expect(right, text).toBeLessThanOrEqual(VIEWPORT.width);
    expect(bottom, text).toBeLessThanOrEqual(VIEWPORT.height);
    const over =
      left < box.x + box.width - 1 && right > box.x + 1 && top < box.y + box.height - 1 && bottom > box.y + 1;
    expect(over, `"${text}" over the analyser`).toBe(false);
  }
});

for (const problem of ["the link is lost", "the SDR is missing"] as const) {
  // red: the sound settings are not implemented yet
  test.skip(`8.5-COMP-016 [P1] contract: the sound settings still work while ${problem}`, async ({
    page,
  }) => {
    const backend = await listen(page, null);
    await button(page, "Mono").click();
    await expect(lamp(page, "MONO")).toBeVisible();
    if (problem === "the link is lost") await backend.cutLink(page);
    else backend.setState({ error: { code: "absent", message: "SDR not found" } });
    await expect(
      shown(page, problem === "the link is lost" ? LOST_MESSAGE : "SDR not found"),
    ).toBeVisible({ timeout: 6_000 });
    await expect(lamp(page, "MONO"), "every lamp is out").toBeHidden();
    await slider(page, "Graves").press("End");
    await slider(page, "Aigus").press("Home");
    await button(page, "Mono").click();
    await expectSettings(page, { ...START, bass: 10, treble: -10 });
  });
}

// red: the sound settings are not implemented yet
test.skip("8.5-E2E-001 [P1] E08-REQ-44 E08-REQ-45 E08-REQ-50 E08-REQ-53 a real backend, and an SDR that leaves", async ({
  page,
}) => {
  const backend = new Backend(await freePort(), undefined, STATION);
  try {
    await backend.start();
    await tapLoudspeakers(page.context());
    await page.goto(`http://localhost:${backend.port}/`);
    await expect(shown(page, "Source simulée")).toBeVisible();
    await page.getByRole("tab", { name: "Radio", exact: true }).click();
    // The station plays 1 kHz on the left and 3 kHz on the right.
    await expect(lamp(page, "STEREO")).toBeVisible(SETTING_LIMIT);
    await button(page, "Mono").click();
    await expect(lamp(page, "MONO")).toBeVisible();
    await expect(lamp(page, "STEREO")).toBeHidden();
    await expect
      .poll(
        async () => {
          const [left, right] = await hearTones(page, [1_000, 3_000]);
          return Math.min(...left) > -60 && left.every((db, i) => Math.abs(db - right[i]) <= SAME_DB);
        },
        { message: "both tones on each side", ...SETTING_LIMIT },
      )
      .toBe(true);
    const bars = async () => {
      const { heights } = await lastBars(page);
      return Math.min(heights[barOf(1_000)], heights[barOf(3_000)]);
    };
    await expect.poll(bars, SETTING_LIMIT).toBeGreaterThan(3);
    backend.command("unplug");
    await expect(shown(page, "SDR not found")).toBeVisible({ timeout: 6_000 });
    await expectEmpty(page);
    backend.command("plug");
    await expect.poll(bars, RETURN_LIMIT).toBeGreaterThan(3);
    await expect(lamp(page, "MONO"), "the setting stays").toBeVisible();
  } finally {
    await backend.stop();
  }
});
