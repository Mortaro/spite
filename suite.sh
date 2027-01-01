#!/bin/bash
# suite.sh COMPILER MODE [JOBS] [TOPIC...]: runs every test of the last commit of this checkout, one program for each folder of tests/, and times it.
# MODE is release or development. COMPILER is the path of a built compiler (its .functions file beside it). JOBS is half the processors without a number.
# Start it in the repository. It writes suite_MODE.txt there: a line for each folder, the failed tests, and a table for the pull request at the end.
set -u
compiler=$(realpath "${1:?the path of a compiler}"); [ -x "$compiler" ] || { echo "there is no compiler at $compiler"; exit 1; }; mode=${2:?release or development}; shift 2
case $mode in release|development) ;; *) echo "MODE is release or development"; exit 1;; esac
processors=$(nproc); jobs=$(( processors / 2 > 0 ? processors / 2 : 1 ))
case ${1:-} in [0-9]*) jobs=$1; shift;; esac
root=$(git rev-parse --show-toplevel) || exit 1; cd "$root" || exit 1
commit=$(git rev-parse HEAD); [ -z "$(git status --short | grep -v '^??')" ] || echo "note: changes that aren't committed are not tested"
result=$root/suite_$mode.txt; logs=$root/suite_$mode; mkdir -p "$logs"; rm -f "$logs"/*.txt; : > "$result"
work=$(mktemp -d "${TMPDIR:-/tmp}/suite.XXXXXX"); trap 'rm -rf "${work:?}"' EXIT
topics=${*:-$(git ls-tree -d --name-only HEAD:tests | grep -v '^\.')}
one() {
  topic=$1; here=$(mktemp -d "$work/XXXXXX"); begin=$SECONDS; flag=; [ "$mode" = release ] && flag=--release; more=
  [ "$topic" = pages ] && more="programs/.programs/a_healed_shop"
  [ "$topic" = compiling ] && more=$(git show HEAD:tests/compiling/printed_classes_pass_as_the_tests_do/printed_classes_pass_as_the_tests_do.spite | grep -oE '^    "[a-z_]+/[a-z0-9_/.]+"' | tr -d ' "' | tr '\n' ' ')
  git clone -q -s -n "$root" "$here/spite"
  { printf '/*\n!/tests/*/\n/tests/.shared/\n/tests/%s/\n' "$topic"; for folder in $more; do echo "/tests/$folder/"; done; } > "$here/pattern"
  what=--test; [ "$topic" = style ] && { what=--test=Tests.Style; echo "/*" > "$here/pattern"; } # its rules look at every test there is
  git -C "$here/spite" sparse-checkout set --no-cone --stdin < "$here/pattern"; git -C "$here/spite" checkout -q "$commit"
  built=$here/spite/compiler/compiler/.spite/build; mkdir -p "$built"; cp "$compiler" "$built/compiler"
  functions=${compiler%.exe}.functions; [ -f "$functions" ] && cp "$functions" "$built/compiler.functions"
  cd "$here/spite/tests" || return
  timeout 7200 "$built/compiler" $what $flag --standard-library-path=../standard_library < /dev/null > "$logs/$topic.txt" 2>&1; code=$?
  log=$logs/$topic.txt
  echo "$topic: exit $code after $((SECONDS-begin)) s, pass $(grep -c '^pass ' "$log") fail $(grep -c '^fail ' "$log") skip $(grep -c '^skip ' "$log") errors $(grep -c ': error: ' "$log")" | tee -a "$result"
  cd /; rm -rf "${here:?}"
}
export -f one; export compiler mode work root commit logs result
begin=$SECONDS
for topic in $topics; do echo "$(git ls-tree -r --name-only "HEAD:tests/$topic" | wc -l) $topic"; done | sort -rn | awk '{print $2}' | xargs -P "$jobs" -I{} bash -c 'one {}'
took=$((SECONDS-begin)); count() { cat "$logs"/*.txt | grep -c "^$1 "; }
broken=$(grep -E "^[a-z_]+: exit" "$result" | grep -vE "exit 0 .*pass [1-9]|exit 1 .*fail [1-9][0-9]* skip [0-9]* errors 0" | cut -d: -f1 | tr "\n" " " | sed "s/ $//")
{ echo; cat "$logs"/*.txt | grep '^fail ' | cut -c1-200; echo
  echo "| Whole suite, \`$mode\` | |"; echo "|---|---|"; echo "| Time | $((took/60)) min $((took%60)) s |"
  echo "| Machine | $processors processors, $(awk '/MemTotal/{printf "%d", $2/1048576}' /proc/meminfo) GB of memory, $jobs folders at once |"
  echo "| Slowest folders | $(grep -oE '^[a-z_]+: exit [0-9]+ after [0-9]+ s' "$result" | awk '{print $5, $1}' | sort -rn | head -5 | awk '{printf "%s%s %s s", (NR>1?", ":""), substr($2,1,length($2)-1), $1}') |"
  [ -z "$broken" ] || echo "| **Without a whole result** | $broken: their tests didn't compile or the run was stopped, see \`suite_$mode/\` |"
  echo "| Tests | $(count pass) passed, $(count fail) failed, $(count skip) skipped, of ${commit:0:9} |"; } | tee -a "$result"
[ "$(count fail)" = 0 ] && [ -z "$broken" ] && [ "$(count pass)" != 0 ]
