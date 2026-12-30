# The tests

Every test of Spite stands in this folder. Its groups move here from [`specification`](../specification/README.md) one by one
(mortaro/spite#1689).

## Run them

Build the compiler of this repository, and let that one run the tests:

```bash
$ cd compiler/compiler
$ spite --release --build --standard-library-path=../../standard_library
$ cd ../../tests
$ ../compiler/compiler/.spite/build/compiler --test --standard-library-path=../standard_library
```

The `spite` in the second line is the installed one, and it only builds the new compiler. The new compiler then compiles and runs every test, with
the library of this repository. A plain `spite --test` in this folder would test the installed compiler instead.

That is a development build. The optimised build is another program, so before a pull request the tests run once more as a release:

```bash
$ ../compiler/compiler/.spite/build/compiler --test --release --standard-library-path=../standard_library
```

`--test=UnionTests` runs one group, and `--test=test_union_declared_with_equals` one test
([testing](../documentation/testing.md#run-some-of-the-tests)).

## Where things stand

```text
tests/
    tests.spite                 the program the tests belong to
    compiled.spite              what a test asks a compiled program
    unions/
        union_tests.spite       the tests about unions
        .programs/              the small programs they compile
    constructors/
        classes_implicit_constructor/
            classes_implicit_constructor.spite    one test
            member.spite                          the class it needs
```

The dot in `.programs` keeps the compiler from reading them as a part of the tests: many of them are wrong on purpose.

## A test that compiles a program

```gdscript piece
func test_union_declared_with_equals() {
    var program = Compiled("unions", "union_declared_with_equals")
    crash program.is_refused(["union_declared_with_equals.spite:1: error: expected an opening brace and found '='"])
}
```

`is_refused` compiles the program and is true if the compiler refuses it with exactly these lines, in any order. `is_healed` is for a program
that compiles once the compiler has fixed it. `...` in a line stands for anything. When the answer is another one, the test shows it.

A test works on a copy, so the program itself is never changed.

## A test that runs a program

Most tests ask from inside. Some can't: the program has to stop, reads the console, takes flags, reloads itself, or is asked about its own optimised code. Such a program stands in
`.programs/` too, and its test starts it:

```gdscript
func test_a_basket_takes_no_negative_count() {
    var program = Started("numbers", "a_basket_takes_no_negative_count")
    program.flags = ["--debug-memory"]
    program.arguments = ["--count=-3"]
    crash program.stops(["spite: a count can't be negative, at a_basket_takes_no_negative_count/basket.spite:4 in Basket.add"])
}
```

`answers` wants a program that runs to its end, `stops` one that doesn't. Both compare what it prints, line by line, and `...` stands for any text. A line `allocations: A frees: A` wants as many
objects freed as made, whatever the number. The program must compile without a word,
or with exactly the lines in `program.fixes`.
What it reads from the console stands in its `input.txt`. It runs in its own folder, so a path in it starts there.

## A test of the language or the library

Most tests need no program of their own. A test is a function whose name begins with `test_`, and it crashes when an answer is wrong:

```gdscript piece
func test_classes_implicit_constructor() {
    var member = Member()
    crash member.name == "guest"
    crash member.level == 1
    crash member.active
}
```

It stands in `tests/TOPIC/NAME/NAME.spite`, with the classes it needs beside it. No test prints what it found, and none compares a text file.

Make the expected value wrong once and run the test. If it still passes, it tests nothing.

### What the compiler says

These lines don't count: how many errors there are, what was formatted or fetched, and an error that a later fix took back.

### A program the compiler rewrites

```gdscript piece
crash program.is_changed("shop.spite", ["- var first = ages.get_at(\"ann\")", "+ var first = ages[\"ann\"]"])
```

`-` is a line that went and `+` one that came. Every change has to be named, and `[]` says that nothing changed.

### A fixed program is compiled again

What the compiler wrote has to compile as it stands: a second round may fix nothing more and find no new mistake. `is_refused` and
`is_healed` check that by themselves.

### A program beside its `spite` folder

A program that changes the library stands one folder deeper, `.programs/shop/shop/shop.spite`, with `.programs/shop/spite` beside it.
