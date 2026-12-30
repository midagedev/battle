#!/bin/sh
# test.sh PROGRAM TESTS [WORD]...: runs the library's tests, or those with one of the words in their name, on the machine where they are to
# hold. PROGRAM and TESTS are what `TEST=1 tools/linux/build.sh PROGRAM` made: the program, and tests.txt beside its objects.
program=$1 tests=$2
shift 2
top=$(mktemp -d /tmp/ba-test.XXXXXX)
trap 'rm -rf "$top"' EXIT
mkdir "$top/home" "$top/settings"
passed=0 failed=0
# Those that are about what only the Mac's battle has: OpenCode's database, the Mac's fonts, a watch of the settings that stays, macOS' own
# way to write times, a program that lies in a repository, and the threads that answer a phone in its language.
not_here='::opencode:: opencode_ ::config::tests::several_fonts ::options::tests::a_value_is_taken_only_if ::options::tests::a_font_that_is_gone
  ::quota::tests::quota_has_words_in_both ::settings::tests::a_change_from_anywhere ::words::tests::times_are_as ::far::tests::folders_and_requests
  ::words::tests::a_thread_can_speak'
while read -r id name expected; do
  is_wanted=$([ $# = 0 ] && echo 1)
  for word in "$@"; do case $name in (*"$word"*) is_wanted=1 ;; esac; done
  for word in $not_here; do case $name in (*"$word"*) is_wanted= ;; esac; done
  [ -n "$is_wanted" ] && [ "$expected" != ignored ] || continue
  status=0
  # So that one that hangs is only one that has failed.
  said=$(TARAE_HOME=$top/home BATTLE_HOME=$top/settings timeout 60 "$program" "$id" 2>&1 < /dev/null) || status=$?
  # The program exits with 50 after a test that returned.
  case $expected:$status in
    :50 | panics:132) passed=$((passed + 1)) ;;
    *) failed=$((failed + 1)); echo "FAILED  $name (status $status)"; echo "$said" | head -5 ;;
  esac
done < "$tests"
echo "$passed passed, $failed failed"
[ $failed = 0 ] && [ $passed -gt 0 ]
