# Functions and operators

A function takes values, does something, and may return a value:

```gdscript piece
func damage_after_armor(damage: Integer, armor: Integer): Integer {
    return damage - armor
}

func announce(name: String) {
    console.print("{name} enters")
}
```

The type after the colon is what it returns. Without one it returns nothing. `return` is always written, and a function that returns something does so
on [every way through it](failure.md#every-path-ends-in-a-return).

There is one function per name, and an operator such as `+` is a function too. This page shows how to pass functions around, how to give your classes
operators, and what happens when you read or write an attribute.

## What a parameter shares

- **A number, a `Boolean` and an enum value are copied.** Assigning to the parameter changes nothing for the caller.
- **Everything else is shared:** objects, lists, dictionaries, texts. If the function changes the object, the caller sees it.

You write nothing special for either, not in the type and not at the call. If you want a copy, make one with `copy()` or `deep_copy()`
([memory.md](memory.md)).

## Functions are values

The name of a function without parentheses is the function itself. You can keep it, pass it on and call it later. It remembers the object it was taken
from:

```gdscript title=function_values_doc/shouter.spite
func shout(text: String): String {
    return "{text.upper_case}!"
}
```
```gdscript title=function_values_doc/function_values_doc.spite entry
uses console = Console()

func FunctionValuesDoc() {
    var shouter = Shouter()
    var shouted = apply(shouter.shout, "hi")
    var quieted = apply(quiet, "HI")
    console.print(shouted, quieted)
    var remembered = shouter.shout
    var repeated = remembered.call_function("again")
    console.print(remembered.name, repeated)
}

func apply(change: Function<String, String>, text: String): String {
    return change(text)
}

func quiet(text: String): String {
    return text.lower_case
}
```
```output
HI! hi
shout AGAIN!
```

The type lists the parameters and then what it returns:

| Type | The function |
|---|---|
| `Function<String, String>` | takes a `String`, returns a `String` |
| `Function<String, Integer, Boolean>` | takes a `String` and an `Integer`, returns a `Boolean` |
| `Function<Boolean>` | takes nothing, returns a `Boolean` |
| `Function<Nothing>` | takes nothing, returns nothing |

The most common use is a list: `names.map(shout)` collects what `shout` returns for each name
([collections.md](collections.md#passing-a-function-for-each-element)). There are no functions outside classes and no closures, so what a function
needs to know is in its object.

A function value also describes itself: `.name`, `.arguments`, `.returns`, `.declaration`, and `.instance`, the object it runs on.

You can keep functions in a list. Reading one with `[]` gives something that may be missing, as always, and here the loop shows that it is there:

```gdscript title=function_list/function_list.spite entry
uses console = Console()

var steps = List<Function<Integer, Integer>>()

func FunctionList() {
    steps.append(double)
    steps.append(add_one)
    var value = 5
    var index = 0
    while index < steps.count {
        value = steps[index](value)
        index = index + 1
    }
    console.print(value)
}

func double(number: Integer): Integer {
    return number * 2
}

func add_one(number: Integer): Integer {
    return number + 1
}
```
```output
11
```

An attribute can hold a function, often one that may be missing: `var on_press: Function<Nothing>? = null`. Check it and call it:
`fallback button.on_press`, then `button.on_press()`.

The default can be a function of the class itself. It then belongs to the new object, and a copy of the object gets its own:

```gdscript title=own_function_default_doc/holder.spite
uses console = Console()

var name = "nobody"
var act: Function<Nothing> = rest

func rest() {
    console.print(name, "rests")
}
```
```gdscript title=own_function_default_doc/own_function_default_doc.spite entry
func OwnFunctionDefaultDoc() {
    var original = Holder()
    original.name = "jay"
    var copied = original.copy()
    copied.name = "kim"
    original.act()
    copied.act()
}
```
```output
jay rests
kim rests
```

Such an attribute doesn't keep its own object alive ([memory.md](memory.md#cycles-are-freed)).

**A variable never has the name of a function it can see**, since that name already means the function:

```gdscript title=shadowed_function_error/shadowed_function_error.spite entry error
uses console = Console()

func ShadowedFunctionError() {
    var file_stem = file_stem("notes/today.txt")
    console.print(file_stem)
}

func file_stem(path: String): String {
    var parts = path.split("/")
    var last = parts.last
    return last.replace(".txt", "")
}
```
```diagnostic
the variable 'file_stem' has the name of a function of this class, and a function is a value passed by its name: give the variable a name of its own
```

Name it for what it holds, such as `var stem = file_stem("notes/today.txt")`.

### A function that also takes null fits

A function that takes a `Body?` can do everything that one taking a `Body` can, so it fits where `Function<Body, Nothing>` is wanted:

```gdscript title=wider_parameter_doc/hook.spite
var on_enter: Function<Body, Nothing>? = null

func enter(body: Body) {
    fallback on_enter
    on_enter(body)
}
```
```gdscript title=wider_parameter_doc/body.spite
var mass = 1
```
```gdscript title=wider_parameter_doc/wider_parameter_doc.spite entry
uses console = Console()

var _body: Body? = null

func WiderParameterDoc() {
    var body = Body()
    body.mass = 4
    var keep: Function<Body, Nothing> = _set_body
    keep(body)
    var counted: Function<Integer, Integer> = doubled_or_zero
    var doubled = counted(4)
    console.print(doubled)
    var hook = <Hook on_enter={_set_body} />
    hook.enter(body)
    if _body {
        console.print("kept", _body.mass)
    }
}

func doubled_or_zero(number: Integer?): Integer {
    fallback number != null
    return number * 2
}
```
```output
8
kept 4
```

The other way round is an error, since it might be handed a `null`.

A call is not a function. `_keep(null)` runs at once, so it doesn't fit where a function is wanted. Leave the parentheses away:

```gdscript title=call_as_value_error/call_as_value_error.spite entry error
var _body: Body? = null

func CallAsValueError() {
    var keep: Function<Body, Nothing> = _keep(null)
    var body = Body()
    keep(body)
}

func _keep(body: Body?) {
    _body = body
}
```
```gdscript title=call_as_value_error/body.spite
var mass = 1
```
```diagnostic
'_keep(null)' is a call: it runs '_keep' here and gives what it answers, nothing, but a Spite.Function<CallAsValueError.Body, Nothing> is needed, and a function value is written without its arguments, '_keep'
```

The same goes for a function that takes a [`type`](values_and_types.md#what-fits-a-type) the value fits, or a union it belongs to. With `func name_of(named: Named): String`, `dogs.map(name_of)` collects the names of a `List<Dog>` when every `Dog` has what `Named` asks for.

### A function read without its call is not its answer

It is the same the other way round. A function named without `()` is the function and not what it answers, so its answer can't be read from it:

```gdscript title=uncalled_function_error/uncalled_function_error.spite entry error
uses console = Console()

func UncalledFunctionError() {
    var item = Item()
    var size = item.key.length
    console.print(size)
}
```
```gdscript title=uncalled_function_error/item.spite
var name = "ink"

func key(): String {
    return name
}
```
```diagnostic
'key' is a function of Item: write 'key()'
```

If the function takes arguments, the error lists them. A function of the standard library that takes none is told the same way when it's printed: `console.print(weights.sum)` would show the word `sum`.

### Comparing function values

Two function values are equal when they are the same function on equal objects. `===` asks for the very same object:

```gdscript title=function_value_compare_doc/listener.spite
uses console = Console()

var name: String

func Listener(starting_name: String) {
    name = starting_name
}

func heard(amount: Integer) {
    console.print(name, "heard", amount)
}
```
```gdscript title=function_value_compare_doc/function_value_compare_doc.spite entry
uses console = Console()

var handlers = List<Function<Integer, Nothing>>()

func FunctionValueCompareDoc() {
    var ada = Listener("ada")
    var bob = Listener("bob")
    var also_ada = Listener("ada")
    handlers.append(ada.heard)
    handlers.append(bob.heard)
    console.print(ada.heard == also_ada.heard, ada.heard == bob.heard)
    handlers.remove(bob.heard)
    var holds_bob = handlers.contains(bob.heard)
    var holds_ada = handlers.contains(also_ada.heard)
    console.print(holds_bob, holds_ada)
}
```
```output
true false
false true
```

So `list.index_of(handler)`, `list.contains(handler)` and `list.remove(handler)` find a function in a list.

## Variadic arguments

A last parameter written `...name: List<Type>` takes as many values as you give it. Inside, it is an ordinary list:

```gdscript title=variadic_doc/variadic_doc.spite entry
type Named {
    name: String
}

uses console = Console()

func VariadicDoc() {
    var line = joined("-", "a", "b", "c")
    console.print(line)
    var nobody = joined("-")
    console.print("[{nobody}]")
    var aria = Guest("Aria")
    var bram = Guest("Bram")
    greet(aria, bram)
}

func joined(separator: String, ...words: List<String>): String {
    return words.join(separator)
}

func greet(...visitors: List<Named>) {
    visitors.each(say_hello)
}

func say_hello(visitor: Named) {
    console.print("hello {visitor.name}")
}
```
```gdscript title=variadic_doc/guest.spite
var name: String

func Guest(new_name: String) {
    name = new_name
}
```
```output
a-b-c
[]
hello Aria
hello Bram
```

`console.print` is such a function. Give the values one by one; a whole list is not one of them:

```gdscript title=variadic_not_a_list/variadic_not_a_list.spite entry error
uses console = Console()

func VariadicNotAList() {
    shout("a", "b")
}

func shout(...words: String) {
    console.print(words)
}
```
```diagnostic
'...words' receives the arguments as a list: write '...words: List<Type>'
```

## Plain values where a `type` is wanted

A parameter can be a `type`, which says what a value must have ([classes_and_files.md](classes_and_files.md)). Numbers, `Boolean`s and enum values fit
one as well as objects do. `type Shown { class: Class }` takes everything, since every value has a class.

A `T?` fits only if `null` can do what the `type` asks. For text it can, so `console.print(found)` and `"[{found}]"` show `null` for a missing value.
Everywhere else, check it first.

### `null` only goes where a `T?` is wanted

`null` is never turned into `0`, `""` or an empty object for you. Returning it from a function that promises a `Crate` is an error:

```gdscript piece
func packed(): Crate {
    return null
}
```

Write `Crate?` if there may be none. The same goes for an attribute, so `var target: Pet = null` is an error. Give it no default and set it in the
constructor ([classes_and_files.md](classes_and_files.md#an-attribute-the-constructor-fills-has-no-default)), or write `Pet?`.

## A function taking a union or a type is copied per argument type

For a parameter that is a `type` or a union, the compiler makes one version of the function for each class you call it with. `shown(cat)` runs a version
written for a `Cat`, so nothing is looked up while the program runs. Versions that come out the same are kept once
([optimizations.md](optimizations.md#functions-whose-machine-code-is-the-same-are-one)).

You notice it in one place. Each version has to be right for its class, so an error can name a line inside the function and the call that led to it:

```gdscript piece
type Stocked {
    class: Class
}

func Armory() {
    var healths = List<Health>()
    stocked(healths)
}

func stocked(items: List<Stocked>) {
    var sword = Sword()
    items.append(sword)
}
```

A `List<Health>` may be passed as a `List<Stocked>`, as long as the function only does what a `List<Health>` can. Reading fits. Appending a `Sword`
doesn't, and that is the error here.

A value whose class is only known while the program runs, such as an item of a `List<Named>`, uses the function as you wrote it.

### A copy keeps what each line means

A version for one class never reads a line in another way than you wrote it. `attribute.class` on an `Attribute` is the class of what it holds. Handed
to `kind_of`, which takes any printable value, the attribute is just a value, and there `value.class` is `Attribute`:

```gdscript title=spite/string.spite
func String(from: Shelf.Crate): String {
    return "crate of {from.count}"
}
```
```gdscript title=shelf/crate.spite
var count = 4
```
```gdscript title=shelf/shelf.spite entry
uses console = Console()
var crate = Crate()

func Shelf() {
    load "../spite"
    attributes.each(show)
}

func show(attribute: Attribute<Console.Printable>) {
    var kind = kind_of(attribute)
    console.print(attribute, kind, attribute.class == Crate)
}

func kind_of(value: Console.Printable): String {
    if value.class == Crate {
        return "a crate"
    }
    return "an attribute"
}
```
```output
crate an attribute true
```

## Every operator is a function

Write the function, and your class has the operator:

| Operator | Function |
|---|---|
| `a + b` | `sum(b)` |
| `a - b` | `subtract(b)` |
| `a * b` | `multiply(b)` |
| `a / b` | `divide(b)` |
| `a % b` | `remainder(b)` |
| `-a` | `get_negated()` |
| `a == b`, `a != b` | `equals(b)` |
| `a < b`, `a >= b` | `less_than(b)` |
| `a > b`, `a <= b` | `greater_than(b)` |
| `a[x]` | `get_at(x)`, which returns a `T?` |
| `a[x] = v` | `set_at(x, v)` |

```gdscript title=operators_as_functions/money.spite
var cents: Integer

func Money(starting_cents: Integer) {
    cents = starting_cents
}

func sum(other: Money): Money {
    return Money(cents + other.cents)
}

func equals(other: Money): Boolean {
    return cents == other.cents
}

func greater_than(other: Money): Boolean {
    return cents > other.cents
}
```
```gdscript title=operators_as_functions/operators_as_functions.spite entry
uses console = Console()

var _wallet_cents = 150
var _expected_total_cents = 200

func OperatorsAsFunctions() {
    var wallet = Money(_wallet_cents)
    var found = Money(50)
    var total = wallet + found
    console.print("total cents", total.cents)
    var two_hundred = Money(_expected_total_cents)
    var is_two_hundred = total == two_hundred
    console.print("equal", is_two_hundred)
    console.print("greater", total > wallet)
}
```
```output
total cents 200
equal true
greater true
```

Without the function, the error tells you what to write:

```gdscript title=operator_missing_error/money.spite
var cents: Integer

func Money(starting_cents: Integer) {
    cents = starting_cents
}
```
```gdscript title=operator_missing_error/operator_missing_error.spite entry error
uses console = Console()

func OperatorMissingError() {
    var one = Money(1)
    var two = Money(2)
    console.print(one + two)
}
```
```diagnostic
needs it to define 'sum(other)'
```

The right side is cast to what the function takes, like any argument: `price == "10"` works when there is a `Price(from: String)`. If it can't be
cast, that is an error and never simply `false`.

A value held as a `type` or a union has the operator when the `type` names its function, or when every class of the union has it.

`get_at` returns a `T?`, since there may be nothing at that index. Only one that returns its own class may leave the `?` away, so that lookups chain:
`json["player"]["name"]`.

`and`, `or` and `not` are no functions. The right side of `and` and `or` runs only when it is needed.

### A comparison is a call on its left side

`a < b` asks `a`, so `b` has to fit into the type of `a`. A `Long` may not fit into an `Integer`, so `count < total` is written as `total > count`:
the wider number stands on the left.

When neither side fits into the other, such as an unsigned number beside one that may be negative, it is an error. Cast one of them first:

```gdscript title=comparison_call/comparison_call.spite entry error
uses console = Console()

var _huge: UnsignedLong = 7
var _below_zero = -1

func ComparisonCall() {
    compare(_huge, _below_zero)
}

func compare(big: UnsignedLong, small: Integer) {
    console.print(big == small)
}
```
```diagnostic
this value is an Integer, which may not fit in an UnsignedLong: write 'var converted: UnsignedLong? = value' on its own line
```

Both sides run, the left one first, also where one of them is `null`. Only `and` and `or` leave their right side out:

```gdscript title=sides/sides.spite entry
uses console = Console()

func Sides() {
    var is_one = counted("left") == found("right")
    var is_both = is_one and counted("never") == 1
    console.print(is_one, is_both)
}

func counted(name: String): Integer {
    console.print(name)
    return 1
}

func found(name: String): Integer? {
    console.print(name)
    fallback name == "here"
    return 1
}
```
```output
left
right
false false
```

### Comparisons beside each other

`left < 0 == right < 0` asks whether both comparisons say the same. The order comes first and the `==` after it, also with `!=`, and the compiler
writes the brackets into your file:

```gdscript title=same_sign/same_sign.spite entry
uses console = Console()

func SameSign() {
    compare(-1, -1, 5)
    compare(-1, 1, 5)
}

func compare(left: Integer, right: Integer, most: Integer) {
    var is_same_sign = (left < 0) == (right < 0)
    var is_rising = left < right and right < most
    console.print(is_same_sign, is_rising)
}
```
```output
true false
false true
```

`low < value < high` becomes `low < value and value < high`. If the one in the middle calls a function, it would be called twice, so it is an error: keep it
in a `var` first.

Nothing else is possible, since the answer of a comparison is a `Boolean`, and a `Boolean` has an `equals` but no `less_than`. `ready < true` is an error
like the call `ready.less_than(true)`, and so is `<`, `<=`, `>` or `>=` on any class that doesn't write that function, and
[on an enum](values_and_types.md#an-enum-has-no-order).

### Every class has equals

A class without an `equals` gets one that compares all attributes with their own `==`, private ones included. Two `Point(1, 2)` are equal, and so are
two lists of equal points.

- Lists are equal when they hold equal items in the same order, dictionaries when they hold equal values under the same keys.
- Values of different classes are never equal, and `null` is equal only to `null`. Two numbers are the exception: values typed
  [`Number`](values_and_types.md#a-number-library-declares-the-type-it-needs) are equal when they are worth the same, whatever their classes.
- Objects that point back at each other are fine. A tree and its `deep_copy()` are equal. A branch copied alone has no parent, so it
  differs from the branch it was copied from.
- A singleton is one object, and so is a class held as a `Class`. An enum is compared by its value.
- Who listens to an object is not compared. Write your own `equals` if it should be.

If you write your own, it takes the class itself: `func equals(other: Money): Boolean`, and in a generic class `other: Holder`. A class with its own `equals` can't be the key of a
`Dictionary`, which looks objects up by identity.

### The same instance

`==` asks whether two objects are equal. `===` asks whether they are one and the same object, and `!==` is the opposite. Neither calls a function, and
neither needs a `null` check first:

```gdscript title=same_instance_doc/label.spite
var text: String

func Label(starting_text: String) {
    text = starting_text
}

func name_of(): String {
    return "label {text}"
}
```
```gdscript title=same_instance_doc/same_instance_doc.spite entry
type Part {
    name_of: Function<String>
}

uses console = Console()

func SameInstanceDoc() {
    var parts = List<Part>()
    var title = Label("title")
    var copied = Label("title")
    parts.append(copied)
    parts.append(title)
    var place = place_of(parts, title)
    console.print(place, copied == title, copied === title, copied !== title)
}

func place_of(parts: List<Part>, wanted: Part): Integer {
    var index = 0
    while index < parts.count {
        var part = parts[index]
        if part === wanted {
            return index
        }
        index = index + 1
    }
    return -1
}
```
```output
1 true false true
```

It also works between two `type`s, and compares the objects that they hold:

```gdscript title=same_instance_between_types_doc/panel.spite
var name = "panel"
var width = 40
```
```gdscript title=same_instance_between_types_doc/same_instance_between_types_doc.spite entry
type Component {
    name: String
}

type Region {
    width: Integer
}

uses console = Console()

func SameInstanceBetweenTypesDoc() {
    var panel = Panel()
    var other = Panel()
    var same = is_the_region(panel, panel)
    var separate = is_the_region(panel, other)
    console.print(same, separate)
}

func is_the_region(value: Component, target: Region): Boolean {
    return value === target
}
```
```output
true false
```

`===` on numbers, texts, `Boolean`s and enums is an error, since those are values and not objects. So is comparing two classes that can never be the
same.

You rarely need it. It is right for questions such as "is this the child that was clicked". If a class is asked about anywhere, the compiler can no
longer save copies of it, since you could tell the difference.

## Setter/getter interception

Reading or writing an attribute calls a function when there is one. `person.age = 1` calls `set_age(1)`, and reading `person.age` calls `get_age()`:

```gdscript title=interception/account.spite
var balance: Integer
var owner: String

func Account(starting_balance: Integer, starting_owner: String) {
    balance = starting_balance
    owner = starting_owner
}

func set_<attribute: AttributeDeclaration>(value: attribute.class) {
    attributes[attribute].value = value
}

func get_<attribute: AttributeDeclaration>(): attribute.class {
    return attributes[attribute].value
}

func set_owner(new_owner: String) {
    attributes["owner"].value = new_owner.upper_case
}

func get_owner(): String {
    return attributes["owner"].value
}
```

```gdscript title=interception/interception.spite entry
uses console = Console()

func Interception() {
    var account = Account(100, "ann")
    account.balance = account.balance + 20
    console.print("balance", account.balance)
    account.owner = "bob"
    console.print("owner", account.owner)
}
```
```output
balance 120
owner BOB
```

`owner` has its own setter here. `balance` hasn't, so the templates `set_<attribute>` and `get_<attribute>` get it. A template answers for all attributes
that have no function of their own ([metaprogramming.md](metaprogramming.md)).

If the object is held as a `type` or a union, the setter that runs is the one of its real class:

```gdscript title=setters_through_a_type/cat.spite
var lives = 9

func set_lives(value: Integer) {
    attributes["lives"].value = value.clamp(0, 9)
}
```
```gdscript title=setters_through_a_type/dog.spite
var lives = 1
```
```gdscript title=setters_through_a_type/setters_through_a_type.spite entry
type Lived {
    lives: Integer
}

uses console = Console()

func SettersThroughAType() {
    var tom = Cat()
    var rex = Dog()
    var lived = List<Lived>()
    lived.append(tom)
    lived.append(rex)
    lived.each(revive)
    console.print(tom.lives, rex.lives)
}

func revive(one: Lived) {
    one.lives = one.lives + 10
}
```
```output
9 11
```

If one class of a union has no such attribute, or no value fits all of them, the write is an error. Use a `switch` and write it in each case.

Every read calls the getter again. If the getter may return something else the next time, keep the value in a `var` before you check it.

### Every attribute has a setter and a getter

The rule is the same everywhere: outside the class, inside it and in the constructor. A setter that keeps a value in bounds therefore also does so for
the first value:

```gdscript title=interception_inside/thermostat.spite
var changes = 0
var target: Integer

func Thermostat(starting_target: Integer) {
    target = starting_target
}

func set_target(value: Integer) {
    changes = changes + 1
    attributes["target"].value = value.clamp(10, 30)
}

func warm_up() {
    target = target + 15
}
```
```gdscript title=interception_inside/interception_inside.spite entry
uses console = Console()

func InterceptionInside() {
    var thermostat = Thermostat(25)
    console.print(thermostat.target, thermostat.changes)
    thermostat.warm_up()
    console.print(thermostat.target, thermostat.changes)
}
```
```output
25 1
30 2
```

The default of an attribute is where it starts and doesn't run the setter. A value read from JSON or bytes does
([json.md](json.md#a-value-from-outside-goes-through-the-setters)).

You don't have to write any of them. An attribute without a setter or getter has one that only stores and reads, which costs nothing while the program
runs. [Reflection](reflection.md) lists them like the ones you write.

### A setter takes what its attribute holds

In a class with an attribute `age`, a function `set_age` with one parameter is its setter. It takes what the attribute holds and returns nothing. The
parameter may have another type if one goes into the other, such as a `Float` for an `Integer`. Any other form is an error that shows both ways out:

    machine.spite:10: error: '_set_tier' is the name of the setter of '_tier', and this function takes 'Gear?' and answers 'Integer': give it another name, or make it 'func _set_tier(leaving: Integer)'

With no parameter or several, it is an ordinary function that happens to have the name, and writing the attribute doesn't call it. The same is true of
a `get_age` that takes something.

### A setter as a function value

A setter is a function, so you can pass it on. Here, whatever the loader loads ends up in `_body`:

```gdscript piece
var _body: Body? = null

func wire(loader: Loader) {
    loader.on_load = _set_body
}
```

### The storage behind the accessors

Inside its own setter, writing `age = value` would run the setter again. There you write to the storage, `attributes["age"].value`:

```gdscript title=storage_behind_the_accessors/lamp.spite
uses console = Console()

var level = 0

func set_level(value: Integer) {
    if attributes["level"].value != value {
        console.print("level", attributes["level"].value, "to", value)
    }
    attributes["level"].value = value
}
```
```gdscript title=storage_behind_the_accessors/storage_behind_the_accessors.spite entry
func StorageBehindTheAccessors() {
    var lamp = Lamp()
    lamp.level = 3
    lamp.level = 3
    lamp.attributes["level"].value = 5
    lamp.level = 4
}
```
```output
level 0 to 3
level 5 to 4
```

Other attributes are written by their name, as everywhere.

A private attribute has private functions: `_open = true` calls `_set_open(true)`.

A function kept in the storage is called with `attributes["act"].value.call_function()`.

A setter or a getter can also stand alone, with no attribute of that name. **A getter without a setter makes something that can only be read:**

```gdscript title=read_only_doc/temperature.spite
var _celsius: Float

func Temperature(starting_celsius: Float) {
    _celsius = starting_celsius
}

func get_fahrenheit(): Float {
    return _celsius * 9.0 / 5.0 + 32.0
}
```
```gdscript title=read_only_doc/read_only_doc.spite entry
uses console = Console()

func ReadOnlyDoc() {
    var boiling = Temperature(100.0)
    console.print(boiling.fahrenheit)
}
```
```output
212
```

```gdscript title=read_only_error/temperature.spite
var _celsius = 0.0

func get_fahrenheit(): Float {
    return _celsius * 9.0 / 5.0 + 32.0
}
```
```gdscript title=read_only_error/read_only_error.spite entry error
func ReadOnlyError() {
    var boiling = Temperature()
    boiling.fahrenheit = 50.0
}
```
```diagnostic
'fahrenheit' is read-only
```

### A value worked out from the object is a getter

A getter gives a plain value or an object that is already there. Anything that makes a new object or does something is a function. So `hero.weapon.damage = 5`
always changes the hero's weapon, and the `()` in `body.normalized().x = 5` shows that the vector it changes is a new one.

- **A plain value** is a number, a text, a `Boolean`, a `Rune`, an enum, a function, a class or `null`.
- **An object is already there** when it comes out of an attribute, a list or a dictionary of the object, a singleton, or another getter. If it is new on
  one way through the code, it is new.
- **Doing something** is writing an attribute, changing what the object holds, calling the system or waiting. A `fallback` is none of it.
- **A function the language knows by its name** stays one, whatever it gives back: your own `copy()` or `deep_copy()` may return `this`, so that all copies
  share the object.

Name a getter for what it is and not for what it does: `get_full_name`, `get_trimmed`, `get_largest`:

```gdscript title=computed_attribute_doc/hero.spite
var first_name = "Ada"
var last_name = "Lovelace"

func get_full_name(): String {
    return "{first_name} {last_name}"
}
```
```gdscript title=computed_attribute_doc/computed_attribute_doc.spite entry
uses console = Console()

func ComputedAttributeDoc() {
    var hero = Hero()
    console.print(hero.full_name)
}
```
```output
Ada Lovelace
```

It is read without parentheses, in the standard library too: `names.count`, `text.length`, `text.trimmed`. Something that makes a new
object keeps its parentheses, and its name has no `get_`:

```gdscript title=getter_rule/body.spite
var x = 3.0
var y = 4.0

func get_length(): Float {
    return (x * x + y * y).square_root
}

func mirrored(): Body {
    var made = Body()
    made.x = -x
    return made
}
```
```gdscript title=getter_rule/getter_rule.spite entry
uses console = Console()

func GetterRule() {
    var body = Body()
    var mirrored = body.mirrored()
    console.print(body.length, mirrored.x)
}
```
```output
5 -3
```

A name that holds a function or a class keeps its parentheses, since there they are the call: with `var kind: Class = Rock`, `shelf.kind()` makes a
`Rock`.

## Use the operator, not its function

What an operator or an attribute can say is only written that way:

| Instead of | Write |
|---|---|
| `point.get_x()` | `point.x` |
| `point.set_x(4)` | `point.x = 4` |
| `names.get_at("ann")` | `names["ann"]` |
| `shelf.set_at(0, book)` | `shelf[0] = book` |
| `a.sum(b)`, and the same for the others in the table above | `a + b` |
| `not a.equals(b)` | `a != b` |
| `a.is_same_instance(b)` | `a === b` |
| `a.get_negated()` | `-a` |

So every program says the same thing the same way. The names are still needed in two places: where you declare the function, and where you pass it on,
as in `run_callback(point.get_x)`.

## One name, one function

There is no overloading. Two functions with one name in a file are an error. An argument is cast to the type of its parameter, so a function that
takes a `Float` takes an `Integer` as well:

```gdscript title=argument_casting/argument_casting.spite entry
uses console = Console()

func ArgumentCasting() {
    var whole = 7
    var halved = half_of(whole)
    console.print(halved)
}

func half_of(value: Float): Float {
    return value / 2.0
}
```
```output
3.5
```

To accept several kinds of values, take a [`type` or a union](classes_and_files.md).

A parameter that is never read is an error, like every unused name. If it has to be there, start its name with `_`.

## A function that always calls itself

A function may call itself, as long as some way through it returns first. If every way calls it again, it can only run out of stack, so that is an
error. Functions that always call each other are one too:

```gdscript title=endless_grow_error/endless_grow_error.spite entry error
uses console = Console()

func EndlessGrowError() {
    var grown = grow(3)
    console.print(grown)
}

func grow(amount: Integer): Integer {
    var next = amount + 1
    return grow(next)
}
```
```diagnostic
endless_grow_error.spite:10: error: 'grow' calls itself on every path, so it never returns: return before this call on some path, or repeat with a 'while'
```

An `if`, a `fallback`, a `crash`, the right side of an `and` or `or`, or `program.exit()` before the call is a way out. Whether it is ever taken is up
to you.

## Functions the compiler calls by name

A few functions are called for you, so they have to look the way the compiler calls them:

| Function | Called |
|---|---|
| `func dispose_foreign_resources()` | when the last reference to the object goes, to give back what C gave ([memory.md](memory.md#dispose_foreign_resources-only-gives-back-what-c-gave)) |
| `func equals(other: Class): Boolean` | for `==` and `!=` |
| `func less_than(other: Class): Boolean` | for `<` and `>=` |
| `func greater_than(other: Class): Boolean` | for `>` and `<=` |
| `func copy(): Class` | by nobody but you, in place of the one every class has ([memory.md](memory.md#do-call-copydeep_copy-for-an-independent-object)) |
| `func deep_copy(): Class` | the same, and wherever a deep copy reaches such an object |

An everyday word such as `drop` means nothing to the compiler: a game's `func drop(item: Item)` runs only where you call it.

`Class` stands for the class itself. Anything else is an error that shows the right form:

```gdscript title=disposal_with_parameter/handle.spite
var open = true

func dispose_foreign_resources(_reason: Integer) {
    open = false
}
```
```gdscript title=disposal_with_parameter/disposal_with_parameter.spite entry error
uses console = Console()

func DisposalWithParameter() {
    var handle = Handle()
    console.print(handle.open)
}
```
```diagnostic
'dispose_foreign_resources' is called by the compiler when the last reference to an object goes, so it is declared exactly 'func dispose_foreign_resources()'
```

The text of a value comes from a cast constructor, `String(from: X)` ([values_and_types.md](values_and_types.md#a-hole-shows-a-value-through-stringfrom)),
and so is its
JSON, `Json(from: X)` ([json.md](json.md#a-class-converts-to-json)).

---

Next: [Control flow](control_flow.md), the conditions, loops and switches that steer a program.
