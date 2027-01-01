# Test runs share the machine and spare the disk (2027-01-01)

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

- Look first whether the compiler does it already: several of these issues are older than a repair that settles them. A small program and its low IR (`--inspect=low-ir`) show it. Then the issue needs only a test and a sentence.
- The machine is shared, so a time measured by the clock proves nothing. Count instructions (`perf stat`, `valgrind --tool=callgrind`), allocations (`--debug-memory`) or lines of the low IR. Programs that should be measured on a quiet machine go under "Left", with the command.
- An optimisation that helps one case is welcome when the compiler recognises that case for certain (D5644), and no other program may get slower or larger by more than 2 % for it. Each gets its entry in `compiler/documentation/optimizations.md` and a test that sees it in the optimised code.

## The issues

1. **mortaro/spite#1797** (Test runs and builds on one machine share its memory by themselves). D5672: one command, no order, no flag, no setting. D5412: it uses a strong computer fully and still works on a weak one. **One box is older than D5674** ("time never decides whether something works", and a test is never run again until it passes): a test is repeated alone only when the system itself stopped it because memory ran out, and the run says so. Running out of time stays a failure. Measure on your machine with limits (`systemd-run --scope -p MemoryMax=`, `taskset`), and count tests and bytes instead of seconds.
2. **mortaro/spite#1691** (A program built only to run a test isn't written to the disk). On Linux a file in memory. On Windows a real, short-lived file that Windows keeps in memory while there is room: never a program loaded without a file, since that is what malware does and scanners stop it. You can't try Windows: write that half so that it is small and plain, and put under "Left" what has to be seen there. A test that starts its program twice or reads its own executable still works.

mortaro/spite#1984 works on tests too (#1579 #1651 #1680 #1855): look at its branch before you change `standard_library`'s test runner, and leave alone what it changes.
