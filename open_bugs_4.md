# Two bugs that nobody repairs yet (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `next`**, which is the same as `master`: landing 38 is out. Open your pull request against `next`, as a draft, with your first push. `landing_41` on GitHub holds the work that lands after it: look there with `git diff origin/next...origin/landing_41 -- FILE` before you design a repair, but don't build on it.
- Get the compiler of the latest release, as `how_to_work.md` says at its top. It is the compiler of your base.
- Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Check first that neither is done or replaced: `git log --oneline --grep='#N'`, the newest rows of `decisions/DECISIONS.md`. The newest decision wins.
- Push early. A test counts only when you have run it, and only when it fails without your repair.
- At the end: all topics of `tests/` once, in both builds, with the compiler you built. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

1. **mortaro/spite#1922**: one `deep_copy()` of a tree takes the proof of where tags stand from every class. A first try found that the cause is not where the issue looks. A deep copy of one class that has a `tree_node` of its own loses the proof even when its tree holds only itself. An untried guess: functions of the library's source such as `List.deep_copy` count as starting points and reach every `_deep_copy_in` by its name. Show the cause before you change anything. The danger is the other direction: a proof that is kept although a copy places a tag elsewhere makes a program read an object that isn't there. Write a program for that too, and show that it is still refused.
2. **mortaro/spite#1756**: a class question that is known while compiling, about an attribute behind a link that may be missing. A first repair was taken out again, because it answered nothing: the union is read through a call of a conversion. `tests/testing/.programs/a_class_test_reads_its_attribute` changes with it. A getter or a call in the asked value keeps the error.

One commit or more for each issue. If one of them doesn't work out, write what you found into the pull request and leave it out, instead of building around it.
