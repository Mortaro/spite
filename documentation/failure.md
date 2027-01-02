# Nullable values and failure

Two things go wrong in a program: something isn't there, or something should never have happened. Spite has one answer for each:

```gdscript piece
var player = players["ada"]
fallback player
crash player.health >= 0
```

- `players["ada"]` is a `Player?`, since there may be none.
- `fallback player` leaves this function if there is none, and the program goes on.
- `crash player.health >= 0` says that anything else is impossible. It stops the program there and shows the values.

There are no exceptions and no error values. This page shows how to work with values that may be missing, what `fallback` and `crash` do, and how to
read the report of a crash.

## Nothing fails silently

**Whatever can go wrong silently is a bug in Spite.** A mistake is a compile error when the compiler can know about it, and a crash that names its
cause when it can't. It is never a wrong value that looks right, a lost write or a skipped step. For example:

- What may be missing is a `T?`, and you can't use it before you looked.
- Arithmetic that doesn't fit stops the program, in every build ([values_and_types.md](values_and_types.md#arithmetic-that-does-not-fit-halts)).
- A text that is no number reads as `null`, not as 0.
- The library tells you what went wrong outside, such as a file that can't be read, with a `null` or a `false`. You decide whether that is fine
  (`fallback`) or a bug (`crash`), and [you can't ignore it](#an-answer-is-used).

## `T?`: a value that may be null

`Monster?` is a `Monster` or `null`. A type without `?` is never `null`. So before you read an attribute of a `Monster?`, call its function or pass it
where a `Monster` is wanted, you find out whether it is there. The compiler makes sure of that.

A type without `?` has no `null` to look for, so asking is an error:

```gdscript title=null_comparison_error/null_comparison_error.spite entry error
uses console = Console()

func NullComparisonError() {
    announce("ada")
}

func announce(name: String) {
    if name == null {
        console.print("nobody")
    }
}
```
```diagnostic
which is never null: remove this test
```

## Narrowing

Finding out is called narrowing: after it, the same name is a plain `Monster`.

| Written | When it is null |
|---|---|
| `if value { } else { }` | the `else` runs. Inside the first block, `value` is there |
| `fallback value` | the function ends. After it, `value` is there |
| `crash value` | the program stops. After it, `value` is there |
| `if value == null { } else { }` | the first block runs. Inside the `else`, `value` is there |
| `if value == null { return ... }` | the block runs. After it, `value` is there |
| `while value { }` | the loop ends. Inside it, `value` is there |
| `while value == null { ... }` | the loop goes on. After it, `value` is there |
| `switch value { Monster: ... Null: ... }` | the `Null` case runs |

```gdscript title=nullable_narrowing/monster.spite
var health: Integer

func Monster(starting_health: Integer) {
    health = starting_health
}
```
```gdscript title=nullable_narrowing/nullable_narrowing.spite entry
uses console = Console()

func NullableNarrowing() {
    report_health()
    var name = find_name(false)
    if name != null {
        console.print("found", name)
    } else {
        console.print("missing")
    }
}

func find_monster(missing: Boolean): Monster? {
    fallback not missing
    return Monster(30)
}

func find_name(missing: Boolean): String? {
    fallback not missing
    return "ada"
}

func report_health() {
    var target = find_monster(false)
    fallback target
    console.print("health", target.health)
    var missing_target = find_monster(true)
    if missing_target {
        console.print("should not print", missing_target.health)
    }
    console.print("done")
}
```
```output
health 30
done
found ada
```

**`0`, `""` and an empty list count as false** in all of these. To ask only whether a value is there, compare it with `null`: `fallback
count != null` ([control_flow.md](control_flow.md#presence-is-asked-with-null)).

`fallback value and other` checks both, and `other` may already use `value`.

After an `if`, a value is whatever every way to the next line made it. So `if name == null { name = "none" }` leaves a plain `String`
([proofs.md](proofs.md#a-proof-made-on-every-way-holds-after-the-if)).

### Narrowing a path

One check is enough for a whole chain. After `fallback start.next.next`, both `start.next` and `start.next.next` are there. This is how a linked
chain is walked:

```gdscript title=path_narrowing_doc/node.spite
var next: Node? = null
var name: String

func Node(new_name: String) {
    name = new_name
}
```
```gdscript title=path_narrowing_doc/path_narrowing_doc.spite entry
uses console = Console()

func PathNarrowingDoc() {
    var first = Node("a")
    var second = Node("b")
    second.next = Node("c")
    first.next = second
    walk(first)
    third_of(first)
}

func walk(start: Node) {
    var current: Node? = start
    while current {
        console.print("visit", current.name)
        current = current.next
    }
}

func third_of(start: Node) {
    fallback start.next.next
    console.print("third", start.next.next.name, "after", start.next.name)
}
```
```output
visit a
visit b
visit c
third c after b
```

If a chain isn't there, any link of it may be the missing one. So the `else` of `if node.next.next` knows nothing, and neither does either side of an
`or`. The `else` of `if one == null or one.animal == null` knows that both are there.

Giving the path a new value undoes the check, as `current = current.next` does here. The loop's condition then checks again.

A path with a call in it, `thing.pop().held`, would call again each time you read it. Keep the answer in a `var` and check that.

Check the value itself, not a copy of it: `fallback tracker`, then `tracker.note_a_drop()`. A copy is right when the path may lose the
value before you read it, and when a function makes its answer anew each time, as in `var inverse = matrix.inverse()`.

What is already known to be there isn't checked again.

### A call may undo a proof

After you checked `target.item`, a call may set it to `null`. The compiler follows the call and everything that it calls. If it may change what you
checked, you check again:

```gdscript title=call_undoes_proof_error/monster.spite
var name = "goblin"
```
```gdscript title=call_undoes_proof_error/call_undoes_proof_error.spite entry error
uses console = Console()

var target: Monster?

func CallUndoesProofError() {
    target = Monster()
    show()
}

func show() {
    fallback target
    forget()
    console.print(target.name)
}

func forget() {
    target = null
}
```
```diagnostic
this value may be null (it is a CallUndoesProofError.Monster?), so 'name' cannot be read from it yet
```

After an `if` that proves a value on one way only, the error also names the way that doesn't: "it is a Monster?, which line 12
leaves unproven", or "which the 'if' on line 9 leaves unproven when it is false".

If it can't, nothing more is needed:

```gdscript title=call_keeps_proof/monster.spite
var name = "goblin"
```
```gdscript title=call_keeps_proof/call_keeps_proof.spite entry
uses console = Console()

var shown = 0
var target: Monster?

func CallKeepsProof() {
    target = Monster()
    show()
}

func show() {
    fallback target
    count_shown()
    console.print(target.name, shown)
}

func count_shown() {
    shown = shown + 1
}
```
```output
goblin 1
```

The same goes for a write through another name for the same object, and for a call that may make a list shorter after you checked an index. It also
goes for whatever the path is read through: after `cursor.index` changes, `items[cursor.index]` is checked again, and after an `insert` in the list,
`items[0].life` is ([proofs.md](proofs.md#everything-a-path-is-read-through-may-undo-its-proof)).

### A new name for a new type

A `var` may take the name of an earlier one, so a value can keep its name after a check changed its type:

```gdscript title=shadowing_doc/shadowing_doc.spite entry
uses console = Console()

func ShadowingDoc() {
    var first_line = read_first_line("  spite\nsecond  ")
    crash first_line != null
    console.print("[{first_line}]")
}

func read_first_line(text: String?): String? {
    fallback text != null
    var text = text.trimmed
    var lines = text.lines()
    return lines.first
}
```
```output
[spite]
```

### A value proven present needs no narrowing

When the compiler sees that a `T?` always has a value, you may use it directly:

```gdscript title=proven_present/monster.spite
var name: String

func Monster(starting_name: String) {
    name = starting_name
}
```
```gdscript title=proven_present/proven_present.spite entry
uses console = Console()

var target: Monster? = Monster("ogre")

func ProvenPresent() {
    console.print(target.name)
    var found = strongest()
    console.print(found.name)
}

func strongest(): Monster? {
    return Monster("troll")
}
```
```output
ogre
troll
```

This works for locals, for attributes of your class and for what your functions return. It doesn't for parameters and for what the library returns.
In a development build it works for locals only, since a running program may hold an older `null` in an attribute.

### A condition known while compiling asks nothing

`if 2 > 1` tells a reader nothing, so a condition is about something that can be otherwise. A `crash` or a `fallback` that always holds is removed for you. Two may be known while compiling: one on a field of
[`Build`](programs.md#compile-time-settings-build), and one on what a generic class is filled with. `while true` is an error, since a loop says when it
ends.

### Reading with `[]` answers `T?`

There may be nothing at an index or a key, so `names[index]` and `table["key"]` are a `T?`. Often the compiler sees that it is there:

```gdscript title=index_reads_doc/index_reads_doc.spite entry
uses console = Console()

func IndexReadsDoc() {
    var names = ["ada", "bo", "cy"]
    crash names.count == 3
    var first = names[0].upper_case
    console.print(first, names[2])
    var index = 0
    while index < names.count {
        var name_length = names[index].length
        console.print(names[index], name_length)
        index = index + 1
    }
    var ages = Dictionary<String, Integer>()
    ages["ada"] = 36
    console.print("ada is", ages["ada"])
}
```
```output
ADA cy
ada 3
bo 2
cy 2
ada is 36
```

What proves an index:

| You wrote | What is there |
|---|---|
| `while index < names.count` | `names[index]` in the loop |
| `while at + 2 < spans.count` | `spans[at]`, `spans[at + 1]` and `spans[at + 2]` |
| `var place = 1`, only ever grown, then `while place < names.count` | `names[place - 1]` and `names[place]` in the loop |
| `crash names.count == 3`, or `>= 3` | `names[0]` to `names[2]` |
| `crash not names.is_empty` | `names[0]` |
| `var sizes = [3, 5, 8]` | `sizes[0]` to `sizes[2]` |
| `var count = names.count`, then `while index < count` | `names[index]` in the loop |

It holds until the list may get shorter or the index changes. It is for the library's `List`. A key you wrote into a local
`Dictionary` is there too, like `ages["ada"]` above. Every other key, and classes of your own, need a check for each read.

Mind what a bound leaves out. `while index < names.count and index < ages.count` stops at the shorter list without a word. If both must be as long, loop
over one and write `crash index < ages.count` for the other.

Look a key up once, and keep what you got:

```gdscript title=kept_read/kept_read.spite entry
uses console = Console()

func KeptRead() {
    var ages = Dictionary<String, Integer>()
    ages["ada"] = 36
    show_next_year(ages, "ada")
    show_next_year(ages, "bo")
}

func show_next_year(ages: Dictionary<String, Integer>, name: String) {
    var age = ages[name]
    if age != null {
        console.print(name, "turns", age + 1)
    } else {
        console.print(name, "is not listed")
    }
}
```
```output
ada turns 37
bo is not listed
```

### An index reads nothing

An index is a name, a number or arithmetic, never another read with `[]`:

```gdscript title=read_in_index_error/read_in_index_error.spite entry error
uses console = Console()

func ReadInIndexError() {
    var draws = ["sky", "ground"]
    var run_draws = [1, 0]
    console.print(draws[run_draws[0]])
}
```
```diagnostic
is read inside the index of 'draws': compute it first into a named 'var' and pass the name
```

### Comparing needs no narrowing

`==` and `!=` take a `T?`. `null` is equal only to `null`:

```gdscript title=nullable_comparison/nullable_comparison.spite entry
uses console = Console()

func NullableComparison() {
    var nobody: String? = null
    var someone: String? = "ada"
    var nobody_either: String? = null
    console.print(nobody == "ada", someone == "ada", nobody != "ada", nobody == nobody_either)
}
```
```output
false true true true
```

The condition of a `fallback` or a `crash` may also compare through something that may be missing. `made.kind == "make"` doesn't hold when there is no
`made`, so the function ends there. Only being there counts, so an empty text or a `0` in front is fine: `label.length == 0` holds for `""`.

```gdscript title=stall/stall.spite entry
uses console = Console()

func Stall() {
    var fruit = Fruit()
    tell(fruit)
    tell(null)
}

func tell(fruit: Fruit?) {
    var is_ripe = fruit and fruit.days == 3
    console.print("ripe: {is_ripe}")
    fallback fruit.days == 3
    console.print("sold")
}
```
```gdscript title=stall/fruit.spite
var days = 3
```
```output
ripe: true
sold
ripe: false
```

Everywhere else the value in front is asked for first, as in `is_ripe`. Write `var is_ripe = fruit.days == 3` and the compiler writes the `fruit and` in front
of it, so a missing `fruit` is there to see. With `!=` it is a compile error, because only you know which of the two you mean: `fruit == null or fruit.days != 3`
holds without a fruit, and `fruit and fruit.days != 3` doesn't. It is one too where both sides may be null.

### A call that may answer null is held before it is compared through

A function runs each time it is called, so what one answers is given a name before anything is read through it,
in a comparison too: `shelf.box().size == 3` with `func box(): Box?` is a compile error. Where nothing there ends the
function anyway, a `fallback` says so:

```gdscript piece
func is_three(shelf: Shelf): Boolean {
    var box = shelf.box()
    fallback box
    return box.size == 3
}
```

Everywhere else the comparison says it itself:

```gdscript piece
var box = shelf.box()
var is_three = box and box.size == 3
var is_another = box == null or box.size != 3
console.print(is_three, is_another)
```

## Three outcomes, and no others

1. **A compile error**, for everything the compiler can know.
2. **`fallback`**, when something is missing and that is fine. There is nothing more to do here.
3. **`crash`**, when something is missing and that is a bug. Everything stops, so that the code gets fixed.

If your caller needs to know why, for example whether a server was slow or said no, return that as a value: an enum or a union of exactly those
cases.

### Why there are no exceptions

An error that travels upward reaches code that can't do anything about it. It gets logged, wrapped and passed on, and each layer has code for that which
makes the program longer and not more correct. Where a caller really can do something different for each cause, the cause is an ordinary result.

## `fallback` is a guard

`fallback condition` ends the function when the condition is false. What the function returns then follows from its type:

```gdscript title=fallback_guard/fallback_guard.spite entry
uses console = Console()

var names = ["ada", "bo"]

func FallbackGuard() {
    report(1)
    report(7)
    var short = short_names(3)
    var nothing_short = short_names(0)
    var short_count = short.count
    var nothing_count = nothing_short.count
    console.print(short_count, nothing_count)
}

func report(index: Integer) {
    var name = name_at(index)
    fallback name != null
    console.print(index, name)
}

func name_at(index: Integer): String? {
    fallback index >= 0 and index < names.count
    return names[index]
}

func short_names(longest: Integer): List<String> {
    fallback longest > 0
    return names.filter(is_short)
}

func is_short(name: String): Boolean {
    return name.length < 3
}
```
```output
1 bo
1 0
```

#### `fallback next` and `fallback next != null`

A number, a text or a list can be there and still count as false. `fallback next` goes on only with a value that is there and isn't `0` or empty.
`fallback next != null` goes on with every value that is there. Here the first number is `0`, so nobody is greeted, and it is served:

```gdscript title=a_first_number_of_zero/a_first_number_of_zero.spite entry
uses console = Console()

func AFirstNumberOfZero() {
    var waiting = [0, 7]
    greet_the_first(waiting)
    serve_the_first(waiting)
}

func greet_the_first(waiting: List<Integer>) {
    fallback waiting.first
    console.print("greeted", waiting.first)
}

func serve_the_first(waiting: List<Integer>) {
    var next = waiting.remove_first()
    fallback next != null
    console.print("served", next)
}
```
```output
served 0
```

So ask `!= null` when `0` or an empty text is a value like any other. A class that can't be false, such as a `Monster`, is asked with `fallback monster`.
`if` and `crash` make the same difference.

### A fallback returns what its answer type builds with no arguments

| The function returns | A `fallback` returns |
|---|---|
| nothing | nothing |
| a `T?` | `null` |
| a `List` or a `Dictionary` | an empty one |
| a number | `0` |
| a `Boolean` | `false` |
| a `String` | `""` |
| a class made without arguments | a new object |

```gdscript title=fallback_answers/fallback_answers.spite entry
uses console = Console()

func FallbackAnswers() {
    var empty = first_name("")
    var found = first_name("Ada Lovelace")
    var counted = word_count("")
    console.print("[{empty}]", found, counted)
}

func first_name(name: String): String {
    fallback not name.is_empty
    var words = name.split(" ")
    var first = words.first
    crash first != null
    return first
}

func word_count(text: String): Integer {
    fallback not text.is_empty
    var words = text.split(" ")
    return words.count
}
```
```output
[] Ada 0
```

If callers must tell "missing" from a real `0`, return a `T?`. An enum has no such value, so there a `fallback` is an error:

```gdscript title=fallback_enum_error/fallback_enum_error.spite entry error
enum Day {
    'monday'
    'tuesday'
}

uses console = Console()

var rows = [10, 20, 30]

func FallbackEnumError() {
    var day = day_of(7)
    console.print(day)
}

func day_of(entity: Integer): Day {
    fallback entity < rows.count
    return 'tuesday'
}
```
```diagnostic
'fallback' returns what the answer type builds with no arguments, and a Day has none (an enum is never built, so it has no value to fall back to): make the result 'Day?' so the fallback returns null, or write 'crash entity < rows.count' if this is the moron's mistake
```

### An `if` that leaves proves the rest

After an `if` whose block ends with a `return` or a `crash`, the opposite of its condition is known:

```gdscript title=leaving_if/leaving_if.spite entry
uses console = Console()

var prices = Dictionary<String, Integer>()

func LeavingIf() {
    prices["apple"] = 3
    var apple = price_or_zero("apple")
    var pear = price_or_zero("pear")
    console.print(apple, pear)
}

func price_or_zero(name: String): Integer {
    fallback prices[name] != null
    return prices[name] * 100
}
```
```output
300 0
```

### Every path ends in a `return`

A function that returns something does so on every way through it. The caller would otherwise get a `0` nobody wrote:

```gdscript title=falling_end_error/falling_end_error.spite entry error
uses console = Console()

func FallingEndError() {
    var sign = sign_of(3)
    console.print(sign)
}

func sign_of(value: Integer): String {
    if value > 0 {
        return "positive"
    }
    if value < 0 {
        return "negative"
    }
}
```
```diagnostic
'sign_of' answers a String, but when 'value < 0' is false (line 12, an 'if' with no 'else') it reaches its end without a 'return', so a caller would get a String nobody wrote: end that path with 'return <value>', or with 'crash' if it cannot happen
```

A `switch` whose cases all return needs nothing after it, and a `crash` ends a path as well:

```gdscript title=falling_end_fixed/falling_end_fixed.spite entry
enum Light {
    'red'
    'green'
}

uses console = Console()

func FallingEndFixed() {
    var sign = sign_of(0)
    var wait = wait_for('green')
    console.print(sign, wait)
}

func sign_of(value: Integer): String {
    if value > 0 {
        return "positive"
    }
    if value < 0 {
        return "negative"
    }
    return "zero"
}

func wait_for(light: Light): Integer {
    switch light {
        'red': return 30
        'green': return 20
    }
}
```
```output
zero 20
```

### An `if` that only returns what a `fallback` returns is a `fallback`

A `fallback` leaves with the answer that says nothing: `null`, `0`, `false`, `""`. So a check that only returns one of these is written as a
`fallback`, with the condition that has to hold. A comparison with an empty text stays one: an `if name == ""` that returns becomes
`fallback name != ""`, which goes on when `name` is `null`, as the `if` did.

```gdscript title=default_guard_fixed/default_guard_fixed.spite entry
uses console = Console()

var names = List<String>()

func DefaultGuardFixed() {
    var first = first_name
    console.print(first == "ada")
}

func get_first_name(): String? {
    fallback not names.is_empty
    return names.first
}
```
```output
false
```

Here it answers `0`:

```gdscript title=default_answer/default_answer.spite entry
uses console = Console()

var text = ""

func DefaultAnswer() {
    var bytes = size
    console.print(bytes)
}

func get_size(): Integer {
    fallback not text.is_empty
    return text.length + 1
}
```
```output
0
```

### The last `if` of a function

When the last thing in a function is an `if` around the rest of it, write a `fallback` instead, and the rest moves to the left:

```gdscript title=terminal_if_fixed/terminal_if_fixed.spite entry
uses console = Console()

func TerminalIfFixed() {
    announce()
}

func get_try_get_name(): String? {
    var names = ["Aria"]
    return names.first
}

func announce() {
    var name = try_get_name
    fallback name != null
    console.print(name)
}
```
```output
Aria
```

In [a test](testing.md#every-way-through-a-test-reaches-a-crash) such an `if` stays until a `crash` stands above it: a `fallback` there would let the test end without checking anything.

### An `if` before the empty answer

The same goes for an `if` with nothing after it but an answer that says nothing, `return null`, `return false`, `return 0` or `return ""`. That is
what a `fallback` returns by itself:

```gdscript title=if_before_the_empty_answer/if_before_the_empty_answer.spite entry
uses console = Console()

func IfBeforeTheEmptyAnswer() {
    var ages = Dictionary<String, Integer>()
    ages["ada"] = 36
    var ada = described(ages, "ada")
    var bo = described(ages, "bo")
    console.print(ada)
    console.print(bo == "")
}

func described(ages: Dictionary<String, Integer>, name: String): String {
    var age = ages[name]
    fallback age != null
    return "{name} is {age}"
}
```
```output
ada is 36
true
```

In a constructor the `if` stays, since [a constructor has no `fallback`](#fallback-is-not-allowed-in-a-constructor).

Several such `if`s in a row stay as they are, since each asks its own question:

```gdscript piece
func word_for(count: Integer): String {
    if count == 1 {
        return "one"
    }
    if count == 2 {
        return "two"
    }
    return ""
}
```

### `fallback` is not allowed in a constructor

The caller would get an object that is only half set up and couldn't tell. Use `crash` when something must be there:

```gdscript title=constructor_fallback_error/constructor_fallback_error.spite entry error
uses console = Console()

var ready = false

func ConstructorFallbackError() {
    fallback ready
    console.print("ready")
}
```
```diagnostic
'fallback' is not allowed in a constructor: a constructor is setup, not logic
```

## `crash`

`crash condition` stops the program when the condition is false:

```gdscript title=crash_guard/crash_guard.spite entry
uses console = Console()

var names = Dictionary<String, String>()

func CrashGuard() {
    names["ada"] = "Ada Lovelace"
    var name_length = full_name_length("ada")
    console.print(name_length)
    var description = describe(3)
    console.print(description)
}

func full_name_length(key: String): Integer {
    crash names[key] != null
    return names[key].length
}

func describe(value: Integer): String {
    crash value > -5
    if value > 0 {
        return "positive"
    }
    if value < 1 {
        return "not positive"
    }
    crash
}
```
```output
12
positive
```

`crash` alone marks a place that can't be reached. In a constructor, `crash` is how a program that can't start says so.

You write no message. The report names the line and shows the values, and that can't go out of date.

If the compiler can already see that a `crash` always stops the program, it is a compile error. A library can use this to check your code while compiling
([WHY.md](WHY.md#your-architecture-proven-by-the-compiler)).

### `crash` on a `Boolean?` halts on `false` too

`crash flag` asks for a yes, and neither `null` nor `false` is one. The same goes for `fallback flag`. To check only that the flag is there, compare it
with `null`, `crash flag != null`.

### An answer is used

A function that returns something does so for a reason. Calling it and ignoring what it returns is an error:

```gdscript title=dropped_answer_error/dropped_answer_error.spite entry error
uses console = Console()

var names = ["Ada", "Grace"]

func DroppedAnswerError() {
    names.contains("Ada")
    console.print(names.count)
}
```
```diagnostic
'names.contains("Ada")' answers a 'Boolean' and drops it: an answer must be used, at least with 'fallback names.contains("Ada")' to carry on without it or 'crash names.contains("Ada")' when that is a bug
```

If you don't care, say so. Both are one line:

```gdscript piece
fallback file.write_string(text)
crash file.write_string(text)
```

The first may fail, and then there is nothing more to do here. The second must not fail.

A walk that drops what it gets is an error too. Use `speeds.map_described()` and not `speeds.each_described()` when `described` returns something.

### What a crash reports

```text
spite: the program stopped at crash_report/crash_report.spite:15 in CrashReport.check, site 8f08ef15 (value=-9, limit=0)
spite.fallback	79e17209	crash_report/crash_report.spite:24	CrashReport	price_of	returned=0	repeated=2
spite.frame	crash_report/crash_report.spite:15	CrashReport	check
spite.frame	crash_report/crash_report.spite:9	CrashReport	CrashReport
```

It goes to the error stream, and the exit code is 1. From top to bottom:

- **Where, and the values there.** First the values in the condition, from left to right, then the other locals and attributes of the function, up to 12.
  What is missing is named: `flags[5] is missing: index 5, count 2`, `scores[player] is missing: key "bea"`, `rig.skeleton is null`. Long texts are cut.
- **The last fallbacks**, up to 32. A guard that ended a function a moment ago often explains the crash. `returned` is what that function gave back:
  `null` for a `T?`, `0` for a number, `false`, `""` for a text, `empty` for a list or dictionary, and `Point()` for an object made with
  no arguments. Only a line that can say where a value went missing is listed:
  - A `fallback` in a function that answers nothing isn't listed, since it handed nothing on that could be wrong later.
  - A `fallback` that only hands on what a call already said, as `fallback user` after `var user = find(name)`, isn't listed when `find`
    lists its own: you see the line where the value first went missing.
  - A `fallback` that only compares what its function was given, as `fallback number < 30`, isn't listed when every call of that function
    asks its answer at once (`if is_small(number) {`).
- **The calls** that led here, the innermost first. `started` marks a place where the compiler ran the call beside its caller.

Only your code and your packages are listed, not the standard library.
A number that does not fit, or a division by zero, inside the standard library prints the same `spite.frame` lines
under its message, so you see which line of yours asked for it.

`site` is a number for that `crash` in the code. It stays the same when other lines move, so you can recognise a crash that happens again. The file
`<name>.crashes` beside the executable has the condition for each.

A `fallback` prints nothing when it is taken, since that is normal and may happen thousands of times. A function did nothing and you want to know
why? Build with `--trace-fallbacks`: it prints every one as it happens, with `returned=nothing` for a function that answers nothing. One that a build setting already decides while compiling, such as `fallback build.server`, is never listed.

### A report names what is written

The report, its fallbacks and the `.crashes` file name the function you wrote, also when the compiler made its own functions out of it. A crash inside
a tag is in the constructor that the tag stands in, and the values are yours and not the ones the compiler keeps for the tag. The
`spite.frame`, `spite.function` and `spite.caller` lines do the same, and so does the `removed` line of a reload:

- The tags, and a block or brace among them, are the constructor they are written in, at their own line.
- Making the defaults of a class is its constructor, at the default's line.
- A function the compiler needs only for itself is left out.
- A loop that ran on several threads at once reads as one that ran in order, with everything that called it.

If the compiler made two functions out of the same line, you see that line once. `repeated=` still counts the calls that you wrote.
An error that goes through your tags says `the markup at shelf.spite:6`.

If the compiler finds an error in code it wrote for your markup, about a name you never wrote, the message says that the mistake is the compiler's.

### A report leaves out what only a development build calls

A build with `--hot-reload` or `--repl` has functions that a release build doesn't, for example to keep an object over a reload. They are left out of
the report, so the same crash reads the same in both builds.

### A report needs no memory

A crash may come from the very thing a report would need: the memory is damaged, or there is none left. So the program sets a small room aside when it
starts, and the report is written there. If the report itself runs into the damage, you get what was written until then.

### A function the compiler writes has a place

Some functions in a report you didn't write: a setter, a constructor made from the defaults, a piece of markup that runs again. They are named by
the line they stand for, such as the attribute's.

A crash inside `dispose_foreign_resources()` names the line where the object was let go: where a local ends, an attribute is given another value or a list is cleared. Both
builds name the same callers for it, and for every other call the compiler writes: `equals` behind `==`, a getter, a setter, a singleton's constructor.

### A crash names the same file on every machine

Paths start at the program's folder, never at the disk: `crash_report/crash_report.spite`. Files of a package start at the package's folder, files of
the library with `spite_standard_library://`.

### Why a crash carries no message

A message is written once and goes out of date when the code changes. The line of code and the values say more. If you
want to warn someone who changes the code later, write a test or a `crash` that fails.

### What a native fault reports

Some failures happen below Spite. A C library reads through a bad pointer, or a function calls itself until there is no more room. The program
can't go on, but it still tells you:

```text
spite.fault	stack-overflow	native_fault_stack/native_fault_stack.spite:10	NativeFaultStack	descend	code=0xc00000fd	at=native_fault_stack.exe+0x1029
spite.function	NativeFaultStack.descend
spite.caller	NativeFaultStack.descend	repeated=2931
```

| Part | What it says |
|---|---|
| `stack-overflow` | what happened: also `read-violation`, `write-violation`, `execute-violation`, `illegal-instruction`, `integer-division-by-zero`, `heap-corruption`, `abort`, or `fault` for anything else |
| the place | the Spite function it happened in, with the line that function starts on. `-` when it was in a library |
| `address=` | the memory that couldn't be read or written |
| `code=` | the system's number for it, the same on Windows and Linux |
| `at=` | the file with the failing instruction, and where in it: a library says `library.dll+0x1029` or `library.so+0x1029`, and an address in no file is written alone |
| `foreign=`, `library=`, `from=` | the C function that was running, its library, and the line of Spite that called it. Left out on a thread that C made and that never called your program, since nothing says which call made it |
| `spite.function`, `spite.caller` | the function, and those that called it |
| `spite.map` | stands instead of the names when the `.functions` file is another build's, or can't be read |

### Every thread keeps room for the report

A function that never stops calling itself fills its thread's stack. Each thread keeps 64 KB free for the report, so you get one on every thread, also
on one that a C library made and that called your program. It doesn't matter whether Spite or a C function used up the rest.
A thread that has only run C so far has no such room, and an overflow there may end the program without a report.

A thread has 64 MiB of stack, and 1 GiB in a development build, where each call needs more. Only the part that was used takes memory.

### Where the names come from

The names come from the file `<name>.functions` beside the executable. Two names on one line mean that both functions had the same code and are now
one. A `-` is code that the compiler wrote for itself.

Copy the two files together. The executable knows its own file, and names no function from another build's:

```text
spite.map	the .functions file beside this program is from another build, so no function is named
```

When the file isn't there, or can't be read, the line names the one that was looked for:

```text
spite.map	the .functions file can't be read, so no function is named: /home/pets/.spite/build/pets.functions
```

### A fault a foreign library catches itself

Some C libraries fault on purpose and catch it, such as a graphics driver that tries out memory. On Windows, the library gets to handle its own
faults first, and only what it leaves is reported. On Linux, the library puts in a signal handler of its own while it tries, and puts back the one it
found. A fault after that is reported as before. Both are the same in a development build.

### Who called the C function

`from=` is the line that called the C function. The functions that led there stand below as `spite.caller`, as for any other fault. The first one is the
function `from=` lies in. In a line you send to a running program, the list ends where the line began.

When C called a function of the program back and the fault or the stop lies in there, the list goes on through the C function to the line that
called it, and so on through calls that lie inside each other. On a thread that C started, it ends at the first function C called.

### A C++ exception through a Spite frame

A C++ library has to catch its exceptions before it returns to Spite. If one would travel through a Spite function, for example out of a callback, the
program stops and reports where it was thrown, with `code=0xe06d7363`.

On Linux the C++ library stops the program itself, after writing its own line. The report says `abort` with `code=0x40000015`, the C call
that was running and its callers. It does not say where the exception was thrown or what it said.

### When the C library stops the program

On Linux, a C library that finds a fault of its own, such as `free` of an address inside a block, writes a line and stops the program. The
report follows that line. It says `heap-corruption` when the line is about the heap, and `abort` otherwise, with the C call that was running and
its callers.

## What it costs at run time

- **Narrowing costs nothing.** It is worked out while compiling.
- **A `T?` of an object** is only its pointer. A `T?` of a number is the number with a flag beside it.
- **A `fallback` or `crash` that passes** is one comparison. A `fallback` that is taken also notes its place.
- **A report** is only put together when the program crashes.
- **The handler for native faults** is a few kilobytes in every program and does nothing until there is a fault.

---

Next: [Functions and operators](functions_and_operators.md), functions, calls, operators and their rules.
