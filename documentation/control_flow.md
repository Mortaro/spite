# Control flow

```gdscript piece
if condition { } else if other_condition { } else { }
while condition { }
switch enemy {
    Player: enemy.hurt()
    Monster: { enemy.die() }
}
```

That is all of it, with `fallback` and `crash`, which leave a function early ([failure.md](failure.md)). There is no `for`, `break`,
`continue` or `? :`.

Before you write a loop, look for a [member template](collections.md#member-templates-loops-you-do-not-write):
`items.filter_in_stock().sum_price()` says more than the loop it replaces, and is as fast.

## `if`

```gdscript title=if_chains/if_chains.spite entry
uses console = Console()

func IfChains() {
    var grades = [95, 72, 40]
    grades.each(show_grade)
}

func show_grade(grade: Integer) {
    var letter = letter_for(grade)
    console.print(grade, letter)
}

func letter_for(grade: Integer): String {
    if grade >= 90 {
        return "A"
    }
    if grade >= 70 {
        return "B"
    }
    return "C"
}
```
```output
95 A
72 B
40 C
```

Conditions are joined with `and`, `or` and `not`. The right side is only looked at when the left side hasn't decided.

An `if` also teaches the compiler something. After `if found { ... }` on a value that may be null, `found` is there inside the block.
After `if found == null { return -1 }`, it is there for the rest of the function ([failure.md](failure.md#narrowing)). The `else` of an
`if found == null` knows it too.

An `if` that does nothing but leave the function without an answer is written as a `fallback`
([failure.md](failure.md#an-if-that-only-returns-what-a-fallback-returns-is-a-fallback)).

### A condition is the cast to Boolean

A condition doesn't have to be a `Boolean`. These count as false: `null`, `0`, and anything empty, such as `""` or a list without
items. Everything else is true:

| Condition | True when |
|---|---|
| `if name { }` | the text `name` has at least one letter |
| `if items { }` | the list `items` has at least one item |
| `if count { }` | the number `count` isn't 0 |
| `if target { }` | `target` isn't `null` |

To ask only whether a value is there, whatever it is, [compare it with `null`](#presence-is-asked-with-null).

What decides is the cast constructor `Boolean(from: value)`. It works for your own collections as soon as they have an `is_empty`. For another
class, write one in `spite/boolean.spite`: `func Boolean(from: Inventory): Boolean`. It may only read
([classes_and_files.md](classes_and_files.md#a-cast-constructor-taking-a-type)).

### A condition on a union asks the member it holds

A value of a union is asked the way a value of the member it holds would be: `0` and `""` count as false in a union of `Integer` and
`String`, and so does `null` in a `Mixed?`. A member that can never be false, an ordinary object, counts as true. A union whose
members can never be false only asks whether the value is there, and costs nothing more.

```gdscript piece
union Mixed {
    Integer
    String
}

uses console = Console()

func show(value: Mixed?) {
    if value {
        console.print("neither null, 0 nor an empty text")
    }
}
```

### The left of `and` is there for the right

Whatever the left side of an `and` has checked is known on its right, in every condition, however long it is:

```gdscript piece
if stall and stall.animal and stall.animal.class == Dog {
    console.print(stall.animal.name)
}
```

### One decision at a time

An `if`/`else` directly inside a branch of another `if`/`else` is an error. The reader would have to keep both in mind:

```gdscript title=nested_decision_error/nested_decision_error.spite entry error
uses console = Console()

func NestedDecisionError() {
    show(3, true)
}

func show(count: Integer, loud: Boolean) {
    if count == 0 {
        console.print("none")
    } else {
        if loud {
            console.print("{count} apples!")
        } else {
            console.print("{count} apples")
        }
    }
    console.print("counted")
}
```
```diagnostic
this 'if'/'else' is inside a branch of another 'if'/'else': move it into a function named for what it decides
```

Give the inner decision a name:

```gdscript title=nested_decision/nested_decision.spite entry
uses console = Console()

func NestedDecision() {
    show(3, true)
}

func show(count: Integer, loud: Boolean) {
    if count == 0 {
        console.print("none")
    } else {
        announce(count, loud)
    }
    console.print("counted")
}

func announce(count: Integer, loud: Boolean) {
    if loud {
        console.print("{count} apples!")
    } else {
        console.print("{count} apples")
    }
}
```
```output
3 apples!
counted
```

A chain of `else if` is fine, and so is an `if` without `else` inside a branch. In [markup](markup.md#a-choice-inside-a-choice), branches that
place tags may be nested.

### No `else` behind a body that leaves

A body that ends in a `return` or a bare `crash` never reaches the line after it. So whatever comes next is written as lines of its own, without
an `else`, as in `letter_for` above. `else if` and `else` are for bodies that go on:

```gdscript title=chain_that_goes_on/chain_that_goes_on.spite entry
uses console = Console()

func ChainThatGoesOn() {
    var counts = [1, 2, 7]
    counts.each(show)
}

func show(count: Integer) {
    if count == 1 {
        console.print("one")
    } else if count == 2 {
        console.print("a pair")
    } else {
        console.print("many:", count)
    }
    console.print("shown")
}
```
```output
one
shown
a pair
shown
many: 7
shown
```

`if`s in a row that can't both be true are such a chain. They can't both be true when they compare one value with two different constants, enum
values or classes, or when one asks the opposite of the other. An `if` whose body may change what the next one asks stays on its own.

### An `if` inside an `if` is one `and`

Two `if`s with nothing between them are one condition, and the compiler asks for that:

```gdscript piece
func stamp_of(path: Path): String {
    var file = File(path)
    var modified = file.last_written()
    var size = file.byte_count()
    if modified and size != null {
        return "{modified}-{size}"
    }
    return "missing"
}
```

## `while` is the only loop

```gdscript title=while_basics/while_basics.spite entry
uses console = Console()

func WhileBasics() {
    var names = ["alpha", "beta", "gamma"]
    var index = 0
    while index < names.count {
        var name = names[index]
        var number = index + 1
        console.print("{number}. {name}")
        index = index + 1
    }
}
```
```output
1. alpha
2. beta
3. gamma
```

The condition `index < names.count` proves that `names[index]` is there, so you need no check.

To stop early, say so in the condition:

```gdscript title=early_exit/early_exit.spite entry
uses console = Console()

func EarlyExit() {
    var words = ["alpha", "beta", "stop", "gamma"]
    var index = 0
    while index < words.count and words[index] != "stop" {
        console.print(words[index])
        index = index + 1
    }
    console.print("stopped at", index)
}
```
```output
alpha
beta
stopped at 2
```

There is no `for`, so that you reach for a function with the member's name before you write a loop:

```gdscript title=for_rejected/for_rejected.spite entry error
uses console = Console()

func ForRejected() {
    var numbers = [1, 2, 3]
    for number in numbers {
        console.print(number)
    }
}
```
```diagnostic
Spite has no 'for'
```

**A loop that a template can say is that template.** Walking a list from start to end to do one thing with each item, such as calling a
function, adding up or collecting, is `names.each(show)`, `items.sum_price()` or `items.map_name()`. Counting numbers is
`(1..count).map(square)` ([ranges](collections.md#a-range-of-numbers)). Write a `while` for a loop that does more.

**A loop must be able to end.** `while true` is an error, and so is a loop whose condition nothing in the loop changes, not in the
functions it calls either. So is one that counts away from its end, as `while index < 10` with only `index = index - 1` in it. Write what ends it: `while running`, with `running = false` where it stops. A loop that waits, sleeps or
reads input may run on as long as something can change what it asks. If no line of the program ever does, it is an error too:

```text
error: once this loop starts, it only waits, forever: nothing ever sets 'running' to false, ...
```

A loop left by a `return` or by the end of the program is fine.

### A program that runs on

A game, a server or a program that watches a folder runs until something ends it. Its loop asks for exactly that, so whoever reads the
`while` knows when it is over. A game asks its [window](../standard_library/documentation/window.md): `while window.is_open`. Any other program
asks whether it is [asked to close](programs.md#asked-to-close): `while not program.is_asked_to_close`. A program that ends by itself
keeps an attribute for it, and the line that ends the program sets it to `false`:

```gdscript title=ticker/ticker.spite entry
uses console = Console()
uses program = Program()

var running = true
var ticks = 0

func Ticker() {
    while running {
        tick()
        var pause = Duration(10, 'milliseconds')
        program.sleep(pause)
    }
    console.print("goodbye")
}

func tick() {
    ticks = ticks + 1
    console.print("tick", ticks)
    fallback ticks == 3
    running = false
}
```
```output
tick 1
tick 2
tick 3
goodbye
```

That is better than a `while true` with a way out hidden somewhere inside: the end has a name, any function can bring it about, and what stands
after the loop, like the goodbye here, always runs.

**A loop must be able to go round twice.** One that always ends in its first round is an `if`.

`while node { ... }` on a value that may be null knows inside that it is there, which is how you walk a chain
([failure.md](failure.md#narrowing-a-path)). After `while found == null { ... }`, `found` is there.
Asking for a class works as well: `while tree.class == Branch and tree.inner { tree = tree.inner }`.


### What a loop doesn't change stands before it

A line that does the same in every pass stands before the `while`. Then it is clear at a glance that it doesn't depend on the pass:

```gdscript title=before_the_loop/before_the_loop.spite entry
uses console = Console()

func BeforeTheLoop() {
    show(["one", "two"], 2)
}

func show(words: List<String>, factor: Integer) {
    fallback factor > 0
    var is_large = factor > 1
    var index = 0
    while index < words.count {
        console.print(words[index], is_large)
        index = index + 1
    }
}
```
```output
one true
two true
```

A line stays in the loop when moving it could change the program. `factor * 2` is such a line: it stops the program when the number doesn't fit, so before the
loop it would also stop a program whose loop never runs. So does a `fallback` with code after the loop: it would skip that code when there is nothing to walk.

## `switch` over a union

A `switch` chooses by the class of a value. In each case the value is known to be of that class:

```gdscript title=switch_cases/cat.spite
func get_sound(): String {
    return "meow"
}
```
```gdscript title=switch_cases/dog.spite
func sound(): String {
    return "woof"
}

func get_fetch(): String {
    return "fetches the stick"
}
```
```gdscript title=switch_cases/fish.spite
var fins = 2
```
```gdscript title=switch_cases/switch_cases.spite entry
union Creature {
    Cat
    Dog
    Fish
}

uses console = Console()

func SwitchCases() {
    var dog = Dog()
    describe(dog)
    var fish = Fish()
    describe(fish)
    var cat = Cat()
    describe(cat)
}

func describe(creature: Creature) {
    switch creature {
        Dog: show_trick(creature)
        Fish: console.print("a fish with", creature.fins, "fins")
        Cat: show_sound(creature)
    }
}

func show_trick(dog: Dog) {
    var trick = dog.fetch
    console.print("a dog that", trick)
}

func show_sound(cat: Cat) {
    var sound = cat.sound
    console.print("something that says", sound)
}
```
```output
a dog that fetches the stick
a fish with 2 fins
something that says meow
```

- **Every member needs a case.** There is no "everything else". When you add a class to the union, the compiler shows you every `switch`
  that has to think about it. For a value that may be null, that includes `Null:`.
- **A case is one line**: a call, an assignment, a `return` or a `crash`. If it needs more, give that a function. Then the switch reads like
  a list of what happens to whom.
- **The value is worked out once**, however many cases there are. To read it inside the cases, keep it in a `var` and switch on that.
- **When all cases but one do the same**, write an `if`: `if creature.class == Fish { swim(creature) } else { walk() }`. To ask only what
  a value is, write the question itself: `return creature.class == Fish`.

## `switch` over values

It also chooses by the value of an enum or a `Boolean`:

```gdscript title=value_switch_doc/value_switch_doc.spite entry
enum Light {
    'red'
    'amber'
    'green'
}

uses console = Console()

func ValueSwitchDoc() {
    var wait = seconds_for('amber')
    var next = following('green')
    var word = spoken(2)
    console.print(wait, next, word)
}

func seconds_for(light: Light): Integer {
    switch light {
        'red': return 30
        'amber': return 5
        'green': return 20
    }
}

func following(light: Light): Light {
    switch light {
        'green': return 'amber'
        'amber': return 'red'
        'red': return 'green'
    }
}

func spoken(count: Integer): String {
    if count == 1 {
        return "one"
    }
    if count == 2 {
        return "two"
    }
    return "many"
}
```
```output
5 amber two
```

Here too, every value needs a case:

```gdscript title=missing_value_error/missing_value_error.spite entry error
enum Light {
    'red'
    'amber'
    'green'
}

uses console = Console()

func MissingValueError() {
    var wait = seconds_for('red')
    console.print(wait)
}

func seconds_for(light: Light): Integer {
    switch light {
        'red': return 30
        'green': return 20
    }
}
```
```diagnostic
this switch over 'light' has no case for 'amber'
```

Numbers and texts have too many values to list, so for those you write `if`s. Several `if`s in a row that compare one value with values
of its enum are a `switch`.

### A switch with one exception is an if only when it names every value

Where all values but one do the same, an `if` with an `else` is shorter. But an `else` hides a value you didn't think of. So a `switch` that
leaves one out is an error, also when most of its cases do the same:

```gdscript title=one_exception_and_a_value_left_out/one_exception_and_a_value_left_out.spite entry error
enum Kind {
    'sword'
    'bow'
    'staff'
    'potion'
}

uses console = Console()

func OneExceptionAndAValueLeftOut() {
    var blade = family('sword')
    var drink = family('potion')
    console.print(blade, drink)
}

func family(kind: Kind): Integer {
    switch kind {
        'sword': return 1
        'bow': return 2
        'staff': return 2
    }
}
```
```diagnostic
this switch over 'kind' has no case for 'potion'
```

## `value.class == Class`

This asks whether a value is of a class. Inside the `if`, it is:

```gdscript title=class_test_doc/cat.spite
func sound(): String {
    return "meow"
}
```
```gdscript title=class_test_doc/fish.spite
var fins = 2
```
```gdscript title=class_test_doc/class_test_doc.spite entry
union Creature {
    Cat
    Fish
}

uses console = Console()

func ClassTestDoc() {
    var pet: Creature = Fish()
    var swims = can_swim(pet)
    console.print("swims", swims)
    var fins = fins_of(pet)
    console.print("fins", fins)
    var cat = Cat()
    var cat_fins = fins_of(cat)
    console.print("a cat's fins", cat_fins)
}

func can_swim(creature: Creature): Boolean {
    return creature.class == Fish
}

func fins_of(creature: Creature): Integer {
    fallback creature.class == Fish
    return creature.fins
}
```
```output
swims true
fins 2
a cat's fins 0
```

The test is written on `.class`, since a class is compared with a class. Don't ask what can only have one
answer, such as whether a `Cat` is a `Fish`.

`if creature.class == Cat or creature.class == Fish { }` works as well. Inside, you can do what both can.

#### A `fallback` on several classes

After `fallback creature.class == Cat or creature.class == Fish` or the same `crash`, the rest of the block can do what both can too:

```gdscript title=several_classes_doc/circle.spite
var size = 2
```
```gdscript title=several_classes_doc/square.spite
var size = 3
```
```gdscript title=several_classes_doc/line.spite
var length = 5
```
```gdscript title=several_classes_doc/several_classes_doc.spite entry
union Drawing {
    Circle
    Square
    Line
}

uses console = Console()

func SeveralClassesDoc() {
    var circle = Circle()
    show_size(circle)
    var square = Square()
    show_size(square)
    var line = Line()
    show_size(line)
}

func show_size(drawing: Drawing) {
    fallback drawing.class == Circle or drawing.class == Square
    console.print("size", drawing.size)
}
```
```output
size 2
size 3
```

A value that may be null is there after such a line, since null is none of the tested classes.

#### The `else` knows the one class that is left

When a test rules out every class of a union but one, the `else` is that one. The same holds after an `if` that leaves, in the
last `else` of an `else if` chain, and for `satisfies_type` when only one class doesn't fit:

```gdscript title=class_left_doc/lamp.spite
func switch_on(): String {
    return "on"
}
```
```gdscript title=class_left_doc/cat.spite
func meow(): String {
    return "meow"
}
```
```gdscript title=class_left_doc/dog.spite
func bark(): String {
    return "woof"
}
```
```gdscript title=class_left_doc/class_left_doc.spite entry
union Held {
    Lamp
    Cat
}

union Thing {
    Lamp
    Cat
    Dog
}

uses console = Console()

func ClassLeftDoc() {
    var cat = Cat()
    use(cat)
    var dog = Dog()
    name(dog)
}

func use(held: Held) {
    if held.class == Lamp {
        console.print(held.switch_on())
    } else {
        console.print(held.meow())
    }
}

func name(thing: Thing) {
    if thing.class == Lamp {
        console.print("a lamp")
    } else if thing.class == Cat {
        console.print("a cat")
    } else {
        console.print(thing.bark())
    }
}
```
```output
meow
woof
```

Where two or more classes are left, nothing is narrowed, and neither is a union that may be null, since its null is left too.
A call or a write in between undoes it, as it undoes what an `if` proves.

What one of the tested classes lacks is refused, and the message names every tested class that lacks it:

```text
an Example.Triangle and an Example.Line have no attribute or function 'size'
```

A generic class is named with its types and without parentheses, `found.class == Storage<Health>`:

```gdscript title=generic_class_test_doc/storage.spite
generic $item_type

var items = List<$item_type>()

func held_count(): Integer {
    return items.count
}
```
```gdscript title=generic_class_test_doc/generic_class_test_doc.spite entry
type Counted {
    held_count: Function<Integer>
}

uses console = Console()

func GenericClassTestDoc() {
    var words = Storage<String>()
    words.items.append("hello")
    var counted: Counted = words
    var holds_words = counted.class == Storage<String>
    var holds_numbers = counted.class == Storage<Integer>
    console.print(holds_words, holds_numbers)
    if counted.class == Storage<String> {
        var first = counted.items.first
        crash first != null
        console.print(first)
    }
}
```
```output
true false
hello
```

Inside a generic class, a type it is filled with can be asked for:

```gdscript title=codegen_class_test_doc/find.spite
generic $wanted_type

func first(items: List<CodegenClassTestDoc.Shown>): $wanted_type? {
    var index = 0
    var found: $wanted_type? = null
    while index < items.count {
        var item = items[index]
        if item.class == $wanted_type {
            found = item
        }
        index = index + 1
    }
    return found
}
```
```gdscript title=codegen_class_test_doc/codegen_class_test_doc.spite entry
type Shown {
    class: Class
}

uses console = Console()

func CodegenClassTestDoc() {
    var items = List<Shown>()
    items.append("hello")
    items.append(42)
    var find_text = Find<String>()
    var text = find_text.first(items)
    crash text != null
    var find_number = Find<Integer>()
    var number = find_number.first(items)
    crash number != null
    console.print(text, number + 1)
}
```
```output
hello 43
```

## Presence is asked with `null`

`if count` is false for `0`. To know whether there is a number at all, compare it with `null`:

```gdscript title=is_doc/is_doc.spite entry
uses console = Console()

func IsDoc() {
    var scores = {"ana": 0, "bo": 3}
    show(scores, "ana")
    show(scores, "cy")
}

func show(scores: Dictionary<String, Integer>, name: String) {
    var found = scores[name]
    if found != null {
        console.print(name, "has", found)
    } else {
        console.print(name, "has no points")
    }
}
```
```output
ana has 0
cy has no points
```

`value == null` asks the opposite. Both narrow like any other question, and `fallback count != null` and `crash count != null` work too.

A `Monster` can't be false: it has no conversion to `Boolean`. So `if monster` already asks whether it is there, and `if monster == null` whether it
isn't:

```gdscript title=nobody_is_there/monster.spite
var name = "ogre"
```
```gdscript title=nobody_is_there/nobody_is_there.spite entry
uses console = Console()

func NobodyIsThere() {
    var ogre = Monster()
    greet(ogre)
    greet(null)
}

func greet(monster: Monster?) {
    if monster == null {
        console.print("nobody is there")
        return
    }
    console.print("hello", monster.name)
}
```
```output
hello ogre
nobody is there
```

`not` asks about true and false. `not count` holds for `null` and for `0`, `not name` for `null` and for `""`. For a value that can't be false,
`== null` says the same as `not` in plain words, so that is how it is written:

| The value | Is it there? | Is it missing? | Is it true? | Is it false or missing? |
|---|---|---|---|---|
| `Integer?`, `String?`, `Boolean?`, a list | `count != null` | `count == null` | `count` | `not count` |
| `Monster?`, an enum, a union of such classes | `monster` | `monster == null` | | |

In a generic class, where `$value_type` may be a number or a `Boolean`, `value != null` is the only way that is right for all of them.

## A value narrowed by a type it may fit

A [`type`](values_and_types.md#what-fits-a-type) isn't a class, so a value's class is never equal to one. Ask whether it fits:

```gdscript title=type_test_doc/custom.spite
generic $uniforms_type

var key = "custom"
var uniforms = $uniforms_type()

func render(): TypeTestDoc.Component? {
    return this
}

func strength(): Float {
    return uniforms.strength
}
```
```gdscript title=type_test_doc/glow.spite
var strength = 1.5
```
```gdscript title=type_test_doc/plain.spite
var shown = "plain"

func render(): TypeTestDoc.Component? {
    return null
}
```
```gdscript title=type_test_doc/type_test_doc.spite entry
type Component {
    render: Function<Component?>
}

type AnyCustom {
    key: String
    strength: Function<Float>
}

uses console = Console()

func TypeTestDoc() {
    var glow = Custom<Glow>()
    var plain = Plain()
    var components = List<Component>()
    components.append(glow)
    components.append(plain)
    var index = 0
    while index < components.count {
        var component = components[index]
        var key = key_of(component)
        var shown = shown_of(component)
        console.print(key, shown)
        index = index + 1
    }
    console.print(plain.shown)
}

func key_of(value: Component): String {
    if value.class.satisfies_type(AnyCustom) {
        return value.key
    }
    return "none"
}

func shown_of(value: Component): String {
    if value.class.satisfies_type(AnyCustom) {
        return "strength {value.strength()}"
    }
    return "other"
}
```
```output
custom strength 1.5
none other
plain
```

Inside the `if`, the value can be used as that type. When the value's type already gives the answer, because it is always one class, or a union
whose members all fit or none does, the question is answered while compiling, in a generic class as anywhere else, and the branch that can't
happen is never built.

On a value that may be `null`, asking whether it fits its own union asks whether it is there: `pet.class.satisfies_type(Animal)` on an `Animal?`.

So neither a `type` nor a union is asked for with `value.class == Named`, and a `type` can't be a case of a `switch`.

## An assignment works out its value first

The value is worked out before the place it goes to:

```gdscript piece
var position = 0
var items = [0, 0, 0]

func store() {
    items[position] = moved()
}

func moved(): Integer {
    position = 1
    return 7
}
```

After `store()`, `items` is `[0, 7, 0]`, since `moved()` ran before `position` was read. So if a call might replace the object you write to, name the
object first: `var target = keeper.target`, then `target.body = made()`.

## Nothing after a `return`

A statement after a `return` can never run, so a `return` is the last line of its block.

## `return` casts to the function's type

`return` turns its value into the type the function answers. So a local that only waits to be returned isn't needed:

```gdscript title=returned_conversion/returned_conversion.spite entry
uses console = Console()

func ReturnedConversion() {
    var total = doubled(21)
    console.print(total)
}

func doubled(amount: Integer): Long {
    return amount * 2
}
```
```output
42
```

A decimal that has to become a whole number may not fit, so that needs a line of its own and a check
([values_and_types.md](values_and_types.md#a-number-that-may-not-fit-is-narrowed)):

```gdscript title=returned_local_narrowing/returned_local_narrowing.spite entry error
uses console = Console()

func ReturnedLocalNarrowing() {
    var whole = rounded(2.6)
    console.print(whole)
}

func rounded(scaled: Float): Integer {
    var whole: Integer = scaled.rounded
    return whole
}
```
```diagnostic
this value is a Float, which may not fit in an Integer: write 'var converted: Integer? = value' on its own line
```

Write `var whole: Integer? = scaled.rounded`, then `crash whole != null`, then `return whole`.

---

Next: [Style](style.md), how Spite code is written and why there is one way.
