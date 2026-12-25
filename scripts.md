# No shell scripts: one piece for a fresh session (2026-12-25 16:15)

You're a fresh session with your own branch: start it from `next`, get the offered compiler, and open a draft pull request against `next` with your first push. Read `how_to_work.md` first. Nobody answers questions.

Your one issue is **mortaro/spite#1489**: the repository keeps no shell, Python or PowerShell script besides the two git hooks (D5550 on `master`). The owner: "start on the scripts but know they may change depending on what the test agent brings us". Another agent is working out one standard way to test Spite programs, perhaps a `spite --test`. So begin with what stays whatever comes of that, and do what depends on it last or not at all.

**In this order, one commit each, every one right on its own:**

1. **What somebody runs by hand becomes one Spite program** with a setting for each task: building the compiler with itself until two rounds give the same bytes (`bootstrap.sh`, `selfbuild_on_linux.sh`), comparing what two compilers build (`release_identity.sh`), and timing a development start (`development_start_timing.sh` with its `.py`, `development_start_against.sh`). Read the decisions they rest on (D4543, D4544, D4664, D4743) and keep what they promise: a cache of its own for each round, the same fresh folder for both compilers. Give it a folder of its own that the compiler's program doesn't load as its own source.
2. **The release** (`release.sh`, `release_flag.sh`) becomes a task of the same program that only prints what it would do until a second setting says otherwise. Only the owner releases (D1761): never run it for real, make no tag and no release.
3. **Checks of the source that must always hold become tests** in today's form: `no_mode_in_stages.sh`, `flag_is_one_line.sh`, `one_copy_per_system.py`, `cache_moves_with_its_folder.sh`, `cache_shared_by_two_compiles.sh`. Keep the logic apart from the test around it, because the form of tests may change. `naive_compiler_is_quick.sh` measures time and builds a compiler: make it a task of the program from step 1.
4. **Only a proposal, no code:** how the test runner would do on Linux what `run_on_linux.sh`, `suite_on_linux.sh`, `conformance_on_linux.sh` and `linux_suite.sh` do. Write into the pull request what the runner lacks for it. These four scripts stay for now: every session uses them.

**For all of it:**
- Write plain Spite with what the standard library has: `Process`, `File`, `Directory`, `Path`, `Environment`, `Clock`. Write every path with `/` (D5551); if you have to turn a `\` by hand, that belongs under "Found".
- **What the language or the library makes hard is half the point.** Under "Found": each thing that took a detour, with the smallest program and what you would have liked to write. No new public name in the library: that's the owner's decision, so it goes under "Questions".
- An old script goes in the same commit as what replaces it, after both have given the same answer on the same input. Say in the pull request how you compared them.
- It has to work on Windows too. You can't try that: keep one code path for both systems, and list what has to be run on Windows.
- Change the pages, `AGENTS.md` and both skills with each step, so nothing names a script that's gone. The two files in `compiler/scripts/hooks` stay where they are, or `core.hooksPath` breaks for everyone.
- Don't touch `specification/runner/*.spite`: two other branches change it.

**A newer compiler is coming** (landings 14 and 15, in about an hour). When `how_to_work.md` names it, push your work, merge `next` into your branch this one time, and take the new compiler.

When steps 1 to 3 are done: the whole Linux suite once, then `Ready: <commit>`, "Left", and end.
