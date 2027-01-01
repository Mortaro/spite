# Linux crash reports name who called (2027-01-01)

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

## The issues

Read each issue first: the boxes stand there.

1. **mortaro/spite#2019**: a report loses every caller beyond a C library that keeps no frame pointers. Your machine's C library may keep them, so the failing test needs a small library of its own, built with `-fomit-frame-pointer`, that calls back into the program. Look how other tests in `tests/foreign` bring theirs: the C source stands beside the `.so`, and the one who merges builds it again. Where to begin: `prepare_a_foreign_call` and `finish_a_foreign_call` of the Linux emitter, and `compiler/documentation/architecture.md`, "A crash report walks its callers through the frame pointers". Think of calls inside calls, of a callback on a thread that C made, of a function that waits inside a callback, and of swapped code after a reload.
2. **mortaro/spite#2010**: a fault inside the allocator is reported without the function that asked for memory. mortaro/spite#1991 gives both systems one heap and isn't merged yet: read its changes first, so that your repair fits both.

Windows must print the same reports as before. Nothing here can show that, so name the tests that have to run there under "Left".
