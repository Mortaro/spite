# The tests

Every test of Spite stands in this folder. Its groups move here from [`specification`](../specification/README.md) one by one
(mortaro/spite#1689).

## Run them

```bash
$ cd tests
$ spite --test
```

That builds the compiler of this repository and tests it. `spite --test=UnionTests` runs one group, and
`spite --test=test_union_declared_with_equals` one test ([testing](../documentation/testing.md#run-some-of-the-tests)).

To test a compiler that is built already, name it in `SPITE_COMPILER`.

## Where things stand

```text
tests/
    tests.spite                 builds the compiler before the tests run
    compiled.spite              what a test asks a compiled program
    unions/
        union_tests.spite       the tests about unions
        .programs/              the small programs they compile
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
