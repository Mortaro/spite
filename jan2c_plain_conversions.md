# Conversions and written members are plain Spite: mortaro/spite#968, mortaro/spite#948 (2027-01-02, twelfth round)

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


## The work

This is a refactor: the program a person writes means the same before and after.

- **mortaro/spite#968**: casts of shapes, of unions and of null still have no plain call in the desugared tree. Each becomes one in the typed stage, and the builder's own case for it goes in the same commit.
- **mortaro/spite#948**: a conversion such as `Json(from: ...)` of a union, and a wrapper around a conversion. Pull request 2084 (on `landing_51`) says why text getters wait: leave those.

One form, one commit. After each: the code of the compiler's small programs is unchanged or smaller (`--inspect=low-ir` compared), and the build is no slower.

Find out first what exists already: search the decisions, `compiler/documentation` and the tests for its words, and read the newest comments of each issue. Tick nothing yourself: say per box which test or number shows it. "Coded" parts of these issues are on the base already, so work on the open boxes only. Keep each pull request to one change: a part that is right and finished is worth more than three begun ones.
