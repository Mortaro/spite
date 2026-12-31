# Getting started

Spite is one executable of about 150 MB. It's the language, the compiler, the linter, the formatter, the linker, hot reload and the
standard library, and it needs nothing beside it: no C compiler, no libc, no package to install first. Your program
carries only what it uses: a released hello world is one file of about 0.3 MB that runs on its own.

This page takes you from the download to a program of two classes that changes while it runs.

## Install the compiler

The compiler runs on Windows and on Linux, on x64 processors. One line downloads it, about 40 MB, and puts it in a folder that is on your `PATH` already.
On Windows:

```powershell
cmd /c "cd /d %LOCALAPPDATA%\Microsoft\WindowsApps && curl -fsSL https://github.com/Mortaro/spite/releases/download/2026-12-30/spite_windows.tar.gz | tar -xzf -"
```

On Linux:

```bash
curl -fsSL https://github.com/Mortaro/spite/releases/download/2026-12-30/spite_linux.tar.gz | sudo tar -xzf - -C /usr/local/bin
```

To install it by hand on Windows, unpack [spite_windows.zip](https://github.com/Mortaro/spite/releases/download/2026-12-30/spite_windows.zip) into a folder
that is on your `PATH`.

Now `spite` works in every terminal. This is an early build with a date, not a first version: the language still
changes. To update, run the line of a [newer build](https://github.com/Mortaro/spite/releases). To remove it, delete that one file.

## Hello world

A program is a folder, and its entry file is the file named after the folder. Make `hello_world/hello_world.spite`:

```gdscript title=hello_world/hello_world.spite entry
uses console = Console()

func HelloWorld() {
    console.print("Hello, Spite!")
}
```
```output
Hello, Spite!
```

and run it from its folder:

```bash
cd hello_world
spite
```

A file is a class, named by its file name: `hello_world.spite` is the class `HelloWorld`. There is no `main`. The program
runs by making one `HelloWorld`, so its constructor, the function named like the class, is the whole program.

`spite` builds and runs in one step. The executable is `hello_world/.spite/build/hello_world.exe` (without `.exe` on Linux), so you can also run it
without the compiler. It holds only what the program uses, and nothing else has to be installed beside it.

## A second class

Every other `.spite` file in the folder is another class. A class holds `var` attributes (its state) and `func`s (what it can
do). An `enum` in a file belongs to that class. Put these two files in a folder `tour_classes`:

```gdscript title=tour_classes/person.spite
enum Job {
    'knight'
    'mage'
}

var age: Integer
var job: Job

func Person(new_age: Integer, new_job: Job) {
    age = new_age
    job = new_job
}
```
```gdscript title=tour_classes/tour_classes.spite entry
uses console = Console()

func TourClasses() {
    var party = List<Person>()
    var knight = Person(22, 'knight')
    party.append(knight)
    var mage = Person(19, 'mage')
    party.append(mage)
    party.each(introduce)
    var sum_age = party.sum_age()
    console.print("total age", sum_age)
}

func introduce(person: Person) {
    console.print("member", person.age, person.job)
}
```
```output
member 22 knight
member 19 mage
total age 41
```

Nobody wrote a loop here. `each(introduce)` calls a function of yours for every member
([collections.md](collections.md#passing-a-function-for-each-element)), and `sum_age()` exists because `Person` has an `age`
([collections.md](collections.md#member-templates-loops-you-do-not-write)). This is the main idea of Spite: before you write
a loop, look for a function with the attribute's name in it. The compiler writes both out as plain loops, so they cost what
the loop would.

## Change it while it runs

This is how you work in Spite: start the program once, leave it open beside your editor, and don't stop it to see a change. There is
nothing to set up. Try it with a program that takes its time. Make a folder `arena` with two files. The first is `hero.spite`:

```gdscript piece
var health = 500
var gold = 0

func fight() {
    health = health - 5
    gold = gold + 1
}
```

The second is `arena.spite`, named after the folder, so the program starts there:

```gdscript piece
uses console = Console()
uses program = Program()

var hero = Hero()

var _one_second = Duration(1, 'seconds')

func Arena() {
    while hero.health > 0 {
        hero.fight()
        console.print("health", hero.health, "gold", hero.gold)
        program.sleep(_one_second)
    }
    console.print("The hero is dead")
}
```

Start it with `spite`, and leave it running for all five steps:

```text
health 495 gold 1
health 490 gold 2
```

**1. Save a change.** Let a fight cost 1 health instead of 5, and save the file:

```text
health 485 gold 3
spite: rebuilt Arena.Hero
health 484 gold 4
```

It's the same hero with the same gold, and only the rule is new. The function you changed was replaced in the running program. Its objects stay
as they are.

**2. Reach into it.** Open another terminal in the same folder and send the program a line of Spite:

```bash
spite --connect --command="hero.health = 1000"
spite --connect --command="hero.gold"
```
```text
{"ok":true,"value":"","type":""}
{"ok":true,"value":"7","type":"Integer"}
```

The line runs inside the program, so it can read, change and call whatever the program has. `spite --connect` alone opens a prompt.

**3. Make a mistake.** Write `golt` instead of `gold`, and save:

```text
hero.spite:6: error: 'golt' is not a local, an attribute or a function of 'Arena.Hero' (in Arena.Hero.fight)
1 error
health 993 gold 11
```

The fight goes on with the code it had. Correct the word, save again, and you read `no errors`.

**4. Give it something new.** Add an attribute and use it:

```gdscript piece
var armor = 4

func fight() {
    health = health - 5 + armor
    gold = gold + 1
}
```

The hero who is already fighting now has armor, and keeps its health and its gold.

**5. Ship it.** `spite --release` builds the fast program that you give to others. None of the above is in it.

An agent works with the same five steps. It saves, sends a line, and reads one line of JSON, which also says whether the last save compiled.
[repl.md](repl.md) tells what a save can change and everything you can ask. An interface made of [tags](markup.md) changes in the same way, while you look
at it.

## The commands you need first

```bash
spite                  # build it and run it, ready to change
spite --release        # the optimised build, run: what you ship and measure
spite --release --build   # build that executable without running it
spite --validate-unreached   # look for mistakes in everything, build nothing
VOLUME=3 spite         # run it with its setting `volume`
```

Settings come from the environment or as flags of the executable (`hello_world.exe --volume=3`), and the program declares them
in its `Environment` ([programs.md](programs.md)). [compiler.md](compiler.md) lists every option.

## Write roughly what you mean

The compiler puts your file in shape, repairs what has only one right answer, and says so ([self_healing.md](self_healing.md)). What
only you can decide is an error, and it says what to write. That includes things other languages let pass: an attribute with an
abbreviated name, a result nobody reads, a call written inside another call. There are no warnings, and no flag that silences an error.

## Build it from its source

The compiler builds itself, and needs no other tool. `spite.functions` belongs to the compiler you start with: with it, a crash of the compiler names
the function. You find both files of each build on [its release page](https://github.com/Mortaro/spite/releases).

```bash
gh repo clone mortaro/spite
# put the compiler as spite.exe (on Linux too) and spite.functions in spite/compiler/.spite/
cd spite/compiler/workbench/workbench
../../.spite/spite.exe --release --build
.spite/build/workbench --task=fixed_point
```

The workbench is a Spite program. It builds the compiler with the one you have, and again with the result, until two builds are the
same bytes. Then it installs the new one in `spite/compiler/.spite/`. Put that folder on your `PATH`. An old compiler may be too old for today's
source, so start from a recent one. [The compiler's own pages](../compiler/documentation/README.md#build-it) say more.

It builds programs for the system it runs on. On Windows it builds for Linux too, with
`--target-operating-system=linux` ([compiler.md](compiler.md#linux-builds)).

---

Next: [Write it plainly](write_it_plainly.md), why you write the plain program and the compiler decides how it runs.
