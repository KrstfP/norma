// Line gaps while the gain keeps moving, for two builds of the interface at the same time, with a
// separate process that detects pauses of the machine.
// Usage: node <this file> <repository root> <old dist> <new dist> <seconds>
import { spawn } from "node:child_process";
import { createRequire } from "node:module";
const [root, oldDist, newDist, seconds] = process.argv.slice(2);
const { chromium } = createRequire(`${root}/frontend/package.json`)("@playwright/test");
const now = () => performance.timeOrigin + performance.now();
const pauses = [];
const watcher = spawn(process.execPath, ["-e", `
  const now = () => performance.timeOrigin + performance.now();
  let last = now(); setInterval(() => { const t = now(); if (t - last > 60) console.log(last + " " + (t - last)); last = t; }, 5);`]);
watcher.stdout.on("data", (d) => String(d).trim().split("\n").forEach((l) => pauses.push(l.split(" ").map(Number))));
const origin = now();
async function run(name, dist, port) {
  const app = spawn(`${root}/backend/.venv/bin/python`, ["-m", "sdrlab"], { cwd: root, stdio: "ignore",
    env: { ...process.env, SDRLAB_PORT: port, SDRLAB_ALLOWED_HOSTS: `localhost:${port}`, SDRLAB_STATIC_DIR: dist } });
  const browser = await chromium.launch();
  try {
    while (!(await fetch(`http://localhost:${port}/`).then((r) => r.ok, () => false))) await new Promise((r) => setTimeout(r, 50));
    const page = await browser.newPage({ viewport: { width: 1280, height: 720 } });
    const times = []; const sent = [];
    page.on("websocket", (s) => s.on("framereceived", ({ payload }) => { if (typeof payload !== "string") times.push(now()); }));
    page.on("request", (r) => { if (r.method() === "PATCH") sent.push(now()); });
    await page.goto(`http://localhost:${port}/`);
    await page.getByText("Source simulée").waitFor();
    const track = await page.locator('[data-slot="slider"]').first().boundingBox();
    const y = track.y + track.height / 2;
    await page.mouse.move(track.x + 10, y); await page.mouse.down();
    const start = now();
    for (let i = 0; now() - start < seconds * 1000; i++) { await page.mouse.move(track.x + 10 + 60 * (1 + Math.sin(i / 5)), y); await page.waitForTimeout(15); }
    await page.mouse.up();
    const kept = times.filter((t) => t >= start);
    const gaps = kept.slice(1).map((t, i) => [kept[i], t - kept[i]]);
    const sorted = gaps.map(([, g]) => g).sort((a, b) => a - b);
    return `${name}: ${kept.length} lines, ${sent.length} commands, gap p50 ${sorted[sorted.length >> 1].toFixed(0)} p99 ${sorted[Math.floor(sorted.length * 0.99)].toFixed(0)} max ${sorted.at(-1).toFixed(0)} ms; over 250 ms: ` +
      gaps.filter(([, g]) => g > 250).map(([t, g]) => `${g.toFixed(0)} at ${((t - origin) / 1000).toFixed(2)} s`).join(", ");
  } finally { await browser.close(); app.kill(); }
}
const results = await Promise.all([run("before story 4", oldDist, 8131), run("story 4", newDist, 8132)]);
watcher.kill();
console.log(results.join("\n"));
console.log("pauses of the machine over 60 ms:", pauses.map(([t, d]) => `${d.toFixed(0)} at ${((t - origin) / 1000).toFixed(2)} s`).join(", ") || "none");
