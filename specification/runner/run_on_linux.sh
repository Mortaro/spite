#!/bin/sh
# run_on_linux.sh [FOLDER]: on Linux, runs every test of FOLDER (default: here; linux_suite.sh gives the copied .linux_suite) built
# for Linux (tests/<name>/.spite/build/<name>, or tests/<name>/<name>/.spite/...), and compares its exit code and
# both streams with expected_exit_code.txt and expected_output.txt as the runner does (trimmed, `...` stands for any
# text; `allocations: A frees: A`, or any `allocations: A frees: F` line with A equal to F, asks only that, as the system's own library objects differ;
# arguments.txt is split with the shell's quoting; the copy's folder named in built_in.txt, beside the test or in its .spite
# folder, reads as the test's). Prints FAIL per failing test and a count; exits 1 on a failure. ../README.md#the-suite-on-linux
cd "${1:-.}" || exit 1
mkdir -p .spite
shared_cache=$(pwd)/.suite_cache
limit=${SPITE_TIME_LIMIT:-120}
failed=0
passed=0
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
{ text[file] = text[file] $0 "\n" }
END {
  got_count = split(trimmed(text[1]), got_lines, "\n")
  wanted_count = split(trimmed(text[2]), wanted_lines, "\n")
  if (got_count != wanted_count) exit 1
  for (line = 1; line <= wanted_count; line++) if (!line_matches(got_lines[line], wanted_lines[line])) exit 1
}'
for wanted_file in tests/*/expected_exit_code.txt; do
  folder=$(dirname "$wanted_file")
  name=$(basename "$folder")
  project=$folder
  [ -d "$folder/$name/.spite" ] && project=$folder/$name
  executable=$project/.spite/build/$name
  if [ ! -f "$executable" ]; then
    if [ -f "$folder/runs_on.txt" ] && [ "$(tr -d '\r\n' < "$folder/runs_on.txt")" = linux ]; then
      echo "FAIL $folder: $executable was not built (run the runner for Linux on Windows first)"; failed=$((failed + 1))
    fi
    continue
  fi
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
  written=$(tr -d '\r\n' < "$wanted_file")
  wanted=$(( (written % 256 + 256) % 256 ))
  if [ "$code" = 124 ] && [ "$wanted" != 124 ]; then
    echo "FAIL $folder: stopped after $limit seconds, the program did not finish"; failed=$((failed + 1)); continue
  fi
  if [ "$code" != "$wanted" ]; then
    echo "FAIL $folder: it answered $code, and $written was expected (its last 8 bits, $wanted, on Linux)"
    printf '%s\n' "$output" | head -5 | sed 's/^/  /'
    failed=$((failed + 1)); continue
  fi
  expected=$folder/expected_output.txt
  [ -f "$folder/expected_output_on_linux.txt" ] && expected=$folder/expected_output_on_linux.txt
  if [ -f "$expected" ]; then
    if ! printf '%s\n' "$output" | awk "$compare" - "$expected"; then
      echo "FAIL $folder: the output differs"
      printf '  expected: %s\n' "$(tr -d '\r' < "$expected")"
      printf '  got:      %s\n' "$output"
      failed=$((failed + 1)); continue
    fi
  fi
  passed=$((passed + 1))
done
echo "$passed passed, $failed failed"
[ "$failed" = 0 ]
