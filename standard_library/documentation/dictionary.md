# `Dictionary`

A dictionary finds a value by its key, and does so quickly however much is in it. The first type is the key, the second the value:
`Dictionary<String, Integer>` finds a number by a text.

```gdscript title=fruit_stock/fruit_stock.spite entry
uses console = Console()

func FruitStock() {
    var stock = {"apples": 3, "pears": 5}
    stock["apples"] = 4
    stock["plums"] = 1
    console.print("apples:", stock["apples"])
    var has_cherries = stock.contains("cherries")
    console.print("has cherries:", has_cherries)
    var kinds = stock.keys()
    console.print(stock.count, "kinds:", kinds)
}
```
```output
apples: 4
has cherries: false
3 kinds: [apples, pears, plums]
```

## Make one

| Write | You get |
|---|---|
| `{"apples": 3, "pears": 5}` | a dictionary with these in it |
| `Dictionary<String, Integer>()` | an empty one |
| `var stock: Dictionary<String, Integer>? = json` | the object in a [`Json`](json.md) value, or `null` if it isn't an object or something in it doesn't fit |

Without quotes around the names, `{x: 1, y: 2}` is not a dictionary but
[an object](../../documentation/classes_and_files.md).

## Look something up

| Write | You get |
|---|---|
| `stock["apples"]` | the value, or `null` if the key isn't there |
| `stock.contains("apples")` | whether the key is there |
| `stock.count` | how many keys there are |
| `stock.is_empty` | whether there are none |
| `stock.keys()` | a new list of the keys |
| `stock.values()` | a new list of the values, in the same order |

Keys stay in the order in which you first added them. Changing a value doesn't move its key.

## Change it

| Write | It does |
|---|---|
| `stock["apples"] = 4` | adds the key, or replaces its value |
| `stock.remove_at("apples")` | removes the key and its value. Does nothing if it isn't there |
| `stock.clear()` | removes everything |

Removing moves every entry that was added later, so a large dictionary notices when you do it often.

## Go through the values

| Write | It does |
|---|---|
| `stock.each(show)` | calls `show(value)` for each value |
| `stock.filter(is_low)` | a new **list** of the values for which `is_low(value)` answers `true` |
| `stock.sum_by(price_of)` | the numbers that `price_of(value)` answers, added up. 0 when it is empty |

If the values are objects, you can also ask by an attribute, as in [a list](list.md#ask-by-an-attribute): `products.sum_price()`,
`products.filter_sold_out()`. For everything else take `stock.values()`, which is a list.

To see each key with its value, go through the keys:

```gdscript title=key_by_key/key_by_key.spite entry
uses console = Console()

var stock = {"apples": 3, "pears": 5}

func KeyByKey() {
    stock.keys().each(show)
}

func show(fruit: String) {
    console.print(fruit, stock[fruit])
}
```
```output
apples 3
pears 5
```

```gdscript title=low_stock/low_stock.spite entry
uses console = Console()

func LowStock() {
    var stock = {"apples": 3, "pears": 5, "plums": 1}
    var low = stock.filter(is_low)
    var price = stock.sum_by(price_of)
    var amounts = stock.values()
    console.print(low, price, amounts)
    var has_figs = stock.contains("figs")
    console.print(has_figs, stock.is_empty)
    stock.clear()
    console.print(stock.count, stock.is_empty)
}

func is_low(amount: Integer): Boolean {
    return amount < 4
}

func price_of(amount: Integer): Integer {
    return amount * 2
}
```
```output
[3, 1] 18 [3, 5, 1]
false false
0 true
```

## What can be a key

- Numbers, texts, `Boolean`s and values of an enum are found by what they are.
- An object is found as that very object. Two players with the same name are two keys.
- Not a key: something that may be `null`, a union, a function, and a class with an `equals` of its own. Use an id or a name instead.

A key is cast to the right type like any argument: with `String` keys, `scores[7]` looks for `"7"`.

## Hear about changes

| Write | It does |
|---|---|
| `stock.subscribe(show_change)` | calls `show_change` with a `DictionaryChange` after each change from now on |
| `stock.unsubscribe(show_change)` | stops that |

[observer.md](observer.md) has the rest.

```gdscript title=heard_scores/heard_scores.spite entry
uses console = Console()

func HeardScores() {
    var scores = {"Ada": 7}
    scores.subscribe(show)
    scores["Ada"] = 8
    scores.unsubscribe(show)
    scores["Ada"] = 9
    console.print("in the end", scores["Ada"])
}

func show(change: DictionaryChange<String, Integer>) {
    console.print(change.key, "has", change.value)
}
```
```output
Ada has 8
in the end 9
```

# `DictionaryChange`

What a dictionary tells the functions that subscribed to it. `change.kind`, a `DictionaryChange.Kind`, says what happened.

| `kind` | `key` | `value` | After |
|---|---|---|---|
| `'added'` | the new key | its value | `stock[key] = value` with a new key |
| `'set'` | the key | the value it has now | `stock[key] = value` with a key that was there |
| `'removed'` | the key | `null` | `remove_at` |
| `'cleared'` | `null` | `null` | `clear` |

```gdscript title=told_stock/told_stock.spite entry
uses console = Console()

func ToldStock() {
    var stock = Dictionary<String, Integer>()
    stock.subscribe(show)
    stock["apples"] = 3
    stock["apples"] = 5
    stock.remove_at("apples")
}

func show(change: DictionaryChange<String, Integer>) {
    console.print(change.kind, change.key, change.value)
}
```
```output
added apples 3
set apples 5
removed apples null
```
