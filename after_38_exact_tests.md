# Tests that count instead of asking a clock (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `next`**, which is the same as `master`: landing 38 is out. Open your pull request against `next`, as a draft, with your first push. `landing_41` on GitHub holds the work that lands after it: look there with `git diff origin/next...origin/landing_41 -- FILE` before you design a change, but don't build on it.
- Get the compiler of the latest release, as `how_to_work.md` says at its top. It is the compiler of your base.
- The tests are in `tests/`, as `tests/README.md` shows. Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are.
- An issue may be partly done: look at `git log --oneline --grep='#N'` and at its ticked boxes, and at the newest rows of `decisions/DECISIONS.md` about it. The newest decision wins.
- At the end: all topics of `tests/` once, in both builds, with the compiler you built. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

1. **mortaro/spite#1497**, decision D5557: every optimisation in `compiler/documentation/optimizations.md` has a test that fails when it no longer happens. Such a test reads the low IR or counts, never a time, and asks for what matters ("no call is left in the loop"), not for exact text. List the sections that have none, then write those tests, the most useful first. The issue speaks of `specification/`, which is gone: count again in `tests/`. Tests that ask a clock were changed on `landing_39` and `landing_40`, and what is left of them is mortaro/spite#1855: leave those alone. Look on `landing_41` whether a section already got its test there.
2. **mortaro/spite#1606**, decision D5645: only the part "Exact counts, in every test run". A build that counts what the program does while it runs (blocks, instructions, calls, allocations, counts taken and let go, locks), and a fixed set of programs whose numbers are written down. A program built without counting pays nothing: show that it is the same, byte for byte. The part about time stays with the main session.

If 2 becomes large, finish 1 as your pull request and describe in "Left" how you would build 2.
