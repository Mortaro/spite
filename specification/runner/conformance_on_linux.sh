#!/bin/sh
# conformance_on_linux.sh COMPILER FOLDER...: on Linux, from specification/, compiles each conformance/<name> given with COMPILER in a fresh
# copy, .copies_conformance/<name>, and compares what it reports with expected_errors.txt as the Windows runner does: every expected line once in
# any order, `...` standing for any text, a fixed program compiled again and taken as it is, a formatted one equal to its expected source.
# SPITE_JOBS at a time (default 4). Prints FAIL per failing test, REFUSED per program for Windows only, and a count; exits 1 on a failure.
# ../README.md#the-suite-on-linux
set -u
compiler=${1:?name the compiler built for Linux}
shift
copies=.copies_conformance
answers='
function trimmed(text) { gsub(/\r/, "", text); sub(/^[ \t\n]+/, "", text); sub(/[ \t\n]+$/, "", text); return text }
function line_matches(got, wanted,   at, rest, piece, found, start) {
  if (index(wanted, "...") == 0) return got == wanted
  found = index(wanted, "...")
  piece = substr(wanted, 1, found - 1)
  if (substr(got, 1, length(piece)) != piece) return 0
  at = length(piece)
  wanted = substr(wanted, found + 3)
  while (1) {
    rest = substr(got, at + 1)
    found = index(wanted, "...")
    if (found == 0) return length(rest) >= length(wanted) && substr(rest, length(rest) - length(wanted) + 1) == wanted
    piece = substr(wanted, 1, found - 1)
    start = index(rest, piece)
    if (start == 0) return 0
    at = at + start - 1 + length(piece)
    wanted = substr(wanted, found + 3)
  }
}
function is_the_count(line) { return line ~ /^([0-9]+ errors|1 error)$/ }
function is_at_a_voided_place(line,   place) {
  for (place in voided) if (index(line, place ": error: ") == 1) return 1
  return 0
}
FNR == 1 { file++ }
{ text[file] = text[file] $0 "\n" }
END {
  got_count = split(trimmed(text[1]), got_lines, "\n")
  wanted_count = split(trimmed(text[2]), wanted_lines, "\n")
  keeps_the_formatting = wanted_lines[1] ~ /^formatted /
  keeps_the_count = is_the_count(wanted_lines[wanted_count])
  for (line = 1; line <= got_count; line++) if (index(got_lines[line], "void: ") == 1) {
    places = split(substr(got_lines[line], 7), listed, ", ")
    for (place = 1; place <= places; place++) voided[listed[place]] = 1
  }
  for (line = 1; line <= got_count; line++) {
    got = got_lines[line]
    if (index(got, "void: ") == 1 || is_at_a_voided_place(got)) continue
    if (!keeps_the_count && is_the_count(got)) continue
    if (!keeps_the_formatting && got ~ /^(formatted|fetched) /) continue
    kept[++left] = got
  }
  if (left != wanted_count) exit 1
  for (line = 1; line <= wanted_count; line++) {
    found = 0
    for (other = 1; other <= left && !found; other++) if (!used[other] && line_matches(kept[other], wanted_lines[line])) found = other
    if (!found) exit 1
    used[found] = 1
  }
}'
# ../README.md#a-fixed-program-is-compiled-again
newly_said='
function mistake_of(line) { gsub(/[0-9]/, "", line); return line }
{ sub(/\r$/, "") }
/^(formatted|fetched) / || /^([0-9]+ errors|1 error)$/ || /^void: / || $0 == "" { next }
FNR == NR { if (index($0, ": fixed: ") == 0) known[mistake_of($0)] = 1; next }
index($0, ": fixed: ") > 0 || !known[mistake_of($0)] { print }'
said() {
  # shellcheck disable=SC2086
  (cd "$project" && "$compiler" $library_flag $release_flag $cache_flag $rule_flag $flags 2>&1 1>/dev/null)
}
named_as_the_test() { sed "s#$here/$copy#$folder#g; s#$copy#$folder#g"; }
same_source() {
  [ ! -f "$folder/$2" ] || cmp -s "$copy/$1" "$folder/$2" && return 0
  echo "FAIL $folder: the formatted $1 differs from $2"
  diff "$folder/$2" "$copy/$1" | head -6 | sed 's/^/  /'
  return 1
}
check_one() {
  folder=${1%/}
  name=$(basename "$folder")
  copy=$copies/$name
  here=$(pwd)
  results=$here/.spite/conformance/$name
  if [ ! -f "$folder/expected_errors.txt" ]; then echo "FAIL $folder: it has no expected_errors.txt"; return; fi
  system=""
  [ -f "$folder/runs_on.txt" ] && system=$(tr -d '\r\n' < "$folder/runs_on.txt")
  if [ -n "$system" ] && [ "$system" != linux ]; then echo "REFUSED $folder: it runs on $system only (runs_on.txt)"; return; fi
  # ../README.md#a-test-on-the-whole-network-says-so
  if [ ! -f "$folder/listens_on_the_network.txt" ] && grep -rqE --include='*.spite' '\.(listen|open)_everywhere\(' "$folder"; then
    echo "FAIL $folder: it listens on the whole network and no mark says so: use 127.0.0.1 or ::1, or say why in its listens_on_the_network.txt"
    return
  fi
  rm -rf -- "${copy:?}"
  mkdir -p "$copy" "$results" && (cd "$folder" && tar cf - --exclude=.spite .) | (cd "$copy" && tar xf -)
  project=$copy
  entry=$name.spite
  [ -f "$copy/$name/$name.spite" ] && project=$copy/$name && entry=$name/$name.spite
  flags=""
  [ -f "$folder/flags.txt" ] && flags=$(tr -d '\r\n' < "$folder/flags.txt")
  case "$flags" in *--validate-unreached*|*--build*) ;; *) flags="$flags --build" ;; esac
  # ../README.md#which-build-a-test-is
  release_flag="--release"
  case "$flags" in *--development*|*--hot-reload*|*--repl*|*--release*) release_flag="" ;; esac
  # ../README.md#a-rule-is-checked-in-every-function
  rule_flag="--validate-unreached"
  case "$flags" in *--validate-unreached*) rule_flag="" ;; esac
  library_flag="--standard-library-path=$(cd .. && pwd)/standard_library"
  case "$flags" in *--standard-library-path*) library_flag="" ;; esac
  # ../README.md#one-cache-for-every-test
  cache_flag="--cache-path=$here/.suite_cache"
  case "$flags" in *--cache-path*) cache_flag="" ;; esac
  said > "$results/first_as_printed.txt"
  code=$?
  named_as_the_test < "$results/first_as_printed.txt" > "$results/first.txt"
  refusal=$(grep -m1 -E '_built_for_linux|for another system than this compiler' "$results/first.txt")
  if [ -n "$refusal" ] && ! grep -q -E '_built_for_linux|for another system than this compiler' "$folder/expected_errors.txt"; then
    echo "REFUSED $folder: $refusal"
    return
  fi
  # only formatting is expected when no line is anything else
  only_formats=1
  tr -d '\r' < "$folder/expected_errors.txt" | grep -v '^$' | grep -q -v -E '^formatted |: fixed: |: note: ' && only_formats=0
  if [ "$code" = 0 ] && [ "$only_formats" = 0 ]; then echo "FAIL $folder: it compiled, and it must fail"; return; fi
  if ! awk "$answers" "$results/first.txt" "$folder/expected_errors.txt"; then
    echo "FAIL $folder: the errors differ"
    printf '  expected: %s\n' "$(tr -d '\r' < "$folder/expected_errors.txt")"
    printf '  got:      %s\n' "$(cat "$results/first.txt")"
    return
  fi
  if [ "$only_formats" = 1 ]; then
    said > "$results/second_as_printed.txt"
    code=$?
    told=$(grep -v ': note: ' "$results/second_as_printed.txt")
    if [ "$code" != 0 ] || [ -n "$told" ]; then
      echo "FAIL $folder: compiling the formatted program again did not pass silently: $told"
      return
    fi
    same_source "$entry" expected_source.txt || return
    if [ -f "$folder/expected_other_sources.txt" ]; then
      for path in $(tr -d '\r' < "$folder/expected_other_sources.txt"); do same_source "$path" "$path.expected" || return; done
    fi
  elif grep -q ': fixed: ' "$results/first.txt"; then
    said | named_as_the_test > "$results/second.txt"
    told=$(awk "$newly_said" "$results/first.txt" "$results/second.txt")
    if [ -n "$told" ]; then echo "FAIL $folder: its fixed source, compiled again, was not taken as it is: $told"; return; fi
  fi
  echo "PASSED $folder"
}
if [ "${CONFORMANCE_ON_LINUX_ONE:-}" = 1 ]; then
  check_one "$1"
  exit 0
fi
rm -rf -- "${copies:?}" .spite/conformance
mkdir -p .spite "$copies"
printf '%s\n' "$@" | CONFORMANCE_ON_LINUX_ONE=1 xargs -P "${SPITE_JOBS:-4}" -n 1 sh "$0" "$compiler" | tee .spite/conformance_ran.txt | grep --line-buffered -v '^PASSED'
passed=$(grep -c '^PASSED' .spite/conformance_ran.txt)
refused=$(grep -c '^REFUSED' .spite/conformance_ran.txt)
failed=$(($# - passed - refused))
# ../README.md#every-failed-test-is-named
printf '%s\n' "$@" | sed 's#/$##' | awk 'FILENAME != "-" { sub(/:$/, "", $2); told[$2] = 1; next }
  !told[$0] { print "FAIL " $0 ": its compile ended and never said whether it passed" }' .spite/conformance_ran.txt -
rm -rf -- "${copies:?}"
echo "conformance: $passed passed, $failed failed, $refused refused for Linux"
[ "$failed" = 0 ]
