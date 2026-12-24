# Classes and files

In Spite a file is a class. `person.spite` is the class `Person`, and what the file holds is what a `Person` has and can do:

```gdscript title=person_basics/person.spite
var age: Integer

func Person(new_age: Integer) {
    age = new_age
}
```
```gdscript title=person_basics/person_basics.spite entry
var console = Console()

func PersonBasics() {
    var person = Person(30)
    console.print("age", person.age)
}
```
```output
age 30
```

There is no `class` keyword, and a file never holds two classes. This page explains what goes into a file, how its name becomes the
class's name, how folders put classes together, and how objects are made.

## Names

The shape of a name says what it is:

| Written | What it names |
|---|---|
| `lower_snake_case` | a variable, an attribute, a function, a file or a folder |
| `PascalCase` | a class, a `type`, an `enum` or a `union` |
| `_name` | something [private](#private-names) |
| `$name` | a value filled in while compiling ([metaprogramming.md](metaprogramming.md)) |

Text is written `"in double quotes"`. Single quotes are for the values of an enum, `'mage'`. A comment starts with `#`. A new line
ends a statement and separates the entries of a list, an enum, a union or a `type`; on one line, commas do.

These words can't be names: `var func return if else while switch type enum union generic fallback crash and or not null true false
this`. `load`, `preload` and `singleton` are special only where they are used.

If you write a word from another language, such as `let`, `const`, `do` or `class`, the compiler says what Spite has instead, or
corrects it. Such a word is still free as a name, and so are the names of library classes.

Every object already has `class`, `attributes`, `functions` and `instances` ([reflection.md](reflection.md)), so nothing of
yours may have one of these names.

## A misnamed file or folder is renamed

Files and folders are named in `snake_case`. When one isn't, the compiler renames it on the disk, corrects every `load` that names
it, and compiles again:

    ToolHelper.spite: fixed: 'ToolHelper.spite' was not named in snake_case, every file is lowercase words joined by '_'; renamed it 'tool_helper.spite'

`toolHelper`, `tool-helper`, `tool helper` and `tool__helper` all become `tool_helper` as well. You get an error and rename it
yourself when the compiler can't be sure: the name still wouldn't be right (`2kit`), something else already has the new name, the
file isn't part of your program, or a `load` names a path through the folder (`load "BadFolder/inner"`). The program's own folder is
never renamed, and neither is its entry file. If `x_y.spite` and `xy.spite` stand side by side, both name the class `Xy`, which is an
error.

### What a moved file names follows it

When the compiler moves or renames a file, it also corrects every path that this changes: links to a page in comments, `load` and
`preload` lines, and links in markdown pages. The line about the move counts them:

    game/BadFolder: fixed: the folder 'BadFolder' was not named in snake_case, every folder is lowercase words joined by '_'; renamed it 'bad_folder'; 3 links and 1 load follow it

It looks at the files of your program, and at the markdown pages in its folder and in the same repository. In the rest of the repository
it leaves out hidden folders, any folder with a `.git` of its own, and every file or folder that the repository's top `.gitignore` names
plainly (`output`, `output/`, `/output/`; a pattern like `out*` isn't followed). Loaded packages and generated files are never changed.

## Capitals in a row are one word

`XYPlot` is the words `xy` and `plot`, and `HTTPHelper` is `http` and `helper`. So the file of `XYPlot` is `xy_plot.spite`. In code you may
write `XYPlot` or `XyPlot`. The formatter writes the constructor as `func XyPlot()`. The texts `snake_case` and `pascal_case` follow the same rule
([text.md](../standard_library/documentation/text.md#names-in-another-form)):

```gdscript title=capitals_in_a_row/capitals_in_a_row.spite entry
var console = Console()

func CapitalsInARow() {
    var name = "XYPlot"
    var words = name.snake_case
    console.print(words)
}
```
```output
xy_plot
```

## A folder is a class

A folder is a class too. The file inside it with the folder's name is that class's own file: `framework/framework.spite` is
`Framework`, and `framework/component.spite` is `Framework.Component`, a class nested in it. A folder without such a file is an empty
class.

Inside the folder, its classes and types are reached by their bare names. From outside, they are written through the folder:

```gdscript title=folder_class/framework/framework.spite
enum Shade {
    'light'
    'dark'
}
```
```gdscript title=folder_class/framework/component.spite
var name = "component"
```
```gdscript title=folder_class/framework/button.spite
var shade: Shade = 'light'

func label(): String {
    var component = Component()
    return "{component.name} button"
}
```
```gdscript title=folder_class/folder_class.spite entry
var console = Console()

func FolderClass() {
    var button = Framework.Button()
    var label = button.label()
    var shade: Framework.Shade = 'dark'
    button.shade = shade
    console.print(label, button.shade)
}
```
```output
component button dark
```

Nesting is only naming. A nested class holds no object of the class around it and doesn't see its private names.

The names in one class must all be different: `enum Component` in `framework/framework.spite` and a file
`framework/component.spite` can't both be `Framework.Component`.

A bare name is looked for from the inside out: in the class itself, then in the classes around it, then in
the standard library. That gives three places a class can come from:

- **The program.** The entry class is the root, and every other class of the program is nested in it: `game/ui/ui.spite` is `Game.Ui`.
  You never have to write `Game.` inside the program.
- **A loaded folder** is a root of its own: `weather/forecast.spite` is `Weather.Forecast` ([packages.md](packages.md)).
- **The standard library**, whose classes are all nested in `Spite`. It comes last, so a class of yours called `String` hides the
  library's, which is then written `Spite.String`. It never changes the library's. To do that,
  [reopen it](#reopening-a-class).

## What a file holds

A file holds declarations and nothing else, in this order:

1. `singleton`, if there is only one of the class ([below](#singletons));
2. `generic $name` lines, for values filled in by whoever uses the class
   ([metaprogramming.md](metaprogramming.md#generics-and-codegen-values-));
3. `enum`, `union` and `type` declarations;
4. attributes (`var`): first those that hold a singleton, then the public ones, then the private ones, with a blank line between the
   groups;
5. the constructor;
6. the other functions, public ones first.

A file in another order is put in order by the compiler. This one has most of it:

```gdscript title=ordered_file/inventory.spite
generic $item_type

enum Sorting {
    'by_name'
    'by_count'
}

type Counted {
    count: Integer
}

var items = List<$item_type>()
var sorting: Sorting = 'by_name'

func add(item: $item_type) {
    items.append(item)
}

func total(): Integer {
    return items.sum_count()
}
```
```gdscript title=ordered_file/crate.spite
var count: Integer

func Crate(new_count: Integer) {
    count = new_count
}
```
```gdscript title=ordered_file/ordered_file.spite entry
var console = Console()

func OrderedFile() {
    var inventory = Inventory<Crate>()
    var small_crate = Crate(3)
    inventory.add(small_crate)
    var large_crate = Crate(4)
    inventory.add(large_crate)
    var total = inventory.total()
    console.print(total, inventory.sorting)
}
```
```output
7 by_name
```

There are no statements outside a function:

```gdscript title=file_scope_error/file_scope_error.spite entry error
var console = Console()

console.print("not allowed")

func FileScopeError() {
    console.print("a statement inside a function is fine")
}
```
```diagnostic
a file holds declarations and nothing else
```

### An attribute takes the type of its default

`var health = 100` is an `Integer`, because its default is one. The default may also be a list, a constructor, another attribute above
it, or a call of a function that says what it returns: `var texture = _source.with_layer("a").texture()` has the type `texture()`
returns. A list takes the type of its first entry: `var starts = [Vector3(0.0, 1.0, 0.0)]` is a `List<Vector3<Float>>`.

Write the type when the default can't say it: `var target: Pet? = null`, or an attribute without a default.

### Naming another class's union or type

An `enum`, a `union` or a `type` belongs to the class whose file declares it. Another class writes it through that class:

```gdscript title=named_through_its_class/shelter.spite
union Pet {
    Cat
    Dog
}

var taken = List<String>()

func take(pet: Pet) {
    var name = pet.name()
    taken.append(name)
}
```
```gdscript title=named_through_its_class/cat.spite
func name(): String {
    return "cat"
}
```
```gdscript title=named_through_its_class/dog.spite
func name(): String {
    return "dog"
}
```
```gdscript title=named_through_its_class/named_through_its_class.spite entry
var console = Console()

func NamedThroughItsClass() {
    var shelter = Shelter()
    var cat = Cat()
    var pet: Shelter.Pet = cat
    shelter.take(pet)
    var name = named(pet)
    var taken = shelter.taken.count
    console.print(name, taken)
}

func named(pet: Shelter.Pet): String {
    return pet.name()
}
```
```output
cat 1
```

Values of an enum are written by themselves, `'mage'`. Only a variable's type needs `Player.Job`.

### A union or type two classes declare

Declare a union or a type in the class that uses it. When two classes of one folder declare the same one, with the same name and the
same members, the compiler moves it to the folder's class and both use that one. For classes in different folders, it goes to the
nearest folder around both.

Two unions with the same name and different members stay as they are, unless they would end up in the same class. Then you get an
error and rename one.

## Constructors

The function named like the class is its constructor. A class needs one only when there is something to set up. Without it, an object
is made from the defaults:

```gdscript title=team_roster/member.spite
var name = "unnamed"
var level = 1
```
```gdscript title=team_roster/team_roster.spite entry
var console = Console()

func TeamRoster() {
    var members = List<Member>()
    var first_member = Member()
    members.append(first_member)
    var second_member = Member()
    members.append(second_member)
    var members_count = members.count
    console.print("count", members_count)
    crash members.count == 2
    console.print("first name", members[0].name, "level", members[0].level)
}
```
```output
count 2
first name unnamed level 1
```

There is no `new`. A constructor is for setting up: `fallback` isn't allowed in it, and `crash` is how it says that something is a bug
([failure.md](failure.md#fallback-is-not-allowed-in-a-constructor)). An empty constructor is removed by the compiler, unless it takes
parameters, which is an error:

```gdscript title=empty_constructor_error/holder.spite
var held = 0

func Holder() { }
```
```gdscript title=empty_constructor_error/empty_constructor_error.spite entry
var console = Console()

func EmptyConstructorError() {
    var holder = Holder()
    console.print(holder.held)
}
```

### An attribute the constructor fills has no default

If the constructor always gives an attribute its value, write its type and no default:

```spite
var score = 0
var target: Pet

func Hunt(given: Pet) {
    target = given
}
```

Every way through the constructor must give it a value, and nothing may read it before that, neither a default nor a function the
constructor calls. The error names the attribute and the path or line. A default may name a function that reads it, as long as nothing
calls it yet:

```gdscript title=default_names_a_function/holder.spite
var console = Console()

var act: Function<Nothing> = rest
var name: String

func Holder(given: String) {
    name = given
}

func rest() {
    console.print(name, "rests")
}
```
```gdscript title=default_names_a_function/default_names_a_function.spite entry
func DefaultNamesAFunction() {
    var holder = Holder("ivy")
    holder.act()
}
```
```output
ivy rests
```

When another file [reopens](#reopening-a-class) the class and replaces the constructor, the new constructor has to fill it.

#### A class of a fixed layout keeps its order

A few library classes (`Buffer`, `ForeignCallback` and the reflection classes) are laid out in memory in the order of their
attributes, so the compiler doesn't sort those.

### A default the constructor replaces is removed

A default that the constructor overwrites before anything reads it is never seen. The compiler removes it:

```spite
var values = List<Integer>()

func Holder(start: Integer) {
    values = List<Integer>()
    values.append(start)
}
```

becomes `var values: List<Integer>`. It does this for numbers, texts, enum values, `null` and empty collections. A default that makes an
object of yours, such as `Pet()`, stays, since making it may do something. So does one that is converted to the written type:
`var gate: Gate? = "north"` runs your `Gate(from: String)`.

### Defaults are given in the order their reads need

A default may use another attribute, even one written below it. The compiler works out the order:

```gdscript title=default_order/default_order.spite entry
var console = Console()

var tripled: Integer = _hundred * 3

var _hundred = 100

func DefaultOrder() {
    console.print(tripled)
}
```
```output
300
```

This counts for writes as well. Here `start()` sets `_ready`, so `_ready` gets its own default first:

```gdscript title=default_write_order/default_write_order.spite entry
var console = Console()

var started: Boolean = start()

var _ready = false

func DefaultWriteOrder() {
    console.print(started, _ready)
}

func start(): Boolean {
    _ready = true
    return true
}
```
```output
true true
```

Defaults that don't need each other run from top to bottom. When they need each other in a circle, no order works:

```gdscript title=default_circle/default_circle.spite entry error
var console = Console()

var _first: Integer = _second + 1
var _second: Integer = _first + 1

func DefaultCircle() {
    console.print(_first, _second)
}
```
```diagnostic
the default of '_first' reads '_second', whose default reads '_first': the defaults are given in the order their reads need, and these need each other in a circle, so none of them can come first: give one of them a default that reads or writes none of the others
```

### Defaults run first in every constructor

When an object is made, the arguments are worked out first, then the attributes get their defaults, and then the constructor's own
lines run. So the constructor can read every default:

```gdscript title=defaults_first/defaults_first.spite entry
var console = Console()

var greeting = shown("the default")

func DefaultsFirst() {
    console.print("the constructor, after {greeting}")
}

func shown(text: String): String {
    console.print(text)
    return text
}
```
```output
the default
the constructor, after the default
```

The same holds for a class without a constructor and for an object that a
[conversion or a preset](#constructors-conversions-and-presets) makes.

### A constructed object is kept and used

`Report(text)` as a statement of its own makes an object and throws it away. Write a function instead:

```gdscript title=dropped_report/report.spite
var console = Console()

func Report(text: String) {
    console.print("report: {text}")
}
```
```gdscript title=dropped_report/dropped_report.spite entry error
func DroppedReport() {
    Report("the door opens")
}
```
```diagnostic
'Report("the door opens")' makes a 'Report' and drops it: a constructed object must be kept and used, so a class whose construction is the whole point should be a function instead
```

### Objects that make each other in a circle

If making an A makes a B, and making a B makes an A, it never ends:

```gdscript title=making_circle/flow.spite
var grid = Grid()

func grid_name(): String {
    return grid.name
}
```
```gdscript title=making_circle/grid.spite
var name = "grid"
var flow = Flow()

func flow_grid_name(): String {
    return flow.grid_name()
}
```
```gdscript title=making_circle/making_circle.spite entry error
var console = Console()

func MakingCircle() {
    var flow = Flow()
    var name = flow.grid_name()
    console.print(name)
}
```
```diagnostic
'MakingCircle.Flow' makes 'MakingCircle.Grid', which makes 'MakingCircle.Flow': objects that make each other in a circle never finish being made, so one of them has to be handed in through a constructor or made only where it is needed
```

Break the circle where one of them can wait: `var grid: Grid? = null`, set later, or an object handed in through the constructor.

## Constructors, conversions and presets

A class is built in three ways, and each has a fixed shape so it can't be mistaken for another:

| Kind | Shape | Who calls it |
|---|---|---|
| **constructor** | named after the class, no return type, fills `this` | the program: `Meters(42195)` |
| **conversion** | named after the class, one parameter named `from`, returns its class's `?` | the compiler, wherever a value of the `from` type meets the class |
| **preset** | a PascalCase name of its own, no parameters, returns exactly the class | the program: `Meters.Marathon()` |

```gdscript title=distances/meters.spite
var amount: Integer

func Meters(starting_amount: Integer) {
    amount = starting_amount
}

func Meters(from: String): Meters? {
    var read: Integer? = from
    fallback read.class == Integer
    return Meters(read)
}

func Marathon(): Meters {
    return Meters(42195)
}
```
```gdscript title=distances/distances.spite entry
var console = Console()

func Distances() {
    var run = Meters.Marathon()
    console.print(run.amount)
    var walked: Meters = "1200"
    console.print(walked.amount)
}
```
```output
42195
1200
```

**A conversion** lives in the class it builds, so `String` knows nothing of `Meters`, `IpAddress` or `Color`. It
always answers its class's `?`: `Meters(from: String): Meters?` answers `null` for text that isn't a number, and the
caller narrows it. The compiler writes that answer when it is missing: `: Meters` becomes `: Meters?`, and so does no
answer at all on a function whose `return`s give a value (`fixed: the conversion 'Meters(from: String)' answers its
class's '?', whether or not it can fail; wrote ': Meters?'`). A function named after its class that takes `from` and
returns nothing is an error at its own line: a constructor names its parameter otherwise. Only a function named after a class is a conversion: any
other function may call its only parameter `from` (`func distance(from: Integer): Integer`). A value's text, truth and bytes always exist, so
`String(from: X)`, `Boolean(from: X)` and `Buffer(from: X)` may answer `String`, `Boolean` and `Buffer` plainly. A literal needs no narrowing: `var walked: Meters = "1200"` is read while compiling, and
`var walked: Meters = "far"` is a compile error (`the literal "far" does not convert: 'Meters(from: String)' answers null
for it`). Text held in a local, or with a hole in it, is read at run time. A conversion that does more than work out its
answer (it prints, reads the system, changes a singleton) always runs at run time, literal or not, and stays a `T?`. A
conversion with no `null` path needs no narrowing. A class has at most one conversion from each type. It is never
called by name: where a `String` is given and a `Meters?` is wanted, the compiler calls it, and writing the call
yourself is not kept. `var walked: Meters? = Meters("1200")` is rewritten to `var walked: Meters? = "1200"` with
`fixed: 'Meters("1200")' is what writing '"1200"' here already does, since its place casts it; wrote '"1200"'`, and
`var walked = Meters("1200")`, where nothing wants a `Meters`, asks for a place that does, `var converted: Meters? =
"1200"`. The same holds for numbers and enums: `Float(count)` and `Mood(text)` are written `count` and `text` where a
`Float` or a `Mood?` is wanted. An enum or a union declared in a class gets its conversions in that class, named by the type
alone (`func Job(from: String): Job?`). Text already converts to an enum by its values with nothing written. A
generic class names its filled self in a conversion, `func Wrapper(from: $held): Wrapper<$held>?`, and the compiler
calls it wherever a value of the filled type meets that copy (`var wrapped: Wrapper<Integer> = 5`).

### A conversion taking a type

A conversion may take a `type`, or name generic arguments that are `type`s, and then it converts every value that
meets them, compiled once per class it meets, the way a function taking a `type` is
([functions_and_operators.md](functions_and_operators.md#a-function-taking-a-union-or-a-type-is-copied-per-argument-type)).
The library writes emptiness once, `type Sized { is_empty: Boolean }` with `func Boolean(from: Sized)`, so a `List`,
a `Dictionary`, a `String` and a program's own collection are false in a condition when empty with nothing more
written, and a list's text is `func String(from: List<Printable?>)`, for a list of anything that has a text. A
`type` a generic class declares is named through the class, the same for every copy: `Matrix3` declares `type
Element` for its `$number_type`, and `func String(from: Matrix3<Matrix3.Element>)` is the text of every matrix. Such
a conversion is checked in each copy, as the class it meets: its holes on `from.column_0_row_0` show a `Float` in
`Matrix3<Float>`'s copy, though `Element` itself names no text. A conversion written for a class exactly comes
first; where a class meets two `type`s that each have one, neither is the one, and that is an error naming both:
`'Shelf' meets both 'Sized' and 'Stocked', and each has a Boolean(from:), so neither is the one: write Boolean(from:
Shelf) for it`.

**A preset** names a special value of its class: `Float.Pi()`, `Integer.Largest()`. It builds a fresh
value on each call, so nobody can change a shared one. Its body is a single `return` of literals (`null` among them),
other presets or a constructor call on literals: it does no work but building. The compiler folds a preset into one
value made while compiling only when the constructor it calls reads nothing; one whose constructor reads the system
runs at each call. `Random.Unpredictable()` is `return Random(null)`, and `Random`'s constructor seeds itself from
`Cryptography.SecureRandom` when given `null`, so each call answers a different generator.

A preset is a function, so it is called: `Float.Pi` where a value belongs is rewritten to `Float.Pi()`. Where a type
belongs, or with an argument, it is an error that says what the name is:

```gdscript title=preset_type/preset_type.spite entry error
var console = Console()

func PresetType() {
    var angle: Float.Pi = 1.5
    console.print(angle)
}
```
```diagnostic
'Float.Pi' is a preset of 'Float', not a type: call it with no arguments, 'Float.Pi()'
```

A conversion and a preset answer with `return` and never assign `this`. Only these three shapes build a class.

## Singletons

A class whose first line is `singleton` has one instance. Its constructor gives that instance wherever it is called:

```gdscript title=singleton_basics/scoreboard.spite
singleton

var points = 0

func score(amount: Integer) {
    points = points + amount
}
```
```gdscript title=singleton_basics/singleton_basics.spite entry
var console = Console()
var home = Scoreboard()
var away = Scoreboard()

func SingletonBasics() {
    home.score(2)
    away.score(3)
    var is_singleton = Scoreboard.is_singleton
    console.print(home.points, home == away, is_singleton)
}
```
```output
5 true true
```

`Console`, `Program`, `Environment`, `Build` and `Clock` are singletons. `File` and `Directory` aren't, since there are many files.

**Bind it once, as an attribute.** `var console = Console()` stands with the other attributes, so the top of a file shows every
singleton the class uses. Written inside a function, the compiler moves it there:

```gdscript title=singleton_inline_error/singleton_inline_error.spite entry
var console = Console()

func SingletonInlineError() {
    console.print("built for {Build().target_operating_system}")
}
```
```diagnostic
fixed: 'Build()' is a singleton, and was made here; bound it once beside the attributes, 'var build = Build()', and used 'build'
```

Only a function you add to `String`, a number, `List`, `Dictionary` or `Buffer` binds a singleton as a local, since every text or
list would otherwise carry the attribute.

**It is made when first asked for**, and lives until the program ends. One the program never reaches costs nothing
([optimizations.md](optimizations.md#a-singleton-is-made-on-first-use-by-a-function-of-its-own)). You need no lock when work runs at
once ([concurrency.md](concurrency.md#no-lock-to-write)).

**At the end, `drop()` runs**, first for your program's and its packages' singletons, then for the library's, and the newest first in each.
One that uses another as it goes is let go before the other, so a `drop()` may use any singleton. If two use each other while going, the second one stops the program and names the circle.

**Singletons may know each other.** `Flow` may have `var grid = Grid()` while `Grid` has `var flow = Flow()`, as long as neither uses
the other while it is being made. That would be a half-made object, so it is an error.
A singleton whose constructor makes an object that has the same singleton as an attribute is one as well, since it asks for itself before it is there.

### One instance per argument values

A singleton can take arguments. Then there is one instance for each set of values:

```gdscript title=radio/channel.spite
singleton

var messages = List<String>()
var number: Integer

func Channel(channel_number: Integer) {
    number = channel_number
}
```
```gdscript title=radio/radio.spite entry
var console = Console()
var news = Channel(1)
var music = Channel(2)
var news_again = Channel(1)

func Radio() {
    news.messages.append("storm tonight")
    music.messages.append("song")
    news_again.messages.append("roads closed")
    var news_count = news.messages.count
    var music_count = music.messages.count
    var music_number = music.number
    console.print(news == news_again, news == music, news_count, music_count, music_number)
}
```
```output
true false 2 1 2
```

`news` and `news_again` are the same channel, `music` is another. The arguments must be written out: numbers, texts, `true`,
`false` or enum values, not variables.

A generic singleton has one instance for each type it is filled with:

```gdscript title=generic_singleton/column.spite
singleton

generic $component_type

var values = List<$component_type>()
```
```gdscript title=generic_singleton/generic_singleton.spite entry
var console = Console()
var numbers = Column<Integer>()
var again = Column<Integer>()
var words = Column<String>()

func GenericSingleton() {
    numbers.values.append(1)
    again.values.append(2)
    var number_count = again.values.count
    var word_count = words.values.count
    console.print(numbers == again, number_count, word_count)
}
```
```output
true 2 0
```

### A singleton is never passed

A parameter can't have a singleton class as its type. Every class reaches a singleton itself, so the parameter would only be a second way to the same
object. The compiler removes the parameter and its argument at each call, and the function reads the singleton:

```gdscript title=passed_singleton/passed_singleton.spite entry
var console = Console()

func PassedSingleton() {
    announce(console, "ready")
}

func announce(output: Console, text: String) {
    output.print(text)
}
```
```diagnostic
fixed: 'announce' was given 'console', a singleton it reaches itself; wrote 'announce("ready")'
fixed: 'announce' took the singleton 'Console' as 'output', which every class reaches itself; removed the parameter and read 'console', bound beside the attributes
```

It is an error for you to repair when the compiler can't tell what to write: the singleton takes arguments, the parameter may be `null`, the function is
used as a value or assigns the parameter, or another class has a function of the same name. The error names the function and the parameter.

A parameter whose type is a [`type`](values_and_types.md#inline-types-and-duck-typing) takes any class that fits it, a singleton too. So does a `$name`. Write one of these when other
classes should fit as well. A conversion, `X(from: Y)`, may name a singleton, because the class of the value picks it.
A written setter, `set_console(value: Console)` beside `var console = Console()`, takes the type of its attribute, as every setter does.

## Classes are references

Numbers, `Boolean`s and enum values are copied when you pass them. Everything else is shared: a function that gets a `Member`
gets the same object, and the caller sees what it changes.

```gdscript title=level_up/member.spite
var level = 1
var name: String

func Member(new_name: String) {
    name = new_name
}
```
```gdscript title=level_up/level_up.spite entry
var console = Console()

func LevelUp() {
    var hero = Member("Aria")
    bump_level(hero)
    console.print("name", hero.name, "level", hero.level)
}

func bump_level(member: Member) {
    member.level = member.level + 1
}
```
```output
name Aria level 2
```

Two names can hold one object. When you want a second one, `copy()` it
([memory.md](memory.md#do-call-copydeep_copy-for-an-independent-object)):

```gdscript title=shared_member/member.spite
var level = 1
```
```gdscript title=shared_member/shared_member.spite entry
var console = Console()

func SharedMember() {
    var original = Member()
    var alias = original
    var independent = original.copy()
    alias.level = 5
    independent.level = 9
    console.print("original level", original.level)
    console.print("independent level", independent.level)
}
```
```output
original level 5
independent level 9
```

## `this`

A class reads and calls its own members by name: `level`, `score(2)`. Writing `this.level` is corrected to `level`. `this` is for
handing the object itself to something else:

```gdscript title=this_basics/registry.spite
var names = List<String>()

func record(drink: Drink) {
    names.append(drink.name)
}
```
```gdscript title=this_basics/drink.spite
var name: String

func Drink(new_name: String) {
    name = new_name
}

func join(registry: Registry) {
    registry.record(this)
}
```
```gdscript title=this_basics/this_basics.spite entry
var console = Console()

func ThisBasics() {
    var registry = Registry()
    var tea = Drink("tea")
    tea.join(registry)
    var coffee = Drink("coffee")
    coffee.join(registry)
    var joined_names = registry.names.join(", ")
    console.print(joined_names)
}
```
```output
tea, coffee
```

In a function of a number class, `this` is the number ([values_and_types.md](values_and_types.md#numbers-are-classes)). `class`, written
by itself, is the object's own `Class` ([reflection.md](reflection.md)).

## Printing a class

`console.print` writes each value's text, `String(from: X)`, so a class prints once the program's reopen of `String`
says how, and printing one that has none is a compile error naming `String(from:)`
([values_and_types.md](values_and_types.md#a-hole-shows-a-value-through-stringfrom)). `console.debug` needs nothing:
a value with a text shows that text, and any other object shows its class and public attributes by reflection
([console.md](../standard_library/documentation/console.md)).

```gdscript title=spite/string.spite
func String(from: PrintingAClass.Lamp): String {
    return "the {from.room} lamp"
}
```
```gdscript title=printing_a_class/lamp.spite
var lit = false
var room: String

func Lamp(starting_room: String) {
    room = starting_room
}
```
```gdscript title=printing_a_class/printing_a_class.spite entry
var console = Console()

func PrintingAClass() {
    load "../spite"
    var lamp = Lamp("hall")
    console.print(lamp)
    console.debug(lamp)
}
```
```output
the hall lamp
the hall lamp
```

## Private names

A name that starts with `_` can only be used inside its class, a reopening of it included. From anywhere else it is an error, which names
the public function to use when there is one.

On a parameter, `_` means something else: the function doesn't use it, on purpose ([style.md](style.md#nothing-unused)).

## Reopening a class

A file can add to a class that already exists, or replace parts of it. This is how a program adds a setting to `Environment` or a
function to `Integer`, and how a mod changes a game.

It takes a second file for the same class, in a folder loaded later. Its functions and attributes replace those with the same name and
add the others. For a class of the standard library, that is the folder `spite/` beside the program's folder:

    game/game.spite            load "../spite"
    spite/integer.spite        adds to the library's Integer

`game/integer.spite` would be a class of its own, `Game.Integer`. [packages.md](packages.md#replacing-a-loaded-class) shows how to
reopen a class of a package.

What the rest of the program relies on must stay true:

- an attribute may get another default, but keeps its type;
- a function may get another body, but keeps its parameters and what it returns;
- a constructor keeps its parameters. To make the class from something else, add a
  [conversion](#constructors-conversions-and-presets).

Within one file, a name is declared once. There is no overloading.

Look for what the library has before you add to it. A function that does what an operator of the class does already, such as a
second way to multiply two matrices, is an error that names the operator.

## There is no `static`

In other languages `static` marks a function that belongs to the class and not to an object. In Spite a class is itself an object, an
instance of `Class` ([reflection.md](reflection.md)). A function that works on the class is a function of that object, so there is
nothing left for a keyword to say.

## A class name means one class

`physics/plugin.spite` is `Physics.Plugin`. If there were a `plugin.spite` at the root too, `Plugin` would mean one class inside
`physics/` and another outside. That is an error, and you give one of them a clearer name. `Physics.Plugin` beside `Audio.Plugin`
is fine, because neither is around the other.

A class of yours may have the name of a library class. Yours is the nearer one, and the library's is written with `Spite.`:

```gdscript title=own_vector/geometry/vector3.spite
var height = 2.5
```
```gdscript title=own_vector/geometry/meter.spite
var console = Console()

func measure() {
    var mine = Vector3()
    var theirs = Spite.Vector3(1.0, 2.0, 3.0)
    console.print(mine.height)
    console.print(theirs.z)
}
```
```gdscript title=own_vector/own_vector.spite entry
func OwnVector() {
    var meter = Geometry.Meter()
    meter.measure()
}
```
```output
2.5
3
```

A folder inside a loaded package that has the name of another loaded package reopens that package
([packages.md](packages.md#monkey-patching-mods)).

## A word every name repeats is a folder

`HighBlock`, `HighFunction` and `HighValue` have a folder written into their names. With three such files in one folder, the
compiler makes the folder: they become `high/block.spite`, `high/function.spite` and `high/value.spite`, and the classes
`High.Block`, `High.Function` and `High.Value`. It also changes every place that names them. When the new folder
hides a class of the standard library, as `path/` hides `Path`, the places that meant the library's say `Spite.Path` from then on.

You get an error and move them yourself when that could go wrong, for example when the folder is already there.

Only whole words count, so `Higher` isn't one of them, and two files with the same word are fine. Folders don't count.

---

Next: [Programs](programs.md), the entry file, the standard library every program has, and its settings.
