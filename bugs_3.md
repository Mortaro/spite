# Five bugs for a fresh session (2026-12-25 14:50)

You're a fresh session with your own branch: start it from `next` (landing 13), get the offered compiler, and open a draft pull request with your first push. Read `how_to_work.md` first: one branch, one pull request, at most these five issues, then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Read each issue whole, with its comments, and look for newer rows in `decisions/DECISIONS.md`: the newest decision wins.

1. **mortaro/spite#1484**: an attribute that only a walk lists is removed from the source file. It deletes what a programmer wrote, so it comes first.
2. **mortaro/spite#1480**: `--validate-unreached` stops the compiler itself where a class is made from a held class value. Make the smallest program yourself. Slop's own check isn't yours: write the last box as "to run on Windows".
3. **mortaro/spite#1475**: the test runner leaves out, on Windows, the programs that listen on the whole network, and says which it left out. On Linux they run as before.
4. **mortaro/spite#1415**: only the last box, a reload with a changed default in `spite/build.spite`.
5. **mortaro/spite#1314**: only the last box, the general question. Answer it from the code: list each place where a proof follows a call only because a class of the program happens to exist, repair the cheap ones, and write the others down with their smallest program.

mortaro/spite#1414 (language) and mortaro/spite#1408 (lifetimes) are open beside you: change as little as you can in the fixer's unread rules and in the lowering of calls.

Each bug gets a test that fails with the offered compiler and passes with yours. When all are done: the whole Linux suite once.

**Added 16:30.** mortaro/spite#1496 (the fixer deletes checks on build settings) is close to your first issue, but another branch repairs it: leave `proven_check` alone. A newer compiler is coming (landings 14 and 15). When `how_to_work.md` names it, push your work, merge `next` into your branch this one time, and take the new compiler.
