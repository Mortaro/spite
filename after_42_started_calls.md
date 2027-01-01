# Started calls and singletons (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. Lowering and the scheduler are yours. Desugaring, the fixes and the sleeps of tests belong to others.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Three bugs, each with its complete program in the issue. They touch the same code, so read all three before you begin.

1. **mortaro/spite#1957**: two started calls that first ask for the same singleton stop the program. The second one has to wait until the singleton is made.
2. **mortaro/spite#1956**: a line after a frame loop doesn't wait for a call that a singleton's constructor started. This one is silent, so it matters most.
3. **mortaro/spite#1958**: functions that hold a lock wait in place and can stand still in a correct program. It is the largest: begin it only when the first two are pushed, and if it needs more than this session, write down what you found and leave it.

Start from `compiler/documentation/optimizations.md` ("A started call outside a frame loop waits in place"), the page about concurrency, and pull request #1936, which found them. A singleton that really reaches itself must still be told. Run each program a few hundred times with several threads, and look at what an ordinary read of a singleton costs afterwards: it must stay as cheap as it is.
