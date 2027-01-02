# The self-healing compiler

Most compilers tell you what is wrong and wait. Spite's compiler repairs what has only one right answer, in your file, and goes on. You write roughly
what you mean, and what comes back is clean Spite.

A shop has products, and each has a price:

```gdscript piece
var price: Integer

func Product(starting_price: Integer) {
    price = starting_price
}
```

This adds the prices up. It compiles, even though half of it is JavaScript, and `show_total()` prints `total: 45`:

```gdscript error
const console = new Console();

func show_total() {
    let products = [new Product(3), new Product(12), new Product(30)];
    let total = 0;
    let idx = 0;
    while (idx < products.count) {
        total += products[idx].price;
        idx++;
    }
    if (total > 40 && !products.is_empty) {
        console.print("total:", total);
    }
}
```

Afterwards the file on your disk says this. Every list of products has `sum_price()`, because a `Product` has a `price`, and the last `if` of a
function is a `fallback`: go on only if this is true.

```gdscript piece
uses console = Console()

func show_total() {
    var products = [Product(3), Product(12), Product(30)]
    var total = products.sum_price()
    fallback total > 40 and not products.is_empty
    console.print("total:", total)
}
```

You don't have to know every rule before your first program works. You learn them by reading what became of your own code.

Each repair prints one line with its place, what was wrong and what was written, so nothing changes behind your back:

```text
shop/shop.spite:6: fixed: 'idx' abbreviated, and Spite has no abbreviations outside its own keywords; renamed it 'index'
```

There is nothing to switch on. It happens each time you compile, also while a program runs and you save a file.

## Everything ends up looking one way

Spite has one way to write each thing, and healing brings your code there. So there is no style to decide on: no formatter to set up, no rules to agree
on with your team, no comments about quotes or semicolons in a review. However many people work on a program, its files look as if one of them wrote
everything, and once you can read one Spite program, you can read them all.

## It's rules, not AI

No AI touches your code. Every repair is a fixed rule inside the compiler, so the same file always heals into the same result, on every machine. Nothing
is guessed, your code is sent nowhere, and healing a healed file changes nothing. Where a rule can't be sure what you meant, it leaves the line alone and
shows you an error.

## What it heals

| What | Example | Becomes |
|---|---|---|
| Habits from other languages | `total += value`, `total++` | `total = total + value`, `total = total + 1` |
| | `&&`, `\|\|`, `!ready` | `and`, `or`, `not ready` |
| | `let`, `const`, `fn`, `def`, `nil`, `elif` | `var`, `var`, `func`, `func`, `null`, `else if` |
| | `new Creature()`, `this.name`, `line;` | `Creature()`, `name`, `line` |
| | `var cold = wait > 10 ? "long" : "short"` | a `var` and an `if` |
| | `show(is_open ? 1 : 2)`, or wherever else a value stands | `var chosen` with an `if` in front, and `show(chosen)` |
| | `value << 3`, `flags & mask`, `~flags`, wherever they stand | `value.shifted_left(3)`, `flags.bits_and(mask)`, `flags.bits_inverted` |
| Checks that aren't needed | `fallback player` when `player` is known to be there | nothing |
| | an `if` whose condition is known | the code that runs |
| | `ready and item.class == Item`, when `item` is always an `Item` | `ready` |
| | `if lamp.class.satisfies_type(Named)`, when `lamp` is always a `Lamp` | the code that runs |
| | `is_on and lamp`, when `lamp` is always there | `is_on` |
| A check that's missing | `return player.level == 3` with a `Player?`, in a function that answers a `Boolean` | `fallback player` in front of it |
| Long ways to say something | see [the short forms](style.md#the-short-form-is-the-only-form) | |
| | a loop that adds up the `health` of each item | `var health = monsters.sum_health()` |
| | a `while` that can only run once | `if` |
| [Calls inside a line](style.md#one-call-per-line) | `resize(widest())` | `var widest_width = widest()` and `resize(widest_width)` |
| | `ages[following()] = 4` | `var following_index = following()` and `ages[following_index] = 4` |
| | a line in a `while` that [does the same in every pass](control_flow.md#what-a-loop-doesnt-change-stands-before-it) | the line before the `while` |
| A path taken apart as a text | `"{folder}/{name}"` | `folder.joined(name)` |
| | `"{path}".split("/").last`, where it gives the same as `path.name` | `path.name` |
| | `path.name.replace(".png", "")`, where every path that arrives gives the same | `path.name_without_extension()` |
| Things nobody uses | a local, an attribute or a `load` that does nothing | nothing |
| | `items.clear()` or `owner = null` in a `dispose_foreign_resources()` | nothing, since [that happens by itself](memory.md#dispose_foreign_resources-only-gives-back-what-c-gave) |
| Names | `itemCount`, `max_len`, `enum job_kind` | `item_count`, `maximum_length`, `enum JobKind`, everywhere in the program |
| | `retrun value` | `return value` |
| | a file or folder with the wrong case | renamed, with each `load` of it |
| | `Request()` when only `Http.Request` can be meant | `Http.Request()` |
| Functions behind operators | `first.sum(4)`, `person.get_age()` | `first + 4`, `person.age` |
| Singletons made in place | `Console().print(text)` | `uses console = Console()` and `console.print(text)` |
| | `var console = Console()` | `uses console = Console()` |
| Endings | the last `if` of a function | a `fallback`, and its code moves left |
| | `if`s in a row that can't both be true | `else if` |
| | an `else` behind a body that returns | lines of their own |
| Asking whether something is there | `if monster.class == Monster`, `if monster != null` | `if monster` |
| | `if not monster` | `if monster == null` |
| Asking a class against a type | `kind == Named`, `held.class != Named`, with `Named` a `type` or a union | `kind.satisfies_type(Named)`, `not held.class.satisfies_type(Named)` |
| Texts that are a value | `Path("../notes")`, `Color("#ff8800")` | `"../notes"`, `"#ff8800"` |
| Order | an attribute below a function | moved to its place, with its comment |
| Missing marks | `'red' return 30` in a `switch` | `'red': return 30` |
| | `func Meters(from: String): Meters` | `func Meters(from: String): Meters?` |
| | a comma between two entries of an enum or a union, or after the last | each entry on its own line |
| | an enum value written without quotes or in double quotes | the value in single quotes |
| | `job == "knight"`, `"knight": …` in a `switch`, with an enum | `job == 'knight'`, `'knight': …` |
| | `var above: Integer = floor + 1`, with an enum on the left where a number is asked | `1 + floor` ([a sum follows its left side](values_and_types.md#a-sum-with-an-enum-follows-its-left-side)) |
| | `var level = "low"` in `spite/environment.spite`, when the program only compares it with `"high"` and the like | [an enum of these texts](programs.md#a-setting-with-a-few-values-is-an-enum) |

Several repairs can meet in one place. They are made one after the other in the same compile.

Repairs that need the whole built program, such as a comparison turned around and a local and an attribute nobody reads, are
made together by one compile, which then starts once more on the healed files.

The rest of the pages don't mention any of this. They show how Spite is written, and you can count on being brought there.

## What it leaves to you

When there is more than one right answer, you get an error and you decide:

- **A name only you know.** `idx` can only be `index`, but `i` could be anything, and `temp` could be `temporary` or `temperature`.
- **A value that may be missing.** Only you know whether that is a bug or an ordinary day ([failure.md](failure.md)).
- **A line that does something.** An unused local whose value comes from a call stays, since removing the line would also remove the call.
- **A cast that does more than answer.** `var north: Gate? = "north"` runs your `Gate(from: String)`. If that prints, for example, the line stays even if
  nobody reads `north`.
- **A type that two files with tags repeat.** The error names each such type, and you move it to the class of their folder.
- **A better name that is already taken.**
- **A call whose line of its own would change something.** In the condition of a `while` it runs before every round, for example. The error tells you the name.

## What it never does

- It never changes what your program does.
- It never drops a comment and never touches the text between quotes, except for a `{}` that holds code.
- It never saves a file that it isn't sure about. Before saving, it reads what it wrote. If the file would check less or call fewer functions than before,
  and no repair was meant to do that, your file stays as it was and you get an error that names the repairs.

### A fix changes only the words it says

Before a corrected file is saved, the compiler counts its words, before and after. A fix says which words it takes away and which it writes, and if anything else is
different, the compiler made a mistake. Then your file stays as it was, and you get an error at that line.

A repair that would remove the code another repair changed isn't such a mistake: it waits, and the compile makes it in its next round. A real mistake reads so:

```text
shelf.spite:12: error: compiler fault: this fix would also remove 'String', 'Integer' and add 'StringInteger', so it was not written; change the line yourself: Spite has no '+='; wrote 'count = count + 1'
```

Correct the line yourself, and the compile goes on. If several fixes changed the file, the error says how many and shows the one nearest to the word. Words that only changed
their order, and a changed operator, aren't noticed. An answer of `: Nothing` isn't a word
of its own, since a function without an answer is written without one.

### A saved file holds what its author wrote

A fix changes the lines that its `fixed:` line names and nothing else. The compiler learns more about your program while it builds, such as the value that
`tree_node` is given, and keeps that to itself. Its messages quote the code as it stands in your file.

## Packages

Only the files of your own program are repaired. A mistake in a package that you load is an error, and it is repaired where
[the package itself is compiled](packages.md#a-package-is-fixed-by-its-own-compile).

---

Next: [Memory](memory.md), how values are allocated, counted and released.
