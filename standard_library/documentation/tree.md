# `TreeNode`, `Tree`

With a `TreeNode`, objects form a tree: a window with its buttons, a car with its wheels. Each object can then ask what is above, below and
beside it.

```gdscript title=car_parts/car_parts.spite entry
var console = Console()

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
        var below = car.tree_node.children()
        console.print(below.is_empty, above.name)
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

A class that only stands in a tree and never looks around needs no `tree_node`. From outside, `child.tree_node.parent` works for it too. `Tree.Placed` is the
type of anything that has a place in a tree.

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

## Change the tree

| Write | It does |
|---|---|
| `tree_node.append_child(child)` | puts it below, at the end |
| `tree_node.insert_child(child, 0)` | puts it below, at that place. A place too far goes to the end |
| `tree_node.remove_from_parent()` | takes the object out, with everything below it. Without a parent, nothing happens |
| `tree_node.remove_children(2, 3)` | takes out three children, from the third on. If there are fewer, it takes what there is |

An object has one parent. Putting it below another one takes it out of its old place first. **The program stops** if you put an object below
itself or below something that is under it.

A copy of an object starts outside of the tree
([memory.md](../../documentation/memory.md#a-copied-branch-stands-alone)).
