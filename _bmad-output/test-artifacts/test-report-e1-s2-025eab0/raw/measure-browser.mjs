// Story 2 in a browser with the real backend. Run from the repository root: node <this file>
import { createRequire } from "node:module";
import { spawn } from "node:child_process";
import path from "node:path";
const root = process.cwd(), out = import.meta.dirname, PORT = 8765;
const { chromium } = createRequire(root + "/frontend/package.json")("@playwright/test");
const server = spawn(root + "/backend/.venv/bin/python", ["-m", "sdrlab"], {
  stdio: ["ignore", "pipe", "inherit"],
  env: { ...process.env, SDRLAB_PORT: PORT, SDRLAB_ALLOWED_HOSTS: `localhost:${PORT}`, SDRLAB_STATIC_DIR: root + "/frontend/dist" },
});
let journal = ""; server.stdout.on("data", (d) => (journal += d));
let failed = 0;
const check = (name, ok, info = "") => { if (!ok) failed++; console.log(`${ok ? "OK  " : "FAIL"} ${name} ${info}`); };
const url = `http://localhost:${PORT}/`;
while (!(await fetch(url).then((r) => r.ok, () => false))) await new Promise((r) => setTimeout(r, 100));
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  const problems = []; page.on("pageerror", (e) => problems.push(e.message));
  // One row of the spectrogram: strongest column near a point, its brightness, unknown columns.
  await page.addInitScript(() => {
    window.row = (y) => {
      const c = document.querySelector('[aria-label="Spectrogramme"]');
      const d = c.getContext("2d").getImageData(0, y, 2048, 1).data;
      const sum = (x) => d[4 * x] + d[4 * x + 1] + d[4 * x + 2];
      return {
        near: (x, w = 20) => { let b = x - w; for (let i = x - w; i <= x + w; i++) if (sum(i) > sum(b)) b = i; return { at: b, sum: sum(b) }; },
        max: Math.max(...Array.from({ length: 2048 }, (_, x) => sum(x))),
        unknown: Array.from({ length: 2048 }, (_, x) => x).filter((x) => sum(x) === 0),
      };
    };
    window.carriers = (y, centre) => [99.7, 100.6].every((f) => { const x = 1024 + Math.round((f - centre) * 2048 / 2.4); const n = row(y).near(x); return Math.abs(n.at - x) <= 1 && n.sum > 200; });
  });
  await page.goto(url);
  const field = page.getByRole("textbox", { name: /fréquence/i }), slider = page.getByRole("slider", { name: /gain/i });
  const alert = page.getByText("Saturation : baisse le gain. Certains signaux affichés peuvent être faux.");
  const limit = page.getByText("Hors limites : la SDR couvre 24 à 1766 MHz.");
  const type = async (t) => { await field.fill(t); await field.press("Enter"); };
  const within = async (name, ms, wait) => { const t = performance.now(); const ok = await wait().then(() => true, (e) => (console.log(e.message.split("\n")[0]), false)); const d = performance.now() - t; check(name, ok && d < ms, `${d.toFixed(0)} ms (limit ${ms})`); };
  const fn = (f, a) => () => page.waitForFunction(f, a, { timeout: 4000 });
  await page.waitForFunction(() => row(30).max > 0);

  await type("100,3");
  await within("REQ-11 carriers in place on a new line, band 100.3", 1000, fn(() => carriers(0, 100.3) && row(0).unknown.length === 0));
  const old = await page.evaluate(() => { const u = row(25).unknown; return { ok: carriers(25, 100.3), n: u.length, first: u[0], last: u.at(-1) }; });
  check("REQ-13 old line: carriers in place, 256 black points on the right", old.ok && Math.abs(old.n - 256) <= 1 && old.last === 2047, JSON.stringify(old));

  for (const [label, target] of [["Spectrogramme", 99.7], ["Courbe de spectre", 99.1]]) {
    const b = await page.getByLabel(label).boundingBox();
    const y = b.y + b.height / 2;
    await page.mouse.move(b.x + 400, y); await page.mouse.down();
    await page.mouse.move(b.x + 400 + b.width / 4, y, { steps: 5 }); await page.mouse.up();
    await within(`REQ-12 drag of the ${label} by a quarter: field near ${target}, new line in place`, 1000, fn((t) => {
      const v = Number(document.querySelector("input").value.replace(",", "."));
      const x = 1024 + Math.round((99.7 - v) * 2048 / 2.4), n = row(0).near(x);
      return Math.abs(v - t) < 0.003 && Math.abs(n.at - x) <= 1 && n.sum > 200 && !document.querySelector('[aria-label="Spectrogramme"]').style.transform;
    }, target));
  }

  await type("200");
  await within("REQ-13 band 200 MHz: old lines all black", 1000, fn(() => row(0).unknown.length === 0 && row(25).unknown.length === 2048));
  const quiet = await page.evaluate(() => row(0).max);
  check("REQ-13 band 200 MHz: no carrier on the new line", quiet < 200, `max brightness ${quiet}`);

  for (const t of ["23,999", "1766,001"]) {
    await type(t);
    await within(`REQ-14 ${t} refused with the message`, 1000, () => limit.waitFor({ timeout: 4000 }));
    await page.waitForTimeout(300);
    check(`REQ-14 ${t}: field back to 200.000`, /^200[.,]000$/.test(await field.inputValue()));
    if (t === "23,999") {
      await slider.press("ArrowRight"); await page.waitForTimeout(500); await slider.press("ArrowLeft"); await page.waitForTimeout(500);
      check("REQ-14 the message stays after a gain change", await limit.isVisible());
    }
    // An accepted band change between the two refusals: the second message is a new one.
    const [ok, shown] = t === "23,999" ? ["24", /^24[.,]000$/] : ["1766", /^1766[.,]000$/];
    await type(ok);
    await within(`REQ-14 ${ok} accepted, message removed`, 1000, () => limit.waitFor({ state: "hidden", timeout: 4000 }));
    check(`REQ-14 ${ok} active`, shown.test(await field.inputValue()));
    if (t === "23,999") {
      const b = await page.getByLabel("Spectrogramme").boundingBox();
      await page.mouse.move(b.x + 400, b.y + 50); await page.mouse.down(); await page.mouse.move(b.x + 700, b.y + 50, { steps: 5 }); await page.mouse.up();
      await within("REQ-14 drag below 24 MHz refused with the message", 1000, () => limit.waitFor({ timeout: 4000 }));
      await page.waitForTimeout(300);
      check("REQ-14 drag refused: band and picture back", /^24[.,]000$/.test(await field.inputValue()) && await page.evaluate(() => !document.querySelector('[aria-label="Spectrogramme"]').style.transform));
      await type("200"); await limit.waitFor({ state: "hidden" });
    }
  }

  await type("100"); await page.waitForFunction(() => carriers(0, 100));
  const press = async (key, n) => { for (let i = 0; i < n; i++) await slider.press(key); };
  await press("ArrowRight", 6);
  await within("REQ-15 40.0 dB shown", 1000, () => page.getByText("40.0 dB", { exact: true }).waitFor({ timeout: 4000 }));
  await press("ArrowRight", 12);
  await page.getByText("64.0 dB", { exact: true }).waitFor(); await page.waitForTimeout(1500);
  check("REQ-17 64 dB: no alert", !(await alert.isVisible()));
  await press("ArrowRight", 4);
  await within("REQ-17 72 dB: alert", 2000, () => alert.waitFor({ timeout: 4000 }));
  await page.getByText("72.0 dB", { exact: true }).waitFor(); await page.waitForTimeout(700);
  const spur = () => page.evaluate(() => ({ f: row(0).near(256, 3).sum, side: row(0).near(230, 10).sum }));
  let s = await spur();
  check("REQ-16 72 dB: false signal at 99.1 MHz brighter than its surroundings", s.f > s.side + 50, JSON.stringify(s));
  await page.screenshot({ path: path.join(out, "screen-72db.png") });
  await press("ArrowLeft", 22);
  await within("REQ-17 28 dB: alert removed", 2000, () => alert.waitFor({ state: "hidden", timeout: 4000 }));
  await page.getByText("28.0 dB", { exact: true }).waitFor(); await page.waitForTimeout(700);
  s = await spur();
  check("REQ-16 28 dB: false signal gone from new lines", s.f < 200 && s.f < s.side + 50, JSON.stringify(s));
  await page.screenshot({ path: path.join(out, "screen-28db.png") });
  check("no error in the page", problems.length === 0, problems.join("; "));
  const events = journal.trim().split("\n").map((l) => JSON.parse(l).event);
  check("journal: no interruption, no loss", !events.some((e) => /interrupted|lost/.test(e)), events.join(","));
} finally { await browser.close(); server.kill(); }
console.log(`${failed} failure(s)`);
process.exitCode = failed ? 1 : 0;
