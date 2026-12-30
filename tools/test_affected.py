#!/usr/bin/env python3
"""Tests of affected.py on made-up sources: python3 -I tools/test_affected.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import affected  # noqa: E402

BASE = {
    "src/lib.rt": "#![dialect(Rust)]\npub mod ink;\npub mod page;\npub mod desk;\npub mod words;\npub mod table;\n",
    "src/ink.rt": '''//! Ink.
use std::fmt;

/// How dark.
pub const DARK: usize = 3;
static USED: usize = 0;

#[derive(Drop)]
pub struct Pen { left: usize }

impl Pen {
    pub fn new() -> Pen { Pen { left: DARK } }

    /// Says { and "quotes".
    pub fn draw_line(&self) -> usize { self.left - 1 }
    pub fn len(&self) -> usize { self.left }
}

impl fmt::Display for Pen {
    fn fmt(&self, to: &mut fmt::Formatter) -> fmt::Result { write!(to, "{}", self.left) }
}

fn alone() -> char { '{' }

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn it_draws() { assert_eq!(Pen::new().draw_line(), 2); }

    #[test]
    fn it_is_alone() { assert_eq!(alone(), '{'); }
}
''',
    "src/page.rt": '''use crate::ink::{self, Pen as Quill, DARK as DEEP};

pub fn fill(pen: &Quill) -> usize { pen.draw_line() }
pub fn shade() -> usize { DEEP }
pub fn size(all: &[u8]) -> usize { all.len() }

mod tests {
    use super::*;
    #[test]
    fn a_page_is_filled() { assert_eq!(fill(&ink::Pen::new()), 2); }
    #[test]
    fn a_page_has_a_size() { assert_eq!(size(b"abc"), 3); }
}
''',
    "src/desk.rt": '''pub use crate::page::fill;
use crate::table::HIGH;

pub fn work() -> usize { fill(&crate::ink::Pen::new()) }
pub fn high() -> usize { HIGH }
pub extern "C" fn pressed(_: usize) {}
pub fn begin(it: usize) { add_one(it, sel("press:\\0"), pressed); }

mod tests {
    #[test]
    fn work_is_done() { assert_eq!(super::work(), 2); }
    #[test]
    fn it_is_high() { assert_eq!(super::high(), 2); }
    #[test]
    fn there_are_two() { assert_eq!(crate::table::ALL.len(), 2); }
}
''',
    "src/table.rt": '''macro_rules! table { ($($id:ident = $row:expr;)*) => { $(pub const $id: usize = $row;)* pub static ALL: &[usize] = &[$($id),*]; }; }

table! {
    HIGH = 2;
    WIDE = 4;
}
''',
    "src/words.rt": "mod tests {\n    #[test]\n    fn both() {}\n}\n",
    "examples/draw.rt": 'use battle::ink::Pen;\nfn main() { println!("{}", Pen::new().draw_line()); }\n',
    "examples/desk.rt": "use battle::desk;\nfn main() { desk::work(); }\n",
    "examples/press.rt": 'fn main() { send(it, sel("press:\\0")); }\n',
}
WORDS = {"words::tests::both"}


def change(path, was, now, base=BASE):
    assert was in base[path], was
    return {**base, path: base[path].replace(was, now, 1)}


def tests(new, old=BASE, others=()):
    it = affected.pick(new, old, others)
    return {name.replace("battle::", "", 1) for name in it.units}


def drives(new, old=BASE):
    it = affected.pick(new, old)
    return [row[0] for row in it.near + it.maybe]


class Test(unittest.TestCase):
    def test_a_comment_or_a_space_is_no_change(self):
        self.assertEqual(tests(change("src/ink.rt", "/// How dark.", "/// How very dark.\n")), set())
        self.assertEqual(tests(change("src/ink.rt", "{ left: DARK }", "{\n        left: DARK\n    }")), set())

    def test_a_text_is_a_change(self):
        self.assertIn("page::tests::a_page_is_filled", tests(change("src/page.rt", "{ DEEP }", '{ let _ = "// a"; DEEP }')))

    def test_users_of_a_method_over_a_rename_and_a_pub_use(self):
        got = tests(change("src/ink.rt", "self.left - 1", "self.left - 2"))
        self.assertEqual(got, WORDS | {"ink::tests::it_draws", "ink::tests::it_is_alone", "page::tests::a_page_is_filled", "desk::tests::work_is_done"})

    def test_a_name_of_the_standard_library_needs_its_type(self):
        got = tests(change("src/ink.rt", "usize { self.left }", "usize { self.left + 1 }"))
        self.assertNotIn("page::tests::a_page_has_a_size", got)

    def test_a_constant_under_another_name(self):
        graph = affected.Graph(BASE, [])
        uses = {i.id: {graph.items[m].id for m in graph.uses[n]} for n, i in enumerate(graph.items)}
        self.assertIn("ink::DARK", uses["page::shade"])
        self.assertIn("ink::DARK", uses["ink::Pen::new"])
        self.assertIn("ink::Pen::<Display>::fmt", uses["ink::Pen"])
        self.assertNotIn("ink::Pen::new", uses["ink::Pen"])

    def test_a_function_and_a_module_with_one_name(self):
        base = {**BASE, "src/desk.rt": BASE["src/desk.rt"] + "use crate::page;\nfn page() -> usize { page::shade() }\n"}
        graph = affected.Graph(base, [])
        self.assertIn("page::shade", {graph.items[m].id for m in graph.uses[graph.by_id["desk::page"][0]]})

    def test_what_a_type_does_for_a_trait_is_the_type(self):
        self.assertIn("desk::tests::work_is_done", tests(change("src/ink.rt", '"{}", self.left', '"<{}>", self.left')))

    def test_only_a_test(self):
        self.assertEqual(tests(change("src/ink.rt", "draw_line(), 2)", "draw_line(), 1 + 1)")), WORDS | {"ink::tests::it_draws"})

    def test_a_row_of_a_table_is_one_constant(self):
        self.assertIn("desk::tests::it_is_high", tests(change("src/table.rt", "HIGH = 2", "HIGH = 3")))
        self.assertNotIn("desk::tests::it_is_high", tests(change("src/table.rt", "WIDE = 4", "WIDE = 5")))

    def test_the_list_that_a_macro_makes_of_its_rows_uses_each(self):
        self.assertIn("desk::tests::there_are_two", tests(change("src/table.rt", "WIDE = 4", "WIDE = 5")))

    def test_a_file_that_is_new_or_gone(self):
        self.assertIn("more::tests::it_is", tests({**BASE, "src/more.rt": "mod tests {\n    #[test]\n    fn it_is() {}\n}\n"}))
        self.assertEqual(tests({path: it for path, it in BASE.items() if path != "examples/draw.rt"}), set())

    def test_all(self):
        self.assertTrue(affected.pick(BASE, BASE, ["tools/build.sh"]).all)
        self.assertTrue(affected.pick(change("src/lib.rt", "#![dialect(Rust)]", ""), BASE).all)
        self.assertFalse(affected.pick(change("src/lib.rt", "pub mod ink;", "pub mod ink;\npub mod new;"), BASE).all)
        self.assertFalse(affected.pick(BASE, BASE, ["docs/WHY.md"]).units)

    def test_the_page_of_the_phone(self):
        base = {**BASE, "src/lib.rt": BASE["src/lib.rt"] + "pub mod phone;\n", "src/phone.rt": "mod web;\npub fn page() -> u8 { web::APP_JS }\n",
                "examples/page.rt": "fn main() { battle::phone::page(); }\n"}
        it = affected.pick(base, base, ["src/phone/web/app.js"])
        self.assertEqual([row[0] for row in it.near], ["page"])

    def test_braces_that_do_not_match_widen(self):
        it = affected.pick(change("src/page.rt", "{ DEEP }", "{ DEEP"), BASE)
        self.assertTrue(any("isn't read well" in note for note in it.notes))

    def test_drives_nearest_first(self):
        self.assertEqual(drives(change("src/ink.rt", "self.left - 1", "self.left - 2")), ["draw", "desk"])
        self.assertIn("press", drives(change("src/desk.rt", "_: usize) {}", "_: usize) { work(); }")))
        self.assertEqual(drives(change("examples/desk.rt", "desk::work();", "desk::high();")), ["desk"])

    def test_all_drives_are_there_whatever_changed(self):
        for new in BASE, change("src/ink.rt", "self.left - 1", "self.left - 2"), change("examples/desk.rt", "desk::work();", "desk::high();"):
            self.assertEqual(affected.pick(new, BASE).checks, ["desk", "draw", "press"])

    def test_a_translation_alone_is_left_to_the_tool(self):
        base = {**BASE, "src/words.rt": 'mod tests {\n    #[test]\n    fn both() { speak("ko"); }\n}\n'}
        for others in ["words/ko.txt"], ["words/de.txt", "docs/WHY.md"]:
            it = affected.pick(base, base, others)
            self.assertEqual((it.units, it.near, it.maybe, it.all), ([], [], [], []))
        self.assertEqual(tests(change("src/table.rt", "WIDE = 4", "WIDE = 5", base), base, ["words/ko.txt"]) & WORDS, WORDS)

    def test_a_translation_is_measured_by_the_tests_that_do_so(self):
        base = {**BASE, "src/lib.rt": BASE["src/lib.rt"] + "#[cfg(test)]\nmod fit;\n", "src/fit.rt": "pub fn everywhere(page: fn()) { page(); }\n",
                "src/desk.rt": BASE["src/desk.rt"].replace("    #[test]\n", "    #[test]\n    fn a_desk_has_room() { crate::fit::everywhere(|| {}); }\n    #[test]\n", 1)}
        it = affected.pick(base, base, ["words/de.txt"])
        self.assertEqual((it.units, it.near, it.maybe, it.is_words), (["battle::desk::tests::a_desk_has_room"], [], [], True))

    def test_other_words_are_near_only_to_a_drive_that_looks_for_them(self):
        base = {**BASE, "src/ink.rt": BASE["src/ink.rt"].replace("{ self.left - 1 }", '{ show(tr!("Dark ink")); self.left - 1 }')}
        now = change("src/ink.rt", "Dark ink", "Very dark ink", base)
        it = affected.pick(now, base, ["words/de.txt"])
        self.assertEqual((it.near, it.maybe, it.is_words), ([], [], True))
        self.assertIn("ink::tests::it_draws", tests(now, base))
        looks = {**base, "examples/desk.rt": 'use battle::desk;\nfn main() { desk::work(); find("Dark ink"); }\n'}
        self.assertEqual([row[0] for row in affected.pick({**looks, "src/ink.rt": now["src/ink.rt"]}, looks).near], ["desk"])
        # More than the words, or a text that isn't for a person.
        self.assertFalse(affected.pick(change("src/ink.rt", "Dark ink", "Very dark ink", {**base, "src/ink.rt": base["src/ink.rt"].replace("left - 1", "left - 2")}), base).is_words)
        self.assertFalse(affected.pick(change("src/desk.rt", "press:", "pressed:"), BASE).is_words)

    def test_what_several_drives_share(self):
        base = {**BASE, "examples/tongue.rt": "pub fn it() -> usize { 1 }\n", **{f"examples/{it}.rt": "mod tongue;\n" + BASE[f"examples/{it}.rt"] for it in ("draw", "desk")}}
        it = affected.pick(change("examples/tongue.rt", "1", "2", base), base)
        self.assertEqual(sorted(row[0] for row in it.near), ["desk", "draw"])
        self.assertEqual(it.checks, ["desk", "draw", "press"])

    def test_the_drives_that_there_are(self):
        """Each that a run of all takes can be run here, and what is only for Windows is run by the tools there."""
        files = affected.on_disk([])
        it = affected.pick(files, files)
        self.assertGreater(len(it.checks), 80)
        for name in "hosts hand", "phone_page knock", "phone_page file big", "talk names", "look_back find":
            self.assertIn(name, it.checks)
        for name in it.checks:
            self.assertRegex(files[f"examples/{name.split()[0]}.rt"], r"(?m)^(pub )?fn main\(", name)
        there = affected.drives_of(affected.Graph(files, []), files)
        self.assertEqual([name for name in affected.NO_CHECK if name not in there], [], "left out, but no drive has it any more")
        folder = os.path.join(affected.HERE, "tools", "win")
        said = ""
        for name in os.listdir(folder):
            if name.endswith((".sh", ".py")):
                with open(os.path.join(folder, name), encoding="utf-8") as it:
                    said += it.read()
        programs = [path for path in files if path.startswith("examples/win/") and "\nfn main(" in files[path]]
        self.assertGreater(len(programs), 3)
        for path in programs:
            self.assertIn(os.path.basename(path), said)
        for part in affected.re.findall(r'Some\("(\w+)"\) => (?:check_\w+::(?!inside)|\w+\()', files["examples/win/window_check.rt"]):
            self.assertRegex(said, rf"\b{part}\b")

    def test_a_part_of_a_drive_is_one_of_its_own(self):
        base = {**BASE, "examples/desk.rt": """use battle::desk;
fn main() { drive::main(body); }
fn body(words: &[String]) -> bool {
    if words.first().is_some_and(|it| it == "daemon") { return tarae::cli::main(words); }
    match words.first().map(|it| it.as_str()) {
        Some("high") => high(),
        Some("low" | "flat") => { high(); }
        _ => { desk::work(); }
    }
    true
}
fn high() { desk::high(); }
"""}
        self.assertEqual(sorted(affected.parts_of(base["examples/desk.rt"])), ["flat", "high", "low"])
        self.assertEqual(affected.pick(base, base).checks, ["desk", "desk flat", "desk high", "desk low", "draw", "press"])
        self.assertEqual([row[0] for row in affected.pick(change("examples/desk.rt", "{ desk::high(); }", "{ desk::high() + 1; }", base), base).near], ["desk flat", "desk high", "desk low"])
        self.assertEqual([row[0] for row in affected.pick(change("examples/desk.rt", "{ desk::work(); }", "{ desk::work() + 1; }", base), base).near], ["desk"])
        table = """        _ if has("file") && has("big") => big(&phone),
        _ if has("file") && is_look => look(&phone),
        _ if has("file") => file(&phone),
"""
        self.assertEqual(list(affected.parts_of(table)), ["file big", "file look", "file"])

    def test_no_drive_looks_at_its_words_in_a_way_that_is_not_read(self):
        """Such a part would never be run with all, and nobody would be told."""
        files = affected.on_disk([])
        for path, source in files.items():
            name = path[9:-3]
            if not path.startswith("examples/") or "/" in name or name in affected.NO_CHECK or not affected.re.search(r"^(pub )?fn main\(", source, affected.re.M):
                continue
            parts = {word for part in affected.parts_of(source) for word in part.split()}
            for line in source.split("\n"):
                if affected.re.match(r" *(\} else |let \w+ = )?if [^{]*\b(words|given)\b", line) and not affected.re.search(r"\bmain\(|tender\(", line):
                    for word in affected.re.findall(r'== "([\w-]+)"', line.split("{")[0]):
                        self.assertIn(word, parts, f"{path}: {line.strip()}")

    def test_the_page_is_near_to_who_speaks_of_what_changed(self):
        base = {**BASE, "src/lib.rt": BASE["src/lib.rt"] + "pub mod phone;\n", "src/phone.rt": "mod web;\npub fn page() -> u8 { web::APP_JS }\n",
                "examples/phone_page.rt": """fn main() {
    battle::phone::page();
    match () {
        _ if has("keys") => keys(&phone),
        _ if has("chat") => chat(&phone),
        _ => {}
    }
}
fn keys(phone: &Browser) { battle::phone::page(); phone.run("drawFoot()"); }
fn chat(phone: &Browser) { battle::phone::page(); phone.run("drawTalk()"); }
"""}
        it = affected.pick(base, base, ["src/phone/web/app.js"], page="@@ -1 +1 @@ function drawFoot() {\n-  a();\n+  b();\n")
        self.assertEqual({row[0] for row in it.near[:2]}, {"phone_page", "phone_page keys"})


if __name__ == "__main__":
    unittest.main()
