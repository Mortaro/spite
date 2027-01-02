# A refactor that touches many files

Your message names the issue. Read `how_to_work.md` first, then the issue and every decision it names. Base: `landing_52` (`git fetch origin landing_52`; not proven yet: a fault you find in it goes under "Found"). Compiler: `spite-update`, the newest release.

Your change touches many files, while thirty other agents change the same ones. So:

1. **What can be done by a script is done by a script.** Put it into `compiler/scripts/` of your branch, so that it can be run again on a newer base. The pull request holds the script, what it made, and what you wrote by hand in commits apart: first the script, then its result, then the hand's work.
2. When a newer landing branch appears, merge it by taking its files, running the script again and putting the hand's commits on top. Say in the pull request how to repeat it in three lines.
3. Nothing a program does may change: `low IR` of ten different programs the same before and after, text by text, and the compiler built by itself the same size to 0.1 %. If a line differs, find out why.
4. A part that stands alone is handed in alone: `Ready:` for each, as soon as it holds. A half-moved state is fine when everything builds and the count of old places is in a test that only lets it go down.

| Issue | To know |
|---|---|
| #2059 | One `runs_after(): List<Class>` instead of `must_run_after` and `runs_again_after`; one entry is one run (D5781, the newest row about it wins). `scripts/runs_after.py` and `scripts/onearray.py` of this branch simulate today's order as one list: the order of all runs must come out the same. `test_the_passes_run_in_one_order` holds it. `another_turn` stays |
| #1587 | Registers have a class of their own in the low IR |
| #2088 | One visitor for each form, beside it, with `read` and `rewrite` (D5813). Begin with the walks that are written twice in `proofs/` |
| #1959, then #1698 | The compiler asks its call, and only the command line reads the environment (D5690, D5692, D5695). #1953 is on the base already |
| #1961 | The 46 fixes that need types share the type of the others (D5651). Another agent writes #1627/#1626 (fixes ask their validators): look at its open pull request first and build on its type |
| #2143 | A copy for a type is plain Spite (D5836). Begin with the table of the 307 places, and take out those that only repeat what the types say. Another agent writes #1603 (the desugaring step) and #2140 |
| #1920 | Not wide, only left alone: `program.is_asked_to_close` (D5679). See which boxes are open |
