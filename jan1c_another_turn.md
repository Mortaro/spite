# Which passes find something again (2027-01-01, third round)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_49`**, which comes out next: `git fetch origin landing_49 && git reset --hard origin/landing_49` on your own `claude/...` branch. It has more passes than `next`, and the order of the passes is what you measure. Your pull request still goes against `next`.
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

## The issue

**mortaro/spite#2057**, decision D5780 (on `next`). The owner asks whether some optimisations would find something new after another pass has run. Read `compiler/documentation/architecture.md`, "A pass that runs more than once" and "A pass looks cheaply before it studies", then `passes_in_order.spite` and `order_with_repeats.spite`.

Go in this order, and push after each:

1. The check `SPITE_COMPILER_CHECKS=another_turn`, beside `pass_order` and `program_growth` (`compiler/compiler/command_line/asked_checks.spite`; its table is in `settings_and_plan.md`). Counts alone hide a change that swaps one instruction for another, so compare the written form of each function too. Each pass gets its extra turn on the finished result of the others, and the program that comes out must still run and answer the same: if it doesn't, that pass keeps something it shouldn't, which is a find of its own.
   A low pass that stands before registers are given out can't simply run at the very end. Give it its turn where its stage ends.
2. The table: a few small programs and those of `compiler/workbench` first, then the compiler itself once. Write the numbers into the pull request as you get them.
3. For the finds that are worth it, `runs_again_after()` and a test, one commit each, the largest gain first. Look only at the functions that changed: one whole extra turn over the compiler's 41,000 functions is too much for most passes. Measure the compiler's own build before and after all of them together: it may not get more than 1 % slower unless programs gain clearly.

A pass that finds something again because an earlier one left its work half done is better repaired there than run twice.

Windows must behave as before. Nothing here can show that, so name the tests that have to run there under "Left".
