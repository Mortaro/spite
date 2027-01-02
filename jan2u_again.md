# Parts that stood still (2027-01-02, 21:30 UTC)

Each of these had a session that no longer works. Find your part by its name; only that one is yours. Base: `landing_54`. Where a pull request is named, make your branch from its head (`git fetch origin pull/N/head`), merge `landing_54`, open a pull request of your own that says "continues #N", and keep its commits with their authors.

## again_waiting_calls: mortaro/spite#219, continues pull request 2073

File reads in a row start together. It went back with one question: does it pay? Measure three programs: many small files, a few large ones, files already in the system's memory; one thread and many. Keep the rewrite only where it is clearly faster and make the compiler recognise that case (D5797). Nothing may be slower.

## again_small_dictionaries: mortaro/spite#2098, continues pull request 2100

A dictionary of at most eight keys is asked without a hash table. It went back to be timed: build the compiler with your change, then let the old and the new one compile the compiler, five times each in turns, and the small programs of the issue. Write both tables. A limit other than eight is fine if the numbers say so.

## again_lone_loops: mortaro/spite#2092 and #2091, continues pull request 2108

A loop that loses its threads says why. Since landing 49 each band asks about its own chunk right before it runs it, and only chunks that hold an object which something else holds too wait (`high_optimization_passes/banded_loops/held_chunks.spite`; optimizations.md, "Each band checks the objects of a chunk before it runs it"). Keep the message for the cases where the whole list is still asked first, and take out what only served the old check. One message for one cause, not one for each place. Hand in #2092 first. Then #2091 under D5815: an object that several items hold never costs the loop its threads, and no program is rewritten for it.

## again_started_processes: mortaro/spite#1081, continues pull request 2125

Keep its names (D5818 allows them; drop "wait for Mortaro" from the row), the job object, freezing the tree, and pipes only when asked. Each Linux fault was seen in a run. L is `standard_library/linux/spite/process.spite`.

1. `_start` already ignores SIGPIPE. Hearing it again sets it to default, so after one `write_string` the program dies at its next write into a closed pipe. Delete `_hear_broken_pipes`.
2. `stop()` ended a stranger: when the program was started with SIGCHLD ignored, the number of an ended child is free at once. Ask `waitid` (WEXITED, WNOHANG, WNOWAIT; a row in `system_routines.spite`) about our own child instead of reading /proc. ECHILD means it is gone: send nothing then. For descendants check that the parent in their stat is the one you froze.
3. A wrong exit code without a word when the child belongs to another user, since /proc hides it. `waitid` repairs this too.
4. An ask right after `start()` was refused 72 times in 200, because the child has no group yet: while it runs and there is no group, rest a moment and ask again. In the child set SIGTERM, SIGINT and SIGHUP to default before `setpgid`.
5. `Process("exit", ["3"])` gives 3 from `run()` and 127 after `start()`. Leave the shell's own commands without `exec`, as Windows does.
6. processes.md: "ends when your program ends" is false on Linux. Say what is true.
7. processes.md: when the started program has ended by itself, `stop()` answers true on Linux, but what it left in another session runs on. Say so, and that a program with a window doesn't hear the ask on Windows.
8. Each `Process` that is let go keeps two Windows handles: add the disposal (`dispose_foreign_resources()` since landing 54).
9. `skills/spite/reference.md` doesn't know the new functions. A test for each of 1 to 5.
10. Decided: a started program shares our console on Windows. The compile server must outlive the terminal: give it a way of its own inside the library, not public, and a test that it has no console of ours.

Then the second half (any process, `RunningProcess`, `program.process`) in a pull request of its own: everything other languages let a program do with a process, never to be confused with `Program`, though a program can link to its own process.

## again_file_changes: mortaro/spite#1093, continues pull request 2124

Two functions: `on_file_change(path, f)` runs at each change, `now_and_on_file_change(path, f)` also once at once; `changes()` stays. What is missing is box 6: the functions run by themselves, without the program asking. Find where a program rests (the end of its entry class, a window's frame, `sleep`, a server that waits) and deliver there; a function never runs in the middle of another. Then `deliver_changes()` goes.

## again_compiler_calls: mortaro/spite#1959, then #1698

What stands under `compiler_calls` in `jan2m_taken_over.md`.

## again_both_systems: mortaro/spite#1579

What stands under `both_systems` in `jan2m_taken_over.md`.

## again_defaults: mortaro/spite#122 and #468

#122: a deep copy of a graph still makes defaults that it replaces right after. #468: a construction from literals with no side effect is built once. Landing 54 brings the shared empty list (#1129, D5859 to D5861, optimizations.md "An empty list default is shared until it is changed"): read it first, both stand on the same question, who may change the object. Measure what is left of each issue with `--debug-memory` before you build. One pull request for each.

## again_useful_fallbacks: mortaro/spite#1591

`jan1_useful_fallbacks.md` of this branch describes it. Since then the trail has become one for each thread (D5857, landing 53): begin from there. Numbers first: take fifty real crash reports of the tests, and count which lines helped to name the cause. Then leave out what is implied by a line that stays. Never drop the line closest to the crash.

## again_saves: mortaro/spite#870

Five boxes are open; its comments tell the state. Take the one whose measurement stands out first, hand it in alone, and go on. Landing 53 holds "a save studies only what it reaches" (#2153, pull request 2159): don't build it twice.
