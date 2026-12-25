# Work a loop repeats, and checks made twice (2026-12-25 07:30)

mortaro/spite#1398 is read up to 311b17f50 and lands with landing 12, without 214adbb91; you are a fresh session with your own branch: start from `next`, get the offered compiler, and open a draft pull request with your first push. `how_to_work.md` holds as before, and `linux_failures_of_next.txt` names the tests that fail on Linux without you.

Merge #1398's branch into your own first (without 214adbb91): your work changes the same passes, and it lands after it.

In this order. The issues' bodies are from October, so their "handoff prompt" and links to other repositories are out of date: the one repository `Mortaro/spite` and `AGENTS.md` hold. The newest comment on each says what was still true on 24 December; its small programs stand in mortaro/spite#1417. Look for newer rows in `decisions/DECISIONS.md` before you begin.

1. **mortaro/spite#139**: in a loop that calls something on every pass, values the call can't write are loaded again each time. The compiler already knows what each function writes (#1409's and #1157's studies read it): ask that, never a second study.
2. **mortaro/spite#148**, only the first half: a check of a list's bounds that stands before a function is copied into the loop is made again after it. The second half (deciding what to copy by registers) only if the first measurement shows a gain worth having; else write the numbers down.
3. **mortaro/spite#146**: moving unchanging work out of a loop sees the cleaned-up blocks. If no program gains, say so with the count of moves in the compiler's own build, and leave it.
4. **mortaro/spite#401**: a data address used several times stays in a register when one is free. Measure the size of the code again first, since the numbers are from November.

A crash must still happen at the same place with the same report, a value another thread may write is never kept, and no program gets slower. For each: a small program before and after, plus the compiler building itself (time, processor time, size of its code).

At most these four in the pull request. Push after every finished step, so nothing is lost if the session ends early. When they are done: the whole Linux suite once, results in the pull request, then take it out of draft.
