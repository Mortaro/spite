# The tests of a large program compile in parts that fit the machine: mortaro/spite#1798 (2027-01-02, twelfth round)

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

Today a run of more than 400 tests compiles in parts of 200, one after the other, and that number is fixed. The issue's boxes say what is wanted. Three pull requests touch the same place, so read them first: 2007 and 2044 (on your base: runs share the machine's memory) and 2065 (one release program in little memory; not merged, change none of its files).

Order: first measure what a part costs (memory, time, how much of it is the library and could be shared), then let the compiler choose the size of a part by free memory and processors, then compile two parts at once where both fit, then start the first tests while later parts compile. A wrong choice must never run a machine out of memory: a 4-processor machine with 8 GB is the smallest that has to work.

Find out first what exists already: search the decisions, `compiler/documentation` and the tests for its words, and read the newest comments of each issue. Tick nothing yourself: say per box which test or number shows it. "Coded" parts of these issues are on the base already, so work on the open boxes only. Keep each pull request to one change: a part that is right and finished is worth more than three begun ones.
