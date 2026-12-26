# `Buffer`

Bytes, one after the other. Files, connections and packed data give you a `Buffer`, and you make one to write your own format. It
grows as you add to it.

```gdscript title=save_a_position/save_a_position.spite entry
uses console = Console()

func SaveAPosition() {
    var bytes = Buffer()
    bytes.append_integer_little_endian(12)
    bytes.append_integer_little_endian(-7)
    bytes.append_string("Ada")
    var x = bytes.read_integer_little_endian_at(0)
    var y = bytes.read_integer_little_endian_at(4)
    var name = bytes.read_string_at(8, 3)
    console.print(bytes.filled_bytes, "bytes:", x, y, name)
}
```
```output
11 bytes: 12 -7 Ada
```

The first byte is at place 0. To store a whole object you don't need any of this: `var bytes: Buffer = player` and
`var player: Player? = bytes` do it for you ([json.md](../../documentation/json.md#write-and-read-bytes)).

## Make one

| Write | You get |
|---|---|
| `Buffer()` | an empty one |
| `var bytes: Buffer = "hello"` | the bytes of a text. A number, a `Boolean` or an object of yours works too |

How much room it keeps isn't yours to say: it grows by itself.

There is no `List<Byte>`: a `Buffer` is that. Memory from a C library becomes one too
([foreign_libraries.md](foreign_libraries.md)).

## Look into it

| Write | You get |
|---|---|
| `bytes.filled_bytes` | how many bytes there are |
| `bytes.is_empty` | whether there are none |
| `bytes[2]` | the third one, a `Byte`, or `null` if there is no such place |
| `bytes.read_as_string()` | all of it as a text, or `null` if it isn't valid UTF-8 text |
| `bytes.read_string_at(8, 3)` | the text in the 3 bytes from place 8 on, or `null` unless every byte is there and they are valid UTF-8 text |
| `bytes.read_buffer_at(8, 3)` | these bytes as a new buffer, or `null` unless every byte is there, also for a number below 0 |
| `bytes.slice(8)` | everything from place 8 on, as a new buffer. It is empty at the end, and `null` if there is no such place |
| `bytes == other` | whether both hold the same bytes |

`bytes.reserved_bytes` is how many fit before it has to grow. It is only there to look at.

```gdscript title=parts_of_bytes/parts_of_bytes.spite entry
uses console = Console()

func PartsOfBytes() {
    var bytes: Buffer = "hello Ada"
    console.print(bytes.filled_bytes, bytes.is_empty, bytes[0], bytes[9])
    var name = bytes.slice(6)
    crash name
    var written = name.read_as_string()
    var same = bytes.read_buffer_at(6, 3)
    console.print(written, name == same)
    var too_much = bytes.read_string_at(6, 4)
    var at_the_end = bytes.slice(9)
    crash at_the_end.class == Buffer
    console.print(too_much, at_the_end.is_empty)
}
```
```output
9 false 104 null
Ada true
null true
```


## Change it

| Write | It does |
|---|---|
| `bytes.append(7)` | adds one byte at the end |
| `bytes.append_string("hello")` | adds the bytes of a text |
| `bytes.append_buffer(other, 0, 10)` | adds 10 bytes of another buffer, from its place 0 on. **Stops the program** if it doesn't have them |
| `bytes[2] = 7` | replaces a byte. **Stops the program** if there is no such place |
| `bytes.write_buffer_at(4, other, 0, 10)` | replaces 10 bytes from place 4 on with 10 of the other. **Stops the program** if one of the two doesn't have them |
| `bytes.truncate(100)` | keeps only the first 100. A shorter one stays as it is |
| `bytes.clear()` | removes everything |

```gdscript title=changed_bytes/changed_bytes.spite entry
uses console = Console()

func ChangedBytes() {
    var bytes: Buffer = "cat"
    var letter_b: Byte = 98
    bytes[0] = letter_b
    bytes.append(letter_b)
    show(bytes)
    var other: Buffer = "a small dog"
    bytes.append_buffer(other, 7, 4)
    show(bytes)
    bytes.write_buffer_at(0, other, 8, 3)
    show(bytes)
    bytes.truncate(3)
    show(bytes)
    bytes.clear()
    console.print(bytes.filled_bytes)
}

func show(bytes: Buffer) {
    var text = bytes.read_as_string()
    console.print(text)
}
```
```output
batb
batb dog
dogb dog
dog
0
```

## A length that lies

If a place or a count comes out of the bytes themselves, somebody else chose it, and it may be wrong on purpose. Take the piece out with
`read_buffer_at` first: that answers `null` if the bytes aren't there, where `append_buffer` would stop your program.

```gdscript title=lying_length/lying_length.spite entry
uses console = Console()

func LyingLength() {
    var honest = Buffer()
    honest.append_integer_little_endian(5)
    honest.append_string("hello")
    var lying = Buffer()
    lying.append_integer_little_endian(1000)
    lying.append_string("hello")
    show(honest)
    show(lying)
}

func show(message: Buffer) {
    var reply = answer_to(message)
    if reply.class == Buffer {
        var text = reply.read_as_string()
        console.print(text)
        return
    }
    console.print("this message isn't right")
}

func answer_to(message: Buffer): Buffer? {
    var count = message.read_integer_little_endian_at(0)
    fallback count.class == Integer
    var piece = message.read_buffer_at(4, count)
    fallback piece.class == Buffer
    var reply: Buffer = "you said "
    reply.append_buffer(piece, 0, piece.filled_bytes)
    return reply
}
```
```output
you said hello
this message isn't right
```

## Numbers

A number takes 1, 2, 4 or 8 bytes. Formats disagree on which byte comes first, so the name says it. `little_endian` puts the small
end first, as nearly all computers do. `big_endian` puts the large end first, as network protocols and PNG pictures do.

| Number | Bytes | Read | Add at the end | Replace |
|---|---|---|---|---|
| `Tiny` | 1 | `read_tiny_at` | `append_tiny` | `write_tiny_at` |
| `Short` | 2 | `read_short_little_endian_at` | `append_short_little_endian` | `write_short_little_endian_at` |
| `Short` | 2 | `read_short_big_endian_at` | `append_short_big_endian` | `write_short_big_endian_at` |
| `UnsignedShort` | 2 | `read_unsigned_short_little_endian_at` | `append_unsigned_short_little_endian` | `write_unsigned_short_little_endian_at` |
| `UnsignedShort` | 2 | `read_unsigned_short_big_endian_at` | `append_unsigned_short_big_endian` | `write_unsigned_short_big_endian_at` |
| `Integer` | 4 | `read_integer_little_endian_at` | `append_integer_little_endian` | `write_integer_little_endian_at` |
| `Integer` | 4 | `read_integer_big_endian_at` | `append_integer_big_endian` | `write_integer_big_endian_at` |
| `UnsignedInteger` | 4 | `read_unsigned_integer_little_endian_at` | `append_unsigned_integer_little_endian` | `write_unsigned_integer_little_endian_at` |
| `UnsignedInteger` | 4 | `read_unsigned_integer_big_endian_at` | `append_unsigned_integer_big_endian` | `write_unsigned_integer_big_endian_at` |
| `Long` | 8 | `read_long_little_endian_at` | `append_long_little_endian` | `write_long_little_endian_at` |
| `Long` | 8 | `read_long_big_endian_at` | `append_long_big_endian` | `write_long_big_endian_at` |
| `UnsignedLong` | 8 | `read_unsigned_long_little_endian_at` | `append_unsigned_long_little_endian` | `write_unsigned_long_little_endian_at` |
| `UnsignedLong` | 8 | `read_unsigned_long_big_endian_at` | `append_unsigned_long_big_endian` | `write_unsigned_long_big_endian_at` |
| `Float` | 4 | `read_float_little_endian_at` | `append_float_little_endian` | `write_float_little_endian_at` |
| `Float` | 4 | `read_float_big_endian_at` | `append_float_big_endian` | `write_float_big_endian_at` |
| `Double` | 8 | `read_double_little_endian_at` | `append_double_little_endian` | `write_double_little_endian_at` |
| `Double` | 8 | `read_double_big_endian_at` | `append_double_big_endian` | `write_double_big_endian_at` |

Reading takes the place, `bytes.read_long_big_endian_at(8)`, and answers `null` if the bytes aren't all there. Adding takes the number,
`bytes.append_long_big_endian(size)`. Replacing takes both, `bytes.write_long_big_endian_at(8, size)`, and **stops the program** if the
bytes aren't all there. A single `Byte` is `bytes[8]` and `bytes.append(value)`.

```gdscript title=small_and_large_end/small_and_large_end.spite entry
uses console = Console()

func SmallAndLargeEnd() {
    var bytes = Buffer()
    bytes.append_short_little_endian(1)
    bytes.append_short_big_endian(1)
    console.print(bytes[0], bytes[1], bytes[2], bytes[3])
    var swapped = bytes.read_short_big_endian_at(0)
    var beyond = bytes.read_long_big_endian_at(0)
    console.print(swapped, beyond)
    bytes.append_double_big_endian(2.5)
    bytes.write_double_big_endian_at(4, 0.5)
    var half = bytes.read_double_big_endian_at(4)
    console.print(half, bytes.filled_bytes)
}
```
```output
1 0 0 1
256 null
0.5 12
```

# `Base64`

Writes bytes as letters, for places where only text is allowed: JSON, a mail, a link. It gets a third longer. It hides nothing:
anybody can read it back.

```gdscript title=bytes_as_letters/bytes_as_letters.spite entry
uses console = Console()
uses base64 = Base64()

func BytesAsLetters() {
    var bytes: Buffer = "hello"
    var letters = base64.encode(bytes)
    console.print(letters)
    var read = base64.decode(letters)
    crash read.class == Buffer
    var text = read.read_as_string()
    console.print(text)
}
```
```output
aGVsbG8=
hello
```

| Write | You get |
|---|---|
| `base64.encode(bytes)` | the letters |
| `base64.decode(letters)` | the bytes, or `null` if that isn't base64. A space or a line end in it isn't allowed either |
| `base64.encode_url(bytes)` | letters that can stand in a link: `-` and `_` in the place of `+` and `/`, and no `=` at the end |
| `base64.decode_url(letters)` | the bytes of such letters, or `null` |

```gdscript title=letters_in_a_link/letters_in_a_link.spite entry
uses console = Console()
uses base64 = Base64()

func LettersInALink() {
    var bytes: Buffer = "why???"
    var usual = base64.encode(bytes)
    var letters = base64.encode_url(bytes)
    console.print(usual, letters)
    var read = base64.decode_url(letters)
    var wrong = base64.decode("not base64")
    console.print(read == bytes, wrong.class == Buffer)
}
```
```output
d2h5Pz8/ d2h5Pz8_
true false
```

# A value as bytes

Write `var bytes: Buffer = player` and you have the bytes of a `Player`. Write `var player: Player? = bytes` and you have the player
again, or `null` if these bytes aren't exactly one. That is safe with bytes from strangers: whatever is in them, you get a value or
`null`. Private attributes, those that start with `_`, aren't written.

Reading [calls the setters](../../documentation/json.md#a-value-from-outside-goes-through-the-setters) that `Player` has. Let them correct a wrong
value: a `crash` in one of them would stop your program.

[The binary format](../../documentation/json.md#the-binary-format) says what each kind of value becomes.
