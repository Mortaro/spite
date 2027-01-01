# The compiler asks its call graph less often (2027-01-01)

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

## The issues

1. **mortaro/spite#963** (Development builds spend 40% re-walking the call graph for every frame wait question). The first box is done. Measure the share again first: later landings changed much here.
2. **mortaro/spite#1357** (Finding links back to an owner reads callees before callers). Its first box says: count first, and close it with the number if it's little.

Your proof is the compiler itself: the same bytes for the compiler and for twenty test programs, and fewer instructions for a build of the compiler. Pull request mortaro/spite#1987 measures large builds pass by pass: read its table first. It may name better places than these two.
