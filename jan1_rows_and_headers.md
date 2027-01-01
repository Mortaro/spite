# Rows, headers and children in a list (2027-01-01)


You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `next`**: `git fetch origin next && git reset --hard origin/next` on your own `claude/...` branch. It holds everything up to landing 46, which came out today. The branch `landing_47` holds what comes out next: when you change a file, look there first whether it changed too (`git diff origin/next origin/landing_47 -- FILE`), and build on its form where you can.
- Get the compiler that belongs to it with `spite-update 2027-01-01-1051`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issues

Read each issue first: the boxes stand there.

1. **mortaro/spite#90**: rows of numbers lie inside their outer list since landing 46. Rows of texts, objects or lists stay pointers, and so does a list whose row is asked with `crash rows[3]`.
2. **mortaro/spite#630**: an object that holds its children in a list is still freed through a pending list. `optimizations.md` says "That isn't written yet". Trees with two or more own links are done (`TurnedTrees`): follow that form, with a test for deep structures, for several threads and for one that may hold a cycle.
3. **mortaro/spite#92**: objects of one class outside a list keep their header. Find out first what still reads it (crash reports, reflection, unions, types, freeing, hot reload), and measure what a program gains. If it gains nothing that can be measured, say so with the numbers and change nothing.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
