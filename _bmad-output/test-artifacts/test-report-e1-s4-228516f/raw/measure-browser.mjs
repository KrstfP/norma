// Story 4 values measured in a browser, on the real backend and the built interface.
// Usage, from the repository root: node <this file> <repository root> <output folder>
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
const [root, out] = process.argv.slice(2);
const { chromium } = createRequire(`${root}/frontend/package.json`)("@playwright/test");
const PORT = 8123;
let journal = "";
const start = async () => {
  const child = spawn(`${root}/backend/.venv/bin/python`, ["-m", "sdrlab"], {
    cwd: root,
    env: { ...process.env, SDRLAB_PORT: PORT, SDRLAB_ALLOWED_HOSTS: `localhost:${PORT}`, SDRLAB_STATIC_DIR: `${root}/frontend/dist` },
    stdio: ["ignore", "pipe", "ignore"],
  });
  child.stdout.on("data", (chunk) => (journal += chunk));
  while (!(await fetch(`http://localhost:${PORT}/`).then((r) => r.ok, () => false)))
    await new Promise((resolve) => setTimeout(resolve, 50));
  return child;
};
const stop = (child) => new Promise((resolve) => { child.once("exit", resolve); child.kill(); });
let backend = await start();
const browser = await chromium.launch();
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
  await page.goto(`http://localhost:${PORT}/`);
  const reading = page.getByRole("group", { name: "Lecture" });
  const palette = page.getByRole("combobox", { name: "Palette" });
  const curve = page.getByLabel("Courbe de spectre");
  const spectrogram = page.getByLabel("Spectrogramme");
  await page.getByText("Source simulée").waitFor();
  const hover = async (area, pixel, height = 0.5) => {
    const box = await area.boundingBox();
    await page.mouse.move(box.x + pixel + 0.5, box.y + height * box.height);
    await page.waitForTimeout(200);
  };
  for (const [name, area] of [["curve", curve], ["spectrogram", spectrogram]])
    for (const pixel of [0, 480, 960, 1279]) {
      await hover(area, pixel);
      console.log(`${name}, pixel ${pixel}: ${await reading.innerText()}`);
    }
  await page.waitForTimeout(32_000); // a full history: 600 lines at 20 per second
  await hover(spectrogram, 960, 0.98);
  for (const name of ["Viridis", "Classique SDR", "Gris", "Inferno"]) {
    // Time until the last row, the oldest line, has its new colour.
    await spectrogram.evaluate((canvas) => {
      const context = new OffscreenCanvas(1, 1).getContext("2d", { willReadFrequently: true });
      const color = () => {
        context.clearRect(0, 0, 1, 1);
        context.drawImage(canvas, 1536, canvas.height - 1, 1, 1, 0, 0, 1, 1);
        return context.getImageData(0, 0, 1, 1).data.join();
      };
      const before = color();
      window.recolored = new Promise((resolve) =>
        document.addEventListener("change", () => {
          const from = performance.now();
          const check = () => (color() === before ? requestAnimationFrame(check) : resolve({ ms: performance.now() - from, before, after: color() }));
          requestAnimationFrame(check);
        }, { capture: true, once: true }));
    });
    await palette.selectOption({ label: name });
    const { ms, before, after } = await page.evaluate(() => window.recolored);
    console.log(`${name}: last of 600 rows from ${before} to ${after} in ${ms.toFixed(0)} ms; reading ${await reading.innerText()}`);
  }
  await palette.selectOption({ label: "Viridis" });
  const gain = page.getByRole("slider", { name: /gain/i });
  for (let i = 0; i < 6; i++) { await gain.press("ArrowRight"); await page.waitForTimeout(150); }
  await page.getByText("40.0 dB", { exact: true }).waitFor();
  await page.waitForTimeout(500);
  console.log(`gain 40 dB, still mouse, bottom of the spectrogram: ${await reading.innerText()}`);
  await page.screenshot({ path: `${out}/screen-viridis.png` });
  console.log(`display_interrupted before the outage: ${journal.includes("display_interrupted")}`);
  await stop(backend);
  await page.getByText("Connexion au Raspberry Pi perdue").waitFor();
  console.log(`backend stopped: reading visible ${await reading.isVisible()}, palette disabled ${await palette.isDisabled()}`);
  backend = await start();
  await reading.waitFor({ state: "visible", timeout: 10_000 });
  await page.waitForTimeout(300);
  console.log(`backend restarted, still mouse: ${await reading.innerText()}`);
  await page.reload();
  await page.getByText("Source simulée").waitFor();
  console.log(`reloaded: palette ${await palette.locator("option:checked").innerText()}`);
} finally {
  await browser.close();
  await stop(backend);
}
