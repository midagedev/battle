"use strict";
// Which parts of a text are addresses, and what a phone may open. Both rules are those of `src/link.rt`, and `examples/phone_term.rt`
// holds the two against each other. What a link says comes from whatever wrote to the terminal, so nothing is opened but pages and
// mails, never anything on the Mac. A file of the Mac's is shown here, if the Mac finds one by the name that was pressed.

const battleLink = (() => {
  const SCHEMES = ["https://", "http://", "file://", "mailto:"], MOST = 8192;
  const PARTICLES = new Set(("을 를 이 가 은 는 의 에 에서 에게 에는 에도 에서는 와 과 도 만 로 으로 로는 으로는 로도 으로도 부터 까지 처럼 보다 라 이라 라는 이라는 라고 이라고 나 이나 " +
    "랑 이랑 하고 고 이고 이며 인데 이다 입니다 예요 이에요 야 이야").split(" "));
  const bytes = text => new TextEncoder().encode(text).length;
  const withoutSigns = text => text.replace(/[.,:;!?*'(\[]+$/, "");
  function withoutParticle(text) {
    const short = text.replace(/[가-힣]+$/, "");
    return /[a-z0-9)]$/i.test(short) && PARTICLES.has(text.slice(short.length)) ? short : text;
  }

  /// How much of `rest`, which comes after the scheme, belongs to the address, or 0. `before` is what the scheme comes after.
  function length(rest, scheme, before) {
    let round = 0, square = 0, end = 0;
    for (const c of rest) {
      if (c === ")" && !round || c === "]" && !square || c === "'" && before === "'" || "\"<>`{}|\\^".includes(c)) break;
      if (c === "(") round++; else if (c === ")") round--; else if (c === "[") square++; else if (c === "]") square--;
      if (c <= "\x7f" ? c <= " " || c === "\x7f" : !/[\p{Alphabetic}\p{N}]/u.test(c)) break;
      end += c.length;
    }
    const kept = withoutSigns(withoutParticle(withoutSigns(rest.slice(0, end))));
    const good = scheme === "mailto:" ? kept.includes("@") : scheme === "file://" ? kept.includes("/") : /^[\p{Alphabetic}\p{N}\[]/u.test(kept);
    return good && bytes(kept) <= MOST ? kept.length : 0;
  }

  /// Where the addresses are in a line of text.
  function find(text) {
    const all = [];
    for (const it of text.matchAll(/https:\/\/|http:\/\/|file:\/\/|mailto:/gi)) {
      // Not `(?<!`, with which an older Safari takes none of this file.
      if (/[a-z0-9]/i.test(text[it.index - 1] || "")) continue;
      if (all.length && it.index < all[all.length - 1].end) continue;
      const from = it.index + it[0].length, some = length(text.slice(from), it[0].toLowerCase(), text[it.index - 1] || " ");
      if (some) all.push({ start: it.index, end: from + some });
    }
    return all;
  }

  /// What to do with an address: `open` a page or a mail, `mac` for what is only there, or neither.
  function judge(text) {
    const no = { is: "no" }, scheme = (/^([a-z][a-z0-9+.-]*):/i.exec(text) || [])[1];
    if (!scheme || bytes(text) > MOST || /[\p{Cc}\p{White_Space}]/u.test(text)) return no;
    const rest = text.slice(scheme.length + 1);
    if (/^file$/i.test(scheme)) return { is: "mac" };
    if (/^mailto$/i.test(scheme)) {
      // Some mail programs attach a file that the address names.
      if (/attach/i.test(rest)) return no;
    } else if (!/^https?$/i.test(scheme) || !/^\/\/[\p{Alphabetic}\p{N}\-._~:@[\]%]+(?:[/?#]|$)/u.test(rest)) return no;
    let url;
    try { url = new URL(text); } catch { return no; }
    if (!["http:", "https:", "mailto:"].includes(url.protocol)) return no;
    const host = url.hostname.replace(/\.$/, "");
    if (url.protocol !== "mailto:" && (/^(127\.|0\.0\.0\.0$)|^(.*\.)?localhost$/.test(host) || /^\[::(1|ffff:7f.*)?\]$/.test(host))) return { is: "mac" };
    // `https://bank.example@other.example` goes to the second.
    return { is: "open", href: url.href, host: url.host, hides: !!(url.username || url.password) };
  }

  /// The path of a link that a program marked by a path alone, as in `[words](docs/a.md)`, and "" for an address. A line comes as `:12`.
  function place(uri) {
    const before = uri.split(":")[0];
    if (!uri || uri.startsWith("#") || /\p{Cc}/u.test(uri) || uri.includes(":") && !/[./ ]/.test(before)) return "";
    let path = uri;
    try { path = decodeURIComponent(uri); } catch { /* it is meant as it is */ }
    return /["\p{Cc}]/u.test(path) ? "" : path.replace(/#L(\d+).*$/, ":$1");
  }

  /// Has to be called while a press is being handled, or the browser takes it for a window that nobody asked for.
  function go(href) {
    if (judge(href).is !== "open") return;
    const it = document.createElement("a");
    Object.assign(it, { href, target: "_blank", rel: "noopener noreferrer" });
    document.body.append(it);
    it.click();
    it.remove();
  }

  /// Whether what is written there says where it goes.
  function isPlain(text, to) {
    const bare = it => it.replace(/^(https?:\/\/|mailto:)/i, "").replace(/\/$/, "");
    const said = judge(text);
    return !to.hides && (said.is === "open" ? said.href === to.href : bare(text) === bare(to.href));
  }

  /// A path as programs write them, with a folder in it, and maybe the line.
  const FILE = /^(?:~|\.{1,2})?\/?[\p{L}\p{N}_.@+-]+(?:\/[\p{L}\p{N}_.@+-]+)+(?::\d+){0,2}$/u;
  const isFile = text => FILE.test(text) && (/^[~/.]/.test(text) || /\.[a-z0-9]{1,8}(?::\d+){0,2}$/i.test(text));

  /// Names of pictures, in quotes also with spaces. Whether there is one, only the Mac knows.
  const PICTURE = "\\.(?:png|jpe?g|gif|webp|heic)";
  const NAMES = new RegExp(`(["'\`])([^"'\`]+${PICTURE})\\1|[^\\s"'\`<>|()[\\]{},;=]+${PICTURE}(?![a-z0-9_/-]|\\.[a-z0-9])`, "giu");
  const isPicture = text => /^(?:file:|[^:]*$)/i.test(text) && new RegExp(PICTURE + "(?:[?#].*)?$", "i").test(text);
  /// Of other files, those that are made to be looked at or heard, and those that are read. A line may come with the name.
  const SHOWN = "mov|mp4|m4v|webm|mkv|mp3|m4a|wav|aac|flac|ogg|aiff?|html?|svg";
  const READ = "txt|md|markdown|mdx|rst|log|out|csv|tsv|jsonl?|ya?ml|toml|ini|conf|cfg|lock|xml|plist|diff|patch|sql|graphql|proto|s?css|less|rs|rt|c|h|cc|cpp|hpp|mm?|swift|java|kts?|go|zig|cs|rb|py|php|pl|lua|r|dart|" +
    "(?:ba|z|fi)?sh|[mc]?[jt]s|[jt]sx|vue|svelte|tf|nix|cmake|gradle|srt|vtt|env|pem|key";
  const named = endings => new RegExp(`(["'\`])([^"'\`]+\\.(?:${endings})(?::\\d+){0,2})\\1|[^\\s"'\`<>|()[\\]{},;=]+\\.(?:${endings})(?![a-z0-9_/-]|\\.[a-z0-9])(?::\\d+){0,2}`, "giu");
  const SHOWN_NAMES = named(SHOWN), ALL_NAMES = named(SHOWN + "|" + READ);

  const pictures = text => spans(text, NAMES), shown = text => spans(text, SHOWN_NAMES), files = text => spans(text, ALL_NAMES);
  function spans(text, names) {
    const addresses = find(text);
    return Array.from(text.matchAll(names), it => it[2] ? { start: it.index + 1, end: it.index + 1 + it[2].length } : { start: it.index, end: it.index + it[0].length })
      .filter(it => /[\p{L}\p{N}]/u.test(text.slice(it.start, it.end).replace(/\.[^.]*$/, "")) && !addresses.some(one => one.start < it.end && it.start < one.end));
  }

  return { find, judge, place, go, isPlain, isFile, isPicture, pictures, shown, files };
})();
