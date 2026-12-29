"use strict";
// What the lead runs on, and the card on which the person changes that: agent, model and account, in the words and the order that the Mac has
// (`src/lead.rt`). What a change means is said before it is done, and the Mac does only what was said here. docs/WHY.md 193.

const battleLead = (() => {
  const $ = id => document.getElementById(id);
  let on = null, t = english => english;
  /// What the Mac said last, what is chosen, and whether the person has read that it is in the middle of something.
  let it = null, pick = null, isAsked = false, busy = false;

  const agent = () => it.agents.find(own => own.value === pick.program);
  const isSame = () => pick.program === it.now.program && pick.model === it.now.model && pick.account === it.now.account;
  const keeps = () => it.keeps && pick.program === "claude";

  function outcome() {
    if (isSame()) return t("This is how it runs now.");
    if (keeps()) return t("The conversation goes on.");
    return t("Starts a new conversation. Its notes and the work it gave stay with it.\nThe conversation until now stays among the past sessions.")
      + (agent().never_asks ? "\n" + t("{name} always acts without asking.", { name: agent().name }) : "");
  }
  /// The question before the change: only of a lead that works or waits for an answer.
  function question(state) {
    return state === "blocked" ? t("The lead is waiting for an answer. What it asks goes unanswered, and its work stops there.")
      : t("The lead is still working. What it is doing stops. The sessions that it gave work to go on.");
  }

  function options(select, all, now) {
    select.replaceChildren(...all.map(([value, name, lacks]) => {
      const one = document.createElement("option");
      [one.value, one.textContent, one.disabled] = [value, lacks ? `${name} · ${lacks}` : name, !!lacks];
      return one;
    }));
    select.value = now;
  }

  function draw() {
    const is = !!it;
    for (const own of ["lead-agent", "lead-model", "lead-account"]) $(own).disabled = !is || busy;
    $("lead-go").disabled = !is || busy || isSame();
    $("lead-no").textContent = busy ? t("Close") : t("Leave It");
    $("lead-go").textContent = busy ? t("Changing…") : isAsked ? t("Change All the Same") : t("Change");
    if (!is) return;
    options($("lead-agent"), it.agents.map(own => [own.value, own.name]), pick.program);
    options($("lead-model"), agent().models.map(own => [own.value, own.value ? own.name : t("As it is set there"), own.lacks]), pick.model);
    options($("lead-account"), it.accounts.map((name, n) => [String(n), on.accountOf(name)]), String(pick.account));
    $("lead-account").parentElement.hidden = !it.accounts.length;
    // Its place stays, so that the card is as high and nothing moves under the finger.
    $("lead-account").parentElement.style.visibility = pick.program === "claude" ? "" : "hidden";
    on.say($("lead-then"), outcome());
  }

  function tell(what) { it = what; pick = { ...it.now }; isAsked = false; }

  async function open() {
    if ($("lead-card").open) return;
    [it, isAsked, busy] = [null, false, false];
    on.say($("lead-then"), t("Asking the Mac…"));
    on.say($("lead-note"), "");
    for (const own of ["lead-agent", "lead-model", "lead-account"]) $(own).replaceChildren();
    draw();
    $("lead-card").showModal();
    try {
      const what = (await on.ask("GET", "/api/lead", undefined, 20000)).body;
      if (!what.id) throw new Error("none");
      tell(what);
    } catch (error) {
      on.say($("lead-then"), "");
      on.say($("lead-note"), error.body ? on.why(error) : t("No lead runs now."), true);
    }
    draw();
  }

  async function change() {
    if (!it || busy || isSame()) return;
    const state = on.state();
    if (!isAsked && (state === "working" || state === "blocked")) { isAsked = true; on.say($("lead-note"), question(state)); return draw(); }
    busy = true;
    on.say($("lead-note"), "");
    draw();
    const from = it.id;
    try {
      const { id } = (await on.ask("POST", "/api/lead", { request: on.newName(), change: { list: it.list, ...pick, account: pick.program === "claude" ? pick.account : null, keeps: keeps(), yes: isAsked } }, 60000)).body;
      busy = false;
      $("lead-card").close();
      on.became(from, id);
    } catch (error) {
      busy = false;
      const { error: word, state, lead, message } = error.body;
      if (word === "at_work") { isAsked = true; on.say($("lead-note"), question(state)); }
      else if (word === "lead_changed") { tell(lead); on.say($("lead-note"), t("Something was different by then. This is how it is now.")); }
      else on.say($("lead-note"), on.unsure(error) ? t("No answer. Look at the list to see what it runs on.") : word === "no_login" ? message : on.why(error), true);
      draw();
    }
  }

  function begin(ears) {
    [on, t] = [ears, ears.t];
    const chosen = (select, act) => $(select).addEventListener("change", () => { act($(select).value); isAsked = false; on.say($("lead-note"), ""); draw(); });
    chosen("lead-agent", value => {
      const own = it.agents.find(own => own.value === value);
      pick = value === it.now.program ? { ...it.now } : { program: value, model: own.model, account: own.account };
    });
    chosen("lead-model", value => { pick.model = value; });
    chosen("lead-account", value => { pick.account = Number(value); });
    $("lead-form").addEventListener("submit", event => { event.preventDefault(); change(); });
    $("lead-no").addEventListener("click", () => $("lead-card").close());
  }
  return { begin, open };
})();
