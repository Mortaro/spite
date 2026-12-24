# `TreeNode`, `Tree`

With a `TreeNode`, objects form a tree: a window with its buttons, a car with its wheels. Each object can then ask what is above, below and
beside it.

```gdscript title=car_parts/car_parts.spite entry
var console = Console()

func CarParts() {
    var car = Part("car")
    var door = Part("door")
    var handle = Part("handle")
    car.node.append_child(door)
    door.node.append_child(handle)
    var parts = car.node.find_all_children(Part)
    var is_above = handle.node.has_child(car)
    console.print(is_above, parts.count, door.node.index)
    door.node.remove_from_parent()
    var above = handle.node.parent
    if above.class == Part {
        console.print(car.node.children().is_empty, above.name)
    }
}
```
```gdscript title=car_parts/part.spite
var node = TreeNode(this)
var name: String

func Part(starting_name: String) {
    name = starting_name
}
```
```output
false 2 0
true door
```

One line in a class is enough: `var node = TreeNode(this)`. You give and get your own objects, never the nodes. Trees are most often written
[with tags](../../documentation/markup.md#a-tree-the-language-keeps) instead of by hand.

Every class with such a `node` can stand in the same tree. That is what `Tree.Placed` says, the type of an object in a tree. If only some
classes may be in it, give them a `type` and name it: `TreeNode<Shop.Component>(this)`.

## Look around

| Write | You get |
|---|---|
| `node.parent` | the object above, or `null` at the top |
| `node.root` | the topmost object. It is the object itself if there is nothing above |
| `node.children()` | the objects directly below, in order. The list is yours: changing it doesn't change the tree |
| `node.siblings()` | the others below the same parent |
| `node.next`, `node.previous` | the one after it and the one before it, or `null` |
| `node.index` | its place among its siblings, or `null` without a parent |
| `node.inside_tree` | whether it has a parent or children |
| `node.has_child(other)` | whether `other` is somewhere below, at any depth |

## Find something

| Write | You get |
|---|---|
| `node.find_first_parent(Camera)` | the nearest `Camera` above, or `null` |
| `node.find_all_parents(Camera)` | all of them, the nearest first |
| `node.find_first_child(Gun)` | the first `Gun` below, at any depth, or `null` |
| `node.find_all_children(Gun)` | all of them, in the order you would read them |
| `node.find_direct_children(Gun)` | only those directly below |
| `node.find_child_by_key("save")` | the first one below whose attribute `key` has that text, or `null` |

You name a class or a `type`: `find_all_children(Named)` finds everything that has a name. That is what `TreeNode.Wanted` means. In a tree made with
tags, the compiler often knows that there is a `Camera` above, and then `find_first_parent(Camera)` needs no check
([markup.md](../../documentation/markup.md#placement-is-proven-while-compiling)).

These walk the whole branch each time. Keep the answer if you need it often.

## Change the tree

| Write | It does |
|---|---|
| `node.append_child(child)` | puts it below, at the end |
| `node.insert_child(child, 0)` | puts it below, at that place. A place too far goes to the end |
| `node.remove_from_parent()` | takes the object out, with everything below it. Without a parent, nothing happens |
| `node.remove_children(2, 3)` | takes out three children, from the third on. If there are fewer, it takes what there is |

An object has one parent. Putting it below another one takes it out of its old place first. **The program stops** if you put an object below
itself or below something that is under it.

A copy of an object starts outside of the tree
([memory.md](../../documentation/memory.md#a-copied-branch-stands-alone)).
