# The last boxes of three optimisations (2027-01-01)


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

These three issues are almost done: landing 46 brought the rest. What is open was judged by running the compiler.

1. **mortaro/spite#96**: the program this issue was checked with (`q96`, in mortaro/spite#1416) still walks its list 64 times, because its inner loop uses a counter that was declared before the outer loop. And `report_over_records` filters by two conditions (region and quarter), which `optimizations.md` says is refused. The pass is `KeyedSums`. Mind what it costs to compile: it looks cheaply first (`architecture.md`, "A pass looks cheaply before it studies").
2. **mortaro/spite#162**: three cases are still tested in the loop: a loop split into bands, `set_at` into another list inside an `if`, and `index - 1` or `index + 1` in a function that was copied into the loop. The pass is `LimitedLoops`. With no free register the tests stay (D5737), that is decided.
3. **mortaro/spite#106**: an item lent from a list is still counted when the same list also gets `insert`, `prepend`, `remove_at`, `reverse` or `swap` (`reverse` and `swap` let no item go). Then the borrow of a row's slot handed to calls across a loop, and classes with `drop()` in what they hold. If one of these can't be made safe, show the program that breaks it, and write that on the page.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
