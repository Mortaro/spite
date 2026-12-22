# The specification of Spite

This folder holds the programs the [compiler](../compiler/documentation/README.md) is tested on, and those programs are
the specification of Spite: a rule is stated by the program that fails when it breaks, not by prose.

## Where a rule lives

- **A behaviour** (what a program prints, answers or halts with) is a `tests/<name>` program.
- **A refusal** (a program the compiler must reject) is a `conformance/<name>` program, with the exact words of
  its error in `expected_errors.txt`. One fault per program, so its words are the rule's; a program about how several
  mistakes are listed together (`several_syntax_mistakes_are_listed_together`) holds several on purpose.
- **How to write Spite**, the rules and limits a person needs and what an error means, is taught by
  [spite_documentation](https://github.com/mortaro/spite/blob/master/README.md), one page per
  part of the language; its titled code blocks run as tests too.
- **What an agent needs to write Spite** is in the documentation's
  [skill](https://github.com/mortaro/spite/blob/master/skills/spite/SKILL.md) (`SKILL.md`,
  `reference.md`).
- **Why** a rule is what it is, is its row in
  [DECISIONS.md](https://github.com/mortaro/spite/blob/master/decisions/DECISIONS.md).

A change to a rule changes its program here and its docs page, the skill included, in the same push. Where a page
and a program disagree, the program decides and the page is the bug. There is no Markdown specification here any
more: it was retired once every rule it stated had its program or its docs page (mortaro/spite#24).

## The shape

Two flat folders. Each subfolder is one test with everything it needs, and it runs on its own in a moment, so a
change is checked by the tests it touches and not by one long run of everything.

    tests/<name>/<name>.spite                 a program that must compile and run
    tests/<name>/expected_exit_code.txt       the exit code it must leave
    tests/<name>/expected_output.txt          what it must print, both streams together (optional)
    tests/<name>/input.txt                    what it reads from the console (optional)
    tests/<name>/flags.txt                    the compiler's flags after the folder (optional)
    tests/<name>/arguments.txt                what the program is run with (optional)
    tests/<name>/runs_on.txt                  the system it runs on, when not every system (optional, `linux` or `windows`)
    tests/<name>/expected_output_on_linux.txt what it prints on Linux, where that differs (optional)
    tests/<name>/same_bytes_in_another_folder.txt   built again in a deeper folder, and its .exe, .crashes and
                                              .functions must be the same bytes (optional, empty)
    tests/<name>/measures_the_build.txt       why the program answers differently in a development build, and in
                                              which lines (optional, read by `--both` only)
    tests/<name>/runs_in_one_build.txt        why there is nothing to compare between two builds (optional, read by
                                              `--both` only)
    conformance/<name>/<name>.spite           a program that must fail to compile
    conformance/<name>/expected_errors.txt    the errors it must fail with, word for word

A test shares no file with another, so it can be read, changed or moved without touching the rest. A
conformance program ported from the old repository keeps the old error text exactly: the new compiler must
write the same words, and a conformance test that fails is a part of the port still to do.

### A program beside its `spite` folder

A test that reopens the standard library holds its program one level down, with the `spite` folder it loads beside
it, as every program does ([packages.md](../documentation/packages.md#the-spite-folder-beside-the-program)):

    tests/<name>/<name>/<name>.spite          the program, whose entry loads "../spite"
    tests/<name>/spite/environment.spite      its reopenings of the library
    tests/<name>/expected_output.txt          the expected files stay in the test's folder

The runner compiles `tests/<name>/<name>/` whenever it holds `<name>.spite`, and `tests/<name>/` otherwise; the copy
holds the whole test folder, so the `spite` folder stays the test's own and is never shared between tests.

### A program for another system is built and not run

A test whose `runs_on.txt` names another system than the one the runner was built for (`linux`, with
`--target-operating-system=linux` in its `flags.txt`) is built like any test, and passes when its executable is
there; it is not run, since this machine cannot run it. The suite on Linux runs it.
A test whose `runs_on.txt` says `windows` runs on Windows as any test and is counted as refused by the suite on Linux
(`runner.exe --linux` and `runner/suite_on_linux.sh`), without being built: a test whose subject is Windows itself
(its libraries, the `Windows` namespace, `cmd.exe` or PowerShell). A test of the same subject on Linux is its twin, the
same name with `_on_linux` (or `linux_namespace` for `windows_namespace`), with `runs_on.txt` saying `linux`.

### Every run starts fresh

The runner removes a test's copy, `.copies/<name>`, and copies the test's own files into it again before it compiles
it, so a run never finds what the run before left there (a source the compiler already fixed, a build it kept). A copy
something still holds is asked for again for ten seconds, after its compile server was told to stop, since a server
outlives the program it served, and so does the server of a program that the test itself started inside its copy. A test
that writes files writes them inside that copy, under `Build().program`, never beside it: the runner removes any
folder in `.copies` that is no test's before it starts, and fails when a run leaves one: a `LEFT BEHIND` line names the
folder, and it is counted apart, so the tests that passed and failed add up to the tests that ran. A test that uses this folder's
`.spite/` names its files there after itself, since the tests run beside each other, and removes them first.

### Output that is no text

A program may print bytes that are no text, such as a message of a system in another language. The runner shows each
such byte as a question mark and says so under the output. The test fails by its name when that is not what was
expected, and the run goes on.

### A test on Windows listens only on loopback

A test that runs on Windows never listens on an address other than loopback (`listen_locally`, `127.0.0.1` or `::1`):
Windows Defender Firewall asks once for every executable that does, and every worktree builds its tests at a new path,
so each suite would wait on a prompt no one is there to answer (mortaro/spite#1111). A test that needs every address, like
tests/a_linux_server_listens_on_both_ip_versions, runs on Linux only.

### The suite on Linux

`runner.exe --linux` (with `--tests=...` to choose, as always) builds each test of `tests/` for Linux instead of
running it: its `flags.txt` plus `--target-operating-system=linux`. A test whose build is refused for what a Linux
build lacks (the compiler's or the library's Linux refusals: files, sockets, processes, foreign
libraries, hot reload, the REPL ...) is Windows' only and is counted apart, so no file marks which tests run on
Linux: the refusals decide. Any other failed build fails. A built test is copied, with its expected files, into
`.linux_suite/tests/<name>`.

`SPITE_LINUX_HOST=<host> bash runner/linux_suite.sh [--tests=...]` does that, copies `.linux_suite` to the Linux
machine `ssh <host>` reaches (into `~/spite/linux_suite`, or `SPITE_LINUX_FOLDER`, made fresh), makes each built
program executable there (a copy made on Windows carries no mode), and runs `sh run_on_linux.sh .` there: each test's exit code and both streams are compared with its expected files as the
runner does (trimmed, `...` for any text). Linux keeps an exit code's last 8 bits, so `expected_exit_code.txt` is
compared by them there (1000 is 232), `arguments.txt` is split by the shell's quoting, and a test whose output
names the system it was built on keeps what Linux prints in `expected_output_on_linux.txt`. A line `allocations: A frees: F`
with A equal to F asks only that nothing is left over there, since each system's library makes objects of its own
(Windows' console holds a `kernel32.dll` library). It exits 1 when a build or a run fails. The tests run in
`.linux_suite`, which holds a `.spite` folder as `spite_spec` does, so a test's `.spite/...` files land there.

On the Linux machine alone, with the repositories side by side there and a compiler built for Linux,
`sh runner/suite_on_linux.sh <compiler> [tests/<name> ...]` from `spite_spec` does both halves: it builds each test as
`runner.exe --linux` does (a fresh copy in `.copies/<name>`, `SPITE_JOBS` at a time, default 4, a Linux refusal
counted apart), copies each build back into `tests/<name>/.spite/build` as the Windows runner does, and runs them with
`run_on_linux.sh` from `spite_spec` itself, the copies kept until the run ends. So a test runs as it does on Windows:
in `spite_spec`, with the repositories beside it, and with its compile's files at `Build.program`. No Windows machine
is needed, so a train can prove the Linux suite on the Linux machine while Windows proves the rest. `spite_spec`
must be a repository there, with its history: the `merged_versions` and `pinned_*` tests load
`"../..@<commit>/..."`, which reads the repository at that commit (a plain copy of the files makes them fail), and
`pinned_commit_root` loads `mortaros_spite` at a commit, so that one must be a repository beside it too.

### Which build a test is

A build without `--release` is the development build (mortaro/spite#729, D4700), so the runner builds every test
with its `flags.txt` plus `--release`, the optimised build a program ships as, unless those flags ask for a development
build themselves: `--development`, `--hot-reload`, `--repl` or `--repl-port` (`--hot-reload=false` included, which keeps
an inspectable build that swaps nothing). A development run says on its error output which port it listens on
(`spite: repl listening on 127.0.0.1:41000 ...`); the runner leaves that line out of what it compares, since the port
is whichever was free, and so the line a typed line says when it waits for a compile server that is still reading the
program (`spite: the compile server is still reading the program, ...`), since whether a line arrives first is a matter
of timing. A test that runs the compiler itself gives `--release` too where it means the optimised build.

### An output that changes from run to run

`...` in `expected_output.txt` or `expected_errors.txt` stands for any text on its line. The line
`allocations: A frees: A`, written with the letter, is any `--debug-memory` line whose two numbers are the same: for a
program whose loops run in bands, which makes a few objects per band and so more of them on a machine with more
processors. Any other number a machine's processors change is left out of what the program prints.

### A test that compiles a program

A test that runs the compiler itself takes it from the `SPITE_COMPILER` environment variable, which the runner sets to
the compiler under test for every test it runs, as `suite_on_linux.sh` does on Linux:

    var compiler = program.environment("SPITE_COMPILER")
    crash compiler
    var checking = Process(compiler, ["--validate-unreached"])

No test writes where a compiler sits, nor a command of one system's shell: folders and files are made, copied and
removed with `Directory` and `File`, and a built program is run by the path its build wrote, so the test runs on Windows
and on Linux alike.

### A rule is checked in every function

A build refuses and fixes only what the program reaches; `--validate-unreached` checks every file and every function,
called or not (D4540, D5053). A `conformance/` test or a program of the documentation shows a rule, which holds in a
function nothing calls too, and it is built, so the runner compiles it with `--validate-unreached` beside `--build`
(`every_function_checked`): the build checks every function and still builds. A `tests/` program is compiled without
it, as a program is.

### The same answers in both builds

A development build may be slower or faster than a release build, never answer differently (D4530,
[development_builds.md](https://github.com/mortaro/spite/blob/master/compiler/documentation/development_builds.md)).
`runner.exe --both` checks it: each test of `tests/` is built twice in a fresh copy, once as the release build and once
with `--hot-reload`, and both executables are run as the runner runs any test. The test's own `flags.txt` is kept but for
the flags that say which build it is (`--release`, `--development`, `--hot-reload`), so a test of a development build is
compared too; a `--repl` test's release side is `--hot-reload=false`. A test built for another system (`runs_on.txt`) must
compile both ways, its development side without the reload. A test with no
`arguments.txt` that compiles is then started a third time as a `--hot-reload` run (no `--build`), in a copy of its own
(`.copies_started/<name>`), whose executable
compiles each function at its first call through its compile server (mortaro/spite#866), and what that run prints
is compared too (what the compiler prints left out: its `fixed:`, `note:`, `formatted`, progress and listening lines). A
started program runs in its own folder, not in this one, so when it answers differently the release build is built and
run once more from its copy, and that answer is the one compared. It fails when the exit codes or what they print differ, or when only one of them compiles; the
expected output is read only for its `...` ([below](#what-a-test-may-answer-differently)). Each
`conformance/` program is compiled both ways and must be refused with the same words. With no `--tests`, it runs the
list in `runner/same_in_both_builds.txt`: programs that print reflection, `Class.instances`, walks over attributes and
classes, singletons and the order they are made in, crash reports, and refusals, which every build tells before a
program starts, the judging proofs' included (D4671).

### What a test may answer differently

`--both` compares every line but for three things:

- `allocations: 12 frees: 12`: how many there are is the build's business, so only whether both numbers are the same is
  compared.
- A line that `expected_output.txt` writes with `...`: any text is accepted there, in both builds.
- What `measures_the_build.txt` declares, for a program that asks about its own build: whether a class was left out, how
  long a list took, how many objects live. Its first line says why. Each line after it is a line of the output that
  measures, with `...` for any text, and every such line is left out of the comparison:

      a development build keeps every function
      the shout is compiled ...

  Everything else the program prints is still compared, so write each line as narrow as it can be. With the reason
  alone, only the exit codes are compared: use that only where no line can be named.

A program that answers differently for any other reason has found a bug in the compiler, never a test to declare.

### A test about one build

A program that waits for its own reload, or that prints which build it is, has no second build to compare with. Its
`runs_in_one_build.txt` says why, and `--both` passes over it and prints how many it passed over. A program that only
runs with `--hot-reload` in its `flags.txt` is still compared, since a release build must answer the same.

### A fixed program is compiled again

A test whose compile prints a `fixed:` line is compiled again in its copy, which now holds the rewritten source. The
second compile must fix nothing more and refuse nothing the first did not (the same words, at any line), so a fix
never writes code the same compiler refuses (mortaro/spite#666).

### A refusal lists the same errors in any order

A compile prints each error as soon as it is found, so the order may follow what finishes first (D5233): a
`conformance/` test passes when its compile prints the lines of `expected_errors.txt` in any order. The closing count
(`3 errors`) is compared only when `expected_errors.txt` holds one, and a `void: <places>` line leaves out the lines
at those places and itself, since what counts is the errors left.
A file that lists only `fixed:`, `formatted` and `note:` lines belongs to a program that builds, and it lists every one
of them, so a new note is a difference too.

## The format

A program has the standard library with no `load` line. The repositories sit side by side under one folder, as
`gh repo clone` names them (`spite_compiler`, `spite_standard_library`, `spite_spec`), and the runner gives the
compiler `--standard-library-path=../spite_standard_library` (from this folder), so the library tested is the clone
beside this one; a test whose `flags.txt` names `--standard-library-path` keeps its own.

## Running them

The runner is a Spite program, `runner/runner.spite`, built by the compiler it runs the tests with: install the compiler as
[getting_started.md](https://github.com/mortaro/spite/blob/master/documentation/getting_started.md#install-the-compiler)
says, in `../spite_compiler/.spite/` (`bash scripts/bootstrap.sh` there then rebuilds it from source). Run from this folder:

    (cd runner && ../../spite_compiler/.spite/spite.exe --build)
    runner/.spite/build/runner.exe
    runner/.spite/build/runner.exe --tests=tests/sum,conformance/duplicate_function

With no `--tests` it runs every test; `--tests` names the ones to run, separated by commas. A name ending in `*`
runs every folder that starts with it (`--tests=tests/float*`), and `--failed` runs again only the tests that failed in the last run, so the
loop while fixing something is the tests it touches, not the whole corpus. It compiles each one with the new compiler,
`../spite_compiler/.spite/spite.exe`, run inside a copy of its folder made fresh every run (`.copies/<name>`, so a test may change
files in it), prints `FAILED <folder>: <why>` for each that fails, then how many passed
and failed, and leaves 1 when any failed.

The tests run in parallel, as many at once as the machine has processors; `--jobs=4` sets how many. Each has
300 seconds to compile and run, and `--time-limit=60` sets them: a test still running then is stopped, with
every process it started, and fails with `stopped after 300 seconds, the program did not finish`, so a hang
fails one test and never stops the run. Each test runs in a process of its own, the runner itself started with
`--one-test=<folder>`, which is also how to run one test with nothing else around it.
A runner keeps what its tests print in a folder of its own, `.spite/runner/<process id>`, removed when it finishes (a
process a test left is stopped with it and may hold its file a moment longer, so the runner tries for ten seconds),
so two runners can share a checkout as long as they do not run the same test at once (a test's copy and its
`.spite/build` are shared).

### A suite runs what may fail first

A run of every test (no `--tests`, `--failed` or `--both` list) still runs them all, with the same summary and
counts, but starts with the tests most likely to fail: those that failed in the last whole run (kept in
`.suite_failed.txt`, or `.suite_failed_for_linux.txt` for `--linux`, beside `.suite_cache` and ignored by git), then
the `tests/` and `conformance/` folders this checkout changes against `master` (`git diff --name-only master` and the
files git does not track yet), then the rest. Each failure is printed as soon as its test ends, so a broken landing
shows within minutes. `runner/suite_on_linux.sh` builds in the same order, keeps its own `.suite_failed_on_linux.txt`,
and prints each failed build as it happens.

### One cache for every test

Every copy is a fresh folder, so a build would find its own `.spite/cache` empty
([compiler.md](https://github.com/mortaro/spite/blob/master/documentation/compiler.md#the-content-cache)). The
runner, and `runner/suite_on_linux.sh`, hand every test build `--cache-path=.suite_cache` instead, a folder in this one
that is kept between runs, so the standard library and every file the tests share are read once for all of them. A
build with the cache makes the same executable as one without it, so no answer changes (D4530). A test that compiles a
program itself gets the same folder through `CACHE_PATH` (`runner/run_on_linux.sh` too), so that program's cache is
neither started empty nor written deep inside the test's folder, past the Windows path limit. The tests that check
the cache itself (`the_cache_folder_is_a_setting`, `a_broken_cache_entry_is_read_again`,
`a_formatted_file_is_cached_as_written`, `a_markup_file_is_lowered_again_when_an_answer_changes`) and a test whose
flags name `--cache-path` keep their own. Deleting `.suite_cache` only makes the next run slower;
`git clean -fdX -e '!.suite_cache/'` clears what a run leaves and keeps it.

One program by hand (the compiler builds it and runs it, or only builds it with `--build`):

    cd tests/exit_code
    ../../../spite_compiler/.spite/spite.exe
    ../../../spite_compiler/.spite/spite.exe --build
    .spite/build/exit_code.exe

## The documentation's programs

The runner also builds the titled programs of the [documentation](../README.md)
(`--documentation=<folder>` names another). A run with no `--tests` runs them with the rest,
`--documentation=<folder>` alone runs only them, and each is `docs/<name>` in `--tests`, `--failed` and the failures. The
rules are the documentation's:

- A fenced `gdscript` or `spite` block with `title=<name>/<file>` is a file of the program `<name>`; the block marked
  `entry` is its entry file, and the blocks that follow it with the same name are more of its files. An untitled
  block is a fragment and is skipped.
- A block titled `spite/<file>` is a file of the `spite` folder beside the next program on the page, which loads it
  with `load "../spite"`; that program is written out one level down (`.spite/docs/<name>/<name>/`, with
  `.spite/docs/<name>/spite/` beside it), so each program's `spite` folder is its own.
- Its `entry` block may say `error` (it must be refused), `build=key:value,...` (the flags `--key=value` it is
  compiled with) and `vars=key:value,...` (the settings `KEY=value` it is compiled and run with).
- An `output` or `diagnostic` block right below the program's last file, with nothing but blank lines between, is
  what it prints when run, or what the compiler prints for it: every line of a `diagnostic` must be among what the
  compiler prints, spaces aside.

Each program is written out into `.spite/docs/<name>/` of this repository, so `../../..` from it is this
repository, and built there with `--build` and this folder's standard library. One marked `error` must fail;
any other must build, and one with an `output` is run in its folder and must print it exactly, apart from spaces at
the ends of lines. Two programs with one name both fail, since each needs a folder of its own.
