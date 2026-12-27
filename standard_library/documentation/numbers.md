# `Integer`, `Long`, `Short`, `Tiny`, `Byte`, `UnsignedShort`, `UnsignedInteger`, `UnsignedLong`

These are the whole numbers. Take `Integer` unless you have a reason not to: it is what you get when you write `12`. The others are for
bigger numbers, for bytes, and for lists of millions.

```gdscript title=pages_needed/pages_needed.spite entry
uses console = Console()

func PagesNeeded() {
    var photos = 25
    var pages = photos.divided_rounding_up(4)
    console.print(pages, "pages, the last one with", photos % 4)
    var typed = " 30 "
    var asked: Integer? = typed
    if asked.class == Integer {
        var allowed = asked.minimum(20)
        console.print("at most 20:", allowed)
    }
}
```
```output
7 pages, the last one with 1
at most 20: 20
```

| Class | From | To |
|---|---|---|
| `Tiny` | -128 | 127 |
| `Byte` | 0 | 255 |
| `Short` | -32768 | 32767 |
| `UnsignedShort` | 0 | 65535 |
| `Integer` | -2147483648 | 2147483647 |
| `UnsignedInteger` | 0 | 4294967295 |
| `Long` | -9223372036854775808 | 9223372036854775807 |
| `UnsignedLong` | 0 | 18446744073709551615 |

`Integer.Largest()` and `Integer.Smallest()` are the two ends, and every number class has them.

How one kind of number becomes another is part of the language
([values_and_types.md](../../documentation/values_and_types.md#numeric-types-and-the-casting-rule)).

## Read one from a text

`var age: Integer? = typed` reads the number in a text. It is `null` if the text isn't one or if it doesn't fit. Spaces around it and a `+`
or `-` before it are fine, anything else isn't: `"30 cm"` is `null`.

From [`Json`](json.md) it works the same way. A number there has to be whole.

## Write in hexadecimal

`a.hexadecimal()` is the number in base 16, in lowercase and without a `0x` in front: `255` gives `ff` and `0` gives `0`. A
minus sign comes first, as in decimal: `-255` gives `-ff`. The smallest number is written too: `Integer.Smallest()` gives
`-80000000`. No number stops the program. It is a function with `()`,
since it builds a text.

## Calculate

| Write | You get |
|---|---|
| `a + b`, `a - b`, `a * b` | the result. **Stops the program** if it doesn't fit |
| `a / b` | how often `b` fits into `a`, without the rest: `7 / 2` is 3 and `-7 / 2` is -3. **Stops the program** if `b` is 0 |
| `a % b` | the rest: `7 % 2` is 1 and `-7 % 2` is -1. **Stops the program** if `b` is 0 |
| `-a` | the same below zero |
| `count.divided_rounding_up(10)` | how many tens it takes for all of them. Only an `Integer` has it. **Stops the program** for 0 |
| `a.absolute` | without the sign. **Stops the program** for the smallest number, which has no counterpart |
| `a.minimum(b)`, `a.maximum(b)` | the smaller one, the larger one |
| `a.clamp(0, 100)` | `a`, but at least 0 and at most 100 |
| `a == b`, `a < b`, `a > b` | whether it is so |

When you want a number to start over at the other end instead of stopping the program, as a checksum does, say so:

| Write | You get |
|---|---|
| `a.wrapping_sum(b)` | `a + b`, starting over when it doesn't fit |
| `a.wrapping_subtract(b)` | the same for `a - b` |
| `a.wrapping_multiply(b)` | the same for `a * b` |

```gdscript title=low_battery/low_battery.spite entry
uses console = Console()

var full = 100

func LowBattery() {
    var charge = full + 30
    var change = -7
    var shown = charge.clamp(0, full)
    var larger = charge.maximum(full)
    console.print(shown, larger, change.absolute, -change)
    console.print(change / 2, change % 2)
    var largest = Integer.Largest()
    var after = largest.wrapping_sum(1)
    var before = after.wrapping_subtract(1)
    var product = largest.wrapping_multiply(2)
    var smallest = Integer.Smallest()
    console.print(after == smallest, before == largest, product)
}
```
```output
100 130 7 7
-3 -1
true true -2
```

```gdscript title=growing_money/growing_money.spite entry
uses console = Console()

func GrowingMoney() {
    var one = 1.0
    var three = 3.0
    var ten = 10.0
    var zero = 0.0
    var cube = three.power(three)
    console.print(cube, ten.logarithm_base_10, zero.exponential, one.logarithm, three.negated)
    var eight = 8.0
    console.print(eight.logarithm_base_2, eight % three)
    var price = 2.5
    console.print(price.ceiling, price.floor)
}
```
```output
27 1 1 0 -3
3 2
3 2
```

## Look at the bits

| Write | You get |
|---|---|
| `a.bits_and(b)` | the bits that both have |
| `a.bits_or(b)` | the bits that at least one has |
| `a.bits_exclusive_or(b)` | the bits that only one has |
| `a.bits_inverted` | each bit turned around |
| `a.shifted_left(3)` | the bits moved up by three places, with zeros coming in. A negative count **stops the program** |
| `a.shifted_right(3)` | the bits moved down by three places. A negative number stays negative. A negative count **stops the program** |
| `a.one_bits` | how many bits are 1 |
| `a.leading_zero_count` | how many zeros stand before the highest 1 |
| `a.trailing_zero_count` | how many zeros stand after the lowest 1 |

Moving by as many places as there are bits, or more, leaves 0, or -1 when a negative number moves down. Moving by a negative number of
places **stops the program**.

The same bits can be read as another class of the same size:

| Write | On | You get |
|---|---|---|
| `a.bits_as_unsigned` | `Tiny`, `Short`, `Integer`, `Long` | the class that is never negative |
| `a.bits_as_signed` | `Byte`, `UnsignedShort`, `UnsignedInteger`, `UnsignedLong` | the class with negative numbers |
| `a.bits_as_float` | `UnsignedInteger` | the `Float` with these bits |
| `a.bits_as_double` | `Long`, `UnsignedLong` | the `Double` with these bits |
| `a.half_precision_to_float()` | `UnsignedShort` | the `Float` that a graphics card packed into 16 bits |

```gdscript title=door_bits/door_bits.spite entry
uses console = Console()

func DoorBits() {
    var open = 12
    var locked = 10
    var both = open.bits_and(locked)
    var either = open.bits_or(locked)
    var one = open.bits_exclusive_or(locked)
    console.print(both, either, one, open.bits_inverted)
    var up = open.shifted_left(3)
    var down = open.shifted_right(3)
    console.print(up, down)
    console.print(open.one_bits, open.leading_zero_count, open.trailing_zero_count)
    var below = -1
    var unsigned = below.bits_as_unsigned
    console.print(unsigned, unsigned.bits_as_signed)
    var half = 0.5
    var double: Double = 0.5
    console.print(half.bits.bits_as_float, double.bits.bits_as_double)
}
```
```output
8 14 6 -13
96 1
2 28 2
4294967295 -1
0.5 0.5
```

# `Float`, `Double`

These are the numbers with a point. `Float` is what you get when you write `2.5`. It keeps about 7 digits and is enough for games and
drawings. `Double` keeps about 16, for sums that go on for long and for large numbers with a fraction.

```gdscript title=circle_area/circle_area.spite entry
uses console = Console()

func CircleArea() {
    var radius: Double = 1.5
    var area = Double.Pi() * radius * radius
    console.print(area, area.rounded)
    var half = 2.5
    var below = -2.5
    console.print(half.rounded, below.rounded, below.floor, below.truncated)
}
```
```output
7.0685834705770345 7
3 -3 -3 -2
```

They never stop the program. Something that has no answer is *not a number*: the root of -1, or 0 divided by 0. Something that is too
large, or divided by 0, is infinity. Both go on through everything you calculate with them, so ask at the end.

From a text, `var weight: Float? = typed` takes `2.5`, `-3` and `1.5e3`, with spaces around them. `null` if it isn't a number.

## Calculate

| Write | You get |
|---|---|
| `a + b`, `a - b`, `a * b`, `a / b` | the result |
| `a % b` | what is left after taking `b` away as often as it goes |
| `a.negated`, `-a` | the same with the other sign |
| `a.absolute` | without the sign |
| `a.minimum(b)`, `a.maximum(b)` | the smaller one, the larger one |
| `a.clamp(0.0, 1.0)` | `a`, but at least 0 and at most 1 |
| `a.square_root` | the square root |
| `a.power(3.0)` | `a` to the power of 3 |
| `a.exponential` | e to the power of `a` |
| `a.logarithm`, `a.logarithm_base_2`, `a.logarithm_base_10` | the power that e, 2 or 10 needs to become `a` |
| `a == b`, `a < b`, `a > b` | whether it is so. Not a number equals nothing, not even itself |

Two results that should be the same often differ in the last digit. So don't compare them with `==`, but ask how far apart they are:
`(a - b).absolute < 0.001`.

## Round

| Write | 2.5 | -2.5 |
|---|---|---|
| `a.floor`: down | 2 | -3 |
| `a.ceiling`: up | 3 | -2 |
| `a.truncated`: without the digits after the point | 2 | -2 |
| `a.rounded`: to the nearest, a half away from 0 | 3 | -3 |

The result is still a number with a point. For a whole one, write `var whole: Integer? = a.rounded`. That is `null` if it doesn't fit.

## Angles

A `Float` isn't an angle. Make it one with [`Radians` or `Degrees`](vectors.md), which have a sine, a cosine and a tangent. The other way
around, from a number to an angle:

| Write | You get |
|---|---|
| `a.arc_sine()`, `a.arc_cosine()` | the angle with this sine or cosine. Not a number if `a` is below -1 or above 1 |
| `a.arc_tangent()` | the angle with this tangent |
| `rise.arc_tangent_over(run)` | the direction from (0, 0) to a point that is `run` to the right and `rise` up, all the way around. 0 for (0, 0) |

On a `Float` they answer `Radians`. A `Double` gives a plain `Double` in radians, and is read without the brackets: `a.arc_sine`. A `Double` also has `a.sine`, `a.cosine` and `a.tangent`,
which take it as radians.

```gdscript title=ramp_angle/ramp_angle.spite entry
uses console = Console()

func RampAngle() {
    var half = 0.5
    var one = 1.0
    var sine: Degrees? = half.arc_sine()
    var cosine: Degrees? = half.arc_cosine()
    var tangent: Degrees? = one.arc_tangent()
    var left_and_up: Degrees? = one.arc_tangent_over(-1.0)
    console.print(sine, cosine, tangent, left_and_up)
    var turn: Double = 0.0
    console.print(turn.sine, turn.cosine, turn.tangent, turn.arc_sine)
}
```
```output
30 60 45 135
0 1 0 0
```

## Only on a `Float`

| Write | You get |
|---|---|
| `a.linear_interpolate(b, 0.25)` | what lies a quarter of the way from `a` to `b` |
| `a.distance_to(b)` | how far apart they are |
| `a.sign` | 1, -1, or 0 for 0 |
| `a.to_half_precision()` | an `UnsignedShort` with the number packed into 16 bits, for a graphics card |

```gdscript title=halfway_there/halfway_there.spite entry
uses console = Console()

func HalfwayThere() {
    var start = 2.0
    var end = -6.0
    var quarter = start.linear_interpolate(end, 0.25)
    var distance = start.distance_to(end)
    console.print(quarter, distance, start.sign, end.sign)
}
```
```output
0 8 1 -1
```

### Half precision

Graphics cards often take numbers of 16 bits. They keep about three digits, and the largest is 65504. Anything above becomes infinity.

```gdscript title=half_precision_basics/half_precision_basics.spite entry
uses console = Console()

func HalfPrecisionBasics() {
    var tenth = 0.1
    var packed = tenth.to_half_precision()
    var unpacked = packed.half_precision_to_float()
    var huge = 100000.0
    var one = 1.0
    console.print("{packed} {unpacked} {huge.to_half_precision()} {one.bits}")
}
```
```output
11878 0.099975586 31744 1065353216
```

## Special numbers

Written with the class: `Float.Pi()` or `Double.Pi()`.

| Write | You get |
|---|---|
| `Float.Pi()`, `Float.Tau()` | half a turn and a whole turn in radians |
| `Float.EulerNumber()` | e |
| `Float.Infinity()` | larger than every number |
| `Float.NotANumber()` | what 0 divided by 0 gives |
| `Float.Largest()`, `Float.Smallest()` | the largest there is, and the same below zero |

| Write | You get |
|---|---|
| `a.is_not_a_number` | whether it isn't a number |
| `a.is_infinite` | whether it is infinity, on either side |
| `a.is_finite` | whether it is neither of these |
| `a.bits` | its bits: an `UnsignedInteger` for a `Float`, a `Long` for a `Double` |

```gdscript title=no_answer/no_answer.spite entry
uses console = Console()

func NoAnswer() {
    var below = -1.0
    var root = below.square_root
    console.print(root.is_not_a_number, root.is_finite, root == root)
    var none = 0.0
    var endless = below / none
    console.print(endless.is_infinite, endless.is_finite)
    var pi = Float.Pi()
    var tau = Float.Tau()
    var euler_number = Float.EulerNumber()
    console.print(pi, tau, euler_number)
    var infinity = Float.Infinity()
    var largest = Float.Largest()
    var smallest = Float.Smallest()
    console.print(infinity > largest, smallest == -largest)
}
```
```output
true false false
true false
3.1415927 6.2831855 2.7182817
true true
```

# `Boolean`

`true` or `false`. You get one from a comparison, and combine them with `and`, `or` and `not`
([control_flow.md](../../documentation/control_flow.md)). `a == b` asks whether two are the same.

Where a condition is expected, other values become one: a number is `true` unless it is 0, a text or a list unless it is empty, and `null` is
`false`. From [`Json`](json.md), only `true` and `false` themselves become a `Boolean`. Anything else is `null`, the text `"false"` too.
