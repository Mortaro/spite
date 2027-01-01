# Large programs and test runs compile with less time and memory (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. The cache belongs to another session, and so does desugaring.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Measure first, then change. In this order:

1. **mortaro/spite#1752**: a test run builds only what its tests call. This is the one that helps everybody, because every run of the suite pays for it. An older attempt may stand in the history: look at what `git log --grep=1752 --all` shows before you begin.
2. **mortaro/spite#1741**: asking what a function reads costs more with every class. The newest comment has a table.
3. **mortaro/spite#1702**: classes that hold each other.
4. **mortaro/spite#1709**: a release that may describe every class takes 3 GB and more. Number 1 may settle most of it.

Hold a limit with a count (how often a function ran, how many were built, bytes of memory), never with seconds. Say what the proofs still find afterwards: a faster study that finds less is no repair. mortaro/spite#1950 is done on your base already.
