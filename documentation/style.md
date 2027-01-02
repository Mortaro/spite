# Style: the compiler is the formatter and the linter

Spite has one style, and the compiler keeps it. Write a program in any order and with any spacing, and compile it: the file is put in shape. There are no
options, no warnings and no command that only formats.

This page shows what that style is and why.

## Why one style, and no warnings

Two ways to write one thing are a decision that somebody makes again and again. So there is one way, and the compiler knows it. A warning is a decision
as well, and one that a reader in a hurry skips. So there are none: code is right, or it is an error.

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

Code is read far more often than it is written, mostly by somebody in a hurry. A detour that is accepted once gets copied and spreads, so the short form is
the only form. For the same reason:

- **No clever code.** You don't need tricks to be fast. That is the compiler's work ([write_it_plainly.md](write_it_plainly.md)).
- **No `for`.** There is `while`, and for lists there are [functions that write the loop for you](collections.md#member-templates-loops-you-do-not-write).
- **No destructuring and no lambdas.** Read attributes by their name, and pass [a function](functions_and_operators.md#functions-are-values) that has
  one.
- **No overloading.** One name is one function.
- **No long dashes**, in code, comments or messages. End the sentence, or use a comma, a colon or parentheses.

## A file is ordered

A file holds, from top to bottom: `singleton`, `generic` lines, enums, unions, types, attributes, the constructor, functions. The attributes stand in
three groups: singletons, public ones, private ones. In each group, those with a default come first. Public functions stand before private ones.

```gdscript title=grouped_file/grouped_file.spite entry
uses console = Console()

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
```output
2
20
```

`total` may use `_count`, which stands below it, since [defaults are given in the order that they need](classes_and_files.md#defaults-are-given-in-the-order-their-reads-need).

## The compiler fixes what has one fix

You will forget some of these rules, and that is fine. Whatever has only one right correction is corrected in your file:
[the self-healing compiler](self_healing.md). The rest of this page shows how Spite is written.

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

A single letter says nothing about what it holds:

```gdscript title=single_letter/single_letter.spite entry error
uses console = Console()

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
uses console = Console()

func UnusedError() {
    var greeting = "hello"
    var forgotten = greeting.length
    console.print(greeting)
}
```
```diagnostic
'forgotten' is never read: remove it
```

Only reading counts, and what a [crash report](failure.md#what-a-crash-reports) shows of an object is no read. A variable that is written and never read is unused too:

```gdscript title=written_not_read/written_not_read.spite entry error
uses console = Console()

func WrittenNotRead() {
    var total = 1
    total = "hello".length
    console.print("hello")
}
```
```diagnostic
'total' is never read: remove it
```

A name whose type converts its value is unused in the same way. When the conversion does more than work out its answer, the error says what it does, so that you
don't take out something you need:

```gdscript title=converted_not_read/gate.spite
uses console = Console()

func Gate(from: String): Gate? {
    console.print("opening", from)
    return Gate()
}
```
```gdscript title=converted_not_read/converted_not_read.spite entry error
uses console = Console()

func ConvertedNotRead() {
    var north: Gate? = "north"
    console.print("ready")
}
```
```diagnostic
'north' is never read, but making it runs 'Gate(from: String)', and it calls the system: remove it, or do that in a function and call it
```

An unused singleton is an error too, though making it may do something, such as adding wrappers. Remove the line if you don't need that, or read something of
the singleton if you do.

**Attributes** follow the same rule. Something reads an attribute when it takes its value: by its name, through a walk over
`attributes`, or because the object is turned into text, bytes or JSON. A program that makes the object from bytes reads all of them too, since they are the format of the bytes.

Listing an attribute doesn't read it. When a walk asks only for names or classes, and nothing reads the value either, that is an error. The line stays in the file,
because the program prints something else without it:

```gdscript title=only_listed/monster.spite
var health = 10
```
```gdscript title=only_listed/only_listed.spite entry error
uses console = Console()

func OnlyListed() {
    Monster.attributes.each(show)
}

func show(attribute: AttributeDeclaration) {
    console.print(attribute.name)
}
```
```diagnostic
error: nothing reads the value of the attribute 'health', which 'show' in only_listed.spite only lists: read its value, or remove it
```

The same holds for `Monster.attributes.keys()`, for `Monster.attributes.count` and for a list you keep or filter. For names alone, write an `enum`. An attribute that a walk
leaves out isn't listed by it: one whose class the walk's function doesn't take (`Attribute<Integer>`), or one that a `fallback` or an `if` on its name or class skips.
When nothing else reads it, it is removed.

A line that only binds a singleton [is in no such list](reflection.md#a-singleton-a-class-uses-is-not-an-attribute). It is an error when nothing reads it:

```gdscript title=unused_marker/world.spite
singleton
```
```gdscript title=unused_marker/mover.spite
uses world = World()
```
```gdscript title=unused_marker/unused_marker.spite entry error
uses console = Console()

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

**A parameter** that has to be there but isn't needed starts with `_`, as in `_name`. Operators,
setters, cast constructors and templates need no `_`, since their parameters aren't yours to choose.

If the program has other errors, those come first, and unused attributes are reported once they are fixed. In a running `--hot-reload` program an unused
attribute, public or private, is only reported, and the save still goes in, so you can write the attribute first and the code that reads it next
([repl.md](repl.md)).

## Comments are links

A comment is one line with a link to a heading in a markdown file. It stands above a function, or at the top of the file for the whole class:

```gdscript piece
# notes.md#why-this-program-exists
func Game() {
    console.print("hello")
}
```

The path starts at the folder of the file. The compiler checks that the page and the heading exist, so a link can't go stale. The anchor is the one that
GitHub makes: lowercase, no punctuation, hyphens for spaces, and `-1` for a second heading of the same name.

Any other comment is an error:

```gdscript title=prose_comment_error/prose_comment_error.spite entry error
uses console = Console()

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

```gdscript piece
# https://github.com/mortaro/spite/blob/master/documentation/style.md#comments-are-links
func Game() {
    console.print("hello")
}
```

When the compiler moves a file or a page, the links to it follow.

The compiler looks for the page in the folders above the file, by its path in the repository (`documentation/style.md` here), and takes it from the
outermost one that has it, so a package with a `documentation` folder of its own still links to Spite's pages. If the page is nowhere but one of those
folders has a `documentation`, the link is an error; without such a folder it isn't checked. The standard library links only this way. Links in packages
you load are not checked.

In the folder that `--inspect=classes` writes, the comments link to the `.spite` file each part came from. That is allowed only there.

## A number gets a name

`146097` in the middle of a calculation tells a reader nothing. Give it a name:

```gdscript piece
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
drawing.spite: error: this file holds 1201 statements, over its file content budget of 1200: clean it up until it is back within it, grouping state into an object and giving each concern a file of its own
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

A function that only passes on something of one of its attributes hides where the value comes from. The compiler takes it out and writes what it passed on where it
was called:

```text
token.spite:3: fixed: 'get_name' only handed on 'owner.name'; removed it and wrote 'owner.name' where it was called
```

Where a caller can't be rewritten, for example because it passes the function as a value, it is an error that shows what to write.

These are fine:

- A `type` of the program asks for it: a member of the same name that is a function taking as many values, or, for a `get_` function, a member without the `get_`.
  Without the function the class would no longer fit the `type`, so there is no other way to write it.
- The attribute is private, so there is no other way to reach it.
- The function's name says something new: `is_atomic` for `atomic_singletons.contains(key)`.
- The attribute it passes on works something out itself: `get_shouted_name` for `name.upper_case`.
- The call passes on something else than it got: `rack.scale(size, 2)`.
- The language knows the function by its name: `drop`, `copy`, `deep_copy`, `get_is_empty` and the operators, such as `equals`, `less_than` and `sum`.

## A function body holds no empty lines

Where you want to leave an empty line inside a function, a second function wants to be. Give the part below it a name. The formatter removes the empty
line. The function is up to you.

## One call per line

**A call is never an argument, and never inside an index.** It has a line and a name of its own, and the compiler writes both for you. The name is the
function's, then the parameter it fills, or `index`:

| You write | You get |
| --- | --- |
| `resize(widest())` | `var widest_width = widest()` and `resize(widest_width)` |
| `resize(scaled(widest()))` | `var widest_length = widest()`, `var scaled_width = scaled(widest_length)` and `resize(scaled_width)` |
| `console.print(widest())` | `var widest_value = widest()` and `console.print(widest_value)` |
| `ages[following()] = 4` | `var following_index = following()` and `ages[following_index] = 4` |

Arithmetic and attributes stay where they are, as in `ages[ages.count - 1]`.

Where a line of its own would change when the call runs, how often, or what it finds, it's an error that tells you the name. That's so in the condition of a
`while`, in an `else if`, in a `case`, right of an `and` or an `or`, after another call on the line, and after a value that the call may change:

```gdscript title=call_argument_error/call_argument_error.spite entry error
uses console = Console()

var asked = 0

func CallArgumentError() {
    while is_small(following()) {
        console.print("{asked} so far")
    }
}

func following(): Integer {
    asked = asked + 1
    return asked
}

func is_small(number: Integer): Boolean {
    return number < 3
}
```
```diagnostic
'following()' is called inside an argument of 'is_small', in the condition of a 'while', so it runs again before every round: compute it in front of the 'while' and again at the end of its body, 'var following_number = following()', and pass 'following_number'
```

This is how it looks:

```gdscript title=call_argument_fixed/token.spite
var text: String

func Token(new_text: String) {
    text = new_text
}
```
```gdscript title=call_argument_fixed/call_argument_fixed.spite entry
uses console = Console()

func CallArgumentFixed() {
    var source = "spite is small"
    var first_word = source.slice(0, 5)
    crash first_word != null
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

**Making an object isn't an argument either.** Give it a line and a name of its own:

```gdscript piece
var label = Label("new")
labels.append(label)
```

This is refused:

```gdscript title=constructor_argument_error/label.spite
var text: String

func Label(starting_text: String) {
    text = starting_text
}
```
```gdscript title=constructor_argument_error/constructor_argument_error.spite entry error
uses console = Console()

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

The compiler makes such an object first itself, except after `and` or `or`, where it is made only when the line gets that far. There the error asks you to write
a guard on the left side in front of the line, and to make the object after it.

**An `if` and its `else` don't start with the same call.** Make it once, before the `if`:

```gdscript title=repeated_branch_error/repeated_branch_error.spite entry error
uses console = Console()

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

The call stays in both branches when the condition changes something it reads, since computing it before the `if` would give another
answer. In `if reader.skip(2) { reader.read(4) } else { reader.read(4) }`, `skip` moves the reader on, so both reads must wait for it.

**A function is called on something with a name.** Name a calculation before you call something on its result:

```gdscript title=computed_receiver_error/computed_receiver_error.spite entry error
uses console = Console()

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

| Instead of | Write | See |
|---|---|---|
| `if not ready { return }` | `fallback ready` | [failure.md](failure.md#an-if-that-only-returns-what-a-fallback-returns-is-a-fallback) |
| a last `if value { ... }` or `if value.class == T { ... }` | `fallback value`, `fallback value.class == T` | [failure.md](failure.md#the-last-if-of-a-function) |
| `var watcher = tracker` and `fallback watcher` | `fallback tracker` | [failure.md](failure.md#narrowing-a-path) |
| a switch with one class and `_:`, each with a `return` | `return value.class == Class` | [control_flow.md](control_flow.md#valueclass--class) |
| a switch whose cases are all the same but one | an `if` and `else` | [control_flow.md](control_flow.md#switch-over-a-union) |
| three `if`s that compare one enum value | a `switch` | [control_flow.md](control_flow.md#switch-over-values) |
| `if a { if b { ... } }` | `if a and b { ... }` | [control_flow.md](control_flow.md#if) |
| a `while` that adds up `prices[index]` | `var total: Integer = prices.sum()` | [`List`](../standard_library/documentation/list.md#add-up-and-sort) |
| a `while` that can only run once | an `if` | [control_flow.md](control_flow.md#while-is-the-only-loop) |
| a `while` that adds up `items[index].price` | `items.sum_price()` | [collections.md](collections.md#member-templates-loops-you-do-not-write) |
| `"hello " + name` | `"hello {name}"` | [values_and_types.md](values_and_types.md#string) |
| `"{count}"` where text is wanted | `count` | [values_and_types.md](values_and_types.md#string) |
| an empty constructor | no constructor | [classes_and_files.md](classes_and_files.md#constructors) |
| `var total = sum()` and `return total` | `return sum()` | |

For these, only you know the better name:

| Instead of | Write |
|---|---|
| an `if` and `else` inside another `if` and `else` | a function for the inner one, or one `switch` |
| `count * total` with an `Integer` and a `Long` | `total * count` ([values_and_types.md](values_and_types.md#wider-arithmetic-goes-wider-operand-first)) |
| `(65536 - 120) * 65536` | the result, `4287102976` |
| `Report(text)` alone on a line | a function on the class that needs it ([classes_and_files.md](classes_and_files.md#constructors)) |

---

Next: [The self-healing compiler](self_healing.md), what is repaired for you and what never is.
