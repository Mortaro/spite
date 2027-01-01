# One heap for both systems, then a faster one (2027-01-01)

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

## For everything that makes programs faster

- **One case is enough (D5644).** The compiler recognises the case by what the program does, never by a name, and leaves every other program as it is. Say which case it is.
- **It must stay right.** For each proof, write the programs where it must *not* apply: another thread writes, the list grows, the object is kept elsewhere, a called function changes it, null, an empty list, the last item. Those are tests too.
- **Show the gain by counting**: allocations (`--debug-memory`), counts, jumps or tests left in the optimised code, or instructions (`perf stat`, `valgrind`). Your machine's clock proves nothing. The main session measures the time on a quiet computer and takes out what makes any program slower.
- Say what the change costs: the compiler's own build time and memory, and the size of its executable, before and after. More than 2 % larger needs a reason.
- Ask of every change: what does it cost for 100,000 of them, and what if two threads call it?
- `compiler/documentation/optimizations.md` (or `proofs.md`) gets a section with the case, a small program and its test. Read `techniques.md` and `proofs.md` before you write a new proof: it may be there already.

## For this list

A heap must be right before it is fast. Test it with several threads that make, hand over and free blocks of many sizes, also large ones, and count what is left at the end. mortaro/spite#1965 changes `compiler/compiler/generators/` at the same time: read its pull request, and leave the files it moves where they are. Windows can't be run on your machine: say exactly what has to be tried there.

## The issues

1. **mortaro/spite#1679** (The heap of a Linux build is written by hand in machine code, and only for Linux). **First, though it is the newest**: the rest builds on it, and the owner wants no logic written once per system. The heap's logic stands once, outside the systems' folders.
2. **mortaro/spite#84** (Free small blocks move between size classes, and allocations above 120 bytes stop being calls). Free blocks that change their size class, and allocations above 120 bytes without a call.
3. **mortaro/spite#123** (An allocation finds its thread's free blocks without two loads and two tests). Two loads and two tests less for each small allocation.
4. **mortaro/spite#196** (Objects made and freed on one thread skip the shared allocator paths). Objects made and freed on one thread. Read `$alone` in the issue.
5. **mortaro/spite#1532** (Threads keep the memory their work gave back: 100 MB in a small program on 32 threads). Read D5614 first. Memory that sleeping threads hold goes back.
