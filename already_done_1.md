Find out which old wishes are already fulfilled, in the repository `Mortaro/spite`. These issues were written months ago, when the compiler could do much less. Many of them are done today, and nobody checked. Your work is tests and a report, **no change of the compiler**.

Your issues: 38 69 70 71 72 74 77 78 81 82 83 84 86 87 88 89 90 92 93 96 97 98 99 100 101 103 104 105 106 107 109 111 113 115 116 118 119 120 121 122

For each one:
1. Read "What is missing" and the newest comments. Ignore the "Handoff prompt": it names folders and repositories that no longer exist. Look in `decisions/DECISIONS.md`, `compiler/documentation/optimizations.md` and `specification/tests` for what was built since.
2. Write the smallest program that needs it, and look at what the compiler really makes of it (`--high-ir`, `--low-ir`, the allocations a run counts). Never judge by a page or a comment alone.
3. **Done:** add a test to `specification/tests` that shows it and would fail if it were lost (allocations, a count, a loop in the printed form; never a time). First look whether such a test is there: then name it, don't write a second one.
4. **Partly done or not done:** write in one or two sentences what is missing today, with the small program and its number. If the wish no longer makes sense, because the thing it speaks of is gone, or another issue asks for the same, say that and name it.

Order: go through all of them quickly once (a few minutes each), then the ones that need a new test.

Keep a table in the pull request's text, one row for each issue: number, **done** / **partly** / **not done** / **obsolete** / **same as #N**, the test that shows it, and what is missing. The main session closes issues from that table, so a row says "done" only when a test on your branch or on `next` proves all of it. A wrong "done" is worse than a missing one.
