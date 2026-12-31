# Fixes work on the tree (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is the branch `landing_41`**, not `next`: `git fetch origin landing_41 && git reset --hard origin/landing_41` on your own `claude/...` branch. It lands next and holds what your work needs. The released compiler builds it. Open the pull request against `next` all the same.
- Get the compiler of the latest release, as `how_to_work.md` says at its top.
- Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that. Commits you take over keep the line they have.
- Open a draft pull request against `next` with your first push, and push at least every 30 minutes. The owner's own PC loses its power again and again today, so nothing waits there for you.
- A test counts only when you have run it, and only when it fails without your repair. No test may depend on how long something takes: count something instead (D5674).
- At the end: all topics of `tests/` once, in both builds, with the compiler you built (or the released one, if you changed only tests). Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

`landing_41` holds what this builds on: all fixes on the tree share a type and are found by their folder (mortaro/spite#1627), and `+=` and `++` are read by the parser and rewritten on the tree (mortaro/spite#1624, folder `fixes/while_reading/compound_assignment`). Take that as your pattern. Decisions D5650 to D5655.

In this order, one commit or more for each, each finished before the next one:

1. **mortaro/spite#1625**: a call inside an index moves to a line of its own, named after the function: `var following_index = following()`. Where moving it would change when or how often the call runs, it stays an error that names the free name.
2. **mortaro/spite#1628**: the same for a call inside an argument, named after the function and the parameter: `var widest_width = widest()`. It uses the first one's code.
3. **mortaro/spite#1626**, only `ternary` (`x = a ? b : c`, also inside an argument) and `bit_operator`: each is read by the parser and corrected on the tree, in every place the issue lists. The other fixes of that issue are for a later session.

What to watch: a fix never changes what a program does, so check the order of calls each time; it never refuses what it wrote itself; it touches only files of the program, never the library's or a package's; run the test `compiler_rules_are_validators` of `tests/programs` after each change of a fix or validator; and measure the compile time of the compiler before and after.
