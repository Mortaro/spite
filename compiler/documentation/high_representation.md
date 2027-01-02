# The high representation

The syntax tree says what was written. The high representation says what it means: every value has a type and every call
names the one function it reaches. The [proofs](proofs.md) and most [optimisations](optimizations.md) read it, because "may
this be null?" has no answer in the tree.

`spite --release --inspect=high-ir` writes it to `.spite/build/<name>.high_ir.txt`. This is `sum_price()`, which the compiler wrote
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
  plain call [as that call](#a-cast-is-its-plain-call). Where the value came from decides only how it is counted,
  never what is passed.

### A function is built the same whatever was built before it

The names the builder makes up (a temporary, the class of a literal) are numbered per function, and each function keeps the
list of its own crash sites. So building a function gives the same result whichever functions were built before it. Building
it twice does as well: each build of a function counts its literals from the start again, and takes the class the first build
made for one, since the class's name says which attributes it has (`Values.kept_object_class`). Where
the builder changes a condition before it builds it (`crash found.statement` tests `found` first), it marks the changed tree,
and a second build starts from the written one. The [`body_reads` check](#checking-the-records) builds every body a second time,
so it finds a count that goes on.

### A setter reads its slot before it is filled

A setter that runs pieces compares the attribute with the new value ([markup.md](markup.md)). A constructor may give an attribute without a default through
that setter, and then the slot is still empty: zero for a number, no object for the rest. A text and a function value are compared through what they hold, so
`Renewals.slot_of` reads those two as a `T?`, and an empty slot is a change. The read is marked `only_compares`, so the
proof of where a tag stands doesn't take it for a use of a tag's `children`.

### A made-up local answers for no written name

`Scope.declare` gives a made-up local a free internal name and keeps its type, and nothing more, so a program's own `made_1`
is always the program's. The builder reads the local by the internal name it got back. Two kinds also get a name to be
looked up by, with `Scope.give_the_name`:

- what the program wrote itself (`Scope.declare_written`),
- a local the builder reads through an expression it makes, such as the answer a crash report holds (`reported 1`).

A name of the second kind has a space in it, and so have the parameters the builder adds to a function's copy
(`walked object`, `wrapped owner`), since no program can write such a name.

### A name the compiler makes lives as long as its statement

A statement that has to work something out first keeps it under a name the program never wrote (`assigned_1`, `made_3`,
`given_function`; `Scope.declare` notes them, and `HighFunction.hidden_names` hands them on). Such a name counts what it
holds, so after `room.lamp = Lamp("a")` the lamp was held by the room and by the name, until the block ended: `room.lamp =
null` freed nothing, and `dispose_foreign_resources()` ran at the end of the function (mortaro/spite#1537).

`high_optimization_passes/hidden_holds` closes that life before any proof looks at the function, in every kind of build. It
puts everything from the name's declaration to the last statement of its block that mentions it into a block of its own, so
the name goes right after that statement, as any local goes at the end of its block. No proof has to know about it.

- **What the statement made to keep** outlives that block, and is declared in front of it: a name read later, and every name
  the program wrote whose end a `dispose_foreign_resources()` shows, read later or not. **A name of the program ends where it always did**, and
  names keep the order they go in.
- **`var lamps = [bought()]`** needs no second name. The list is made under the written one, which saves a count too.
- **Only where the end shows.** When [no `dispose_foreign_resources()` can show the end](proofs.md#an-object-whose-end-no-dispose_foreign_resources-can-show), the
  statements stay side by side, where the passes that follow look for them. A list the compiler filled with nothing but
  numbers and texts, such as the one `console.print` is handed, stays as well. A build that swaps code asks more: a class of
  the program may gain a `dispose_foreign_resources()` while it runs, so there every object of one counts as shown.
- **A name over an earlier one** (`var lamp = ...` where a `lamp` stands already): the earlier one goes right after the block, when the new
  one has its value.
- **What stays as it was**: a name whose statement is the last of its block, and one that a later statement still reads.

The builder logs the end of such a statement as [a let-go](proofs.md#an-assignment-lets-go-of-what-it-overwrites), since a
`dispose_foreign_resources()` may run there now.

**Checked by**: tests/memory/what_a_statement_made_goes_with_it, the same in a development build
(tests/memory/what_a_statement_made_goes_with_it_in_a_development_build), tests/memory/what_is_still_read_outlives_its_statement,
tests/memory/a_name_over_an_earlier_one_lets_its_statement_go and its twin for a development build.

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
the printed high representation and the record of each body with its first build, then puts the build back. A body
counts as the same when the new build equals it as its build left it, through a digest kept at the end of each build, or
as it stands now. A study over the whole program may change a body after it was built (the
[frame starts](optimizations.md#a-started-call-outside-a-frame-loop-waits-in-place) mark a loop and move a call, a proof
marks a call worked out while compiling), and a kept body would be given to those studies again. An answer that grows
while the program builds may be filled into a body later (the classes `class of value` can be), and a new build reads it
full. A body of a file that a fix changed during the build is left out, since the check can only build it again from
the changed tree. A build of the same text makes the same fix at the same point, so the first build is the one it
would make again. Three
outcomes:

- **same**: the body did not change.
- **changed with its record**: the body changed and so did its record, so a kept body would have been built again.
- **missed**: the body changed while its record stayed the same. The check writes `a record missed what it read:
  Owner.name` and the first line where the body as it stands now differs from the new one, as `it says:` and
  `it would say:`, since a kept body would have stayed stale (D4530).

It ends with `body reads: N same, N changed with their record, N missed`. The spec
`a_body_record_names_what_it_missed` runs it with `drop_a_read` and expects one missed body. A run over the compiler's
own source is the measurement of D4891 made again with every record.

## The first caller of a copy is replayed

[A copy of a function](../../documentation/functions_and_operators.md#a-function-taking-a-union-or-a-type-is-copied-per-argument-type) belongs to every call that hands it the same types, but
an error in it names one: "in its copy for (Integer) that the call at line 2 in Panel.get_shown makes". That is the first call the build met. After a save it may be the wrong one: its line
has moved, or the function that made the call is gone.

So in a build that swaps code the function that asked first isn't all that is kept. Every body keeps its **call list** (`Building.CallList`): which functions it needed and which copies it
asked for, in order, each copy with its line. What is asked between two bodies, such as the defaults of a class, has a list of its own. A save throws away only the
lists of the bodies it builds again ([what a replaced function recorded goes with it](hot_reload.md#what-a-replaced-function-recorded-goes-with-it)).

When an error names a copy, the lists are followed from the start of the program, each function once, in the order a whole build reaches them (`Building.FirstCallers.replay`). The first list that
asks for the copy names the caller, as a whole build would. Nothing is replayed for a save without such an error, and a release build keeps no lists.

### Checking the first callers

The `first_callers` check keeps the lists in any build. Once the build settles it replays the first caller of every copy, compares it with the one the build met, and ends with
`first callers: N compared, N replayed as another`.

## The typed desugar

Most short forms become plain Spite while a file is read ([tags](reading.md#what-desugaring-a-tag-keeps-in-mind)). Some
of them can't, because their plain form depends on types that are only known here. The builder asks
[`desugaring/typed/`](desugaring.md#the-typed-half) for the plain form when it meets one, and builds that instead.

The plain form is made of the shapes of the syntax tree, but it is never put into the file's tree. So a fix or a formatter
can't write it into your file, and two copies of a generic function each get their own. Each node carries `is_desugared`, so
a rule about what the program wrote does not judge it, and errors speak about the written form.

Nothing of it is cached. It is made again for each copy on every build, so what it reads from the build's settings (the
`--trace-fallbacks` flag a fallback hands `failed`) is always this build's.

### A fallback is an if that notes and returns

```gdscript piece
fallback count > 0
```

in a function that answers a `T?` is built as

```gdscript inside
if not count > 0 {
    Spite.Asserts().failed("...", false)
    return null
}
```

`failed` notes where the program gave up, which a later crash report shows. The library's own fallbacks note nothing, and
neither does one in a function that answers nothing, except with `--trace-fallbacks` (D5640): such a function handed on no
value that could explain a crash, and its guard is then as cheap as an `if` (a loop around it keeps its vector form). What
is returned is `null` for a `T?`, the zero of a number, `false`, an empty text, and an object made with no arguments for a
class that can be made so. Any other answer type has no plain default, and a rule refuses the `fallback`. Once the whole program is
built, two proofs take out the notes that can't say where a value went missing
([proofs](proofs.md#a-crash-report-lists-the-fallbacks-that-help)).

The builder builds the condition itself before it asks for the failure branch. Whether the failure is noted, and so which
number its site gets, depends on whether the build decided the condition: a part a build setting decides false, or one
decided false in a walk's copy, notes nothing. The checks that speak about the written `fallback`, such as one that always
holds or a `not` that goes into a comparison of whole numbers, need the condition's types, so they are told there too.
From the high representation on, the guard is an `if` like any other, and a pass that cares about a failure knows it by
the call to `Spite.Asserts.failed`.

### A fallback of several parts is an if per part

```gdscript piece
fallback index >= 0 and index < names.count
```

in a function that answers nothing is built as

```gdscript inside
if not index >= 0 {
    Spite.Asserts().failed("...", false)
    return
}
if not index < names.count {
    Spite.Asserts().failed("...", false)
    return
}
```

so a site, and a trace line, names the part that failed. A fallback in the library stays one `if`.

### A variadic call hands a list

`shout("a", "b")`, where `shout` takes `...words: List<String>`, is `shout(["a", "b"])`. From there on `words` is an ordinary
`List`. The number of arguments is judged on the written call before that.

### A cast is its plain call

A value that the place it goes to casts is handed as the conversion call it means, written into the copy being built:

| Written | The parameter takes | Plain form |
| --- | --- | --- |
| `show(index)` | `String`, `index` an `Integer` | `show(Spite.String(index))` |
| `take_long(index)` | `Long` or `Long?`, `index` an `Integer` | `take_long(Spite.Long(index))` |
| `take_number(shade)` | `Integer`, `shade` a `Shade` | `take_number(Spite.Integer(shade))` |
| `paint(2)`, `paint(text)` | `Shade` of the class `Game`, `text` a `String` | `paint(Game.Shade(2))`, `paint(Game.Shade(text))` |
| `paint(text)` | `Color`, which declares `Color(from: String)` | `paint(Game.Color(text))` |
| `var label: String = index` | | `var label: String = Spite.String(index)` |
| `label = index`, `return index` | `label` and the answer a `String` | `label = Spite.String(index)`, `return Spite.String(index)` |
| `[index, "b"]`, `{"a": index}` | items that are `String` | `[Spite.String(index), "b"]`, `{"a": Spite.String(index)}` |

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

These casts have no plain call the stage can write, so the builder's fitting adds them:

- **A number for another number in a `var` or an assignment.** `short = whole` may cut the value there, or answers `null` in a
  `Short?`, and `Short(whole)` refuses it.
- **A value handed to a `type` or a union.** A `type` and a union make no object, so `Printable(x)` is no call; the value
  is handed in as it is.
- **A null answer.** `T` where `T?` is wanted, and `T?` where a proof says it is there, change no value, so there is no call
  to write.
- **An enum's text.** `String(shade)` names no conversion of `String`: the text comes from the enum's owner, so the call
  would be read as making a `String` from nothing it takes.
- **A value that may be null.** A `T?` handed to a number or a class needs its presence proven first, and
  that is no conversion of the class it meets.
- **A parameter a copy is made for.** For a parameter of a union or a type parameter, the type it casts to is the copy's,
  known only once the call has chosen the copy.
- **A conversion through a `type` parameter.** `Color(from: Printable)` is chosen among the conversions that take an open
  type, which can refuse two that both take it and makes a typed copy of the one it picks; asking it twice would tell that
  refusal twice.
- **A conversion of a generic class, or into or out of `Json` or `Buffer`.** The first needs its class's type arguments
  written, and the builder writes the second itself when the class declares none, so no call by name reaches it.

A conversion the builder still makes this way is noted beside the written argument like a plain form, so the loop rule sees
it as well.

A plain call to `Spite.String` is built as [a hole's text](#a-text-template-is-its-joins) is.

### A text template is its joins

`"a {x} b"` is `"a ".sum(String(x)).sum(" b")`: each written piece is a text of its own, joined to what comes before it
by `String.sum`. The holes are built first, as written, and the type of each decides its piece. A `String` is joined as it
is. Any other value is `String(x)`, which the builder builds as the hole's text: the `String(from:)` of its class, an
enum's name, and for a `T?` or a value shown through `Printable` the conversion of the class it holds when the program
runs, so a null shows `null` through `String(from: Null)`. A template that opens with a hole starts from an empty text,
`"".sum(String(x))`, and so does a lone hole, `"{x}"`, which makes a text of its own. `desugaring/typed/text_templates.spite`
writes the plain form, and the text between tags of markup is a template too and goes the same way.

The plain form has no line of its own, so it is built on the line of the code around it. Each written hole stands for the
value already built from it (`Context.stand_for`), so a mistake in a hole is told about the code as written and nothing in
it is built twice. The passes and the lowering see the same calls as for sums written by hand, and [read a join from their
shape](architecture.md#a-join-is-read-from-its-shape).

### A form a list answers is a plain member

`names.map(shout)` answers a list of whatever `shout` returns, and no function of the library can name that type. So for each list and each such type, `list_forms.spite`
writes an ordinary function, as Spite text, in which the type is called `Answer`:

- `map` and `map_with_index`, on a list or a range of numbers, and `sum_by`;
- the forms that name a class of a union, such as `filter_file()`.

The text is parsed and built like a function that the program wrote, though it is never put into a file. Each use asks for the function again, because an attempt that was taken back also took it off the list of what is still to be built. No later stage knows these functions by name. A pass that makes one
faster knows it by the shape of its loop, so the same loop written by hand is just as fast.

A `type` may ask for one of these functions. Then the type's member says which function is passed, and so which form is written:
`passed_forms.spite` makes it and puts a small function that calls it on the list, under the type's own name for the member. A function
value of `sum_by` gets one the same way.

### A cast to JSON or bytes is an ordinary function

When a value meets a `Json` and its class declares no cast constructor for it, the builder asks `desugaring/typed/` for one: an ordinary function on `Json`, one for each type
that a program really converts, with one line or two for each public attribute. It is Spite text, signature and all, and the type it converts is called `Converted`
in it, as a list form calls its type `Answer`. For a class with a `name` and a `score` it is:

```gdscript inside
func Json(from: Converted): Json {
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

`desugaring/typed/json_writing/writer.spite` writes these lines. `desugaring/written_conversions.spite` parses the signature, reads it with `Reading.read_as_a_typed_form`, which
binds `Converted` to the converted type, and gives the function its body once the lines are written. So the function is known before its lines are, which is what lets
a class hold itself, and from then on it is built like a function that the program wrote. A hand-written cast constructor of the same name is found first and replaces it
(`DefaultConversions.declared_conversion_of`). The line for `score` is a cast like any other, so a class inside a class, a class with a cast constructor of its own, a union,
and a class that holds itself all go through the cast constructor of their type. What may hold a decimal without a JSON form (`Infinity`) answers `Json?`, a `Float` or a
`Double` is written after `fallback from.is_finite`, and each line that may be refused is followed by a `fallback`.

Such a function is marked as [code the compiler writes](architecture.md#code-the-compiler-writes-is-marked), with a source of its own: what that mark
means is [below](#what-the-mark-of-a-made-conversion-means).

Whether a type has a form at all is asked once, from the type that the program converts, before anything is written. The classes that were walked are kept in the `Context`,
so the cast constructors of the classes inside don't walk them again.

Reading a `Json` is the same the other way round, a function on the class that is read. `desugaring/typed/json_reading/writer.spite` writes it:

```gdscript inside
func Player(from: Spite.Json): Converted? {
    var spite_members = from._members_or_null()
    fallback spite_members.class != Null
    var spite_names = spite_members.keys()
    var spite_values = spite_members.values()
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

The assignment is an ordinary one, so the class's setter runs. `read_Integer` is one more function that the compiler writes, one for each type:
`func read_Integer(from: Json): Converted?`, whose body is `return from`, so the cast goes to the type that `Converted` is bound to, and no type has to be spelled out in
a file that might know it under another name. The function on the class names the library's `Spite.Json`, which no class of the program hides. The names begin with
`spite_` or end with `_spite_...`, so they never meet a name of the class. The text of JSON is read by `Json.Parsing` and written by `Json`.

Bytes are written and read by functions on `Buffer`, one for each type that is met (`desugaring/typed/bytes_writing/`, `desugaring/typed/bytes_reading/`):

```gdscript inside
func append_form_of_Player(from: Converted) {
    _append_text(from.attributes["name"].value)
    append_integer_little_endian(from.attributes["score"].value)
}

func read_Player(): Converted? {
    var place = 0
    var made_read = make_Player()
    var made_end = fill_Player(made_read, place, 1)
    fallback made_end.class != Null
    place = made_end
    fallback place == filled_bytes
    return made_read
}

func fill_Player(made: Converted, at: Integer, depth: Integer): Integer? {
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
  `String(from: Buffer)` is `return from.read_as_string()`.
- `fill_Player` takes the new object and where its bytes begin, and answers the place after them, or `null` where they're broken. Numbers, texts and enums are read where they
  stand. An object inside gets a `fill` of its own type, so the place and the depth are plain numbers and nothing is made beside the value.
- Each value is checked against the end of the bytes once, where it is read, and what is broken ends the reading with `null`. A count can't be larger than the bytes that
  are left, and nothing is nested deeper than 1000.
- The body of `make_Player` is `return $answer()`: a new value of the type that the function answers. Only a function that the compiler writes may say `$answer`.
- A class with a `Buffer(from:)` or an `X(from: Buffer)` [of its own](../../documentation/json.md#a-class-that-writes-its-own-bytes) is counted where it is held
  (`ByteForms.has_bytes_of_its_own`). `append_own_Plank(from: Converted)` is `var own_bytes: Buffer = from` and `_append_bytes(own_bytes)`, so the cast finds the
  class's own conversion, or the compiler's where it has none. Reading takes the count, then either gives exactly those bytes to the class's own conversion through
  `read_own_Plank(from: Buffer): Converted?`, whose body is `return from`, or, where the class has no reader of its own, fills it in place with `fill_Plank` and
  checks that it ended where the count says. So the depth still counts, and nothing is copied. The conversion on its own isn't counted: `Buffer(from: Plank)` is
  the class's own.

#### What the mark of a made conversion means

A made conversion and each function it calls have the source `Written.Members.made_source`, which `FunctionModel.is_made_when_needed` asks. It means two things,
and no more:

- **It may read the private members** of `Json` and `Buffer` (`_members_or_null`, `_append_flag`, `_append_bytes`), as the members a class is given do. The
  privacy rule (`validators/high_intermediary_representation/private_name/`) allows that to every source that begins with `compiler`.
- **It isn't listed as the program's own.** It is made only when something converts, so whether it's there depends on which conversions a program happens to use,
  and what a program lists must not. Reflection's `.functions` (`building/declarations.spite`), the fingerprints (`building/fingerprints.spite`), `--inspect=classes`
  (`printers/instantiated_class/`) and the compile server's comparison of a saved file with the running one
  (`command_line/compile_server/class_skeletons.spite`, `tree_pairs.spite`) leave it out.

No optimisation or later pass asks for it. `tests/other_languages/.programs/compiler_reads_the_made_mark_for_two_things_only` lists the places that name the mark, and
fails at any other. Like a getter or a made `equals`, a made conversion is also one of the members the compiler writes (`Written.Members.is_a_written_member`),
so it isn't `FunctionModel.is_the_authors_own`: that is what tells a conversion of the class's own from a made one, whoever asks.

#### What stays built by hand

Two pieces can't be said in plain Spite:

- **`Json(from: X)` for a union**, which `building/default_conversions.spite` builds as high representation. Its body tests which member the value is and converts it as that member, which in Spite is `if from.class == Dog { return Json(from) }`
  for each member. The function belongs to `Json`, a file of the library, and a file of the library never reaches the classes of the program that loads it, so it can't
  name `Dog`; a typed form binds one name, the union itself. The builder writes the test as a `Class.Membership` and the narrowing as a `Conversion`, `unbox` for a
  member held in a box: that part alone a `.class ==` test would do by itself. Where the union may hold a decimal the answer is `Json?` and each member's answer is
  returned as it is, so a refused member refuses the whole; otherwise a member's `Json?` is taken as there (`proven`).
- **`$answer()` in `make_X`**, a word that only the compiler's own text may say. It makes the default object of the answer's type, also of a `type` of attributes,
  which has no constructor that a program can call.

What a written function says is chosen while writing it, from the types: which attributes are carried and how each one is written, whether the answer may be refused
(`HeldDecimals`), and whether a class is read through its own conversion. Choosing among the conversions a class declares, and copying one that takes a `type`, is
not a conversion at all: it stays in `DefaultConversions`.

## The defaults a function runs first

A class's attribute defaults are one block of statements, and the function that runs them keeps that block as
`HighFunction.defaults`. For `_attribute_defaults` it is the whole body. A constructor starts with its own copy of the block,
built before its parameters, so a making through a constructor runs no other defaults; every other function has none.
A stage that treats the defaults apart from the rest asks the function, never its name:

- `runs_only_its_defaults`: the whole body is the defaults.
- `is_its_defaults(statement)`: this statement is the block.
- `rest_after_the_defaults()`: the statements that run after it.
- `HighProgram.defaults_blocks_of(class_key)`: every such block of a class, for a pass that changes what the defaults write.

A pass that gives a function a new body keeps the block with `take_a_new_body`; one that builds the body again
statement by statement points `defaults` at its new copy of the block (`PassedConstants.decided_body_of`), since a
write of the defaults found outside the block counts as a write after the making. A copy of the defaults (the ones a
making leaves out, the fills of a reload) is marked as well. The defaults a constructor replaces are taken out of its
own block, and `HighFunction.defaults_left_out` names them. The lowering sets `lowers_the_defaults` while it lowers
the block.

### A default is a write to its storage

`var label = "a {size}"` is built as the line a constructor would write:

```gdscript inside
attributes["label"].value = "a {size}"
```

It writes the storage, so no setter runs and no wrapper of one. `desugaring/typed/attribute_defaults.spite` writes the line, and the builder builds it
like any other assignment. Only these stay as they were, because no line says them:

- **An attribute without a default** starts empty, also one whose type has no `null`.
- **The place of an object in a tree of tags** is filled by a call the compiler makes.
- **An attribute of `Build` that was given on the command line** takes that value instead of the written one.

A default is a little stricter than the same line in a constructor: a number that may be null isn't turned into 0.

## What the later stages record on it

The representation is data. What a proof or pass finds out is kept beside it, in the same folder, for the
[lowering](low_representation.md) to read: the layout of each class (`layout/`), what each call may assign
(`assignments.spite`), which functions wait (`waits.spite`), which parameters a function keeps (`ownership/`).

## One visitor walks a body

A proof or a pass that asks about every statement and value of a body lets `visitor.spite` walk it, and writes only
what it does at the nodes it cares about (D5813). The visitor has two ways in, with one walk behind them:

- `read(statement, rule)` shows the rule each statement, then each value in it, and puts nothing back. The rule is
  a `Visitor.Reading`: `shown_a_statement` and `shown_a_value` answer nothing, so a rule handed to `read` can't change
  the tree. `read_the_value` does the same for one value.
- `rewrite(statement, rule)` hands each value to the rule's `rewritten` and puts back what it answers. The rule is a
  `Visitor.Rule`. `rewritten` does the same for one value and answers what to put there.

Both ways take the one walk of `visitor/walk.spite`, `Walk<$side>`, which the compiler copies for each side. It never
writes a node itself: it hands each part it walked to its side to put back. `Showing`, the side of `read`, puts
nothing, so the copy that reads holds no write, and the compiler's own proofs see that a call which only reads
changes nothing. `Putting`, the side of `rewrite`, writes the part back.

A statement is shown when the walk reaches it, before what is in it: its values left to right, then its blocks. A
value is shown before its parts, and a rewrite walks the parts of what the rule answered. The links of an
`else if` chain are shown as statements, and the walk takes them and the operands of an operator chain in a loop
([an else-if chain](architecture.md#an-else-if-chain-is-walked-in-a-loop),
[an operator chain](architecture.md#an-operator-chain-is-walked-in-a-loop)). The `decided_condition` of an `if` is
walked after its condition. `line` is the line of the last statement reached.

The walk is the only `switch` over the kinds of statement and value it needs, so a kind added to the high
representation doesn't compile until the visitor walks it, and no rule misses it without a word. A rule names only the
kinds it asks about, with `value.class == ...`. A proof only reads: `tests/testing/proofs_only_read` refuses one that
rewrites. Walks that follow the flow, such as what holds after an `if`, keep their own walk, since their order is
their meaning. `HighOptimizationPasses.Rewriting` is the way the passes take into `rewrite`, until they call it
themselves.

## Where to look

| What | In `compiler/compiler/high_intermediary_representation/` |
|---|---|
| the queue of functions to build | `builder.spite` |
| a statement: the one big `switch` over all kinds | `building/statements.spite` |
| a value: the other one | `building/values.spite` |
| one concern each: calls, operators, conversions, templates, reflection | `building/` |
| the copy of a function for the types it is called with | `building/typed_copies.spite` |
| the representation | `statements/`, `values/`, `high_function.spite`, `high_program.spite` |
| the walk through a body that proofs and passes share | `visitor/` |

---

Next: [proofs](proofs.md), what the compiler knows about a program before it is allowed to run.
