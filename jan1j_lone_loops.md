# The compiler says when one of its own loops falls back to one thread (2027-01-01, eighth round)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_50`**, which comes out next: `git fetch origin landing_50 && git reset --hard origin/landing_50` on your own `claude/...` branch. It is newer than `next`. Your pull request still goes against `next`.
- Get the compiler that belongs to it with `spite-update 2027-01-01-1313`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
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

## mortaro/spite#2092 (all boxes, in its order)

`gh issue view 2092 -R mortaro/spite --comments`, or read it on GitHub. What happened, as the example to catch: in landing 48+49 a loop over all functions first asks `FUNCTION$bandN$held_alone` whether every object it writes is held once. One `Call` kept in a second list, and lists of frames shared by copied calls, made 21 loops of the compiler run in order. The answers were right, all tests passed, and the compiler took half as long again. `SPITE_COMPILER_CHECKS` holds the compiler's other checks of itself (`settings_and_plan.md` has their table, `asked_checks.spite` their names).

The check has to say which loop, and which class was held twice, in one line each. It must cost nothing in a build nobody asks for it. Then run it on a build of the compiler by itself and repair what it names, or write down why that loop may stay in order.

## Then, if mortaro/spite#2091 still has open boxes

Pull request 2063 is in `landing_50`. See which of its boxes that leaves.

Find out first what exists already: search the decisions, `compiler/documentation` and the tests for its words. Tick nothing yourself: say per box which test or number shows it.
