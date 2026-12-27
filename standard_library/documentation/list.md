# `List`

A list holds things of one type in an order, and grows as you add to it. `List<String>` is a list of texts, `List<Player>` one
of players.

```gdscript title=shopping_list/shopping_list.spite entry
uses console = Console()

func ShoppingList() {
    var groceries = ["bread", "milk"]
    groceries.append("apples")
    groceries.remove("milk")
    var written = groceries.join(", ")
    console.print(groceries.count, "things:", written)
}
```
```output
2 things: bread, apples
```

The first place is 0, so the last one is `count - 1`.

## Make one

| Write | You get |
|---|---|
| `["bread", "milk"]` | a list with these in it |
| `List<String>()` | an empty list |
| `var names: List<String>? = json` | the list in a [`Json`](json.md) value, or `null` if it isn't a list or something in it isn't a text |

A `List<String?>` may also hold `null`. More about writing lists out is in
[collections.md](../../documentation/collections.md#a-literal-is-cast-like-any-value).

## Look into it

| Write | You get |
|---|---|
| `names.count` | how many there are |
| `names.is_empty` | whether there are none |
| `names[2]` | the third one, or `null` if there is no such place |
| `names.first`, `names.last` | the one at that end, or `null` if the list is empty |
| `names.contains("Ada")` | whether something equal is in it |
| `names.index_of("Ada")` | the first place it is at, or `null` |
| `names.join(", ")` | one text of all of them, with `", "` between them |

`contains` and `index_of` go through the list from the start. If you ask often, a [`Dictionary`](dictionary.md) is quicker.

```gdscript title=guest_list/guest_list.spite entry
uses console = Console()

func GuestList() {
    var names = ["Ada", "Grace", "Barbara", "Grace"]
    console.print(names.count, names.is_empty, names[2], names.last)
    var is_invited = names.contains("Ada")
    var place = names.index_of("Grace")
    var nobody = names.index_of("Alan")
    var written = names.join(" and ")
    console.print(is_invited, place, nobody, written)
}
```
```output
4 false Barbara Grace
true 1 null Ada and Grace and Barbara and Grace
```

## Change it

| Write | It does |
|---|---|
| `names.append("Ada")` | adds at the end |
| `names.prepend("Ada")` | adds at the start |
| `names.insert(2, "Ada")` | adds at place 2, and what was there moves up. A place past the end is the end, one below 0 the start |
| `names[2] = "Ada"` | replaces what is at place 2. **Stops the program** if there is no such place |
| `names.swap(0, 3)` | lets two places change what they hold. Does nothing if one of them isn't there |
| `names.reverse()` | turns the order around |

```gdscript title=waiting_line/waiting_line.spite entry
uses console = Console()

func WaitingLine() {
    var line = ["Ada", "Grace"]
    line.append("Edsger")
    line.insert(1, "Barbara")
    line[0] = "Alan"
    console.print(line)
    var next = line.remove_first()
    console.print(next, "is next, then", line.first)
    console.print("place 9:", line[9])
}
```
```output
[Alan, Barbara, Grace, Edsger]
Alan is next, then Barbara
place 9: null
```

## Take something out

| Write | It does |
|---|---|
| `names.remove("Ada")` | removes the first one equal to it, if there is one |
| `names.remove_at(2)` | removes what is at place 2. **Stops the program** if there is no such place |
| `names.remove_first()`, `names.remove_last()` | removes the one at that end and answers it, or `null` if the list was empty |
| `names.remove_where(is_short)` | removes all for which `is_short` answers `true` |
| `names.truncate(10)` | keeps only the first 10. A list that is shorter stays as it is |
| `names.clear()` | removes everything |
| `names.remove_swapping(2)` | removes place 2 and puts the last one there. **Stops the program** if there is no such place |

Removing at the end is quick. Removing anywhere else moves everything behind it, so a long list notices. If the order doesn't
matter, `remove_swapping` is as quick as the end. To remove many, use `remove_where` once and not `remove_at` in a loop. It changes the
list itself, so it can't stand at the end of a chain such as `names.filter(is_short).remove_where(is_old)`.

```gdscript title=short_line/short_line.spite entry
uses console = Console()

func ShortLine() {
    var names = ["Ada", "Grace", "Barbara", "Alan", "Edsger", "Al"]
    names.remove_at(1)
    var last = names.remove_last()
    console.print(names, last)
    names.remove_where(is_long)
    names.remove_swapping(0)
    console.print(names)
    names.prepend("Katherine")
    names.append("Mary")
    names.swap(0, 2)
    names.truncate(2)
    console.print(names)
    names.clear()
    console.print(names.count, names.first)
}

func is_long(name: String): Boolean {
    return name.length > 6
}
```
```output
[Ada, Barbara, Alan, Edsger] Al
[Edsger, Alan]
[Alan, Edsger]
0 null
```

## Do something with each one

Give the function by its name. It can be one of your own or one of another object, such as `guests.append`.

| Write | It does |
|---|---|
| `names.each(greet)` | calls `greet(name)` for each, in order |
| `names.each_with_index(show)` | calls `show(name, place)` for each |
| `names.map(shout)` | a new list of what `shout(name)` answered |
| `names.map_with_index(numbered)` | the same, with `numbered(name, place)` |

```gdscript title=numbered_names/numbered_names.spite entry
uses console = Console()

func NumberedNames() {
    var names = ["Ada", "Grace"]
    var guests = List<String>()
    names.each(guests.append)
    console.print(guests.count, "guests")
    names.each_with_index(show)
    var loud = names.map(shout)
    var numbered_names = names.map_with_index(numbered)
    console.print(loud, numbered_names)
}

func show(name: String, place: Integer) {
    console.print(place, name)
}

func shout(name: String): String {
    return "{name.upper_case}!"
}

func numbered(name: String, place: Integer): String {
    return "{place + 1}. {name}"
}
```
```output
2 guests
0 Ada
1 Grace
[ADA!, GRACE!] [1. Ada, 2. Grace]
```

## Choose some

Each of these takes a function that answers `true` or `false`.

| Write | You get |
|---|---|
| `names.filter(is_short)` | a new list with those it is true for |
| `names.find(is_short)` | the first one, or `null` |
| `names.count_where(is_short)` | how many |
| `names.any(is_short)` | whether there is one. `false` for an empty list |
| `names.all(is_short)` | whether it is true for each. `true` for an empty list |

```gdscript title=short_or_long/short_or_long.spite entry
uses console = Console()

func ShortOrLong() {
    var names = ["Barbara", "Ada", "Al"]
    var found = names.find(is_short)
    var any_short = names.any(is_short)
    var all_short = names.all(is_short)
    console.print(found, any_short, all_short)
    var nobody = List<String>()
    var any_of_nobody = nobody.any(is_short)
    var all_of_nobody = nobody.all(is_short)
    console.print(any_of_nobody, all_of_nobody)
}

func is_short(name: String): Boolean {
    return name.length < 6
}
```
```output
Ada true false
false true
```

## Add up and sort

| Write | You get |
|---|---|
| `prices.sum()` | all of them added with `+`: numbers, texts or anything else that has a `+`. `null` for an empty list, so `var total: Integer = prices.sum()` is 0 for one |
| `orders.sum_by(price_of)` | the numbers that `price_of(order)` answers, added up. 0 for an empty list |
| `orders.sort_by(price_of)` | a new list with the smallest number first. Equal ones keep their order |

```gdscript title=short_names/short_names.spite entry
uses console = Console()

func ShortNames() {
    var names = ["Barbara", "Ada", "Grace"]
    var short_names = names.filter(is_short)
    var short_count = names.count_where(is_short)
    console.print(short_names, short_count)
    var by_length = names.sort_by(length_of)
    var letters = names.sum_by(length_of)
    console.print(by_length, letters)
    var prices = [2, 3, 5]
    var total = prices.sum()
    console.print("to pay:", total)
    names.each(greet)
}

func is_short(name: String): Boolean {
    return name.length < 6
}

func length_of(name: String): Integer {
    return name.length
}

func greet(name: String) {
    console.print("hello", name)
}
```
```output
[Ada, Grace] 2
[Ada, Grace, Barbara] 15
to pay: 10
hello Barbara
hello Ada
hello Grace
```

## Ask by an attribute

In a list of objects you rarely need a function of your own. The name of an attribute can be part of the call:
`players.sort_by_score()` sorts players by their `score`. In the table, write the attribute in the place of `<member>`, and in the
plural in the place of `<members>`.

| Write | You get |
|---|---|
| `players.filter_<member>()` | a new list of those where it is `true` |
| `players.count_<member>()` | how many those are |
| `players.any_<member>()`, `players.all_<member>()` | whether it is `true` for one, for each |
| `players.find_by_<member>(value)` | the first one with that value, or `null` |
| `players.find_index_by_<member>(value)` | its place, or `null` |
| `players.sum_<member>()` | the numbers added up. 0 for an empty list |
| `players.sort_by_<member>()` | a new list with the smallest first. Equal ones keep their order |
| `players.map_<members>()` | a list of the values: `players.map_names()` |
| `players.each_<member>()` | nothing. It calls that function of each |
| `players.remove_where_<member>()` | nothing. It removes those where it is `true` |

```gdscript title=best_players/player.spite
var is_ready = true
var name: String
var score: Integer

func Player(starting_name: String, starting_score: Integer) {
    name = starting_name
    score = starting_score
}

func lose() {
    score = 0
    is_ready = false
}
```
```gdscript title=best_players/best_players.spite entry
uses console = Console()

func BestPlayers() {
    var players = [Player("Ada", 7), Player("Grace", 12)]
    var ranking = players.sort_by_score().map_names()
    var points = players.sum_score()
    console.print(ranking, points)
    var grace = players.find_by_name("Grace")
    if grace {
        grace.lose()
    }
    var ready = players.count_is_ready()
    console.print(ready, "ready")
}
```
```output
[Ada, Grace] 19
1 ready
```

What else can stand there, such as a function, a value of an enum or a question about the attribute, is in
[collections.md](../../documentation/collections.md#member-templates-loops-you-do-not-write).

## Hear about changes

| Write | It does |
|---|---|
| `names.subscribe(show_change)` | calls `show_change` with a `ListChange` after each change from now on |
| `names.unsubscribe(show_change)` | stops that |

The same function is only called once per change, however often you subscribe it. A copy of the list starts with nobody
listening. [observer.md](observer.md) has the rest.

```gdscript title=heard_once/heard_once.spite entry
uses console = Console()

var names = List<String>()

func HeardOnce() {
    names.subscribe(show)
    names.append("Ada")
    names.unsubscribe(show)
    names.append("Grace")
    console.print(names.count, "names")
}

func show(change: ListChange<String>) {
    console.print("heard", change.item)
}
```
```output
heard Ada
2 names
```

# `ListChange`

What a list tells the functions that subscribed to it: `ListChange<String>` for a `List<String>`.

```gdscript title=told_changes/told_changes.spite entry
uses console = Console()

var names = ["Ada"]

func ToldChanges() {
    names.subscribe(show)
    names.append("Grace")
    names[0] = "Alan"
    names.reverse()
}

func show(change: ListChange<String>) {
    console.print(change.kind, change.index, change.item)
}
```
```output
appended 1 Grace
set 0 Alan
rewritten 0 null
```

`change.kind`, a `ListChange.Kind`, says what happened, `change.index` where, and `change.item` with what. `item` is `null` where the
table has none.

| `kind` | `index` | `item` | After |
|---|---|---|---|
| `'appended'` | the new last place | the new one | `append` |
| `'inserted'` | its place | the new one | `insert`, `prepend` |
| `'set'` | the place | what is there now | `names[2] = …`, and twice for `swap` |
| `'removed'` | where it was | what was removed | every way to remove one |
| `'cleared'` | 0 | | `clear` |
| `'rewritten'` | the first place that may be different | | `reverse`, `remove_where`, `truncate`. Read the list again from there |

`remove_swapping` tells two changes: `'set'` for the place it filled, then `'removed'` for the last place, without an `item`.
