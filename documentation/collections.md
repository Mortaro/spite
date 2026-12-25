# Lists, dictionaries and member templates

```gdscript
var names = ["ada", "grace"]                    # a List<String>
names.append("linus")
var prices = {"rope": 12, "lamp": 30}           # a Dictionary<String, Integer>
prices["map"] = 5
var total = items.sum_price()                   # adds up the price of every item
```

A list keeps values in order, and a dictionary finds a value by a key. The last line is a loop you don't have to write. This page is about what the
language adds to them: how you write them out, and the loops that you don't have to write. All their functions are in the library's pages:
[`List`](../standard_library/documentation/list.md), [`Dictionary`](../standard_library/documentation/dictionary.md), [`Range`](../standard_library/documentation/range.md) and [`Observer`](../standard_library/documentation/observer.md), which
tells you when one of them changes.

Both classes are written in Spite. How a list is stored is up to the compiler: if your program uses one only as a queue, as a set or for taking out the smallest, it
takes the form that suits that ([optimizations.md](optimizations.md#a-list-used-as-a-set-keeps-a-hash-index)).

## Write a list

Write a short list with commas, or one entry on each line:

```gdscript
var primes = [2, 3, 5, 7]
var names = [
    "ada"
    "grace"
]
var empty = List<String>()
```

A line that starts with `[` or `(` is a new statement and doesn't belong to the line before it.

### A literal converts like any value

A list literal takes the type of its place, so in `var totals: List<Long> = [1, 2]` the items are `Long`s. If the place wants something that isn't a list, the
literal is a list first and is then converted like any other value:

```gdscript
var json: Json = ["ada", "bo"]
var bytes: Buffer = ["ada"]
```

A dictionary literal does the same: `var json: Json = {"ada": 1}`. A class of yours takes part as soon as it has a
[conversion](classes_and_files.md#constructors-conversions-and-presets) such as `func Bag(from: List<Integer>): Bag?`.

- The first entry may be an object: `[Vector3(4.5, 2.0, 3.0)]` is a `List<Vector3<Float>>`.
- An empty `[]` doesn't say what it is a list of. Where it would have to be converted, make the list first: `var items = List<String>()`.
- Where a union is wanted, the literal becomes [the member it fits](values_and_types.md#a-literal-becomes-the-member-it-fits).

## Write a dictionary

Each entry is a key, a colon and a value:

```gdscript title=dictionary_literals/dictionary_literals.spite entry
var console = Console()

func DictionaryLiterals() {
    var plurals = {"cactus": "cacti", "foot": "feet"}
    var squares = {1: 1, 2: 4, 3: 9}
    var weights: Dictionary<String, Float> = {"feather": 0.01, "anvil": 50.0}
    crash plurals["cactus"].class == String
    crash squares[3].class == Integer
    crash weights["anvil"].class == Float
    console.print(plurals["cactus"], squares[3], weights["anvil"])
}
```
```output
cacti 9 50
```

- The types come from where it is stored, or else from the first entry.
- A key written twice is an error.
- `{}` is an empty dictionary where a type is given. Elsewhere, write `Dictionary<String, Integer>()`.
- `{x: 1, y: 2}`, without quotes, is an object and no dictionary.

## One list

There is only one kind of list, and a class may hold another of its own kind without anything special: `var left: Expression? = null`. How a list is stored is up to the compiler, for example with its items one after another in memory, or with one array for
each attribute. You never see a difference: an item that you read from a list is the item itself.

```gdscript title=one_list/velocity.spite
var across: Float
var down: Float

func Velocity(new_across: Float, new_down: Float) {
    across = new_across
    down = new_down
}

func integrate() {
    across = across + down
}
```
```gdscript title=one_list/one_list.spite entry
var console = Console()

func OneList() {
    var velocities = List<Velocity>()
    var velocity = Velocity(1.0, 0.5)
    velocities.append(velocity)
    velocities.each_integrate()
    var total = velocities.sum_across()
    console.print(total, velocity.across)
}
```
```output
1.5 1.5
```

## Member templates: loops you do not write

A list of objects has functions named after the attributes of its items. `chores.count_done()` counts the chores whose `done` is true:

```gdscript title=list_helpers/chore.spite
var title: String
var done: Boolean

func Chore(new_title: String, new_done: Boolean) {
    title = new_title
    done = new_done
}

func finish() {
    done = true
}
```
```gdscript title=list_helpers/list_helpers.spite entry
var console = Console()

func ListHelpers() {
    var chores = List<Chore>()
    var write_documentation = Chore("write docs", false)
    chores.append(write_documentation)
    var ship_release = Chore("ship release", false)
    chores.append(ship_release)
    var rest = Chore("rest", true)
    chores.append(rest)
    var done_count = chores.count_done()
    console.print("done count", done_count)
    var any_done = chores.any_done()
    console.print("any done", any_done)
    var all_done = chores.all_done()
    console.print("all done", all_done)
    var titles = chores.map_titles()
    crash titles[0].class == String
    console.print("first title", titles[0])
    chores.each_finish()
    all_done = chores.all_done()
    console.print("all done now", all_done)
}
```
```output
done count 1
any done true
all done false
first title write docs
all done now true
```

The list of them, `filter_`, `sum_`, `sort_by_`, `find_by_` and the others, is in [`List`](../standard_library/documentation/list.md#ask-by-an-attribute). They can follow each other:

```gdscript title=list_query/item.spite
var name: String
var price: Integer
var in_stock: Boolean

func Item(new_name: String, new_price: Integer, new_in_stock: Boolean) {
    name = new_name
    price = new_price
    in_stock = new_in_stock
}
```
```gdscript title=list_query/list_query.spite entry
var console = Console()

func ListQuery() {
    var items = List<Item>()
    var sword = Item("sword", 50, true)
    items.append(sword)
    var shield = Item("shield", 30, false)
    items.append(shield)
    var potion = Item("potion", 10, true)
    items.append(potion)
    var in_stock_count = items.filter_in_stock().count
    console.print("in stock count", in_stock_count)
    var in_stock_price = items.filter_in_stock().sum_price()
    console.print("in stock price total", in_stock_price)
    var found = items.find_by_name("shield")
    if found {
        console.print("found", found.name, found.price)
    }
    var by_price = items.sort_by_price()
    var index = 0
    while index < by_price.count {
        console.print(by_price[index].name, by_price[index].price)
        index = index + 1
    }
}
```
```output
in stock count 2
in stock price total 60
found shield 30
potion 10
shield 30
sword 50
```

- A member is an attribute, or a function that takes nothing. If the class has a getter for it, the getter is asked.
- In a list of a union, the members are those that every class of it has.
- The new lists hold the same objects, not copies.
- A dictionary has them too, for its values: `inventory.sum_price()`.
- Texts and numbers have members as well: `names.sort_by_length()`.
- An `is_` can be left out: `filter_alive()` finds `is_alive`.
- `map_` isn't there for a `Boolean`: filter or count by it.

If a value isn't an attribute yet, give the class a [getter](functions_and_operators.md#a-value-worked-out-from-the-object-is-a-getter) for it:

```gdscript title=computed_member/monster.spite
var health: Integer

func Monster(starting_health: Integer) {
    health = starting_health
}

func get_doubled_health(): Integer {
    return health * 2
}
```
```gdscript title=computed_member/computed_member.spite entry
var console = Console()

func ComputedMember() {
    var monsters = [Monster(3), Monster(5)]
    var doubled = monsters.map_doubled_health()
    var joined = doubled.join(", ")
    console.print(joined)
}
```
```output
6, 10
```

If something doesn't fit, the error says what the function needs:

```gdscript title=template_mistake/repository.spite
var stars = 0
```
```gdscript title=template_mistake/template_mistake.spite entry error
var console = Console()

func TemplateMistake() {
    var repositories = List<Repository>()
    var starred = repositories.count_stars()
    console.print(starred)
}
```
```diagnostic
but 'count_' needs it to return Boolean (to add up a numeric member use 'sum_stars')
```

They cost what the loop would cost. **A `while` that only does what one of them does is replaced by it**:

```gdscript title=template_loop_error/item.spite
var price: Integer

func Item(item_price: Integer) {
    price = item_price
}
```
```gdscript title=template_loop_error/template_loop_error.spite entry
var console = Console()

func TemplateLoopError() {
    var items = [Item(3), Item(5)]
    var total = 0
    var index = 0
    while index < items.count {
        total = total + items[index].price
        index = index + 1
    }
    console.print(total)
}
```
```output
8
```
```diagnostic
fixed: this 'while' walked every element of 'items' only to add up 'price'; wrote 'var total = items.sum_price()'
```

A loop that needs the index, stops for another reason or remembers something stays a `while`.

### A member's own function in a template's name

You can go one step further, and ask something about the member. `filter_name_starts_with("a")` keeps the players whose `name` starts with `a`:

```gdscript title=chained_members/player.spite
var name: String
var score: Integer

func Player(starting_name: String, starting_score: Integer) {
    name = starting_name
    score = starting_score
}
```
```gdscript title=chained_members/chained_members.spite entry
var console = Console()

func ChainedMembers() {
    var players = List<Player>()
    var anna = Player("anna", 3)
    players.append(anna)
    var bruno = Player("bruno", 5)
    players.append(bruno)
    var alex = Player("alex", 7)
    players.append(alex)
    var starting_with_a = players.filter_name_starts_with("a")
    var names = starting_with_a.map_names()
    var joined = names.join(", ")
    var with_n = players.count_name_contains("n")
    var best = players.sum_score()
    console.print(joined, with_n, best)
}
```
```output
anna, alex 2 15
```

## Member templates over an enum value

If an item has an attribute with an enum, you can use a value of the enum as the name:

```gdscript title=post_stages/post.spite
enum Stage {
    'draft'
    'published'
    'archived'
}

var title: String
var stage: Stage

func Post(new_title: String, new_stage: Stage) {
    title = new_title
    stage = new_stage
}
```
```gdscript title=post_stages/post_stages.spite entry
var console = Console()

var posts = List<Post>()

func PostStages() {
    var hello = Post("hello", 'published')
    posts.append(hello)
    var plans = Post("plans", 'draft')
    posts.append(plans)
    var old = Post("old", 'archived')
    posts.append(old)
    var published = posts.filter_published()
    var titles = published.map_titles()
    var shown = titles.join(", ")
    var drafts = posts.count_draft()
    var anything_archived = posts.any_archived()
    posts.remove_where_archived()
    var left = posts.count
    console.print(shown, drafts, anything_archived, left)
}
```
```output
hello 1 true 2
```

This works for `filter_`, `count_`, `any_`, `all_` and `remove_where_`. If a name could mean two things, it is an error.

In a list of a union, a class works the same way: `entries.filter_files()` ([metaprogramming.md](metaprogramming.md#member-templates)).

## Passing a function for each element

If what you want is a function of your own class and not of the item, pass it by its name:

```gdscript title=passed_function/greeter.spite
var console = Console()

func greet(name: String) {
    console.print("welcome, {name}")
}
```
```gdscript title=passed_function/passed_function.spite entry
var console = Console()

var greeter = Greeter()

func PassedFunction() {
    var names = ["Ada", "Grace", "Barbara"]
    names.each(say_hello)
    names.filter(is_short).each(greeter.greet)
    var short_names = names.filter(is_short)
    var joined = short_names.join(", ")
    console.print("short:", joined)
    var letters = names.filter(is_short).sum_by(doubled_length)
    console.print("letters, doubled:", letters)
    var first_long = names.find(is_long)
    crash first_long.class == String
    console.print("first long name:", first_long)
}

func say_hello(name: String) {
    console.print("hello, {name}")
}

func is_short(name: String): Boolean {
    return name.length < 6
}

func is_long(name: String): Boolean {
    return name.length > 6
}

func doubled_length(name: String): Integer {
    return name.length * 2
}
```
```output
hello, Ada
hello, Grace
hello, Barbara
welcome, Ada
welcome, Grace
short: Ada, Grace
letters, doubled: 16
first long name: Barbara
```

Which functions take one is in [`List`](../standard_library/documentation/list.md#do-something-with-each-one). Two of them also give yours the item's place, from 0:

```gdscript title=mapped_names/mapped_names.spite entry
var console = Console()

func MappedNames() {
    var names = ["Ada", "Grace"]
    var loud = names.map(shout)
    var joined = loud.join(" ")
    console.print(joined)
    var placed = names.map_with_index(placed_name)
    var joined_placed = placed.join(" ")
    console.print(joined_placed)
    names.each_with_index(show)
}

func shout(name: String): String {
    return name.upper_case
}

func placed_name(name: String, place: Integer): String {
    return "{place}:{name}"
}

func show(name: String, place: Integer) {
    console.print(place, name)
}
```
```output
ADA GRACE
0:Ada 1:Grace
0 Ada
1 Grace
```

- `say_hello` is a function of your object, `greeter.greet` one of another object. A library's work too: `words.filter(greeting.contains)`.
- On a dictionary, `each`, `filter` and `sum_by` go through the values. For the rest, ask for `values()` first.
- A long list may be worked on by several threads ([concurrency.md](concurrency.md#each-and-map-given-a-function-run-in-bands)).

```gdscript title=passed_function_mistake/passed_function_mistake.spite entry error
var console = Console()

func PassedFunctionMistake() {
    var names = ["Ada", "Grace"]
    var greetings = names.filter(say_hello)
    console.print(greetings)
}

func say_hello(name: String) {
    console.print("hello, {name}")
}
```
```diagnostic
'filter(say_hello)': 'say_hello' returns nothing, but 'filter' needs it to return Boolean
```

It works for lists of numbers too:

```gdscript title=plain_vector/plain_vector.spite entry
var console = Console()

func PlainVector() {
    var weights = List<Float>()
    weights.append(1.5)
    weights.append(2.5)
    weights.append(4.0)
    var found = List<Float>()
    weights.each(found.append)
    var heavy = weights.filter(is_heavy).sum_by(double_of)
    crash weights[0].class == Float
    var first = weights[0]
    weights.append(8.0)
    var joined = found.join(", ")
    console.print(joined, heavy, first)
}

func is_heavy(weight: Float): Boolean {
    return weight > 2.0
}

func double_of(weight: Float): Float {
    return weight * 2.0
}
```
```output
1.5, 2.5, 4 13 1.5
```

## A range of numbers

`1..3` is 1, 2 and 3, with both ends included. `Range(0, 10, 5)` has a step: 0, 5 and 10.

```gdscript title=ranges/ranges.spite entry
var console = Console()

func Ranges() {
    var upward = 1..3
    var squares = upward.map(square)
    var joined = squares.join(" ")
    console.print(joined)
    var count = 4
    var indices = 0..count - 1
    var total = indices.sum()
    var downward = Range(10, 0, -5)
    var listed = downward.to_list()
    var joined_down = listed.join(" ")
    var empty = 0..-1
    var empty_count = empty.count
    console.print(total, joined_down, empty_count)
}

func square(number: Integer): Integer {
    return number * number
}
```
```output
1 4 9
6 10 5 0 0
```

[`Range`](../standard_library/documentation/range.md) has the rest.

A `while` that only counts and calls a function becomes `(1..count).each(show)`. One that only adds each item of a list to another becomes
`added.each(kept.append)`. That holds for a list you call by its own name. A list inside another object, such as `block.statements`, keeps its `while`.

## Chains run as one loop

You can write one after the other. The compiler makes one loop of it, with no lists in between:

```gdscript title=fused_chain/person.spite
var age: Integer

func Person(new_age: Integer) {
    age = new_age
}
```
```gdscript title=fused_chain/team.spite
var lead = Person(0)
var active: Boolean

func Team(new_active: Boolean, new_lead: Person) {
    active = new_active
    lead = new_lead
}
```
```gdscript title=fused_chain/fused_chain.spite entry
var console = Console()

func FusedChain() {
    var teams = List<Team>()
    var ann = Person(34)
    var ann_team = Team(true, ann)
    teams.append(ann_team)
    var bob = Person(67)
    var bob_team = Team(false, bob)
    teams.append(bob_team)
    var ages = teams.filter_active().map_leads().sum_age()
    var active = teams.filter_active()
    var leads = active.map_leads()
    var ages_step_by_step = leads.sum_age()
    console.print(ages, ages_step_by_step)
}
```
```output
34 34
```

You notice it in one way: the first item goes through the whole chain before the second one starts. A chain ends where you keep a list in a `var`. A template you add to `List` yourself joins the chain too, as long as it is one loop over every item.

## How the member templates are written

They are ordinary [templates](metaprogramming.md#templates-when-the-name-says-what-it-is-given) in `list.spite`. This one is `filter_done`, `filter_alive` and every other
`filter_<member>`:

```gdscript
func filter_member(member: AttributeDeclaration): List<$element_type> {
    var filtered = List<$element_type>()
    var index = 0
    while index < _length {
        var item = _read_value(index)
        if item.attributes[member].value {
            filtered.append(item)
        }
        index = index + 1
    }
    return filtered
}
```

The compiler writes one copy for each name that you use, and one for each function that you pass.

## Write your own member template

Add one to `List` in a [`spite` folder beside your program](packages.md#the-spite-folder-beside-the-program):

```gdscript title=spite/list.spite
func average_member(member: AttributeDeclaration): Float? {
    var item_count = count
    fallback item_count != 0
    var total = 0.0
    var index = 0
    while index < item_count {
        var item = this[index]
        crash item
        total = total + item.attributes[member].value
        index = index + 1
    }
    return total / item_count
}
```
```gdscript title=list_average/score.spite
var points: Integer

func Score(new_points: Integer) {
    points = new_points
}
```
```gdscript title=list_average/list_average.spite entry
var console = Console()

func ListAverage() {
    load "../spite"
    var scores = List<Score>()
    var three = Score(3)
    scores.append(three)
    var four = Score(4)
    scores.append(four)
    var average = scores.average_points()
    crash average
    console.print(average)
}
```
```output
3.5
```

`this[index]` is the list's own item. It is a template for the items because it reads `member` on one of them. If it reads the member on nothing, that is an error:

```gdscript title=spite/list.spite
func total_member(member: AttributeDeclaration): Integer {
    return 0
}
```
```gdscript title=unused_member_template/score.spite
var points: Integer

func Score(new_points: Integer) {
    points = new_points
}
```
```gdscript title=unused_member_template/unused_member_template.spite entry error
var console = Console()

func UnusedMemberTemplate() {
    load "../spite"
    var scores = List<Score>()
    var three = Score(3)
    scores.append(three)
    var total = scores.total_points()
    console.print(total)
}
```
```diagnostic
'total_member' is a template over the attributes of a class, because 'member' is a word of its name, but its body reads 'member' on no value, so nothing says which class
```

---

Next: [JSON and binary](json.md), the classes that turn any value into JSON or bytes and back.
