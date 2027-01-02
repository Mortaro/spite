# Spite

> **Spite: you write your intention, the compiler reminds you that you are a moron, and emits the fastest
> possible code.**

Spite is a small, opinionated language that is easy to be written by agents, and even easier to be skimmed by humans, even
when both are morons. There is one way to do each thing. Powerful metaprogramming lets a program walk over its own classes
and functions, and with a real standard library you rarely write a loop yourself. The compiler heals your code while it
compiles it, is written in Spite, builds itself and writes machine code directly.

**One file is all you need.** The language, compiler, linter, formatter, linker, hot reload and standard library are a single executable of
about 150 MB. There's no toolchain to set up, no C compiler and no libc. Your program carries only what it uses:
a released hello world is one file of about 0.3 MB.

Installing it is one line, a download of about 40 MB. On Windows:

```powershell
cmd /c "cd /d %LOCALAPPDATA%\Microsoft\WindowsApps && curl -fsSL https://github.com/Mortaro/spite/releases/latest/download/spite_windows.tar.gz | tar -xzf -"
```

On Linux:

```bash
curl -fsSL https://github.com/Mortaro/spite/releases/latest/download/spite_linux.tar.gz | sudo tar -xzf - -C /usr/local/bin
```

Then type `spite` in the folder of a program ([getting started](documentation/getting_started.md)).

**It reads like a high-level language and runs like a low-level one.** There is less to learn than in TypeScript, and every program
looks single-threaded: no threads, no locks, no `async`, no memory to manage. Underneath, the compiler finds what can run at once,
proves that it is safe, spreads it over your processor's cores and lays out memory for them, as an expert would do by hand in a
low-level language ([how fast is it?](documentation/WHY.md#questions)).

**And you change it while it runs.** Save a file, and the running program has the new code and still everything it held. No restart, no
setup, from your first program on ([see it](#hot-reload-from-your-first-program-on)).

A file is a class named after it, and a program is a folder: `battle/battle.spite` is the entry, and its constructor
runs the program.

```gdscript title=battle/monster.spite
var name: String
var health: Integer

func Monster(new_name: String, new_health: Integer) {
    name = new_name
    health = new_health
}

func alive(): Boolean {
    return health > 0
}
```
```gdscript title=battle/battle.spite entry
uses console = Console()

func Battle() {
    var monsters = [Monster("slime", 12), Monster("ghost", 0), Monster("troll", 30)]
    var standing = monsters.filter_alive().sum_health()
    console.print("health still standing:", standing)
    var troll = monsters.last
    crash troll
    show_name(troll)
    show_health(troll)
}

func show_<attribute: AttributeDeclaration>(monster: Monster) {
    console.print(attribute.name, "=", monster.attributes[attribute].value)
}
```
```output
health still standing: 42
name = troll
health = 30
```

Nobody wrote `filter_alive` or `sum_health`. `List` has templates, `filter_<member>()` and `sum_<member>()`, and the
compiler writes the two this program calls for `Monster`, then fuses the chain into one loop with no list in between.
`show_name` and `show_health` are the same idea turned on your own code: `show_attribute` takes a
`AttributeDeclaration`, so naming an attribute in its place makes the compiler write a typed function for it,
one for `name` and one for `health`. `monsters.last` may find nothing, so it is a `Monster?`, and `crash troll`
says an empty list here is a bug: after it, `troll` is a `Monster`. Nothing is looked up while the program runs, and
whatever it does not call is not in the executable ([collections.md](documentation/collections.md),
[metaprogramming.md](documentation/metaprogramming.md)).

## Hot reload, from your first program on

Run `spite` in a folder and your program is live. Every save changes it while it runs. There is no plugin, no setting and no special
way to write your code: the first program you ever write already does this, and so does the biggest one.

```text
$ spite
health 495 gold 1
health 490 gold 2

# in hero.spite, a fight now costs 1 health instead of 5. Save.
spite: rebuilt Arena.Hero
health 489 gold 3
```

It's the same hero, in the same fight, with the gold it had. In a small program like this one, a changed function runs about a third of a
second after you save it. And it's machine code: nothing is interpreted, before the save or after it.

- **Change anything.** Rewrite a function, give a class a new attribute, add a whole new class. The objects that exist already get the new
  attribute too, and keep everything they had.
- **Break anything.** A mistake shows you the error, and the program goes on with the code it had. Save it right, and it moves on.
- **Ask it anything.** Any line of Spite runs inside the living program: read a value, change it, call a function.

**For an agent, this is the whole loop.** Save a file, send one line, read one line back:

```text
$ spite --eval="hero.health = 1000"
{"ok":true,"value":"","type":""}
```

No build to wait for, no restart, no finding the way back to the right moment, no log to search. The program is already there, in the state
that matters, and the next idea is one save away.

And what you ship carries none of it: `spite --release` builds only your program, as fast as it can be. [Try it in five
steps](documentation/getting_started.md#change-it-while-it-runs).

## A compiler that heals your code

You are new to Spite, or tired, or your fingers still speak another language. Your shop has products with a `price`, so you write this:

```gdscript error
const console = new Console();

func show_total() {
    let products = [new Product(3), new Product(12), new Product(30)];
    let total = 0;
    let idx = 0;
    while (idx < products.count) {
        total += products[idx].price;
        idx++;
    }
    if (total > 40 && !products.is_empty) {
        console.print("total:", total);
    }
}
```

It compiles, `show_total()` prints `total: 45`, and your file now says:

```gdscript piece
uses console = Console()

func show_total() {
    var products = [Product(3), Product(12), Product(30)]
    var total = products.sum_price()
    fallback total > 40 and not products.is_empty
    console.print("total:", total)
}
```

What has one right answer is repaired in your file, with a line that says what was changed. What has more than one is an error, and you
decide.

- **Everything ends up looking one way.** There is no style to choose, no formatter to set up and nothing to argue about in a review.
- **It's rules, not AI.** The same code always heals into the same result. Nothing is guessed, and your code is sent nowhere.

You learn the language from your own code ([the self-healing compiler](documentation/self_healing.md)).

## Why Spite

Rust has Rustaceans; Spite has morons. A moron is anyone who writes Spite, the language's own
author included. It is said with affection, and the language is built so a moron's code still comes out right and fast:

- **You write the plain program; the compiler decides how it runs.** Threads, waiting, memory layout and where every
  value lives are the compiler's choice, proven while compiling, with no runtime shipped beside the program. A plain
  program slower than the same program tuned by hand is a compiler bug: [Write it plainly](documentation/write_it_plainly.md).
- **The compiler never guesses.** A race or a value that may be null is an error that says what to write, and there
  is no warning to ignore.
- **Nothing fails silently.** Every failure is a compile error or a crash that names its cause, never a wrong value,
  a leak or a hang ([failure.md](documentation/failure.md#nothing-fails-silently)).
- **Decided by a person.** Most of Spite is built by AI, and every rule of the language is one person's decision, written down with
  its reason ([WHY.md](documentation/WHY.md#written-by-ai-decided-by-a-person)).

[WHY.md](documentation/WHY.md) says more: why to use Spite and what it refuses. Spite is also research into what plain code can cost, and
[you can help build it](CONTRIBUTING.md).

## Try it

[Getting started](documentation/getting_started.md) walks through a first program, and says how to get the one executable that is all of
Spite, for Windows and for Linux (x64). Then put `monster.spite` and `battle.spite` from above in a `battle` folder and run
`spite` inside it.

Your system or processor is missing? What differs per system is one small folder of the compiler, so
[adding one](CONTRIBUTING.md#add-a-system-or-a-processor) is a good first contribution.

Writing Spite with an AI? Give it the skill in [skills/spite/](skills/spite/SKILL.md), with the whole language on one
page in [reference.md](skills/spite/reference.md).

## Reading order

These pages are the tutorial. Read them in this order the first time; each page assumes the ones before it and ends
with a link to the next.

**Getting started**

1. [getting_started.md](documentation/getting_started.md): run hello world, a program of two classes, and change a program
   while it runs.
2. [write_it_plainly.md](documentation/write_it_plainly.md): why you write the plain program and the compiler decides how it
   runs, what it does with it, and how to write code it can make fast.

**The language**

3. [classes_and_files.md](documentation/classes_and_files.md): the lexical rules; a file is a class; what a file holds and in
   what order; constructors, singletons, `this`, references.
4. [programs.md](documentation/programs.md): the entry file, the standard library every program has, run-time settings
   (`Environment`) and compile-time settings (`Build`, `target_operating_system`).
5. [values_and_types.md](documentation/values_and_types.md): variables, numbers and the casting rule, numbers as classes,
   `String`, enums, unions, `type` shapes and duck typing.
6. [failure.md](documentation/failure.md): `T?` and narrowing, reading with `[]`, the three failure outcomes, `fallback`
   guards, `crash` and its report.
7. [functions_and_operators.md](documentation/functions_and_operators.md): functions, function values, variadic arguments,
   operators as functions, attribute interception.
8. [control_flow.md](documentation/control_flow.md): `if`, `while` (the only loop), `switch` naming every case, and `value.class == Class`.
9. [style.md](documentation/style.md): how Spite is written: names, comments, blank lines, nothing unused, the file content budget, one call
   per line, and the short forms.
10. [self_healing.md](documentation/self_healing.md): what the compiler repairs in your files, what it leaves to you, and what it never does.
11. [memory.md](documentation/memory.md): reference counting, `copy`, `dispose_foreign_resources`, cycles, borrowed items, placement, and
   why a program cannot observe memory.
12. [metaprogramming.md](documentation/metaprogramming.md): walks over a program's classes and functions, templates whose name
    carries the member, member templates, generics, codegen values and compile-time type tests, tree shaking.
13. [reflection.md](documentation/reflection.md): every class an instance of `Class`, a class against an instance, the
    `Spite` classes and their members, what folds and what is known only at run time.
14. [packages.md](documentation/packages.md): `load`, folders as classes, reopening classes (mods), the reserved `Spite` class.
15. [concurrency.md](documentation/concurrency.md): what the compiler runs at once, and waiting without `async`/`await`.
16. [markup.md](documentation/markup.md): tags (JSX): a component built from its constructor, what each tag, attribute and
    child becomes, the code around tags that runs again when what it reads is written, and what it refuses.

**The standard library**

17. [standard_library.md](documentation/standard_library.md): the index of its classes. Each has a page in the
    [library's own documentation](standard_library/documentation/README.md), from text and files to web servers and matrices.
18. [collections.md](documentation/collections.md): lists and dictionaries written out, member templates, chains that
    run as one loop, templates of your own.
19. [json.md](documentation/json.md): what your classes become as JSON or as compact bytes, and how they come back.
20. [foreign_libraries.md](documentation/foreign_libraries.md): `DynamicLibrary`, libraries written in C, C++, Rust, Zig and Go,
    bindings that speak Spite, and how each operating system's folder reopens the classes it changes.

**Tooling**

21. [compiler.md](documentation/compiler.md): every command and flag, the outputs and where they go, `--inspect`,
    the development and the release build, and which one to measure.
22. [repl.md](documentation/repl.md): the REPL, a console of Spite lines run in the running program, the same lines over a
    socket with `spite --eval`, and live reload.
23. [testing.md](documentation/testing.md): a test is a function that crashes; `spite --test` finds and runs them, each on its own.
24. [optimizations.md](documentation/optimizations.md): everything the compiler optimises without being asked, and what (if
    anything) you could notice.
25. [proofs.md](documentation/proofs.md): every fact the compiler proves while compiling, what each one buys, and when it does
    not apply, so you know when to write the check yourself.

## About these pages

The programs on these pages are real. They are [built and run](tests/README.md#the-programs-of-the-pages) with the
tests of the compiler, and must print what stands under them. What defines the language is
[its tests](tests/README.md), one for each rule. If a page says something else, the page is wrong.

The code blocks are marked `gdscript` because GitHub doesn't know how to colour Spite. The code is Spite throughout.

## What is in this repository

| Folder | What it holds |
| --- | --- |
| [documentation](documentation) | this tutorial, and [WHY.md](documentation/WHY.md) |
| [compiler](compiler/documentation/README.md) | the compiler, written in Spite and built by itself; its own pages say how it works inside |
| [standard_library](standard_library/README.md) | the classes every Spite program has, and [a page for each](standard_library/documentation/README.md) |
| [tests](tests/README.md) | the rules of the language, as tests every compiler must pass |
| [decisions](decisions/DECISIONS.md) | every decision and why |
| [skills](skills/spite/SKILL.md) | what a language model reads to write Spite |

---

Next: [Getting started](documentation/getting_started.md), building the compiler and running a first program.
