#!/bin/sh
# suite_on_linux.sh COMPILER [TEST_FOLDER...]: on Linux, from specification/, builds every test (or the tests/<name> and
# conformance/<name> folders given; the latter go to conformance_on_linux.sh) with COMPILER, a compiler built for Linux, as the Windows runner does (a fresh copy in .copies/<name>, the
# test's flags.txt, ../standard_library unless the flags name a library; a Linux refusal is counted, not failed),
# SPITE_JOBS at a time (default 4), copies each build back into tests/<name>, and runs them from here with
# run_on_linux.sh, the copies kept until the run ends, so a test reads its compile's files at Build.program and the
# folders beside specification/ as on Windows. SPITE_COMPILER names COMPILER to a test that compiles a program itself. No
# Windows machine is needed. Exits 1 when a test fails to build or to run. With no folders it builds the tests that
# failed last time (.suite_failed_on_linux.txt) and those changed against master first, printing each failure as it
# happens. ../README.md#the-suite-on-linux
set -u
compiler=${1:?name the compiler built for Linux}
shift
case "$compiler" in /*) ;; *) compiler=$(pwd)/$compiler ;; esac
[ -x "$compiler" ] || chmod +x "$compiler" || exit 1
here=$(pwd)
[ -d tests ] && [ -f runner/run_on_linux.sh ] || { echo "run it from specification"; exit 1; }
copies=$here/.copies
library=$(cd .. && pwd)/standard_library
jobs=${SPITE_JOBS:-4}
if [ "${SUITE_ON_LINUX_ONE:-}" = 1 ]; then
  folder=${1%/}
  name=$(basename "$folder")
  copy=$copies/$name
  # ../README.md#a-test-says-what-it-expects
  if [ ! -f "$folder/expected_exit_code.txt" ]; then echo "FAIL $folder: it has no expected_exit_code.txt"; exit 0; fi
  system=""
  [ -f "$folder/runs_on.txt" ] && system=$(tr -d '\r\n' < "$folder/runs_on.txt")
  if [ -n "$system" ] && [ "$system" != linux ]; then echo "REFUSED $folder: it runs on $system only (runs_on.txt)"; exit 0; fi
  # ../README.md#a-test-on-the-whole-network-says-so
  if [ ! -f "$folder/listens_on_the_network.txt" ] && grep -rqE --include='*.spite' '\.(listen|open)_everywhere\(' "$folder"; then
    echo "FAIL $folder: it listens on the whole network and no mark says so: use 127.0.0.1 or ::1, or say why in its listens_on_the_network.txt"
    exit 0
  fi
  rm -rf -- "${copy:?}"
  mkdir -p "$copy" && (cd "$folder" && tar cf - --exclude=.spite .) | (cd "$copy" && tar xf -)
  project=$copy
  [ -f "$copy/$name/$name.spite" ] && project=$copy/$name
  flags=""
  [ -f "$folder/flags.txt" ] && flags=$(tr -d '\r\n' < "$folder/flags.txt" | sed 's/--target-operating-system=linux//g')
  # ../README.md#which-build-a-test-is
  release_flag="--release"
  case "$flags" in *--development*|*--hot-reload*|*--repl*|*--release*) release_flag="" ;; esac
  library_flag="--standard-library-path=$library"
  case "$flags" in *--standard-library-path*) library_flag="" ;; esac
  # ../README.md#one-cache-for-every-test
  cache_flag="--cache-path=$here/.suite_cache"
  case "$flags" in *--cache-path*) cache_flag="" ;; esac
  case "$name" in the_cache_folder_is_a_setting|a_broken_cache_entry_is_read_again|a_formatted_file_is_cached_as_written|a_markup_file_is_lowered_again_when_an_answer_changes) cache_flag="" ;; esac
  # shellcheck disable=SC2086
  errors=$(cd "$project" && "$compiler" $library_flag $release_flag $cache_flag $flags --target-operating-system=linux --build 2>&1 1>/dev/null)
  if [ $? != 0 ]; then
    refusal=$(printf '%s\n' "$errors" | grep -m1 -E '_built_for_linux|a Linux build|for another system than this compiler')
    if [ -n "$refusal" ]; then echo "REFUSED $folder: $refusal"; exit 0; fi
    echo "FAIL $folder: it did not compile for Linux: $(printf '%s\n' "$errors" | sed "s#$copy#$folder#g" | head -5)"
    exit 0
  fi
  # ../README.md#a-program-that-compiles-is-told-no-error
  told=$(printf '%s\n' "$errors" | grep -F ': error: ')
  if [ -n "$told" ]; then
    echo "FAIL $folder: it compiled, and the compiler told an error: $(printf '%s\n' "$told" | sed "s#$copy#$folder#g" | head -5)"
    exit 0
  fi
  built_project=$folder
  [ "$project" != "$copy" ] && built_project=$folder/$name
  mkdir -p "$built_project/.spite" && cp -R "$project/.spite/build" "$built_project/.spite/build"
  printf '%s\n%s\n' "$copy" "${copy#"$here"/}" > "$built_project/.spite/built_in.txt"
  # ../README.md#every-failed-test-is-named
  if [ ! -f "$built_project/.spite/build/$name" ]; then
    echo "FAIL $folder: it compiled for Linux, and $built_project/.spite/build/$name is not there"
    exit 0
  fi
  echo "BUILT $folder"
  exit 0
fi
rm -rf -- "${copies:?}"
for built in tests/*/.spite/build tests/*/*/.spite/build; do
  [ -d "$built" ] && rm -rf -- "${built:?}" "${built%build}built_in.txt"
done
mkdir -p "$copies" .spite
# ../README.md#a-suite-runs-what-may-fail-first
whole=0
failed_file=$here/.suite_failed_on_linux.txt
if [ $# = 0 ]; then
  whole=1
  # ../README.md#a-test-says-what-it-expects
  for folder in tests/* conformance/*; do
    if [ -f "$folder/expected_exit_code.txt" ] || [ -f "$folder/expected_errors.txt" ]; then
      echo "$folder"
    elif [ -n "$(find "$folder" -name .spite -prune -o -type f -name '*.spite' -print | head -1)" ]; then
      echo "$folder"
    fi
  done > .spite/suite_every_test.txt
  changed=$( (git diff --name-only master -- tests conformance; git ls-files --others --exclude-standard -- tests conformance) 2>/dev/null | awk -F/ 'NF > 2 { print $1 "/" $2 }')
  # shellcheck disable=SC2046
  set -- $( { [ -f "$failed_file" ] && cat "$failed_file"; printf '%s\n' "$changed"; cat .spite/suite_every_test.txt; } |
    awk 'NR == FNR { known[$0] = 1; next } known[$0] && !seen[$0]++' .spite/suite_every_test.txt -)
fi
printf '%s\n' "$@" | grep '^conformance/' > .spite/suite_rules.txt
rules_failed=0
: > .spite/suite_rules_told.txt
if [ -s .spite/suite_rules.txt ]; then
  # shellcheck disable=SC2046
  { sh runner/conformance_on_linux.sh "$compiler" $(cat .spite/suite_rules.txt); echo $? > .spite/suite_rules_ran.txt; } | tee .spite/suite_rules_told.txt
  rules_failed=$(cat .spite/suite_rules_ran.txt)
  # shellcheck disable=SC2046
  set -- $(printf '%s\n' "$@" | grep -v '^conformance/')
  if [ $# = 0 ]; then
    rm -rf -- "${copies:?}"
    exit "$rules_failed"
  fi
fi
started=$(date +%s)
printf '%s\n' "$@" | SUITE_ON_LINUX_ONE=1 xargs -P "$jobs" -n 1 sh "$0" "$compiler" | tee .spite/suite_built.txt | grep --line-buffered -E '^(FAIL|REFUSED)'
# ../README.md#every-failed-test-is-named
printf '%s\n' "$@" | sed 's#/$##' | awk 'FILENAME != "-" { sub(/:$/, "", $2); told[$2] = 1; next }
  !told[$0] { print "FAIL " $0 ": its build ended and never said whether it passed" }' .spite/suite_built.txt - > .spite/suite_silent.txt
cat .spite/suite_silent.txt
cat .spite/suite_silent.txt >> .spite/suite_built.txt
built_lines=$(cat .spite/suite_built.txt)
built=$(printf '%s\n' "$built_lines" | grep -c '^BUILT')
refused=$(printf '%s\n' "$built_lines" | grep -c '^REFUSED')
build_failed=$(printf '%s\n' "$built_lines" | grep -c '^FAIL')
echo "$built built for Linux, $refused refused for Linux, $build_failed failed to build ($(( $(date +%s) - started )) s)"
asked=""
if [ "$whole" = 0 ]; then
  printf '%s\n' "$@" | sed 's#/$##' > .spite/suite_asked.txt
  asked=$here/.spite/suite_asked.txt
fi
{ SPITE_COMPILER=$compiler RUN_ON_LINUX_ASKED=$asked sh runner/run_on_linux.sh .; echo $? > .spite/suite_ran.txt; } | tee .spite/suite_run.txt
ran=$(cat .spite/suite_ran.txt)
if [ "$whole" = 1 ]; then
  sed -n 's/^FAIL \([^:]*\):.*/\1/p' .spite/suite_rules_told.txt .spite/suite_built.txt .spite/suite_run.txt > "$failed_file"
fi
rm -rf -- "${copies:?}"
[ "$build_failed" = 0 ] && [ "$ran" = 0 ] && [ "$rules_failed" = 0 ]
