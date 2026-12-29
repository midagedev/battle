"use strict";
// The words of the page. The code has the English; `SAID` has another language, by the number that tools/words.py and src/words.rt give a text
// too. The Mac sends this file with the language that the phone asks for, and only that one. As it is here, it is English.

const battleLanguage = "en", SAID = {}, FORMS = ["one", "other"];
const battleLocale = { en: "en-US", ko: "ko-KR" }[battleLanguage] || battleLanguage;

/// FNV-1a of the English, and after a byte 2 what tells it from the same English somewhere else.
const battleNumber = text => {
  let sum = 0x811c9dc5;
  for (const byte of new TextEncoder().encode(text)) sum = Math.imul(sum ^ byte, 0x01000193) >>> 0;
  return sum.toString(36);
};
const battleSaid = (english, values) => {
  if (battleLanguage === "en") return undefined;
  const key = values && values.as ? english + "\x02" + values.as : english;
  if (!battleSaid.had.has(key)) battleSaid.had.set(key, SAID[battleNumber(key)]);
  return battleSaid.had.get(key);
};
battleSaid.had = new Map();
/// Which of a text's forms a number takes. One form is for all.
const battleForm = (text, n) => {
  const all = text.split("\x01");
  if (all.length < 2) return text;
  battleForm.rules ||= new Intl.PluralRules(battleLocale);
  return all[FORMS.indexOf(battleForm.rules.select(Number(n)))] || all[all.length - 1];
};
const battleFill = (text, values) => values ? text.replace(/\{(\w+)\}/g, (whole, name) => name in values ? values[name] : whole) : text;

/// `t("Closed")`, `t("{n} left", { n })`, and `t("Remove", { as: "a machine" })` where the same English is two things. The text stands there as
/// it is, as tools/words.py looks for it.
const t = (english, values) => {
  const said = battleSaid(english, values);
  return battleFill(said ? battleForm(said, values && (values.n ?? values.count)) : english, values);
};
/// The same where the number changes the English: `many("{n} file", "{n} files", { n })`. The first value is the number.
const many = (one, other, values) => {
  const n = values[Object.keys(values)[0]], said = battleSaid(one + "\x01" + other, values);
  return battleFill(said ? battleForm(said, n) : n === 1 ? one : other, values);
};
/// Sentences one after the other, without those that are empty. Chinese and Japanese have no space between them.
const sentences = (...all) => all.filter(Boolean).join(/^(ja|zh)/.test(battleLanguage) ? "" : " ");

// The notices of sw.js have no page.
if (typeof document !== "undefined" && battleLanguage !== "en") {
  document.documentElement.lang = battleLanguage;
  for (const it of document.querySelectorAll("[data-t]")) for (const what of (it.dataset.t || "text").split(" ")) {
    const has = what === "text" ? it.textContent : it.getAttribute(what), says = t(has, { as: it.dataset.as });
    if (what === "text") it.textContent = says; else it.setAttribute(what, says);
  }
}
