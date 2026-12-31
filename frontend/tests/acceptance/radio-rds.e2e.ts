// Epic 8, story 3: the name and the text of the station (RDS) in the Radio tab.

import { expect, type Page, test, type WebSocket } from "@playwright/test";
import { Backend, freePort, LOST_MESSAGE, PLAIN_HOST, Relay } from "./harness";

test.use({
  actionTimeout: 5_000,
  viewport: { width: 1280, height: 720 },
  launchOptions: { args: [`--host-resolver-rules=MAP ${PLAIN_HOST} 127.0.0.1`] },
});

const STATION = "serve_with_test_station.py";
const NAME = "SDR LAB";
const TEXT = "Les tests de SDR Lab envoient ce texte de 64 caracteres, entier.";
const OTHER_TEXT = "Voici un second message, aussi long, dont chaque partie differe!";
const WAITING = "En attente du nom de la station…";
const OUT_OF_BAND = "Une station FM va de 87,5 à 108 MHz.";
// Awkward on purpose: the page must show it as it is.
const DRIVER_MESSAGE = '<LIBUSB_ERROR_PIPE (-9)>: "Pipe error" é & 100 %';
// No requirement gives a delay: these limits only stop a test.
const RDS_LIMIT = { timeout: 20_000 };
const SETTING_LIMIT = { timeout: 3_000 };
const FAILURE_LIMIT = { timeout: 6_000 };
const RETURN_LIMIT = { timeout: 30_000 };

const stationName = (page: Page) =>
  page.getByRole("group", { name: "Nom de la station", exact: true });
const stationText = (page: Page) =>
  page.getByRole("group", { name: "Texte de la station", exact: true });
const frequency = (page: Page, mhz: string) =>
  page.getByRole("img", { name: `${mhz} MHz`, exact: true });
const shown = (page: Page, text: string) => page.getByText(text, { exact: true });

const broadcast = (backend: Backend, fields: Record<string, unknown> | null) =>
  backend.command(`rds ${JSON.stringify(fields)}`);

async function choose(page: Page, text: string): Promise<void> {
  const field = page.getByRole("textbox", { name: "Fréquence de la station en MHz", exact: true });
  await field.fill(text);
  await field.press("Enter");
}

/** Run on the test station at 100 MHz, with the Radio tab open. */
async function withRadio(
  page: Page,
  rds: Record<string, unknown> | null,
  run: (backend: Backend) => Promise<void>,
  ports?: { port: number; browserPort: number },
): Promise<void> {
  const port = ports?.port ?? (await freePort());
  const browserPort = ports?.browserPort ?? port;
  const backend = new Backend(port, browserPort, STATION);
  try {
    await backend.start();
    if (rds) broadcast(backend, rds);
    await page.goto(`http://${PLAIN_HOST}:${browserPort}/`);
    await expect(shown(page, "Source simulée")).toBeVisible();
    await page.getByRole("tab", { name: "Radio", exact: true }).click();
    await expect(frequency(page, "100.0")).toBeVisible(SETTING_LIMIT);
    await run(backend);
  } finally {
    await backend.stop();
  }
}

/** Note every name and every text that the page shows from now on; "" when there is none. */
async function record(page: Page): Promise<() => Promise<{ names: string[]; texts: string[] }>> {
  await page.evaluate(() => {
    const seen = { names: [] as string[], texts: [] as string[] };
    const note = (list: string[], label: string) => {
      const group = [...document.querySelectorAll("[role=group], fieldset")].find((element) => {
        const id = element.getAttribute("aria-labelledby");
        const named = id ? document.getElementById(id)?.textContent : element.ariaLabel;
        return named?.trim() === label;
      });
      const text = group?.textContent?.trim() ?? "";
      if (list.at(-1) !== text) list.push(text);
    };
    const look = () => {
      note(seen.names, "Nom de la station");
      note(seen.texts, "Texte de la station");
    };
    look();
    new MutationObserver(look).observe(document.body, {
      subtree: true,
      childList: true,
      characterData: true,
      attributes: true,
    });
    Object.assign(window, { seen });
  });
  return () =>
    page.evaluate(
      () => (window as unknown as { seen: { names: string[]; texts: string[] } }).seen,
    );
}

/** Numbers of the sound packets that the page receives, with their time in ms. */
function listenToPackets(page: Page): { number: number; at: number }[] {
  const packets: { number: number; at: number }[] = [];
  page.on("websocket", (socket: WebSocket) => {
    if (new URL(socket.url()).pathname !== "/ws/audio") return;
    socket.on("framereceived", ({ payload }) => {
      if (typeof payload === "string") return;
      packets.push({ number: payload.readUInt32LE(4), at: Date.now() });
    });
  });
  return packets;
}

// red: the RDS is not implemented yet
test.skip("8.3-E2E-001 [P1] E08-REQ-29 E08-REQ-30 the display shows the name, then the text below", async ({
  page,
}) => {
  await withRadio(page, null, async (backend) => {
    await expect(stationName(page)).toHaveText(WAITING);
    await expect(stationText(page)).toHaveText("");
    broadcast(backend, { name: NAME, text: "Bonjour a tous\r" });
    await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
    await expect(stationText(page)).toHaveText("Bonjour a tous", RDS_LIMIT);
    await expect(shown(page, WAITING)).toBeHidden();
    const name = (await stationName(page).boundingBox())!;
    const text = (await stationText(page).boundingBox())!;
    expect(text.y).toBeGreaterThanOrEqual(name.y + name.height);
  });
});

// red: the RDS is not implemented yet
test.skip("8.3-E2E-002 [P1] E08-REQ-30 a text of 64 characters, then the next one alone", async ({
  page,
}) => {
  await withRadio(page, { name: NAME }, async (backend) => {
    await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
    const recorded = await record(page);
    broadcast(backend, { name: NAME, text: TEXT });
    await expect(stationText(page)).toHaveText(TEXT, RDS_LIMIT);
    // The longest text fits: nothing is cut, and the page does not scroll.
    const overflow = await stationText(page).evaluate((text) => {
      const root = document.scrollingElement!;
      return [
        text.scrollWidth - text.clientWidth,
        root.scrollWidth - root.clientWidth,
        root.scrollHeight - root.clientHeight,
      ];
    });
    expect(Math.max(...overflow)).toBeLessThanOrEqual(0);

    broadcast(backend, { name: NAME, text: OTHER_TEXT, text_flag: true });
    await expect(stationText(page)).toHaveText(OTHER_TEXT, RDS_LIMIT);
    await page.waitForTimeout(3_000);
    expect(await recorded()).toEqual({ names: [NAME], texts: ["", TEXT, OTHER_TEXT] });
  });
});

// red: the RDS is not implemented yet
test.skip("8.3-E2E-003 [P1] E08-REQ-31 nothing of the former station comes back", async ({ page }) => {
  await withRadio(page, { name: NAME, text: "Bonjour a tous\r" }, async (backend) => {
    backend.command("plain 99000000"); // the same band: the former station is still received
    await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
    await expect(stationText(page)).toHaveText("Bonjour a tous", RDS_LIMIT);
    const recorded = await record(page);
    await choose(page, "99");
    await expect(frequency(page, "99.0")).toBeVisible(SETTING_LIMIT);
    await expect(stationName(page)).toHaveText(WAITING, SETTING_LIMIT);
    await expect(stationText(page)).toHaveText("");
    await page.waitForTimeout(10_000);
    expect(await recorded()).toEqual({ names: [NAME, WAITING], texts: ["Bonjour a tous", ""] });
  });
});

// red: the RDS is not implemented yet
test.skip("8.3-E2E-004 [P1] E08-REQ-32 a station without RDS plays for 30 s", async ({ page }) => {
  const packets = listenToPackets(page);
  await withRadio(page, null, async () => {
    await expect(stationName(page)).toHaveText(WAITING);
    await expect.poll(() => packets.length, SETTING_LIMIT).toBeGreaterThan(10);
    const recorded = await record(page);
    const first = packets.length;
    await page.waitForTimeout(30_000);
    const heard = packets.slice(first - 1);
    expect(await recorded()).toEqual({ names: [WAITING], texts: [""] });
    // 20 packets per second, one after the other.
    expect(heard.length).toBeGreaterThanOrEqual(590);
    expect(heard.slice(1).filter(({ number }, i) => number !== heard[i].number + 1)).toEqual([]);
    const waits = heard.slice(1).map(({ at }, i) => at - heard[i].at);
    // The page keeps 300 ms of sound ahead: a longer wait would be heard.
    expect(Math.max(...waits)).toBeLessThan(300);
  });
});

// red: the RDS is not implemented yet
test.skip("8.3-E2E-005 [P1] E08-REQ-29 E08-REQ-30 a refused station hides the text, not the name", async ({
  page,
}) => {
  await withRadio(page, { name: NAME, text: "Bonjour a tous\r" }, async () => {
    await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
    await expect(shown(page, "Bonjour a tous")).toBeVisible(RDS_LIMIT);
    await choose(page, "87.4");
    await expect(shown(page, OUT_OF_BAND)).toBeVisible(SETTING_LIMIT);
    await expect(shown(page, "Bonjour a tous")).toBeHidden();
    await expect(stationName(page)).toHaveText(NAME);
    await choose(page, "100"); // the same station: nothing is received again
    await expect(shown(page, OUT_OF_BAND)).toBeHidden(SETTING_LIMIT);
    await expect(stationText(page)).toHaveText("Bonjour a tous", { timeout: 500 });
    await expect(stationName(page)).toHaveText(NAME, { timeout: 500 });
  });
});

for (const [command, cause] of [
  ["unplug", "SDR not found"],
  [`fail ${DRIVER_MESSAGE}`, DRIVER_MESSAGE],
] as const) {
  // red: the RDS is not implemented yet
  test.skip(`8.3-E2E-006 [P1] E08-REQ-29 a failure takes the place of the name: ${command.split(" ")[0]}`, async ({
    page,
  }) => {
    await withRadio(page, { name: NAME, text: "Bonjour a tous\r" }, async (backend) => {
      await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
      await expect(stationText(page)).toHaveText("Bonjour a tous", RDS_LIMIT);
      backend.command(command);
      await expect(shown(page, cause)).toBeVisible(FAILURE_LIMIT);
      await expect(stationName(page)).toHaveCount(0);
      await expect(stationText(page)).toHaveCount(0);
      backend.command("plug");
      await expect(stationName(page)).toHaveText(NAME, RETURN_LIMIT);
      await expect(stationText(page)).toHaveText("Bonjour a tous", RETURN_LIMIT);
      await expect(shown(page, cause)).toBeHidden();
    });
  });
}

// red: the RDS is not implemented yet
test.skip("8.3-E2E-007 [P1] E08-REQ-29 a lost link takes the place of the name", async ({ page }) => {
  const ports = { port: await freePort(), browserPort: await freePort() };
  const relay = new Relay(ports.browserPort, ports.port);
  await relay.start();
  try {
    await withRadio(
      page,
      { name: NAME, text: "Bonjour a tous\r" },
      async () => {
        await expect(stationName(page)).toHaveText(NAME, RDS_LIMIT);
        relay.freeze();
        await expect(shown(page, LOST_MESSAGE)).toBeVisible(FAILURE_LIMIT);
        await expect(stationName(page)).toHaveCount(0);
        await expect(stationText(page)).toHaveCount(0);
        relay.thaw();
        await expect(stationName(page)).toHaveText(NAME, RETURN_LIMIT);
        await expect(shown(page, LOST_MESSAGE)).toBeHidden();
      },
      ports,
    );
  } finally {
    relay.stop();
  }
});
