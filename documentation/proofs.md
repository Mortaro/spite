# Proofs the compiler makes

The compiler works out facts about your program while it compiles. It knows, for example, that a value isn't `null` at a certain line, or that an index is
inside its list. Such a fact is called a proof. You never write one. You write ordinary checks, and the compiler sees what follows from them:

```gdscript title=narrowing/narrowing.spite entry
uses console = Console()

func Narrowing() {
    var names = ["ada", "grace"]
    var length = first_length(names)
    console.print(length)
}

func first_length(names: List<String>): Integer {
    var first = names[0]
    fallback first != null
    return first.length
}
```
```output
3
```

A proof does one of these things for you:

- it lets you use a value without another check,
- it makes the program faster, since a test isn't needed,
- it finds a mistake before the program runs.

**If the compiler can't prove something, nothing goes wrong silently.** Either it refuses the line and says what to write, or the program checks while it
runs and stops with a [report](failure.md#what-a-crash-reports). Whether a line is accepted never depends on how well the program is optimised.

This page lists what the compiler can prove, so that you can write code it understands. How it does it is explained in
[the compiler's own page](../compiler/documentation/proofs.md).

## At a glance

| You want to | Write |
|---|---|
| use a value that may be `null` | `if value`, `fallback value` or `crash value` before it; `if value != null` when `0` or an empty text is a value too |
| read `list[index]` as a value and not as a `T?` | `if index < list.count` before it |
| read the first three items | `crash list.count >= 3` |
| loop over a list as fast as possible | `while index < list.count`, with `index = index + 1` last |
| divide by a variable | `crash parts > 0` before it |
| do arithmetic that surely fits | use a `Long` for the total, or check the range |
| read a header out of bytes | `crash position + 13 <= bytes.filled_bytes`, once |

## Values that may be null

### Narrowing a `T?`

After a check, the name is the plain type, with no `?`. That works for a name and for a path such as `monster.weapon.name`, and one check covers every part
of the path.

- `if value { }` proves it inside the block, `while value { }` inside the loop.
- `fallback value` and `crash value` prove it for the rest of the block.
- A `switch` with a case for the class proves it in that case.
- In an `and`, each side sees what the sides before it proved: `if node and node.ready`.

A plain `if value` is also false for `0`, `false`, `""` and an empty list, and so `fallback value` leaves and `crash value`
halts on them too. When you only mean `null`, ask for that: `if value != null { }`, `fallback next != null`.
An object can never be false, so there the bare name asks only whether it is there.

**A call can't be proven**, since the next call may answer something else. Put its result in a `var` and check that:

```gdscript piece
var found = find(name)
fallback found
```

### Every side of an `and` narrows

What one side of an `and` proves holds on the sides after it and in the block. This is so in every condition, `while` included. An `or` proves nothing in its
block, but its right side knows that the left one was false. The `else` of an `if` starts with the opposite of the condition, so after `if found == null { }`, its
`else` has `found`.

A `not` in front of brackets reads as its plain form: `not (not first or not second)` proves what `first and second` does.

### An `if` that leaves proves the rest

After an `if` whose block always returns or crashes, the opposite of its condition is true:

```gdscript piece
if monster == null or monster.weapon == null {
    console.print("no weapon")
    return
}
console.print(monster.weapon.name)
```

### What follows a `while` starts with the opposite of its condition

A loop ends only when its condition is false, so the next line knows that:

```gdscript title=after_a_while/after_a_while.spite entry
uses console = Console()

func AfterAWhile() {
    var word: String? = null
    var tries = 0
    while not word {
        tries = tries + 1
        word = word_at(tries)
    }
    console.print(word.length, tries)
}

func word_at(tries: Integer): String? {
    fallback tries > 2
    return "found"
}
```
```output
5 3
```

- `while word == null { }` leaves a `String`, and `while found.is_empty { }` leaves a `found[0]` that is there.
- Both sides of an `or` were false, so `while first == null or second == null { }` leaves both. An `and` says nothing, since either side may have ended the loop.

### A value proven present is a `T`

A `T?` that never gets `null` anywhere in the program doesn't need a check at all. That goes for a local, for an attribute of your class, and for what your
function returns. An attribute is never proven in this way in a program that can be [changed while it runs](repl.md).

### Assigning undoes a proof

After `target = other`, what was known about `target` and everything below it is forgotten. In a loop, an assignment also undoes a check that you made before the
loop, since the next pass would read the new value. Check inside the loop then.

### A proof made on every way holds after the `if`

After an `if`, a value is whatever every way to the next line made it. A way that returns or crashes doesn't count:

```gdscript piece
if name == null {
    name = "none"
}
console.print(name.length)
```

Here `name` is a `String` on both ways. If one of them left it open, it would still be a `String?`.

A way that only learns more takes nothing away. What you knew before the `if` still holds after it:

```gdscript piece
crash fighter
if fighter.class == Golem {
    console.print(fighter.clay)
}
console.print(fighter.name)
```

### An item that may have moved is proven again

You checked `items[0].life`. After `insert`, `prepend`, `reverse`, `items[1] = other` or anything that makes the list shorter, another item may stand there, so you
check again. `append` moves nothing and keeps the proof. If you want the same item wherever it stands, take it into a `var`.

### Everything a path is read through may undo its proof

`friends[cursor.index].life` is read through `friends`, `cursor`, `index`, the item and `life`. When any of them may change, the check is gone, also when a
function you call changes it or when it has another name there. In a loop, this counts for the next pass too:

```text
this write inside this loop may change 'index', which undoes what was proven about 'friends[index].life' before the loop, and the next pass would read it unproven: prove it inside the loop instead
```

Writing anything else keeps it. `cursor.steps = 3` changes nothing that was read.

### A call keeps a proof it cannot change

The compiler follows each call through everything that it may reach. If nothing there can assign the attribute that you checked, or shrink the list, the
proof stays. If something can, the next read is refused, and the message names the line and the call:

```text
'keeper.target' was proven before line 12, where 'forget(...)' may assign 'target' again, so this read would use what the call left there, unproven: prove 'keeper.target' again after that line
```

Check it again after the call, or take the value into a `var` before it. If the change happens far away, the message names the calls on the way there.

A list can have two names. After `shown = names`, a call that does `shown.remove_at(0)` shrinks `names` too, so `names[index]` needs a new check.

A call can only change what it can reach: what you hand it, the object it is called on, and the singletons it uses.
A call that writes some other list, such as one it makes for itself or a list of another type, leaves your proof alone.

#### A list only this function holds

A list that this function made, and never handed to a call, kept in an attribute or gave another name, is reached by no
call that doesn't name it. So `crash steps.last` stands across `fill(others)`, although `fill` appends to a list of the
same type. A call that names the list, a list handed over at any place in the function, and a second name for it
(`var alias = steps`) all take the proof back as before. So does calling a function that your program added to `List` or
`Dictionary`, when that function hands on, keeps or answers `this`.

```gdscript title=a_list_no_call_reaches/a_list_no_call_reaches.spite entry
uses console = Console()

func AListNoCallReaches() {
    var steps = List<Integer>()
    steps.append(4)
    var others = List<Integer>()
    crash steps.last
    fill(others)
    console.print(steps.last, others.count)
}

func fill(numbers: List<Integer>) {
    numbers.append(9)
}
```
```output
4 1
```

### A getter narrows while it only reads

A getter runs at every read. If it only reads, a check of it holds like that of an attribute. If it changes something, the second read is refused, and you hold the
value in a `var`. That goes for each getter on the path, and for the `get_at` of a class of yours.

### A key that runs something is asked again

`table["a{number}"]` is written the same twice, but it names one entry only while its key answers the same. A key that runs a function, an operator or a
getter is held to that: the function changes nothing, asks nothing of the system, and nothing it reads is written between the check and the read. Otherwise the
second read is refused, and you keep the key in a local first: `var key = "a{next()}"`, then check and read `table[key]`.

### A member read through a `type` narrows where every class stores it

`fighter.life`, with `fighter` held as a `type` or a union, is checked like any attribute as long as every class stores it. If one of them has a getter for it, that
getter decides. The error names the class, and the way out is always a `var`:

```text
'fighter.life' calls 'Ghost.get_life' again here
```

### Proving what is proven is an error

A second check of the same thing has no place in a program. Neither has a condition that is
[always true or always false](failure.md#a-condition-known-while-compiling-asks-nothing), or a copy that you make only to check it.
The compiler takes such a check out. After `crash crates[0]`, `if crates[0]` goes too, unless the list or the index may have changed in between.

A class test that is always true is taken out of an `and`, and the other side stays. In a condition `next and next.count.class == Integer` becomes
`next`. Everywhere else, as in a `return` or a `var`, the answer stays a `Boolean`: it becomes `next != null`, and a number `count != 0`. Of a text,
a `Boolean?` and a number that may be null the compiler asks you to write the test yourself, in an `if`.

### Every path ends in a `return`

A function that returns something has to do so on every path. A bare `crash` ends a path as well.

### A switch covers every case

A `switch` names every class of a union, every value of an enum, and `Null` where it can be `null`. When you add one later, the compiler shows you every
`switch` that lacks it ([control flow](control_flow.md#switch-over-values)).

## Lists and numbers

### A proven count or bound proves a read

`list[index]` is a `T?`, because there may be nothing there. With a check of the count or of the index before it, it is a `T`:

```gdscript title=proven_read/proven_read.spite entry
uses console = Console()

func ProvenRead() {
    var values = [4, 8, 15]
    var total = 0
    var index = 0
    while index < values.count {
        total = total * 10 + values[index]
        index = index + 1
    }
    console.print(total)
}
```
```output
495
```

Any of these proves it: `index < list.count`, `list.count >= 3`, `list.count != 0`, `not list.is_empty`. The count may be in a `var`, and the index may have
something added, as in `index + 2 < list.count`. For a slice, `base + width <= list.count` before `while counter < width` proves `list[base + counter]`.
A `Dictionary` is proven by checking the same key.

### A proven read halts outside its list

A bound says nothing about an index below zero. So the read still has a test where one is needed, and the program stops there and never reads foreign memory.

### A proven count or bound proves a read of a width

The same holds for a number that you read out of a [`Buffer`](../standard_library/documentation/bytes.md). An `Integer` has four bytes, so `while position + 3 < bytes.filled_bytes`
proves `bytes.read_integer_little_endian_at(position)`. One check of the whole length covers a header with many numbers.

### A counted loop reads its items unchecked

In `while index < values.count`, with `index = index + 1` as the last line, the items are read without a test for each one.

### A proven divisor is not checked

Dividing by zero stops the program. After `crash parts > 0` or `if parts != 0`, the division has no test. Dividing by a written `0` doesn't compile.

### Arithmetic that does not fit halts

If the result of whole-number arithmetic doesn't fit its type, the program stops, in every kind of build. Nothing wraps around silently. If you want that, for a
hash for example, call `wrapping_sum`, `wrapping_subtract` or `wrapping_multiply`.

### A range proves arithmetic fits

The compiler knows between which values a number lies: from its type, from what you assign, and from your checks. Where the result has to fit, there is no
test:

```gdscript title=ranged/ranged.spite entry
uses console = Console()

var _two_billion = 2000000000

func Ranged() {
    var values = [_two_billion, _two_billion, _two_billion]
    var sum: Long = 0
    var index = 0
    while index < values.count {
        sum = sum + values[index]
        index = index + 1
    }
    console.print(sum)
}
```
```output
6000000000
```

The total is a `Long`, and as many `Integer`s as a list can hold always fit in one. A range also lets you put a number in a smaller type. After
`crash size >= 0 and size <= 255`, `size` fits a `Byte`.

It works for decimals too, if you check both sides: `if scaled >= smallest and scaled <= largest { }`. Write it in this way and not the other way round,
because every comparison with "not a number" is false.

Each overflow check that stays is a line `check that it fits` in `--inspect=low-ir` ([compiler.md](compiler.md#see-what-an-optimisation-did)).

## Compile-time questions

Some conditions are decided while compiling: a [`Build` setting](programs.md#compile-time-settings-build), a question about a generic `$T`, and what
[reflection](reflection.md) says about a class. Only the branch that is taken is compiled, so the other one may use things that this class doesn't have
([metaprogramming](metaprogramming.md)).

- A `crash` that can only fail refuses the program. That is how generic code says which classes it is for.
- The same holds for a `crash` over what a [preloaded file](programs.md#preloaded-files) says: the compiler runs what the condition calls, as long as
  that has no effect and comes to an end soon.
### An `if` on a late answer keeps only its branch

Some questions can only be answered once the whole program is read, for example whether a function waits. There too, only the branch that is taken is in the
program.

### What else follows

- **What nothing uses isn't in the program.** Only what can be reached from its start is built.
- **You can ask** whether a function waits, whether it writes a parameter, how many arguments it takes, and whether a class keeps state. If the compiler
  can't tell, it answers the careful way.

## Memory

### Objects that never leave their function live in the frame

A small object that you make, use and forget in one function needs no memory of its own. The same goes for a short list, and for a function that you pass to a
call which only calls it. `--debug-memory` shows what is left ([memory](memory.md)).

### Items read from a list

An item that you read from a list isn't counted while the list surely keeps it. You don't have to do anything for it.

A name that you read from a list and then assign changes only the name and not the list. The compiler refuses it when that is all you do with it, since you
almost surely meant `list[index] = value`
([memory](memory.md#a-name-read-from-a-list-names-the-item-until-you-assign-it)).

### A list its setup fills holds what the setup made

If a list gets its items only in the constructor, and the constructor makes them, the compiler knows each one. A loop that calls them through a `type` then
calls each class directly.

### A `dispose_foreign_resources()` only gives things back to C

`dispose_foreign_resources()` runs when an object goes away. If it does anything but give back what C gave, it is refused
([memory](memory.md#dispose_foreign_resources-only-gives-back-what-c-gave)).

## Threads and locks

The compiler decides what runs at the same time ([concurrency](concurrency.md)). For that it proves which work can't disturb other work.

- **A singleton** takes a lock only if several threads can reach it and something changes it. Simple numbers don't even need the lock.
- **The passes of a loop** run at once if each of them writes only its own item and what it made itself.
- **A loop** that calls one singleton many times takes its lock once.

### A band never waits for a lock held while it runs

A loop that runs on several threads is cut into bands, and the thread that started it waits for them. If a band needed a lock that this thread holds, both would wait
forever. So the compiler lets the bands work under the lock that is already held, as long as they don't write the singleton. Otherwise the loop runs in order.

### No other thread counts a class

Spite counts how often each object is held. If the objects of a class stay in one thread, that is plain arithmetic. Otherwise the count has to be safe for several
threads, which costs a little more.

### A function only one thread runs counts plainly

This also holds for one function, whatever the class, if nothing runs beside it.

## Mistakes it finds

Each of these is an error, with the page that explains it:

- something that [nothing uses](style.md#nothing-unused)
- an object that you [make and don't keep](classes_and_files.md#a-constructed-object-is-kept-and-used)
- a value written to an object that nobody reads afterwards
- singletons that [make each other in a circle](classes_and_files.md#singletons)
- a loop that can't end
- a function that [always calls itself](functions_and_operators.md#a-function-that-always-calls-itself)
- a value that [doesn't fit a `type`](values_and_types.md#inline-types-and-duck-typing)
- a value that [can't be written as JSON](json.md) or [can't cross into C](foreign_libraries.md#what-crosses)
- long code for which there is [a shorter form](control_flow.md)

It doesn't find everything. How deep a function calls itself is only seen while the program runs, and then the
[report](failure.md#what-a-native-fault-reports) says so.

---

Next: [the contents](../README.md), every page of the documentation.
