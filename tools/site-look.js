// What tools/site.py does in a browser.
//   card PAGE PICTURE            draws the card of a link
//   look SITE PICTURES PAGE...   opens the pages narrow and wide, light and dark, and says which words don't fit
"use strict";
const { chromium } = require(process.env.PLAYWRIGHT || "playwright-core"), path = require("path"), fs = require("fs");
const [what, from, to, ...pages] = process.argv.slice(2);

/// In the page: words that go beyond the window or their own box, and rows of the list that end in an ellipsis.
function misfits() {
  const wide = document.documentElement.clientWidth, found = new Set();
  const say = (it, why) => found.add(`${why}: ${it.textContent.trim().replace(/\s+/g, " ").slice(0, 60)}`);
  const words = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; node = words.nextNode();) {
    const it = node.parentElement;
    if (!node.data.trim() || !it.checkVisibility() || it.closest("script, style")) continue;
    const range = document.createRange();
    range.selectNodeContents(node);
    if (it.matches(".row :is(span, b)")) { if (it.scrollWidth > it.clientWidth) say(it, "cut in the list"); continue; }
    for (const box of range.getClientRects()) if (box.right > wide + 1 || box.left < -1) say(it, "beyond the window");
    const own = it.closest(".button, .star, button, .choices a, dd, dt, h1, h2, p, .row, summary");
    if (own && range.getBoundingClientRect().right > own.getBoundingClientRect().right + 1) say(it, "beyond its box");
  }
  const lines = it => { const r = document.createRange(); r.selectNodeContents(it); return new Set([...r.getClientRects()].map(box => Math.round(box.top))).size; };
  for (const it of document.querySelectorAll(".button, .star, .langs summary, .choices em")) if (it.checkVisibility() && it.textContent && lines(it) > 1) say(it, "in two lines");
  return [...found];
}

(async () => {
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  let faults = 0;
  if (what === "card") {
    const page = await browser.newPage({ viewport: { width: 1200, height: 630 } });
    await page.goto("file://" + path.resolve(from));
    await page.screenshot({ path: to });
  } else {
    fs.mkdirSync(to, { recursive: true });
    for (const name of pages) for (const width of [320, 390, 768, 1280]) for (const look of ["light", "dark"]) {
      const page = await browser.newPage({ viewport: { width, height: 800 }, colorScheme: look, reducedMotion: "reduce" });
      await page.route(/^https?:/, it => it.abort());
      await page.goto("file://" + path.resolve(from, name));
      // What a click shows is measured as well, but isn't in the picture. And pictures that wait to be seen. The keys of the film turn while it loads, so no two pictures would be the same.
      await page.evaluate(async () => {
        for (const it of document.querySelectorAll("video")) it.controls = false;
        for (const it of document.querySelectorAll("p[hidden]")) { it.hidden = false; it.dataset.hid = 1; }
        for (const it of document.images) it.loading = "eager";
        await Promise.all([...document.images].map(it => it.decode().catch(() => {})));
      });
      if (look === "light") for (const it of await page.evaluate(misfits)) { faults++; console.log(`${name} ${width}: ${it}`); }
      await page.evaluate(() => { for (const it of document.querySelectorAll("[data-hid]")) it.hidden = true; });
      await page.screenshot({ path: path.join(to, `${name.replace(".html", "")}-${width}-${look}.png`), fullPage: true });
      await page.close();
    }
    console.log(`${to}: ${pages.length} pages, ${faults} misfits`);
  }
  await browser.close();
  process.exit(faults ? 1 : 0);
})();
