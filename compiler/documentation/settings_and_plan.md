# Settings and the build plan

Before the compiler reads a line of your program, it answers two questions: what was I asked to do, and how does a build
of that kind go? The first answer is the settings, the second is the build plan.

    spite                    a development build: starts fast, swaps in what you save
    spite --release          a release build: every optimisation
    spite --validate-unreached    no executable: every function is checked

## The settings

The compiler reads its own settings the way any Spite program does
([programs.md](../../documentation/programs.md#run-time-settings-environment)): `compiler/spite/environment.spite` declares
each one as a `var` with its default, and that line is the whole declaration of a flag.

```gdscript
var high_ir = false
var cache_path = ""
```

The library fills each from its flag or its variable (`--cache-path=...`, `CACHE_PATH`), checks its type, and refuses a
word given by position. The rest of the file only sorts flags into groups that say more about some of them: which ones a
program may read as `Build.<name>`, which only choose what is written, which a reload leaves out. The lists name a flag
through reflection (`Environment.attributes["high_ir"].name`), so removing or misspelling one stops the build.
`compiler/scripts/flag_is_one_line.sh` shows that adding a flag takes that one line.

A flag that is no setting of the compiler may be a field of the program's own `Build`. Only the program's code can tell, so
it is judged once the program's `Build` has been read. For that, the file replaces the library's `_refuse_the_undeclared`: here it refuses only words
given by position.

### What it answers

The stages read a setting as an ordinary typed attribute, `environment.hot_reload`. Beside that, `Environment` answers:

- `is_given(name)`: whether a flag or a variable gave the setting. A default from the program's own `spite/build.spite` counts only where nothing did
  (`take_an_option`).
- `given_flags()`: every flag as written, also those of the program's `Build`.
- `handed_settings()`: the settings as flags again, for a process that the compiler starts, such as a reload or the compile server.

What the program reads as `Build.<name>` comes from `CommandLine.build_constants()`, as the texts that conditions are folded from.

`CommandLine` then finds the program's folder and entry (always the folder the compiler runs in), the standard library
(the one the compiler carries, or `--standard-library-path`), and removes what the last build left.

### Runs that compile nothing

Some runs are answered before any stage starts, each by a class in `command_line/`:

- `spite --connect` sends a line to a running program and prints its answer (`connect.spite`).
- A typed line that only calls a function of the entry with plain values is run as it is (`quick_call.spite`).
- A development run whose program has not changed starts the last build again (`compile_server/kept_build.spite`).
- The compile server, started beside a development build, stays up and answers questions
  ([development builds](development_builds.md)).

## The build plan

The plan is made from the settings by `BuildPlan`, once the settings are read and again when the program's `Build` has
been read. It says which kind of build this is:

| Kind | When |
|---|---|
| release | `--release` |
| development | everything else on Windows, and `--development`, `--hot-reload`, `--repl`, `--repl-port` |
| validation | `--validate-unreached` without `--build` |
| reload | a running program asked for its changed code |
| typed line | a line was typed into a running program |

Then it answers every question the stages have about it: which proofs and passes run, in which order, and which
implementation of a part to use.

### No stage tests the mode

**A build's kind is tested in one place, the plan.** Nothing after it asks "is this a hot reload?". Where two kinds of
build need different behaviour, the plan does one of three things:

- **It leaves a pass or proof out of a list.** `proof_list.spite`, `high_pass_list.spite` and `low_pass_list.spite` are the
  lists, in the order they run. A development build runs no low pass at all, so its low list is empty. A build with a REPL leaves out the proof that every
  attribute is read, since a typed line may read it.
- **It hands a stage a setting**, named for what it does and not for the build that wants it: `shrinks_every_class`,
  `follows_parameters`.
- **It hands a stage one of two implementations** of the same `type`, each in a folder of its own:

| What is chosen | Release | A build that swaps code |
|---|---|---|
| how a function is called (`CallShape`) | directly | through a slot that a reload can point elsewhere |
| where values live (`ValueAllocation`) | registers | each value in its own place in the frame |
| how a class is laid out (`ClassPlacing`) | packed | with room to change while objects of it exist |
| how freed blocks are kept (`BlockKeeping`) | plainly | listed, so a reload can find every object |
| what the lowering adds (`LoweringAdditions`) | nothing | the points where a reload may happen |
| what a crash does (`CrashRescuing`) | ends the program | goes back to the last safe point |
| what is written (`ProgramWriting`) | an executable | an executable and what a reload must know about it, or a library with the changed code |

Which files are read (`ProgramReading`) is chosen the same way: the ones the program reaches, or, for a check and for a
session without hot reload, all of them.

So every stage can be read without knowing which builds exist, and a new kind of build is a new plan and not a new `if` in
every stage. `compiler/scripts/no_mode_in_stages.sh` counts the tests of the mode outside the plan and fails when there is
one.

### Checks for whoever works on the compiler

A check that only reports, and that no program's author needs, is asked for with one process variable,
`SPITE_COMPILER_CHECKS`, a list of words separated by commas. The plan reads it from the process, not from the
settings, so a program setting of the same name never turns a check on. No flag, `Environment` attribute or `.env` line
reaches it. `build_plan/asked_checks.spite` holds the words there are:

| Word | What it does |
|---|---|
| `body_reads` | [checks every body's record of what it read](high_representation.md#checking-the-records) |
| `drop_a_read` | with `body_reads`: the first body built again that reads its retyped parameters gets none while its record says what it read the first time, so the check must name it |
| `reflection_fills` | [makes every reflection fill anew and compares it](architecture.md#checking-the-fills) |
| `first_fills` | with `reflection_fills`: compares the first fill of each class, so the check must name those made again |

A check changes no output, fix or executable. It writes only its own lines to the error stream. `drop_a_read` changes
only what the check compares. A word that isn't a check is an error that names the checks there are, so a typing
mistake never looks like a clean check. Only a plan that a compile goes by asks for the variable
(`BuildPlan.ask_for_the_checks`): many objects hold a plan by default that their constructor replaces, and such a default is
[left out](optimizations.md#defaults-the-constructor-replaces-are-never-made) only while making it asks the system nothing.
A compile server ignores the variable, and a compile that asks for a check
neither starts nor asks a server or a kept build. That way a check runs in the process that asked for it, or the
compile fails.

Older test hooks have process variables of their own and could move here: `SPITE_WATCHES_THE_COUNTS`
(`command_line.spite`), `SPITE_EDIT_BEFORE_WRITING`, `SPITE_BREAK_THE_WORDS`, `SPITE_REPORT_THE_WORDS`, `SPITE_WRITE_INSTEAD_OF_A_FIX`, `SPITE_DROP_WHILE_READING` (`fixes/fixes.spite`),
`SPITE_FIX_RESTARTS`, `SPITE_RESTART_REQUEST` (`fixes/restarts.spite`) and `SPITE_MOVE_BEFORE_READING`
(`symbols/files_on_disk.spite`).

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| the order of everything | `compiler.spite` |
| the settings | `../spite/environment.spite`, `command_line/settings.spite`, `command_line/command_line.spite` |
| what a wrong flag is told | `validators/command_line/` |
| the plan and its three lists | `build_plan/` |

---

Next: [reading the program](reading.md), from a folder of files to a tree per class.
