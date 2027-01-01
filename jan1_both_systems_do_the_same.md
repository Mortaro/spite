# Windows and Linux do the same (2027-01-01)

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

## Why this matters

The owner, 2027-01-01: "if we have any differences between systems its a serious bug". A landing is proven on Windows first and on Linux right after, so these tests are what keeps both the same.

## The issue

**mortaro/spite#1507**, its four open boxes. Two were shown by mortaro/spite#1965: `compiler/documentation/systems.md` holds the list of what shared code asks of a system, and `tests/other_languages/every_system_does_only_what_shared_code_asks` reads it.

1. **Each function of that list has one test that runs on both systems with the same expected answer.** Many have one already: make a table of function and test first, then write what is missing. Ask above all for the edges: nothing there, an error, an interrupted call, the end of a file. Only Linux runs on your machine, so write each test so that it says the same on Windows; what you can't know goes under "Left" with the function's name.
2. **The low IR of a few programs is the same for both systems.** `test_shared_code_is_lowered_alike` builds one program. Add a second and a third: files and folders, started processes, sockets and waiting. Build them for both systems on your machine with `--target-operating-system=`.
3. **Every test that expects something else on Linux says why, in one line, or expects the same.** Go through the tests that ask `build.target_operating_system` in their own test function (`git grep`). One where the system doesn't really show through is a fault of the library: repair it, or write it down with a small program that shows it.
4. **The comment's box:** read what shared code decides itself about C, files, paths, threads and time. It must be the same on both, or come from the target. Write a short table into the pull request: place, what it decides, same or from the target. Repair what is neither, with a test for each rule.

Nothing that opens a port to the whole network: a test listens on this machine only.
