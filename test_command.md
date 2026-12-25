# `spite --test`: one piece for a fresh session (2026-12-25 16:30)

You're a fresh session with your own branch: start it from `next`, get the offered compiler, and open a draft pull request against `next` with your first push. Read `how_to_work.md` first. Nobody answers questions.

Your one issue is **mortaro/spite#1493**. Read it whole, with its comments, and the rows D5552 to D5556 in `decisions/DECISIONS.md` on `master` (`git fetch origin master && git show origin/master:decisions/DECISIONS.md | grep -E "D555[2-6]"`); also D496, D1768 and D1799, which they build on.

**In this order, one commit each, every one right on its own:**

1. **`spite --test` runs the tests of the program in this folder.** The compiler builds the program as it is, runs its constructor first, then does what `Test` does today for the program's own namespace. One runner: the flag uses the library's `Test` class, it doesn't get a second one. A program that runs `Test` by itself doesn't run its tests twice. The tests of a loaded program only run when they are named.
2. **`--test=name`** picks a namespace, a class or one test, shortened names too. A name that fits several runs all of them and says so; one that fits nothing is an error with the closest names. `SPITE_TEST` leaves the manual.
3. **Every way through a test reaches a `crash`** (D5554), and a `fallback` whose answer the compiler knows skips the test and is reported as skipped (D5555). `mortaro/spite#1496` is open beside you: the fixer takes such a `fallback` out of the file where it always holds. Another branch repairs that, so don't: write your tests so that they don't rest on it, and name what has to be tried once it's in.
4. **The pages:** `documentation/testing.md`, the library's `testing.md`, `compiler.md` and `skills/spite`. Show a program, its tests and a shared `spite` folder side by side, and say that this place is a habit, not a rule. The manual teaches the language only (D5443), without mentioning repairs.

**Not yours:** making tests fast (mortaro/spite#1494). Each test keeps a process of its own for now. But give the run one place that decides how a test is started, because #1494 changes exactly that.

**For all of it:**
- An ordinary build holds nothing of this: compare the bytes of a few programs before and after.
- The output is read by agents: short, never misleading (D5236). A run without any test says that there was none and ends with status 1.
- No other public name than the flag. If you need one, put it under "Questions" and leave it out.
- Hot reload with `--test` isn't part of this: the command ends after one run.
- **Only a proposal, no code:** which of the 3,162 programs in `specification/tests` could become `test_...` functions of one test program, and which need a program of their own (a refusal, exact output, flags, two builds, a reload). Give the numbers, by kind, and ten examples.
- `specification/runner` stays untouched: other branches change it.

**A newer compiler is coming** (landings 14 and 15). When `how_to_work.md` names it, push your work, merge `next` into your branch this one time, and take the new compiler.

When the four steps are done: the whole Linux suite once, then `Ready: <commit>`, "Left", and end.
