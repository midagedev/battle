"use strict";
{
  const rows = [...document.querySelectorAll("nav a")], parts = rows.map(it => document.querySelector(it.hash)), home = rows[0].querySelector("i"), end = document.querySelector(".quiet");
  const waits = new Set(parts.slice(1));
  let now = null, call = null, stay = 0;

  function draw() {
    rows.forEach((row, n) => {
      const part = parts[n];
      row.toggleAttribute("aria-current", part === now);
      row.classList.toggle("waits", waits.has(part));
      row.classList.toggle("read", n > 0 && !waits.has(part));
      row.classList.toggle("calls", part === call);
    });
    home.textContent = waits.size ? home.dataset.some.replace("{n}", waits.size) : home.dataset.none;
    end.hidden = waits.size > 0;
  }
  /// As in battle: it stays the same one until you have been there, and then it is the next that waits.
  function next() {
    if (waits.has(call)) return;
    const all = parts.slice(1), from = all.indexOf(call) + 1;
    call = [...all.slice(from), ...all.slice(0, from)].find(it => waits.has(it)) || null;
  }
  function look() {
    const atEnd = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    const it = atEnd ? parts[parts.length - 1] : parts.filter(it => it.querySelector("h1, h2").getBoundingClientRect().top < innerHeight * .5).pop() || parts[0];
    if (it === now) return;
    now = it;
    clearTimeout(stay);
    // What only passes by hasn't been read.
    stay = setTimeout(() => { waits.delete(now); next(); draw(); }, 500);
    draw();
  }
  addEventListener("scroll", look, { passive: true });
  addEventListener("resize", look);
  addEventListener("keydown", event => {
    if (event.key.toLowerCase() !== "j" && event.code !== "KeyJ" || event.metaKey || event.ctrlKey || event.altKey) return;
    if (waits.has(now)) { waits.delete(now); next(); }
    const to = call || parts[0];
    try { history.replaceState(null, "", "#" + to.id); } catch { /* where a page has no address of its own */ }
    to.scrollIntoView();
    draw();
  });
  look();
  // It begins quiet, and then one calls.
  setTimeout(() => { next(); draw(); }, 900);

  // Only who has taken battle is asked for a star, and right there.
  const thank = from => { from.closest("header, section").querySelector(".thanks").hidden = false; };
  for (const it of document.querySelectorAll("a[href$='.dmg'], a[href*='apps.microsoft.com']")) it.addEventListener("click", () => thank(it));
  // Windows holds back what it doesn't know, and hides the way on: so that is said at the click, before it happens.
  for (const it of document.querySelectorAll("a[href$='windows-x64.zip']")) it.addEventListener("click", () => {
    const says = it.closest("header, section").querySelector(".opens");
    if (says) says.hidden = false;
    thank(it);
  });

  for (const it of document.querySelectorAll("[data-copy]")) {
    const say = it.querySelector("em"), text = say.textContent;
    it.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(it.dataset.copy); } catch { return; }
      say.textContent = say.dataset.done;
      thank(it);
      setTimeout(() => { say.textContent = text; }, 1600);
    });
  }
}
