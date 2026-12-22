# JSON and binary

`Json` and `Buffer` are values, and a value of any class converts to them and back
([classes_and_files.md](classes_and_files.md#constructors-conversions-and-presets)): `var json: Json = order` and
`var read: Order? = json`, `var bytes: Buffer = order` and `var read: Order? = bytes`. There are no serializer
classes to make. The compiler writes the conversions a class does not write itself, from its public attributes, and
only for the classes a program converts, so a program that never converts carries none of it. A class with special
needs writes its own, in a reopen of `Json` or `Buffer`.

Which one to use: **binary between Spite programs, JSON for everything else.** JSON is a web convention that pays in
size and speed so that a person can read it, and nobody reads the messages two programs send each other. Its cost is
that every message describes itself, and that is only needed when the reader is unknown. Here it is not. Two Spite programs compile from
the same source, so both ends already know every type and nothing has to describe itself; the bytes are about a
quarter the size of the JSON and much faster to write and read ([measured below](#how-fast-and-how-small)). JSON is
for talking to systems that are not Spite.

## A Json value

`Json` is one class with one attribute, `value`, typed by a union of what JSON holds: `Double` (a JSON number, as
RFC 8259 says numbers interoperate), `String`, `Boolean`, `List<Json>` and `Dictionary<String, Json>`. A JSON `null`
is a `Json` whose `value` is `null`. There are no kinds of `Json` to tell apart: a `switch` over `json.value`, or
`json.value.class == String`, says what it holds ([values_and_types.md](values_and_types.md#unions)). `Json()` takes
nothing and holds `null`; writing `value` makes it hold something, `json.value = "Ada"`. A whole number, a `Boolean`,
a list or a dictionary converts to one, `var json: Json = 3`, empty literals included (`var items: Json = []`
holds an empty `List<Json>`, `var object: Json = {}` an empty `Dictionary<String, Json>`), and a decimal to a `Json?`
([below](#infinity-and-not-a-number)), but a `String` does not: a text cast to `Json` is read as JSON text
([below](#json-text)), so a text alone is held by writing `value`, and in a literal as it is
([below](#a-literal-in-a-json-place-is-that-json)).

```gdscript title=json_kinds/json_kinds.spite entry
var console = Console()

func JsonKinds() {
    var held = List<Json>()
    var number = Json()
    number.value = 2.5
    held.append(number)
    var name = Json()
    name.value = "Ada"
    held.append(name)
    var flag: Json = true
    held.append(flag)
    var nothing = Json()
    held.append(nothing)
    var index = 0
    while index < held.count {
        var json = held[index]
        describe(json)
        index = index + 1
    }
}

func describe(json: Json) {
    var value = json.value
    switch value {
        Double: console.print("a number", value)
        String: console.print("a text", value)
        Boolean: console.print("a flag", value)
        List<Json>: console.print("a list of", value.count)
        Dictionary<String, Json>: console.print("an object with", value.count)
        Null: console.print("null")
    }
}
```
```output
a number 2.5
a text Ada
a flag true
null
```

### A literal in a Json place is that JSON

Braces and brackets written where a `Json` is wanted are the JSON they show: `{...}` is an object and `[...]` a list,
and each value in them is a `Json` of its own, so a number stays a number, a list a list, `null` a JSON `null`, and a
text, written or held in a `String`, stays that text. A text in a literal is never read as JSON: `{"name": user_name}`
holds the name as typed even when it reads `null`, `12` or `{`, so text from outside cannot change the structure.
A `Float` or `Double` in it is held as `json.value = number` holds it, so infinity or not-a-number is a JSON `null`
in its place and the literal stays a `Json`, never a `Json?`.
A value that may be null, a `String?`, an `Integer?`, an `Order?` or a `Json?`, is a JSON `null` when it is null, as
an attribute that is null is when a class is written into JSON.
Only one whole text meeting a `Json` place is read as JSON text ([below](#json-text)).

```gdscript title=json_literal/json_literal.spite entry
var console = Console()

func JsonLiteral() {
    var user_name = "null"
    var order: Json = {"name": "Tom", "age": 3, "tags": ["a", "b"], "note": null, "user": user_name, "inner": {}}
    console.print(order.text)
}
```
```output
{"name":"Tom","age":3,"tags":["a","b"],"note":null,"user":"null","inner":{}}
```

## JSON text

`json.text` is the JSON text of a value, and `json.pretty_text` the same spread over lines, four spaces deeper for
each level. `Json(from: String)` reads JSON text, `var json: Json? = text`, and answers `null` when the text is
not one whole JSON value: a missing brace, anything after the value (`{} x`), a number too large for a `Double`
(`1e999`), or arrays and objects nested more than 1,000 deep, is `null`, never a guess. It reads what a web
browser's `JSON.parse` reads, spaces around the value and a lone text, number or `null` included, and refuses what it
refuses: a leading zero (`01`), a raw control character inside a text, a trailing comma, a comment, `NaN`, single
quotes and a byte order mark. Of two equal keys the last one is kept. Two things answer `null` where `JSON.parse`
answers something: `1e999`, which it reads as infinity, and a lone surrogate escape (`"\ud800"`), which UTF-8 text
cannot hold. The depth limit keeps text from
outside from running the reader out of stack. Narrow it
like any `T?`: `crash` when bad text is a bug, `fallback` when the program should carry on.

- Text is escaped as JSON needs: `"`, `\`, line feed, carriage return and tab become `\"`, `\\`, `\n`, `\r` and
  `\t`, and every other control character `\u00XX`. Reading turns any `\uXXXX` back into UTF-8, surrogate pairs
  included.
- A number is a `Double`, so it is written in its shortest form: `2.50` reads back as `2.5`, `-3e2` as `-300` and
  `12.0` as `12`. A whole number beyond 2^53 loses its last digits, as it does in every JSON reader that follows the
  RFC; such an id travels as text.
- A dictionary's entries are written in the order they were set.

```gdscript title=json_text/json_text.spite entry
var console = Console()

func JsonText() {
    var json: Json? = "\{\"name\": \"Ada\", \"tags\": [1, 2.50, true, null]}"
    crash json.class == Json
    console.print(json.text)
    console.print(json.pretty_text)
    var broken: Json? = "\{\"name\": \"Ada\""
    if not (broken.class == Json) {
        console.print("unclosed object")
    }
}
```
```output
{"name":"Ada","tags":[1,2.5,true,null]}
{
    "name": "Ada",
    "tags": [
        1,
        2.5,
        true,
        null
    ]
}
unclosed object
```

### Infinity and not-a-number

JSON (RFC 8259) holds neither, and a decimal becomes one through a division by zero or an overflow the program did not
guard. So a `Float` or `Double` converts to a `Json?`, `null` for infinity, minus infinity and not-a-number,
and so does whatever holds one: a list, a dictionary or a class with a decimal attribute converts to a `Json?` that is
`null` as a whole when one of its decimals is not a JSON number. Whole numbers, texts and flags always convert, so a
value that holds no decimal converts to a plain `Json`. A program decides what a refused value means: `crash` when it
is a bug, `fallback` when, as with a value received from outside, the program should carry on. Nothing about it
crashes on its own, so a value from outside cannot stop a server.

Writing `json.value` directly cannot hold such a number either: `Json`'s setter stores `null` in its place, so
`json.text` never meets one. Bytes hold both, so a `Float` or `Double` that was infinity or not-a-number is read back
from a `Buffer` as it was.

## Looking up a field

`json["player"]` and `json[0]` look up a field or an item, and each answers a `Json`, never a `Json?`, so lookups
chain as they do in JavaScript: `json["player"]["name"]`. A missing key, an index out of range, or a lookup on a value
that is not an object or a list answers a `Json` whose `value` is `null`, so a chain never stops part-way and is
narrowed once, at the end. The place is a `Json.Place`, a union of `String` and `Integer`.

```gdscript title=json_lookup/json_lookup.spite entry
var console = Console()

func JsonLookup() {
    var json: Json? = "\{\"player\": \{\"name\": \"Ada\", \"scores\": [3, 5]}}"
    crash json.class == Json
    var name = json["player"]["name"].value
    if name.class == String {
        console.print("name", name)
    }
    var second = json["player"]["scores"][1].value
    console.print("second", second.class == Double)
    var missing = json["player"]["age"]["years"].value
    console.print("missing", missing.class == Null)
}
```
```output
name Ada
second true
missing true
```

## A class converts from a JSON value

`Json` only holds what JSON holds and converts nothing: a value is used by casting it where it goes, and each class's
own conversion from `Json` decides what it takes, answering its `?`. A text that holds a number is a number where one
is wanted, and a number is a text where a text is wanted:

```gdscript title=json_each_class_casts/json_each_class_casts.spite entry
var console = Console()

func JsonEachClassCasts() {
    var json: Json? = "\{\"age\": 3, \"level\": \"12\", \"name\": \"Ada\"}"
    crash json.class == Json
    var shown: String? = json["age"]
    var level: Integer? = json["level"]
    var not_a_number: Integer? = json["name"]
    console.print(shown, level, not_a_number)
}
```
```output
3 12 null
```

- `String` takes a text, and a number written as the number's own text: `3` is `"3"`, `1.5` is `"1.5"`.
- Every number class takes a number, and a text through its own conversion from `String`: `"12"` is `12`,
  `"abc"` and `"1e999"` are `null`. `Integer` and the other whole numbers take only a whole value that fits them, so
  `3.7` into an `Integer` is `null`; a `Float` takes any `Double` it can hold.
- `Boolean` takes only `true` and `false`, never a text, since the text `"false"` is not false.
- A JSON `null`, a missing key, a list or an object is `null` into a `String`, a number or a `Boolean`.
- A `List<T>` or `Dictionary<String, T>` converts each element through `T(from: Json)`, and one element that does
  not convert makes the whole of it `null`. A lookup casts with no `.value`: `var alive: Boolean? =
  json["player"]["alive"]`.

A class of the program that writes its own `Level(from: Json)` decides for itself, and that conversion is the one
used everywhere a `Level` is wanted.

**A class of the program converts from a `Json` holding an object**, through the conversion the compiler writes for
it: the class is made without arguments and each public attribute is filled from the key with its name, as written
(`buy_price`) or in camelCase or PascalCase (`buyPrice`, `BuyPrice`), through the attribute's own conversion from
`Json`. A key the class does not have is skipped and an attribute the object does not mention keeps its default, but
a member that does not convert makes the whole object `null`, as one element does a list; when the object writes an
attribute under more than one of its spellings, the last one written is read. An enum value converts from its name.
A `Json` that holds no object answers `null`.

```gdscript title=json_basics/item.spite
var name = ""
var buy_price = 0
var stock = 1
```
```gdscript title=json_basics/json_basics.spite entry
var console = Console()

func JsonBasics() {
    var json: Json? = "\{\"name\": \"potion\", \"buyPrice\": 30, \"vendor\": \{\"id\": 2}}"
    crash json.class == Json
    var item: Item? = json
    crash item
    console.print(item.name, item.buy_price, item.stock)
    var written: Json = item
    console.print(written.text)
    var price: Integer? = json["buyPrice"]
    var no_price: Integer? = json["name"]
    console.print(price, no_price.class == Null)
}
```
```output
potion 30 1
{"name":"potion","buy_price":30,"stock":1}
30 true
```

### What a reader makes

A class that needs more than its attributes filled writes its own `func Temperature(from: Json): Temperature?`, in
its own file, as any conversion lives in the class it builds; it then reads any `Json` it likes, and the compiler
writes none for it.

```gdscript title=json_value/temperature.spite
var celsius = 0.0

func Temperature(from: Json): Temperature? {
    var made = Temperature()
    var degrees: Float? = from
    if degrees.class == Float {
        made.celsius = degrees
        return made
    }
    var said: String? = from
    fallback said == "boiling"
    made.celsius = 100.0
    return made
}
```
```gdscript title=json_value/reading.spite
var place = ""
var temperature = Temperature()
```
```gdscript title=json_value/json_value.spite entry
var console = Console()

func JsonValue() {
    var measured_json: Json? = "\{\"place\": \"Lisbon\", \"temperature\": 21.5}"
    crash measured_json.class == Json
    var measured: Reading? = measured_json
    crash measured
    console.print(measured.place, measured.temperature.celsius)
    var boiled_json: Json? = "\{\"place\": \"kettle\", \"temperature\": \"boiling\"}"
    crash boiled_json.class == Json
    var boiled: Reading? = boiled_json
    crash boiled
    console.print(boiled.place, boiled.temperature.celsius)
}
```
```output
Lisbon 21.5
kettle 100
```

### A value from outside goes through the setters

JSON and bytes come from outside the program, so a value read from them is written like the program's own assignment: if the class has a
[setter](functions_and_operators.md#settergetter-interception) for the attribute, it runs. A setter that keeps a value in bounds keeps every value in
bounds. The same holds for a class held by an attribute, in a list or in a dictionary:

```gdscript title=json_setters/member.spite
var limit = 100
var age = 0

func set_age(value: Integer) {
    attributes["age"].value = value.clamp(0, limit)
}
```
```gdscript title=json_setters/json_setters.spite entry
var console = Console()

func JsonSetters() {
    var json: Json? = "\{\"age\": 500, \"limit\": 120}"
    crash json
    var member: Member? = json
    crash member
    console.print(member.age)
}
```
```output
120
```

- **The attributes are written in the order they are declared**, whatever the order in the text. `set_age` reads `limit`, which is declared above `age`, so it
  sees the 120 that was read. Were `limit` declared below, `set_age` would see its default, 100, as it would if the program wrote `age` first.
- **An attribute the JSON leaves out** keeps its default, and its setter doesn't run.
- **The first value that doesn't fit ends the read** with `null`. No setter runs for it or for what comes after, but those before it have run.
- **A `crash` in a setter stops the program**, for a value from outside too. Let a setter that reads such values correct them instead.

An attribute without a setter of yours is stored directly.

### A class made with arguments converts through its first conversion

A class whose constructor takes arguments cannot be made empty and filled, so the conversion the compiler writes
reads it through the first conversion the class declares: it reads from the `Json` the value that conversion takes,
then converts it, and a `Json` holding another kind, or a conversion that answers `null`, makes it `null`. The value
can be any the compiler reads from a `Json`: a class with `func Level(from: Integer): Level?` converts from a JSON
number, one with `func Version(from: String): Version?` from a JSON text. A class made without arguments converts
this way too when its first conversion takes a number, a `Boolean`, a text, a list or a dictionary; when it takes a
union, its attributes are filled. A class with
several conversions converts through the first one it declares, so a JSON text where that one takes a number is
`null` even when a later conversion takes text. Only a conversion written in the class counts: the ones the compiler
writes, such as reading the class from bytes, never decide how it reads from a `Json`.

```gdscript title=json_converted/version.spite
var major: Integer
var minor: Integer

func Version(starting_major: Integer, starting_minor: Integer) {
    major = starting_major
    minor = starting_minor
}

func Version(from: String): Version? {
    var parts = from.split(".")
    fallback parts.count == 2
    var major_text = parts[0]
    var minor_text = parts[1]
    var read_major: Integer? = major_text
    var read_minor: Integer? = minor_text
    fallback read_major.class == Integer and read_minor.class == Integer
    return Version(read_major, read_minor)
}
```
```gdscript title=json_converted/release.spite
var name = ""
var version = Version(0, 1)
```
```gdscript title=json_converted/json_converted.spite entry
var console = Console()

func JsonConverted() {
    var release: Release? = null
    var release_json: Json? = "\{\"name\": \"spite\", \"version\": \"2.7\"}"
    if release_json.class == Json {
        release = release_json
    }
    crash release.class == Release
    console.print(release.name, release.version.major, release.version.minor)
}
```
```output
spite 2 7
```

## A class converts to JSON

`Json(from:)` is written by the compiler for any value a program converts: a class becomes an object of its public
attributes that hold no singleton, in the order the class declares them; a list an array; a dictionary an object,
its keys as text; an enum value its name; every number a `Double`; an empty `T?` a `null`; and a union value what the
member it holds becomes. A text inside the value, an attribute, an item, a dictionary's value or a union's member,
is held as text, never read as JSON text: a name `"123"`, `"true"` or `"{}"` comes back as the same text.
What is written is what the attribute's storage holds, past a getter the class writes for it, here and in a
[`Buffer`](#write-and-read-bytes). What is read goes [through the setters](#a-value-from-outside-goes-through-the-setters).
A class with special needs writes `func Json(from: Circle): Json?` in a reopen of `Json`,
the `spite/json/json.spite` beside the program (`Json` is the library's folder `json/`, and a folder's own class is
the file inside it named like it), loaded with `load "../spite"`, and it is used wherever a `Circle` is written:
alone, as an attribute, in a list or in a union.

```gdscript title=json_own/json_own/circle.spite
var radius = 1.5
```
```gdscript title=json_own/json_own/square.spite
var side = 2
```
```gdscript title=json_own/spite/json/json.spite
func Json(from: JsonOwn.Circle): Json? {
    var radius: Json? = from.radius
    fallback radius.class == Json
    var members = Dictionary<String, Json>()
    members["circle"] = radius
    var made = Json()
    made.value = members
    return made
}
```
```gdscript title=json_own/json_own/json_own.spite entry
union Shape {
    Circle
    Square
}

var console = Console()

func JsonOwn() {
    load "../spite"
    var shapes = List<Shape>()
    var circle = Circle()
    shapes.append(circle)
    var square = Square()
    shapes.append(square)
    var written: Json? = shapes
    crash written.class == Json
    console.print(written.text)
}
```
```output
[{"circle":1.5},{"side":2}]
```

### What has no form is told at the attribute

A function value has no form in JSON or in bytes. Neither has a `type` in JSON, nor a union, unless it is written as JSON: nothing would say which class to make. The compiler
looks everywhere the conversion goes (through a `T?`, a list's elements, a dictionary's values and every attribute of every class it reaches), and tells it at the attribute, once for each,
with the line that converts:

```
owner.spite:7: error: 'Owner.pet' is the union Pet, and JSON does not say which member a value is, and a conversion from Json at shop/shop.spite:7 reads it: make it private, '_pet', so it stays out, or convert a class without it
```

An attribute of the library or of a loaded package isn't yours to change, so its error stands at your line that converts, and names the attribute. A class that nothing
converts can hold anything.

The same goes for an attribute typed `Json.Value`: a `Json` is read whole, so type the attribute `Json`. A `Json` attribute of a class that crosses as bytes has no form there:
hold its `text`, a `String`.

**Private attributes are left out** by both formats: an attribute whose name starts with `_` is the class's own
business ([style.md](style.md)), so it is neither written nor read and keeps its default. It is how a class chooses
which of its fields travel. **So are attributes holding a singleton** (`var console = Console()`): a singleton is
state the whole program shares, so writing it out would publish it and reading it would let whoever wrote the input
replace it.

## Write and read bytes

`Buffer(from:)` turns a whole value into bytes and `Order(from: Buffer)` turns them back, both written by the compiler
from the public attributes; the bytes are a `Buffer`, the bytes themselves in one block
([standard_library.md](standard_library.md#bytes-are-a-buffer)). Reading or writing a single number at a position is
the buffer's own (`buffer.read_integer_little_endian_at(position)`, `buffer.append_long_little_endian(value)`, and
the `_big_endian` twins); the conversions are for whole values. A lone number, text, `Boolean` or enum value crosses
the same way, `var bytes: Buffer = 7` and `var back: Integer? = bytes`, wherever a value of that type is wanted; the
example writes a value of a class:

```gdscript title=binary_basics/order.spite
enum Status {
    'open'
    'shipped'
}

var id = 0
var customer = ""
var total = 0.0
var status: Status = 'open'
var items = List<Item>()
var note: String? = null
```
```gdscript title=binary_basics/item.spite
var name = ""
var count = 1
```
```gdscript title=binary_basics/binary_basics.spite entry
var console = Console()

func BinaryBasics() {
    var order = Order()
    order.id = 7
    order.customer = "Ada"
    order.total = 12.5
    order.status = 'shipped'
    var tea = Item()
    tea.name = "tea"
    tea.count = 2
    order.items.append(tea)
    var bytes: Buffer = order
    var size = bytes.filled_bytes
    console.print("bytes:", size)
    var read: Order? = bytes
    crash read
    var first_item = read.items.first
    crash first_item
    console.print(read.customer, read.status, first_item.name, first_item.count)
}
```
```output
bytes: 23
Ada shipped tea 2
```

The same `Order` is 23 bytes here and about 100 as JSON: `id` and `total` (a `Float`) are four bytes each, `status`
one, `"Ada"` a length byte and three, the empty `note` one, and there are no keys, quotes or commas at all.
[The binary format](#the-binary-format) says exactly what each type becomes.

- A value that may be empty is narrowed before it becomes bytes.
- `var read: Order? = bytes` reads one value that fills the bytes exactly. It is `null` when the bytes run out in the
  middle of the value, when they are not an `Order` (a `Boolean` byte that is neither 0 nor 1, an enum number the
  enum does not have, a count larger than the bytes left), when values are nested more than 1,000 deep (a class
  holding a list of itself, say; a `T?` is not a level of its own), and when bytes are left over after it. A count
  is checked against the bytes left before anything is made, so bytes from outside can neither run the reader out
  of stack nor make it reserve what a count claims.

Bytes from a `Tcp.Connection` or a `File` are already a `Buffer`, so they are read the same way:

```gdscript
var received = connection.read_as_buffer()
crash received.class == Buffer
var move: Move? = received
```

### Several values in one buffer

Many values are one value: a list of them, or a class that holds them, which becomes bytes in one conversion and is
read back in one. A network frame's worth of messages is a `List<Message>`, and a header with what follows it is a
class with both, so nothing counts bytes by hand:

```gdscript title=binary_stream/turn.spite
var names = List<String>()
var turn = 0
```
```gdscript title=binary_stream/binary_stream.spite entry
var console = Console()

func BinaryStream() {
    var played = Turn()
    played.names = ["ada", "bo", "cy"]
    played.turn = 12
    var bytes: Buffer = played
    var size = bytes.filled_bytes
    console.print("bytes:", size)
    var read: Turn? = bytes
    crash read
    var joined = read.names.join(" ")
    console.print(joined, read.turn)
}
```
```output
bytes: 15
ada bo cy 12
```

A part of a buffer someone else laid out is taken first with `read_buffer_at(position, count)` and read from that: a
buffer that holds a point and then a name is read with one `read_buffer_at` for each, and reading the whole buffer as a
point fails, since bytes are left over.

## Values that cross between programs

A message or a save holds more than numbers and text: which way a character faces, which buff it wears, what it is
seen through. Each of these becomes bytes like any other value, so a program writes the plain class it means and the
conversion carries it. What to send, when, to whom and how reliably is the program's (a game's network framework,
say); the conversions only turn values into bytes and back.

### An enum crosses as its number

An enum value is written as its number: the one its enum gives it with `=`
([values_and_types.md](values_and_types.md#numbering-an-enums-values)), or its place counting from 0 in an enum
that numbers none. Numbering an enum is how it keeps its meaning on the wire and in saved files: values added
between the others, or written in another order, leave every number as it was.

The number takes 1 byte when every number of the enum is between 0 and 255, 2 bytes when every one is between 0 and
65 535, and otherwise 4, as a signed `Integer`. Reading a number no value of the enum has fails the read.

```gdscript title=enum_crosses_as_its_number/enum_crosses_as_its_number.spite entry
enum Course {
    'north' = 10
    'south' = 20
    'far_west' = 300
}

var console = Console()

func EnumCrossesAsItsNumber() {
    var course: Course = 'far_west'
    var bytes: Buffer = course
    var size = bytes.filled_bytes
    var low = bytes[0]
    var high = bytes[1]
    console.print("bytes:", size, low, high)
    var read: Course? = bytes
    crash read
    console.print(read)
}
```
```output
bytes: 2 44 1
far_west
```

### A class value crosses as its fingerprint

A `Class` (an attribute `buff: Class`, a `List<Class>` of the parts a character wears) is written as its
`.fingerprint`, 8 bytes, which stays the same in every build while the class's name does
([reflection.md](reflection.md#a-fingerprint-names-a-declaration-for-good)). It is read back as the class of the
reading program with that fingerprint, found among `Class.instances`, so a server and a client built from different
parts of one source, or a later release reading an older save, get the same class back. A fingerprint that no class of
the reading program has fails the read; that includes the standard library's classes, which `Class.instances` does not
list, so a `Class` that crosses is one of the program's own.
A `Class` crosses alone the same way: `var bytes: Buffer = Look.Hair`, then `var read: Class? = bytes`.

```gdscript title=class_crosses_as_its_fingerprint/look/hair.spite
var color = "red"
```
```gdscript title=class_crosses_as_its_fingerprint/look/boots.spite
var size = 41
```
```gdscript title=class_crosses_as_its_fingerprint/class_crosses_as_its_fingerprint.spite entry
var console = Console()

func ClassCrossesAsItsFingerprint() {
    var worn: List<Class> = [Look.Hair, Look.Boots]
    var bytes: Buffer = worn
    var size = bytes.filled_bytes
    console.print("bytes:", size)
    var read: List<Class>? = bytes
    crash read.class == List<Class>
    read.each(wear)
}

func wear(part: Class) {
    var made = part()
    console.debug(made)
}
```
```output
bytes: 17
Hair {color: "red"}
Boots {size: 41}
```

### A type crosses as its attributes

A value held through a `type` of attributes ([values_and_types.md](values_and_types.md#inline-types-and-duck-typing))
is written as the attributes the `type` asks for, in the order it writes them, whatever class the value really is.
It is read back as the `type`'s own object, its default object, with those attributes filled, so
`.class` answers the `type`. A `type` that asks for a function is refused where it would become bytes, since a
function value has no binary form, and so is one that asks for `class`, since the object read back answers the `type`
as its class, not the class written. JSON refuses a `type`.

```gdscript title=type_crosses_as_its_attributes/player.spite
var name = "ada"
var weapon = "sword"
var power = 8
```
```gdscript title=type_crosses_as_its_attributes/type_crosses_as_its_attributes.spite entry
type Loadout {
    weapon: String
    power: Integer
}

var console = Console()

func TypeCrossesAsItsAttributes() {
    var hero = Player()
    var loadout: Loadout = hero
    var bytes: Buffer = loadout
    var size = bytes.filled_bytes
    console.print("bytes:", size)
    var read: Loadout? = bytes
    crash read
    console.print(read.class, read.weapon, read.power)
}
```
```output
bytes: 10
Loadout sword 8
```

### A class made with arguments is read through its constructor

`Vector3<Float>`, `Color` and many small classes of a program are made with arguments: `Vector3(1.0, 2.0, 3.0)`.
Bytes are read into such a class, alone or in a list, when its constructor does nothing but store each parameter in a
public attribute of its own, one line each, in the order of the parameters (`x = starting_x`), with numbers, text or
enum values as the parameters and no setter of the class's own on those attributes. The compiler proves that from the
constructor, and the object is then made through its constructor with the values the bytes hold, so it is exactly the
object `Vector3(1.0, 2.0, 3.0)` makes. A constructor that does more (works something out, checks, calls) cannot be
filled from bytes, and the attribute that holds it is refused: `'Order.items' is Item, whose constructor takes arguments, so
the reader cannot make one to fill, and a conversion from Buffer at shop/shop.spite:6 reads it: give Item a constructor
without parameters, or one that only stores each parameter in a public attribute`.

```gdscript title=vectors_in_a_list/vectors_in_a_list.spite entry
var console = Console()

func VectorsInAList() {
    var path = List<Vector3<Float>>()
    var start = Vector3(1.0, 2.0, 3.0)
    path.append(start)
    var end = Vector3(4.0, 5.0, 6.0)
    path.append(end)
    var bytes: Buffer = path
    var size = bytes.filled_bytes
    console.print("bytes:", size)
    var read: List<Vector3<Float>>? = bytes
    crash read.class == List<Vector3<Float>>
    var last = read.last
    crash last
    console.print(last.x, last.y, last.z)
}
```
```output
bytes: 25
4 5 6
```

### An object another object holds crosses as a copy

An attribute holding another object is written as that object's own attributes, and read back as a new object: the
bytes carry what it holds, never which object it was. Two attributes that held one object read back as two objects.
Which object a number names belongs to the world that holds the objects, so naming an object the other end already
has (a piece of a game world by its number in that world, say) is the program's or its framework's: it gives the
object a number of its own and writes the number.

## What each type becomes

| Spite | JSON | Binary |
|---|---|---|
| `String` | text, with `"`, `\`, and control characters escaped | its length in bytes as a count, then its UTF-8 bytes |
| `Tiny`, `Byte` | a number | 1 byte |
| `Short`, `UnsignedShort` | a number | 2 bytes, little-endian |
| `Integer`, `UnsignedInteger`, `Float` | a number | 4 bytes, little-endian (`Float` as its IEEE 754 bits) |
| `Long`, `UnsignedLong`, `Double` | a number | 8 bytes, little-endian (`Double` as its IEEE 754 bits) |
| `Boolean` | `true` or `false` | 1 byte, `1` or `0` |
| an enum | its value's name, as text | its number ([above](#an-enum-crosses-as-its-number)): 1 byte when every number of the enum is 0 to 255, 2 when 0 to 65 535, else 4 |
| `Class` | | its `.fingerprint`, 8 bytes ([above](#a-class-value-crosses-as-its-fingerprint)) |
| a class | an object, one key per attribute, or what its own `Json(from:)` makes | its attributes, one after another in declaration order, with nothing around them |
| `List<T>` | an array | its count as a count, then each element |
| `Dictionary<Key, Value>` | an object, one key per entry, a key that is not text written as its text | its count as a count, then each key as its type is written and its value |
| `T?` | `null`, or what `T` becomes | 1 byte, `0` for empty or `1` followed by what `T` becomes |
| a union | what the member it holds becomes; refused for reading | refused |
| a `type` of attributes | refused | the attributes the `type` asks for, in its order ([above](#a-type-crosses-as-its-attributes)) |
| `Json` | what it holds | refused: hold its `text` |
| `Buffer` | | its byte count as a count, then its bytes |

A **count** is an unsigned LEB128 varint: seven bits per byte, low bits first, the top bit set on every byte but
the last, so a count below 128 is one byte.

## The binary format

The table above is the whole format, and it is stable: it depends only on the class's attributes, their order and
their types, never on the machine, the compiler's version or the build, so bytes written today read back
tomorrow, on another machine, from a program built another way. What changes it is changing the class (adding,
removing, reordering or retyping an attribute, reordering an enum's values that have no numbers, or renumbering one), and then both ends must be built
from the new source, since nothing in the bytes says which class they are or what it held.

- **No header, no keys, no padding.** The bytes are the value and nothing else, so values can follow each other in
  one buffer and a program frames them however its transport needs.
- **Little-endian everywhere.** It is the order of every machine Spite compiles for (x86-64, ARM64 and
  WebAssembly), so a number is one store and one load with no swapping.
- **Reading never trusts a count.** A text length or an element count larger than the bytes left fails the read
  before anything is allocated, so a corrupt or hostile buffer cannot make a reader allocate gigabytes.

### The schema hash

Splitting a byte stream into messages, and checking that both ends were built from the same classes, belong to the
protocol that carries the bytes, not to the bytes: a value's bytes stay bare so that thousands of them can share one
buffer. A protocol that wants a handshake sends its own version or hash of its messages first.

## How fast and how small

A small object (an `Integer` id, a short name, two `Float`s, a `Short`, a `Boolean` and an enum) is about 94 bytes
of JSON and 24 bytes of binary. What testing a binary schema costs against C is in
its benchmark.

JSON's cost is making and parsing text: every number is formatted and parsed, every key written and matched, and
every member is a `Json` of its own. Bytes store each number with one instruction and read it with one; what they
allocate is the buffer and each value read back.

## Write a format of your own

JSON and bytes know your class because they walk over its attributes. You can write such a walk yourself, for a settings file, a table or a debug panel. `Outline` prints one line for each value, however deep it is:

```gdscript title=own_format/point.spite
var x = 3
var y = 4
```
```gdscript title=own_format/chest.spite
var label = "treasure"
var is_open = false
var position = Point()
```
```gdscript title=own_format/outline.spite
generic $value_type

var console = Console()
var prefix = ""

func show(shown: $value_type) {
    show_attributes(shown)
}

func show_attribute(attribute: AttributeDeclaration, shown: $value_type) {
    var name = attribute.name
    var value = shown.attributes[attribute].value
    if attribute.class.satisfies_type(Console.Printable) {
        console.print("{prefix}{name} = {value}")
    } else {
        var inner = Outline<attribute.class>()
        inner.prefix = "{prefix}{name}."
        inner.show(value)
    }
}
```
```gdscript title=own_format/own_format.spite entry
func OwnFormat() {
    var chest = Chest()
    var outline = Outline<Chest>()
    outline.show(chest)
}
```
```output
label = treasure
is_open = false
position.x = 3
position.y = 4
```

- `show_attributes(shown)` calls `show_attribute` once for each attribute, in the order in which you wrote them.
- `attribute.class` is the class of that attribute. It is known while compiling, so only the branch that fits is compiled, and `Outline<attribute.class>` is an `Outline` for exactly that class.
- `shown.attributes[attribute].value` is the attribute's value, with its own type.
- Private attributes are walked as well. To leave them out, begin with `fallback not name.starts_with("_")`.

[metaprogramming.md](metaprogramming.md#walking-a-programs-structure) has all of it.

---

Next: [Time](time.md), dates, durations, clocks and time zones.
