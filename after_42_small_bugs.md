# Five bugs and one shared cache (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. Lowering of started calls, hot reload and the command line belong to others.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

The small ones first:

1. **mortaro/spite#1949**: taking a decided class test out of an `and` leaves a value where a Boolean is needed. The fix has to write `!= null` there.
2. **mortaro/spite#1428**, only the last box: a test for each of the two messages a program can reach. mortaro/spite#1936 has one of them already (`calls_that_stand_still_are_told`).
3. **mortaro/spite#1324**, the last box: the message of a text that grows too large names the program's own line. Read the newest comment first. If it needs a walk over the saved frames, look at how a `crash` finds its lines.
4. **mortaro/spite#1506**: a program that reads a class from bytes keeps the attributes it doesn't read. Read D5574 first. What doesn't match has to be refused, and damaged bytes must answer `null` and never stop the program.
5. **mortaro/spite#1955** (D5691): compiles that start together don't each fill the cache. Count bytes, as the issue does. A build that is killed must never make another one wait, and a damaged or half-written entry counts as missing.
