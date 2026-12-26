# JSON and binary

Any value can become JSON or bytes and come back, with nothing to write for it:

```gdscript piece
var json: Json = order
var bytes: Buffer = order
var from_json: Order? = json
var from_bytes: Order? = bytes
```

Each line is a cast, and the compiler writes the [cast constructor](classes_and_files.md#a-cast-constructor) for it from the public attributes of the
class. A class with other needs [writes its own](#a-class-that-writes-its-own).

**Use bytes between Spite programs and JSON for everything else.** Both programs know the types already, so bytes don't have to repeat the name of every
attribute. They are about a quarter of the size and much quicker ([below](#how-fast-and-how-small)). JSON is for people and for programs in other languages.

This page is about what becomes of your classes. The classes themselves are in the library's pages: [`Json`](../standard_library/documentation/json.md), how to
read a text, take something out and write it again, and [`Buffer`](../standard_library/documentation/bytes.md).

## A literal in a Json place is that JSON

Where a `Json` is wanted, `{...}` is an object and `[...]` a list:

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

- **A text in it stays that text**, whatever is in it. `user_name` above is the text `"null"` and not a `null`. So nobody can change your JSON by typing something
  clever. Only a whole text that meets a `Json` place, `var json: Json? = text`, is read as JSON.
- What may be null, such as a `String?` or an `Order?`, is `null` there when it is.
- JSON has no infinity. Such a `Float` or `Double` is `null` in its place.

## A class converts from a JSON value

A `Json` only holds what was written. What it becomes is decided by the type that you put it into, and the answer is a `T?`, since it may not fit:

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

| Into | It takes |
|---|---|
| `String` | a text, or a number as it is written |
| a whole number | a number without a fraction that fits, or a text with one |
| `Float`, `Double` | any number, or a text with one |
| `Boolean` | only `true` and `false`. The text `"false"` isn't one |
| an enum | the name of a value |
| `List<T>`, `Dictionary<String, T>` | a list or an object in which every item fits `T`. If one doesn't, all of it is `null` |
| a class of yours | an object |

Whatever else is there, a missing key too, gives `null`.

**A class of yours** is made without arguments, and then each public attribute takes the value under its name:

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

- `buy_price` is also found as `buyPrice` and `BuyPrice`.
- A key that the class doesn't have is skipped. An attribute that the JSON doesn't have keeps its default.
- If a value doesn't fit its attribute, the whole object is `null`.
- If the attribute's name is there more than once, in whichever form, the last one counts.

### What a reader makes

When there is more to do, give the class a cast constructor of its own, in its own file. It is then used wherever that class is read:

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

JSON and bytes come from outside, so nobody has checked them. If the class has a [setter](functions_and_operators.md#settergetter-interception) for an attribute,
reading an object calls it, just as an assignment in your program does. So a setter that keeps a value within limits does so here too:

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

- **The order is that of the class**, not that of the text. `limit` is declared above `age`, so `set_age` already sees the 120 that was read.
- **An attribute that isn't in the JSON** keeps its default, and its setter isn't called.
- **The first value that doesn't fit** ends the reading with `null`. Setters of the attributes before it have run by then.
- **Correct a wrong value, don't `crash`.** A `crash` in a setter would let anybody who sends you JSON stop your program.

### A class made with arguments is read through its first cast constructor

A class whose constructor takes arguments can't be made first and filled later. It is read through the first cast constructor that it declares. This
`Version` can be made from a text, so that is what the JSON has to hold:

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

- The first cast constructor may take anything that JSON can be read into: `func Level(from: Integer): Level?` takes a number.
- Only the first one counts. Those that the compiler writes don't.
- A class made without arguments is read this way too if its first cast constructor takes a number, a `Boolean`, a text, a list or a dictionary.

## A class converts to JSON

An object becomes a JSON object with its public attributes, in the order in which you declared them. The rest is what you expect:
[a table further down](#what-each-type-becomes) has it all.

- A text stays a text, also one that looks like JSON.
- If there is a `Float` or `Double` somewhere in it, the result is a `Json?`: it is `null` as a whole when one of them is infinity or not a number. Without any, it is a
  plain `Json`.
- **Private attributes are left out**, in JSON and in bytes, and keep their defaults when an object is read. So you choose what travels with a `_`.
- **So is a singleton**, since that belongs to the whole program: a line that only binds one (`var console = Console()`)
  [is no attribute](reflection.md#a-line-that-only-binds-a-singleton-is-not-an-attribute), and an attribute that may hold one
  (`var console: Console? = null`) is passed over.
- What is written is the stored value, not what a `get_` of the class makes of it. Reading does go
  [through the setters](#a-value-from-outside-goes-through-the-setters).

### A class that writes its own

Write a `func Json(from: Circle): Json?` in `spite/json/json.spite` beside your program. It is used wherever a `Circle` is written, also inside a list or a union:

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

The compiler refuses it and names the attribute, however deep it is, together with your line that converts:

```text
owner.spite:7: error: 'Owner.pet' is the union Pet, and JSON does not say which member a value is, and a conversion from Json at shop/shop.spite:7 reads it: make it private, '_pet', so it stays out, or convert a class without it
```

These have no form:

- a function, in JSON and in bytes;
- in JSON a `Buffer`. Hold a text made of its bytes;
- in JSON a `type`, and for reading a union, since the JSON doesn't say which class it is;
- an attribute of the type `Json.Value`. Use `Json`;
- in bytes a `Json`. Keep its `text`, a `String`.

If the attribute belongs to the library or to a package, you can't change it. The error then stands at your line that converts and names the attribute. A class
that nothing converts can hold anything.

## Write and read bytes

`Buffer(from:)` turns a whole value into bytes and `Order(from: Buffer)` turns them back, both written by the compiler
from the public attributes; the bytes are a [`Buffer`](../standard_library/documentation/bytes.md). Reading or writing a single number at a position is
the buffer's own (`buffer.read_integer_little_endian_at(position)`, `buffer.append_long_little_endian(value)`, and
the `_big_endian` twins); the casts are for whole values. A lone number, text, `Boolean` or enum value crosses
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

- A text alone becomes its UTF-8 bytes and nothing else, and a number alone the bytes of the number; `var text: String? =
  bytes` and `var count: Integer? = bytes` read them back. The text is `null` when the bytes are not UTF-8. Inside a
  class or a list a text is written with its length before it, so the next value is found.
- `var read: Order? = bytes` reads one value that fills the bytes exactly. It is `null` when the bytes run out in the
  middle of the value, when they are not an `Order` (a `Boolean` byte that is neither 0 nor 1, an enum number the
  enum does not have, a count larger than the bytes left), when values are nested more than 1,000 deep (a class
  holding a list of itself, say; a `T?` is not a level of its own), and when bytes are left over after it. A count
  is checked against the bytes left before anything is made, so bytes from outside can neither run the reader out
  of stack nor make it reserve what a count claims.

Bytes from a `Tcp.Connection` or a `File` are already a `Buffer`, so they are read the same way:

```gdscript piece
var received = connection.read_as_buffer()
crash received.class == Buffer
var move: Move? = received
```

### Several values in one buffer

Many values are one value: a list of them, or a class that holds them, which becomes bytes in one cast and is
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

### A class that writes its own bytes

Write a `func Buffer(from: Plank): Buffer` in `spite/buffer.spite` beside your program, and a `func Plank(from: Buffer): Plank?` in the class's file to read it
back. They are used wherever a `Plank` becomes bytes or is read from them, also inside a class, a list, a dictionary or a value that may be null:

```gdscript title=own_bytes/own_bytes/plank.spite
var width = 0
var note = "plain"

func Plank(from: Buffer): Plank? {
    var text = from.read_as_string()
    fallback text.class == String
    fallback text.starts_with("wide:")
    var digits = text.slice(5, text.length)
    fallback digits.class == String
    var read_width: Integer? = digits
    fallback read_width.class == Integer
    var made = Plank()
    made.width = read_width
    made.note = "read by hand"
    return made
}
```
```gdscript title=own_bytes/own_bytes/crate.spite
var plank = Plank()
var count = 0
```
```gdscript title=own_bytes/spite/buffer.spite
func Buffer(from: OwnBytes.Plank): Buffer {
    return "wide:{from.width}"
}
```
```gdscript title=own_bytes/own_bytes/own_bytes.spite entry
var console = Console()

func OwnBytes() {
    load "../spite"
    var plank = Plank()
    plank.width = 300
    var alone: Buffer = plank
    var crate = Crate()
    crate.plank = plank
    crate.count = 5
    var held: Buffer = crate
    console.print("alone {alone.filled_bytes}, held {held.filled_bytes}")
    var back: Crate? = held
    crash back
    console.print(back.plank.note, back.plank.width, back.count)
}
```
```output
alone 8, held 13
read by hand 300 5
```

- A `Plank` on its own is exactly the bytes its `Buffer(from:)` makes, here the 8 bytes of `wide:300`.
- Inside another value it is those bytes with their count before them, as a `Buffer` is, so the reader knows where they end and goes on after them. `Plank(from:
  Buffer)` is given exactly the bytes that `Buffer(from: Plank)` wrote, and must use them all.
- A class that writes only one of the two keeps the compiler's form for the other, as a value on its own does. Inside another value it is still counted, both ways,
  so the two ends agree on where it ends.
- Its attributes aren't walked for the way it writes or reads itself, so it may hold what has no form of its own.

Reading a class from bytes reads all its public attributes, so none of them is unused, even when the program asks for one only. They are the format: without `total` in its class,
the bytes above are no `Order`.

## Values that cross between programs

A message or a save holds more than numbers and text: which way a character faces, which buff it wears, what it is
seen through. Each of these becomes bytes like any other value, so a program writes the plain class it means and the
cast carries it. What to send, when, to whom and how reliably is the program's (a game's network framework,
say); the casts only turn values into bytes and back.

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
Hair { color: "red" }
Boots { size: 41 }
```

### A type crosses as its attributes

A value held through a `type` of attributes ([values_and_types.md](values_and_types.md#inline-types-and-duck-typing))
is written as the attributes the `type` asks for, in the order it writes them, whatever class the value really is.
It is read back as the `type`'s own object, its default object, with those attributes filled, so
`.class` answers the `type`. A `type` that asks for a function is refused where it would become bytes, since a
function value has no binary form, and so is one that asks for `class`, since the object read back answers the `type`
as its class, not the class written. JSON refuses a `type`. Bytes given to a `type` that a `Buffer` itself
fits (one asking for `filled_bytes`, say) are not read: the value is the `Buffer`.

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
| a class | an object, one key per attribute, or what its own `Json(from:)` makes | its attributes, one after another in declaration order, with nothing around them; one that [converts itself](#a-class-that-writes-its-own-bytes) is, inside another value, the count of its bytes and then its bytes |
| `List<T>` | an array | its count as a count, then each element |
| `Dictionary<Key, Value>` | an object, one key per entry, a key that is not text written as its text | its count as a count, then each key as its type is written and its value |
| `T?` | `null`, or what `T` becomes | 1 byte, `0` for empty or `1` followed by what `T` becomes |
| a union | what the member it holds becomes; refused for reading | refused |
| a `type` of attributes | refused | the attributes the `type` asks for, in its order ([above](#a-type-crosses-as-its-attributes)) |
| `Json` | what it holds | refused: hold its `text` |
| `Buffer` | refused: hold a text made of its bytes | its byte count as a count, then its bytes |

The row of `T?` is about a value inside something else: an attribute, or an item of a list. A `T?` alone becomes neither JSON nor bytes, because
`var read: Route? = bytes` answers `null` for bytes that don't fit, and nobody could tell a `null` that was sent from a broken message. So narrow the
value first, or send an object that has it as an attribute:

```gdscript title=json_alone/route.spite
var target: Vector3<Float>? = null
```
```gdscript title=json_alone/json_alone.spite entry
var console = Console()

func JsonAlone() {
    var route = Route()
    var bytes: Buffer = route
    var read: Route? = bytes
    crash read
    if read.target {
        var json: Json = read.target
        console.print("go to", json.text)
    } else {
        console.print("nowhere to go")
    }
}
```
```output
nowhere to go
```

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

### The bytes say nothing of their version

Splitting a byte stream into messages, and checking that both ends were built from the same classes, belong to the
protocol that carries the bytes, not to the bytes: a value's bytes stay bare so that thousands of them can share one
buffer. A protocol that wants a handshake sends the [`attributes_fingerprint`](reflection.md#a-second-number-changes-with-the-attributes) of its
messages first: one number that is the same on both ends as long as the classes hold the same.

## How fast and how small

A small object (an `Integer` id, a short name, two `Float`s, a `Short`, a `Boolean` and an enum) is about 94 bytes
of JSON and 24 bytes of binary.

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

Next: [Foreign libraries and operating systems](foreign_libraries.md), calling C libraries and reaching the operating system.
