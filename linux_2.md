# The last failing tests on Linux, and hot reload there (2026-12-25 08:55)

mortaro/spite#1382 is read and lands with landing 12; leave its branch as it is. Start a new branch from `next` (a64c16723, landing 11), get the offered compiler again, and open a draft pull request with your first push. `how_to_work.md` holds as before.

Landing 10's whole run on Linux: 7 of 4,811 fail (57 with landing 9), and all of `conformance/` passes. One of the seven is mortaro/spite#1272 and repaired elsewhere. The other six are yours:

1. **mortaro/spite#297, hot reload on Linux.** Four tests fail:
   - `hot_reload_start_lists_a_class_a_save_adds`: went on with the old code and didn't report the save's error. With landing 11's compiler it passed once, nearly alone. Run it 20 times, also with four other programs beside it: a save that is lost without a word is the worst of the four.
   - `hot_reload_a_save_that_wraps_a_getter_builds_whole`: the wrapper doesn't run on the getter. On Windows it passes with a release build of the compiler and fails with a slow development build of it, and so does `hot_reload_start_lists_a_class_a_save_adds`. So look first whether the test only runs out of its own time limit.
   - `hot_reload_adds_and_removes_functions`: said it rebuilt the compiler's own functions although nothing changed. Passed once with landing 11, so the same 20 runs.
   - `a_development_build_used_on_another_program_never_reloads_itself`: prints a "repl listening" line the test doesn't expect, and rebuilds one class fewer.
   Then go through the issue's open boxes. Every `hot_reload_*`, REPL and MCP test that `runs_on.txt` keeps from Linux gets looked at once: run it there, or write the reason beside it. Logic both systems need stands in one place (D5058), never twice.
2. **mortaro/spite#215, the suite passes on Linux.** `a_program_that_runs_a_process_carries_no_reflection` and `a_function_proven_listed_describes_no_other_class`: a development build for Linux carries the part of the library that opens foreign libraries, with its reflection, 1,140 functions instead of 435. Release builds are right. Find what reaches it and cut that, so a start on Linux gets quicker too; measure the first line of a hello before and after. Your `subscribes` test belongs here as well.
(mortaro/spite#1349 stood here. It is proven and closed.)

mortaro/spite#1457, appending to a list shown in a brace, isn't yours, and neither are mortaro/spite#1364 and mortaro/spite#1380.

At most these two in the pull request. Push after every finished step. When they are done: the whole Linux suite once, results in the pull request, then take it out of draft.
