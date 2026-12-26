# `Range`

A range is all the numbers from one to another, both ends included. It only remembers its two ends and the step, so a range of a million
numbers takes no more room than one of three.

```gdscript title=stairs/stairs.spite entry
uses console = Console()

func Stairs() {
    (1..3).each(climb)
    var evens = Range(0, 10, 2)
    var listed = evens.to_list()
    console.print(listed, evens.count)
}

func climb(step: Integer) {
    console.print("step", step)
}
```
```output
step 1
step 2
step 3
[0, 2, 4, 6, 8, 10] 6
```

## Make one

| Write | You get |
|---|---|
| `1..3` | 1, 2 and 3 |
| `0..names.count - 1` | every place in a list. For an empty list the range is empty too |
| `1.0..2.5` | 1 and 2, as decimals |
| `Range(0, 10, 5)` | 0, 5 and 10. The last number is the step |
| `Range(3, 1, -1)` | 3, 2 and 1. To count down, the step is negative |

`3..1` is empty, because it counts up. A step of 0 **stops the program**.

## Look at it

| Write | You get |
|---|---|
| `range.from`, `range.to`, `range.step` | what it was made with |
| `range.count` | how many numbers it has. **Stops the program** if that doesn't fit into an `Integer` |
| `range.is_empty` | whether it has none |
| `range.first`, `range.last` | the number at that end, or `null` if it is empty. `Range(0, 9, 5)` ends with 5 |
| `range.contains(4)` | whether that number is one of them |
| `range.sum` | all of them added up. 0 for an empty one |
| `range.reversed()` | a range with the same numbers from the other end |
| `range.to_list()` | a list of them |

```gdscript title=every_fifth/every_fifth.spite entry
uses console = Console()

func EveryFifth() {
    var range = Range(0, 9, 5)
    console.print(range.from, range.to, range.step, range.count)
    console.print(range.first, range.last, range.is_empty, range.sum)
    var has_five = range.contains(5)
    var has_nine = range.contains(9)
    console.print(has_five, has_nine)
    var nothing = 3..1
    console.print(nothing.is_empty, nothing.first, nothing.sum)
}
```
```output
0 9 5 2
0 5 false 5
true false
true null 0
```

## Use each number

These work as they do for [a list](list.md#do-something-with-each-one).

| Write | It does |
|---|---|
| `range.each(show)` | calls `show(number)` for each |
| `range.each_with_index(show)` | calls `show(number, place)` for each |
| `range.map(square)` | a list of what `square(number)` answered |
| `range.map_with_index(numbered)` | the same, with `numbered(number, place)` |
| `range.filter(is_prime)` | a list of those for which it answers `true` |
| `range.count_where(is_prime)` | how many those are |
| `range.find(is_prime)` | the first of them, or `null` |
| `range.any(is_prime)` | whether there is one |
| `range.all(is_prime)` | whether it is true for each. `true` for an empty range |

```gdscript title=square_numbers/square_numbers.spite entry
uses console = Console()

func SquareNumbers() {
    var squares = (1..5).map(square)
    var total = (1..5).sum
    var countdown = (1..5).reversed().to_list()
    console.print(squares, total, countdown)
}

func square(number: Integer): Integer {
    return number * number
}
```
```output
[1, 4, 9, 16, 25] 15 [5, 4, 3, 2, 1]
```

```gdscript title=even_numbers/even_numbers.spite entry
uses console = Console()

func EvenNumbers() {
    var range = 5..8
    range.each_with_index(show)
    var evens = range.filter(is_even)
    var even_count = range.count_where(is_even)
    var first_even = range.find(is_even)
    console.print(evens, even_count, first_even)
    var any_even = range.any(is_even)
    var all_even = range.all(is_even)
    var sums = range.map_with_index(with_its_place)
    console.print(any_even, all_even, sums)
}

func show(number: Integer, place: Integer) {
    console.print("place", place, "holds", number)
}

func is_even(number: Integer): Boolean {
    return number % 2 == 0
}

func with_its_place(number: Integer, place: Integer): Integer {
    return number + place
}
```
```output
place 0 holds 5
place 1 holds 6
place 2 holds 7
place 3 holds 8
[6, 8] 2 6
true false [5, 7, 9, 11]
```
