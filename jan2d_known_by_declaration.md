# The compiler knows its library by declarations, not by names: mortaro/spite#2131 (2027-01-02)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_51`**, which comes out next: `git fetch origin landing_51 && git reset --hard origin/landing_51` on your own `claude/...` branch. It is newer than `next`. Your pull request still goes against `next`.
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

mortaro/spite#2131, decided by the owner (D5833). Read the issue first, then commit "an attribute named like a list's is read as its number" on your base: it is the first step, and your work replaces it.

1. Count first: a script that lists every place after name resolution which compares an attribute's or a function's name with a text, with a member of `Symbols.LibraryMembers`, or with a list of such names. Sort them into three groups: asks for the class too, doesn't ask, isn't about the library at all (syntax such as `_` in a switch). Put the table into the pull request.
2. For each place that doesn't ask for the class, try to write a small program of our own whose class has such a name and gets a wrong answer or slower code. A wrong answer is a bug: name it under "Found" with the program, and repair it first.
3. Then the mark on the attribute itself, set once where the library's class is read, and the places moved to it, one stage in one commit. The mark must survive generic copies (`List<Integer>`), a build that starts from the cache, and hot reload.
4. The rule in the test of the compiler's own rules, with the list of what is left.

The optimised code of the compiler's small programs stays the same or gets smaller. If the whole is too much for one pull request, steps 1 to 3 for the high stage are a good end.

Find out first what exists already: search the decisions, `compiler/documentation` and the tests for its words. Tick nothing yourself: say per box which test shows it.
