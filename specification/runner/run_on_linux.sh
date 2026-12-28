#!/bin/sh
# run_on_linux.sh [FOLDER]: on Linux, runs every test of FOLDER (default: here; linux_suite.sh gives the copied .linux_suite) built
# for Linux (tests/<name>/.spite/build/<name>, or tests/<name>/<name>/.spite/...), and compares its exit code and
# both streams with expected_exit_code.txt and expected_output.txt as the runner does (trimmed, `...` stands for any
# text; the lines of ../README.md#which-build-a-test-is are left out; `allocations: A frees: A`, or any `allocations: A frees: F` line with A equal to F, asks only that, as the system's own library objects differ;
# arguments.txt is split with the shell's quoting; the copy's folder named in built_in.txt, beside the test or in its .spite
# folder, reads as the test's). Runs SPITE_JOBS tests at once (default 4), then those with runs_alone.txt one at a time, and
# prints in that order FAIL per failing test, a count every 50 tests and one at the end; exits 1 on a failure. With
# RUN_ON_LINUX_ASKED naming a file of test folders (suite_on_linux.sh given some), it runs and counts only those.
# ../README.md#the-suite-on-linux
script=$(cd "$(dirname "$0")" && pwd)/$(basename "$0")
[ "${RUN_ON_LINUX_ONE:-}" = 1 ] || { cd "${1:-.}" || exit 1; }
mkdir -p .spite
shared_cache=$(pwd)/.suite_cache
results=$(pwd)/.spite/run_results
limit=${SPITE_TIME_LIMIT:-120}
jobs=${SPITE_JOBS:-4}
compare='
function trimmed(text) { gsub(/\r/, "", text); sub(/^[ \t\n]+/, "", text); sub(/[ \t\n]+$/, "", text); return text }
function balanced(line,   parts) {
  if (line !~ /^allocations: [0-9]+ frees: [0-9]+$/) return 0
  split(line, parts, " ")
  return parts[2] == parts[4]
}
function line_matches(got, wanted,   at, rest, piece, found, start) {
  if (wanted == "allocations: A frees: A" || balanced(wanted)) return balanced(got)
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
FNR == 1 { file++ }
{ $0 = prompted $0; prompted = "" }
index($0, "spite> spite: repl listening on 127.0.0.1:") == 1 { prompted = "spite> "; next }
index($0, "spite: repl listening on 127.0.0.1:") == 1 || index($0, "spite: the compile server is still reading the program") == 1 { next }
{ text[file] = text[file] $0 "\n" }
END {
  got_count = split(trimmed(text[1]), got_lines, "\n")
  wanted_count = split(trimmed(text[2]), wanted_lines, "\n")
  if (got_count != wanted_count) exit 1
  for (line = 1; line <= wanted_count; line++) if (!line_matches(got_lines[line], wanted_lines[line])) exit 1
}'
run_test() {
  folder=$1
  name=$(basename "$folder")
  project=$folder
  [ -d "$folder/$name/.spite" ] && project=$folder/$name
  executable=$project/.spite/build/$name
  input=/dev/null
  [ -f "$folder/input.txt" ] && input=$folder/input.txt
  arguments=""
  [ -f "$folder/arguments.txt" ] && arguments=$(tr -d '\r\n' < "$folder/arguments.txt")
  eval "set -- $arguments"
  # ../README.md#one-cache-for-every-test
  cache=$shared_cache
  case "$name" in the_cache_folder_is_a_setting|a_broken_cache_entry_is_read_again|a_formatted_file_is_cached_as_written|a_markup_file_is_lowered_again_when_an_answer_changes) cache="" ;; esac
  if [ -n "$cache" ]; then
    output=$(CACHE_PATH=$cache timeout "$limit" "$executable" "$@" < "$input" 2>&1)
  else
    output=$(timeout "$limit" "$executable" "$@" < "$input" 2>&1)
  fi
  code=$?
  built_in=$folder/built_in.txt
  [ -f "$project/.spite/built_in.txt" ] && built_in=$project/.spite/built_in.txt
  if [ -f "$built_in" ]; then
    output=$(printf '%s\n' "$output" | awk -v folder="$folder" '
      FNR == NR { sub(/\r$/, ""); if ($0 != "") places[++count] = $0; next }
      { for (place = 1; place <= count; place++) while ((at = index($0, places[place])) > 0)
          $0 = substr($0, 1, at - 1) folder substr($0, at + length(places[place])); print }' "$built_in" -)
  fi
  written=$(tr -d '\r\n' < "$folder/expected_exit_code.txt")
  wanted=$(( (written % 256 + 256) % 256 ))
  # ../README.md#a-test-about-one-system
  about=$(awk '{ sub(/\r$/, ""); gsub(/^[ \t]+|[ \t]+$/, "") }
    before ~ /^func .*\{$/ && /^fallback build\.target_operating_system == "(windows|linux)"$/ { split($0, part, "\""); print part[2]; exit }
    { before = $0 }' "$project/$name.spite" 2>/dev/null)
  if [ -n "$about" ] && [ "$about" != linux ]; then
    left=$(printf '%s\n' "$output" | grep -v '^spite: repl listening on 127\.0\.0\.1:' | tr -d ' \t\r\n')
    if [ "$code" != 0 ] || [ -n "$left" ]; then
      echo "FAIL $folder: it is about $about only, so here it prints nothing and ends with 0, and it answered $code"
      printf '%s\n' "$output" | head -5 | sed 's/^/  /'
      return 1
    fi
    echo "skipped: $folder: it is about $about only"
    return 3
  fi
  if [ "$code" = 124 ] && [ "$wanted" != 124 ]; then
    echo "FAIL $folder: stopped after $limit seconds, the program did not finish"; return 1
  fi
  if [ "$code" != "$wanted" ]; then
    echo "FAIL $folder: it answered $code, and $written was expected (its last 8 bits, $wanted, on Linux)"
    printf '%s\n' "$output" | head -5 | sed 's/^/  /'
    return 1
  fi
  expected=$folder/expected_output.txt
  [ -f "$folder/expected_output_on_linux.txt" ] && expected=$folder/expected_output_on_linux.txt
  if [ -f "$expected" ]; then
    if ! printf '%s\n' "$output" | awk "$compare" - "$expected"; then
      echo "FAIL $folder: the output differs"
      printf '  expected: %s\n' "$(tr -d '\r' < "$expected")"
      printf '  got:      %s\n' "$output"
      return 1
    fi
  fi
  return 0
}
if [ "${RUN_ON_LINUX_ONE:-}" = 1 ]; then
  name=$(basename "$1")
  run_test "$1" > "$results/.$name.said"
  { echo $?; cat "$results/.$name.said"; } > "$results/.$name.told" && mv "$results/.$name.told" "$results/$name"
  rm -f "$results/.$name.said"
  exit 0
fi
rm -rf -- "${results:?}"
mkdir -p "$results"
: > .spite/run_together.txt
: > .spite/run_alone.txt
: > .spite/run_order.txt
for folder in tests/*; do
  [ -n "${RUN_ON_LINUX_ASKED:-}" ] && ! grep -qxF "$folder" "$RUN_ON_LINUX_ASKED" && continue
  name=$(basename "$folder")
  project=$folder
  [ -d "$folder/$name/.spite" ] && project=$folder/$name
  executable=$project/.spite/build/$name
  # ../README.md#a-test-says-what-it-expects
  if [ ! -f "$folder/expected_exit_code.txt" ]; then
    if [ -f "$executable" ] && [ -n "$(find "$folder" -name .spite -prune -o -type f -name '*.spite' -print | head -1)" ]; then
      printf '1\nFAIL %s: it has no expected_exit_code.txt\n' "$folder" > "$results/$name"
      echo "$folder" >> .spite/run_order.txt
    fi
  elif [ ! -f "$executable" ]; then
    if [ -f "$folder/runs_on.txt" ] && [ "$(tr -d '\r\n' < "$folder/runs_on.txt")" = linux ]; then
      printf '1\nFAIL %s: %s was not built (run the runner for Linux on Windows first)\n' "$folder" "$executable" > "$results/$name"
      echo "$folder" >> .spite/run_order.txt
    fi
  elif [ -f "$folder/runs_alone.txt" ]; then
    echo "$folder" >> .spite/run_alone.txt
  else
    echo "$folder" >> .spite/run_together.txt
    echo "$folder" >> .spite/run_order.txt
  fi
done
cat .spite/run_alone.txt >> .spite/run_order.txt
{
  RUN_ON_LINUX_ONE=1 xargs -r -P "$jobs" -n 1 sh "$script" < .spite/run_together.txt
  RUN_ON_LINUX_ONE=1 xargs -r -n 1 sh "$script" < .spite/run_alone.txt
} < /dev/null &
running=$!
total=$(wc -l < .spite/run_order.txt)
failed=0
passed=0
known=0
skipped=0
while read -r folder; do
  name=$(basename "$folder")
  while [ ! -f "$results/$name" ] && kill -0 "$running" 2>/dev/null; do sleep 1; done
  [ -f "$results/$name" ] || printf '1\nFAIL %s: it ended and never said whether it passed\n' "$folder" > "$results/$name"
  code=$(head -1 "$results/$name")
  if [ "$code" = 3 ]; then
    skipped=$((skipped + 1))
    tail -n +2 "$results/$name"
  elif [ -f "$folder/known_fault.txt" ] && ! grep -q ' on windows' "$folder/known_fault.txt"; then
    issue=$(tr -d '\r\n' < "$folder/known_fault.txt")
    if [ "$code" = 0 ]; then
      failed=$((failed + 1)); echo "FAIL $folder: it passes now, so $issue no longer breaks it: delete its known_fault.txt"
    else
      known=$((known + 1)); echo "known fault: $folder: $issue is open, nothing new"
    fi
  else
    if [ "$code" = 0 ]; then passed=$((passed + 1)); else failed=$((failed + 1)); fi
    tail -n +2 "$results/$name"
  fi
  told=$((passed + failed + known + skipped))
  if [ $((told % 50)) = 0 ] && [ "$told" != "$total" ]; then echo "$told of $total run: $passed passed, $failed failed"; fi
done < .spite/run_order.txt
wait "$running"
[ "$known" = 0 ] || echo "$known known faults, not counted as failed: each one's known_fault.txt names its issue"
[ "$skipped" = 0 ] || echo "$skipped skipped: each one is about the other system only"
echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
