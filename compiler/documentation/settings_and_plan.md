# Settings and what a build does

Before the compiler reads a line of your program, it answers two questions: what was I asked to do, and how does a build
of that kind go? The command line reads the first from the compiler's own `Environment`, and a `CompileCall` it fills answers both.

    spite                    a development build: starts fast, swaps in what you save
    spite --release          a release build: every optimisation, and nothing is run
    spite --validate-unreached    no executable: every function is checked

## The settings

The compiler reads its own settings the way any Spite program does
([programs.md](../../documentation/programs.md#run-time-settings-environment)): `compiler/spite/environment.spite` declares
each one as a `var` with its default, and that line is the whole declaration of a flag.

```gdscript title=spite/environment.spite
var inspect = ""
var cache_path = ""
```
```gdscript title=a_flag_is_a_setting/a_flag_is_a_setting.spite entry vars=cache-path:kept
uses console = Console()
uses environment = Environment()

func AFlagIsASetting() {
    load "../spite"
    console.print("cache in", environment.cache_path, "inspects nothing:", environment.inspect.is_empty)
}
```
```output
cache in kept inspects nothing: true
```

The library fills each from its flag or its variable (`--cache-path=...`, `CACHE_PATH`), checks its type, and refuses a
word given by position. Beside the settings, that file holds only how they are read and handed on: no list sorts them.
The test `a_compiler_flag_is_one_line` shows that adding a flag takes that one line.

A flag that is no setting of the compiler may be a field of the program's own `Build`. Only the program's code can tell, so
it is judged once the program's `Build` has been read. For that, the file replaces the library's `_refuse_the_undeclared`: here it refuses only words
given by position.

`CommandLine` then finds the program's folder and entry (always the folder the compiler runs in), the standard library
(the one the compiler carries, or `--standard-library-path`), and removes what the last build left.

`test` and `eval` are read from the command line alone, since a variable named `TEST` stands on many machines for something else. A
bare `--test` means the same as `--test=true`: every test.

### What it answers

The stages never read it: they read the same setting from their [call](#the-call), `call.cache_path`. A value the
library already checked (a Boolean, a number, a text after `=`) is never checked again; the compiler only checks what the
library cannot know, such as a port from 1 to 65535 or a system it writes for. Beside that, `Environment` answers the command line:

- `is_given(name)`: whether a flag or a variable gave the setting. A default from the program's own `spite/build.spite` counts only where nothing did
  (`take_an_option`).
- `given_flags`: every flag as written, also those of the program's `Build`.
- `setting_texts()`: every setting that is on, given or not empty, as a text by name ([a setting as text](#a-setting-as-text)).

### What more is said about some settings

A setting is a build option, one the program's `spite/build.spite` may decide, when the library's `Build` declares a field
of the same name. The few settings that need more said about them are named once, in `command_line/setting_kinds.spite`:

- the ones the compiler supplies to `Build` itself, never taken from the program: `target_operating_system` and
  `standard_library_path`, and `development`, `operating_system` and `program`, which are no settings at all;
- the outputs, which only choose what is written: a reload leaves them out, the program's `Build` reads their declared
  value, and a start given one builds again instead of running the kept build;
- `executable_path`, an output that a start leaves out too, since whoever starts the compile writes it;
- `reload_at`, `compile_server`, `keeps_the_compile_server`, `watches_the_program`, `writes_the_start`, `is_kept_by_a_keeper`,
  `ends_with_its_keeper` and `ends_the_server_at`, given only to
  a process the compiler starts;
- the places a program's files may name, `executable_path` and `cache_path`, which
  must end up inside the program's folder when the program decides them
  ([a place the program's files name](../../documentation/compiler.md#a-place-the-programs-files-name)).

### A setting as text

Two things still need the settings as texts: the conditions a program's `Build` fields are folded from, and the words a
process the compiler starts is given. `Environment.setting_texts()` is the one walk that makes them: a Boolean that is on is
`true`, one given as off is `false`, and any other setting that is not empty or `0` is its text. A text
setting counts as given by the same rule (`CompileCall.is_set`).
`CommandLine.build_constants()` puts them beside the program's own `Build` fields, and `SettingKinds.flag_words` turns
such a dictionary back into `--name=value` words, leaving out what a reload or a start must not be given. Only a Boolean
that is `true` becomes the bare `--name`: a setting of the compiler's whose declaration is a Boolean, and a field of the
program's `Build` that was given bare or, in the reload code, is declared a Boolean. Any other value keeps `=value`, `true`
included, so a text given as `--title=true` is handed on as written. The compile server, its keeper and watcher, a
start, a reload, the kept build's key and the reload code written into a development program all take their words from it.

### Runs that compile nothing

Some runs are answered before any stage starts, each by a class in `command_line/`:

- `spite --eval` sends a line to the program that runs in the folder and prints its answer, and `spite --repl` goes into that program when there is
  one (`connect.spite`).
- A typed line that only calls a function of the entry with plain values is run as it is (`quick_call.spite`).
- A development run whose program has not changed starts the last build again (`compile_server/kept_build.spite`).
- The compile server, started beside a development build, stays up and answers questions
  ([development builds](development_builds.md)).

## What a build does

What a build does often follows from several settings: code is swapped with `--hot-reload`, `--repl` or `--repl-port`. Each such answer is a getter of the
[call](#the-call), named for what the build does, and stands there once.

```gdscript piece
func get_swaps_code(): Boolean {
    return calls_quickly or hot_reload
}
```

| Getter | True for |
|---|---|
| `optimizes_the_program` | a release build |
| `swaps_code` | `--hot-reload`, `--repl`, `--repl-port` |
| `calls_quickly` | `--repl`, `--repl-port` |
| `is_a_development_build` | a build for this system without `--release` |
| `is_lowered` | everything but `--validate-unreached` |
| `runs_what_it_builds` | a build for this system that is no release, and a test run |
| `tells_the_executable` | a release and a build for another system, which print the path |
| `is_launched` | a process the compiler starts beside a development program |
| `reloads` | code for a program that already runs |
| `has_a_running_program` | the same, once that program runs |
| `starts_a_development_program` | a build that swaps code, when it starts a program |
| `jumps_over_sleeps` | `--test` ([a test jumps over its sleeps](#a-test-jumps-over-its-sleeps)) |

A getter reads the settings each time it is asked. So it is right after the program's `Build` was read, and in the compile server, which builds several
times and changes `reload_at` in between.

Three answers are the command line's own, set on the call and never read from a flag: `is_a_development_build`, and for the tests that watch every
count `watches_the_counts` and `forgotten_class`.

### The call

`CompileCall` holds what one compile was asked: each setting under the name of its flag, and the answers above. It is a plain class, so two
compiles in one process can each have their own.

Only the command line reads flags, variables and the `.env` file. `CommandLine.GivenCall` copies the settings of `Environment` into a call, and
`CommandLine` keeps one and fills it again after every setting it changes itself, such as `hot_reload` for a development build, an option
of the program's `Build`, or `reload_at` in the compile server. Then it hands that call on, where the compiler hands on its context already:

| Who | Asks |
|---|---|
| the symbol table | `symbols.call`, given by `Symbols` |
| every stage after the names | `model.call`, which `NameResolution` gives each `Model.ProgramModel` |
| a pass or a proof | `high.call`, the model's |
| the building | `context.program.call` |
| the lowering and a low pass | `low.call`, the high program's |
| the generator, the outputs, the development parts, the proof list | the call they are made with |

The test `only_the_command_line_reads_the_environment` reads the compiler's source and fails when a file outside `command_line/` makes
`Environment()`. It names the one place that still does: `fixes/restarts.spite` starts the compiler again with the flags it was given.

### A build that is not run

A development build runs its program, and a release never does. The tests and the workbench need more: a development executable
they start themselves, and a program that is checked whole and built by one compile. No flag asks for that, since a program's author has no use
for it. It is the process variable `SPITE_ONLY_BUILDS=true`, read once by `Environment`:

```bash
SPITE_ONLY_BUILDS=true spite --hot-reload=false
```

Such a compile builds, runs nothing and prints no path. With `--validate-unreached` it checks every function and builds too. `tests/compiled.spite`
sets it for every program it compiles, and `Checkout.only_builds` in the workbench.

`SPITE_ONLY_BUILDS=development` does the same, and without `--release` it makes the development build for another system too, where a user always gets the
optimised one. Only the test that [compares both systems](systems.md#one-program-is-lowered-alike-for-every-system) asks for it.

### No stage tests the mode

**A build's kind is tested in one place, `CompileCall`.** Nothing else asks for `--release` or `--hot-reload` itself. Where two kinds of
build need different behaviour, one of three things happens:

- **A pass asks its call in `should_run`**, `high.call`, before it asks what the program holds ([how a pass gets its
  place](architecture.md#how-a-pass-gets-its-place)).
  A development build runs no low pass at all: `LowOptimizationPasses.run` answers that once for its folder.
- **A proof is left out of a list**, `proof_list.spite`, in the order they run. A build with a REPL leaves out the proof that every
  attribute is read, since a typed line may read it.
- **A stage is handed a setting**, named for what it does and not for the build that wants it: `shrinks_every_class`,
  `follows_parameters`.
- **A stage uses one of two implementations** of the same `type`, each in a folder of its own:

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

So every stage can be read without knowing which builds exist, and a new kind of build is a new answer in `CompileCall` and not a new `if` in
every stage. The test `compiler_stages_never_test_the_mode` reads the compiler's source and fails when a stage tests the mode.
It names the few places that still do. A place that is gone comes off its list, and none is added.

### A test run starts the program itself

With `--test` the builder uses another start (`testing/`). It writes one small class, `Spite.TestRun`, which becomes the entry:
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

### Which classes a test run reads

To know the names of all tests, `testing/program_tests.spite` parses each file that has the word `test` in it, and looks at the functions it
declares. A class takes part in the program only when a test of it runs, so `--test=name` reads the classes of those tests and what they
mention, and `--test` reads every class. A class whose files are several, or that was read already, is asked itself.

Before, every class of the program was read to look for tests. For the 117 tests of one folder that took 95 seconds and 1 GB in this repository, where
compiling the tests of that folder alone takes 6.

### A large test run is compiled in parts

One program for the 6,000 tests of this repository took 21 minutes and 10 GB to compile, almost all of it in one thread. So a run of more than 400
tests becomes several programs of 200 tests each, and several of them are compiled at once. The run answers what one program would answer:

- **The first compile only plans.** It finds the tests, writes them with their parts into a folder beside its request file (`testing/plan.spite`) and
  tells [the compiler that was started](architecture.md#one-compiler-runs-the-restarts) `parts`. That one compiles them (`testing/parts_at_once.spite`): one always, and another
  beside it while a quarter of the processors stays free and the memory has room for one more part, as the [test runs share the computer](#test-runs-share-the-computer). A compile knows its part from
  `SPITE_TEST_PLAN` and `SPITE_TEST_PART` (`testing/part.spite`).
- **The first part runs the tests and has none itself.** The run starts when every part is compiled, so a mistake in one of them is told before any test runs, as
  always. The program of the first part is `<program>_test`, the others are `<program>_test_2` and so on. It runs the constructor of the
  entry once, and it knows the tests of the other parts by name: for each it starts the program that holds it, with `SPITE_TEST` as ever. So the
  order, the count and the exit code are those of one program. Which tests a part [skips](../../documentation/testing.md#every-way-through-a-test-reaches-a-crash) is known when it is built,
  and the first one reads it in `<program>_test.skipped`.
- **The first part also reads every class**, so a mistake in a class no test uses is told, and a rule about several classes, such as a type two of
  them declare, sees all of them. The others read what their tests need. A test that walks every class makes a copy for each, so it would cost much more there.
- **Only one compile at a time changes a source.** A part that found something to heal writes nothing: it tells `alone` and ends. The other parts are
  stopped, and that part is compiled again by itself and may write. The parts that were ready before are compiled again after it, since they were built from
  the older source. A renamed function is corrected in the tests of the part that found it. The other parts correct a call that is now a read by themselves,
  and tell a read that needs its `()` as an error.
- **A part that ran out of memory beside others** is compiled again later, with fewer beside it. Only when it had the computer for itself, its error is told.
- **What the parts tell is told once**, each line where it came first, and the errors are counted together. One program stops at the first stage that
  found a mistake, and each part stops at its own, so parts can tell more mistakes at once.

A run stays one program when its parts could differ from it: when the program runs tests itself with `Test`, when nothing runs, with an own
place for the executable, and when a report of the build is asked for. `SPITE_TESTS_IN_A_PART` gives another size, so a test of the compiler
needs only a few tests to have several parts.

Two runs in one folder write the same executables, as before. A test process that finds no test of its name fails with `no test ran`, so a run
whose programs were replaced by another run can't count such a test as passed.

### Test runs share the computer

A run decides before each start whether another test, or another part of its compile, has room (`Test._has_room` in the library,
`PartsAtOnce.has_room` in the compiler). Nothing is set for it (D5672):

- **What one takes is learned.** A process that ended tells the most memory it held (`Process._peak_megabytes`), with the programs it started,
  such as a compiler a test starts: on Linux `wait4` answers it for the process and the children it waited for; on Windows each test and each
  compile of a part is put into a job object of its own before it runs its first instruction, and the job answers `PeakJobMemoryUsed`. The job
  only counts: it ends nothing, and jobs of the test's own nest inside it. The next one is expected to take the most of the last eight. Before
  the first one ends the run guesses 1500 MB. One the system refuses a job counts as 1500 MB.
- **What is promised counts.** A test that has just started holds little yet. So the run counts, for each one it runs, what is expected less what
  its processes hold now (`Process._megabytes_held`, on Windows the job's `JobMemory`, which Windows 10 and newer tell), and starts another only when the free memory, less that, less what the other runs
  promised and less a reserve of a sixteenth of the memory, at most 1 GB, still holds one more.
- **The runs tell each other.** Each run writes how many it runs and what they promised, rounded up to steps of 256 MB, into a file named by
  its process number, in
  `/dev/shm/spite_runs` on Linux, which is memory, and `%TEMP%\spite_runs` on Windows (`Program._claim`, `Program._read_the_claims`). The
  file of a process that is gone is removed by the next run that reads it. The file is written only when a test or a part starts or ends and the
  text differs from the one written before, so a run that waits writes nothing. The others' files are read again when one of the run's own
  starts or ends, and otherwise at most every 250 ms. All runs together keep a quarter of the processors free, and each
  one always runs at least one.
- **What the system allows is what counts.** On Linux the free memory and the processors are those of the run's memory group (cgroup v1 or v2,
  up to the root) and the processors it may run on.
- **A test the system stopped for memory runs again alone.** On Linux that is a test killed by signal 9 while the kernel's count of such kills
  (`oom_kill` in `/proc/vmstat`) went up. The run starts nothing beside it, and tells `ran again alone: ...` under its line. Stopped once more,
  it fails and says that too. A test that ran out of time fails as any other (D5674).

- **Checked by**: tests/testing/a_test_run_tells_what_its_tests_take on Linux, tests/testing/a_test_run_counts_what_the_programs_of_a_test_hold
  and tests/testing/a_test_run_writes_its_claim_only_when_a_test_starts_or_ends on Windows.

### A test jumps over its sleeps

With `--test` the call answers `jumps_over_sleeps`. `Program.sleep` and `Clock` of the library ask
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

### A test run tells its cache

A test that compiles programs of its own should use the cache its run was given, so that nothing is read twice (D5691). `spite --test --cache-path=<folder>` tells the
test program that folder in the process variable `SPITE_TEST_CACHE`, and nothing when no folder was named. The tests of this repository read it in `tests/compiled.spite`, and
without it they keep the programs they build in one folder of their own.

- **Checked by**: tests/testing/a_test_run_tells_its_cache.

### Checks for whoever works on the compiler

A check that only reports, and that no program's author needs, is asked for with one process variable,
`SPITE_COMPILER_CHECKS`, a list of words separated by commas. `CommandLine.AskedChecks` reads it from the process, not from the
settings, so a program setting of the same name never turns a check on. No flag, `Environment` attribute or `.env` line
reaches it. `command_line/asked_checks.spite` holds the words there are:

| Word | What it does |
|---|---|
| `body_reads` | [checks every body's record of what it read](high_representation.md#checking-the-records) |
| `drop_a_read` | with `body_reads`: the first body built again that reads its retyped parameters gets none while its record says what it read the first time, so the check must name it |
| `reflection_fills` | [makes every reflection fill anew and compares it](architecture.md#checking-the-fills) |
| `first_fills` | with `reflection_fills`: compares the first fill of each class, so the check must name those made again |
| `small_executables` | [an executable holds 100,000 bytes](architecture.md#an-executable-that-grows-too-large) instead of 2,000,000,000, so a test meets the error with a small program |
| `made_entries` | says how many [entries of the cache](cache.md#one-build-reads-what-others-wait-for) the build made, so a test sees that two builds didn't make the same ones |
| `split_gains` | [walks a value's blocks again for every loop depth and compares](architecture.md#checking-the-split-gains) |
| `numbered_data` | in a build that swaps code: [names each digest that holds the number of a piece of data](hot_reload.md#a-reload-writes-only-the-functions-whose-lowered-code-changed), which would change with every new text |
| `walks` | [counts how often a study asked its question](architecture.md#counting-the-walks) |
| `counted_work` | [puts counters into the executable](#the-work-a-program-does-is-counted), and it tells what each function did |
| `compile_work` | [tells at the end what the compile had to do](#what-a-compile-had-to-do) |
| `pass_order` | [prints the passes in the order they get](architecture.md#how-a-pass-gets-its-place), one line for each run |
| `program_growth` | [counts the functions and their size after each pass](architecture.md#counting-what-each-pass-adds) |
| `another_turn` | [gives every pass one more turn at the end of its stage](architecture.md#another-turn-for-every-pass) and tells what it still changes; the turns stay in the executable |
| `own_heap` | a Windows build without hot reload takes its blocks from [the compiler's own heap](architecture.md#the-compilers-own-heap), as a Linux build always does, so that heap can be tried on Windows |
| `listings` | [counts how often the functions of a known class were listed whole](optimizations.md#a-function-looked-up-by-name-is-not-listed-with-the-others) while the program was built |
| `printed_classes` | lets a program name what only the library may name, so the classes that `--inspect=classes` prints can be built again |
| `searches` | [counts how often a class's functions were listed, and the steps of the search for what a making reaches](architecture.md#counting-the-searches) |
| `waits_readings` | [counts how often the study of the frames reads a body](architecture.md#counting-the-readings-of-the-waits-question) |
| `first_callers` | [replays the first caller of every copy from the call lists and compares it](high_representation.md#checking-the-first-callers) |

A check changes no output, fix or executable, but for three: `counted_work` puts counters into the executable, because counting is what it's for, `another_turn` leaves its turns in it, so that a turn that breaks the program shows, and `own_heap` changes
a Windows executable. A check writes only its own lines to the error stream. `drop_a_read` changes only what the check compares, and `small_executables` only refuses. A word that isn't a check is an error that names
the checks there are, so a typing mistake never looks like a clean check. A compile server ignores the variable, and a compile that asks for a check
neither starts nor asks a server or a kept build. That way a check runs in the process that asked for it, or the
compile fails.

Older test hooks have process variables of their own and could move here: `SPITE_WATCHES_THE_COUNTS`
(`command_line.spite`), `SPITE_EDIT_BEFORE_WRITING`, `SPITE_BREAK_THE_WORDS`, `SPITE_REPORT_THE_WORDS`, `SPITE_WRITE_INSTEAD_OF_A_FIX`, `SPITE_DROP_WHILE_READING` (`fixes/fixes.spite`),
`SPITE_FIX_RESTARTS`, `SPITE_RESTART_REQUEST` (`fixes/restarts.spite`), `SPITE_ONLY_BUILDS` (`../spite/environment.spite`), `SPITE_TESTS_IN_A_PART` (`testing/split.spite`) and `SPITE_MOVE_BEFORE_READING`
(`symbols/files_on_disk.spite`).

### The work a program does is counted

A clock can't show that a program got 2 % slower, because the same run takes a different time each time. With the word `counted_work`
the executable counts what it does and writes one line for each function that ran to its error stream:

    spite: counted 12 blocks, 90 instructions, 3 calls, 0 allocations, 0 counts, 0 locks in _list_total

| Number | What adds one to it |
|---|---|
| blocks | a block of low code that was entered |
| instructions | an instruction of low code, except a fixed number: that is a part of the instruction that reads it. A loop over several numbers at once adds its body for every round |
| calls | a call of a function, a stored function or a function of the system |
| allocations | memory asked for, or a piece made larger |
| counts | a reference count that went up or down |
| locks | an instruction that reads and writes memory with the other threads shut out |

`low_intermediary_representation/work_counting.spite` puts the counters in after the last pass over the low code, so it counts the
code that would have been written without them, and no pass sees them. What a block adds is known before the program runs, so a block adds it once, at its start.
Each block adds to the row of the function it ended up in: a function that was copied into its caller is counted there.

The search for the function that frees an object of an unknown class takes as many steps as the program has classes to ask about, and each system's library has its own.
So each search counts as one block and one instruction.

Counting begins right before the program's entry is called and ends right after it returned. What the system hands a program (its environment, its folder, its streams) is
read before that, so the same program gives the same numbers on every run and on every machine with the same system and processor. Three things would change them, and a
program that is counted does without them: several threads, a dictionary whose keys are ordered by an address, and input.

The registers the last stage picks and the machine code it writes aren't counted. `tests/counting/` holds [the programs whose numbers are kept](../../tests/README.md#the-counted-programs).

### What a compile had to do

A test never asks how long the compiler takes (D5674): it asks what the compiler did. With `SPITE_COMPILER_CHECKS=compile_work` each compile writes
these lines when it ends, so a compile that starts again writes them twice:

| Line | What was counted |
|---|---|
| `work: functions built 412` | functions whose body was built, also the ones with a mistake |
| `work: bodies read 1630` | bodies read for [who waits and who calls the system](proofs.md#whether-a-function-waits) |
| `work: sides read 501` | sides of conditions asked [whether they run a call](proofs.md#a-chain-is-asked-about-each-side-once) |
| `work: ranges asked 20511` | registers asked [for their bounds](proofs.md#a-round-looks-only-where-something-was-learned) |
| `work: blocks walked 14` | blocks walked back through [to an earlier test](proofs.md#a-test-a-dominating-test-already-made-is-answered) |
| `work: stretches compared 73020` | values asked for their register, and steps taken to see [whether two of them meet there](optimizations.md#a-stretch-is-looked-up-not-walked-to) |
| `work: ways out looked up 824` | functions asked whether [a loop may leave or end through them](proofs.md#a-loop-that-can-never-end-is-an-error) |
| `work: the compile ended` | one line for each compile |

The numbers are the same each time for the same program, flags and compiler, when its cache starts empty. A test compares the numbers of a program with those
of one twice as large. It never asks for an exact number, which changes with the library. `command_line/work_counts.spite` adds them up. Each function is
counted where it is studied, in its own study, and only the sum goes to that singleton, so functions are still worked on at the same time.

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| the order of everything | `compiler.spite` |
| the settings | `../spite/environment.spite`, `command_line/settings.spite`, `command_line/setting_kinds.spite`, `command_line/command_line.spite` |
| what a wrong flag is told | `validators/command_line/` |
| what a build does | `../spite/environment.spite` |
| the list of proofs | `pass_lists/proof_list.spite` |
| the passes | `high_optimization_passes/`, `low_optimization_passes/`, placed by `passes_in_order.spite` |

---

Next: [reading the program](reading.md), from a folder of files to a tree per class.
