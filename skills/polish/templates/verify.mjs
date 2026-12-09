// Reusable Playwright verification starter for polish.
// Usage:
//   BASE_URL=http://127.0.0.1:8444 ROUTES=/,/about/,/docs/ node verify.mjs
// Set PLAYWRIGHT_PATH if Node cannot resolve 'playwright' from the current directory.
import { createRequire } from "node:module";

const require = createRequire(import.meta.url);
const { chromium } = require(process.env.PLAYWRIGHT_PATH || "playwright");

const BASE_URL = (process.env.BASE_URL || "http://127.0.0.1:8444").replace(/\/$/, "");
const ROUTES = (process.env.ROUTES || "/")
  .split(",")
  .map((r) => r.trim())
  .filter(Boolean);

const consoleIssues = [];

async function openContext(browser, options) {
  const context = await browser.newContext(options);
  const page = await context.newPage();
  page.on("console", (msg) => {
    if (["error", "warning"].includes(msg.type()) && /CSP|Content Security|Refused|violat|Failed to load|404/i.test(msg.text())) {
      consoleIssues.push(`[${msg.type()}] ${msg.text().slice(0, 160)}`);
    }
  });
  page.on("pageerror", (err) => {
    consoleIssues.push(`[pageerror] ${String(err).slice(0, 160)}`);
  });
  return { context, page };
}

async function run() {
  const browser = await chromium.launch();
  const report = { baseUrl: BASE_URL, desktop: {}, mobile: {}, slow3g: {}, crawl: {}, consoleIssues: [] };

  try {
    // 1. Desktop checks + internal link crawl
    const { context: dCtx, page: dPage } = await openContext(browser, { viewport: { width: 1440, height: 900 } });
    const seen = new Set();
    const broken = [];

    for (const route of ROUTES) {
      const resp = await dPage.goto(`${BASE_URL}${route}`, { waitUntil: "domcontentloaded" });
      await dPage.waitForTimeout(500);
      const metrics = await dPage.evaluate(() => ({
        title: document.title,
        h1Count: document.querySelectorAll("h1").length,
        overflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
        brokenImgs: [...document.images].filter((img) => !img.complete || img.naturalWidth === 0).length,
      }));
      report.desktop[route] = { status: resp ? resp.status() : null, ...metrics };

      const hrefs = await dPage.$$eval('a[href^="/"]', (els) => [
        ...new Set(els.map((el) => el.getAttribute("href").split("#")[0]).filter(Boolean)),
      ]);
      for (const href of hrefs) {
        if (seen.has(href) || /\.(xml|json|txt)$/i.test(href)) continue;
        seen.add(href);
        const r = await dPage.request.get(`${BASE_URL}${href}`);
        if (r.status() >= 400) broken.push({ href, status: r.status() });
      }
    }

    // Keyboard Tab focus probe on first route
    await dPage.goto(`${BASE_URL}${ROUTES[0]}`, { waitUntil: "domcontentloaded" });
    await dPage.waitForTimeout(400);
    const tabTrail = [];
    for (let i = 0; i < 6; i++) {
      await dPage.keyboard.press("Tab");
      tabTrail.push(
        await dPage.evaluate(() => {
          const el = document.activeElement;
          return el ? el.id || el.getAttribute("aria-label") || el.tagName : "NONE";
        }),
      );
    }
    report.desktop.tabTrail = tabTrail;
    report.crawl = { checked: seen.size, broken };
    await dCtx.close();

    // 2. Mobile viewport checks (390x844)
    const { context: mCtx, page: mPage } = await openContext(browser, {
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
    });
    for (const route of ROUTES) {
      await mPage.goto(`${BASE_URL}${route}`, { waitUntil: "domcontentloaded" });
      await mPage.waitForTimeout(500);
      report.mobile[route] = await mPage.evaluate(() => {
        let tinyTextNodes = 0;
        for (const el of document.querySelectorAll("body *")) {
          if (![...el.childNodes].some((c) => c.nodeType === 3 && c.textContent.trim())) continue;
          if (el.closest("kbd,[aria-hidden=true],pre,code,svg,script,style")) continue;
          const cs = getComputedStyle(el);
          if (cs.display === "none" || cs.visibility === "hidden") continue;
          if (parseFloat(cs.fontSize) < 12) tinyTextNodes++;
        }
        return {
          overflowPx: Math.max(0, document.documentElement.scrollWidth - window.innerWidth),
          tinyTextNodes,
        };
      });
    }
    await mCtx.close();

    // 3. Slow 3G cold-load probe on primary route
    const { context: sCtx, page: sPage } = await openContext(browser, {
      viewport: { width: 390, height: 844 },
      isMobile: true,
      hasTouch: true,
    });
    const cdp = await sCtx.newCDPSession(sPage);
    await cdp.send("Network.enable");
    await cdp.send("Network.emulateNetworkConditions", {
      offline: false,
      latency: 400,
      downloadThroughput: (400 * 1024) / 8,
      uploadThroughput: (400 * 1024) / 8,
    });
    let transferBytes = 0;
    cdp.on("Network.loadingFinished", (evt) => {
      transferBytes += evt.encodedDataLength;
    });
    await sPage.addInitScript(() => {
      new PerformanceObserver((list) => {
        for (const entry of list.getEntries()) {
          if (entry.name === "first-contentful-paint") window.__fcpMs = Math.round(entry.startTime);
        }
      }).observe({ type: "paint", buffered: true });
    });
    await sPage.goto(`${BASE_URL}${ROUTES[0]}`, { waitUntil: "load", timeout: 90000 });
    await sPage.waitForTimeout(300);
    report.slow3g = { route: ROUTES[0], fcpMs: await sPage.evaluate(() => window.__fcpMs ?? null), transferBytes };
    await sCtx.close();

    report.consoleIssues = [...new Set(consoleIssues)];
    console.log(JSON.stringify(report, null, 2));
  } finally {
    await browser.close();
  }
}

run().catch((err) => {
  console.error(err);
  process.exit(1);
});
