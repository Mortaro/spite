#!/bin/bash
# time_it.sh OLD NEW [BASE]: run in your clone. Compares how long two release builds of the compiler take for the same program.
# OLD and NEW are paths of compilers. BASE is the commit both of them can build, by default where your branch left origin/next.
# Both compile compiler/workbench of BASE with the library of BASE, in turns, five times each, always from an empty cache.
OLD=$(realpath "$1") NEW=$(realpath "$2"); BASE=${3:-$(git merge-base HEAD origin/next)}
T=$(mktemp -d /tmp/time_it_XXXX) || exit 1
git archive "$BASE" compiler/workbench compiler/documentation standard_library documentation skills README.md | tar -x -C "$T" || exit 1
git -C "$T" init -q . ; cd "$T/compiler/workbench/workbench" || exit 1
export SPITE_ONLY_BUILDS=true TIMEFORMAT='%R %U'
once() { rm -rf ./cache_now; { time "$2" --release --cache-path=./cache_now --standard-library-path="$T/standard_library" --executable-path="./out_$1" < /dev/null > "said_$1.txt" 2>&1 || echo "$1 FAILED: $(grep -m1 error "said_$1.txt")"; } 2>> "times_$1.txt"; }
for round in 1 2 3 4 5; do if [ $((round % 2)) = 1 ]; then once old "$OLD"; once new "$NEW"; else once new "$NEW"; once old "$OLD"; fi; done
grep FAILED times_*.txt && exit 1
middle() { sort -n "$1" | sed -n 3p; }
told() { awk '{print $1}' "times_$1.txt" | sort -n | tr '\n' ' '; }
echo "| Compiler | seconds, five runs | middle | processor seconds, middle |"; echo "|---|---|---|---|"
for c in old new; do awk '{print $2}' "times_$c.txt" > "work_$c.txt"; awk '{print $1}' "times_$c.txt" > "wall_$c.txt"; echo "| $c | $(told $c)| $(middle wall_$c.txt) | $(middle work_$c.txt) |"; done
echo "new takes $(awk -v a="$(middle wall_old.txt)" -v b="$(middle wall_new.txt)" 'BEGIN{printf "%.0f", 100*b/a}') % of the time of old"
