# `String`

A `String` is a text. It never changes: what looks like changing one gives you a new text, so nobody who holds the old one is
surprised.

```gdscript title=guest_names/guest_names.spite entry
uses console = Console()

func GuestNames() {
    var line = "  Ada, Grace, Barbara "
    var names = line.trimmed.split(", ")
    var first = names.first
    crash first.class == String
    var loud = first.upper_case
    console.print("{loud} and {names.count - 1} more")
}
```
```output
ADA and 2 more
```

How to write a text in your code, put values into it and escape characters is part of the language:
[values_and_types.md](../../documentation/values_and_types.md#string).

## Make one

Put a value between `{` and `}` in a text, or use it where a text is wanted. Numbers, dates, colours, lists and most other values say
how they are written:

```gdscript title=written_values/written_values.spite entry
uses console = Console()

func WrittenValues() {
    var count: String = 12
    var flags = [true, false]
    console.print("{count} {flags}")
}
```
```output
12 [true, false]
```

A text becomes a number the same way, but only into a `T?`, since it may not be one: `var age: Integer? = line`
([numbers.md](numbers.md#read-one-from-a-text)). In a loop, `line = "{line}{word}"` is quick: the text grows in place.

## Look into it

| Write | You get |
|---|---|
| `text.length` | how many bytes it has |
| `text.is_empty` | whether that is 0 |
| `text.contains("Ada")` | whether it is in it |
| `text.starts_with("http")`, `text.ends_with(".md")` | whether it begins or ends so |
| `text.index_of("Ada")` | where it first begins, or `null` |
| `text.last_index_of("/")` | where it last begins, or `null` |
| `text == other` | whether both say the same |
| `text < other`, `text > other` | which comes first, byte by byte: `"B"` before `"a"`, and `"é"` after `"z"` |

```gdscript title=page_address/page_address.spite entry
uses console = Console()

func PageAddress() {
    var address = "http://example.com/books/ada.md"
    console.print(address.length, address.is_empty)
    var is_web = address.starts_with("http")
    var is_page = address.ends_with(".md")
    var has_books = address.contains("books")
    console.print(is_web, is_page, has_books)
    var first = address.index_of("/")
    var last = address.last_index_of("/")
    var nowhere = address.index_of("?")
    console.print(first, last, nowhere)
    var capital = "B"
    var small = "a"
    console.print(capital < small, capital == small)
}
```
```output
31 false
true true true
5 24 null
true false
```

## Take it apart

| Write | You get |
|---|---|
| `text.lines()` | a list of its lines, with the line ends of Windows and Linux gone. A line end at the very end leaves an empty last line |
| `text.split(", ")` | a list of what is between the separators. `split("")` gives every character |
| `text.slice(2, 5)` | what is from byte 2 up to byte 5, without the one at 5. `null` if the text has no such part |
| `text.trimmed` | the text without spaces, tabs and line ends around it |
| `text[2]` | the character that begins at byte 2, as a [`Rune`](#rune). `null` if none begins there, or if the bytes there are no character, as text from outside may hold |
| `text.runes()` | a list of all characters |
| `text.byte_at(2)` | the byte at that place, from 0 to 255. **Stops the program** if there is no such place |

**Places are counted in bytes.** Letters from A to Z, digits and usual signs are one byte each. `é` has two, `€` three and an emoji four.
What `index_of` gives you always fits into `slice`, so you seldom have to think about it. To go letter by letter, use `runes()`.

```gdscript title=poem_lines/poem_lines.spite entry
uses console = Console()

func PoemLines() {
    var poem = "roses\r\nviolets\n"
    var lines = poem.lines()
    console.print(lines.count, lines)
    var flower = "café rose"
    var word = flower.slice(6, 10)
    var beyond = flower.slice(6, 40)
    console.print(word, beyond)
    var byte = flower.byte_at(0)
    var letters = flower.runes().count
    console.print(byte, letters, flower.length)
    var inside = "in"
    var characters = inside.split("")
    console.print(characters)
}
```
```output
3 [roses, violets, ]
rose null
99 9 10
[i, n]
```

## Get it changed

Each gives a new text.

| Write | You get |
|---|---|
| `text.replace("cat", "dog")` | with every `cat` replaced. An empty first text leaves it as it is |
| `text + other` | both, one after the other |
| `text.upper_case`, `text.lower_case` | in capitals, in small letters. Only A to Z change: `"é"` stays |

```gdscript title=new_pet/new_pet.spite entry
uses console = Console()

func NewPet() {
    var story = "The cat sleeps. Good cat!"
    var changed = story.replace("cat", "dog")
    var both = "{story} {changed}"
    console.print(changed)
    console.print(both.length)
    var name = "René"
    console.print(name.upper_case, name.lower_case)
}
```
```output
The dog sleeps. Good dog!
51
RENé rené
```

## Names in another form

For tools that write code, file names or tables.

| Write | `"total count"` is |
|---|---|
| `text.snake_case` | `total_count` |
| `text.camel_case` | `totalCount` |
| `text.pascal_case` | `TotalCount` |

A space, `_`, `-`, `.` and a capital after a small letter begin a new word. Capitals in a row are one word: `"HTTPServer"` is
`http_server`.

| Write | You get |
|---|---|
| `"quest".plural` | `quests`: the last word in the English plural |
| `"map_names".singular` | `map_name`: the last word in the singular |

They know the usual endings (`boxes`, `enemies`, `wolves`), and two tables know the rest: `irregulars`, such as `foot` and `feet`, and
`uncountables`, such as `rice`. If you need another word, give `String` your own table in the
[`spite` folder beside your program](../../documentation/packages.md#the-spite-folder-beside-the-program). It replaces the library's, so
repeat what you want to keep:

```gdscript title=spite/string.spite
var irregulars = {"person": "people", "hoof": "hoofs"}
```
```gdscript title=name_forms/name_forms.spite entry
uses console = Console()

func NameForms() {
    load "../spite"
    var name = "total count"
    console.print(name.snake_case, name.camel_case, name.pascal_case)
    var quest = "ActiveQuest"
    var hoof = "hoof"
    console.print(quest.plural, hoof.plural)
}
```
```output
total_count totalCount TotalCount
ActiveQuests hoofs
```

```gdscript title=table_names/table_names.spite entry
uses console = Console()

func TableNames() {
    var class_name = "HTTPServer"
    var file_name = class_name.snake_case
    console.print(file_name)
    var names = "map_names"
    var feet = "feet"
    var rice = "rice"
    console.print(names.singular, feet.singular, rice.plural)
}
```
```output
http_server
map_name foot rice
```

## Ask for an address

`"example.com".resolve_ip_addresses()` asks the system for the addresses behind a name and waits for the answer. The list is empty if
there are none ([network.md](network.md)).

# `Rune`

A rune is one character. You get it from a text, or from its number in [Unicode](https://home.unicode.org), the list of all characters.

```gdscript title=letters_of_cafe/letters_of_cafe.spite entry
uses console = Console()

var e_with_accent = 233

func LettersOfCafe() {
    var word = "café"
    word.runes().each(show)
    var accent = Rune(e_with_accent)
    console.print(word[3] == accent, word[0] == "c", word[4])
}

func show(letter: Rune) {
    console.print(letter, letter.unicode)
}
```
```output
c 99
a 97
f 102
é 233
true true null
```

| Write | You get |
|---|---|
| `Rune(233)` | the character with that number. **Stops the program** if Unicode has none: below 0, above 1114111, or from 55296 to 57343 |
| `rune.unicode` | its number |
| `rune == other` | whether it is the same character. `rune == "/"` works too |
| `"{rune}"` | the character as a text |

Only a text of exactly one character becomes a rune. Any other, an empty one or one from outside whose bytes are no character too, is `null`. Check a number from
outside before you make a rune of it: `code >= 0 and code <= 1114111 and (code < 55296 or code > 57343)`.
