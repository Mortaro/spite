# Six loops that still take one number at a time (2027-01-01)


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

1. **mortaro/spite#154**: six kinds of loops don't run in lanes yet: sums over objects, division and remainder, an unsigned comparison of two values, a loop that reads its bound again in its head, another stride than the item's width, and two loops over the same lists that could be one. Landing 46 brought `NarrowKernels` and the forms beside it.
2. **mortaro/spite#100**: the counts that the compiler's own machinery writes, and `_release` when it is called, stay atomic in a program with threads. Show for each whether a second thread can really reach the object.

Do them one by one, each with a test that reads the optimised code, and a count of what it saves: instructions or memory accesses for a fixed input, not a time. An optimisation that helps one case is welcome when the compiler recognises that case (D5644). One that nobody would meet in a real program is not: say so and leave it. A program for a processor without AVX2 must still run.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
