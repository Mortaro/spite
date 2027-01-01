# A reload reaches what already runs (2027-01-01)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `next`**: `git fetch origin next && git reset --hard origin/next` on your own `claude/...` branch. It holds everything up to landing 45, which came out today.
- Get the compiler that belongs to it with `spite-update 2027-01-01-0646`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issues

Read each issue first: the boxes stand there. A build with hot reload is a plain translation that starts in seconds, so nothing here may make a start or a save slower: count what is compiled, and say it in the pull request.

1. **mortaro/spite#1138**: a reload that changes a default to another object reaches the objects already made. Decide with the decisions in `decisions/DECISIONS.md` which objects still hold the old default and which hold something the program put there. Only the first may change.
2. **mortaro/spite#1139**: a reload can swap a function while started work is inside it. Think of work that waits for a timer, for the network and for a file, and of a function whose locals changed.
3. **mortaro/spite#430**: a high pass can't add a writer of an attribute the ranges proof already folded. Look first whether the order of the passes (`must_run_after`, on the branch `landing_46`) settles it.

Windows must do the same. Nothing here can show that, so name the tests that have to run there under "Left".
