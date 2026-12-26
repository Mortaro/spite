# `Random`

Numbers for games: dice, shuffled cards, scattered trees. `Random(42)` always gives the same numbers in the same order, on every machine. So
a level looks the same each time, and a recorded game plays back.

```gdscript title=game_random_basics/game_random_basics.spite entry
uses console = Console()

func GameRandomBasics() {
    var dice = Random(42)
    var side = dice.integer_between(1, 6)
    var shade = dice.float_between(0.1, 0.95)
    var hit = dice.chance(0.25)
    console.print("{side} {shade} {hit}")
    var crates = ["wood", "iron", "gold"]
    var last = crates.count - 1
    var place = dice.integer_between(0, last)
    var weights = [1.0, 0.0, 3.0]
    var heavy = dice.weighted_index(weights)
    var count = crates.count
    var two = dice.distinct_indices(2, count)
    var shuffled = dice.order(count)
    console.print("{crates[place]} {heavy} {two} {shuffled}")
    var saved = dice.state()
    var next = dice.float()
    dice.state = saved
    var again = dice.float()
    var target = dice.child()
    var flash = Random.Unpredictable()
    console.print("{next == again} {dice.seed} {target.seed != flash.seed}")
}
```
```output
1 0.42213318 false
gold 2 [0, 1] [0, 1, 2]
true 42 true
```

| Write | You get |
|---|---|
| `Random(42)` | one that always gives the same numbers |
| `Random.Unpredictable()` | one that gives different numbers each time the program runs |

**It isn't for passwords or keys**, since its numbers can be worked out. [`Cryptography.SecureRandom`](cryptography.md) is.

## Numbers

| Write | You get |
|---|---|
| `dice.integer_between(1, 6)` | a whole number, both ends included. **Stops the program** if the first is larger |
| `dice.float()` | a number from 0 up to 1, without 1 |
| `dice.float_between(0.1, 0.9)` | a number from the first up to the second. **Stops the program** if the first is larger |
| `dice.normal(170.0, 10.0)` | a number near the first, as people's heights are. The second says how far it usually is from there |
| `dice.chance(0.25)` | `true` in a quarter of all cases |

```gdscript title=tall_people/tall_people.spite entry
uses console = Console()

var average = 170.0

func TallPeople() {
    var dice = Random(42)
    var sum = 0.0
    var index = 0
    while index < 1000 {
        sum = sum + dice.normal(average, 10.0)
        index = index + 1
    }
    var measured = sum / 1000.0
    var is_near = measured.distance_to(average) < 1.0
    console.print("about", average, is_near)
}
```
```output
about 170 true
```

## Out of a list

| Write | You get |
|---|---|
| `dice.random_list_item(names)` | one of them, or `null` if the list is empty |
| `dice.weighted_index(weights)` | a place in a list of numbers. One with 3.0 comes three times as often as one with 1.0. **Stops the program** if a number is below 0 or all are 0 |
| `dice.order(count)` | the places from 0 to `count - 1` in a random order, to shuffle a list |
| `dice.distinct_indices(3, count)` | three different ones of these places, to draw some without putting them back |

```gdscript title=drawn_names/drawn_names.spite entry
uses console = Console()

func DrawnNames() {
    var dice = Random(5)
    var names = ["Ada", "Grace", "Barbara"]
    var drawn = dice.random_list_item(names)
    var nobody = List<String>()
    var missing = dice.random_list_item(nobody)
    console.print(drawn, missing)
}
```
```output
Barbara null
```

## Places and directions

| Write | You get |
|---|---|
| `dice.direction_2d()`, `dice.direction_3d()` | a [vector](vectors.md) of length 1 that points anywhere |
| `dice.point_in_circle(5.0)`, `dice.point_in_sphere(5.0)` | a point at most that far from (0, 0), equally likely everywhere |
| `dice.rotation()` | any [rotation](matrices.md#quaternion) |

```gdscript title=scattered_trees/scattered_trees.spite entry
uses console = Console()

func ScatteredTrees() {
    var dice = Random(5)
    var tree = dice.point_in_circle(5.0)
    var star = dice.point_in_sphere(5.0)
    console.print(tree.length < 5.0, star.length < 5.0)
    var wind = dice.direction_2d()
    var spark = dice.direction_3d()
    var turn = dice.rotation()
    var are_one = is_one(wind.length) and is_one(spark.length) and is_one(turn.length)
    console.print("all of length 1:", are_one)
}

func is_one(length: Float): Boolean {
    return length.distance_to(1.0) < 0.001
}
```
```output
true true
all of length 1: true
```

## Go back

| Write | It does |
|---|---|
| `dice.seed` | the number it started with. Setting it starts over |
| `dice.state()` | where it is now, as 32 bytes. Save it with the game, and write it back with `dice.state = saved` to go on from there. Setting anything else than 32 bytes, or only zeros, **stops the program** |
| `dice.child()` | makes a second one, so that one part of the game doesn't change the numbers of another |

```gdscript title=same_dice/same_dice.spite entry
uses console = Console()

func SameDice() {
    var dice = Random(5)
    var first = dice.integer_between(1, 6)
    var second = dice.integer_between(1, 6)
    dice.seed = 5
    var again = dice.integer_between(1, 6)
    console.print(first == again, first, second)
}
```
```output
true 6 1
```

# `Random.Bag`

A bag gives out each item once, in a random order, and then fills up again. So nothing is missing for long, as with the pieces of a falling
block game.

```gdscript title=game_random_bag/game_random_bag.spite entry
uses console = Console()

func GameRandomBag() {
    var pieces = Random.Bag<String>()
    pieces.items = ["I", "O", "T", "S", "Z", "J", "L"]
    pieces.random = Random(7)
    var first = pieces.draw()
    var second = pieces.draw()
    console.print("{first} {second} {pieces.left}")
}
```
```output
I S 5
```

| Write | It does |
|---|---|
| `bag.items` | what is in it, a list. Setting it fills the bag anew |
| `bag.draw()` | takes one out. `null` if it never had any |
| `bag.left` | how many are still in it before it fills up again |
| `bag.random` | the `Random` it uses. One that can't be foreseen, unless you set another |
