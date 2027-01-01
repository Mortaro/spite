# Tests that run everywhere and count (2027-01-01)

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

A test you move to Linux is made to fail once, to show that it notices. When it shows a fault of the compiler, don't repair it: put it under "Found" with the smallest program. Plain C helpers come with their source, and the `.so` files are built on your machine.

## The issues

1. **mortaro/spite#1579** (78 tests ask about something Linux has too, but run on Windows only). Tests about something both systems have, which run on Windows only. Many names moved: `git grep 'target_operating_system == "windows"' -- tests`.
2. **mortaro/spite#1651** (A test about one system falls back on the others, and everything general runs on both). D5658. See what is left now that `specification/` is gone.
3. **mortaro/spite#1680** (One helper class is copied into 129 tests, with three ifs for the system in each). The helper class that is copied into many tests. Two tests never share the folder a program is compiled in: `two_tests_never_share_a_copy`.
4. **mortaro/spite#1855** (Tests ask what the program did, not how long it took). D5674. Tests count what a program did. mortaro/spite#1945 and mortaro/spite#1966 change some tests in `tests/times` and `tests/reloading`: leave those to them.
