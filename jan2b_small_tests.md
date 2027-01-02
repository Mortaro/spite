# Tests that are all that is missing (2027-01-02, eleventh round)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_50`**, which comes out next: `git fetch origin landing_50 && git reset --hard origin/landing_50` on your own `claude/...` branch. It is newer than `next`. Your pull request still goes against `next`.
- Get the compiler that belongs to it with `spite-update 2027-01-02-0232`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- Mind what a change costs: look cheaply before you study a function, fill a list in a local before you hand it to a copied object, and ask what happens with 100,000 of them and with two threads. A pass you add needs `must_run_after` and a place in the order test.
- Use no fixed port in a test (mortaro/spite#2043).
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- **No optimisation is given up from an average (D5797).** Name the program it would help most, write it and measure it.
- At the end run only the near tests, as `how_to_work.md` says: never the whole suite. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

Whoever changes a pass, a proof or the generator times it before `Ready`: section "Time your own change before you say Ready" in `how_to_work.md`.


## mortaro/spite#1919, mortaro/spite#1917, mortaro/spite#1507, mortaro/spite#2039, mortaro/spite#109, mortaro/spite#1497, mortaro/spite#584

For each issue only what is named here is missing. Read the issue, then bring exactly that:

- **#1919**: tests of a key known to be there, where a C callback, a value read from bytes and hot reload change the dictionary in between.
- **#1917**: a test of several `preload`s of one volume.
- **#1507**: what its open boxes say about the window, hot reload, the REPL and one rule for both systems. Leave out what needs Windows, and say so.
- **#2039**: a list of a nullable union (`List<Sheet?>`) that holds a null, walked in a loop that runs in bands, with the same right answer in five runs.
- **#109**: a test that reads the optimised low IR: a class that only one of two calls run at once counts has no atomic retain (`compiler/documentation/proofs.md`, "What one of the calls run at once counts").
- **#1497**: a test for the page section "An object that outlives the function is not counted in it".
- **#584**: three budgets without a reason and a link: `_most_instructions` in `keyed_sums/keyed_loop.spite`, `_largest_function` in `narrow_sums/pass.spite`, `largest_function` in `limits_before_the_loop/study.spite`. Their row goes into the table "Why each budget is there".

A test that finds a fault is worth more than one that passes: repair a small one in the same pull request, describe a large one.

Find out first what exists already: search the decisions, `compiler/documentation` and the tests for its words. Tick nothing yourself: say per box which test or number shows it.
