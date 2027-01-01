# Nothing stays in memory, and the next start is fast (2027-01-01)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_43`**, not `next`: `git fetch origin landing_43 && git reset --hard origin/landing_43` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler that belongs to your base with `spite-update 2027-01-01-0314`, once. It builds `landing_43`; a newer release has other flags and does not. Should it refuse something there, build the one of `origin/landing_42` first and go on with that.
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- **The order is from the oldest issue to the newest.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- The old issues end with a "Handoff prompt" about six repositories and files that are gone (`TODO.md`, `specification/`). Ignore it. Their newest comments say what was tried last and what is still missing. They also name small programs in brackets, which stand in the text or the branch of mortaro/spite#1416 and mortaro/spite#1417.
- Twenty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## For this list

mortaro/spite#1966 changes the same files and is almost finished: after you have taken `landing_43` as your base, merge its branch `claude/festive-wozniak-zdk508` into yours, and merge it again before you end. Don't change what it does. Hot reload runs on Linux, with its tests in `tests/reloading`. Three seconds on a large program can't be proven on your machine: show what is read, compiled and written by counting, and give the times beside it.

## The issues

1. **mortaro/spite#866** (#860 Step 4. A development start compiles machine code on first call). One box: lowering and machine code on all threads, ahead of the calls.
2. **mortaro/spite#867** (#860 Step 5. Each function's output depends only on that function). Two boxes, both named with their place in the code.
3. **mortaro/spite#1135** (No compiler stays in memory after its program ends: the next start is fast from disk instead). D5239. mortaro/spite#1966 lets the helpers end by locks; do what is left: the second start from disk.
4. **mortaro/spite#1235** (Hot reload reports an attribute nobody reads, like a release build, without getting in the way of one just written). D5287. Three boxes.
