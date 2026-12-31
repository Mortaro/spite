# Tests that count instead of asking a clock (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `landing_38`**, not `next`: `git fetch origin landing_38 && git reset --hard origin/landing_38` on your own branch before anything else. It holds 62 pull requests that land today. Open your pull request against `landing_38`, as a draft, with your first push.
- Get the offered compiler with `spite-update`. If it refuses the source of `landing_38` although you changed nothing, say so in your pull request, write your tests and your analysis first, and run `spite-update` again an hour later: the compiler of this base is being built and is offered then.
- The tests are in `tests/`, as `tests/README.md` shows. Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are.
- An issue may be partly done: look at `git log --oneline --grep='#N'` and at its ticked boxes, and at the newest rows of `decisions/DECISIONS.md` about it. The newest decision wins.
- At the end: all topics of `tests/` once, in both builds, with the compiler you built. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

1. **mortaro/spite#1497**, decision D5557: every optimisation in `compiler/documentation/optimizations.md` has a test that fails when it no longer happens. Such a test reads the low IR or counts, never a time, and asks for what matters ("no call is left in the loop"), not for exact text. List the sections that have none, then write those tests, the most useful first. The issue speaks of `specification/`, which is gone: count again in `tests/`. Tests that ask a clock are being changed in mortaro/spite#1861, by somebody else: leave those alone.
2. **mortaro/spite#1606**, decision D5645: only the part "Exact counts, in every test run". A build that counts what the program does while it runs (blocks, instructions, calls, allocations, counts taken and let go, locks), and a fixed set of programs whose numbers are written down. A program built without counting pays nothing: show that it is the same, byte for byte. The part about time stays with the main session.

If 2 becomes large, finish 1 as your pull request and describe in "Left" how you would build 2.
