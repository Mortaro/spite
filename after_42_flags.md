# The compiler has fewer flags (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. Another session gives the fixes and rules a common type. The command line, its settings and its pages are yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Decided by Mortaro in D5690, D5692 and D5695. In this order, each finished and pushed before the next:

1. **mortaro/spite#1951**: `--eval=<line>` replaces `--connect --command=<line>`, and `--repl` goes into the program that runs already.
2. **mortaro/spite#1952**: `--release` builds and never runs; `--build`, `--development` and `--optimized` go.
3. **mortaro/spite#1954**: `--inspect=<what>` replaces five flags.

About 100 test files name these flags, and other sessions are changing tests too. So make the large replacements with a small script, put the script into the pull request's text, and keep them in commits of their own: then the merge can run it again instead of solving conflicts by hand.

For the third box of #1952 (how tests get a development executable that isn't run), choose the smallest way that no program's author sees, and say in the pull request why. Nothing of it may appear in `--help`.

A flag that is gone is an unknown flag like any other. The compiler doesn't mention or translate old ones (D5237). The library's `Build` loses the fields that go; nothing new is added to the library.

Not yours: mortaro/spite#1953 (the optimization report) and mortaro/spite#1959 come later.
