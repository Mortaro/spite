# The Spite standard library

The classes every Spite program has without asking: `String`, `List`, `File`, `Console` and the rest, all written in Spite.
[Their documentation](documentation/README.md) says what each can do. This page is for reading or changing their code.

## The folders

| Folder | What it holds |
|---|---|
| `common/spite/` | the classes every system has |
| `windows/spite/`, `linux/spite/`, `mac/spite/` | what differs on one system: each reopens classes of `common/spite/` |
| `documentation/` | [what each class can do](documentation/README.md), for those who use it |

The compiler reads the folder of the system it builds for, and that folder loads `common` itself. Nothing else lies in the
four folders with code. So every class here is `Spite.<Name>`, and a program writes it without `Spite.` unless a nearer class has
the same name.

The library is packed into the compiler when the compiler is built. To try a change, name your folder:

    spite --standard-library-path=../standard_library

([where the library comes from](../documentation/compiler.md#where-the-standard-library-comes-from))

## What the compiler knows of it

Almost nothing, and that is on purpose. A few classes it supplies itself to programs that need them, and no program may name
these: `Spite.Fault`, `Spite.Settings`, `Spite.Asserts`, `Spite.CopyTable`, and the reloader `Spite.HotReload`.

It also knows `Volume`, the files [a program preloads](../documentation/programs.md#preloaded-files). `File`, `Directory`,
`Path`, `Process` and `FileSystemWatcher` ask `_has_volumes()`, which is answered while compiling, so a program that preloads
nothing has no code for it.

## The rules the library keeps

**Nothing is implicit.** What a class can do is written here, in Spite, where you can read it. The compiler keeps only what
Spite can't say: the machine code, and where a value is kept.

**The library does not touch memory.** A class that needs room holds a `Buffer` and says how much. Where the room is, and
whether a value is only ever in a register, is the compiler's choice
([memory.md](../documentation/memory.md#how-the-standard-library-holds-its-values)).

**Every name says what it holds.** No abbreviations.

**There is no `List<Byte>`.** A run of bytes is a `Buffer`, and the compiler refuses a list of bytes anywhere.

**Everything public has its place in the [documentation](documentation/README.md)**, and [a test](documentation/README.md#how-these-pages-are-kept-true)
fails when something is missing there or no longer exists.

**Something new needs Mortaro's yes**, a class, a file or a public function alike ([AGENTS.md](../AGENTS.md)). What is left to
do is in the [issues labelled `library`](https://github.com/mortaro/spite/issues?q=is%3Aissue+is%3Aopen+label%3Alibrary).