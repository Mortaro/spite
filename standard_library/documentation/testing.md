# `Test`

`Test` runs your tests: the functions whose names start with `test_`. You rarely write it yourself, since `spite --test` runs the tests of the program
in this folder with it. [testing.md](../../documentation/testing.md) of the language says how to write tests, where to put them and how to run one of them.

Write `Test` when a program should run tests on its own, such as those of one folder:

```gdscript title=price_tests/checks/prices.spite
func test_half_of_ten_is_five() {
    var half = 10 / 2
    crash half == 5
}
```
```gdscript title=price_tests/price_tests.spite entry
func PriceTests() {
    var tester = Test(Checks)
    tester.run()
}
```
```output
pass PriceTests.Checks.Prices.test_half_of_ten_is_five
1 tests, 1 passed, 0 failed
```

| Write | It does |
|---|---|
| `Test(Checks)` | takes a folder with tests, by its name |
| `tester.run()` | runs every test in the folder and in the folders below it, prints a line for each and then how many passed. If one failed, or if there was none, it ends the program with status 1 |

Each test runs in a process of its own, so one that stops doesn't take the others along, and none sees what another did. A run therefore takes
longer than the tests themselves.

With `spite --test`, what such a program ran itself doesn't run a second time, and `--test=name` runs only what it names here, too.

# `Benchmark`

Runs a function once and measures how long it took.

```gdscript title=time_benchmark/time_benchmark.spite entry
uses console = Console()

func TimeBenchmark() {
    var benchmark = Benchmark(sum_to_a_million)
    console.print("sum", benchmark.answer)
    var took = benchmark.duration
    console.print("measured:", not took.is_negative)
}

func sum_to_a_million(): Long {
    var total: Long = 0
    var index = 0
    while index < 1000000 {
        total = total + index
        index = index + 1
    }
    return total
}
```
```output
sum 499999500000
measured: true
```

| Write | You get |
|---|---|
| `Benchmark(work)` | runs the function, now. It can't take anything |
| `benchmark.answer` | what it returned |
| `benchmark.duration` | how long it took, a [`Duration`](time.md) |

One run says little about something quick. Let the function do its work a few thousand times, and build with `--release` before you believe a
number.
