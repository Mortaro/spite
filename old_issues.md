# Finish old issues

Your message names the issues. Read `how_to_work.md` first. Base: `landing_51` (`git fetch origin landing_51`). Compiler: `spite-update`, the newest release. One branch, one draft pull request against `next` from your first push on. Nobody answers questions.

The owner: "make sure we close as many issues as we can, including ALL bugs and ideally all refactors. Stale issues are bad for public perception." So the aim is that each of your issues can be closed by your pull request, truthfully.

1. **Look first whether it is done already.** Many of these are weeks old, and a lot has landed since. For every box, or for the title where there are none: try it with a small program, read `git log --grep`, the pages and the tests. Look for a newer decision in `decisions/DECISIONS.md` that replaced it (the later one wins).
2. Put a table into the pull request's text, one row for each box: `#N | box | done already / built here / not worth it / split off | the test, number or decision that shows it`.
   - **Done already:** name the test. If none shows it, write one. That's enough for the box.
   - **Not worth it:** only after you looked for the special case where it pays (D5797), with the numbers. A general average is no reason.
   - **Split off:** what is too large. Write the new issue's whole text under "New issues": a title, what a program sees, at most five boxes. Never file it yourself.
3. Then build what is left, bugs first, then the smallest. Each with a test that fails before.
4. `Ready:` as soon as something closes an issue. Don't hold a finished issue back for an unfinished one: if one turns out large, hand in the others and put it under Left.

Known while compiling beats fast while running: look first whether the work can be left out altogether (D5835). Nothing may need a programmer's setting. Never recognise the library by a name (D5833). Never write a case for copies (D5836). Time a change of a pass or the lowering with `time_it.sh`.
