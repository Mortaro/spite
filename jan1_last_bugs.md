# The last boxes of five bugs (2027-01-01)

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

These are repaired already for the most part: read the newest comments and the tests that name the issue, and do only what is missing. Show for each box which test stands for it.

## The issues

1. **mortaro/spite#1714** (The order in which a chain calls its functions depends on unrelated code). mortaro/spite#1936 repaired it for chains. Left: functions a program adds to `List` itself whose first lines have an effect. Nothing a program shows may depend on whether a proof succeeds.
2. **mortaro/spite#1735** (Optimiser passes that nothing misses when they are lost). A test for each pass that nothing misses when it is lost: it asks the final code whether the pass ran, and one where it must stay out. Look first which have one by now.
3. **mortaro/spite#1780** (An IP address with a huge number in it stops the program). Left: damaged and random input for the readers of HTTP requests, HTTP answers and web sockets, the same input on every run. Nothing may listen on the network; feed the readers directly.
4. **mortaro/spite#1786** (A program's own walk that takes a function runs on one thread). `numbers.each(step)` with a local function value doesn't run in bands, or isn't named in the report.
5. **mortaro/spite#1950** (Compiling many tests at once stands still in one function that compares every pair). Left: a test that counts the work, a comparison of the counted links before and after, and the part with the template tests on a machine with 8 GB.
