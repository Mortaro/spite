# The Spite standard library

The classes every Spite program has, with no `load` line: the compiler reads the folder of the system a program is
compiled for, which loads `common/` itself (`load "../../common"` in its `spite/program.spite`). The compiler preloads this folder when it is itself built and carries
it inside its executable (`spite_standard_library://`), or reads the one `--standard-library-path=<folder>` names,
so a branch of the library is compiled with by giving its folder
([compiler.md](https://github.com/Spite-Language/spite_documentation/blob/master/compiler.md#where-the-standard-library-comes-from)).
Every class of the library is in a `spite/` folder, `common/spite/` for the classes every system has and
`windows/spite/`, `linux/spite/` and `mac/spite/` for the parts of each system, which reopen the classes of
`common/spite/`; nothing else sits in those four folders (spite_spec's `tests/library_files_sit_in_spite_folders`). So every class here is `Spite.<Name>` (`Spite.String`, `Spite.Class`), and a program writes it
without the `Spite.` part unless a nearer class of the same name hides it. The compiler names no class of the
library, except the ones it supplies to the programs that need them: `Spite.Fault`, `Spite.Settings`,
`Spite.Asserts` and `Spite.CopyTable`, which no program may name, and the reloader `Spite.HotReload` of a
`--hot-reload` build. It also knows `Volume`, the files a
program preloads ([programs.md](https://github.com/Spite-Language/spite_documentation/blob/master/programs.md#preloaded-files)): `File`, `Directory`, `Path`,
`Process` and `FileSystemWatcher` ask `_has_volumes()`, which the compiler answers while compiling, so a program with
no `preload` builds without the volume checks, and `Path` reads the preloaded table through `_preloaded_count`,
`_preloaded_path_at` and `_preloaded_bytes_at`, whose bodies the compiler supplies.

What is left is in the [issues](https://github.com/Spite-Language/spite_standard_library/issues) of this
repository, and the language's in the [compiler's](https://github.com/Spite-Language/spite_compiler/issues).
Work here follows [`spite_compiler/AGENTS.md`](https://github.com/Spite-Language/spite_compiler/blob/master/AGENTS.md): a change a program can see
updates the specification and the docs in the same push.

## The rules the library keeps

**Nothing is implicit.** A method the compiler used to supply (a function with no body, or a call the compiler
knows by name) is written in the library, in Spite, where a reader can see it. The compiler keeps only what it
cannot do in Spite: the machine code, and the memory a value is kept in.

**The library does not touch memory.** A class that needs memory holds a `Buffer`, and says how much room it
needs. The compiler places the buffer and optimizes it from what it proves, so a program never thinks about
memory: `Integer` is a whole number that happens to be four bytes wide, and the compiler keeps it in a
register. A value is read from its room and never through `this`: `this` is the place the room is kept, and
the read is what says what the value is
([memory.md](https://github.com/Spite-Language/spite_documentation/blob/master/memory.md#how-the-standard-library-holds-its-values)).

**Every name says what it holds.** No abbreviations, and no em dashes.

**There is no `List<Byte>`.** A run of bytes is a `Buffer`, written or made, and the compiler refuses a list of
bytes anywhere (D626 of the language). No class here answers or takes one.
