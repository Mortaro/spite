# What a system decides stands with the system (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. The sleeps of tests and the scheduler belong to others.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Decided by Mortaro in D5659: no `if` for a system in the passes and in what prints machine code. In this order:

1. **mortaro/spite#1682**: each calling convention is a class that answers where things go, and the flags that only tell Windows from Linux are gone.
2. **mortaro/spite#1678**: one place names every system.
3. **mortaro/spite#1507**, only the first two boxes: the check over the library's sources, and the list of what shared code asks of a system.

These are refactors: programs come out the same, byte for byte, for both systems. You can show that on Linux, because the compiler builds for Windows too (`--target-operating-system=windows`): build every test program that builds for each system before and after, and compare the files. The main session repeats it on Windows.

Leave the heap alone (mortaro/spite#1679).
