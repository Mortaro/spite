#!/bin/bash
# scripts/development_start_against.sh <old compiler> <source folder> <program folder> [-- <flags>...]
# Holds a cold development start of a big program to the old compiler's (documentation/development_builds.md, section 6;
# mortaro/spite#881: a cold `--hot-reload` start of Slop's slop_check went from 104 s to 424 s and stopped before
# its first output, while the small program the step was timed on stayed fast).
#
# For ROUNDS rounds (default 2), each compiler in turn, old first: makes a fresh copy of <source folder> (without
# its .git and .spite folders, so every run starts cold and writes its fixes into its own copy), runs
# development_start_timing.sh once (RUNS=1) in <program folder>, named from the source folder, with the flags
# after -- (default --hot-reload), and keeps what the program printed. SETTLE (default 30) is how long a run keeps
# going after the program's first line, so the outputs compared hold more than one line.
#
# Exits 1 when this compiler (SPITE, default .spite/spite.exe):
# - takes more than SLOWER percent (default 10) plus 5 s longer to the first output line than the old one, in its
#   best round against the old one's best round;
# - prints another first line, or a line the old run printed at the same place differs (results must stay the same
#   in both build kinds, D4530);
# - stops before the program printed anything.
# Run it on a copy you can spare: every round copies the whole source folder. Needs python with psutil.
#   scripts/development_start_against.sh old.exe ../slop checks/slop_check -- --hot-reload --standard-library-path=...
set -u
here=$(cd "$(dirname "$0")" && pwd)
usage="usage: development_start_against.sh <old compiler> <source folder> <program folder> [-- <flags>...]"
old=${1:?$usage}
source=${2:?$usage}
program=${3:?$usage}
shift 3
flags=(--hot-reload)
if [ $# -gt 0 ]; then
    [ "$1" = -- ] || { echo "$usage"; exit 2; }
    shift
    flags=("$@")
fi
new=${SPITE:-$here/../.spite/spite.exe}
rounds=${ROUNDS:-2}
slower=${SLOWER:-10}
work=$(mktemp -d "${TMPDIR:-/tmp}/development_start_against.XXXXXX")
copy=$work/copy
results=$work/results
mkdir -p "$results"
failed=0

# best_of NAME: the smallest first-output time of NAME's runs, in tenths of a second
best_of() {
    sort -n "$results/$1.times" | head -1
}

for round in $(seq 1 "$rounds"); do
    for name in old new; do
        compiler=$old
        [ $name = new ] && compiler=$new
        rm -rf -- "${copy:?}"
        mkdir -p "$copy"
        tar -C "$source" --exclude=./.git --exclude=.spite -cf - . | tar -xf - -C "$copy"
        said=$(SPITE=$compiler RUNS=1 SETTLE=${SETTLE:-30} bash "$here/development_start_timing.sh" "$copy/$program" \
            -- "${flags[@]}" 2>&1)
        line=$(echo "$said" | grep "^run 1:")
        echo "round $round $name: ${line#run 1: }"
        printed="$copy/$program/.spite/timing_run_1.out"
        [ -f "$printed" ] && tr -d '\r' < "$printed" > "$results/$name.$round.out"
        first=$(echo "$line" | sed -n 's/.*first output \([0-9.]*\) s.*/\1/p')
        if [ -z "$first" ] || echo "$line" | grep -q "(nothing printed"; then
            echo "  $name printed nothing in round $round"
            [ $name = new ] && failed=1
            first=99999
        fi
        echo "$first" | awk '{ printf "%d\n", $1 * 10 }' >> "$results/$name.times"
    done
    old_out=$results/old.$round.out
    new_out=$results/new.$round.out
    if [ -f "$old_out" ] && [ -f "$new_out" ]; then
        lines=$(wc -l < "$old_out")
        new_lines=$(wc -l < "$new_out")
        [ "$new_lines" -lt "$lines" ] && lines=$new_lines
        if ! cmp -s <(head -n "$lines" "$old_out") <(head -n "$new_lines" "$new_out" | head -n "$lines"); then
            echo "  round $round: the programs printed different lines:"
            diff <(head -n "$lines" "$old_out") <(head -n "$lines" "$new_out") | head -10
            failed=1
        fi
    fi
done
old_best=$(best_of old)
new_best=$(best_of new)
allowed=$(( old_best + old_best * slower / 100 + 50 ))
echo "best first output: old $(( old_best / 10 )).$(( old_best % 10 )) s, new $(( new_best / 10 )).$(( new_best % 10 )) s"
if [ "$new_best" -gt "$allowed" ]; then
    echo "the new compiler's cold start is slower than the old one's by more than $slower% and 5 s"
    failed=1
fi
rm -rf -- "${work:?}"
exit $failed
