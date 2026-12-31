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
word given by position. Beside the settings, that file holds only how they are read and handed on: no list sorts them.
The test `a_compiler_flag_is_one_line` shows that adding a flag takes that one line.

A flag that is no setting of the compiler may be a field of the program's own `Build`. Only the program's code can tell, so
it is judged once the program's `Build` has been read. For that, the file replaces the library's `_refuse_the_undeclared`: here it refuses only words
given by position.

`CommandLine` then finds the program's folder and entry (always the folder the compiler runs in), the standard library
(the one the compiler carries, or `--standard-library-path`), and removes what the last build left.

`test` is the one setting read from the command line alone, since a variable named `TEST` stands on many machines for something else. A
bare `--test` means the same as `--test=true`: every test.

### What it answers

The stages read a setting as an ordinary typed attribute, `environment.hot_reload`, and so does the plan. A value the
library already checked (a Boolean, a number, a text after `=`) is never checked again; the compiler only checks what the
library cannot know, such as a port from 1 to 65535 or a system it writes for. Beside that, `Environment` answers:

- `is_given(name)`: whether a flag or a variable gave the setting. A default from the program's own `spite/build.spite` counts only where nothing did
  (`take_an_option`).
- `given_flags`: every flag as written, also those of the program's `Build`.
- `setting_texts()`: every setting that is on, given or not empty, as a text by name ([a setting as text](#a-setting-as-text)).

### What more is said about some settings

A setting is a build option, one the program's `spite/build.spite` may decide, when the library's `Build` declares a field
of the same name. The few settings that need more said about them are named once, in `command_line/setting_kinds.spite`:

- the ones the compiler supplies to `Build` itself, never taken from the program: `target_operating_system` and
  `standard_library_path`;
- the outputs, which only choose what is written: a reload leaves them out, the program's `Build` reads their declared
  value, and a start given one builds again instead of running the kept build;
- `build` and `executable_path`, outputs that a start leaves out too, since whoever starts the compile writes them;
- `reload_at`, `compile_server`, `keeps_the_compile_server`, `watches_the_program` and `writes_the_start`, given only to
  a process the compiler starts;
- the places a program's files may name, `executable_path`, `final_classes`, `optimization_report` and `cache_path`, which
  must end up inside the program's folder when the program decides them
  ([a place the program's files name](../../documentation/compiler.md#a-place-the-programs-files-name)).

### A setting as text

Two things still need the settings as texts: the conditions a program's `Build` fields are folded from, and the words a
process the compiler starts is given. `Environment.setting_texts()` is the one walk that makes them: a Boolean that is on is
`true`, one given as off is `false`, and any other setting that is not empty or `0` is its text. The plan counts a text
setting as given by the same rule (`BuildPlan.is_set`).
`CommandLine.build_constants()` puts them beside the program's own `Build` fields, and `SettingKinds.flag_words` turns
such a dictionary back into `--name=value` words, leaving out what a reload or a start must not be given. Only a Boolean
that is `true` becomes the bare `--name`: a setting of the compiler's whose declaration is a Boolean, and a field of the
program's `Build` that was given bare or, in the reload code, is declared a Boolean. Any other value keeps `=value`, `true`
included, so a text given as `--title=true` is handed on as written. The compile server, its keeper and watcher, a
start, a reload, the kept build's key and the reload code written into a development program all take their words from it.

### Runs that compile nothing

Some runs are answered before any stage starts, each by a class in `command_line/`:

- `spite --connect` sends a line to a running program and prints its answer (`connect.spite`).
- A typed line that only calls a function of the entry with plain values is run as it is (`quick_call.spite`).
- A development run whose program has not changed starts the last build again (`compile_server/kept_build.spite`).
- The compile server, started beside a development build, stays up and answers questions
  ([development builds](development_builds.md)).

## The build plan

The plan is made from the settings by `BuildPlan()`, which reads the typed `Environment` itself, once the settings are
read and again (`decide()`) when the program's `Build` has been read. It says which kind of build this is:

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
every stage. The test `compiler_stages_never_test_the_mode` reads the compiler's source and fails when a stage tests the mode.
It names the few places that still do. A place that is gone comes off its list, and none is added.

### A test run starts the program itself

With `--test` the plan hands the builder another start (`testing/`). It writes one small class, `Spite.TestRun`, which becomes the entry:
it makes the program's entry class, so the constructor runs as always, and then calls the tests by name. No later
stage knows of it, and a build without the flag has the same bytes as before.

```gdscript error
func TestRun() {
    var tester = Test(Shop)
    tester._take_the_notes("Shop.Orders.OrderTests.test_is_open\tunwanted")
    var started = Shop()
    tester._leave_out_what_ran()
    _tests_0(tester)
    tester._run_a_program("no test ran: ...")
}

func _tests_0(tester: Test) {
    if tester._is_called("Shop.Orders.OrderTests.test_is_empty") {
        var tested = Shop.Orders.OrderTests()
        tester._begin_a_test()
        tested.test_is_empty()
    }
}
```

A test run could walk the classes of the program and call what is named like a test, as `Test(Checks).run()` does. But then every function of every class
is described and built, called or not: a function for another system stops the build, and a large program takes many times as long. The compiler knows the
tests, so it writes the calls (`testing/starts.spite`). With `--test=name` it writes only the calls of those tests, and nothing else of the program is built.

What a run has to remember, such as which tests the program already ran by itself, lies in a second written class, the singleton
`Spite.TestNotes`. `Test._notes` has no body: the compiler answers it with those notes, and with `null` in a build without the flag.

`_begin_a_test` stands behind the constructor of the test's class. A constructor that ends the program with `exit(0)` would otherwise look like a test
that passed (mortaro/spite#1720).

Which tests `--test=name` means is settled while compiling, by `testing/named_tests.spite`, since the compiler knows every name. The
notes then begin with the tests that are not wanted.

The executable is called `<program>_test`, so a test run takes nothing away from the program that may be running beside it.
`Test._start` in the library is the one place that decides how a test is started.

### A test jumps over its sleeps

With `--test` the plan answers `jumps_over_sleeps`, except in a session, which swaps code and lives in real time. `Program.sleep` and `Clock` of the library ask
`_jumps_over_sleeps()`, a function without a body. The builder answers it with `1` or `0` (`building/calls.spite`), so any other build has neither the question
nor the code behind it.

Two words of the program's data hold the time (`LoweredProgram.time_state`): the nanoseconds jumped so far, and whether the test keeps to real time. The low
function `_time_jumps_over` (`lowering/time_jumps.spite`) adds a sleep to the first word and answers yes. It answers no, and the sleep is a real one:

- after `_keeps_to_real_time()`, which the library calls wherever a program reaches something outside itself: a process, a window, a socket, a folder it
  watches, a file it writes or locks, a function handed to a library
- while the pool of threads has a work that isn't finished, since that work goes on in real time

The scheduler of started calls has the jumped time in its ticks and asks the same function before it rests (`lowering/scheduling.spite`). It only rests when no
call can go on, so jumping to the next wake-up keeps the order. Waiting for a helper thread never jumps.

### A loaded folder may reopen the test program

A loaded folder named like the program [adds to it](../../documentation/packages.md#monkey-patching-mods), so in a program `tests` that loads
`../shop`, the classes of `shop/tests` are classes of `Tests`. The name can't tell whose tests they are. `testing/program_tests.spite` goes by the file a
test is written in: below a loaded folder it is a loaded test, called after that folder (`Shop.Tests.CartTests`), whatever its class is named. The notes
hand it to `Test` as `not named`, and a run of the whole program leaves it out.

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
| `small_executables` | [an executable holds 100,000 bytes](architecture.md#an-executable-that-grows-too-large) instead of 2,000,000,000, so a test meets the error with a small program |

A check changes no output, fix or executable. It writes only its own lines to the error stream. `drop_a_read` changes
only what the check compares, and `small_executables` only refuses. A word that isn't a check is an error that names
the checks there are, so a typing mistake never looks like a clean check. Only a plan that a compile goes by asks for the variable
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
| the settings | `../spite/environment.spite`, `command_line/settings.spite`, `command_line/setting_kinds.spite`, `command_line/command_line.spite` |
| what a wrong flag is told | `validators/command_line/` |
| the plan and its three lists | `build_plan/` |

---

Next: [reading the program](reading.md), from a folder of files to a tree per class.
