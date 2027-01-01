# The last boxes of two bugs (2027-01-01, third round)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `next`**: `git fetch origin next && git reset --hard origin/next` on your own `claude/...` branch. It holds everything up to landing 47, which came out today. The branch `landing_49` holds what comes out next: when you change a file, look there first whether it changed too (`git fetch origin landing_49 && git diff origin/next origin/landing_49 -- FILE`), and build on its form where you can.
- Get the compiler that belongs to it with `spite-update 2027-01-01-1313`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- Mind what a change costs: look cheaply before you study a function, fill a list in a local before you hand it to a copied object, and ask what happens with 100,000 of them and with two threads. A pass you add needs `must_run_after` and a place in the order test.
- Use no fixed port in a test (mortaro/spite#2043).
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## The issues

Read each issue first: the boxes stand there.

1. **mortaro/spite#1324**: one box is open. A text that can't grow any more already says what is too large and names the program's own line (`test_a_joined_text_too_long_for_its_count_stops`, `test_an_appended_text_too_long_for_its_count_stops` in `tests/strings`). Nobody has shown what a **Buffer** says when it is asked to hold more than 2147483647 bytes. Try it with a small program, in both builds and under a limit of memory (`systemd-run` or `ulimit -v`), so that it can't take the machine with it. Correct the message if it doesn't name what is too large and the program's line, then write the test beside the two above.
2. **mortaro/spite#1521**: one box is open: on Linux the system itself holds a compile's memory limit between two looks. Decisions D5607 and D5760. The newest release carries the call `prlimit64` (`tests/foreign`, `test_the_kernel_holds_a_limit_of_memory` shows how it is called), so the compiler's own source may use it now. Wherever a compile looks at the memory that is free (begin at `compiler/compiler/validators/command_line/compile_memory/validator.spite` and follow who asks it), it also sets the limit, a little above what the look allows, and never below what it holds already. A program the compiler starts must not inherit that limit. Put the call where the compiler keeps what only one system has; nothing general asks for the system by name. What to show: a compile that asks for a lot at once between two looks ends with the compiler's own sentence about memory, once, and not with a fault or a killed process; a normal compile with plenty of memory never meets the limit; a started program has the limit it had before.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
