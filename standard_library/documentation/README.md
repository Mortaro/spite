# The standard library

Everything here is in every program without asking for it: you write `List`, `File` or `Console` and it is there. These pages
describe each class completely. If you are new to Spite, start with [getting started](../../documentation/getting_started.md).

## Find what you need

| You have | Page |
|---|---|
| text, single letters, names in another case | [text.md](text.md) |
| whole numbers, decimals, `true` and `false` | [numbers.md](numbers.md) |
| many things in an order | [list.md](list.md) |
| things you look up by a key | [dictionary.md](dictionary.md) |
| all numbers from one to another | [range.md](range.md) |
| something others want to hear about | [observer.md](observer.md) |
| JSON | [json.md](json.md) |
| a date, a time of day, how long something took | [time.md](time.md) |
| something that has to look random | [random.md](random.md) |

| You want to | Page |
|---|---|
| print, read what is typed | [console.md](console.md) |
| know how your program was started, wait, end it | [program.md](program.md) |
| read and write files, list folders, notice changes | [files.md](files.md) |
| run another program | [processes.md](processes.md) |
| talk to another computer | [network.md](network.md) |
| ask a web server, or be one | [web.md](web.md) |
| open a window | [window.md](window.md) |
| work with bytes | [bytes.md](bytes.md) |
| make bytes smaller | [compression.md](compression.md) |
| keep a password, check that nobody changed something | [cryptography.md](cryptography.md) |
| test your code, or time it | [testing.md](testing.md) |

| For games and drawings | Page |
|---|---|
| points, directions and angles | [vectors.md](vectors.md) |
| moving, turning and scaling | [matrices.md](matrices.md) |
| boxes, planes, rays, what the camera sees | [shapes.md](shapes.md) |
| colours | [color.md](color.md) |
| smooth movement and natural patterns | [curves_and_noise.md](curves_and_noise.md) |

| For tools and libraries | Page |
|---|---|
| objects that form a tree | [tree.md](tree.md) |
| looking at classes and their attributes from code | [reflection.md](reflection.md) |
| calling a library written in C | [foreign_libraries.md](foreign_libraries.md) |

## How to read these pages

`names.count` has no parentheses because it only looks. `names.append("Ada")` has them because it does something, or needs
something from you.

A `?` after a type means that the answer may be `null`. `names[7]` is a `String?`: there may be no eighth name. You look
before you use it ([failure.md](../../documentation/failure.md)).

**Stops the program** means that the program ends there with a message that names the line. The library only does that for a
mistake in the program itself, such as writing to a place a list doesn't have. A file that is missing or a text that isn't a
number is never such a mistake: you get `null` or `false`.

A page says what something costs only where you would be surprised. Where Linux and Windows differ, it says so.

## What every class has

Yours have these too, so the pages don't repeat them.

| Write | You get |
|---|---|
| `player.copy()` | a new object with the same values. What it holds is shared: both have the same `inventory` |
| `player.deep_copy()` | a new object, and new objects for everything it holds |
| `player == other` | whether both are of the same class and have equal values |
| `player.class` | its class. `value.class == String` asks what a value is |
| `"{player}"` | a text, for a class that says how it is written |

More in [memory.md](../../documentation/memory.md#do-call-copydeep_copy-for-an-independent-object) and
[functions_and_operators.md](../../documentation/functions_and_operators.md#every-class-has-equals).

## A class of yours with the same name

You may have a `Color` of your own. Inside your program it is then the one you mean, and the library's is `Spite.Color`. If you
only miss something in the library's class, add it there
([packages.md](../../documentation/packages.md#monkey-patching-mods)).

## How these pages are kept true

A program of the specification, [library_pages_are_true](../../specification/tests/library_pages_are_true/library_pages_are_true.spite),
reads these pages and the library's code. It fails when something public isn't described, and when a page lists something
the library doesn't have. It reads a page like this:

- A heading that begins with class names in backticks starts the part about those classes: ``## `Vector2`, `Vector3` ``. That part goes on
  until the next such heading, with any headings in between.
- Everything public has to stand in backticks somewhere in its class's part, outside of the examples.
- What the first column of a table calls has to exist.
- What isn't meant for programs is on a [list](../../specification/tests/library_pages_are_true/machinery.spite), with the reason.

The examples are programs too, and [they are run](../../specification/README.md#the-documentations-programs).
