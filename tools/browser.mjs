import assert from "node:assert/strict";
import { createServer } from "node:http";
import { mkdir, readFile, writeFile } from "node:fs/promises";
import { performance } from "node:perf_hooks";
import { fileURLToPath } from "node:url";
import { chromium } from "../.runtime/browser/node_modules/playwright-core/index.mjs";

const root = new URL("../site/", import.meta.url);
const out = new URL("../evidence/", import.meta.url);
const allowed = {
  "index.html": "text/html", "case.html": "text/html", "styles.css": "text/css",
  "scenarios.mjs": "text/javascript", "app.mjs": "text/javascript", "evidence.json": "application/json",
};
const server = createServer(async (req, res) => {
  const file = req.url === "/" ? "index.html" : req.url.slice(1);
  if (Object.hasOwn(allowed, file)) {
    try {
      const body = await readFile(new URL(file, root));
      res.writeHead(200, { "Content-Type": allowed[file] }).end(body);
      return;
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
  }
  res.writeHead(404).end();
});

const capture = process.argv.includes("--capture");
await mkdir(out, { recursive: true });
await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
const address = `http://127.0.0.1:${server.address().port}`;
const browser = await chromium.launch({ executablePath: process.env.HRLAB_CHROME || undefined, args: ["--disable-gpu"] });

async function scan(page) {
  await page.addScriptTag({ path: ".runtime/browser/node_modules/axe-core/axe.min.js" });
  return page.evaluate(async () => (await window.axe.run({
    runOnly: { type: "tag", values: ["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"] },
  })).violations.map(({ id, impact }) => ({ id, impact })));
}

try {
  const audit = [];
  for (const [name, width, height] of [["desktop", 1440, 1000], ["mobile", 390, 844]]) {
    const context = await browser.newContext({ viewport: { width, height } });
    const page = await context.newPage();
    const errors = [];
    page.on("pageerror", (error) => errors.push(error.message));
    const started = performance.now();
    await page.goto(address);
    await page.locator("#scenario option").first().waitFor({state: "attached"});
    const startupMs = Math.round(performance.now() - started);
    assert.ok(startupMs < 5000, `${name} startup took ${startupMs} ms`);
    await page.keyboard.press("Tab");
    assert.equal(await page.locator(":focus").textContent(), "Ir para o conteúdo");
    assert.equal(await page.locator("#scenario option").count(), 8);
    await page.locator("#scenario").selectOption("approved");
    await page.locator("#next").click();
    assert.equal(await page.locator(":focus").textContent(), "Aprovar");
    await page.keyboard.press("Enter");
    await page.locator("#next").click();
    await page.locator("#next").click();
    assert.equal(await page.locator("#state").textContent(), "Concluída");
    assert.equal(await page.locator("#timeline li").count(), 4);
    await page.locator("#scenario").selectOption("rejected");
    await page.locator("#next").click();
    await page.locator("#reject").click();
    assert.equal(await page.locator("#state").textContent(), "Recusada");
    await page.locator("#scenario").selectOption("destination-unavailable");
    for (let step = 0; step < 5; step++) await page.locator("#next").click();
    assert.equal(await page.locator("#state").textContent(), "Bloqueada");
    assert.ok(await page.locator("#approve").isVisible());
    await page.locator("#approve").click();
    await page.locator("#next").click();
    assert.equal(await page.locator("#state").textContent(), "Concluída");
    assert.ok(await page.evaluate(() => document.body.scrollWidth <= innerWidth));
    assert.deepEqual(errors, []);
    const violations = await scan(page);
    assert.deepEqual(violations, [], name);
    if (capture) {
      await page.locator("#evidence details").first().waitFor();
      await page.evaluate(() => scrollTo(0, 0));
      await page.screenshot({ path: fileURLToPath(new URL(`${name}.png`, out)), fullPage: true });
      if (name === "desktop") {
        await page.locator("#evidence details summary").nth(6).click();
        await page.locator("#evidencias").screenshot({ path: "evidence/recorded-n8n.png" });
        await page.evaluate(() => scrollTo(0, 0));
        await page.screenshot({ path: ".runtime/cover.png" });
      }
    }
    await page.goto(`${address}/case.html`);
    assert.equal(await page.locator("main h2").count(), 7);
    const caseViolations = await scan(page);
    assert.deepEqual(caseViolations, [], `${name} case study`);
    audit.push({ viewport: name, width, startupMs, violations, caseViolations });
    await context.close();
  }
  if (capture) {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 800 },
      recordVideo: { dir: ".runtime/video", size: { width: 1280, height: 800 } },
    });
    const page = await context.newPage();
    const video = page.video();
    const pause = (ms = 1350) => new Promise((resolve) => setTimeout(resolve, ms));
    await page.goto(address);
    await pause(2400);
    await page.getByRole("link", { name: /Experimentar/ }).click();
    await page.locator("#scenario").selectOption("destination-unavailable");
    await pause();
    for (let step = 0; step < 5; step++) {
      await page.locator("#next").click();
      await pause(1050);
    }
    await pause();
    await page.locator("#approve").click();
    await pause();
    await page.locator("#next").click();
    await pause();
    await page.locator("#next").click();
    await pause();
    await page.getByRole("link", { name: "Evidências", exact: true }).click();
    await pause(2200);
    await page.locator("#evidence details summary").nth(5).click();
    await pause(3200);
    await context.close();
    await video.saveAs("evidence/demonstracao.webm");
    await writeFile(new URL("browser-checks.json", out), JSON.stringify({ chromium: browser.version(), audit }, null, 2) + "\n");
  }
  console.log(JSON.stringify({ chromium: browser.version(), audit }));
} finally {
  await browser.close();
  server.close();
}
