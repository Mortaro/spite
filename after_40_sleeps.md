# A test never waits for a sleep: bring it up to date (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is the branch `landing_41`**, not `next`: `git fetch origin landing_41 && git reset --hard origin/landing_41` on your own `claude/...` branch. It lands next and holds what your work needs. The released compiler builds it. Open the pull request against `next` all the same.
- Get the compiler of the latest release, as `how_to_work.md` says at its top.
- Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that. Commits you take over keep the line they have.
- Open a draft pull request against `next` with your first push, and push at least every 30 minutes. The owner's own PC loses its power again and again today, so nothing waits there for you.
- A test counts only when you have run it, and only when it fails without your repair. No test may depend on how long something takes: count something instead (D5674).
- At the end: all topics of `tests/` once, in both builds, with the compiler you built (or the released one, if you changed only tests). Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

One thing: pull request #1898, branch `a_test_jumps_over_its_sleeps` (mortaro/spite#1494, decided in D5553). It was read and found sound, but it is older than landings 35 to 41.

1. Merge `origin/a_test_jumps_over_its_sleeps` into your branch. Where both changed a place, keep what `landing_41` does and fit the idea in.
2. `context.plan.jumps_over_sleeps` and `BuildPlan`: the build plan went with mortaro/spite#1632. Its question becomes one of the environment, in the form the others have there.
3. `spite --test` compiles many tests in parts now (`compiler/compiler/testing/`, mortaro/spite#1798), and each test runs in a process of its own. Check that every part and every process jumps, and that a program a test starts does not.
4. It changes the library and the compiler together: the first build uses the library the released compiler carries (leave `--standard-library-path` out), the second round uses the new one. Build two rounds, and say in the pull request how you did it, step by step: the landing has to repeat it.
5. Look for tests that sleep and could be simpler now. Name them, change none.
6. Tests that must still wait for real: anything with a process, a connection, a watcher, a file or foreign code. Try one of each.
