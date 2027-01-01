# A console program sees that it is asked to close (2027-01-01)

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

**mortaro/spite#1920**: `program.is_asked_to_close`. The name and the behaviour are decided (D5679), and the issue has the boxes.

What was found out already, so you don't have to search:

- **Linux**: `signal()` of `libc.so.6`, called through `DynamicLibrary` like the library's other C functions, with a `ForeignCallback`. Ctrl+C is SIGINT, a stop from outside SIGTERM, a closed terminal SIGHUP.
- **Windows**: `SetConsoleCtrlHandler` with a `ForeignCallback`. `set_console_control_handler`, `create_event` and `wait_for_multiple_objects` are in the library's kernel32 file. Windows calls the handler on a thread of its own. For the close button and a logoff it ends the program as soon as the handler returns, so there it has to wait until the program has ended.
- The handler is set when a program reads the attribute for the first time. A program that never reads it ends on Ctrl+C as today and carries nothing of this.
- When the program has seen that it is asked and is asked a second time, it ends at once: a program that hangs must still be stoppable.
- What the handler does has to be safe at any moment: it sets a flag and wakes whoever sleeps, and allocates nothing.
- A sleeping loop wakes up when it is asked, and doesn't first sleep to the end.
- The shared part stands in `standard_library/common`, each system's part in its folder, and `compiler/documentation/systems.md` gets its line.
- mortaro/spite#1919 taught the compiler a proof about programs that C calls back into. A callback that belongs to the library mustn't switch that off for the whole program.

You can run Linux only. Write the Windows part all the same, build it with `--target-operating-system=windows`, and say in "Left" which tests the owner's machine has to run.
