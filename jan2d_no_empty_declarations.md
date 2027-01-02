# No body means the compiler writes it: mortaro/spite#2134 (2027-01-02)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_51`**, which comes out next: `git fetch origin landing_51 && git reset --hard origin/landing_51` on your own `claude/...` branch. It is newer than `next`. Your pull request still goes against `next`.
- Get the compiler that belongs to it with `spite-update 2027-01-02-0232`, once. Its flags are new: the table in `how_to_work.md` has them (`--release` never runs, `--build` and `--development` are gone, `--inspect=low-ir`).
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- Mind what a change costs: look cheaply before you study a function, fill a list in a local before you hand it to a copied object, and ask what happens with 100,000 of them and with two threads. A pass you add needs `must_run_after` and a place in the order test.
- Use no fixed port in a test (mortaro/spite#2043).
- **The order is the one of the list below.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- More than thirty other sessions work at the same time, each on a list of its own (`jan1*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- **No optimisation is given up from an average (D5797).** Name the program it would help most, write it and measure it.
- At the end run only the near tests, as `how_to_work.md` says: never the whole suite. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

Whoever changes a pass, a proof or the generator times it before `Ready`: section "Time your own change before you say Ready" in `how_to_work.md`.


## The work

mortaro/spite#2134, decided by the owner (D5834, on `master`: `git show origin/master:decisions/DECISIONS.md | tail -3`). Read the issue first.

It was tried already: a script read which functions both `standard_library/windows/FILE` and `standard_library/linux/FILE` write, and took their declarations without a body, with the comment above them, out of `standard_library/common/FILE`: 151 of them. The library checked clean for both systems. So:

1. Write that script, run it, and look at the 13 or so that are left (constructors, overloads with the same name, the three functions of `DynamicLibrary` that the compiler writes on Windows).
2. Keep what a declaration told its reader: where its comment linked to a page, the function in each system's file needs that link.
3. The rule in the compiler, as a validator with a test, and what a system that lacks a function is told.
4. The test `every_system_does_only_what_shared_code_asks`, which reads declarations today.
5. The pages.

A release build of the compiler's small programs must give the same optimised code as before: nothing but the source changes. The check of the whole library is `--validate-unreached --release --target-operating-system=windows` (and `linux`) from any small program, with `--standard-library-path`.

mortaro/spite#2131 is worked on by another session (attributes the compiler fills): leave those.

## First: mortaro/spite#2137

The owner wants a function without a body in a program always refused. The issue names the two ways it still fails, both in the installed compiler. Do this one first, in a pull request of its own, because it is a bug. `forms_without_a_body.py` on this branch writes the 27 programs that were tried: make them the test. For box 1, look at every caller of `LibraryFile.is_below_a_library` and why it goes by words (commit a75f68faaa): a build from the cache and `--standard-library-path` must still know their library.

Tick nothing yourself: say per box which test shows it.
