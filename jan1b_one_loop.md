# Two loops become one (2027-01-01, second round)



You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `next`**: `git fetch origin next && git reset --hard origin/next` on your own `claude/...` branch. It holds everything up to landing 47, which came out today. The branch `landing_49` holds what comes out next: when you change a file, look there first whether it changed too (`git fetch origin landing_49 && git diff origin/next origin/landing_49 -- FILE`), and build on its form where you can.
- Get the compiler that belongs to it with `spite-update 2027-01-01-1313`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- Mind what a change costs: look cheaply before you study a function, fill a list in a local before you hand it to a copied object, and ask what happens with 100,000 of them and with two threads. A pass you add needs `must_run_after` and a place in the order test.
- Use no fixed port in a test (mortaro/spite#2043).
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issues

Read each issue first: the boxes stand there.

1. **mortaro/spite#1943**: two functions that loop over a list are merged into one loop, also those a program writes itself. Decisions D5681 and D5682: how it works inside is ours, and may differ from case to case, as long as the program answers the same. So start with the case that real programs have most, and detect it: an optimisation that helps in one case only is a win when the compiler knows that case (D5644). The order in which a chain runs is decided (D3350). Landings 47 and 48 wrote plain forms for chains, defaults and casts (`desugaring/typed`, `fused_chains`): build on these.
2. **mortaro/spite#2040**: a copied object whose list is replaced is still counted as holding the original's. The compiler's own slowest loop of this kind is named there.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
