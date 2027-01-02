# Values and types

You declare a variable with `var`, and it takes the type of what you give it:

```gdscript piece
var count = 3
var speed = 2.5
var name = "Ada"
var target: Monster? = null
console.print(count, speed, name, target)
```

`count` is an `Integer`, `speed` a `Float` and `name` a `String`. `target` is a `Monster`, or nothing yet, and that has to be written.

This page goes through the types of values: numbers, text, values that may be missing, enums, unions and shapes, and how one becomes
another.

A `var` may be written again in the same block, and the new one may have another type. The new value is worked out while the old one is still
there:

```gdscript piece
var content = file.read_as_string()
fallback content != null
var content = content.trimmed
```

The first `content` is a `String?`, the second a `String`.

In an inner block, a `var` may take the name of a local, a parameter or an attribute until the block ends. It can't take the name of a
function.

## Numeric types and the casting rule

| Type | Bits | Holds |
|---|---|---|
| `Tiny`, `Short`, `Integer`, `Long` | 8, 16, 32, 64 | whole numbers |
| `Byte`, `UnsignedShort`, `UnsignedInteger`, `UnsignedLong` | 8, 16, 32, 64 | whole numbers that are never negative |
| `Float`, `Double` | 32, 64 | decimals |

A whole number written in the code is an `Integer`, a decimal a `Float`. One that is too big for an `Integer` needs its type: `var total: Long =
3000000000`. `_` may separate digits: `1_000_000`. There is no notation with an exponent: 2.5 thousand is `2_500.0`.

**There is no cast to write. The right side always becomes the type of the left side.** That is so in an assignment, an operation, an
argument (which becomes the parameter's type) and a `return`:

```gdscript title=casting_fixed/casting_fixed.spite entry
uses console = Console()

func CastingFixed() {
    var progress = 0
    console.print("mathematically true", -0.5 < progress)
    var price = 3.0
    var quantity = 2
    console.print("total", price * quantity)
}
```
```output
mathematically true true
total 6
```

When a value can't become the type its place wants, the error names both types. It never names one type on both
sides: two types that read alike are named by their whole paths, and when only the compiler's own typing tells them
apart, the error says that is a fault of the compiler.

```gdscript title=wider_comparison/wider_comparison.spite entry
uses console = Console()

var _past_a_byte = 262

func WiderComparison() {
    var encoded = Buffer()
    encoded.append(6)
    var written = encoded[0]
    var color_type = _past_a_byte
    console.print("same byte", color_type == written)
    var progress = 0
    console.print("mathematically true", -0.5 < progress)
}
```
```output
same byte false
mathematically true true
```

Two rules keep this from losing anything:

1. A number that may not fit [must be checked](#a-number-that-may-not-fit-is-narrowed).
2. In arithmetic, [the wider number comes first](#wider-arithmetic-goes-wider-operand-first).

### Arithmetic that does not fit halts

A number never silently becomes another one. When the result of `+`, `-` or `*` doesn't fit its type, the program stops and says where:

```text
spite: 'amount * factor' does not fit in an Integer (2000000000 * 2), at game/game.spite:17 in Game.scaled
```

So does dividing a whole number by zero. Use a wider type to have more room, `Long` for a total of `Integer`s. When you want the number to wrap
around, as in a hash, say so:

```gdscript title=numeric_overflow/numeric_overflow.spite entry
uses console = Console()

var _value_that_fits_a_byte = 200
var _large_hash: UnsignedInteger = 4000000000

func NumericOverflow() {
    var wide = _value_that_fits_a_byte
    var cut: Byte = wide
    console.print("fits", cut)
    var hash: UnsignedInteger = _large_hash
    hash = hash.wrapping_multiply(3)
    console.print("wraps to", hash)
}
```
```output
fits 200
wraps to 3410065408
```

```gdscript title=wrapping_by_name/wrapping_by_name.spite entry
uses console = Console()

var _hash_offset_basis: UnsignedLong = 1469598103934665603
var _hash_prime: UnsignedLong = 1099511628211

func WrappingByName() {
    var hash: UnsignedLong = _hash_offset_basis
    var text = "spite"
    var index = 0
    while index < text.length {
        var code: UnsignedLong? = text.byte_at(index)
        crash code != null
        var mixed = hash.bits_exclusive_or(code)
        hash = mixed.wrapping_multiply(_hash_prime)
        index = index + 1
    }
    console.print(hash)
}
```
```output
16868922117198771000
```

These checks are in every build, but the compiler leaves out each one it can prove isn't needed, for example for an index that stays below the
length of a list ([proofs.md](proofs.md#a-range-proves-arithmetic-fits)).
Each one that stays is a line `check that it fits` in [the optimised code](compiler.md#see-what-an-optimisation-did).

Decimals don't stop the program. `x / 0.0` is infinity, and the square root of `-1.0` is not a number. A decimal is printed with the fewest
digits that give the same value again, so `0.1` prints `0.1`.

### A short number is read with one operation

A text becomes the `Double` that is nearest to what is written, however long it is. For a short number, such as `7`, `1.5` or `-2.25e3`, that takes one
multiplication or division and makes no object. A long one is worked out digit by digit, with the same result.

A decimal's last bits aren't a promise. A loop over decimals may add them up in another order to be faster. A loop that compares decimals with
`==` keeps the order you wrote.

### A number that may not fit is narrowed

Where the compiler can't see that a number fits, put it into a `T?`. It is `null` when it doesn't fit:

```gdscript title=narrowing_a_cast/narrowing_a_cast.spite entry
uses console = Console()

var _reading = 3.75
var _count = 300

func NarrowingACast() {
    var reading = _reading
    var whole: Integer? = reading
    var count = _count
    var small: Tiny? = count
    console.print(whole, small)
}
```
```output
3 null
```

A decimal into a whole number loses its fraction, `3.75` becomes `3`, so it always needs a line of its own like this.

You don't need the `?` when the compiler can see that it fits, because it is written out or a condition says so:

```gdscript piece
if count >= smallest and count <= largest {
    var small: Tiny = count
}
```

A `?` behind which a number always fits is [taken out for you](self_healing.md), together with the check it needed.

A whole number becomes a decimal without a check. A very large one is rounded.

### The casts between numbers

| From | To | You get |
|---|---|---|
| a whole number | a type that holds all its values | the same number |
| a whole number | another whole type | the same number, or `null` when it doesn't fit |
| a whole number | a decimal | the nearest decimal. A `Float` is exact up to 2^24, a `Double` up to 2^53 |
| a `Float` | a `Double` | the same number |
| a decimal | a whole number | the part before the point, or `null` for infinity, not-a-number and what doesn't fit |
| a `Double` | a `Float` | the nearest `Float`, or `null` beyond the largest |

Each is a function of the class it gives, `func Tiny(from: Integer): Tiny?` for example, like
[any cast constructor](classes_and_files.md#a-cast-constructor).

### Wider arithmetic goes wider operand first

`count * total` is worked out in the type of `count`. If `total` has more bits, write it first:

```gdscript title=wider_first/wider_first.spite entry error
uses console = Console()

func WiderFirst() {
    var width = 65536
    var area: Long = 4294967296
    var scaled = width * area
    console.print(scaled)
}
```
```diagnostic
'width * area' is a multiplication in Integer, since arithmetic takes the left side's type, and the right side is a Long, which would be cut to fit: write the Long first ('area * width')
```

For `-`, `/` and `%` the order matters, so put the left side into a wider variable first. A number written in the code takes the type it is
used with, as long as it fits:

```gdscript title=constant_overflow/constant_overflow.spite entry error
uses console = Console()

func ConstantOverflow() {
    var pixels: Long = (65536 - 120) * 65536
    console.print(pixels)
}
```
```diagnostic
'(65536 - 120) * 65536' is 4287102976, which does not fit in an Integer, the type its arithmetic is done in, so it would wrap: write the number itself, 4287102976, which is a Long
```

This is an error only for numbers that you wrote. If the compiler knows a number because it made a copy of the function for one class, as in
`stage.functions.count * 1000` for each class of a list, the program is built, and stops there when the result doesn't fit.

In a comparison, too, the wider number stands on the left.

### Numbers are classes

`Integer`, `Float`, `Boolean` and the others are classes of the library, and a program can add functions to them like to
[any class](classes_and_files.md#reopening-a-class). `this` is the number:

```gdscript title=spite/integer.spite
func get_doubled(): Integer {
    return this * 2
}
```
```gdscript title=number_methods/number_methods.spite entry
uses console = Console()

func NumberMethods() {
    load "../spite"
    var count = 21
    var doubled = count.doubled
    var count_text: String = count
    console.print(doubled, count_text)
    var third: Double = 1.0 / 3.0
    var bits = third.bits
    console.print(third, bits)
}
```
```output
42 21
0.3333333333333333 4599676419421066581
```

This costs nothing. A number is still only its bytes.

### A number carries nothing but its value

So you can't add an attribute to a number class. Keep the value in a singleton and use that in the function.

### Bitwise functions

```gdscript title=bitwise_basics/bitwise_basics.spite entry
uses console = Console()

var _upper_four_bits_set: Byte = 240

func BitwiseBasics() {
    var flags = 12
    var mask = 10
    console.print("{flags.bits_and(mask)} {flags.bits_or(mask)} {flags.bits_exclusive_or(mask)}")
    var packed = flags.shifted_left(4).bits_or(3)
    console.print("{packed} {packed.shifted_right(4)} {packed.bits_and(15)}")
    var negative = -16
    var small: Byte = _upper_four_bits_set
    console.print("{negative.shifted_right(2)} {small.shifted_right(2)} {small.bits_inverted}")
    console.print("{flags.shifted_left(32)} {negative.shifted_right(40)} {small.one_bits}")
}
```
```output
8 14 6
195 12 3
-4 60 15
0 -1 4
```

All of them are in [numbers.md](../standard_library/documentation/numbers.md#look-at-the-bits). They take the place of `<<`, `&` and the
other symbols of C.

### Maths functions

```gdscript title=maths_basics/maths_basics.spite entry
uses console = Console()

func MathsBasics() {
    var side: Double = 2.0
    var diagonal = side.square_root
    console.print("{diagonal} {Float.Pi()} {Double.Pi()}")
    var speed = 7.5
    var capped = speed.clamp(0.0, 5.0)
    var ahead = speed.rounded
    var behind = -2.5
    console.print("{capped} {ahead} {behind.rounded} {behind.floor} {behind.absolute}")
    var negative = -1.0
    var root = negative.square_root
    console.print("{root} {root.is_not_a_number} {Integer.Largest()}")
}
```
```output
1.4142135623730951 3.1415927 3.141592653589793
5 8 -3 -3 2.5
nan true 2147483647
```

[numbers.md](../standard_library/documentation/numbers.md#float-double) has them all, and the special numbers such as `Float.Pi()`. `sine`, `cosine` and `tangent` are functions of
[an angle](../standard_library/documentation/vectors.md#radians-degrees) and of a `Double`.

They give the same bits on every system. A square root is `square_root`, not `sqrt`: no name is shortened.

### The last digits of a decimal

Don't rely on the last digits of a calculation with decimals. In a loop, the compiler may do a multiplication and an addition in one step, and may add up a sum in
another order, so that it can work on several numbers at once. The result then differs a little from the one you get by going through the numbers one by one. To
compare two results, ask whether they are close enough:

```gdscript piece
var difference = measured - expected
if difference.absolute < 0.001 { }
```

A loop that itself compares decimals with `==` or `!=` keeps every step in the order in which you wrote it.

### Named numbers

Give a number that means something a name, as a private attribute:

```gdscript piece
var _days_in_400_years = 146097

func whole_periods(days: Integer): Integer {
    return days / _days_in_400_years
}
```

Written directly in a function, a whole number of three or more digits is an error, unless it is a round one such as 1000 or 1024. Where a name
already stands beside the number, none is needed: `sword.width = 146`, or `width={146}` in a tag. The name costs nothing,
and neither does a number worked out from named ones: `var _days_in_800_years = _days_in_400_years * 2` runs as fast as the number written out.
[style.md](style.md#a-number-gets-a-name) has the rule in full.

### A number library declares the type it needs

`Number` is the [type](#inline-types-and-duck-typing) of everything that can be calculated with: all number classes, and classes of yours that have
the same functions. Use it to write a class once for all of them:

```gdscript title=number_type_doc/statistics.spite
generic $number_type: Measure

type Measure {
    greater_than: Function<Measure, Boolean>
}

func largest(values: List<$number_type>): $number_type {
    crash values[0].class == $number_type
    var best = values[0]
    var index = 1
    while index < values.count {
        if values[index] > best {
            best = values[index]
        }
        index = index + 1
    }
    return best
}

func mean(values: List<$number_type>): Double {
    var total: Double = 0.0
    var index = 0
    while index < values.count {
        total = total + values[index]
        index = index + 1
    }
    return total / values.count
}
```
```gdscript title=number_type_doc/describe.spite
generic $value_type

func get_kind(): String {
    if $value_type.satisfies_type(Number) {
        return "a number"
    }
    return "not a number"
}
```
```gdscript title=number_type_doc/number_type_doc.spite entry
uses console = Console()

func NumberTypeDoc() {
    var scores: List<Integer> = [4, 9, 2]
    var score_statistics = Statistics<Integer>()
    var best_score = score_statistics.largest(scores)
    var mean_score = score_statistics.mean(scores)
    console.print(best_score, mean_score)
    var weights: List<Float> = [0.5, 2.5]
    var weight_statistics = Statistics<Float>()
    var heaviest = weight_statistics.largest(weights)
    console.print(heaviest)
    var byte_kind = Describe<Byte>()
    var flag_kind = Describe<Boolean>()
    var byte_text = byte_kind.kind
    var flag_text = flag_kind.kind
    console.print(byte_text, flag_text)
}
```
```output
9 5
2.5
a number not a number
```

The class is compiled for each number class it is used with, so it is as fast as one written for `Integer`. `Statistics<Boolean>` is refused.

A value, a parameter and a list may also be typed `Number`, and then which class it holds is known only while the program runs. An operator on two such
values is the left one's own operator. A right side that class can take without cutting it is converted (an `Integer` into a `Long`, any whole number
into a `Float` or a `Double`); any other stops the program and names both classes.

`==` and `!=` never stop. Two numbers are equal when they are worth the same, whatever their classes and whichever stands left, and the answer
is exact: a `Long` of 9007199254740993 is not equal to a `Double` of 9007199254740992.0, which is all that number would be rounded to. Not-a-number
is equal to nothing. `contains` and `index_of` of a `List<Number>` find a number the same way.

### A literal says its own type

`0.0` is a `Float` and `0` an `Integer`, so neither needs a type beside it: `var grow = 0.0`, `Vector3(1.2, 1.3, 1.8)`. Write the type when it
says more: `var size: Long = 0`, `var maybe: Float? = 0.0`, `List<Integer>()`.

### A decimal is written with its point

Where a decimal is wanted, write the point: `speed * 2.0` when `speed` is a `Float`. So a reader always sees which it is.

### A written decimal is never cut

A number you write never loses its fraction without a word:

- `count = 3.9` and `show(3.9)`, where `count` and the parameter are whole numbers, are errors: write `3`, or make them decimals.
- `count = 3.0` is rewritten to `count = 3`.
- `[1, 2.5]` and `{"a": 1, "b": 2.5}` hold decimals, so `1` is rewritten to `1.0`.

A line that writes the type, `var count: Integer = 2.5`, keeps the part before the point: you asked for it there.

## `String`

```gdscript title=string_basics/string_basics.spite entry
uses console = Console()

func StringBasics() {
    var subject = "Spite"
    var greeting = "Hello, {subject}"
    console.print(greeting)
    var greeting_length = greeting.length
    console.print("length", greeting_length)
    var upper_case_greeting = greeting.upper_case
    console.print("upper", upper_case_greeting)
    var mentions_spite = greeting.contains("Spite")
    console.print("contains", mentions_spite)
    var parts = greeting.split(", ")
    var parts_count = parts.count
    console.print("parts count", parts_count)
    var joined_parts = parts.join(" - ")
    console.print("joined", joined_parts)
    var age: Integer = "42"
    console.print("parsed", age)
    var typed = "not a number"
    var not_a_number: Integer? = typed
    if not_a_number != null {
        console.print("parsed", not_a_number)
    } else {
        console.print("not a number")
    }
}
```
```output
Hello, Spite
length 12
upper HELLO, SPITE
contains true
parts count 2
joined Hello - Spite
parsed 42
not a number
```

A text never changes. Every function that seems to change one gives a new one. `==`, `<` and `>` compare what is written in them.

Put values into a text with `{ }`. Two variables can also be joined with `+`:

```gdscript title=direct_text/direct_text.spite entry
uses console = Console()

var label = ""

func DirectText() {
    var clicks = 3
    label = clicks
    var line = "clicks: {clicks}"
    console.print(label, line)
}
```
```output
3 clicks: 3
```

One character of a text is a `Rune`. `text[index]` gives the one that starts at that byte, or `null`
([text.md](../standard_library/documentation/text.md#rune)).

Adding to a text in a loop is fast. The compiler adds in place when nobody else holds the text:

```gdscript title=text_building/text_building.spite entry
uses console = Console()

func TextBuilding() {
    var line = "count:"
    var index = 0
    while index < 3 {
        line = "{line} {index}"
        index = index + 1
    }
    var before = line
    line = "{line} done"
    console.print(before)
    console.print(line)
}
```
```output
count: 0 1 2
count: 0 1 2 done
```

All functions of `String` are in [text.md](../standard_library/documentation/text.md).

**Text and numbers become each other.** Where a text is wanted, a number, a `Boolean` or an enum value becomes one by itself: `label.text =
clicks`. The other way may fail, so it gives a `T?`: `var age: Integer? = line`. A text written in the code is read while compiling, so `var
age: Integer = "42"` is fine and `var age: Integer = "x"` is an error.

### Text escapes

`\n` is a new line, `\t` a tab, `\r` a carriage return, `\\` a backslash, `\"` a double quote and `\{` a brace. Without the backslash, `{` starts a
value.

### Values in text

Any value can stand in the braces, one in each pair: anything after it is an error that names what is left over, since the
brace was most likely meant as text. A text that would be nothing but one value is the value itself: `clicks`, without quotes and braces.
If the value may be `null`, the braces stay, and `null` is shown as a text. They stay as well where the place takes something else than a text:
`var path: Path? = "{clicks}"`. With a call in it, the text can't be an argument, since a call never stands
inside another:

```gdscript title=lone_hole_error/lone_hole_error.spite entry error
uses console = Console()

func LoneHoleError() {
    var words = List<String>()
    words.append("{doubled(3)}")
    var shown = words.join(", ")
    console.print(shown)
}

func doubled(amount: Integer): Integer {
    return amount * 2
}
```
```diagnostic
'"{doubled(3)}"' is a text of one value and nothing else: compute 'doubled(3)' first into a named 'var' and pass the name directly, since a call is never inside an argument
```

#### A hole shows a value through `String(from:)`

What a value looks like as text is decided by a [cast constructor](classes_and_files.md#a-cast-constructor), `String(from: value)`. The
library has one for all its classes. For a class of yours, write it in `spite/string.spite`:

How a program comes by the value makes no difference: `matrix.translation_part()` answers a `Vector3<Float>` that prints
in a program that never writes `Vector3`, and so does an object of a generic class of the program or of a package that
only another class's function makes (`tests/a_value_another_class_hands_out_shows_as_text`).

```gdscript title=spite/string.spite
func String(from: TextCasts.Crate): String {
    return "crate of {from.count}"
}
```
```gdscript title=text_casts/crate.spite
var count = 0
```
```gdscript title=text_casts/text_casts.spite entry
uses console = Console()

func TextCasts() {
    load "../spite"
    var crate = Crate()
    crate.count = 12
    console.print(crate)
    var label: String = crate
    console.print("[{label}]")
}
```
```output
crate of 12
[crate of 12]
```

It sees the class from outside, so it can use its public attributes and functions only. Showing a class without one is an error that says what to
write. No function's name does this: a `to_string` of your own is a function like any other.

In the types, this is `Console.Printable`: a class fits it when there is a `String(from:)` for it. A value held as another `type` can be shown as well, by the
text of its own class. A list can be shown when its items can, so a `List<Console.Printable>` prints whole. For a `List<Part>` of a `type Part` of your own, show
the items one by one.

#### A hole on a nullable value shows null

```gdscript title=nullable_holes/nullable_holes.spite entry
uses console = Console()

func NullableHoles() {
    var name: String? = null
    var count: Integer? = null
    console.print("[{name}] [{count}]")
    name = "Ada"
    count = 3
    console.print("[{name}] [{count}]")
}
```
```output
[null] [null]
[Ada] [3]
```

## Pseudo literals

A number, a text, a list and a dictionary each have a literal, a way to write the value itself. A colour and a path have none of their own.
You write them as a text, in a place that wants one:

| Class | Write | The text may hold |
|---|---|---|
| [`Color`](../standard_library/documentation/color.md) | `var tomato: Color = "#ff6347"` | `#rgb` or `#rrggbb`, both with alpha as well, a name such as `tomato`, `rgb()` or `hsl()` |
| [`Path`](../standard_library/documentation/files.md#path) | `var folder: Path = "../"` | a place that is relative, such as `../`, that starts at the root of the disk, or that lies in a `Volume` |

We call these two **pseudo literals**. The text works wherever the class is wanted: in a `var`, as the default of an attribute, as an argument,
after `return` and as an item of a list.

A list or a dictionary has to say what it holds, or it would hold texts: `var palette: List<Color> = ["#336699"]`. Written as
`var palette = [Color(0.0, 0.0, 1.0, 1.0)]`, the compiler rewrites it to `var palette: List<Color> = ["#0000ff"]`.

```gdscript title=pseudo_literals/pseudo_literals.spite entry
uses console = Console()

var background: Color = "#ffffff"
var saves: Path = "saves"

func PseudoLiterals() {
    var tomato: Color = "tomato"
    var today = saves.joined("notes/today.txt")
    console.print(background, tomato, today)
    var palette: List<Color> = ["#336699", "rgb(0, 128, 0)"]
    var first = brighter(palette[0], "#ffffff")
    console.print(first)
    show("#12")
    show("teal")
}

func brighter(color: Color, light: Color): Color {
    return color.linear_interpolate(light, 0.5)
}

func show(typed: String) {
    var color: Color? = typed
    fallback color
    console.print(typed, "is", color)
}
```
```output
#ffffff #ff6347 saves/notes/today.txt
#99b3cc
teal is #008080
```

**The compiler reads the text while compiling.** So a pseudo literal needs no `?` and costs nothing to read when the program runs, and a text that
isn't a colour is an error:

```gdscript title=pseudo_literal_error/pseudo_literal_error.spite entry error
uses console = Console()

func PseudoLiteralError() {
    var tomato: Color = "tomatoe"
    console.print(tomato)
}
```
```diagnostic
the literal "tomatoe" does not convert
```

A text that you only have while the program runs, such as one that somebody typed, may name no colour. It goes into a `Color?` or a `Path?`, as in `show`
above.

## `T?`: values that may be null

`Monster?` is a `Monster` or `null`. Nothing else can be `null`, so a variable without the `?` always has a value.

Before you use a `T?`, find out whether it is there: `if target { }`, `fallback target`, `crash target`. The compiler remembers what you
found out. [failure.md](failure.md) is about this.

### A value that may be null is refused where a place can't be null

A missing number never counts as 0, and a missing text never counts as `""`. A local, an attribute, a parameter and an answer that can't be
null take only a value that is there: find out first, or let the place be a `T?`.

```gdscript title=refused_where_a_place_cant_be_null/refused_where_a_place_cant_be_null.spite entry error
uses console = Console()

func RefusedWhereAPlaceCantBeNull() {
    var bytes = Buffer()
    var total = total_of(bytes)
    console.print(total)
}

func total_of(bytes: Buffer): Integer {
    var pair = bytes.read_short_little_endian_at(100)
    var total: Integer = pair
    return total + 1
}
```
```diagnostic
this value may be null (it is a Short?), but an Integer is needed: narrow it first with 'if value != null { }', 'fallback value != null' or 'crash value != null', or make the place an 'Integer?'
```

A constructor takes no `fallback`, so there the error offers `if` and `crash`. A constructor can also take an `Integer`, and its caller
finds out.

### `null` is the one `Null`

`null` has a class, `Null`, and a `T?` is a `T` or that `Null`. That is why a `switch` over a `T?` has a case `Null:`. Whether
a value is there you ask with `value != null`, or with [`value == null`](control_flow.md#presence-is-asked-with-null).

### A function every member has is called on the union

`Null` has a text, so a `T?` can be shown without a check, and what isn't there shows as `null`:

```gdscript title=nullable_rune_text/nullable_rune_text.spite entry
uses console = Console()

func NullableRuneText() {
    var text = "spite"
    var first = text[0]
    var beyond = text[9]
    console.print("{first} {beyond}")
}
```
```output
s null
```

Everything else that `T` can do waits until you know that it is there.

### Every place names what it holds

Every attribute, parameter and result has a type. There is none that means "anything".

Write what you need from the value instead. `type Shown { class: Class }` takes any object, since every object has a class. A `type` or a `union`
without members is refused as well.

### `Nothing`

`Nothing` is what a function returns that returns nothing. You need it to write the type of such a function: `Function<String, Nothing>` takes a
text and returns nothing. No value is ever a `Nothing`.

## Enums

An enum is a list of the values something can have:

```gdscript title=enum_basics/player.spite
enum Job {
    'knight'
    'mage'
    'archer'
}

var job: Job

func Player(starting_job: Job) {
    job = starting_job
}

func get_is_knight(): Boolean {
    return job == 'knight'
}
```
```gdscript title=enum_basics/enum_basics.spite entry
uses console = Console()

func EnumBasics() {
    var hero = Player('mage')
    console.print("job", hero.job)
    var hero_is_knight = hero.is_knight
    console.print("is knight", hero_is_knight)
}
```
```output
job mage
is knight false
```

A value is written in single quotes. Usually `'mage'` is enough, because the place it goes to says which enum is meant. The enum's own name goes
through the class that declares it: `Player.Job`. A value that isn't in the list is an error that shows those that are, also when it's compared as a text:
`job == "knihgt"` doesn't compile, and `job == "knight"` is [rewritten](self_healing.md) to `job == 'knight'`.
In the enum itself, a value written without quotes, in double quotes or with a comma after it is
[rewritten](self_healing.md) to the value in single quotes on a line of its own.

An enum value becomes its name where a text is wanted and its number where a number is wanted. The other way, from a name or number that may
not exist, gives a `T?`:

```gdscript title=enum_from_text/enum_from_text.spite entry
enum Course {
    'starter'
    'soup'
    'dessert'
}

uses console = Console()

func EnumFromText() {
    var names = ["dessert", "brunch"]
    var index = 0
    while index < names.count {
        var name = names[index]
        var course: Course? = name
        if course {
            console.print(name, "is a course:", course)
        } else {
            console.print(name, "is no course")
        }
        index = index + 1
    }
}
```
```output
dessert is a course: dessert
brunch is no course
```

The class that declares an enum may add more cast constructors, such as `func Course(from: Float): Course?`.

### An enum value becomes the value of another enum by its name

Where another enum is wanted, a value becomes the value with the same name. When every value has its namesake there, nothing can go wrong;
otherwise the place is a `T?`, which is `null` for a value the other enum doesn't have. Two enums without a name in common never fit:

```gdscript title=enum_by_name/enum_by_name.spite entry
enum Curve {
    'linear'
    'filmic'
}

enum Tonemap {
    'linear'
    'filmic'
    'aces'
}

uses console = Console()

func EnumByName() {
    var curve: Curve = 'filmic'
    var tonemap: Tonemap = curve
    var strongest: Tonemap = 'aces'
    var back: Curve? = strongest
    console.print(tonemap, back)
}
```
```output
filmic null
```

### Walking an enum's values

```gdscript title=enum_walk/enum_walk.spite entry
enum Course {
    'starter'
    'soup'
    'dessert'
}

uses console = Console()

var served: Course = 'soup'

func EnumWalk() {
    Course.values.each(list_course)
}

func list_course(course: Course) {
    var is_served = course == served
    console.print(course, is_served)
}
```
```output
starter false
soup true
dessert false
```

`Course.values` is a list of all values. A program can also give an enum of a package it loads a new list of values
([packages.md](packages.md#reopening-an-enum-replaces-it)).

### An enum has no order

`==`, `!=` and `switch` ask which value it is. `<`, `<=`, `>` and `>=` are an error, as on a `Boolean`: nothing says that one value comes before
another. If they do have an order, write a function that answers a number:

```gdscript title=enum_order/enum_order.spite entry
enum Rank {
    'beginner'
    'skilled'
    'master'
}

uses console = Console()

func EnumOrder() {
    var ranks: List<Rank> = ['master', 'beginner', 'skilled']
    var sorted = ranks.sort_by(experience)
    sorted.each(show)
}

func show(rank: Rank) {
    console.print(rank)
}

func experience(rank: Rank): Integer {
    switch rank {
        'beginner': return 0
        'skilled': return 100
        'master': return 1000
    }
}
```
```output
beginner
skilled
master
```

### A sum with an enum follows its left side

An operator answers the type of its left side, and an enum has no sum. So the number goes on the left: `1 + mood`, `10 - mood`, `2 * mood`
and `1 < mood` take the value's number, and answer a number.

```gdscript title=enum_sum/enum_sum.spite entry
enum Floor {
    'ground'
    'first'
    'second'
}

uses console = Console()

func EnumSum() {
    var floor: Floor = 'first'
    var above = 1 + floor
    var steps = 20 * floor
    var is_up = 0 < floor
    console.print(above, steps, is_up)
}
```
```output
2 20 true
```

`floor + 1` and `-floor` would be a `Floor`, so they are errors that show the line to write instead.

### Numbering an enum's values

The values count from 0. If something outside the program has numbers for them already, such as a C library or a file, write them down:

```gdscript title=numbered_roles/numbered_roles.spite entry
enum Role {
    'admin' = 99
    'user' = 100
    'guest' = 7
}

uses console = Console()

func NumberedRoles() {
    var role: Role = 'user'
    var number: Integer = role
    console.print(role, role == 'user', number)
}
```
```output
user true 100
```

Number all of them or none, and each number once:

```gdscript title=role_numbered_in_part/role_numbered_in_part.spite entry error
enum Role {
    'admin' = 7
    'user'
    'guest' = 8
}

uses console = Console()

func RoleNumberedInPart() {
    var role: Role = 'guest'
    console.print(role)
}
```
```diagnostic
enum 'Role' numbers some of its values and not 'user': number every value of an enum with '=', or none
```

```gdscript title=role_number_twice/role_number_twice.spite entry error
enum Role {
    'admin' = 7
    'user' = 8
    'guest' = 8
}

uses console = Console()

func RoleNumberTwice() {
    var role: Role = 'guest'
    console.print(role)
}
```
```diagnostic
'user' and 'guest' both have the number 8 in enum 'Role': a value's number is its identity, so give one of them another
```

The number is what crosses into C and what is saved ([json.md](json.md#an-enum-crosses-as-its-number)). Inside the program it changes nothing.

## Unions

A union is one of several classes:

```gdscript title=union_basics/player.spite
var health: Integer

func Player(starting_health: Integer) {
    health = starting_health
}

func get_is_alive(): Boolean {
    return health > 0
}
```
```gdscript title=union_basics/monster.spite
var health: Integer

func Monster(starting_health: Integer) {
    health = starting_health
}

func get_is_alive(): Boolean {
    return health > 0
}
```
```gdscript title=union_basics/union_basics.spite entry
union Enemy {
    Player
    Monster
}

uses console = Console()

func UnionBasics() {
    var enemy: Enemy = Monster(6)
    switch enemy {
        Player: console.print("a player", enemy.health)
        Monster: console.print("a monster", enemy.health)
    }
    var enemy_is_alive = enemy.is_alive()
    console.print("alive", enemy_is_alive)
}
```
```output
a monster 6
alive true
```

What all members have can be used directly. For the rest, find out which one it is, with a
[`switch`](control_flow.md#switch-over-a-union) that names every member or with [`value.class == Monster`](control_flow.md#valueclass--class).

### A name only some classes of a union have

Such an attribute or function can be used where the class is proven: inside a `case`, an `if` or a `while` that asks for it, or after a `fallback` or `crash`.
Anywhere else the error names the classes that have it:

    only Branch has 'depth', and a Tree may be another class: prove which one it is first, like 'if value.class == Branch { }' (...)

At most three classes are named, then how many more there are. Where the function keeps a class test in a `var`
(`var is_a_branch = tree.class == Branch`), the error starts by saying that such a test proves nothing, and that it belongs in the `if` itself.

### A member is read as each class answers it

`animal.mood` gives what the value's own class answers. If that class has a getter, it runs. If each class has an enum of its own for the member, the values are
matched by their names, whatever their numbers are:

```gdscript title=moods_by_name/cat.spite
enum Mood {
    'calm'
    'angry'
}

var mood: Mood = 'calm'
```
```gdscript title=moods_by_name/dog.spite
enum Mood {
    'angry'
    'calm'
}

var is_barking = false
var mood: Mood = 'calm'

func get_mood(): Mood {
    if is_barking {
        return 'angry'
    }
    return attributes["mood"].value
}
```
```gdscript title=moods_by_name/moods_by_name.spite entry
union Animal {
    Cat
    Dog
}

uses console = Console()

func MoodsByName() {
    var tom = Cat()
    var rex = Dog()
    var spot = Dog()
    spot.is_barking = true
    var animals = List<Animal>()
    animals.append(tom)
    animals.append(rex)
    animals.append(spot)
    animals.each(show)
}

func show(animal: Animal) {
    var is_calm = animal.mood == 'calm'
    console.print("{animal.mood}", is_calm)
}
```
```output
calm true
calm true
angry false
```

One of the enums has to list every value that the others have. Where that isn't so the read is an error. Use a `switch` then, and read it in each case.

Where the types don't go together, such as an `Integer` in one class and a `String` in another, the read gives each class's own value. A place that takes
either, as `console.print` or a text's hole does, takes it as it is. This holds for a function whose classes answer different types as well:

```gdscript title=ages_by_class/cat.spite
var age = 9

func held(count: Integer): Integer {
    return count + 4
}
```
```gdscript title=ages_by_class/dog.spite
var age = "nine"

func held(count: Integer): String {
    return "seven {count}"
}
```
```gdscript title=ages_by_class/ages_by_class.spite entry
union Animal {
    Cat
    Dog
}

uses console = Console()

func AgesByClass() {
    var animals = List<Animal>()
    var tom = Cat()
    animals.append(tom)
    var rex = Dog()
    animals.append(rex)
    animals.each(show)
}

func show(animal: Animal) {
    var held = animal.held(3)
    console.print(animal.age, held)
}
```
```output
9 7
nine seven 3
```

A place that wants one type, such as `var years: Integer = animal.age`, is an error that names both classes and both types, since a `String` in it would be
read as a number. Use a `switch` there, and read it in each case.

### What a union may hold

A union may hold numbers, `Boolean`s and texts too:

```gdscript title=union_values/union_values.spite entry
union Field {
    Double
    String
    Boolean
}

uses console = Console()

func UnionValues() {
    var fields = List<Field>()
    fields.append(2.5)
    fields.append("north")
    fields.append(true)
    var index = 0
    while index < fields.count {
        var field = fields[index]
        switch field {
            Double: console.print("a number", field + 1.0)
            String: console.print("a text", field.length)
            Boolean: console.print("a flag", not field)
        }
        index = index + 1
    }
    var first = fields[1]
    if first.class == String {
        console.print(first.upper_case)
    }
}
```
```output
a number 3.5
a text 5
a flag false
NORTH
```

It lists classes, and any class can be one: every number, a `List` or a `Path` as well. An enum, a `type` or another union can't be a member. Where
one case is an enum, add the other case to its values, write `Mood?` when the other case is no value at all, or list a class that holds the enum.
A generic class filled with its types is a class like any other:

```gdscript title=union_copies/crate.spite
generic $filling

var filling = $filling()
```
```gdscript title=union_copies/rope.spite
var length = 30
```
```gdscript title=union_copies/lamp.spite
var brightness = 7
```
```gdscript title=union_copies/union_copies.spite entry
union Cargo {
    Crate<Rope>
    Crate<Lamp>
    List<Integer>
}

uses console = Console()

func UnionCopies() {
    var held = List<Cargo>()
    var rope = Crate<Rope>()
    held.append(rope)
    var lamp = Crate<Lamp>()
    held.append(lamp)
    var numbers = List<Integer>()
    numbers.append(4)
    held.append(numbers)
    held.each(show)
}

func show(value: Cargo) {
    switch value {
        Crate<Rope>: console.print("a rope of length", value.filling.length)
        Crate<Lamp>: console.print("a lamp of brightness", value.filling.brightness)
        List<Integer>: show_numbers(value)
    }
}

func show_numbers(numbers: List<Integer>) {
    var count = numbers.count
    console.print("numbers", count)
}
```
```output
a rope of length 30
a lamp of brightness 7
numbers 1
```

### A union in a generic class

A generic class can declare a union whose members use its own generics. Each filled class has its own union, with the
types it was filled with:

```gdscript title=union_in_a_generic/pair.spite
generic $left

union Held {
    List<$left>
    Dictionary<String, $left>
}

uses console = Console()

var shelf = List<Held>()

func keep(first: $left) {
    var row = List<$left>()
    row.append(first)
    shelf.append(row)
    var named = Dictionary<String, $left>()
    named["first"] = first
    shelf.append(named)
    shelf.each(show)
}

func show(value: Held) {
    switch value {
        List<$left>: console.print("a row starting with", value[0])
        Dictionary<String, $left>: console.print("named first:", value["first"])
    }
}
```
```gdscript title=union_in_a_generic/union_in_a_generic.spite entry
func UnionInAGeneric() {
    var numbers = Pair<Integer>()
    numbers.keep(3)
    var words = Pair<String>()
    words.keep("left")
}
```
```output
a row starting with 3
named first: 3
a row starting with left
named first: left
```

A member that names a generic the class doesn't declare is an error, as anywhere else in the class.

### A literal becomes the member it fits

Where a union is wanted, a literal in brackets or braces becomes the member that it fits:

```gdscript title=union_literals/rock.spite
var weight = 3
```
```gdscript title=union_literals/union_literals.spite entry
union Content {
    Rock
    List<Integer>
}

uses console = Console()

func UnionLiterals() {
    show([1, 2])
    show({weight: 4})
    show([])
}

func show(content: Content) {
    switch content {
        Rock: console.print("a rock of", content.weight)
        List<Integer>: console.print("a list of", content.count)
    }
}
```
```output
a list of 2
a rock of 4
a list of 0
```

A list fits by its items, a dictionary by its entries, and an object by the attributes it names and the types of their values. If more than one member fits, the
one of exactly the literal's own type is taken. If there is none, the error lists the members, and you write the one you mean first: `var value: List<Long> =
[1, 2]`.

### More about unions

What else to know:

- Declare a union in the class that uses it. Another class writes it as `Shelter.Pet`
  ([classes_and_files.md](classes_and_files.md#naming-another-classs-union-or-type)).
- A value of one union goes where another is wanted if all its members are members there. A list of the smaller union isn't a list of the
  bigger one, since something could be put into it that doesn't belong.
- A union costs nothing. The value is the object itself.
- A union has at least two different members. With `union Only { Dog }` the compiler writes `Dog` itself where `Only` was named. A member
  written twice counts once.

## Inline types and duck typing

A `type` says what a value must have, not which class it is. Every class that has it fits, and so does an object written in place:

```gdscript title=duck_typing/player.spite
var weapon = "sword"
var power: Integer

func Player(starting_power: Integer) {
    power = starting_power
}
```
```gdscript title=duck_typing/duck_typing.spite entry
type Loadout {
    weapon: String
    power: Integer
}

uses console = Console()

func DuckTyping() {
    var hero = Player(8)
    console.print("class of hero", hero.class)
    var hero_loadout: Loadout = hero
    console.print("from class", hero_loadout.weapon, hero_loadout.power)
    var literal_loadout: Loadout = {weapon: "bow", power: 4}
    console.print("from literal", literal_loadout.weapon, literal_loadout.power)
}
```
```output
class of hero Player
from class sword 8
from literal bow 4
```

A `type` can ask for functions. The types they take come first, the one they return last. `Function<Integer, String>` takes an `Integer` and returns
a `String`:

```gdscript title=shape_functions_doc/badge.spite
var label: String

func Badge(new_label: String) {
    label = new_label
}

func render(width: Integer): String {
    return "[{label}] ({width})"
}
```
```gdscript title=shape_functions_doc/banner.spite
func render(columns: Integer): String {
    return "== banner {columns} =="
}
```
```gdscript title=shape_functions_doc/shape_functions_doc.spite entry
type Renderable {
    render: Function<Integer, String>
}

uses console = Console()

func ShapeFunctionsDoc() {
    var badge = Badge("new")
    show(badge)
    var banner = Banner()
    show(banner)
}

func show(item: Renderable) {
    var rendered = item.render(12)
    console.print(rendered)
}
```
```output
[new] (12)
== banner 12 ==
```

So a list can hold everything that can be rendered, without a list of all such classes anywhere. A function that takes a `type` is compiled for each
class it is given, so the call is as direct as any other
([functions_and_operators.md](functions_and_operators.md#a-function-taking-a-union-or-a-type-is-copied-per-argument-type)).

What runs is always the function of the value's own class:

```gdscript title=shape_values_doc/job.spite
var done = false
var name: String

func Job(new_name: String) {
    name = new_name
}

func finish() {
    done = true
}
```
```gdscript title=shape_values_doc/shape_values_doc.spite entry
type Work {
    name: String
    done: Boolean
    finish: Function<Nothing>
}

uses console = Console()

func ShapeValuesDoc() {
    var jobs = List<Work>()
    var wash = Job("wash")
    jobs.append(wash)
    var dry = Job("dry")
    jobs.append(dry)
    finish_first(jobs)
    var names = jobs.map_name()
    var joined = names.join(", ")
    var finished = jobs.count_done()
    console.print(joined, finished)
}

func finish_first(jobs: List<Work>) {
    fallback jobs[0]
    jobs[0].finish()
}
```
```output
wash, dry 1
```

### An object literal takes the class its place wants

Where an object of a class is wanted, `{ x: 1, y: 2 }` makes one and sets its attributes:

```gdscript title=object_literal_takes_the_class/point.spite
var x = 0
var y = 0
```
```gdscript title=object_literal_takes_the_class/object_literal_takes_the_class.spite entry
uses console = Console()

func ObjectLiteralTakesTheClass() {
    var point: Point = {x: 1, y: 2}
    var moved = shifted({x: 5, y: 6})
    console.print(point.x, point.y, moved.x, moved.y)
}

func shifted(point: Point): Point {
    point.x = point.x + 1
    return point
}
```
```output
1 2 6 6
```

The class must be one that is made without arguments. If it isn't, the literal is an object of its own, and becomes the class only through a
[cast constructor](classes_and_files.md#a-cast-constructor), as with `Buffer`.

### What fits a type

A class fits a `type` when it has every member the type asks for:

- **An attribute** with the same type. A getter that returns it will do. If the program writes the attribute through the type, the class needs a setter too. An
  enum of the class's own fits when the type's enum lists all its values.
- **A function** with the same number of parameters, of exactly the same types, that returns what is asked for. The names of the parameters don't
  matter. An attribute that holds such a function will do.
- **The type's own name** in a member means anything that fits the type.

A union fits when all its members do. A `T?` fits only what `null` fits too, or a type written with `?`.

You can ask: `Pet.satisfies_type(Named)` for a class or union ([reflection.md](reflection.md#whether-a-class-satisfies-a-type)),
`value.class.satisfies_type(Named)` for a value ([control_flow.md](control_flow.md#a-value-narrowed-by-a-type-it-may-fit)).

When a class fits that shouldn't, ask for more in the type, or list the classes in a union.

---

Next: [Nullable values and failure](failure.md), how a missing value and a failed operation are handled.
