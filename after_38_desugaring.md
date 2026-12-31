# Desugaring gets a place of its own (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `landing_38`**, not `next`: `git fetch origin landing_38 && git reset --hard origin/landing_38` on your own branch before anything else. It holds 62 pull requests that land today. Open your pull request against `landing_38`, as a draft, with your first push.
- Get the offered compiler with `spite-update`. If it refuses the source of `landing_38` although you changed nothing, say so in your pull request, write your tests and your analysis first, and run `spite-update` again an hour later: the compiler of this base is being built and is offered then.
- The tests are in `tests/`, as `tests/README.md` shows. Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are.
- An issue may be partly done: look at `git log --oneline --grep='#N'` and at its ticked boxes, and at the newest rows of `decisions/DECISIONS.md` about it. The newest decision wins.
- At the end: all topics of `tests/` once, in both builds, with the compiler you built. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

**mortaro/spite#1603**, decisions D5643 and D5050. Its first three boxes only, in this order, one commit or more for each:

1. The inventory, as a page in `compiler/documentation/`: each form the compiler treats specially, where, how many places after building know of it, and whether plain Spite can say it.
2. The folder `compiler/compiler/desugaring/`, the type and the list. The classes that exist move in and change nothing: every program of `tests/` that you compare is identical, byte for byte. Copy the shape that the passes got in `compiler/compiler/pass_lists/`.
3. A test for each class shows the written and the plain form (`--desugar`), and one test checks the order.

Then look at how fast a build is before and after, and stop there: the forms themselves follow one by one, in pull requests of their own. For the first of them, write into "Left" which one you would take and why.

mortaro/spite#1627 (fixes on the tree share one type) is in work beside you: change nothing in `compiler/compiler/fixes/`.
