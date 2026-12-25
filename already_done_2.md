Find out which old wishes are already fulfilled, in the repository `Mortaro/spite`. These issues were written months ago, when the compiler could do much less. Many of them are done today, and nobody checked. Your work is tests and a report, **no change of the compiler**.

Your issues: 123 128 131 136 137 139 141 144 146 148 151 152 154 155 161 162 167 172 178 182 188 196 198 199 202 205 218 219 220 221 225 233 244 282 434 436 461 462 463 466 630 632 686

For each one:
1. Read "What is missing" and the newest comments. Ignore the "Handoff prompt": it names folders and repositories that no longer exist. Look in `decisions/DECISIONS.md`, `compiler/documentation/optimizations.md` and `specification/tests` for what was built since.
2. Write the smallest program that needs it, and look at what the compiler really makes of it (`--high-ir`, `--low-ir`, the allocations a run counts). Never judge by a page or a comment alone.
3. **Done:** add a test to `specification/tests` that shows it and would fail if it were lost (allocations, a count, a loop in the printed form; never a time). First look whether such a test is there: then name it, don't write a second one.
4. **Partly done or not done:** write in one or two sentences what is missing today, with the small program and its number. If the wish no longer makes sense, because the thing it speaks of is gone, or another issue asks for the same, say that and name it.

Order: go through all of them quickly once (a few minutes each), then the ones that need a new test.

Keep a table in the pull request's text, one row for each issue: number, **done** / **partly** / **not done** / **obsolete** / **same as #N**, the test that shows it, and what is missing. The main session closes issues from that table, so a row says "done" only when a test on your branch or on `next` proves all of it. A wrong "done" is worse than a missing one.
