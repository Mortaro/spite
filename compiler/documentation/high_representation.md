# The high representation

The syntax tree says what was written. The high representation says what it means: every value has a type and every call
names the one function it reaches. The [proofs](proofs.md) and most [optimisations](optimizations.md) read it, because "may
this be null?" has no answer in the tree.

`spite --release --high-ir` writes it to `.spite/build/<name>.high_ir.txt`. This is `sum_price()`, which the compiler wrote
for a `List` of items with a `price` (each line goes on with every field of the statement, left out here):

    function List_of_Shop_Item.sum_price(): Integer
        var total: Integer = 0
        var index: Integer = 0
        while (index less this._length)
            var item: Shop.Item = List_of_Shop_Item._read_value(this; index)
            total = (total add item.price)
            index = (index add 1, proven to fit)
        return total

The arguments after the `;` are the written ones, and what comes before it is the object the function is called on. The
notes come from the proofs: `proven to fit` says this addition needs no check.

## Building it

The builder starts at the entry's constructor and builds one function at a time. Each call it meets asks for the function
it reaches, and the builder is done when nobody asks for more. So a function that nothing reaches is never built, and never
in the executable. A [check](architecture.md#checking-the-functions-nobody-calls) builds the others too, for their mistakes
only.

**The builder only builds.** It hands what it found to a rule in `validators/high_intermediary_representation/`, and the rule
decides whether it is a mistake. What the program may say is then decided by the proofs, and what runs faster by the passes.
Nothing in the builder makes code faster.

Some things are simpler in the high representation than in the language:

- `a[b]` is a call of `get_at(b)`, and `a[b] = c` one of `set_at(b, c)`.
- `crash` and a failed check are one statement, `Stop`, with the text it prints.
- An argument is fitted to its parameter by the two types alone (widened, made nullable, put into a union), a cast with a
  plain call [as that call](#an-argument-cast-is-its-plain-call). Where the value came from decides only how it is counted,
  never what is passed.

### A function is built the same whatever was built before it

The names the builder makes up (a temporary, the class of a literal) are numbered per function, and each function keeps the
list of its own crash sites. So building a function gives the same result whichever functions were built before it. Building
it twice does as well: where the builder changes a condition before it builds it (`crash found.statement` tests `found`
first), it marks the changed tree, and a second build starts from the written one.

### A body records what it read

A body may read answers that other functions add while the program builds (spite_compiler#868). When the
[`body_reads` check](settings_and_plan.md#checks-for-whoever-works-on-the-compiler) is asked for, each body keeps a record
of those readings (`building/body_reads.spite`), one line each with its family, what was asked and the answer:

| Family | Noted in |
|---|---|
| a known copy | `folded/known_copies.spite` |
| a compared flow | `compared_flows.spite` |
| a late answer, decided or left open | `late_answers.spite` |
| retyped parameters | `typed_copies.spite` |
| a value or instance finder | `wrappers.spite` |
| what an attribute's reach reads and writes | `wrappers.spite` |

Each family is noted at the `Context` table its helpers read, not at the helpers. The record is what a kept typed body
would be checked against before it is used again. With the check off nothing is noted.

### Checking the records

Once the build settles, the `body_reads` check builds every body from the source again from a `Checkpoint`. It compares
the printed high representation and the record of each body with its first build, then puts the build back. Three
outcomes:

- **same**: the body did not change.
- **changed with its record**: the body changed and so did its record, so a kept body would have been built again.
- **missed**: the body changed while its record stayed the same. The check writes `a record missed what it read:
  Owner.name`, since a kept body would have stayed stale (D4530).

It ends with `body reads: N same, N changed with their record, N missed`. The spec
`a_body_record_names_what_it_missed` runs it with `drop_a_read` and expects one missed body. A run over the compiler's
own source is the measurement of D4891 made again with every record.

## The typed desugar

Most short forms become plain Spite while a file is read ([tags](reading.md#what-desugaring-a-tag-keeps-in-mind)). Some
of them can't, because their plain form depends on types that are only known here. The builder asks `desugaring/` for the
plain form when it meets one, and builds that instead.

The plain form is made of the shapes of the syntax tree, but it is never put into the file's tree. So a fix or a formatter
can't write it into your file, and two copies of a generic function each get their own. Each node carries `is_desugared`, so
a rule about what the program wrote does not judge it, and errors speak about the written form.

### A fallback is an if that notes and returns

```gdscript
fallback count > 0
```

in a function that answers a `T?` is built as

```gdscript
if not count > 0 {
    Spite.Asserts().failed("...", false)
    return null
}
```

`failed` notes where the program gave up, which a later crash report shows. The library's own fallbacks note nothing. What
is returned is `null` for a `T?`, the zero of a number, `false`, an empty text, and an object made with no arguments for a
class that can be made so. Any other answer type has no plain default, and a rule refuses the `fallback`.

### A variadic call hands a list

`shout("a", "b")`, where `shout` takes `...words: List<String>`, is `shout(["a", "b"])`. From there on `words` is an ordinary
`List`. The number of arguments is judged on the written call before that.

### An argument cast is its plain call

An argument that its parameter casts is handed as the conversion call it means, written into the copy being built:

| Written | The parameter takes | Plain form |
| --- | --- | --- |
| `show(index)` | `String`, `index` an `Integer` | `show(Spite.String(index))` |
| `take_long(index)` | `Long` or `Long?`, `index` an `Integer` | `take_long(Spite.Long(index))` |
| `take_number(shade)` | `Integer`, `shade` a `Shade` | `take_number(Spite.Integer(shade))` |
| `paint(2)`, `paint(text)` | `Shade` of the class `Game`, `text` a `String` | `paint(Game.Shade(2))`, `paint(Game.Shade(text))` |
| `paint(text)` | `Color`, which declares `Color(from: String)` | `paint(Game.Color(text))` |

The class is named by its whole name, with `Spite.` before a class of the library, so a program's own `String` or `Long`
never stands in for it; when that name would find another class from here, the argument stays as written. The plain call is
built like any cast by name: the builder sees a conversion to the class its place wants and fits the argument into it, so
the plain form answers exactly what the argument answered before. It is written only where the class surely has that
conversion, so a refusal that follows (a number that may not fit, a conversion that may answer null) is told once, at the
argument, in the same words.

The builder keeps the written argument beside its plain form. A rule that asks what a loop does with its items reads the
plain form and sees that a call is made: `while` over `numbers` calling `take_long(numbers[index])` is not turned into
`numbers.each(take_long)`, which would hand `take_long` an `Integer`. A fix that prints the code prints the written one.

#### What the builder still fits

These argument casts have no plain call the stage can write, so the builder's fitting adds them, as it does for every other
place a value meets a type (a `var`, a `return`, an item of a list):

- **A value handed to a `type` or a union.** A `type` and a union make no object, so `Printable(x)` is no call; the value
  is handed in as it is.
- **A null answer.** `T` where `T?` is wanted, and `T?` where a proof says it is there, change no value, so there is no call
  to write.
- **An enum's text.** `String(shade)` names no conversion of `String`: the text comes from the enum's owner, so the call
  would be read as making a `String` from nothing it takes.
- **A value that may be null.** A `T?` handed to a number or a class needs its presence proven or its zero taken first, and
  neither is a conversion of the class it meets.
- **A parameter a copy is made for.** For a parameter of a union or a type parameter, the type it casts to is the copy's,
  known only once the call has chosen the copy.
- **A conversion through a `type` parameter.** `Color(from: Printable)` is chosen among the conversions that take an open
  type, which can refuse two that both take it and makes a typed copy of the one it picks; asking it twice would tell that
  refusal twice.
- **A conversion of a generic class, or into or out of `Json` or `Buffer`.** The first needs its class's type arguments
  written, and the builder writes the second itself when the class declares none, so no call by name reaches it.

A conversion the builder still makes this way is noted beside the written argument like a plain form, so the loop rule sees
it as well.

### A form a list answers is a plain member

`names.map(shout)` answers a list of whatever `shout` returns, and no function of the library can name that type. So for each list and each such type, `list_forms.spite`
writes an ordinary function, as Spite text, in which the type is called `Answer`:

- `map` and `map_with_index`, on a list or a range of numbers, and `sum_by`;
- the forms that name a class of a union, such as `filter_files()`.

The text is parsed and built like a function that the program wrote, though it is never put into a file. Each use asks for the function again, because an attempt that was taken back also took it off the list of what is still to be built. No later stage knows these functions by name. A pass that makes one
faster knows it by the shape of its loop, so the same loop written by hand is just as fast.

### A cast to JSON or bytes is an ordinary function

When a value meets a `Json` and its class declares no cast constructor for it, the builder writes one: an ordinary function on `Json`, one for each type that a program really
converts, with one line or two for each public attribute. For a class with a `name` and a `score` it is:

```gdscript
func Json(from: Player): Json {
    var members = Dictionary<String, Json>()
    var name_json = json_holding(from.attributes["name"].value)
    members["name"] = name_json
    var score_json: Json = from.attributes["score"].value
    members["score"] = score_json
    var made = Json()
    made.value = members
    return made
}
```

`building/json_writing.spite` writes these lines, and `building/made_conversions.spite` parses them and marks them as [code the compiler
writes](architecture.md#code-the-compiler-writes-is-marked). The line for `score` is a cast like any other, so a class inside a class, a class with a cast constructor of its own,
a union, and a class that holds itself all go through the cast constructor of their type. The function is known before its lines are written, which is what lets a class hold itself.
What may hold a decimal without a JSON form (`Infinity`) answers `Json?`, and each line that may be refused is followed by a `fallback`.

Such a function is made only when something needs it, so whether it's there depends on the rest of the program. It has a source of its own (`Written.Members.made_source`,
`FunctionModel.is_made_when_needed`), and what describes a class leaves it out: `.functions`, the class's fingerprints, `--final-classes`, the optimisation report, and the
comparison of a saved file with the running one.

Whether a type has a form at all is asked once, from the type that the program converts, before anything is written. The classes that were walked are kept in the `Context`,
so the cast constructors of the classes inside don't walk them again.

Reading a `Json` is the same the other way round, a function on the class that is read. `building/json_reading.spite` writes it:

```gdscript
func Player(from: Json): Player? {
    var spite_members = from._members_or_null()
    fallback spite_members.class != Null
    var spite_names = spite_members.keys
    var spite_values = spite_members.values
    var spite_made = Player()
    var score_spite_json = from._member_named(spite_names, spite_values, "score")
    if score_spite_json.class != Null {
        var score_spite_read = score_spite_json.read_Integer(score_spite_json)
        fallback score_spite_read.class != Null
        spite_made.score = score_spite_read
    }
    return spite_made
}
```

The assignment is an ordinary one, so the class's setter runs. `read_Integer` is one more function that the compiler makes, one for each type: its body is
`return from`, and its answer says which type the cast goes to, so no type has to be spelled out in a file that might know it under another name. The names begin with
`spite_` or end with `_spite_...`, so they never meet a name of the class. The text of JSON is read by `Json.Parsing` and written by `Json`.

Bytes are written and read by functions on `Buffer`, one for each type that is met (`building/bytes_writing.spite`, `building/bytes_reading.spite`):

```gdscript
func append_form_of_Player(from: Player) {
    _append_text(from.attributes["name"].value)
    append_integer_little_endian(from.attributes["score"].value)
}

func read_Player(): Player? {
    var place = 0
    var made_read = make_Player()
    var made_end = fill_Player(made_read, place, 1)
    fallback made_end.class != Null
    place = made_end
    fallback place == filled_bytes
    return made_read
}

func fill_Player(made: Player, at: Integer, depth: Integer): Integer? {
    fallback depth <= 1000
    var place = at
    var name_start = _end_of_count_at(place)
    fallback name_start.class != Null
    var name_count = _read_count_between(place, name_start)
    fallback name_count.class != Null
    var name_read = read_string_at(name_start, name_count)
    fallback name_read.class != Null
    place = name_start + name_count
    made.name = name_read
    var score_read = read_integer_little_endian_at(place)
    fallback score_read.class != Null
    place = place + 4
    made.score = score_read
    return place
}
```

- `Buffer(from: Player)` makes one buffer and every function appends to it. `Player(from: Buffer)` is `return from.read_Player()`, which answers only if exactly all bytes were used.
- `fill_Player` takes the new object and where its bytes begin, and answers the place after them, or `null` where they're broken. Numbers, texts and enums are read where they
  stand. An object inside gets a `fill` of its own type, so the place and the depth are plain numbers and nothing is made beside the value.
- Each value is checked against the end of the bytes once, where it is read, and what is broken ends the reading with `null`. A count can't be larger than the bytes that
  are left, and nothing is nested deeper than 1000.
- The body of `make_Player` is `return $answer()`: a new value of the type that the function answers. Only a function that the compiler writes may say `$answer`.

## The defaults a function runs first

A class's attribute defaults are one block of statements, and the function that runs them keeps that block as
`HighFunction.defaults`. For `_attribute_defaults` it is the whole body; every other function has none. A stage that treats
the defaults apart from the rest asks the function, never its name:

- `runs_only_its_defaults`: the whole body is the defaults.
- `is_its_defaults(statement)`: this statement is the block.
- `rest_after_the_defaults()`: the statements that run after it.
- `HighProgram.defaults_blocks_of(class_key)`: every such block of a class, for a pass that changes what the defaults write.

A pass that gives a function a new body keeps the block with `take_a_new_body`, and a copy of the defaults (the ones a
constructor leaves out, the fills of a reload) is marked as well. The lowering sets `lowers_the_defaults` while it lowers
the block.

## What the later stages record on it

The representation is data. What a proof or pass finds out is kept beside it, in the same folder, for the
[lowering](low_representation.md) to read: the layout of each class (`layout/`), what each call may assign
(`assignments.spite`), which functions wait (`waits.spite`), which parameters a function keeps (`ownership/`).

## Where to look

| What | In `compiler/compiler/high_intermediary_representation/` |
|---|---|
| the queue of functions to build | `builder.spite` |
| a statement: the one big `switch` over all kinds | `building/statements.spite` |
| a value: the other one | `building/values.spite` |
| one concern each: calls, operators, conversions, templates, reflection | `building/` |
| the copy of a function for the types it is called with | `building/typed_copies.spite` |
| the typed desugar | `desugaring/` |
| the representation | `statements/`, `values/`, `high_function.spite`, `high_program.spite` |

---

Next: [proofs](proofs.md), what the compiler knows about a program before it is allowed to run.
