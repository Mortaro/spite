# The last boxes of five issues: folding, picks and deep nesting (2026-12-26 01:20)

You're a fresh session with your own branch: start it from `next` (landing 17), get the offered compiler (it begins with b4dae6aa5ef2), and open a draft pull request against `next` with your first push. Read `how_to_work.md` first: one branch, one pull request, these five issues, then `Ready: <commit>`, "Left", and end. Nobody answers questions.

**The account's weekly limit is close (77 % used).** A session can be cut off at any moment. Push after every finished step and at least every 30 minutes, keep the pull request's text current, and finish one issue before you begin the next. Say `Ready: <commit>` when two or three issues are finished and the whole Linux suite has run, instead of beginning something large: what is finished lands, the rest goes to a fresh session.

These issues are nearly done. Their bodies are old: the newest comments say what is left. The commands in the old handoff texts no longer work, `how_to_work.md` holds the right ones. This page wins over the list of taken issues in `how_to_work.md`.

1. **mortaro/spite#963**: a test that counts how often the call graph is walked for the question who waits, and fails when it is walked again for every function (D5323; box 1 was decided against, leave it). Then whether `Operands.most_register_of` is still asked again and again for an unchanged function: count it in a build of the test runner. If the compiler can keep the answer by itself in every program, build that; if not, write down why.
2. **mortaro/spite#244**: `first.attributes.count` through a local, and the names inside `Axle.functions.each(...)`, are still asked while running. They fold like the questions that already do.
3. **mortaro/spite#1288**: 250 nested lists still take 10 seconds, because every level is a class of its own. Find the step that costs it (a profile, not a guess) and repair it for every program with many list classes, without a special case for nesting.
4. **mortaro/spite#97**: a branch that picks between decimals keeps its jump. The selections pass refuses every function that holds a decimal; the generator needs a pick over XMM registers. The answer has to be the same bits, also for minus zero and for a value that isn't a number.
5. **mortaro/spite#74**, only if the others are finished: a list of 1,000 objects walked with `attributes.each` keeps each object on the heap (1,011 allocations, 9 when the attributes are read by name). The walk becomes calls that take the item whole, which rules out keeping items inside the list. It needs a proof that the called function only reads its parameter. If that proof doesn't exist yet and would take long, write down what you found and leave it.

mortaro/spite#1483 (loops) and landing 18 (constructors with defaults, inlining) are open beside you: change as little as you can there.

Speed is shown by the low IR and by counts, not by a time measured on your machine. No program may get slower for it. Each repair gets a test that fails with the offered compiler and passes with yours. When all are done: the whole Linux suite once.
