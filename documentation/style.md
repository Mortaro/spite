# Style: the compiler is the formatter and the linter

You never think about style in Spite. Write the program in any order and with any spacing, and compile it. The compiler puts the file in shape, corrects
what has only one right answer, and tells you about the rest:

```
formatted game/hero.spite
game/hero.spite:12: fixed: 'item_cnt' abbreviated, and Spite has no abbreviations outside its own keywords; renamed it 'item_count' (in Hero.collect)
```

There are no options, no warnings and no command that only formats. This page shows what is changed for you, what you have to change yourself, and why.

## Why one style, and no warnings

Two ways to write one thing are a decision that somebody makes again and again. So there is one way, and the compiler knows it. A warning is a decision
as well, and one that a reader in a hurry skips. So the compiler either fixes something or refuses it.

None of this reaches the finished program.

## What the formatter rewrites

Each compile formats the files of your program that it reads:

- 4 spaces for each level, never a tab. No spaces at the end of a line, and one line break at the end of the file.
- `func name() {`, `} else {`, `} else if other {`. An empty body is `{ }`, and an empty `else` goes.
- One space around operators and after `,` and `:`, none inside `( )` and `[ ]`.
- Only the parentheses that are needed: `1 + 2 * 3`.
- A list, an object or a call stays on one line if it fits into 120 columns. Otherwise each entry gets its own line.
- One blank line between functions and between groups of attributes.
- Markup tags as in [markup.md](markup.md#how-it-is-written).
- Lines end with `\n`. A `\r\n` is changed, and so is a byte order mark at the start of the file.

A file has to be UTF-8. The error for one that isn't names the first byte that is wrong and where it is.

The formatter never changes what a program does, never drops a comment and never touches the text between quotes. It checks its own result, and leaves the
file alone if it isn't sure.

Files of packages that you load and of the standard library are never changed.

## Why code is written this way

Most Spite is written by AI and read by people in a hurry. A detour that the compiler accepts gets copied and spreads, so the short form is the only form.
For the same reason:

- **No clever code.** You don't need tricks to be fast. That is the compiler's work ([write_it_plainly.md](write_it_plainly.md)).
- **No `for`.** There is `while`, and for lists there are [functions that write the loop for you](collections.md#member-templates-loops-you-do-not-write).
- **No destructuring and no lambdas.** Read attributes by their name, and pass [a function](functions_and_operators.md#functions-are-values) that has
  one.
- **No overloading.** One name is one function.
- **No long dashes**, in code, comments or messages. End the sentence, or use a comma, a colon or parentheses.

## A file is ordered

A file holds, from top to bottom: `singleton`, `generic` lines, enums, unions, types, attributes, the constructor, functions. The attributes stand in
three groups: singletons, public ones, private ones. In each group, those with a default come first. Public functions stand before private ones.

You don't have to keep this order. Write this:

```gdscript title=declaration_order_error/declaration_order_error.spite entry
var console = Console()

func DeclarationOrderError() {
    console.print(label)
}

var label = "late"
```
```output
late
```
```diagnostic
fixed: a variable came after the constructor here; moved it up, since a file is ordered: the singleton line, generic lines, enums, unions, types, variables holding singletons, public variables, private variables (each with a default before those without one), the constructor, conversions, presets, public functions, then private functions
```

```gdscript title=grouped_file/grouped_file.spite entry
var _count = 2
var total: Integer = _count * 10
var console = Console()

func GroupedFile() {
    _show()
    report()
}

func _show() {
    console.print(_count)
}

func report() {
    console.print(total)
}
```
```output
2
20
```

and the second file becomes:

```gdscript
var console = Console()

var total: Integer = _count * 10

var _count = 2

func GroupedFile() {
    _show()
    report()
}

func report() {
    console.print(total)
}

func _show() {
    console.print(_count)
}
```

`total` may use `_count`, which stands below it, since [defaults are given in the order that they need](classes_and_files.md#defaults-are-given-in-the-order-their-reads-need).

## The compiler fixes what has one fix

When a mistake has exactly one right correction, the compiler makes it in your file, says so with a `fixed:` line and goes on. When there is a choice, it
is an error and you decide.

| What | Example | Becomes |
|---|---|---|
| Habits from other languages | `total += value`, `total++` | `total = total + value`, `total = total + 1` |
| | `&&`, `\|\|`, `!ready` | `and`, `or`, `not ready` |
| | `let`, `const`, `fn`, `def`, `nil`, `elif` | `var`, `var`, `func`, `func`, `null`, `else if` |
| | `new Creature()`, `this.name`, `line;` | `Creature()`, `name`, `line` |
| | `var cold = wait > 10 ? "long" : "short"` | a `var` and an `if` |
| | `value << 3`, `flags & mask` | `value.shifted_left(3)`, `flags.bits_and(mask)` |
| Checks that aren't needed | `fallback player` when `player` is known to be there | nothing |
| | an `if` whose condition is known | the code that runs |
| | `ready and item.class == Item`, when `item` is always an `Item` | `ready` |
| Long ways to say something | see [the table below](#the-short-form-is-the-only-form) | |
| Things nobody uses | a local, an attribute or a `load` that does nothing | nothing |
| Names | `itemCount`, `max_len`, `enum job_kind` | `item_count`, `maximum_length`, `enum JobKind`, everywhere in the program |
| | `retrun value` | `return value` |
| | a file or folder with the wrong case | renamed, with each `load` of it |
| | `Request()` when only `Http.Request` can be meant | `Http.Request()` |
| Functions behind operators | `first.sum(4)`, `person.get_age()` | `first + 4`, `person.age` |
| Singletons made in place | `Console().print(text)` | `var console = Console()` and `console.print(text)` |
| Order | an attribute below a function | moved to its place, with its comment |
| Missing marks | `'red' return 30` in a `switch` | `'red': return 30` |
| | `func Meters(from: String): Meters` | `func Meters(from: String): Meters?` |
| | a comma between two entries of an enum or a union | each entry on its own line |

A fix is only made in the files of your own program. In a package it stays an error, to be fixed where the package is compiled
([packages.md](packages.md#a-package-is-fixed-by-its-own-compile)).

When several fixes meet in one place, they are made one after the other in the same compile. Before a file is saved, the compiler reads what it wrote. If the
fixed file would check less or call fewer functions than before, and no fix was meant to remove that, the file stays as it was and the error names the
fixes.

Some mistakes look as if they had one fix and don't. An unused local whose value comes from a call stays an error, since removing the line would also
remove the call. Renaming to a name that is already taken stays an error as well.

### A fix changes only the words it says

Before a corrected file is saved, the compiler counts its words, before and after. A fix says which words it takes away and which it writes, and if anything else is
different, the compiler made a mistake. Then your file stays as it was, and you get an error at that line:

```
shelf.spite:12: error: compiler fault: this fix would also remove 'String', 'Integer' and add 'StringInteger', so it was not written; change the line yourself: Spite has no '+='; wrote 'count = count + 1'
```

Correct the line yourself, and the compile goes on. If several fixes changed the file, the error says how many and shows the one nearest to the word. Words that only changed
their order, and a changed operator, aren't noticed.

### A saved file holds what its author wrote

A fix changes the lines that its `fixed:` line names and nothing else. The compiler learns more about your program while it builds, such as the full type of
`TreeNode(this)`, and keeps that to itself. Its messages quote the code as it stands in your file.

## Names

- **`snake_case`** for variables, attributes, parameters, functions, enum values, files and folders. **`PascalCase`** for classes, enums, unions and
  types.
- **`_name`** is private to its class. There is one underscore between two words, and none at the end.
- **No abbreviations.** `message` and not `msg`, `index` and not `idx`, `maximum` and not `max`. `id` is allowed.
- **No single letters**, except `x`, `y`, `z` and `w`, which are the names of what they hold.
- **Not the name of a function of the class**, since that name already means the function. `var stem = file_stem(path)`.
- **Not a class that hides another** ([classes_and_files.md](classes_and_files.md#a-class-name-means-one-class)).
- **Not** `attributes`, `functions`, `instances` or `class` for an attribute or a function. Every object already has those.

Words that other languages reserve, such as `default`, `register` or `static`, are ordinary names here.

What has one right spelling is renamed for you, everywhere in the program:

```gdscript title=lint_error/lint_error.spite entry
var console = Console()

var msg = ""

func LintError() {
    console.print(msg)
}
```

`temp` could be `temporary` or `temperature`, so there the error lists what it may mean and you choose. The same goes for a single letter:

```gdscript title=single_letter/single_letter.spite entry error
var console = Console()

var n = 0

func SingleLetter() {
    console.print(n)
}
```
```diagnostic
is a single letter: give it a name that says what it holds
```

### The words of a name

A good name says where and what, without a comment. `add` doesn't say where, so a list has `append` and `prepend`. `pop` is `remove_last`.

A well-known short name may stand before a full word, as in `Http.Client`. It is written like a word, `Http` and not `HTTP`.

## Nothing unused

What nobody reads is work for nothing, so it is an error:

```gdscript title=unused_error/unused_error.spite entry error
var console = Console()

func UnusedError() {
    var greeting = "hello"
    var forgotten = greeting.length
    console.print(greeting)
}
```
```diagnostic
'forgotten' is never read: remove it
```

Only reading counts. A variable that is written and never read is unused too:

```gdscript title=written_not_read/written_not_read.spite entry error
var console = Console()

func WrittenNotRead() {
    var total = 1
    total = "hello".length
    console.print("hello")
}
```
```diagnostic
'total' is never read: remove it
```

If making the value does nothing else, as with a number or a text, the compiler removes the line itself.

An unused singleton is an error too, though making it may do something, such as adding wrappers. Remove the line if you don't need that, or read something of
the singleton if you do.

**Attributes** follow the same rule. Something reads an attribute when it takes its value: by its name, through a walk over
`attributes`, or because the object is turned into text or JSON. Asking only for the name or the class of an attribute doesn't read it:

```gdscript title=unused_marker/world.spite
singleton
```
```gdscript title=unused_marker/mover.spite
var world = World()
```
```gdscript title=unused_marker/unused_marker.spite entry error
var console = Console()

var mover = Mover()

func UnusedMarker() {
    Mover.attributes.each(classify)
    console.print(mover.class)
}

func classify(attribute: AttributeDeclaration) {
    console.print(attribute.name, "is a", attribute.class)
}
```
```diagnostic
the attribute 'world' is never read: remove it, or read something of it if what making it does must stay
```

A public attribute of a package you load is not checked, since other programs may read it. Neither is a function that nobody calls. It is left out of the
finished program anyway ([compiler.md](compiler.md#development-builds-and-tree-shaking)).

**A parameter** that has to be there but isn't needed starts with `_`, as in `_name`. If you read it after all, the compiler takes the `_` away. Operators,
setters, conversions and templates need no `_`, since their parameters aren't yours to choose.

If the program has other errors, those come first, and unused attributes are reported once they are fixed. In a running `--hot-reload` program an unused public
attribute is only reported, and the save still goes in, so you can write the attribute first and the file that reads it next.

## Comments are links

A comment is one line with a link to a heading in a markdown file. It stands above a function, or at the top of the file for the whole class:

```gdscript
# notes.md#why-this-program-exists
func Game() {
```

The path starts at the folder of the file. The compiler checks that the page and the heading exist, so a link can't go stale. The anchor is the one that
GitHub makes: lowercase, no punctuation, hyphens for spaces, and `-1` for a second heading of the same name.

Any other comment is an error:

```gdscript title=prose_comment_error/prose_comment_error.spite entry error
var console = Console()

# prints a greeting
func ProseCommentError() {
    console.print("hello")
}
```
```diagnostic
this comment is not a link: a comment is one line holding only a link to a markdown section
```

When you want to write one, ask what it is for:

- **It says what the code does.** Leave it away, or give the line a name by making it a function.
- **It explains why.** Write it down in a page, where there is room for it, and link to it.
- **It warns of a change.** Write a test. It pushes harder than a sentence.

Between functions, a comment in the wrong place moves to the top of the file. Inside a function it is an error.

You can also link to a page of a Spite repository on GitHub, with its full address:

```gdscript
# https://github.com/mortaro/spite/blob/master/documentation/style.md#comments-are-links
func Game() {
```

When the compiler moves a file or a page, the links to it [follow](classes_and_files.md#what-a-moved-file-names-follows-it).

It is checked when that repository lies beside your program's folder or beside a folder above it. The standard library links only this way. Links in
packages you load are not checked.

In the folder that `--final-classes` writes, the comments link to the `.spite` file each part came from. That is allowed only there.

## A number gets a name

`146097` in the middle of a calculation tells a reader nothing. Give it a name:

```gdscript
var _days_in_400_years = 146097

func days_of(cycles: Integer, remaining: Integer): Integer {
    return cycles * _days_in_400_years + remaining
}
```

This holds for whole numbers with three or more digits, except powers of ten and of two, and for the digits of a number the library already has, such as
`Float.Pi()`. A number may stand alone where something else names it: as the default of an attribute, as the whole value given to one (`sword.width =
146`), in markup (`width={146}`), and as what a [test expects](testing.md#a-number-a-test-expects).

The name costs nothing when the program runs ([values_and_types.md](values_and_types.md#named-numbers)).

## The file content budget

A file may hold 1200 statements. No flag changes that. A file that long is usually more than one thing:

```text
drawing.spite: error: this file holds 1201 statements, over its file content budget of 1200: clean it up until it is back within it, grouping state into an object and giving each concern a file of its own (in Drawing)
```

| Counts as one | Counts as nothing |
|---|---|
| a local, an assignment, a call, `return`, `fallback`, `crash`, `load` | comments and blank lines |
| `if`, each `else if`, `while`, and each statement in them | closing braces and `else` |
| a `switch` | its cases |
| an attribute | the first line of a function |
| a statement over many lines | the entries of an `enum`, `union` or `type` |

Long enums and long switches are fine, since they can't be made shorter. Don't cut the file in two at the limit. Find out which things it is about, and
give each a file.

## A function does not only answer a member

A function that only passes on something of one of its attributes hides where the value comes from. It is an error:

```text
token.spite:3: error: 'get_name' only answers 'owner.name': remove it, and write 'token.owner.name' where it is called
```

These are fine:

- The attribute is private, so there is no other way to reach it.
- The function's name says something new: `is_atomic` for `atomic_singletons.contains(key)`.
- The attribute it passes on works something out itself: `get_shouted_name` for `name.upper_case`.
- The call passes on something else than it got: `rack.scale(size, 2)`.
- The language calls the function: `drop`, `equals`, `less_than`, `greater_than`, `get_is_empty`.

## A function body holds no empty lines

Where you want to leave an empty line inside a function, a second function wants to be. Give the part below it a name. The formatter removes the empty
line. The function is up to you.

## One call per line

**A call is never an argument.** Give the result a name and pass that:

```gdscript title=call_argument_error/call_argument_error.spite entry error
var console = Console()

func CallArgumentError() {
    var source = "spite is small"
    console.print(source.slice(0, 5))
}
```
```diagnostic
is called inside an argument of 'console.print': compute it first into a named 'var' and pass the name
```

```gdscript title=call_argument_fixed/token.spite
var text: String

func Token(new_text: String) {
    text = new_text
}
```
```gdscript title=call_argument_fixed/call_argument_fixed.spite entry
var console = Console()

func CallArgumentFixed() {
    var source = "spite is small"
    var first_word = source.slice(0, 5)
    crash first_word.class == String
    console.print(first_word)
    var tokens = List<Token>()
    var token = Token(first_word)
    tokens.append(token)
    var word_count = source.split(" ").count
    var first_token = tokens.first
    crash first_token
    console.print("{word_count} words, first token {first_token.text}")
}
```
```output
spite
3 words, first token spite
```

```gdscript title=call_argument_error/call_argument_error.spite entry error
var console = Console()

func CallArgumentError() {
    var source = "spite is small"
    console.print(source.slice(0, 5))
}
```
```diagnostic
is called inside an argument of 'console.print': compute it first into a named 'var' and pass the name
```

```gdscript title=call_argument_fixed/token.spite
var text: String

func Token(new_text: String) {
    text = new_text
}
```
```gdscript title=call_argument_fixed/call_argument_fixed.spite entry
var console = Console()

func CallArgumentFixed() {
    var source = "spite is small"
    var first_word = source.slice(0, 5)
    crash first_word.class == String
    console.print(first_word)
    var tokens = List<Token>()
    var token = Token(first_word)
    tokens.append(token)
    var word_count = source.split(" ").count
    var first_token = tokens.first
    crash first_token
    console.print("{word_count} words, first token {first_token.text}")
}
```
```output
spite
3 words, first token spite
```

These are no arguments, so a call is fine there: a condition, a `return`, an assignment, a hole in a text, and calling something on a result, such as
`source.split(" ").count`.

**Making an object isn't an argument either.** The compiler moves it to a line of its own and names it for its class. `labels.append(Label("new"))`
becomes:

```gdscript
var label = Label("new")
labels.append(label)
```

If the name is already taken, you choose one:

```gdscript title=constructor_argument_error/label.spite
var text: String

func Label(starting_text: String) {
    text = starting_text
}
```
```gdscript title=constructor_argument_error/constructor_argument_error.spite entry error
var console = Console()

func ConstructorArgumentError() {
    var label = "old"
    var labels = List<Label>()
    labels.append(Label("new"))
    var first = labels.first
    crash first
    console.print(label, first.text)
}
```
```diagnostic
'Label("new")' is constructed inside an argument of 'labels.append': a constructor call is never an argument, so make it first on a line of its own, 'var label_2 = Label("new")', and pass 'label_2'
```

**An `if` and its `else` don't start with the same call.** Make it once, before the `if`:

```gdscript title=repeated_branch_error/repeated_branch_error.spite entry error
var console = Console()

func RepeatedBranchError() {
    var source = "spite"
    var shout = true
    if shout {
        var word = source.slice(0, 3)
        console.print(word.upper_case)
    } else {
        var word = source.slice(0, 3)
        console.print(word)
    }
}
```
```diagnostic
'source.slice(0, 3)' is computed in both branches: compute it once before the 'if'
```

**A function is called on something with a name.** Name a calculation before you call something on its result:

```gdscript title=computed_receiver_error/computed_receiver_error.spite entry error
var console = Console()

func ComputedReceiverError() {
    var first = 3
    var second = 4
    var largest = (first + second).maximum(5)
    console.print(largest)
}
```
```diagnostic
'(first + second).maximum(...)' calls a function on a value computed in place: name it first ('var named = first + second') and call 'named.maximum(...)', since only a name calls a function
```

Here that is `var total = first + second` and then `total.maximum(5)`.

## The short form is the only form

| Written | Becomes | See |
|---|---|---|
| `if not ready { return }` | `fallback ready` | [failure.md](failure.md#an-if-that-only-returns-what-a-fallback-returns-is-a-fallback) |
| a last `if value { ... }` or `if value.class == T { ... }` | `fallback value`, `fallback value.class == T` | [failure.md](failure.md#the-last-if-of-a-function) |
| `var watcher = tracker` and `fallback watcher` | `fallback tracker` | [failure.md](failure.md#narrowing-a-path) |
| a switch with one class and `_:`, each with a `return` | `return value.class == Class` | [control_flow.md](control_flow.md#valueclass--class) |
| a switch whose cases are all the same but one | an `if` and `else` | [control_flow.md](control_flow.md#switch-over-a-union) |
| three `if`s that compare one enum value | a `switch` | [control_flow.md](control_flow.md#switch-over-values) |
| `if a { if b { ... } }` | `if a and b { ... }` | [control_flow.md](control_flow.md#if) |
| a `while` that adds up `items[index].price` | `items.sum_price()` | [collections.md](collections.md#member-templates-loops-you-do-not-write) |
| `"hello " + name` | `"hello {name}"` | [values_and_types.md](values_and_types.md#string) |
| `"{count}"` where text is wanted | `count` | [values_and_types.md](values_and_types.md#string) |
| an empty constructor | nothing | [classes_and_files.md](classes_and_files.md#constructors) |
| `var total = sum()` and `return total` | `return sum()` | |

These are errors, since only you know the better name:

| Written | Write |
|---|---|
| an `if` and `else` inside another `if` and `else` | a function for the inner one, or one `switch` |
| `count * total` with an `Integer` and a `Long` | `total * count` ([values_and_types.md](values_and_types.md#wider-arithmetic-goes-wider-operand-first)) |
| `(65536 - 120) * 65536` | the result, `4287102976` |
| `Report(text)` alone on a line | a function on the class that needs it ([classes_and_files.md](classes_and_files.md#constructors)) |

---

Next: [Memory](memory.md), how values are allocated, counted and released.
