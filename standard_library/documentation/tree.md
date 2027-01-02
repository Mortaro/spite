# `TreeNode`

With a `TreeNode`, objects form a tree: a window with its buttons, a car with its wheels. Each object can then ask what is above, below and
beside it.

```gdscript title=car_parts/car_parts.spite entry
uses console = Console()

func CarParts() {
    var car = Part("car")
    var door = Part("door")
    var handle = Part("handle")
    car.tree_node.append_child(door)
    door.tree_node.append_child(handle)
    var parts = car.tree_node.find_all_children(Part)
    var is_above = handle.tree_node.has_child(car)
    console.print(is_above, parts.count, door.tree_node.index)
    door.tree_node.remove_from_parent()
    var above = handle.tree_node.parent
    if above.class == Part {
        var is_empty = car.tree_node.children().is_empty
        console.print(is_empty, above.name)
    }
}
```
```gdscript title=car_parts/part.spite
type Piece {
    tree_node: TreeNode<Part.Piece>
}

var name: String
var tree_node: TreeNode<Part.Piece>

func Part(starting_name: String) {
    name = starting_name
}
```
```output
false 2 0
true door
```

One line in a class is enough, without a value: `var tree_node: TreeNode<Part.Piece>`. The type between `<` and `>` says what the tree holds. You give and
get your own objects, never the nodes. Trees are most often written [with tags](../../documentation/markup.md#a-tree-the-language-keeps) instead of by
hand.

A class that only stands in a tree and never looks around needs no `tree_node`. From outside, `child.tree_node.parent` works for it too.

## Look around

| Write | You get |
|---|---|
| `tree_node.parent` | the object above, or `null` at the top |
| `tree_node.root` | the topmost object. It is the object itself if there is nothing above |
| `tree_node.children()` | the objects directly below, in order. The list is yours: changing it doesn't change the tree |
| `tree_node.siblings()` | the others below the same parent |
| `tree_node.next`, `tree_node.previous` | the one after it and the one before it, or `null` |
| `tree_node.index` | its place among its siblings, or `null` without a parent |
| `tree_node.inside_tree` | whether it has a parent or children |
| `tree_node.has_child(other)` | whether `other` is somewhere below, at any depth |

```gdscript title=family_tree/person.spite
var name: String
var tree_node: TreeNode<Person>

func Person(starting_name: String) {
    name = starting_name
}
```
```gdscript title=family_tree/family_tree.spite entry
uses console = Console()

func FamilyTree() {
    var ada = Person("Ada")
    var ben = Person("Ben")
    var cleo = Person("Cleo")
    var dora = Person("Dora")
    console.print(ada.tree_node.inside_tree)
    ada.tree_node.append_child(ben)
    ada.tree_node.append_child(dora)
    ada.tree_node.insert_child(cleo, 1)
    show_children(ada)
    var beside = cleo.tree_node.siblings()
    show("beside Cleo", beside)
    crash cleo.tree_node.previous
    crash cleo.tree_node.next
    console.print(cleo.tree_node.previous.name, cleo.tree_node.next.name, cleo.tree_node.root.name)
    ada.tree_node.remove_children(0, 2)
    show_children(ada)
}

func show_children(person: Person) {
    var children = person.tree_node.children()
    show("below {person.name}", children)
}

func show(what: String, people: List<Person>) {
    var names = people.map_name()
    console.print("{what}: {names}")
}
```
```output
false
below Ada: [Ben, Cleo, Dora]
beside Cleo: [Ben, Dora]
Ben Dora Ada
below Ada: [Dora]
```

## Find something

| Write | You get |
|---|---|
| `tree_node.find_first_parent(Camera)` | the nearest `Camera` above, or `null` |
| `tree_node.find_all_parents(Camera)` | all of them, the nearest first |
| `tree_node.find_first_child(Gun)` | the first `Gun` below, at any depth, or `null` |
| `tree_node.find_all_children(Gun)` | all of them, in the order you would read them |
| `tree_node.find_direct_children(Gun)` | only those directly below |
| `tree_node.find_child_by_key("save")` | the first one below whose attribute `key` has that text, or `null` |

You name a class or a `type`: `find_all_children(Named)` finds everything that has a name. That is what `TreeNode.Wanted` means. In a tree made with
tags, the compiler often knows that there is a `Camera` above, and then `find_first_parent(Camera)` needs no check
([markup.md](../../documentation/markup.md#placement-is-proven-while-compiling)).

These walk the whole branch each time. Keep the answer if you need it often.

```gdscript title=found_guns/gun.spite
var key: String

func Gun(starting_key: String) {
    key = starting_key
}
```
```gdscript title=found_guns/turret.spite
var tree_node: TreeNode<FoundGuns.Piece>
```
```gdscript title=found_guns/ship.spite
var tree_node: TreeNode<FoundGuns.Piece>
```
```gdscript title=found_guns/found_guns.spite entry
union Piece {
    Ship
    Turret
    Gun
}

uses console = Console()

func FoundGuns() {
    var ship = Ship()
    var turret = Turret()
    var front = Gun("front")
    var back = Gun("back")
    ship.tree_node.append_child(turret)
    turret.tree_node.append_child(front)
    ship.tree_node.append_child(back)
    var first = ship.tree_node.find_first_child(Gun)
    crash first
    var direct = ship.tree_node.find_direct_children(Gun)
    var keys = direct.map_key()
    console.print(first.key, keys)
    var by_key = ship.tree_node.find_child_by_key("back")
    var above = turret.tree_node.find_first_parent(Ship)
    var all_above = turret.tree_node.find_all_parents(Ship)
    console.print(by_key === back, above === ship, all_above.count)
}
```
```output
front [back]
true true 1
```

## Change the tree

| Write | It does |
|---|---|
| `tree_node.append_child(child)` | puts it below, at the end |
| `tree_node.insert_child(child, 0)` | puts it below, at that place. A place too far goes to the end |
| `tree_node.remove_from_parent()` | takes the object out, with everything below it. Without a parent, nothing happens |
| `tree_node.remove_children(2, 3)` | takes out three children, from the third on. If there are fewer, it takes what there is |

An object has one parent. Putting it below another one takes it out of its old place first. Only
[two lists in braces](../../documentation/markup.md#an-object-in-two-lists) may show the same object. **The program stops** if you put an object below
itself or below something that is under it.

A copy of an object starts outside of the tree
([memory.md](../../documentation/memory.md#a-copied-branch-stands-alone)).
