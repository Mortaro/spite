# The last gaps of nearly finished issues (2026-12-31)

You are a fresh session with a branch of your own. Read `how_to_work.md` on this branch first, above all the parts dated 2026-12-30. What is different today:

- **Your base is `next`**, which is the same as `master`: landing 40 is out.
- Get the compiler of the latest release, as `how_to_work.md` says at its top.
- Everything is tested on the Linux machine you run on: that is why you have this work. Name in "Where it ran" what still has to run on Windows.
- Every commit ends with `Co-authored-by: Claude MODEL <noreply@anthropic.com>`, with the model you really are. The owner decided that. Commits you take over keep the line they have.
- Open a draft pull request against `next` with your first push, and push at least every 30 minutes. The owner's own PC loses its power again and again today, so nothing waits there for you.
- A test counts only when you have run it, and only when it fails without your repair. No test may depend on how long something takes: count something instead (D5674).
- At the end: all topics of `tests/` once, in both builds, with the compiler you built (or the released one, if you changed only tests). Then `Ready: <commit>`, "Left", and end. Nobody answers questions.

Two agents began this on the owner's PC and were cut off by a power cut. Take over what they pushed: merge `origin/last_tests_of_bugs` (Haiku) and `origin/last_gaps_of_bugs` (Sonnet) into your branch, with their commits and credits as they are. Read it critically and run its tests. Done there, to be checked by you: mortaro/spite#1708, mortaro/spite#1780, mortaro/spite#1712. Each issue lacks one thing. Do that and nothing beside it.

1. **mortaro/spite#1730**: every divisor from 2 to 1000 and its negative, written as a constant, for `Integer` and `Long`, against the answer the same division gives when the divisor is read from a list. The last commit of the Haiku branch may have begun it. Measure the compile time of the topic `numbers` before and after, and write both down.
2. **mortaro/spite#1598**: its commit with the 🚧 was never run. It adds one more function of a name the program already has, and says what that save must study again. Run it, correct it, and take the 🚧 away with a commit that finishes it.
3. **mortaro/spite#1514**: `test_an_object_of_constants_is_made_once` builds with `--release` only. Add one that counts the allocations in a development build, if the page says development does the same. If it doesn't, quote the sentence in the pull request.
4. **mortaro/spite#1604**: the workbench's `compare_speed` test gives `judge` made-up times. The box asks for two compilers of known difference. Find a way that needs no second compiler in the repository and no luck with times. If only times could show it, say so and leave it.
5. **mortaro/spite#1531**: `a_pin_stays_in_its_repository`, `a_git_load_the_machine_cannot_do`, `compiling_runs_nothing_that_came_with_the_program` and the workbench's `toy_checkout.spite` still run `git init` themselves. Pull request #1901 says why. Use `tests/.shared/own_repository` where the reason doesn't hold.
6. **mortaro/spite#1791**: a test that holds the compile of a function with many lists to a memory limit. Measure first; take a limit well above what it needs now and well below what it needed before the repair.
7. **mortaro/spite#1786**: a walk given a function held in a local (`var step = note`, then `seedlings.visit(step)`) stays in order, and the report says "Loops run in order (0)". The report names it, with the reason.
8. **mortaro/spite#1705**: a `test_` function with the content of the program `every_listing_names_the_setters_of_a_template` stops the compiler at `compiler/proofs/compile_time_facts/proof.spite:77`, in `check_the_candidates`. Find the cause and repair it.
9. **mortaro/spite#1732**: `test_tls_a_garbled_client_ends_only_itself` shows a fault that only Linux had. Nothing records that it failed without the repair `a44b96202`. Take that repair out for one build of the test program, run it, and write down what happened.

This is more than five issues because each is small. If the time gets long, finish with `Ready:` what you have.
