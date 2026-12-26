# The last boxes of four issues: lists, proofs and calls (2026-12-26 01:20)

You're a fresh session with your own branch: start it from `next` (landing 17), get the offered compiler (it begins with b4dae6aa5ef2), and open a draft pull request against `next` with your first push. Read `how_to_work.md` first: one branch, one pull request, these four issues, then `Ready: <commit>`, "Left", and end. Nobody answers questions.

**The account's weekly limit is close (77 % used).** A session can be cut off at any moment. Push after every finished step and at least every 30 minutes, keep the pull request's text current, and finish one issue before you begin the next. Say `Ready: <commit>` when two issues are finished and the whole Linux suite has run, instead of beginning something large: what is finished lands, the rest goes to a fresh session.

These issues are nearly done. Read each one whole with its comments, prove what is there, and do only what the open boxes still need. This page wins over the list of taken issues in `how_to_work.md`.

1. **mortaro/spite#1192**: a list taken from the front stays fast when a loop in bands reaches it. D5532 is built and on master. Missing: a program for each of the first three boxes that shows it in the low IR, one whose report names a loop under "Lists code run at once keeps as written", and one where two passes share one list. The box about counting moved items is replaced by D5557: a test shows an optimisation by the low IR, not by a count or a time. Repair what the programs show to be missing.
2. **mortaro/spite#1164**: release builds leave out functions that were inlined everywhere (cf741f98b is on master). Missing: a test each for a callback handed to C, a thread's entry and an exported function, which must stay; and the count of functions nothing reaches any more, for `hello`, the test runner and the compiler. Sizes before and after come from a build with that one change taken back, never committed.
3. **mortaro/spite#1503**: a `Call` filled in every branch of an `if` is refused, though it always gets its argument (D5560). All six boxes, `documentation/reflection.md` included. A way to `call()` without a fill stays refused.
4. **mortaro/spite#1272**: a proof about a list is lost when a called function fills another list that was handed over as an argument. The smallest program stands in the last comment. The rule: a call takes the proof back only when it can reach that very list or an alias of it. A program that is wrongly accepted is worse than one that is refused, so write the tests with aliases first: the same list handed over, one kept in an attribute, one reached through another object.

mortaro/spite#1483 (loops) and mortaro/spite#1414 (language) are open beside you, and #1414 changes how proofs about `null` are written. Keep your changes in the proofs small and in one place.

Each repair gets a test that fails with the offered compiler and passes with yours. When all are done: the whole Linux suite once.
