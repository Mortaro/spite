# A file's path is a Path: bring it up to date (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is the branch `landing_41`**, not `next`: `git fetch origin landing_41 && git reset --hard origin/landing_41` on your own `claude/...` branch. It lands next and holds what your work needs. The released compiler builds it. Open the pull request against `next` all the same.
- Get the compiler of the latest release, as `how_to_work.md` says at its top.
- Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that. Commits you take over keep the line they have.
- Open a draft pull request against `next` with your first push, and push at least every 30 minutes. The owner's own PC loses its power again and again today, so nothing waits there for you.
- A test counts only when you have run it, and only when it fails without your repair. No test may depend on how long something takes: count something instead (D5674).
- At the end: all topics of `tests/` once, in both builds, with the compiler you built (or the released one, if you changed only tests). Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

One thing: pull request #1833, branch `a_files_path_is_a_path` (mortaro/spite#1478, decided by Mortaro in D5523). It changes `Build().program`, `File.path` and `Directory.path` from `String` to `Path`. The library's change was read and found sound, but the branch is older than landings 35 to 41, and hundreds of tests are new since.

1. Merge `origin/a_files_path_is_a_path` into your branch. Where both changed a place, keep what `landing_41` does and fit the change in. Known conflicts: `skills/spite/reference.md`, `tests/packages/.programs/watch_folder` (gone), five reload tests.
2. Everything written since that joins a path as text (`"{build.program}/notes.txt"`) becomes `build.program.joined("notes.txt")`: in `tests/`, `compiler/`, `documentation/`, the skills and the programs' `.txt` files that tests copy. The compiler corrects much of it by itself. Read what it wrote before you commit it, and never let it change what a test is about.
3. Say what the change costs: compile time of the compiler and the size of its executable, before and after.
4. The pages and the skill say it as it is now, and only that.
5. `compiler/documentation/` and the tests about Windows paths need care: name every place whose behaviour on Windows you can only suppose.
