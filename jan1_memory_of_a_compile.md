# A compile holds only what it still needs (2027-01-01)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_43`**, not `next`: `git fetch origin landing_43 && git reset --hard origin/landing_43` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler that belongs to your base with `spite-update 2027-01-01-0314`, once. It builds `landing_43`; a newer release has other flags and does not. Should it refuse something there, build the one of `origin/landing_42` first and go on with that.
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

- Look first whether the compiler does it already: several of these issues are older than a repair that settles them. A small program and its low IR (`--low-ir`) show it. Then the issue needs only a test and a sentence.
- The machine is shared, so a time measured by the clock proves nothing. Count instructions (`perf stat`, `valgrind --tool=callgrind`), allocations (`--debug-memory`) or lines of the low IR. Programs that should be measured on a quiet machine go under "Left", with the command.
- An optimisation that helps one case is welcome when the compiler recognises that case for certain (D5644), and no other program may get slower or larger by more than 2 % for it. Each gets its entry in `compiler/documentation/optimizations.md` and a test that sees it in the optimised code.

## The rule that goes before everything here

The owner, 2027-01-01: "Ideally we do not need to change compiler code for that, morons write only their intention not memory management". So **nothing in the compiler's own source is written to manage memory**: no line that empties a list, sets an attribute to null, splits an object or reorders work only so that memory comes back. The compiler is a Spite program like any other. What it holds too long shows what the compiler doesn't do yet for every program, and that is what you repair. Each repair gets its proof on a small ordinary program first, and the compiler's own build is the second measurement.

## The issues

1. **mortaro/spite#684**, its first box: the peak of the compiler's own release build, stage by stage, and what holds it, by class and by holder. mortaro/spite#1987 measures large builds pass by pass, so read its table and its branch first and don't measure the same twice. Add a column to the table: **which general rule would have let go of it, and when.** Put it into the pull request before you change anything.
2. **mortaro/spite#1410** (What nothing can read any more is let go at once). The rule that frees most in your table first. The first step, mortaro/spite#1537, is on `landing_43`. Earlier work on the next ones lies on the branch `what_nothing_reads_later`: read it, and take over what is right. The issue says what must stay true: `drop()` keeps its time and order, and no program gets slower. mortaro/spite#1538 (a null written only to free something) belongs to another session.
3. **mortaro/spite#2003** (A compile fits the memory that is free, down to a server with 2 GB): only a plan, half a page in the pull request. How could a program that walks its data in steps, each written plainly over everything, be run by the compiler a part at a time when memory is short, with the same result? Say what would have to be proven. Build none of it.
