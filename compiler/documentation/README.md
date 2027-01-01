# The Spite compiler

The compiler turns a folder of Spite files into an executable. It is itself a Spite program, it writes machine code without
a C compiler, an assembler or a linker, and it builds itself.

These pages are for someone who wants to understand it. Knowing a little Spite helps
([the tutorial](../../README.md#reading-order)). You don't need to have seen a compiler from the inside.

## From a source file to an executable

Take a program of two files:

```gdscript piece
var name: String
var price: Integer

func Item(new_name: String, new_price: Integer) {
    name = new_name
    price = new_price
}
```

```gdscript piece
uses console = Console()

func Shop() {
    var items = [Item("rope", 12), Item("lamp", 30)]
    var total = items.sum_price()
    var first = items[0]
    console.print(first.name, total)
}
```

`spite` prints `rope 42`, and so does the executable of `spite --release`. This happens on the way, one stage after the other. Each stage takes what the one before it
made, and never reaches back.

| Stage | What it does here | Page |
|---|---|---|
| 1. settings | reads `--release`, finds `shop/shop.spite`, and chooses which steps this kind of build runs | [settings_and_plan.md](settings_and_plan.md) |
| 2. reading | makes a tree of `shop.spite`, meets the names `Item`, `List` and `Console`, and reads their files too | [reading.md](reading.md), [cache.md](cache.md) |
| 3. name resolution | finds that `items` is a `List<Item>`, and makes that class from the template `List` | [name_resolution.md](name_resolution.md) |
| 4. the high representation | writes the program again as values and calls: `sum_price()` is now a loop over the items that adds up their `price` | [high_representation.md](high_representation.md) |
| 5. proofs | shows that the list holds two items, so `items[0]` is there and needs no check, and refuses the program if something may go wrong | [proofs.md](proofs.md) |
| 6. fixes | writes corrections into your files, when there are any, and starts again on the corrected files | [fixes.md](fixes.md), [architecture.md](architecture.md#fixes) |
| 7. high passes | makes the program cheaper: here it decides how the list and its items sit in memory | [techniques.md](techniques.md), [optimizations.md](optimizations.md), [secret_shapes.md](secret_shapes.md) |
| 8. the lowering | writes every function as instructions on registers and memory | [low_representation.md](low_representation.md) |
| 9. low passes | makes those cheaper: puts `sum_price` into its caller, moves work out of the loop | [optimizations.md](optimizations.md) |
| 10. the executable | gives each value a register, writes the bytes and the file | [executable.md](executable.md) |

The order is written down in one short file, `compiler/compiler/compiler.spite`. `optimized` there is stages 2 to 7. Every
stage is a folder beside that file, and the class named like the folder is its entry, with a function `run`.

You can look at the program halfway: `--inspect=high-ir` writes the high representation next to the executable, `--inspect=low-ir` the
low one, `--inspect=machine-code` the bytes made from it, and `--optimization-report=<file>` what could not be made cheaper and why.

## Build it and test it

```bash
$ cd compiler/compiler
$ spite --release --standard-library-path=../../standard_library
$ cd ../../tests
$ ../compiler/compiler/.spite/build/compiler --test --standard-library-path=../standard_library
```

The installed `spite` builds the new compiler, and the new compiler compiles and runs [the tests](../../tests/README.md).

## Three ideas that explain most of the code

**Each kind of folder does one kind of thing.** A stage makes a new form of the program. A pass changes a form into a better
one of the same kind. A validator finds mistakes and writes their words. A fix changes your code. A printer makes text. None
of them does the work of another ([four kinds of folder](architecture.md#four-kinds-of-folder)).

**A faster form needs a proof.** The compiler works out facts about your program, such as "this index is always inside the
list" or "nobody else holds this object", and an optimisation asks for them. Without the proof the program runs as you wrote
it. The proofs are made again on every build.

**Short forms disappear early.** Tags, a `fallback`, a call with any number of arguments: each is turned into the plain Spite
it stands for, and every later stage knows only the plain form. [markup.md](markup.md) shows this for tags, and
[desugaring.md](desugaring.md) lists every form, also those that aren't plain yet.

## When a program is running

`spite` without `--release` starts a program that stays open while you change it. [development_builds.md](development_builds.md)
explains how it starts quickly, [hot_reload.md](hot_reload.md) how new code gets into a running program.

## The long pages

[architecture.md](architecture.md), [proofs.md](proofs.md) and [optimizations.md](optimizations.md) hold the details: every rule
of how the code is put together, every fact the compiler proves, every step that makes a program faster. They are for
looking something up. [systems.md](systems.md) lists what the standard library asks of Windows and Linux, and what each answer means. What a program's author can notice of the proofs and optimisations is told more briefly in
[the language's pages](../../documentation/optimizations.md).

## Build it

You need a compiler to build the compiler: [download one](../../documentation/getting_started.md#install-the-compiler) and put it
in `compiler/.spite/` as `spite.exe`, on Linux too. Then:

```bash
cd compiler/workbench/workbench
../../.spite/spite.exe --release
.spite/build/workbench --task=fixed_point
```

[The workbench](workbench.md) builds the source with that compiler, and again with each result, until two of them are the same
bytes. That one is installed in its place, and the old one is kept beside it
([how the compiler is built](architecture.md#how-the-compiler-is-built)).

To try a change, build once, in the folder `compiler/compiler/`:

    ../.spite/spite.exe --release --executable-path=../.spite/spite_next.exe

The standard library is packed into the executable, so a compiler is one file. The `spite.functions` beside a build
[names the functions](workbench.md#a-compiler-without-its-names) when that compiler crashes.

Its tests stand in [`tests/`](../../tests/README.md), with [how to run them](../../tests/README.md#run-them). What is left to do is in the
[issues](https://github.com/mortaro/spite/issues).

---

Start with: [settings and what a build does](settings_and_plan.md).
