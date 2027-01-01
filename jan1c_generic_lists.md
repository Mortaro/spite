# Lists of components in a class with a generic (2027-01-01, third round)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `next`**: `git fetch origin next && git reset --hard origin/next` on your own `claude/...` branch. It holds everything up to landing 47, which came out today. The branch `landing_49` holds what comes out next: when you change a file, look there first whether it changed too (`git fetch origin landing_49 && git diff origin/next origin/landing_49 -- FILE`), and build on its form where you can.
- Get the compiler that belongs to it with `spite-update 2027-01-01-1313`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- Mind what a change costs: look cheaply before you study a function, fill a list in a local before you hand it to a copied object, and ask what happens with 100,000 of them and with two threads. A pass you add needs `must_run_after` and a place in the order test.
- Use no fixed port in a test (mortaro/spite#2043).
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issues

Read each issue first: the boxes stand there.

1. **mortaro/spite#1353**: the box "a list of any component class works, in every class that takes tags" lacks one case. `{grid.items}` of a class of the program with a `generic`, such as `{grid.items}` with a `Grid<Lamp>`, is refused as "cannot stand in a tree". It should be placed and followed like a list in any other class: `append`, `insert`, `remove`, `clear`, writing an item and sorting change the tree, and only what changed is touched. Pull request #1982 wrote the rest and says how a brace listens. There must be one place that decides, no special case for a class or a program. Show it with a class for one kind of component, with one for two kinds in the same program, and with a class with a `generic` that holds another one. The box about the same objects in two places waits for the owner: leave it alone, but write down what happens there today with a small program, so that it can be decided.
2. Afterwards, if it was quick: **mortaro/spite#1974**, the members of a type read through `declaration.returns`. A program can't narrow such an answer to `Type` (mortaro/spite#2021 waits for the owner), so look whether its members can be tested another way that already exists (for example by handing the answer on to a function that takes a `Type`). If not, write that down and stop.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
