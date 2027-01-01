# Fixes that need names, and the rules on the tree, share a type (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30 and 2026-12-31. What is different today:

- **Your base is the branch `landing_42`**, not `next`: `git fetch origin landing_42 && git reset --hard origin/landing_42` on your own `claude/...` branch. It holds everything that lands next. Open the pull request against `next` all the same.
- Get the compiler of the latest release with `spite-update`. Should it refuse the compiler's source on `landing_42`, build the one of `origin/landing_41` first and go on with that.
- The newest decisions stand on `next`, not on your base: `git fetch origin next && git show origin/next:decisions/DECISIONS.md`. Read the rows from D5650 on.
- Other sessions work at the same time. Another session moves calls out of indexes and arguments (`fixes/abstract_syntax_tree`, `fixes/after_building`) and another one desugars. Stay out of those folders.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that.
- Open a draft pull request with your first push, and push at least every 30 minutes.
- For each box first a test that fails without the repair. A test counts only when you have run it. No test may depend on how long something takes: count something instead (D5674). Tests stand in `tests/` and crash when something is wrong.
- Ask yourself of every change: what does it cost for 100,000 of them, and what if two threads call it? Say what the compiler's own build takes before and after, in time and memory.
- Hot reload runs on Linux too by now, with its tests in `tests/reloading`.
- At the end run `suite.sh` in both builds and copy its tables, with the time, as `how_to_work.md` says. Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

1. **mortaro/spite#1960**: the 12 fixes in `compiler/compiler/fixes/symbols/` get the type that the fixes on the tree have. Take `fixes/tree_fixes.spite` and `fixes/abstract_syntax_tree` as your pattern.
2. **mortaro/spite#1629**: the 76 rules in `compiler/compiler/validators/abstract_syntax_tree/` share a type, and their folder's class finds and runs them.

These are refactors: every program heals to the same files as before, and every error has the same words, the same line and the same place in the order. Show it by comparing the output of all tests in both builds before and after.

What the rule test `compiler_rules_are_validators` (in `tests/programs`) allows is the law for the compiler's own source. Extend it, so a class that doesn't fit is refused in these folders too.
