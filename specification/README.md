# The specification of Spite

These are the programs that say what Spite is. Each one shows a rule, and the [compiler](../compiler/documentation/README.md)
is right when all of them come out as written here. When a page of the [documentation](../README.md) and a program disagree,
the program decides and the page is the bug.

There are two kinds, each a folder with everything it needs.

A program that must run, with what it must answer:

    tests/sum/sum.spite
    tests/sum/expected_exit_code.txt          10

```gdscript
func Sum(): Integer {
    var total = 0
    var index = 1
    while index < 5 {
        total = total + index
        index = index + 1
    }
    return total
}
```

And a program the compiler must refuse, with the exact words of the error:

    conformance/duplicate_function/duplicate_function.spite
    conformance/duplicate_function/expected_errors.txt

## Running them

The runner is a Spite program too, so it is built by the compiler it tests. That compiler is `compiler/.spite/spite.exe`
([how to build it](../compiler/documentation/README.md#build-it)). From this folder:

    (cd runner && ../../compiler/.spite/spite.exe --build)
    runner/.spite/build/runner.exe --tests=tests/sum,conformance/duplicate_function
    runner/.spite/build/runner.exe

The first run takes the two tests named. The second takes them all, the programs in the documentation included. It prints
`FAILED <folder>: <why>` for each that fails, then how many passed, and leaves 1 when any failed.

| Setting | What it does |
|---|---|
| `--tests=tests/float*,conformance/enum*` | runs these. A name ending in `*` takes every folder that starts with it |
| `--failed` | runs again what failed the last time |
| `--jobs=4` | runs four at once. Without it, one for each processor |
| `--time-limit=60` | gives each test 60 seconds to compile and run instead of 300. A test that takes longer is stopped and fails |
| `--documentation=<folder>` | runs only the programs in the pages of that folder |
| `--linux` | builds for Linux ([below](#the-suite-on-linux)) |
| `--network` | also runs the tests that listen on the whole network ([below](#a-test-on-the-whole-network-says-so)) |
| `--both` | compares development and release builds ([below](#the-same-answers-in-both-builds)) |
| `--without-hot-reload` | compares release builds with development builds that can't reload ([below](#a-development-build-without-hot-reload)) |

You can also run one by hand, like any program:

    cd tests/sum
    ../../../compiler/.spite/spite.exe

## Adding one

Give a new rule its own program. A behaviour is a `tests/<name>`, a refusal is a `conformance/<name>`. The name says the
rule. Keep it small: one fault for each refused program, so that its words belong to that rule. Never let two tests share a
file. Then each can be read, changed and run without the others.

A change of the language changes its program here, its page in the documentation and the
[skill for agents](../skills/spite/SKILL.md) together.

These files may stand in a test's folder:

| File | What it holds |
|---|---|
| `<name>.spite` | the program. It has the folder's name |
| `expected_errors.txt` | the errors, word for word. Every `conformance/` test has it |
| `expected_exit_code.txt` | the exit code. Every `tests/` program has it |
| `expected_output.txt` | what the program prints, errors included. `...` stands for any text. Without this file the program may print nothing |
| `input.txt` | what it reads from the console |
| `arguments.txt` | what it is started with |
| `flags.txt` | flags for the compiler |
| `runs_on.txt` | `windows` or `linux`, for a test of one system only |
| `known_fault.txt` | [the open issue that breaks it](#a-test-of-a-known-fault) |
| `listens_on_the_network.txt` | [why it must listen on every address](#a-test-on-the-whole-network-says-so) |
| `runs_alone.txt` | empty. [It runs after all others, one at a time](#a-test-that-compares-times-runs-alone) |
| `expected_output_on_linux.txt` | what it prints on Linux, where that differs |
| `same_bytes_in_another_folder.txt` | empty. It asks that a build in another folder gives the same bytes |
| `measures_the_build.txt` | [what a development build may answer differently](#what-a-test-may-answer-differently), and why |
| `runs_in_one_build.txt` | [why only one build can run it](#a-test-about-one-build) |

### A test of a known fault

A test may show a bug that isn't repaired yet. Its `known_fault.txt` names the issue, such as `mortaro/spite#1614`, or
`mortaro/spite#1655 on linux` when only one system has the bug. The runner still runs the test and counts it
apart: `known fault: tests/...`. It isn't a failure, so every `FAILED` in a run is something new.

Once the bug is repaired, the test passes, and that is reported as a failure until `known_fault.txt` is deleted. On Linux, a test for Windows only is
`skipped`, which is no failure either.

### Every run starts fresh

Each test is compiled in a fresh copy of its folder, `.copies/<name>`, so nothing of the run before is there. It may write files in that copy, which is
`Build().program` for it, and nowhere else. What it leaves outside is listed as `LEFT BEHIND` and fails the run. A test that has to use this folder's
`.spite/` names its files after itself and removes them first. `tests/two_tests_share_no_folder` reads every test and names the places two of them write.

### A refusal lists the same errors in any order

The compiler prints an error as soon as it finds it, so the order may change. A refused program passes when it gives the errors of `expected_errors.txt`, in
whatever order. An error that a later `void:` line takes back doesn't count. For a program that builds, the file lists every `fixed:`, `formatted` and
`note:` line, so a new note is a difference as well. The runner then compiles such a program once more, as the fixes left it. That compile may tell its notes again,
but it must change nothing and find no error.

### An output that changes from run to run

`...` stands for any text on its line. `allocations: A frees: A`, with the letter, stands for any two equal numbers. A program whose loops run on several
threads needs that, since it makes more objects on a machine with more processors.

### Output that is no text

If a program prints bytes that aren't UTF-8, the runner shows each as a question mark and says so. It reads the bytes itself and never by the console's code page, so a run says the same on every computer. The test then fails like any other whose output is wrong.

A file of the test that isn't UTF-8 is read the same way, and `git` or a compiler that prints such bytes too.

### Every failed test is named

Each test that fails has one line that starts with `FAILED` and its name, and the last line counts exactly those. That holds when a test can't be judged at
all: a program that the system can't start, a run that stops halfway, a run that ends without a word. So `grep '^FAILED'` over a run gives you everything
that went wrong. A line in a program's own output that starts with `FAILED` is moved to the right.

On Linux the lines start with `FAIL`, and a build that leaves no program is one of them.

### A program beside its `spite` folder

A test that [reopens the standard library](../documentation/packages.md#the-spite-folder-beside-the-program) has its program
one folder deeper, with its `spite` folder beside it:

    tests/<name>/<name>/<name>.spite          the program, which loads "../spite"
    tests/<name>/spite/environment.spite      what it changes in the library
    tests/<name>/expected_output.txt

### A test that compiles a program

A test that runs the compiler asks for it by the variable the runner sets:

    var compiler = program.environment("SPITE_COMPILER")
    crash compiler
    var checking = Process(compiler, ["--validate-unreached"])

It makes and removes files with `Directory` and `File`, never with a command of one system, so it runs on Windows and on
Linux alike.

### A test on the whole network says so

Listen on `127.0.0.1` or `::1`. When a new program listens on every address, Windows asks the person at the computer whether it may, and every run builds
new programs.

A test that is about `listen_everywhere` or `open_everywhere` says why in its `listens_on_the_network.txt`, like
`tests/a_linux_server_listens_on_both_ip_versions`. A program in the documentation has the word `network` beside `entry`. Without the mark such a test
fails. With it, the runner names the test as `NOT RUN` and counts it at the end, also when `--tests` asks for it or two builds are compared. `--network`
runs it. On Linux nobody is asked, so it runs there every time.

### A test's port is outside 47400 to 47799

The compiler listens there itself while a build waits for the program it started. A test that listens on one of these ports
fails now and then when another test is built at the same moment.

### A test about one system

A test of something only one system has, such as one of its libraries, says so in the program: the constructor calls a function whose first line is
`fallback build.target_operating_system == "windows"` (or `"linux"`). The C functions it needs are declared in a class of their own. On the other system
it is built and run like any other test, has to print nothing and end with 0, and is reported as `skipped: <test>: it is about windows only`.
Everything general runs on both systems, as one test with one expected output. Where such a test needs a library of its
own, `fixture.dll` and `fixture.so` are built from one `fixture.c`, and the program picks by `build.target_operating_system`.

### A program for another system is built and not run

On Windows, a test whose `runs_on.txt` says `linux` passes when its executable is built. The suite on Linux runs it. A test that
says `windows` is left out there. The runner names the other system to the compiler, so `flags.txt` doesn't have to, and a test that
reloads or uses the REPL is left out, since a build for another system can't. When something must be shown on both systems and can't be the same
program, there are two tests, one for each. A `conformance/` test is left out on the other system, since nothing of it is built.

## How a test is built

### Which build a test is

A test is built with `--release`, as a program is shipped. A test of the development build asks for it in its `flags.txt` with
`--development`, `--hot-reload`, `--repl` or `--repl-port`. The line such a program prints about the port it listens on is
not compared, also when it stands behind a prompt.

### A test that names its executable

`spite --test` calls its executable `<name>_test`. A test of it writes `--executable-path=.spite/build/<name>` into its `flags.txt`, so that
the runner finds it. On Windows the runner adds the ending `.exe`.

### A rule is checked in every function

A build refuses only what the program reaches, and `--validate-unreached` looks at every function, called or not. A refused program and
a program in the documentation show a rule, and the rule holds in a function nobody calls as well. So the runner builds them with
`--validate-unreached` beside `--build`. The programs in `tests/` are built without it, as yours are.

### A fixed program is compiled again

When the compiler corrects a test's source (`fixed:`), the runner compiles the corrected copy once more. That second compile
must correct nothing and refuse nothing new, so a fix never writes code that the compiler then refuses.

### Every block is a program or says what it is

A Spite block of a page with a `title=` is compiled. A block without one says after its language what it is: `piece` (not
a whole program) or `error` (it shows something wrong). Neither shows on GitHub. A `piece` is checked, not run: its
statements are put in a constructor, and a `fixed:` line or any error fails it, except the few that say only that the rest
of the program is missing (`runner/pieces.spite` lists them), so a piece does not prove that the names it uses exist. The blocks that still say nothing are
counted, and `runner/untitled_blocks.txt` holds their number: a run that reads the pages fails when there are more, and
when there are fewer it says to write the lower number there, so the number only goes down.

### The healed form is written back

`runner.exe --heal=true --tests=...` writes the form the compiler healed a program to back into its source, so the
specification and the code blocks of the pages follow the language (D5621). By itself it writes only the same program
spelled differently: a renamed getter and its calls, call parentheses, `var` become `uses`, `== null` and `!= null`,
spacing and blank lines. `runner/spelling.spite` is the one place that says so: it compares the two sources with exactly
those differences taken out. A repair that removes, adds, replaces or moves a statement, a condition, a loop or a branch
is not written, since a test or a page often has that form on purpose: the program is listed for a person with the file,
the line, both forms and the compiler's `fixed:` lines, and none of its files is touched.

For a test in `tests/` that passes, the `.spite` files of its copy are written over its own; for a titled block of a page,
the block's lines are replaced, and everything around them, the title line and the line endings stay as they were. Never
written: a program in `conformance/`, a block of a program marked `error`, a test or a page program whose expected output
has a `fixed:` line (it tests a fix), and a program whose healed source does not compile again without one. What was
written, and what could not be, is listed at the end; a program in which the compiler made or moved a file is listed and
left alone. A second run writes nothing more. Try it on a copy of a few programs first (`--documentation=<folder>` for
pages), and read `git diff` afterwards.

### A program that compiles is told no error

When the compiler makes a program and still prints an `error:` line, the test fails, whatever the program answers. Whoever
reads that line repairs something that is already right. This holds for every test, the documentation's programs, both builds of
`--both` and the ones built for Linux, and also for an error that a later `void:` line takes back.

### The same answers in both builds

[A development build answers like a release build](../compiler/documentation/development_builds.md#the-same-answers-as-a-release-build).
`runner.exe --both` checks that. It builds each test both ways, runs both and compares what they print and their exit codes.
Then it starts the test a third time as a hot-reload run, in which functions are compiled at their first call. A refused
program must be refused both ways with the same words. A test that is itself about the development build is compared with a release build too.

Without `--tests` it takes the programs listed in `runner/same_in_both_builds.txt`, chosen where the two could differ most:
reflection, singletons and the order they are made in, crash reports. A name in that list without a test of that name fails the run.

### A development build without hot reload

A build with `--development --hot-reload=false` runs some of a release's passes without the ones that follow them
([where the passes are chosen](../compiler/documentation/settings_and_plan.md)), so it can be wrong where a release build and a
hot-reload build are right. `runner.exe --without-hot-reload` compares it with a release build. Without `--tests` it takes the few
programs in `runner/same_without_hot_reload.txt`: loops that run in bands, attributes and list items stored inside their holder,
and attributes lent to a function.

### A program prints its lines in order

What a program prints is compared line by line, in the order it printed them: line 3 of `expected_output.txt` is the
third line. Only the errors of a compile may come in any order.

### What a test may answer differently

`--both` and `--without-hot-reload` compare every line, with three exceptions:

- How many allocations `--debug-memory` counts. That as many were freed is compared.
- A line that `expected_output.txt` writes with `...`.
- The lines named in `measures_the_build.txt`. That file is for a program that asks about its own build, such as whether a class was left out or how long a list
  took. Its first line says why, and each line after it is a line of the output, with `...` for any text:

      a development build keeps every function
      the shout is compiled ...

  With the first line alone, only the exit codes are compared.

A program that answers differently for another reason has found a bug in the compiler.

### A test about one build

A program that waits for its own reload, or prints which build it is, has nothing to compare. Its `runs_in_one_build.txt` says why, and `--both` leaves it out and
counts it.

### A test that compares times runs alone

A test that measures how long its own work takes, or compares two such times, has an empty `runs_alone.txt` in its
folder. The runner starts these after all other tests have ended, one at a time whatever `--jobs` says, so no other test
takes their processor. A failure of one of them counts when nothing else runs on the machine: a compiler building beside
the suite makes it say nothing. A test that takes about a gigabyte has the file too (`a_buffer_grows_past_one_gibibyte`,
and `a_compile_that_runs_out_of_memory_says_so_once`, which builds the whole compiler: a compile looks at its memory every
half second, and no smaller program is sure to be at its proofs just then). A test that is slow, or that only gives up
after a time limit, runs with the others. `runner/run_on_linux.sh` runs `SPITE_JOBS` tests at once (four when it is
not set) and these after them, one at a time; what it prints keeps the order of the tests, with a count every 50.

### One cache for every test

All builds share the cache `.suite_cache`, so the standard library is read once and not for every test. It is kept between
runs, and deleting it only makes the next run slower. The tests of the cache itself, and those that name a `--cache-path`,
have their own. A test that compiles a program finds the shared one in the variable `CACHE_PATH`.

To clean up what the runs left and keep the cache:

    git clean -fdX -e '!.suite_cache/'

### A suite runs what may fail first

A run of everything starts with what failed in the last one, goes on with the tests changed against `master`, and then does
the rest. A failure is printed at once, so you see a broken change within minutes. What failed is kept in
`.suite_failed.txt`.

## The suite on Linux

From Windows, with a Linux machine you reach through `ssh`:

    SPITE_LINUX_HOST=<host> bash runner/linux_suite.sh --tests=tests/sum

It builds the tests here for Linux, copies them over, runs them there and prints what came back. They go to
`~/spite/linux_suite`, or the folder named in `SPITE_LINUX_FOLDER`, which is emptied first.

On Linux itself, with a compiler built for Linux:

    sh runner/suite_on_linux.sh <compiler>
    sh runner/suite_on_linux.sh <compiler> tests/sum conformance/a_buffer_has_no_json_form

It builds and runs `SPITE_JOBS` tests at once, four when that is not set. A test named there is the only one it runs. The
`conformance/` programs go first, through `runner/conformance_on_linux.sh`, which compares what the compiler reports the way the
runner does. This folder must be part of a git clone, since some tests
load code from an older commit.

A program the compiler can't build for Linux, because it uses something only Windows has, is counted apart and doesn't
fail. Two things are compared differently there. An exit code is cut to its last 8 bits, as Linux does. And where a test
expects `allocations: 12 frees: 12`, any other two equal numbers will do, since the library makes different objects there.

### A test says what it expects

A program under `tests/` without `expected_exit_code.txt`, or one under `conformance/` without `expected_errors.txt`, fails, on Linux as
on Windows. A folder that holds only what an earlier run built is no test.

## The documentation's programs

Many code blocks in the documentation, the [library's pages](../standard_library/documentation/README.md) and the skills are
programs, and the runner builds and runs them so that no page shows code that
doesn't work. A block takes part when it has a title:

- `title=<program>/<file>` makes the block a file of that program. The one marked `entry` is where the program starts, and the
  blocks after it with the same program name are its other files. A block without a title is only shown.
- A block titled `spite/<file>` belongs to the `spite` folder beside the next program on the page.
- An `output` block right after the program's last file is what it prints. A `diagnostic` block there is what the compiler says.
- On the `entry` block, `error` means the program must be refused, `network` that it [listens on every address](#a-test-on-the-whole-network-says-so), `build=key:value` gives the compiler `--key=value`,
  and `vars=key:value` sets a variable for it.

Such a program is `docs/<program>` in `--tests` and in the failures. It is written to `.spite/docs/<program>/` and built
there. Two programs may not have the same name.
