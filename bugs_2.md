# Five bugs, in a new pull request (2026-12-25 05:35)

mortaro/spite#1397 is read and lands with landing 11; leave its branch as it is. Start a new branch from `next` (landing 10), get the offered compiler again, and open a draft pull request with your first push. `how_to_work.md` holds as before, and `linux_failures_of_next.txt` names the tests that fail without your work.

In this order. Read each issue whole, with its comments, and look for newer rows in `decisions/DECISIONS.md` that name it: the newest decision wins.

1. **mortaro/spite#1449**: two types with the same written attributes are taken for one, though `Tone` is another enum in each class. The smallest repair names the attributes' types by their class before two types are compared or shared. Watch the number of copies in the compiler's own build: it must not grow for types that really are the same.
2. **mortaro/spite#1451** (new, 06:00): the fixer renames a class's own `deep_copy()` or `copy()`, so the program silently means something else. One list of the names the language calls itself, asked by every fix that renames or removes a function.
3. **mortaro/spite#1283**: a write that fails has already emptied the file. Say in the pull request what your repair does when the program or the machine stops in the middle of a write. Replacing a file in one step under a new public name is the owner's question and isn't part of this.
4. **mortaro/spite#1286**: a cache or build folder that came with a program is believed. The rest is about `.spite/build` and `.spite` beside the program: only what this machine's compiler wrote may be believed. A start from a kept build must stay as quick as now (measure ten starts before and after).
5. **mortaro/spite#1288**: only the last box is left, the step that gets slow just below the nesting limit. mortaro/spite#1398 already made several steps of large functions quick, so merge its branch into a trial copy first and see whether the box still fails.
6. **mortaro/spite#1400**, only where Linux can show it: a link further down in the folder, and the gap between asking and entering. The Windows half is tested on the PC.

(mortaro/spite#1262 stood here. Its last box waits for a decision, so leave it.)

Each bug gets a test that fails with the offered compiler and passes with yours. A repair that needs a new public name or changes how the language reads: stop, describe it in the pull request, take the next one. Test on Linux; what only Windows shows you write down as "to run on Windows", with the names of the tests.

When all are done: the whole Linux suite once, results in the pull request, then take it out of draft.
