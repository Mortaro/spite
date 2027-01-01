# Enums instead of texts (2027-01-01)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first. What is different today, and goes before it:

- **Your base is the branch `landing_43`**, not `next`: `git fetch origin landing_43 && git reset --hard origin/landing_43` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler that belongs to your base with `spite-update 2027-01-01-0314`, once. It builds `landing_43`; a newer release has other flags and does not. Should it refuse something there, build the one of `origin/landing_42` first and go on with that.
- Read `AGENTS.md`, `compiler/skills/compiler/SKILL.md`, and the newest rows of `decisions/DECISIONS.md` (from D5640 on). Search the decisions for each issue before you begin it: a later decision wins over an older issue. If one makes the issue pointless, or the compiler does it already, write that down with the decision or a small program that shows it, and go on.
- **The order is from the oldest issue to the newest.** Finish one, commit it, push it, then begin the next. One that turns out to need days is split: bring the part that is right on its own, and say what is left.
- The old issues end with a "Handoff prompt" about six repositories and files that are gone (`TODO.md`, `specification/`). Ignore it. Their newest comments say what was tried last and what is still missing. They also name small programs in brackets, which stand in the text or the branch of mortaro/spite#1416 and mortaro/spite#1417.
- Twenty other sessions work at the same time, each on a list of its own (`jan1_*.md`). So keep a new proof or pass in a file of its own, change shared files as little as you can, and don't tidy up what isn't yours.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the change. A test counts only when you have run it. Tests stand in `tests/` and crash when something is wrong. No test may depend on how long something takes: count something instead (D5674).
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then a comment `Ready: <commit>`, "Left", and end. Nobody answers questions: what needs the owner goes under "Questions" in the pull request, and you leave that part out.

## For this list

A fix works on the syntax tree and has the one type of the fixes (D5651). mortaro/spite#1964 is finishing that type: read how it looks there and write yours in the same form, in a folder of its own. What has one right spelling is fixed; an error is for a real choice. A fix never rewrites library files, and the compiler never refuses what its own fix wrote: each test compiles the healed program a second time.

## The issues

1. **mortaro/spite#1683** (The operating system is an enum, and an enum compared with a text is rewritten). D5660. The operating system is an enum. The library, the compiler, the tests and the pages are rewritten by the compiler itself.
2. **mortaro/spite#1684** (A text setting that ifs use like an enum becomes an enum). D5660. Read the newest text of the issue: the compiler looks at every `if` of the program.
3. **mortaro/spite#1687** (What doesn't change in a loop is moved out of it, in the file). D5661. What doesn't change in a loop is moved out of it, in the file, only where the program surely stays the same.
4. **mortaro/spite#1928** (An enum has no order: `mood < 'glad'` is refused like its call). An enum has no order.
