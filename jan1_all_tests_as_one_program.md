# All tests as one release program, in little memory (2027-01-01)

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

## The rule that goes before everything here

The owner, 2027-01-01: "Ideally we do not need to change compiler code for that, morons write only their intention not memory management" (D5722). Nothing in the compiler's own source is written to manage memory. What you find is repaired as a rule that holds for every program.

## The issue

**mortaro/spite#1709**, its last box: all tests build as one release program in less than 4 GB, and pass. The other boxes were shown by mortaro/spite#1967; read its parts "Found" and "Left" first.

What is known: the heavy part is the end of `tests/templates` with the beginning of `tests/testing`. Five tests of `templates` walk `Class.instances`, and such a walk keeps a description of many classes. A release writes a description as code, a development build as tables in the data.

1. **Measure first.** Build the heavy part as one release with and without those five tests: the memory at the peak, the lines of low IR, and how many of them describe classes. Put the table into the pull request before you change anything. If the guess is wrong, follow what you measured.
2. **Then the rule.** If it's right: a release describes classes as tables in the data too, as a development build does, wherever the program itself can't tell the difference. For every program, not for tests. A program without reflection stays the same byte for byte, and one with it gets neither slower nor larger by more than 2 %. Say what such a read costs before and after, in instructions.
3. **Then the run.** All tests as one release program, with the peak and the result. If one program is still too large, say what holds the rest, and don't raise the number of parts to hide it.

A run of more than 400 tests is compiled in parts of 200 today (`documentation/testing.md`). How to ask for one program is for you to find; it must not become a flag for the people who write programs.
