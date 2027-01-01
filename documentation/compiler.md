# Compiler command line

The compiler is one program, `spite`. It builds the program of the folder it is run from:

```bash
cd game
spite
```

This compiles `game/game.spite` and the classes it uses, and runs the result. This page lists everything else you can ask of it.

```bash
spite                               the development build, run: save a file and it changes while it runs
spite --help                        lists every flag and how it is written, then ends
spite --release                     the optimised build, run: what you ship and measure
spite --build                       build without running (add --release for the optimised executable)
spite --test                        build, start the program once and run its tests
spite --test=CartTests              run the tests of a folder, a class or one test
spite --validate-unreached          look for mistakes in everything, build nothing
spite --connect --command="x"       send a line of Spite to the program a plain spite runs in this folder
spite --executable-path=out/game.exe    put the executable there
spite --target-operating-system=linux --build    build for Linux
spite --optimization-report=report.md   write down what could not be made faster, and why
spite --final-classes=.spite/final  write every class out as Spite, with all its files merged
spite --debug-memory                count what is allocated and freed
spite --player-count=4               set a field of the program's own Build
```

A flag is the name of a setting in kebab-case. `--executable-path=build/game.exe` sets `Build.executable_path`. A setting that
is true or false may be given bare: `--build`. Flags can be combined and come in any order. A word that is not a flag is
an error.

## Development and release builds

A build without `--release` is a **development build**. It is quick to build and made to change while it runs. It reloads what
you save ([live reload](repl.md#live-reload---hot-reload)) and listens for lines of Spite ([the REPL](repl.md#remote---repl-port)).
It accepts and refuses the same programs as a release build, with the same words, and the program answers the same. Only the
speed differs.

`--release` makes the **optimised build**. It never listens and never changes. `--release` can't be combined with
`--development`, `--hot-reload`, `--repl` or `--repl-port`.

About the development build:

- **The port.** The program takes the first free port from 41000 on and says which:

      spite: repl listening on 127.0.0.1:41000 (pick one with --repl-port=N); send it a line with spite --connect --command="..." in this folder

  The port is also written to `.spite/build/<name>.repl_port`, where `spite --connect` finds it. Only programs on your own
  machine can reach the port, but any of them can run code through it.
- **The end.** The program still ends when its constructor returns. With `--repl`, or a port you name with `--repl-port`, it
  stays until a line ends it: `Program().exit(0)`.
- **Without reloading.** `--hot-reload=false` makes a development build that neither reloads nor listens. Add `--repl` or
  `--repl-port` to type lines into it anyway.

A Linux program built on Windows is always the optimised one: a compiler for Windows can't run it or talk to it.

A program can ask which build it is: `Build.development` and `Build.hot_reload` are true in a development build.

## Where the standard library comes from

Every program has the standard library, and nothing has to be installed for it: a copy is inside the compiler. To use
another, name the folder that holds its `common` and `windows` folders:

```bash
spite --standard-library-path=../my_library
```

The folder is relative to the program's, or absolute. The program can read it as `Build.standard_library_path`. A `load` of the
standard library isn't needed ([programs.md](programs.md#the-standard-library-needs-no-load)).

### A library file is named the same on every machine

Errors and crash reports name a file of the library by its place in the library, wherever that is on the disk, so a program
prints the same words on every machine:

```text
spite: the program stopped at spite_standard_library://common/spite/buffer.spite:431 in Buffer.append_buffer, site 50ee37c2 (start=1, wanted=-1, item_count=0)
```

## Where it runs

`spite` runs the program in your terminal and in the folder you are in. You see its output as it is printed, what you type is
its input, and `spite` ends with the program's exit code. A relative path the program opens, `File("save.txt")`, is
relative to that folder.

The program gets no flags from `spite`. It reads its settings from the environment and from a `.env` file in the folder, or
from flags when you start the executable yourself ([programs.md](programs.md#run-time-settings-environment)).

## Choose the outputs

`spite` builds the executable and runs it. `--build` stops before running, `--validate-unreached` before building:

```bash
spite                         # build .spite/build/game.exe and run it
spite --build                 # build it, run nothing
spite --validate-unreached    # find the mistakes, write no executable
```

A build checks what your program uses. `--validate-unreached` checks [every file and every function](#every-function-is-checked). Given
together with `--build`, it checks everything and builds too.

Alone, it never touches an executable that is there, so you can use it while the program runs. A build does the opposite: it
first removes the old executable. If the build fails, nothing is left that runs old code. Only a development run whose files,
compiler and flags are the same as last time starts the executable that is there.

Every compile, `--validate-unreached` included, first [formats your files](#formatting).

These flags write something in addition, and can be combined with each other and with any build:

| Flag | What it writes |
|---|---|
| `--final-classes=<folder>` | [every class as compiled](#inspect-merged-classes), as Spite. `--desugar` writes them with every operator as a call |
| `--optimization-report=<file>` | [what could not be made faster](#read-what-was-not-optimised), and why |
| `--high-ir`, `--low-ir` | the program in the compiler's two inner forms ([how to read them](../compiler/documentation/executable.md#the-files-beside-it)) |
| `--machine-code` | the bytes of every function ([how to read them](../compiler/documentation/executable.md#how-the-machine-code-is-printed)). It needs a build |

## Where the outputs go

Nothing is written beside your source unless you give a path. Everything goes to `.spite/` in the program's folder, which you
can delete at any time.

| File | What it is |
|---|---|
| `.spite/build/<name>.exe` | the executable, `<name>` on Linux. `--executable-path` puts it elsewhere, in a folder that exists |
| `.spite/build/<name>_test.exe` | the executable of `spite --test`, so the program itself may go on running |
| `.spite/build/<name>.functions` | which function each address belongs to. A crash report reads it to name the functions of a [native fault](failure.md#what-a-native-fault-reports) |
| `.spite/build/<name>.crashes` | the condition behind each `crash` and `fallback` ([failure.md](failure.md#what-a-crash-reports)) |
| `.spite/build/<name>.high_ir.txt`, `.low_ir.txt`, `.machine_code.txt` | written with `--high-ir`, `--low-ir` and `--machine-code` |
| `.spite/git/` | the repositories a `load` pins to a commit ([packages.md](packages.md#loading-a-repository-pinned-to-a-commit)) |
| `.spite/cache/` | [the content cache](#the-content-cache) |

You can ship the executable alone. Without the two files beside it, a crash report says less.

### The content cache

The compiler keeps what it learned about each file, so the next compile doesn't read an unchanged file again. The cache never
changes a result. Each entry is named by everything it was made from, so an edited file or a new compiler simply finds
none.

It lives in `.spite/cache/`. Programs that name the same folder share it, and then read the standard library and their packages
once between them:

```text
spite --cache-path=D:/caches/spite
```

It works for every kind of run: with hot reload, where a save is kept there too, for a release build and for
[the tests of a program](testing.md#read-the-library-once-for-the-program-and-its-tests).

`CACHE_PATH` in the environment does the same, and in a `.env` file it names
[a folder inside the program's](#a-place-the-programs-files-name). The folder may be used by many compiles at once and deleted. A cache
inside the program is sealed with a key only your user on this machine holds, so a `.spite` folder copied to another person is made
again there. To share a cache, name it with `--cache-path` or with `CACHE_PATH` in your environment, outside the program: that folder can
be sent to somebody else and used there. The compiler cleans it up itself: it removes what no build used for
30 days, and past 2 GB what was used longest ago.

## Linux builds

```bash
spite --build --target-operating-system=linux
```

This writes `.spite/build/<name>`, a file that runs on any x86-64 Linux as it is. It needs no C library, because it asks the
kernel for everything itself. It is already marked as executable.

What works on Windows works there too: files, folders and watching them, processes, sockets, threads, time zones, crash
reports. The exceptions:

- **Hot reload and the REPL** need a compiler built for Linux. One for Windows can't run a Linux program or talk to it.
- **Windows libraries.** Opening a `.dll` is refused while compiling. Shared objects (`.so`) can be opened, those that need the
  C library included ([foreign_libraries.md](foreign_libraries.md#a-library-that-needs-the-c-library)).
- **Exit codes** keep only their lowest 8 bits, as Linux does.

From Windows you can only build for Linux, so give `--build` or `--validate-unreached`. A compiler built for Linux builds and runs Linux
programs there, itself included.

A program chooses its own code for a system with
[`Build.target_operating_system`](programs.md#compile-time-settings-build). `mac` is a name it accepts, but there is no Mac
build, so the compiler refuses it at once.

## Build options

Every option is a field of the class `Build`:

| Option | Default | What it does |
|---|---|---|
| `build` | `false` | builds without running |
| `test` | `""` | [runs the tests of the program](testing.md#run-the-tests-of-a-program), or those that `--test=name` names, and ends. Only the flag sets it |
| `validate_unreached` | `false` | looks for mistakes in what nothing reaches, too. Without `build`, it builds nothing |
| `executable_path` | `""` | where the executable goes. `""` is `.spite/build/<name>.exe` |
| `final_classes` | `""` | writes the merged classes to this folder |
| `desugar` | `false` | writes them with every operator as the call it makes |
| `optimization_report` | `""` | writes what could not be made faster to this file |
| `high_ir`, `low_ir` | `false` | write the compiler's inner forms of the program |
| `optimized` | `false` | something for your own code to read, to mark a build. It changes nothing about how the program is compiled |
| `development` | `true` without `--release` | the [development build](#development-and-release-builds) |
| `hot_reload` | `true` without `--release` | swaps saved changes into the running program and listens for lines |
| `repl` | `false` | opens a REPL in the terminal beside the running program |
| `repl_port` | `0` | the port to listen on, from 1 to 65535. `0` takes a free one |
| `debug_memory` | `false` | [counts allocations and frees](#counting-memory---debug-memory) |
| `trace_fallbacks` | `false` | writes a line for each `fallback` taken, when it is taken ([failure.md](failure.md#what-a-crash-reports)) |
| `target_operating_system` | the compiler's own | `windows` or `linux`. Only the flag sets it |
| `standard_library_path` | the copy in the compiler | [the standard library](#where-the-standard-library-comes-from) |
| `operating_system`, `program` | | the system the compiler runs on and the program's folder. You can read them, not set them |

A program sets its own defaults, and adds options of its own, in [`spite/build.spite`](programs.md#compile-time-settings-build):

```gdscript title=spite/build.spite
var trace_fallbacks = true
var player_count = 4
```
```gdscript title=options_of_a_build/options_of_a_build.spite entry
uses console = Console()
uses build = Build()

func OptionsOfABuild() {
    load "../spite"
    console.print(build.player_count, "players, fallbacks traced:", build.trace_fallbacks)
}
```
```output
4 players, fallbacks traced: true
```

A default there is a number, a text or `true` or `false`, written out. In the built program every option is a constant, so
`if build.trace_fallbacks { }` costs nothing and leaves only one branch.

### A place the program's files name

`executable_path`, `final_classes` and `optimization_report` in `spite/build.spite`, and `CACHE_PATH` in the program's `.env`, name a
place inside the program's folder. So compiling a program you got from somebody else never writes over a file of yours. What counts is
where the place ends up: `..` and links are followed first.

```text
spite/build.spite:1: error: 'executable_path' names a place outside the program's folder: name it on the command line, with --executable-path=...
```

On the command line and in your own environment you may name any place.

A link in `.spite`, or in a folder these settings name, may not lead outside either:

```text
.spite/cache: error: this link leads outside the program's folder, and compiling writes through it: remove the link
```

A source file that is a link to a place outside is read, but never rewritten: what the compiler would fix there is an error.

### Measure only a production build

Use `--release` for every benchmark, without `--debug-memory`. In a development build every function can be replaced while the
program runs, and nothing is optimised. A number measured there says something about the tools and nothing about your program.

## Pass settings to the program

There are [two kinds of settings](programs.md#two-kinds-of-settings-environment-and-build), and they are given in different places.

**Settings of the build** are given to `spite`. They become constants in the program:

```bash
spite --player-count=2        # sets Build.player_count
```

Without the flag, the variable `PLAYER_COUNT` is read, then a line `PLAYER_COUNT=2` in the folder's `.env` file, then the default
in `spite/build.spite`. The compiler's own options work the same way: `OPTIMIZED=true` is `--optimized`.

**Settings of the run** are fields of the program's `Environment`. They are given to the running program:

```bash
VOLUME=7 spite
.spite/build/game.exe --volume=7
```

[programs.md](programs.md#run-time-settings-environment) explains both. A field may not have the same name in `Build` and in
`Environment`.

## Formatting

Every compile first writes your files in the one [style](style.md), and repairs what it safely can
([self_healing.md](self_healing.md)). What is compiled is the file as it was written, so the lines in an error are the lines you
see. There is no command that only formats: an editor or linter runs `spite --validate-unreached`.

Only your own files are written: the program's folder with everything below it, and the `spite/` folder beside it. In a folder
you load from the same git repository, the declarations are put in order. A package from elsewhere is only read. A build leaves
a file that nothing
names as it is, and `--validate-unreached` formats that one too. Folders named `.spite` and `.git` are never read.

**A file you edit during the compile is never overwritten.** Right before writing, the compiler reads the file again. If it
changed, your text stays, the compiler says so and compiles again:

    <path>: note: it changed while it was being compiled, so it is left as it is and the program is read again

## A file moved during the compile was never there

A file that is moved, renamed or deleted while the compiler is reading the folder counts as if it had not been there. If its
class is now somewhere else in the folder, it is found there. If it is gone, you get `unknown type`, as you would on the next
compile. Only the entry file has to stay.

## A compile leaves the computer its memory

A compile that needs more memory than is free goes on: it gets slower and still finishes. It only ends where going on
can't end well, when the memory and the page file (on Linux the swap) of the computer together are nearly used up. Every other program would
then be refused memory too:

    error: this compile needs more memory than the computer can give: it had taken 30100 MB when lowering, and 900 MB were left for all programs together, the page file included

A sixteenth of the installed memory, and at most 1 GB, stays for the others. A page file that can still grow grows first.
In a Linux container with a limit of its own, that limit and its swap count wherever they are smaller than the computer's.
The program that `spite` starts afterwards has no such limit. There is nothing to set.

## Development builds and tree shaking

A release build holds only what the program uses: a branch that a build setting rules out, a template nobody calls or a class
nothing reaches is not in it ([metaprogramming.md](metaprogramming.md#tree-shaking)).

A development build proves the same things and folds the same conditions, but keeps every attribute where it is declared, so
that a line you type can still read it. It writes a function's machine code when the program first needs it
([how a development build starts](../compiler/documentation/development_builds.md)).

### Every function is checked

A build looks only at what the program reaches. A mistake in a function that nothing calls, or in a file that nothing names,
waits until something uses it. `--validate-unreached` looks at everything: every file of the program's folder and of the packages it loads,
and every function in them, constructors and the values variables start with included, also in a class that nothing makes.

In a class with `generic` values that nothing makes, every line that doesn't depend on the type is checked. A line that does, such as
`item.name` where `item` is a `$item`, is checked for each type your program gives the class.

```gdscript piece
func never_called(): Integer {
    return missing_function(2)
}
```

```bash
$ spite --validate-unreached
game.spite:9: error: this class has no function 'missing_function'
```

Run it before you share a change. Three things to know:

- A line of a generic class that depends on the type is only checked for the types it is used with.
- In a function that is handed a `Class`, a `type`, a function or a declaration, the lines that depend on what it is handed are checked
  for each one a call or a walk hands it. Every other line is checked even when nothing calls the function.
- An attribute that only an uncalled function reads counts as read.

In a file that nothing names, a build still follows the `load` lines, so leaving the file out never changes what is built.

### Checking the standard library

If you change a [standard library of your own](#where-the-standard-library-comes-from), run `spite --validate-unreached` in its folder. It checks every
function of every class, called or not. The functions of a generic class are checked by the programs that make one, such as a test with a
`List<Integer>`. Since the folder holds no program,
nothing else can be run in it.

## Counting memory: `--debug-memory`

```bash
spite --release --debug-memory
```

When the program ends, it prints `allocations: N frees: N`. If the two differ, something was never let go, and the lines after
it name the classes ([memory.md](memory.md#cycles-are-freed)). Counting makes the program slower. Any other build has nothing
of it.

Such a build also fills new memory with the byte `0xA5`. Code that reads bytes nobody wrote then gets the same wrong value every
time and doesn't pass by luck.

Beside the executable it writes `<name>.classes`, a number and a name for each class. The same number stands in front of every
object in memory, for tools that read the memory of a running program.

## Inspect merged classes

```bash
spite --final-classes=.spite/final --validate-unreached
```

This writes every class the program ends up with, as Spite you can read, format and compile. It shows what is otherwise
spread over several files. After a `load` or a [reopening](packages.md) you see which declaration won.

- **One file for each class**, in the same folders as your source. A class that came from several files is written once. Above
  each function stands a link to the file it came from.
- **The standard library** is written to `library/`, for reading. What your program changed in a library class is written at the
  top, where the printed program reopens it.
- **Generic classes** are written as templates. `instantiated/` shows each with its types filled in, such as
  `weapon_integer_true.spite`.
- **Markup** stays as you wrote it. What the compiler makes of it is left out, since compiling the folder makes it again.
- **Functions the compiler supplies**, such as those that read a `Buffer`, are written without a body. The compiler gives them
  one when it reads the folder. In your own files a function must have a body.
- **A line that names a singleton**, such as `uses console = Console()`, has no `get_console` or `set_console` there and
  is not compared in `equals`, since it is [no attribute](reflection.md#a-singleton-a-class-uses-is-not-an-attribute).

The folder is a program: compile it, and it does what yours does. It is never read as part of the program around it, so it
may lie inside. A class the program doesn't use after all can still be in it, since unused code is dropped after the classes are
written. What the compiler writes for itself, such as the REPL's prompt, is not there.

### See the classes desugared

Add `--desugar` to see [the function behind every operator](functions_and_operators.md#every-operator-is-a-function):

```gdscript piece
func shrink_the_first(sizes: List<Integer>, step: Integer): Integer {
    var first = sizes[0]
    crash first != null
    if first >= step {
        sizes[0] = first - step
    }
    return -first * step
}
```

is written as

```gdscript inside
func shrink_the_first(sizes: List<Integer>, step: Integer): Integer {
    var first = sizes.get_at(0)
    crash first != null
    if not first.less_than(step) {
        sizes.set_at(0, first.subtract(step))
    }
    return first.get_negated().multiply(step)
}
```

| You write | It becomes |
|---|---|
| `a + b`, `a - b`, `a * b`, `a / b`, `a % b` | `a.sum(b)`, `a.subtract(b)`, `a.multiply(b)`, `a.divide(b)`, `a.remainder(b)` |
| `a == b`, `a != b` | `a.equals(b)`, `not a.equals(b)` |
| `a < b`, `a > b` | `a.less_than(b)`, `a.greater_than(b)` |
| `a <= b`, `a >= b` | `not a.greater_than(b)`, `not a.less_than(b)` |
| `-a` | `a.get_negated()` |
| `a[x]`, `a[x] = v` | `a.get_at(x)`, `a.set_at(x, v)` |

An attribute without a setter or getter gets the ones [the compiler writes](functions_and_operators.md#every-attribute-has-a-setter-and-a-getter),
and a tag becomes the calls it stands for. What calls no function stays: `and`, `or`, `not`, `===`, a class test.

A `fallback`, a text with values in it and a cast stay as you wrote them, since their plain code depends on the types they meet. The file `plain_forms.txt` in the same
folder shows the code of each one your program has:

```text
Fallbacks: Shop.open, line 9
fallback stock > 0
is written as
if not stock > 0 {
    return
}
```

These files are for reading. In a program you write [the operator, not its
function](functions_and_operators.md#use-the-operator-not-its-function).

## Read what was not optimised

```bash
spite --optimization-report=.spite/optimization.md --validate-unreached
```

The compiler makes your program fast without being asked, and says nothing about it. This report lists the places where it
couldn't, each with a link to the line and the reason:

```markdown
- [game/game.spite:23](game/game.spite#L23): `badge` (`Badge`) is made on the heap: line 24 lets it go: `badges.append(badge)`
```

With `--build` beside it, the report says what the build really made on the heap. Alone, `--validate-unreached` takes the time of a
check and can only say what a line may let go: a build may still keep some of those objects in the frame.

| Section | What it lists | What may help |
|---|---|---|
| Lists that hold references | lists whose items are not stored in the list itself | plain attributes, items made for the list |
| Lists not in the frame | small local lists that need an allocation | |
| Objects not in the frame | objects that need an allocation, with the line that keeps them | |
| Copies not elided | copies that need one | |
| Overflow checks kept | arithmetic whose result may not fit | a wider type, or a bound on the value where it is made |
| Waits that hold the frame | waits that could not happen beside [the frame's other work](concurrency.md#a-wait-in-a-frame-does-not-hold-the-frame) | read a value again after the wait |
| Frame work that may end in a later frame | the calls, and the rests of blocks, that [go on beside the frames](concurrency.md#a-wait-in-a-frame-does-not-hold-the-frame) when they wait | |
| Text literals made on each evaluation | texts written in the code that are made new every time, because something writes into them | write into a copy |
| Loops whose room grows as they fill | loops that add to a list or a `Buffer` and could not [set the room aside once](optimizations.md#a-loop-that-fills-gets-its-room-once) | |
| Loops run in order | big loops over a list that could not be [split over the processors](concurrency.md#a-loop-over-a-lists-positions-runs-in-bands), with the first thing that stops it | |
| Singletons other threads reach | which lock each one has and with which others it shares it, or why it needs none | |
| Links to a parent | each attribute that names an object which keeps this one, as `Player.team` where `Team.players` holds the player, and whether [a held child keeps its parent](memory.md#a-held-child-keeps-its-parent) | hold the parent as well |
| Lookups that walk their parents | `find_first_parent` calls whose [distance isn't always the same](optimizations.md#a-lookup-at-one-distance-reads-its-parents) | |
| Setter calls in loops of writes | whether the setter's calls run [once after the loop](optimizations.md#a-setters-calls-run-once-after-a-loop-of-writes) or for each write | |
| Neighbouring numbers computed in pairs | the functions where [two `Float`s side by side](optimizations.md#two-neighbouring-numbers-are-computed-at-once) share their instructions, with how many that saves | |
| Drop places | where each value is let go | |

With `--validate-unreached` alone the report takes no longer than the check, but the loops, singletons and drop places are only known to a
build. Take `--release` for a report of what you ship: a development build optimises nothing, so its report is short.

The report describes the program that is built. An unused function isn't in it, and lines of the library are, since they cost you the
same.

## Errors and usage

An error says where, what and, if there is one, the way to write it:

    <path>:<line>: error: <message>

The exit code is then 1. A mistake in a flag is told before anything is read:

- `'--player_name' is written '--player-name'`: flags use hyphens.
- An unknown flag lists the options there are, and says where a setting of your own goes: `spite/build.spite` for one that is
  decided when compiling, `spite/environment.spite` for one that is read when the program runs.
- A value of the wrong type says what to write, in the words `Environment` uses: `the setting Build.volume was given 'many', which is not
  an Integer, a whole number: write --volume=4 on the command line, or VOLUME=4 in the environment or a .env file`.
- A flag given twice, a value without its flag (`spite game`), and flags that contradict each other
  (`--release --repl`) are refused.

### Nothing nests more than 256 levels deep

Parentheses, list and dictionary brackets, blocks, tags, the types inside `<...>` and the holes of a text each add a
level, and 256 levels is the limit for all of them, in every build and on every system. A program that nests deeper is
refused at the place where it passes 256, with one error, instead of running the compiler out of stack or time:

    <path>:<line>: error: this nests more than 256 levels deep, the limit for everything that nests ...

No program written by hand comes near it. A generated one gives an inner part a name of its own with `var` and nests that
name. A chain of operators, as in `a + b + c`, is not nesting: it may be as long as you like.

## How many errors are listed

One compile tells you as much as it can:

- A file that can't be read as Spite lists every such mistake in it. The other files are still checked.
- A function with a wrong type is left at its first mistake. Every other function is still checked.
- What needs the whole program, such as a value that may be null or a name nobody reads, is told once all types fit. So a
  second round of errors after fixing the first is normal.
- One line of code is told one mistake at a time.
- A type's name that several classes declare is told at every place that writes one, and so is every type that two classes repeat.

An error is printed as soon as the compiler is sure of it, and none is left out, however many there are.

### The same mistake elsewhere is one short line

A kind of mistake is told in full once, with what to write instead. Two lines are of one kind when they say the same words and
differ only in the code they quote. The next places of that kind get a line of their own that says what is wrong there and
leaves the advice out, but keeps the code of the advice that differs from the first line's:

```text
combat/attack.spite:12: error: 'targets' may be missing: narrow it first with 'fallback targets'
combat/arrow.spite:8: error: 'targets' may be missing
combat/bow.spite:3: error: 'arrows' may be missing ('fallback arrows')
```

The short line leaves out the advice after the first `: `. A colon inside quoted code doesn't count, so `'var age: Integer'` is never cut.
Which line is the first of its kind follows the order the lines are printed in, so every run of the same program prints the same.
Every line still says where, what and the new code, so the last line alone is enough to act on. A REPL or a reload explains a
kind again after each save.

### A fix says the new code first

A `fixed:` line starts with what the compiler wrote, and the reason follows it. The next fix of the same kind says only what it
wrote and the names it was about:

```text
shop.spite:7: fixed: renamed it 'count': 'cnt' abbreviated, and Spite has no abbreviations outside its own keywords
shop.spite:8: fixed: renamed it 'number' ('num')
changed: shop.spite
```

After the fixes of one round a line names every file they changed, since those are the files to read again before you edit them.

### A line names its file from the folder of the command

The path of a line starts at the folder where you ran `spite`, so you can open it from there. A file outside that folder has its
whole path. The class and the function aren't named, since the file and the line say it. Only the copy of a class or a function
for one type is: `(in Shelf<Book>.add)`, because the same line can be right for another type.

### An error names no file the compiler wrote

The compiler writes some code itself, in `.spite/build/spite/`: what starts your tests, or takes the lines typed into a
running program. An error there isn't in a file you can edit, so it names none:
`in the compiler's own code for this program: error: ...`.

### A check ends with the count of errors left

The last line says how many errors are left, `3 errors`. When a file changed and the program was read again, an error that was
already printed may be gone. Then a line before the last names those places, and they aren't counted:

```text
void: combat/attack.spite:12
```

---

Next: [REPL and live reload](repl.md), running a program with a REPL and swapping changed classes into it.
