# Getting started

This page takes you from an installed compiler to a program of two classes that changes while it runs. If you have no compiler
yet, [install it first](#install-the-compiler).

## Hello world

A program is a folder, and its entry file is the file named after the folder. Make `hello_world/hello_world.spite`:

```gdscript title=hello_world/hello_world.spite entry
var console = Console()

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

`spite` builds and runs in one step. The executable is `hello_world/.spite/build/hello_world.exe`, so you can also run it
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
var console = Console()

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

## Leave it running

A plain `spite` starts quickly and listens. For a program that stays open, such as a game or a server, start it once and leave
it running:

- **Save a file**, and the changed functions are swapped into the running program. Its objects stay as they are.
- **Ask it something** from another terminal in the same folder. The line of Spite runs inside the program, and the answer
  also says whether your last save compiled:

```bash
spite --connect --command="1 + 2"
```

`spite --repl-port=4000` keeps a short program open for such lines as well. [repl.md](repl.md) has the details.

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

## What the compiler will do to your file

The compiler is also the formatter. Every compile first writes your files in the one style, and nothing turns that off
([style.md](style.md)). It corrects more than spacing: it renames an abbreviated local, for example, and tells you with a
line that starts with `fixed:`.

What it can't correct, it refuses. It also refuses things other languages let pass: an attribute with an abbreviated name, a
result nobody reads, a call written inside another call. The error says what to write instead. There are no warnings, and no
flag that silences an error.

## Install the compiler

There is no public release yet. If you have a `spite.exe` and the `spite.functions` that belongs to it, for Windows on x64,
you can build the current compiler from its source. You need no C compiler, linker or other tool.

```bash
gh repo clone mortaro/spite
# put spite.exe and spite.functions in spite/compiler/.spite/
bash spite/compiler/scripts/bootstrap.sh
```

The script builds the compiler with the one you have, and again with the result, until two builds are the same bytes. Then it
installs the new one in `spite/compiler/.spite/`. Put that folder on your `PATH`. An old compiler may be too old for today's
source, so start from a recent one. [The compiler's own pages](../compiler/documentation/README.md#build-it) say more.

The compiler runs on Windows. The programs it builds run on Windows, or on Linux with
`--target-operating-system=linux` ([compiler.md](compiler.md#linux-builds)).

---

Next: [Write it plainly](write_it_plainly.md), why you write the plain program and the compiler decides how it runs.
