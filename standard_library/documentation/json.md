# `Json`

A `Json` is a piece of JSON: an object, a list, a text, a number, `true`, `false` or `null`. You read it from a text, take what you need out of
it, or build one and write it.

```gdscript title=weather_report/weather_report.spite entry
var console = Console()

func WeatherReport() {
    var received = "\{\"city\": \"Lisbon\", \"degrees\": 21.5, \"next\": [\"sun\", \"rain\"]}"
    var report: Json? = received
    crash report
    var city: String? = report["city"]
    var degrees: Float? = report["degrees"]
    var tomorrow: String? = report["next"][0]
    var wind: Float? = report["wind"]["speed"]
    console.print(city, degrees, tomorrow, wind)
}
```
```output
Lisbon 21.5 sun null
```

Every class can be read from a `Json` and written as one, yours included. How that goes, and how to change it, is in
[json.md](../../documentation/json.md) of the language.

## Read a text

| Write | You get |
|---|---|
| `var json: Json? = text` | the JSON in a text, or `null` if the text isn't exactly one piece of JSON |

It takes what a web browser's `JSON.parse` takes and refuses what that refuses: a comma too many, a comment, single quotes, a missing brace,
something after the end. If a key stands there twice, the last one counts, at the place where it was written last.

It answers `null` in three more cases: a number too large for a `Double`, more than 1,000 lists or objects inside each other, and half of a
two-part character such as `"\ud800"`. No text from outside can stop the program here.

## Take something out

| Write | You get |
|---|---|
| `json["player"]` | what stands under that key |
| `json[0]` | the item at that place of a list |
| `json["player"]["scores"][0]` | the same, further in |

A look-up always answers a `Json`, also when there is nothing: then it holds `null`. So you can go as deep as you like and check once, at the
end.

To use what you found, put it where its type is wanted:

| Write | You get |
|---|---|
| `var name: String? = json["name"]` | the text, or a number as a text |
| `var age: Integer? = json["age"]` | the number, also from a text such as `"12"`. `null` for 3.7, since that isn't whole |
| `var alive: Boolean? = json["alive"]` | only a real `true` or `false` |
| `var tags: List<String>? = json["tags"]` | a list, or `null` if one of its items doesn't fit |
| `var player: Player? = json["player"]` | an object of your class |

Whatever doesn't fit is `null`.

## Ask what it holds

| Write | You get |
|---|---|
| `json.value` | what it holds, or `null` |

It is a `Json.Value?`: a `Double`, a `String`, a `Boolean`, a `List<Json>` or a `Dictionary<String, Json>`. A `switch` tells them apart, and lets
you go through all keys:

```gdscript title=key_names/key_names.spite entry
var console = Console()

func KeyNames() {
    var json: Json = {"name": "Ada", "age": 36}
    show(json)
    show(json["name"])
}

func show(json: Json) {
    switch json.value {
        Dictionary<String, Json>: show_keys(json.value)
        String: console.print("the text", json.value)
        List<Json>: console.print("a list of", json.value.count)
        Double: console.print("the number", json.value)
        Boolean: console.print("it is", json.value)
        Null: console.print("nothing")
    }
}

func show_keys(object: Dictionary<String, Json>) {
    var keys = object.keys()
    console.print("an object with", keys)
}
```
```output
an object with [name, age]
the text Ada
```

A key or a place in `[ ]` is a `Json.Place`: a `String` or an `Integer`.

## Make one

| Write | You get |
|---|---|
| `var json: Json = {"name": name, "tags": ["a", "b"]}` | the JSON as you see it |
| `var json: Json = player` | an object with the public attributes of `player` |
| `Json()` | one that holds `null` |
| `json.value = "Ada"` | lets it hold something else |

**A text in a literal stays that text.** `{"name": name}` is right whatever somebody typed as their name. But `var json: Json? = name` reads the
name as JSON.

JSON has no infinity. A `Float` or `Double` becomes a `Json?`, which is `null` for infinity and for what isn't a number, and so does everything
that holds one. Put into `json.value`, such a number becomes `null` too.

## Write it as a text

| Write | You get |
|---|---|
| `json.text` | all in one line, without spaces |
| `json.pretty_text` | spread over lines, for people |

The keys stay in the order in which you set them. Every number is a `Double`, so a whole number beyond 9,007,199,254,740,992 loses its last
digits. Send such a number as a text.

```gdscript title=written_json/written_json.spite entry
var console = Console()

func WrittenJson() {
    var name = "Ada"
    var json: Json = {"name": name, "tags": ["a", "b"], "age": 36}
    console.print(json.text)
    console.print(json.pretty_text)
    var note = Json()
    console.print(note.text)
    note.value = "hello"
    console.print(note.text)
}
```
```output
{"name":"Ada","tags":["a","b"],"age":36}
{
    "name": "Ada",
    "tags": [
        "a",
        "b"
    ],
    "age": 36
}
null
"hello"
```
