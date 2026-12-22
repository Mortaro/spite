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
| `--both` | compares development and release builds ([below](#the-same-answers-in-both-builds)) |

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
| `expected_output.txt` | what the program prints, errors included. `...` stands for any text |
| `input.txt` | what it reads from the console |
| `arguments.txt` | what it is started with |
| `flags.txt` | flags for the compiler |
| `runs_on.txt` | `windows` or `linux`, for a test of one system only |
| `expected_output_on_linux.txt` | what it prints on Linux, where that differs |
| `same_bytes_in_another_folder.txt` | empty. It asks that a build in another folder gives the same bytes |

Each test is compiled in a fresh copy of its folder (`.copies/<name>`), so it may write files there.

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
    var checking = Process(compiler, ["--check"])

It makes and removes files with `Directory` and `File`, never with a command of one system, so it runs on Windows and on
Linux alike.

### A test on Windows listens only on loopback

Listen on `127.0.0.1` or `::1`. Windows asks the person at the computer for permission when a new program listens on every
address, and every run builds a new program. A test that needs every address runs on Linux only, like
`tests/a_linux_server_listens_on_both_ip_versions`.

### A program for another system is built and not run

On Windows, a test whose `runs_on.txt` says `linux` passes when its executable is built. The suite on Linux runs it. A test that
says `windows` is left out there. When something must be shown on both systems and can't be the same program, there are two
tests, one for each.

## How a test is built

### Which build a test is

A test is built with `--release`, as a program is shipped. A test of the development build asks for it in its `flags.txt` with
`--development`, `--hot-reload`, `--repl` or `--repl-port`. The line such a program prints about the port it listens on is
not compared.

### A rule is checked in every function

A build refuses only what the program reaches, and `--check` looks at every function, called or not. A refused program and
a program in the documentation show a rule, and the rule holds in a function nobody calls as well. So the runner sets
`SPITE_CHECKS_EVERY_FUNCTION=true` for them, and that build checks every function too. The programs in `tests/` are built
without it, as yours are.

### A fixed program is compiled again

When the compiler corrects a test's source (`fixed:`), the runner compiles the corrected copy once more. That second compile
must correct nothing and refuse nothing new, so a fix never writes code that the compiler then refuses.

### The same answers in both builds

[A development build answers like a release build](../compiler/documentation/development_builds.md#the-same-answers-as-a-release-build).
`runner.exe --both` checks that. It builds each test both ways, runs both and compares what they print and their exit codes.
Then it starts the test a third time as a hot-reload run, in which functions are compiled at their first call. A refused
program must be refused both ways with the same words.

Without `--tests` it takes the programs listed in `runner/same_in_both_builds.txt`, chosen where the two could differ most:
reflection, singletons and the order they are made in, crash reports.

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
    sh runner/suite_on_linux.sh <compiler> tests/sum

It builds and runs `SPITE_JOBS` tests at once, four when that is not set. This folder must be part of a git clone, since some tests
load code from an older commit.

A program the compiler can't build for Linux, because it uses something only Windows has, is counted apart and doesn't
fail. Two things are compared differently there. An exit code is cut to its last 8 bits, as Linux does. And where a test
expects `allocations: 12 frees: 12`, any other two equal numbers will do, since the library makes different objects there.

## The documentation's programs

Many code blocks in the documentation are programs, and the runner builds and runs them so that no page shows code that
doesn't work. A block takes part when it has a title:

- `title=<program>/<file>` makes the block a file of that program. The one marked `entry` is where the program starts, and the
  blocks after it with the same program name are its other files. A block without a title is only shown.
- A block titled `spite/<file>` belongs to the `spite` folder beside the next program on the page.
- An `output` block right after the program's last file is what it prints. A `diagnostic` block there is what the compiler says.
- On the `entry` block, `error` means the program must be refused, `build=key:value` gives the compiler `--key=value`,
  and `vars=key:value` sets a variable for it.

Such a program is `docs/<program>` in `--tests` and in the failures. It is written to `.spite/docs/<program>/` and built
there. Two programs may not have the same name.
