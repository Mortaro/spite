# Rows, children in a list and headers (2027-01-01, going on with pull request 2042)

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
- A count of instructions is no proof that something is faster: a gather or a division costs more than one. Time such a loop on the machine too, and write down both.

## What is there already

Another session wrote pull request 2042 on the branch `claude/rows-and-headers-2riucl` and has stopped. You go on with its work:

1. On your own branch, which begins at `origin/next`, merge it: `git fetch origin claude/rows-and-headers-2riucl && git merge FETCH_HEAD`. Settle the conflicts by hand, and push at once as a draft pull request against `next`. Its text begins with "Goes on from mortaro/spite#2042".
2. Read all of its changes as if a stranger had written them. What you can't stand behind goes out.
3. Where it stands: mortaro/spite#90 (rows that are objects or lists lie in the storage of their outer list) was built, its test never run. mortaro/spite#630 is designed in the pull request and not begun, mortaro/spite#92 is not begun. Finish #90 and bring it; take the others only if there is room. Landing 49 changed how a ring is searched and freed (`lowering/trial_deletion.spite`, `once_drop_points.spite`): read it before you begin #630.

Its boxes and details are in `jan1_rows_and_headers.md` of this branch and in the text of pull request 2042. Where that list names another base or an older compiler, this file wins.
