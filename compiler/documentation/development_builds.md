# Development builds

A plain `spite` makes a development build. It is meant to be on screen quickly and to stay there while you change
the program:

    spite                    the program starts, and listens for lines of Spite on a port
    (save a file)            the changed functions are compiled and swapped in
    (close it, run again)    the build is still there, so it starts at once

This page explains how such a program starts. [Hot reload](hot_reload.md) explains what happens when you save, and
[repl.md](../../documentation/repl.md) is the page about using it.

## The same answers as a release build

A development build may be slower than a release build or faster. It never answers differently, and it refuses the same
programs with the same words.

So a development start reads, builds and proves the whole program, exactly as a release build does up to that point. What it
leaves out comes after: it runs no optimisation, and it writes machine code only for the functions the program is about to
need. Those are choices about speed. Anything that could change an answer, such as which functions wait or which classes
a program has, is settled before the program starts.

`runner --both` holds the two against each other: it builds tests both ways and compares what they print
([the tests run in both](../../tests/README.md#run-them)).

## How a start runs

Two processes share the work. The one you started waits, and the **compile server**, which it starts beside the program,
does the building and stays there to answer questions.

1. The server reads, builds and proves the program. It is given every setting of the run, so it also writes what a flag such as `--low-ir` asks for.
2. It writes an executable in which most functions are still missing, and says that it is ready. The program starts now.
3. While the program runs, the server works out what a later reload needs to know about it. A save made meanwhile waits
   for that and is then a change like any other.

What the server says about the program goes into a file beside it (`Diagnostics.ErrorLines`), since it goes on running and the process you started has to
know when all of it is there. Every process is started with a list of its arguments and no line for a shell, so a folder may have any name.

When the server finds a mistake, there is no program to start. The first process then builds the program itself, so that
errors are told in the same way as by any build. It does the same when a fix was written after the reading, whose tree is
still the one from before it (`Fixes.wrote_after_reading`): the server ends, and the program is built from the corrected files, so
what runs is always what is on the disk. A file the formatter or a fix rewrote while it was read is built once: the build goes on with the
tree read back from the text it wrote, so its lines and its digest are those on the disk (`ReadDigests.note_the_written`,
`tests/compiling/a_start_builds_a_formatted_file_once`).

With `--build` or `--release`, and for another system than the compiler's, nothing starts this way, and the executable is whole.

### What is written whole at the start

`Development.Link` decides it by following calls:

- everything the program's own start reaches;
- what the compiler adds and must always be there: the report of a fault, the letting go of objects, the reloader;
- what the program called in its first ten seconds the last time (`.spite/start_profile`).

What is left waiting is what nothing in the program calls. Reflection or a line you type may still reach it.

Leaving more to wait was tried. It made big programs start slower, because every first call is a question to the server.

### A start gives out registers on every thread

Most functions of a start are written whole, so the start [gives out their registers ahead of the writing](optimizations.md#registers-are-given-out-ahead-of-the-writing),
as a release build does: a stretch of functions at a time, on every thread. Only the functions that wait are left out, since a stub needs no registers. Each function is still
written once. A release build writes some twice, to [shorten their jumps](optimizations.md#a-jump-ahead-takes-two-bytes-when-it-lands-near), and a start doesn't take that time.

The line "wrote the start" in `<program>.compile_server.log` says how many functions had their registers ahead. It is every function that doesn't wait
(`tests/reloading/a_start_gives_out_registers_ahead_of_the_writing`).

### A function waits for its first call

In a build that swaps code every function starts with a jump through a slot
([the parts of a hot reload](hot_reload.md#the-parts)). The slot of a waiting function leads to a stub. On the first call:

1. The stub puts every register aside and asks the server for the function.
2. The server compiles it, together with what it calls, up to 2000 functions, into a small library.
3. The program loads the library the way it loads a reload, and the slot now leads to the real code.
4. The stub puts the registers back and jumps there. The caller never notices.

Only one thread asks at a time. Another thread that calls a waiting function waits, and usually finds it written by then.

An executable from such a build that is started by hand has no server to ask. It stops at its first missing function and
says that it runs only beside its compile server.

## Two processes of one program

A program may start itself again, as `spite --test` does for every test. The second process has all its slots on
the stub, while the server believes that the functions the first one took are written. So the server keeps every library it
handed out, by the address it was made for. A process that asks from an address already used gets that library again, answered
as `behind`, and asks once more from its next address, until it has taken all of them in the same order.

### A library put back after a crash goes to no other process

When new code crashes right after a save, the program puts the old code back
([hot reload](hot_reload.md#a-crash-in-a-line-or-a-swap-leaves-the-program-running)). The library with the bad code still
lies at its address, and a second process must not run it. The server notices that the library was put back
(`PutBacks`), writes it once more with the same code but no slot leading to it, and hands out that one. The libraries of the
first calls that came after it were put back too, and are handed out the same way.

## Waiting functions and reloads

A save that changes a waiting function writes it, called or not, so the next call finds the new code. A waiting function that
the save did not touch goes on waiting.

A save the server can't answer by itself, such as a new file, compiles the whole program again
([hot reload](hot_reload.md#a-compile-server-translates-a-changed-body-alone)). That compile can't tell an edited waiting
function from an unchanged one, so it leaves all of them waiting. A new server takes over, and a later first call gets the
code of that moment.

### Reflection and dispatch behind a stub

What fills a reflection object, and a function that calls through a `type`, are functions like all others. They are written
at the start when the program reaches them and wait otherwise. When a save hands a class to a `type` for the first time,
every function that calls through that `type` is compiled again. A line or save that asks reflection for something the
running program never described brings [what is missing](hot_reload.md#a-line-may-describe-a-class-for-the-first-time) along.

## The kept build is the started executable

[The server ends with its program](hot_reload.md#a-compile-server-ends-with-its-program), and nothing is written then. The next run of the same build
starts the same executable, with the functions that still wait, and a new server beside it. That server reads the program while it runs and then answers
its first calls.

[Hot reload](hot_reload.md#a-run-starts-from-the-kept-build) says when a kept build is used and when it is built again.

## A number is never counted

A union that holds a number carries it in two words, the number and its class, and only a pointer in it is counted
([a number in a union is two words](low_representation.md#a-number-in-a-union-is-two-words)). A number taken for a
pointer would count and free memory the program never made. A development build checks every release: `_release`
stops with "a value let go as an object holds no count" when the count it would lower is 0. A count below 0 is right: its
top bit marks an object that may be kept by a ring. A release build leaves the check out.

## How this is held to its promises

Three tasks of [the workbench](workbench.md) and a test:

- [`time_a_start`](workbench.md#time-a-development-start) measures a start, a start after an edit and the answer to a typed line: how long each takes
  and how much memory the compiler, the server and the program use.
- [`compare_starts`](workbench.md#hold-a-start-to-an-older-compiler) holds the first start of a big program to an older compiler. It must not be slower, and it
  must print the same.
- [`compare_builds`](workbench.md#compare-what-two-compilers-build) builds the compiler and the tests' programs with two compilers and compares the executables
  byte for byte. A change meant for development builds only must leave every one of them the same.
- `compiler_stages_never_test_the_mode` finds the places outside [`Environment`](settings_and_plan.md#no-stage-tests-the-mode) that
  ask which kind of build this is. No new one may come.

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| what a development build adds or leaves out | `development/`, chosen by [`Environment`](settings_and_plan.md#no-stage-tests-the-mode) |
| which functions wait | `development/link.spite` |
| the server | `command_line/compile_server/server.spite` |
| starting and ending a server | `command_line/compile_server/launch.spite`, `command_line/compile_server/kept_build.spite` |
| answering a first call | `command_line/compile_server/first_calls.spite`, `command_line/compile_server/put_backs.spite` |
| compiling only what a save changed | `command_line/compile_server/quick_reload.spite` |
| the stub | `generators/x64/first_calls.spite` |

---

Next: [hot reload](hot_reload.md), what happens when you save.
