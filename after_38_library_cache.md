# The compiler carries the library ready-made (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `landing_38`**, not `next`: `git fetch origin landing_38 && git reset --hard origin/landing_38` on your own branch before anything else. It holds 62 pull requests that land today. Open your pull request against `landing_38`, as a draft, with your first push.
- Get the offered compiler with `spite-update`. If it refuses the source of `landing_38` although you changed nothing, say so in your pull request, write your tests and your analysis first, and run `spite-update` again an hour later: the compiler of this base is being built and is offered then.
- The tests are in `tests/`, as `tests/README.md` shows. Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are.
- An issue may be partly done: look at `git log --oneline --grep='#N'` and at its ticked boxes, and at the newest rows of `decisions/DECISIONS.md` about it. The newest decision wins.
- At the end: all topics of `tests/` once, in both builds, with the compiler you built. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

**mortaro/spite#1544**, decision D5620, with D4530 (a cached build may differ in speed, never in its result) and D5577 (write to the disk only what is new). Read `compiler/documentation/cache.md` first.

Before you write code, measure with the compiler you have: a small program built for the first time in an empty cache folder, and in one another program has filled, five times each, in both builds. Say where the time goes. If carrying the entries can't bring a first development build close to half, write that down with the numbers instead of building it.

- Entries for **both** systems go into each compiler. Its size and its own build time are named before and after. Today a compiler is about 150 MB: more than 10 MB more needs a reason.
- An entry from another version of the compiler is refused, never half read.
- `--standard-library-path` and a class that a program adds to in `spite/` work as before, and so do error messages that name a line of the library.
- The offered compiler builds yours, and yours builds itself once more: both rounds must work.

mortaro/spite#1833 (every path is a `Path`) changes some of the same files and lands later: keep your change of path handling small.
