#!/usr/bin/env python3
"""Tests of names.py on made-up sources: python3 -I tools/test_names.py"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
import names  # noqa: E402

BASE = {
    "tools/win/build.sh": 'for it in ${library//,/ }; do\n  x\ndone\nfor it in list list/plain view/place; do\n  case $it in view/*) to=${it##*/};; *) to=$it;; esac\ndone\ncp -p $s/hook/pi.js $s/win/hook/\n',
    "src/hook/pi.js": "",
    "src/lib.rt": "pub mod far;\npub mod list;\npub mod view;\npub mod finish;\n",
    "src/view.rt": "pub mod place;\n",
    "src/view/place.rt": "pub struct Spot { pub col: usize }\n",
    "src/finish.rt": "pub struct Job { pub id: String, pub rested: bool }\npub fn run(job: &Job, now: bool) {}\npub fn begin() -> Job { run }\n",
    "src/far.rt": "pub enum Host { Own, Far(String) }\nimpl Host { pub fn all() -> Vec<Host> { Vec::new() } }\npub fn ask(to: &str, what: (u8, u8)) -> bool { true }\n",
    "src/list.rt": """//! Says crate::nothing::at_all.
use crate::far::{self, Host, ask as asks};
mod plain;
pub use plain::*;
fn rows() -> usize { 3 }
macro_rules! row { ($it:expr) => { $crate::far::ask($it, (1, 2)) } }
/// `crate::gone::too` isn't asked for in a comment, nor "crate::gone" in a text.
pub fn sort(all: &[Host]) { let text = "crate::gone::it"; far::ask("a, b", (1, 2)); asks(text, (1, 2)); Host::all(); let it = Host::Far(String::new()); std::fs::read("x"); }
""",
    "src/list/plain.rt": "use super::*;\npub fn width() -> usize { rows() * 2 }\n",
    "src/win/lib.rt": "pub mod far;\npub mod list;\npub mod place;\npub mod finish { pub struct Job { pub id: String, pub rested: bool } pub fn run(_: &Job, _: bool) {} }\n#[macro_use]\npub mod sys;\n",
    "src/win/sys.rt": 'macro_rules! call { ($($it:tt)*) => {} }\ncall!("user32.dll", fn Beep(at: u32) -> u32);\n',
    "src/win/main.rt": "use battle_win::list;\nfn main() { list::sort(&[]); battle_win::sys::Beep(3); }\n",
    "src/win/far.rt": "pub enum Host { Own, Far(String) }\nimpl Host { pub fn all() -> Vec<Host> { Vec::new() } }\npub fn ask(_: &str, _: (u8, u8)) -> bool { false }\n",
}


class Names(unittest.TestCase):
    def missing(self, **changed):
        """`list` stands for src/list.rt, `win_far` for src/win/far.rt: a pair is replaced in it, and a text comes behind it."""
        files = dict(BASE)
        for name, change in changed.items():
            path = "src/" + name.replace("_", "/") + ".rt"
            if isinstance(change, tuple):
                self.assertIn(change[0], files[path])
                files[path] = files[path].replace(*change)
            else:
                files[path] += change
        return [(name + (" " + why if why else ""), places[0]) for name, why, places, _ in names.look(files, "windows")[0]]

    def test_what_is_whole_is_silent(self):
        self.assertEqual(self.missing(), [])

    def test_a_name_that_only_the_mac_has(self):
        self.assertEqual(self.missing(far="pub fn close() {}\n", list="fn a() { far::close(); }\n"), [("crate::far::close", ("src/list.rt", 9))])
        self.assertEqual(self.missing(lib="pub mod fresh;\n", list="use crate::fresh::{self, is_unsaid};\n")[0], ("crate::fresh", ("src/list.rt", 9)))
        self.assertEqual(self.missing(list="mod hidden { fn it() { super::super::view::place(); } }\n"), [("crate::view", ("src/list.rt", 9))])

    def test_a_module_whose_file_nobody_copies(self):
        self.assertEqual(self.missing(list="pub mod question;\n"), [("src/list/question.rt file", ("src/list.rt", 9))])

    def test_what_a_star_brings(self):
        """Only the names that the Mac has there, as anything else can be a value of its own."""
        self.assertEqual(self.missing(list_plain="fn deep() -> usize { depth() }\n"), [])
        files = dict(BASE, **{"src/view/place.rt": "use super::*;\npub fn at() { grain(); }\n", "src/view.rt": "pub mod place;\nfn grain() {}\n"})
        # On Windows it stands beside others, so what is above it is another file.
        self.assertEqual(names.look(files, "windows")[0], [])
        files = dict(BASE, **{"src/list/plain.rt": "use super::*;\npub fn width() -> usize { rows() + far_away() }\n", "src/win/lib.rt": BASE["src/win/lib.rt"].replace("pub mod list;", "pub mod list { mod plain; }"),
                              "src/list.rt": BASE["src/list.rt"] + "fn far_away() -> usize { 1 }\n"})
        self.assertCountEqual([it[0] for it in names.look(files, "windows")[0]], ["crate::list::sort", "crate::list::plain::far_away", "crate::list::plain::rows"])

    def test_what_a_type_has(self):
        self.assertEqual(self.missing(win_far=("Own, ", "")), [])
        self.assertEqual(self.missing(list="fn a() -> Host { Host::Own }\n", win_far=("Own, ", "")), [("Host::Own", ("src/list.rt", 9))])
        self.assertEqual(self.missing(win_far=("fn all", "fn every")), [("Host::all", ("src/list.rt", 8))])
        # Of a trait of the library, and of a type that nobody here knows.
        self.assertEqual(self.missing(list="fn a<T: Default>() { Host::default(); T::made(); String::any(); }\n"), [])

    def test_what_is_private_there(self):
        self.assertEqual(self.missing(win_far=("pub fn ask", "fn ask"))[0], ("crate::far::ask private", ("src/list.rt", 2)))

    def test_how_many_arguments(self):
        self.assertEqual(self.missing(win_far=("_: (u8, u8)", "_: (u8, u8), _: Vec<(u8, u8)>")), [("far::ask takes 3, not 2", ("src/list.rt", 8)), ("asks takes 3, not 2", ("src/list.rt", 8))])
        # A closure's bars and a sign that is less than hide commas.
        self.assertEqual(self.missing(list="fn a() { far::ask(b(|x, y| x), 1, 2); far::ask(a < b, c > d, 1); }\n"), [("far::ask takes 2, not 3", ("src/list.rt", 9))])

    def test_the_fields_of_a_struct(self):
        with_it = "use crate::finish::Job;\nfn a(id: String) -> Job { Job { id, rested: true } }\nfn b(it: Job) { let Job { id, .. } = it; }\n"
        self.assertEqual(self.missing(list=with_it), [])
        self.assertEqual(self.missing(list=with_it, win_lib=("pub rested: bool ", "")), [("Job has no field `rested`", ("src/list.rt", 10))])
        self.assertEqual(self.missing(list=with_it, win_lib=("pub rested: bool ", "pub rested: bool, pub at: u64 ")), [("Job has a field `at`, which isn't given", ("src/list.rt", 10))])

    def test_what_tests_and_macros_ask_for(self):
        self.assertEqual(self.missing(list="#[cfg(test)]\nmod tests { use crate::gone; fn a() { crate::far::none(); } }\n#[cfg(test)]\nuse crate::gone;\nfn b() {}\n"), [])
        self.assertEqual(self.missing(win_main="fn a() { battle_win::sys::Boop(3); }\n"), [("crate::sys::Boop", ("src/win/main.rt", 3))])
        self.assertEqual(self.missing(list=("$crate::far::ask", "$crate::far::asked")), [("crate::far::asked", ("src/list.rt", 6))])

    def test_a_function_names_things_itself(self):
        self.assertEqual(self.missing(list="fn a() { use std::mem as far; far::swap(); }\nfn b() { mod far {} far::none(); }\n"), [])


if __name__ == "__main__":
    unittest.main()
