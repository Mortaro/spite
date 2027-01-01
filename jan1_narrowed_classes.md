# A class that was handed over is narrowed before its objects are used (2027-01-01)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_43`**, not `next`: `git fetch origin landing_43 && git reset --hard origin/landing_43` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler that belongs to your base with `spite-update 2027-01-01-0314`, once. It builds `landing_43`; a newer release has other flags and does not. Should it refuse something there, build the one of `origin/landing_42` first and go on with that.
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- This list has one issue. Commit and push each finished box. If the whole turns out to need days, bring the part that is right on its own and say what is left.
- More than twenty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issue

**mortaro/spite#1695**, all boxes but the part about Slop. The rule is decided (D5663): the class is narrowed, then the object made from it is used.

- Everything a class always has stays free: `given.name`, `given.functions`, and making the object with `given()`.
- The check for a class known only while running has to cost little: a class can carry the answer as a number the compiler worked out, so nothing searches names while the program runs. A type nobody asks about costs nothing.
- `landing_43` has the rules about one place as validators, each in a file of its own. Write this one the same way, and its error shows the lines to write, with the names of the program at hand.
- Count first how many places of the tests, the pages, the library and the compiler itself the new error touches, and write the number into the pull request before you change them.
