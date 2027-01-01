# The workbench

What somebody does by hand with the compiler is one program, `compiler/workbench/`: building the compiler with itself, comparing what two
compilers build, timing how a development build starts. It is written in Spite and does the same on Windows and on Linux.

## Run it

Build it once with the compiler you have, then name a task. Run it from anywhere inside the checkout it should work on.

```bash
cd compiler/workbench/workbench
../../.spite/spite.exe --release
.spite/build/workbench.exe --task=fixed_point
```

On Linux the executable is `.spite/build/workbench`. It leaves 0 when the task came out right and 1 when it didn't.

| Task | What it does |
|---|---|
| `fixed_point` | [builds the compiler with itself](#build-the-compiler-with-itself) until two rounds give the same bytes |
| `compare_builds` | [builds the compiler and the tests' programs with two compilers](#compare-what-two-compilers-build) and compares the bytes |
| `time_a_start` | [times a development start](#time-a-development-start) and tells how much memory it takes |
| `compare_starts` | [holds the first start of a big program to an older compiler](#hold-a-start-to-an-older-compiler) |
| `compare_speed` | [holds the speed of two compilers](#compare-the-speed-of-two-compilers), and of the programs they build, against each other |
| `time_the_naive_compiler` | [shows that a development build of the compiler stays quick](#time-the-naive-compiler) |
| `prove_a_landing` | [builds, checks and tests a commit](#prove-a-landing), a line for each step, and names what failed |
| `release` | tells what [a release](#release-the-compiler) would do. Only Mortaro lets it do that |

`build_a_share`, `note_the_memory` and `end_what_is_left` are tasks the program gives to copies of itself.

## The settings

A path is seen from the folder you are in.

| Setting | For | What it says |
|---|---|---|
| `--compiler=<path>` | `fixed_point`, `prove_a_landing`, `time_a_start`, `time_the_naive_compiler` | the compiler to use. Without it, the installed one, `compiler/.spite/spite.exe` |
| `--old-compiler=<path>`, `--new-compiler=<path>` | `compare_builds`, `compare_starts`, `compare_speed` | the two to compare |
| `--new-compiler=<path>` | `prove_a_landing` | the compiler to prove, already built: nothing is built for this system |
| `--tests=optimizing,proofs` | `prove_a_landing` | only the topics whose name begins with one of these |
| `--since=origin/master` | `prove_a_landing` | what the commit is compared with, to test first what changed |
| `--rounds=4` | `fixed_point`, `compare_starts`, `compare_speed` | how many rounds at most (4), how many starts of each compiler (2), or how many builds and runs of each (6) |
| `--tests=arithmetic,list_` | `compare_builds` | only the tests whose name begins with one of these |
| `--jobs=2` | `compare_builds` | how many programs are built at once |
| `--leave-out-the-compiler` | `compare_builds` | doesn't build the compiler itself, for a quick run |
| `--folder=<path>` | `time_a_start`, `compare_starts`, `compare_speed` | the program to start or to build. For `compare_starts` it is seen from the source folder |
| `--source=<path>` | `compare_starts` | the folder that is copied for every start |
| `--flags="--hot-reload"` | `time_a_start`, `compare_starts`, `compare_speed` | what the compiler is started with (`--hot-reload`). For `compare_speed`, what both programs are started with (nothing) |
| `--runs=2` | `time_a_start` | how many starts. The second is the warm one |
| `--touch=<file>`, `--edit=<file> --from=<text> --to=<text>` | `time_a_start` | [a change between two starts](#a-change-between-two-starts) |
| `--lines=<file>` | `time_a_start` | lines to type into the running program, one on each line of that file |
| `--time-limit=900`, `--closing=300` | `time_a_start`, `compare_starts` | how many seconds a start may take, and how many it may take to end |
| `--settle=10` | `time_a_start`, `compare_starts` | how many seconds it goes on once the program has answered, so the server's peak is seen (30 for `compare_starts`) |
| `--memory-limit=8000` | `time_a_start`, `compare_starts` | stops a start whose processes hold more MB than this together |
| `--slower=10` | `compare_starts`, `compare_speed` | how many percent slower the new compiler may be (10, or 3 for `compare_speed`) |
| `--second-round` | `compare_speed` | lets each compiler [build the compiler first](#the-second-round) |
| `--idle-wait=600` | `compare_speed` | how many seconds it [waits for an idle machine](#it-waits-for-an-idle-machine). With 0 it doesn't wait |
| `--naive-limit=50` | `time_the_naive_compiler` | how many seconds the test may take |
| `--version=0.0.1` | `release` | the version to release |
| `--really-release` | `release` | does it, instead of telling what it would do |

## Build the compiler with itself

    workbench --task=fixed_point

The installed compiler builds this checkout's source, and each compiler that comes out builds it again, until a round writes the same
bytes as the compiler that built it. That one is the fixed point. Each round tells how long it took and the most memory one of
its processes held. The rounds and what they said stay in `.spite/fixed_point/`, below `compiler/`.

### Each round has its own cache

Compilers built from the same source share [a cache](cache.md). A round that took what an earlier one had worked out would prove nothing, so
each reads and writes `.spite/fixed_point/cache_<round>`, which begins empty.

### A build that runs nothing

The workbench builds with compilers older than itself too. `Checkout.only_builds` gives each of them
[the variable](settings_and_plan.md#a-build-that-is-not-run) that keeps it from starting what it built, and `BUILD=true`, which the releases up to
2026-12-31 read instead.

### What is installed

The fixed point becomes the installed compiler, and the one before it is kept as `.spite/spite.exe.replaced<number>`. When round 1
already writes the installed compiler's own bytes, nothing is replaced.

With `--compiler=<path>` it begins with that compiler and installs nothing: the fixed point is `.spite/fixed_point/fixed.exe`.

A compiler stays under 200 MB. One that is larger is not installed, and the task fails with its size.

### A compiler without its names

One file is enough to begin with. `spite.functions` beside the compiler only tells a crash of the compiler
[which function it was in](../../documentation/failure.md#what-a-native-fault-reports). When it's missing, the workbench says so once and goes on. The
compiler it installs has its names beside it again.

The names stay in a file of their own because the compiler is built like every other program, and a program doesn't carry what only a
crash reads. For the compiler they are 3.8 MB.

## Compare what two compilers build

    workbench --task=compare_builds --old-compiler=<path> --new-compiler=<path>

For a change that must not change any program, such as one meant for development builds only. It builds the compiler and every program that
[a test starts](../../tests/README.md#a-test-that-runs-a-program) with both compilers and compares the executables and their `.functions` byte for byte. It names each that differs
and the first byte that does. A test that asks for `--validate-unreached` builds nothing and is left out. One that neither compiler
builds is counted apart.

### One place for both compilers

A build may hold the path of its program, and a build that reloads holds the path of its compiler. So both compilers are run from one
place, one after the other, and each program is built in the same folder, copied fresh for each of them. The folder lies in a copy of the repository, so the links in comments
lead somewhere.

### What the same bytes means

Two files are the same when they have the same length and every byte is equal. A place is counted from 1. A program that was built and has
no executable in its `.spite/build` counts as different, since nothing was compared.

### Several builds at once

The program starts itself once for each of `--jobs`, and each of these builds its share of the programs. Each holds a lock as long as it
runs, so the first one notices when all are done, and also when one ends too early.

## Time a development start

    workbench --task=time_a_start --folder=<the program's folder>

It starts the program the way you would, twice, and tells for each start how long it took until the program's first line, until the
program ran and until the compiler ended, and the most memory the compiler, the compile server and the program held. A program that
prints nothing is timed to its end, or, with `--lines`, until it listens. With `--validate-unreached` it is timed to the compiler's end.

Between the two starts the program is ended the way closing its window would, so its compile server gets to leave what the next start uses.

Run it on a copy of the program: the compiler may correct its files.

### A change between two starts

With `--touch=<file>` the file is written again with the same bytes before the second start. With `--edit`, the first `--from` in the file
becomes `--to`, so the second start comes after an edit. Before a third start it is changed back, and at the end the file is as it was. A
file is named from the program's folder.

### Which processes it looks at

A start is several processes: the compiler, its compile server and the program. They are [what the workbench has
started](#nothing-is-left-running), whatever else is open in the program's folder. A process with `--compile-server` is the server, one whose executable lies in the
folder's `.spite/build` is the program, and one that is the compiler you named is the compiler. Only these are ever stopped.

On Linux the numbers come from `/proc`: the most memory a process had in use at once. On Windows PowerShell tells them, and they are
its private bytes. Asking takes Windows up to a second, so a time there may be that much too long.

A program that has started is in Windows' list at once. So one that isn't there at the first look has already ended, and its memory
is told as `?`. On Linux a shell starts it, so the workbench looks up to 20 times.

A start is stopped when less than 3 GB of memory is left.

## Hold a start to an older compiler

    workbench --task=compare_starts --old-compiler=<path> --source=../game --folder=checks/start_check

A change to how a development build starts is tried on a big program, since a small one stays quick whatever happens. Each compiler in
turn starts the program from a fresh copy of the source folder, so every start is a first one. It fails when

- the new compiler's best start is more than 10 percent and 5 seconds slower than the old one's,
- the two programs print different lines,
- the program prints nothing with the new compiler.

## Compare the speed of two compilers

    workbench --task=compare_speed --old-compiler=<path> --new-compiler=<path> --folder=<a program>

It shows whether a change made something slower. The two compilers build the program in turns, each time with an empty cache, and then the two
programs run in turns with `--flags`. For the build and for the program it tells the lowest, the middle and the highest time of each side and the
most memory, and says one of three things:

- **no difference shown**: the times of the two sides overlap,
- **slower**: every time of the new side is above every time of the old one,
- **faster**: every time of the new side is below.

The percent is the difference of the two middles. The task leaves 1 when the new side is more than 3 percent slower (`--slower`), and when the two programs
print something different. What they printed then stays in the folder it names.

Both compilers have to be built the same way, or the comparison says nothing about the change. A development build keeps every function
and a release leaves out those it wrote into their callers. So the task counts the functions in the `.functions` files beside the two, and refuses them when one
holds less than four fifths of the other's.

The memory is looked at in a run of its own before the timed ones, and only in the build and the program that this run started. It shows
as `?` for a program that ends before it's seen. Take
[a program that runs for one to five seconds](../skills/compiler/SKILL.md#a-program-to-measure-with).

### It waits for an idle machine

Another program that runs meanwhile makes a time worthless. So nothing is timed before the processors were at most 5 percent busy for three seconds in a row. Until
then it tells how busy they are. After ten minutes (`--idle-wait`) it gives up and leaves 1. Start nothing else while it times.

### The second round

A compiler that writes slower machine code builds a small program as fast as before. It shows only once it has built itself. With
`--second-round` each compiler builds the compiler of this checkout first, as a release, and those two are compared.

## Time the naive compiler

    workbench --task=time_the_naive_compiler

It builds the compiler as a development build, in which every function is compiled on its own, and lets that one compile the test
`console_error`. This may take 50 seconds. It also looks into the build for two classes whose constructors replace their defaults: when a
development build makes those defaults all the same, it is five times slower.

## Prove a landing

    workbench --task=prove_a_landing

It does everything a commit has to pass before it lands, one step after the other, and nobody has to watch. Run it on Windows and on
Linux, since each computer runs only its own programs. Commit first: what it proves is a commit, and it stops when the checkout has changes.

It prints one line for each step, and at the end only the names of the failed tests, each with the file that holds its output. It leaves 0
when everything passed.

### What it proves

1. The compiler in use builds the new one, and the new one builds itself. Everything after that is done with the second. `--new-compiler=<path>` proves a
   compiler you have built already.
2. The second builds the compiler for every other system that has a folder in `compiler/systems/`.
3. It checks the whole standard library for each of them.
4. It runs [every test](#the-tests-of-a-landing), as a development build and as a release.

A failure in the first three stops it, because the rest would prove nothing. A failed test doesn't: you want to know them all. How fast the new compiler is
stays out of it, since that needs a computer with nothing else to do.

### The tests of a landing

It runs one topic of `tests/` after the other, each in both builds, in a copy of the commit. What is most likely to break comes first: the topics where a test changed since
`--since`, then those that failed in the last landing, then the tests that read optimised code, and then the rest. A folder of `tests/` whose name
begins with a dot is no topic. It stays beside each of them, since their programs may load it.

### What a test run corrects

The compiler rewrites an old spelling where it reads one, in the tests too, and the test still passes. The commit then holds the old spelling, so such
a landing isn't proven: at the end it names each file that the tests corrected in the copy, with the file that holds the difference. Take it over
with `git apply <file>` and commit it.

A folder whose name begins with a dot, like `tests/.shared/`, is no topic: programs of many topics load it.

### Started again after a stop

Everything stands in `compiler/.spite/landing/`: what each step said in `output/`, what it corrected in
`corrections/`, and in `record.txt` which steps passed. Started again for the
same commit and the same compiler, it goes on from there: a step that passed is not done again, and one that failed or was cut off is. For another
commit it begins anew.

## Release the compiler

    workbench --task=release --version=0.0.1

It checks that [the version](#the-version-of-a-release) is the next one, that the checkout is `master`, has no changes and is what
GitHub has, and that a compiler is installed. Then it prints every step a release takes and does none of them. It leaves 0 when
nothing stands in the way.

With `--really-release` it asks for the version once more and does the steps. It builds the compiler to
[its fixed point](#build-the-compiler-with-itself), runs every test with that compiler, in both builds, tags the commit, pushes
the tag and publishes `spite.exe` and `spite.functions`. It stops at the first step that fails, and before the tag nothing has left
the computer.

Once there is a release, the newest one is the compiler to build this source with.

### Who may release

Only Mortaro (D1761: "i should have a command that makes me the one to relase so ai dont go release crazy"). With
`--really-release` the program stops at once when an agent started it, or when it doesn't run in a terminal. No agent starts it with
that setting.

### The version of a release

The first is `0.0.1`. After `1.4.2` comes `1.4.3`, `1.5.0` or `2.0.0`, and nothing else. The last release is the highest tag of the
form `v1.4.2`.

## Nothing is left running

A program started with `process.start()` has no window, and goes on when the one that started it ends. The workbench starts three
kinds this way: a copy of itself that notes the memory of a build, copies that build a share, and the program whose start it times. Closing
the workbench's window or pressing Ctrl-C would leave them behind, where nobody sees them.

So it holds a lock on a file in `compiler/.spite/running/` as long as it runs, and one more copy, `end_what_is_left`, waits for that
lock. The system lets go of the lock however the workbench ends. Then the copy ends what the workbench started, and itself. Waiting
for the lock takes no time of a processor.

What the workbench started is written down beside the lock: the number of each process and the moment it began, for the processes it
started and for those they started. Only a process with both the same is ended, and what it started itself: neither one that took over a number nor
an editor or a shell that is open in the same folder. A task that waits for a long build lets the copy that notes the memory write it down,
once a second.

## Folders it makes

Everything it writes goes below `compiler/.spite/`, in a folder named for the task that is made new each time. Only `compare_starts`
uses the system's folder for temporary files, because a copy below this repository would count as part of it. A copy leaves out `.spite` and `.git`
and follows links.

## Where to look

| What | In `compiler/workbench/` |
|---|---|
| the settings | `spite/environment.spite` |
| the tasks | `workbench/workbench.spite`, and one file for each beside it |
| the times of the two sides | `workbench/timings.spite` |
| starting a program and watching it | `workbench/start_run.spite`, `workbench/running_processes.spite` |
| ending what is left | `workbench/leftovers.spite` |
| copying and comparing files | `workbench/disk.spite` |

---

Next: [settings and what a build does](settings_and_plan.md).
