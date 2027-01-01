# Testing

A test is a function whose name starts with `test_`. It does something and uses `crash` to say what has to be true:

```gdscript piece
func test_append_and_prepend_keep_order() {
    var numbers = [2, 3]
    numbers.append(4)
    numbers.prepend(1)
    crash numbers.count == 4
    crash numbers[0] == 1
    crash numbers.last == 4
}
```

If one of them is wrong, the test stops there and [reports](failure.md#what-a-crash-reports) the file, the line and the values. There is nothing to register
and no other statement to learn.

## Run the tests of a program

`spite --test` builds the program of this folder, starts it, and then runs its tests. A test program is a program like any other. It can
stand beside the one it tests:

```text
shop/
    shop.spite              the program
    cart.spite
tests/
    tests.spite             the test program
    prices/
        cart_tests.spite
spite/
    string.spite            what both change in the library
```

`tests.spite` loads what it tests:

```gdscript piece
func Tests() {
    load "../spite"
    load "../shop"
}
```

`cart_tests.spite` holds the tests of the cart:

```gdscript piece
var cart = Cart()

func test_a_new_cart_is_free() {
    crash cart.total == 0
}
```
```bash
$ cd tests
$ spite --test
pass Tests.Prices.CartTests.test_a_new_cart_is_free
1 tests, 1 passed, 0 failed
```

These places are a habit, not a rule. A program can hold its tests itself, and the folders can have any name. The
[`spite` folder](packages.md#the-spite-folder-beside-the-program) is only there when you change the library.

- **The constructor of the program runs first.** There it loads what it tests, and prepares what all tests need. It runs again for each test, since
  [every test has a process of its own](#each-test-runs-on-its-own). A program that only has tests needs none.
- **The tests are the functions named `test`, or `test_` and something**, in every class of the program. A test has no parameters.
- **The tests of a loaded program run only when you [name them](#run-some-of-the-tests).** `load "../shop"` doesn't start the shop's entry class either.
- **The command ends after one run**, with status 1 if a test failed and with 0 if none did. If the program has no test, it says so and ends with
  status 1. A `program.exit(0)` that ends the program before its tests, in its constructor or in the constructor of a test class, fails in the
  same way. A program with many hundred tests is compiled in several parts at once, as many as the processors and the memory of the computer allow, and runs as
  one. `--release` runs the tests in a [release build](compiler.md#development-and-release-builds).

### Read the library once for the program and its tests

A program and its tests are two programs, and each keeps a cache of its own. Name one folder for both, and the library and every file they share are read once:

```bash
cd shop
spite --cache-path=D:/caches/spite

cd ../tests
spite --test --cache-path=D:/caches/spite
```

To type it never again, set `CACHE_PATH` in your environment. [The cache](compiler.md#the-content-cache) never changes a result, only how long a build takes.

## Run some of the tests

Name a folder, a class or one test after `--test=`:

| Command | Runs |
|---|---|
| `spite --test` | every test of the program in this folder |
| `spite --test=Tests.Prices` | the tests in that folder and below it |
| `spite --test=CartTests` | the tests of that class |
| `spite --test=test_a_new_cart_is_free` | that test |
| `spite --test=Shop.Tests` | the tests in the folder `tests` of the loaded program `shop` |

The front of a name can be left out. If what is left fits several places, all of them run and a `note:` names them. If it fits none, that's an error
that names the closest ones. Only what these tests use is compiled, so the command is quick in a large program too, but it doesn't tell a mistake in
any other class. Once a test passes, run them all again, since a fix can break something else.

## Each test gets a new object

A test runs on a new object of its class. So the constructor prepares what all tests of the class need, and it has no parameters itself. A test in a
[generic class](metaprogramming.md#generics-and-codegen-values-) is skipped, and reported as skipped, since nobody says for which type it should run: test the class from outside, with a
type you choose.

The constructor of a test class can look like this:

```gdscript title=test_setup/bank/account.spite
var balance = 0

func deposit(amount: Integer) {
    balance = balance + amount
}

func withdraw(amount: Integer) {
    balance = balance - amount
}
```
```gdscript title=test_setup/bank/account_tests.spite
var account = Account()

func AccountTests() {
    account.deposit(100)
}

func test_withdraws() {
    account.withdraw(30)
    crash account.balance == 70
}

func test_starts_from_its_own_setup() {
    crash account.balance == 100
}
```
```gdscript title=test_setup/test_setup.spite entry
func TestSetup() {
    var tester = Test(Bank)
    tester.run()
}
```
```output
pass TestSetup.Bank.AccountTests.test_withdraws
pass TestSetup.Bank.AccountTests.test_starts_from_its_own_setup
2 tests, 2 passed, 0 failed
```

A test in the entry class runs on the object that the program was started with.

## Each test runs on its own

Every test runs in a process of its own. No test sees what another one did, not even in a singleton, and the others go on when one fails. What a test prints is
shown under its line. When you expect two pieces where there are three:

```text
pass TestPackage.Checks.TextTests.test_trim_removes_the_spaces_around_text
fail TestPackage.Checks.TextTests.test_split_keeps_empty_pieces
    spite: the program stopped at test_package/checks/text_tests.spite:8 in TestPackage.Checks.TextTests.test_split_keeps_empty_pieces, site 4205b4ca (pieces.count=3)
    spite.frame	test_package/checks/text_tests.spite:8	TestPackage.Checks.TextTests	test_split_keeps_empty_pieces
    spite.frame	test_package/test_package.spite:3	TestPackage	TestPackage
2 tests, 1 passed, 1 failed
```

The test says `pieces.count == 2` and the report says `pieces.count=3`. To look around while a program runs, [send it lines](repl.md#remote---repl-port).

A run starts as many tests at once as the processors and the memory allow, learns from each test that ends how much the next one may take, and shares the
computer with the other runs and compiles on it, so there is nothing to set and no order to choose. A test that the system stopped because memory ran out
beside others runs once more alone, and a line under it says so.

## A test never waits for a sleep

A test that sleeps for an hour is done at once. The time of the test jumps to where the sleep ends, and the clock has moved on by exactly that hour:

```gdscript piece
func test_a_ticket_runs_out() {
    var started = clock.elapsed()
    var an_hour = Duration(1, 'hours')
    program.sleep(an_hour)
    crash clock.elapsed() - started >= an_hour
}
```

`clock.now()` moves on too. Of [calls that wait at the same time](concurrency.md#a-wait-in-a-frame-does-not-hold-the-frame) the one that sleeps the shortest still
wakes first.

A test that has to do with something outside it waits for real, since nobody else's time jumps. From the moment it makes a `Process`, a `Window` or a
`ForeignCallback`, opens a connection or a server, watches a folder, writes or locks a file, or loads a library of its own, every sleep takes as long as it
says. So does a sleep while work of the same test still runs on another thread. The program itself, built without `--test`, always sleeps as written.

## Every way through a test reaches a `crash`

A test that ends without a `crash` passes and has checked nothing. So that is an error:

```gdscript piece
func test_the_price_is_kept() {
    var price = prices["apple"]
    fallback price
    crash price > 0
}
```

If there is no apple, the `fallback` lets the test end, and nobody hears that the price is missing. Write `crash price` there. A `program.exit()` before the
first `crash` is an error for the same reason. A `crash` counts wherever the
test always comes by: also in a function that the test always calls, but not in a loop that may run zero times, unless there is another one outside of it.

**To skip a test on some systems**, start it with a `fallback` that is decided while compiling:

```gdscript piece
uses build = Build()

func test_only_on_linux() {
    fallback build.target_operating_system == "linux"
    var lines = read_the_mounted_folders()
    crash not lines.is_empty
}
```

On Windows the test isn't started, and it counts as skipped, not as passed:

```text
skip Tests.SystemTests.test_only_on_linux (system_tests.spite:4)
5 tests, 4 passed, 0 failed, 1 skipped
```

In the same way, `fallback not build.development` keeps a test of speed or memory for `spite --test --release`: a development build is made
to change while it runs, not to be fast.

Skip only what one system alone has, such as one of its libraries. A test of something every system has runs on every
system, with one expected result.

## Run tests from a program

A program can also run tests by itself, with [`Test`](../standard_library/documentation/testing.md):

```gdscript title=test_package/checks/text_tests.spite
func test_trim_removes_the_spaces_around_text() {
    var trimmed = "  spite  ".trimmed
    crash trimmed == "spite"
}

func test_split_keeps_empty_pieces() {
    var pieces = "a,,b".split(",")
    crash pieces.count == 3
}
```
```gdscript title=test_package/test_package.spite entry
func TestPackage() {
    var tester = Test(Checks)
    tester.run()
}
```
```output
pass TestPackage.Checks.TextTests.test_trim_removes_the_spaces_around_text
pass TestPackage.Checks.TextTests.test_split_keeps_empty_pieces
2 tests, 2 passed, 0 failed
```

`Test(Checks)` takes the class of a folder. `run()` runs every test in it and in the folders below. A path such as `Test(Shop.Tools)` picks one folder, and
`Test(Pkg.Tests)` the folder `tests` of a loaded package. The entry class is no folder, so its own tests are not among them.

With `spite --test` such a program does what it always does, and then come the tests that it didn't run itself.

## A number a test expects

A number elsewhere in your code [needs a name](style.md#a-number-gets-a-name). In the `crash` of a test it doesn't, since it is the answer that you expect:

```gdscript piece
func test_a_thousand_and_one_is_counted() {
    var thousand = 1000
    var counted = thousand + 1
    crash counted == 1001
    crash counted > 999
}
```

## Why tests that crash are the best tests

- **A test stops at the first wrong fact**, so one mistake gives one report and not forty.
- **You only write the fact.** The compiler writes the message, and it can't be out of date.
- **It is the same `crash` as in the program.** Every one in your program is checked as well whenever a test runs through it.
- **You need fewer of them.** A forgotten `null`, a missing case or a wrong type is [an error before anything runs](proofs.md).

---

Next: [Optimisations the compiler makes on its own](optimizations.md), what the compiler does to make a program faster and smaller without being asked.
