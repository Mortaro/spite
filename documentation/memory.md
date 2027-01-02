# Memory

You make objects and use them. Spite frees each one as soon as nothing refers to it any more:

```gdscript piece
func greet() {
    var hero = Hero("ada")
    hero.greet()
}
```

The hero is made in the first line and freed at the end of the function, where its last name is gone. There is nothing to write for this, no garbage
collector and no pause. This page shows what sharing means, how to copy, what happens to objects that
point at each other, and how to look for a leak.

## How it works

- **Numbers, `Boolean`s and enum values** are copied wherever they go.
- **Everything else is shared**: objects, lists, dictionaries, texts. Assigning one, passing it, storing it or returning it gives another reference to
  the same object.
- **Each object counts its references.** When the last one goes, its `dispose_foreign_resources()` runs if it has one, it lets go of what it holds, and it is freed.

The count costs one addition or subtraction where a reference is kept or let go, and the compiler leaves out those that it can prove are not needed.

## No lifetimes, and no value classes

In some languages you describe who owns what and for how long. In others you decide for each type whether it is a value or a reference. In Spite you do
neither. There are only classes, and an object always behaves as one shared object. Whether it is in a register, on the stack, inside another object or on
the heap is up to the compiler.

## Do: know that sharing is visible

Two names can stand for one object. A change through one shows through the other:

```gdscript title=sharing_basics/box.spite
var label: String

func Box(starting_label: String) {
    label = starting_label
}
```
```gdscript title=sharing_basics/sharing_basics.spite entry
uses console = Console()

func SharingBasics() {
    var original = Box("a")
    var alias = original
    alias.label = "b"
    console.print("original label", original.label)
}
```
```output
original label b
```

`==` asks whether two objects are equal. `===` asks whether they are the same one
([functions_and_operators.md](functions_and_operators.md#the-same-instance)).

### A name read from a list names the item, until you assign it

After `var box = boxes[0]`, `box.label = "b"` changes the box in the list. `box = replacement` doesn't, since it only makes the name stand for another
box. If that is the last use of the name, you surely meant the list, and it is an error:

```gdscript piece
var boxes = List<Box>()

func relabel(replacement: Box) {
    crash boxes[0]
    var box = boxes[0]
    box.label = "b"
    box = replacement
}
```

Write `boxes[0] = replacement` to put another box into the list.

## Do: call `copy()`/`deep_copy()` for an independent object

Every class has both:

- `copy()` makes a new object with the same attributes. Objects in those attributes are shared with the original.
- `deep_copy()` copies those as well, and theirs, all the way down.

```gdscript title=copy_basics/box.spite
var label: String

func Box(starting_label: String) {
    label = starting_label
}
```
```gdscript title=copy_basics/copy_basics.spite entry
uses console = Console()

func CopyBasics() {
    var original = Box("a")
    var independent = original.copy()
    independent.label = "b"
    console.print("original label", original.label)
    console.print("independent label", independent.label)
}
```
```output
original label a
independent label b
```

A deep copy has the same shape as the original. What was one object there is one object in the copy, however many ways lead to it, and a child's `parent`
is the copied parent:

```gdscript title=shared_leaf/leaf.spite
var name: String

func Leaf(new_name: String) {
    name = new_name
}
```
```gdscript title=shared_leaf/box.spite
var left: Leaf
var right: Leaf

func Box(new_left: Leaf, new_right: Leaf) {
    left = new_left
    right = new_right
}
```
```gdscript title=shared_leaf/shared_leaf.spite entry
uses console = Console()

func SharedLeaf() {
    var leaf = Leaf("shared")
    var box = Box(leaf, leaf)
    var copied = box.deep_copy()
    var one_leaf = copied.left === copied.right
    var is_the_original = copied.left === leaf
    copied.left.name = "changed"
    console.print(one_leaf, is_the_original, copied.right.name, leaf.name)
}
```
```output
true false changed shared
```

Texts, numbers, enum values, singletons and classes held as a `Class` are shared by a copy, since a change can't show through them. If a class has its own `deep_copy()`, that one is
used wherever a deep copy reaches such an object. It may return `this`, and then every copy shares the object. An object with a [`ForeignCallback`](foreign_libraries.md#for-as-long-as-the-program-keeps-it-foreigncallback)
can't be copied.

### A copied branch stands alone

An object's place in [a tree the language keeps](markup.md#a-tree-the-language-keeps) belongs to that object only, so a copy never takes it:

- `deep_copy()` copies the object and everything below it. The copy has no `parent` and is its own `root`.
- `deep_copy()` of something that holds the whole tree keeps the tree as it is.
- `copy()` gives the copy a place of its own, with no parent and no children.
- A copy of a `tree_node` names the same place in the tree.
- Nobody who listens to the original hears the copy.

```gdscript title=copied_branch/part.spite
var name: String

var tree_node: TreeNode<Part>

func Part(starting_name: String) {
    name = starting_name
}
```
```gdscript title=copied_branch/copied_branch.spite entry
uses console = Console()

func CopiedBranch() {
    var world = Part("world")
    var tower = Part("tower")
    var door = Part("door")
    world.tree_node.append_child(tower)
    tower.tree_node.append_child(door)
    var twin = tower.deep_copy()
    var twin_children = twin.tree_node.children()
    console.print("a deep copy:", twin.tree_node.root.name, twin_children.count)
    world.tree_node.append_child(twin)
    var world_children = world.tree_node.children()
    console.print("placed:", twin.tree_node.root.name, world_children.count)
    var single = tower.copy()
    var single_children = single.tree_node.children()
    console.print("a copy:", single.tree_node.root.name, single_children.count)
    var tower_children = tower.tree_node.children()
    console.print("the original:", tower.tree_node.root.name, tower_children.count)
}
```
```output
a deep copy: tower 1
placed: world 2
a copy: tower 0
the original: world 1
```

## `dispose_foreign_resources()` only gives back what C gave

When the last reference to an object goes, everything it holds goes with it, in the same line. A file lock shows it: `lock()` waits until nobody
holds the lock, and here it doesn't have to wait, because the first lock went when `write_first` ended.

```gdscript title=a_lock_goes_with_its_name/a_lock_goes_with_its_name.spite entry
uses console = Console()
var turn = File(".spite/documentation_memory.lock")

func ALockGoesWithItsName() {
    write_first()
    var locked = turn.lock()
    crash locked
    console.print("second")
    locked.unlock()
}

func write_first() {
    var locked = turn.lock()
    crash locked
    console.print("first")
}
```
```output
first
second
```

You write nothing for this, and most classes never need more. Only a class that holds something C gave it, such as a handle, has a `func dispose_foreign_resources()`
that gives it back ([foreign_libraries.md](foreign_libraries.md#a-binding-speaks-spite) shows one). It runs once, right before the object is freed.
It is called for you and never by name.

| In a `dispose_foreign_resources()` | |
|---|---|
| calling C, or a function that does nothing but one such call | yes |
| reading anything, `if`, `while` and `crash` | yes |
| writing the object's own numbers, `Boolean`s, enum values and texts | yes |
| making a value for such a call, and changing that value | yes |
| a line that only lets go, such as `list = null`, or `list.clear()` of a list nothing else holds | the compiler takes it out, since that happens by itself |
| anything else, such as printing, counting or closing an object it holds | an error |

```gdscript title=a_disposal_that_prints/resource.spite
uses console = Console()

var name: String

func Resource(starting_name: String) {
    name = starting_name
}

func dispose_foreign_resources() {
    console.print("dropped", name)
}
```
```gdscript title=a_disposal_that_prints/a_disposal_that_prints.spite entry error
uses console = Console()

func ADisposalThatPrints() {
    var resource = Resource("first")
    console.print("using", resource.name)
}
```
```diagnostic
'dispose_foreign_resources' only gives things back to C, but this does more in 'print' than one call to C: do it in a function called by name before the object goes
```

So what your program does never depends on when an object is freed. Something that has to happen, such as saying goodbye to the other side
of a connection, gets a function with a name, and you call it.

What a statement makes and nothing keeps goes with that statement: in `var count = keeper.count_of([Lamp("a")])` the list and its lamp are gone, and the
lamp's `dispose_foreign_resources()` has run, before the next line. So `room.lamp = null` frees a lamp only the room held, wherever the lamp was made.

When a whole structure goes, an object's own `dispose_foreign_resources()` runs first, and then those of what it holds: the items of a list in their order, the attributes in
the order of the class. When a tree goes with the last hold on any of its objects, a leaf too, they run from the root down, as if the root had been
let go.

The `dispose_foreign_resources()` of a singleton runs at the end of the program, in [an order](classes_and_files.md#singletons) that lets it use any other singleton.

## Self-referential classes and unions just work

A tree or a linked chain needs nothing special:

```gdscript title=tree_basics/leaf.spite
var held_value: Integer

func Leaf(starting_value: Integer) {
    held_value = starting_value
}

func get_total(): Integer {
    return held_value
}
```
```gdscript title=tree_basics/branch.spite
var left: TreeBasics.TreeNode?
var right: TreeBasics.TreeNode?

func Branch(left_node: TreeBasics.TreeNode, right_node: TreeBasics.TreeNode) {
    left = left_node
    right = right_node
}

func get_total(): Integer {
    var result = 0
    if left {
        result = result + left.total()
    }
    if right {
        result = result + right.total()
    }
    return result
}
```
```gdscript title=tree_basics/tree_basics.spite entry
union TreeNode {
    Leaf
    Branch
}

uses console = Console()

func TreeBasics() {
    var first_leaf = Leaf(1)
    var second_leaf = Leaf(2)
    var small_branch = Branch(first_leaf, second_leaf)
    var third_leaf = Leaf(3)
    var tree: TreeNode = Branch(small_branch, third_leaf)
    var total = tree.total()
    console.print("total", total)
}
```
```output
total 6
```

It may be as deep as you like. A chain of a million links is freed in a loop and doesn't run out of stack.

## Cycles are freed

Two objects that point at each other would keep each other alive if only references were counted. Spite frees them anyway. You write plain references both
ways:

```gdscript title=back_reference_family/parent.spite
var children = List<Child>()
var name: String

func Parent(new_name: String) {
    name = new_name
}

func adopt(child_name: String) {
    var child = Child(child_name, this)
    children.append(child)
}
```
```gdscript title=back_reference_family/child.spite
var name: String
var parent: Parent?

func Child(new_name: String, new_parent: Parent) {
    name = new_name
    parent = new_parent
}
```
```gdscript title=back_reference_family/back_reference_family.spite entry
uses console = Console()

func BackReferenceFamily() {
    visit()
    console.print("the family is gone")
}

func visit() {
    var parent = Parent("ada")
    parent.adopt("grace")
    var child = parent.children.first
    crash child
    crash child.parent
    console.print(child.name, "belongs to", child.parent.name)
}
```
```output
grace belongs to ada
the family is gone
```

There is no weak reference to write. The compiler sees that a parent holds its children and that `parent` only points back. So `parent` isn't counted,
and the family is freed with its parent.

A program may also give `parent` an object that doesn't hold the child: `player.team = blues`, with no
`blues.players.append(player)`. Then nothing else may hold `blues`, so `team` is counted in the whole program and keeps it.

A child that is held from elsewhere [keeps its parent](#a-held-child-keeps-its-parent). Where the compiler can't do that,
such a reference back is `null` once its object is gone, so it never points at freed memory. If a program goes on using one that it checked before the
object went, it stops with a message that says so.

The same holds for a class that subscribes one of its functions to something it holds, as in `names.subscribe(changed)`
([observer.md](../standard_library/documentation/observer.md)).

### Two objects linked both ways through one attribute

Here neither side is the parent. If both are made in one function and stay there, they are freed at its end:

```gdscript title=partner_pair_doc/person.spite
var partner: Person? = null
var name: String

func Person(new_name: String) {
    name = new_name
}

func get_partner_name(): String {
    fallback partner
    return partner.name
}
```
```gdscript title=partner_pair_doc/partner_pair_doc.spite entry
uses console = Console()

func PartnerPairDoc() {
    pair_up()
    console.print("the pair is gone")
}

func pair_up() {
    var first = Person("ann")
    var second = Person("bob")
    first.partner = second
    second.partner = first
    console.print(first.name, "and", first.partner_name, "are partners")
}
```
```output
ann and bob are partners
the pair is gone
```

### A parent that cannot be null

The reference back may also be a plain `Parent`. That works when no child is used after its parent has gone, which the compiler finds out:

```gdscript title=parent_without_null_doc/parent.spite
var children = List<Child>()
var name: String

func Parent(new_name: String) {
    name = new_name
}

func adopt(child_name: String) {
    var child = Child(child_name, this)
    children.append(child)
}
```
```gdscript title=parent_without_null_doc/child.spite
var parent: Parent
var name: String

func Child(new_name: String, new_parent: Parent) {
    name = new_name
    parent = new_parent
}

func get_describe(): String {
    return "{name} of {parent.name}"
}
```
```gdscript title=parent_without_null_doc/parent_without_null_doc.spite entry
uses console = Console()

func ParentWithoutNullDoc() {
    visit()
    console.print("the family is gone")
}

func visit() {
    var parent = Parent("ada")
    parent.adopt("grace")
    parent.adopt("linus")
    parent.children.each(introduce)
}

func introduce(child: Child) {
    var described = child.describe
    console.print(described)
}
```
```output
grace of ada
linus of ada
the family is gone
```

### A held child keeps its parent

Whoever holds a child can reach its parent, even when nothing else holds the parent any more:

```gdscript title=held_child_doc/team.spite
var players = List<Player>()
var name: String

func Team(starting_name: String) {
    name = starting_name
}

func sign(player_name: String): Player {
    var player = Player(player_name)
    player.team = this
    players.append(player)
    return player
}
```
```gdscript title=held_child_doc/player.spite
var team: Team? = null
var name: String

func Player(starting_name: String) {
    name = starting_name
}
```
```gdscript title=held_child_doc/held_child_doc.spite entry
uses console = Console()

func HeldChildDoc() {
    play()
    console.print("nobody is left")
}

func play() {
    var player = signed("ada")
    crash player.team
    console.print(player.name, "plays for", player.team.name)
}

func signed(name: String): Player {
    var team = Team("reds")
    return team.sign(name)
}
```
```output
ada plays for reds
nobody is left
```

The parent stays whole: its attributes and all its other children stay too. So one small child kept in a list can
keep a large family in memory. To keep the child alone, cut the link: `player.team = null`. The parent's `dispose_foreign_resources()`
runs once, when the last held child is let go. Reading the parent through a held child costs what every read of an
object costs. The work is done when nobody holds the parent any more: it then looks through the children it holds.

So a loop that holds only the child it stands on (`current = current.next()`) makes the parent look at each step. In a
parent that keeps its children in one list, a step to a neighbour looks at a few of them, and a jump to a far one may
look at all. Hold the parent during the loop (`var team = player.team`), and neither looks at any.

In a tree of one class a held node keeps the whole way up to its root, and the root keeps every other node:

```gdscript title=held_node_doc/panel.spite
var parent: Panel? = null
var children = List<Panel>()
var name: String

func Panel(starting_name: String) {
    name = starting_name
}

func grow(child_name: String): Panel {
    var child = Panel(child_name)
    child.parent = this
    children.append(child)
    return child
}
```
```gdscript title=held_node_doc/held_node_doc.spite entry
uses console = Console()

func HeldNodeDoc() {
    var button = made()
    crash button.parent and button.parent.parent
    console.print(button.name, "in", button.parent.name, "in", button.parent.parent.name)
}

func made(): Panel {
    var window = Panel("window")
    var row = window.grow("row")
    return row.grow("button")
}
```
```output
button in row in window
```

When the last held node is let go, the whole tree is freed at once. A loop that walks such a tree and holds only the
node it stands on is fine: `held = other` costs the steps between the two nodes, whatever the size of the tree. Only a hold
that is let go in a step of its own, such as `held.append(other)` followed by `held.remove_at(0)`, makes the root look
through its tree when nothing else holds a node of it: 24 µs a time with 1,000 nodes, 2.2 ms with 100,000. Hold the root
during a loop that does this.

Between two classes, the compiler does this when it knows every place where the parent holds the child: attributes, `List`s and
`Dictionary`s of the parent itself, as many as you like. A list or dictionary of a `type` or a union is such a place too: in a
`List<Named>` an `Item` keeps its box like in a `List<Item>`. In these cases a back reference still reads `null` once its
parent is freed, so hold the parent as well where you need it:

- the child, or anything else the parent holds, may hold a child or the parent too: `player.partner`, or
  `team.formation.keeper`;
- a list of a `type` or a union holds something else as well that may hold a child or the parent, or the parent keeps the child in lists
  of two types, `List<Item>` and `List<Named>`;
- the child has a second attribute that points back without a count, or its back attribute holds a union or a `type`;
- the parent is itself the child of another: in `League`, `Team`, `Player`, a held player keeps its team, but
  `player.team.league` reads `null` once nobody holds the league: write `var league: League` next to the player where
  you need both;
- the child was taken out of its parent, but still names it: `team.players.remove(player)` without `player.team = null`;
- somebody holds the parent's list itself (`var kept = team.players`) at the moment the parent goes;
- two parents hold each other's children, and nobody holds either parent:

```gdscript piece
reds.former.append(blues_player)
blues.former.append(reds_player)
```

Each would keep the other for ever, so the one that is let go last is freed, and its players read `null`. A list
that only goes one way, such as one of former players who now play elsewhere, keeps both.
Past 1,000 parents linked to each other that way, the next one let go is not kept.

### Every other cycle is freed by a count that knows it

When the compiler can't tell who holds whom, it counts, and it looks for cycles where a reference to such an object is let go. A cycle that nothing
outside holds any more is freed. First every `dispose_foreign_resources()` in it runs, while all the objects are still there, and then the memory goes:

```gdscript title=joined_pair_doc/person.spite
var partner: Person? = null
var name: String

func Person(new_name: String) {
    name = new_name
}

func join(other: Person) {
    partner = other
}

func get_partner_name(): String {
    fallback partner
    return partner.name
}
```
```gdscript title=joined_pair_doc/joined_pair_doc.spite entry
uses console = Console()

func JoinedPairDoc() {
    pair_up()
    console.print("the pair is gone")
}

func pair_up() {
    var first = Person("ann")
    var second = Person("bob")
    first.join(second)
    second.join(first)
    console.print(first.name, "and", first.partner_name, "are partners")
}
```
```output
ann and bob are partners
the pair is gone
```

The search costs about as much as the objects it looks at. In a program that keeps at most three objects of such cycles, a cycle is freed at the end of
the statement that let it go, before the next one runs, so a `dispose_foreign_resources()` in it comes when you expect it: after `person = null`, after `people.clear()`, or after
a call that did one of these. In a program with a larger structure of such objects the search runs less often as the structure grows, so a cycle and its
`dispose_foreign_resources()` calls wait for a later one, and at worst three times as much waits to be freed as is in use. A structure let go where nothing repeats,
in a function the program calls from one place only and outside every loop, is searched right there, whatever its size. At the end of the
program everything is freed.

Objects that can't be part of a cycle pay nothing for this.
Neither does a cycle of an object and a helper that it makes with itself and that never leaves it (`walk = Walk(this)`): it is freed when the object is let go,
without a search.

## `--debug-memory`

Build with `--debug-memory`, and the program prints how many blocks of memory it took and freed before it ends. The two should be equal. If they aren't,
it names what is left:

```text
spite: --debug-memory: 2 allocation(s) leaked
  Person: 2 leaked object(s)
```

Since cycles are freed too, a Spite program doesn't leak, and what you see is most likely memory from a C library, or a bug in Spite worth reporting. Every
program on these pages is tested this way.

Memory that was never written is filled with a pattern in such a build, so a mistake that depends on it shows on every run.

While the program runs, `Program().live_allocations()` and `live_bytes()` say how much is in use.

## Components in lists, handed to a system

This part is for writing an engine. Such a program keeps each kind of component in its own list and hands a system the components of one entity at a
time. `positions[0]` is the item itself, so a system that writes to it changes the list's item. How the list stores its items is the compiler's choice,
often one array for each attribute ([collections.md](collections.md#one-list)).

### A row of items, for one call

A row is an object literal made of the items. The system takes it as a `type`:

```gdscript title=row_doc/position.spite
var left = 0.0
```
```gdscript title=row_doc/velocity.spite
var across: Float

func Velocity(new_across: Float) {
    across = new_across
}
```
```gdscript title=row_doc/mover.spite
type Moving {
    position: Position
    velocity: Velocity
}

func update_each(moving: Moving) {
    moving.position.left = moving.position.left + moving.velocity.across
}
```
```gdscript title=row_doc/row_doc.spite entry
uses console = Console()

var positions = List<Position>()
var velocities = List<Velocity>()
var mover = Mover()

func RowDoc() {
    var position = Position()
    positions.append(position)
    var velocity = Velocity(2.5)
    velocities.append(velocity)
    crash positions[0] and velocities[0]
    var tick = 0
    while tick < 4 {
        var row: Mover.Moving = {position: positions[0], velocity: velocities[0]}
        mover.update_each(row)
        tick = tick + 1
    }
    console.print(positions[0].left)
}
```
```output
10
```

An engine doesn't know which components a system will want. It fills the row with a [walk](metaprogramming.md) over the attributes of the `type`. A local
of that `type` starts as `null` and is filled on the next line:

```gdscript title=walked_row_doc/position.spite
var left = 0.0
```
```gdscript title=walked_row_doc/velocity.spite
var across: Float

func Velocity(new_across: Float) {
    across = new_across
}
```
```gdscript title=walked_row_doc/mover.spite
type Moving {
    position: Position
    velocity: Velocity
}

func update_each(moving: Moving) {
    moving.position.left = moving.position.left + moving.velocity.across
}
```
```gdscript title=walked_row_doc/columns.spite
singleton

var position = List<Position>()
var velocity = List<Velocity>()
```
```gdscript title=walked_row_doc/runner.spite
generic $row_type

uses columns = Columns()

func run(mover: Mover) {
    var index = 0
    while index < columns.position.count {
        var row = $row_type()
        fill_attribute(row, index)
        mover.update_each(row)
        index = index + 1
    }
}

func fill_<attribute: AttributeDeclaration>(row: $row_type, index: Integer) {
    crash columns.attributes[attribute].value[index]
    row.attributes[attribute].value = columns.attributes[attribute].value[index]
}
```
```gdscript title=walked_row_doc/walked_row_doc.spite entry
uses console = Console()
uses columns = Columns()

var runner = Runner<Mover.Moving>()
var mover = Mover()

func WalkedRowDoc() {
    var position = Position()
    columns.position.append(position)
    var velocity = Velocity(2.5)
    columns.velocity.append(velocity)
    runner.run(mover)
    runner.run(mover)
    crash columns.position[0]
    console.print(columns.position[0].left)
}
```
```output
5
```

For each system, the compiler writes out the literal that you would have written, so this costs the same.

When entities get and lose components all the time, each component's list holds only the entities that have it, and one entity is at a different place in
each. The engine then finds the places first, one for each attribute, and reads each component at its own place:

```gdscript title=sparse_row_doc/position.spite
var left = 0.0
```
```gdscript title=sparse_row_doc/velocity.spite
var across: Float

func Velocity(new_across: Float) {
    across = new_across
}
```
```gdscript title=sparse_row_doc/entity.spite
var id: Integer

func Entity(new_id: Integer) {
    id = new_id
}
```
```gdscript title=sparse_row_doc/trail.spite
var lefts = List<Float>()
var last = 0.0
var owner = -1
```
```gdscript title=sparse_row_doc/mover.spite
func update_each(moving: SparseRowDoc.Moving) {
    moving.position.left = moving.position.left + moving.velocity.across
    moving.trail.lefts.append(moving.position.left)
    moving.trail.last = moving.position.left
    moving.trail.owner = moving.entity.id
}
```
```gdscript title=sparse_row_doc/column.spite
singleton

generic $component_type

var dense_of = List<Integer>()
var values = List<$component_type>()

func insert(entity: Integer, value: $component_type) {
    while dense_of.count <= entity {
        dense_of.append(-1)
    }
    dense_of[entity] = values.count
    values.append(value)
}

func dense_index(entity: Integer): Integer {
    crash dense_of[entity] != null
    return dense_of[entity]
}
```
```gdscript title=sparse_row_doc/runner.spite
generic $row_type

var found = List<Integer>()

func run(mover: Mover, entity_count: Integer) {
    var entity = 0
    while entity < entity_count {
        found.clear()
        var row = $row_type()
        find_attribute(row, entity)
        fill_attribute(row, found, entity)
        mover.update_each(row)
        entity = entity + 1
    }
}

func find_<attribute: AttributeDeclaration>(row: $row_type, entity: Integer) {
    if attribute.class == Entity {
        row.attributes[attribute].value = Entity(entity)
        found.append(entity)
    } else {
        var dense = Column<attribute.class>().dense_index(entity)
        found.append(dense)
    }
}

func fill_<attribute: AttributeDeclaration>(row: $row_type, rows: List<Integer>, entity: Integer) {
    if attribute.class == Entity {
        row.attributes[attribute].value = Entity(entity)
    } else {
        crash rows[attribute.index] != null
        var stored_row = rows[attribute.index]
        crash Column<attribute.class>().values[stored_row]
        row.attributes[attribute].value = Column<attribute.class>().values[stored_row]
    }
}
```
```gdscript title=sparse_row_doc/sparse_row_doc.spite entry
type Moving {
    entity: Entity
    position: Position
    velocity: Velocity
    trail: Trail
}

uses console = Console()
uses positions = Column<Position>()
uses velocities = Column<Velocity>()
uses trails = Column<Trail>()

var runner = Runner<Moving>()
var mover = Mover()

func SparseRowDoc() {
    var first = Position()
    positions.insert(0, first)
    var second = Position()
    positions.insert(1, second)
    var slow = Velocity(1.0)
    velocities.insert(1, slow)
    var fast = Velocity(4.0)
    velocities.insert(0, fast)
    var first_trail = Trail()
    trails.insert(0, first_trail)
    var second_trail = Trail()
    trails.insert(1, second_trail)
    runner.run(mover, 2)
    runner.run(mover, 2)
    var first_steps = first_trail.lefts.count
    var second_steps = second_trail.lefts.count
    console.print(first_trail.owner, first_trail.last, first_steps)
    console.print(second_trail.owner, second_trail.last, second_steps)
}
```
```output
0 8 2
1 2 2
```

`SparseRowDoc` binds its three columns with `uses`. `Runner` can't: `Column<attribute.class>()` is another column at each step of the walk, so it is named there,
in a `var`.

### Arguments filled for one call

A system can also take its components as arguments, `update_each(position: Position, velocity: Velocity)`. The engine fills them with a walk over the
arguments of the function:

```gdscript title=filled_arguments_doc/position.spite
var left = 0.0
```
```gdscript title=filled_arguments_doc/velocity.spite
var across: Float

func Velocity(new_across: Float) {
    across = new_across
}
```
```gdscript title=filled_arguments_doc/mover.spite
func update_each(position: Position, velocity: Velocity) {
    position.left = position.left + velocity.across
}
```
```gdscript title=filled_arguments_doc/column.spite
singleton

generic $component_type

var values = List<$component_type>()
```
```gdscript title=filled_arguments_doc/runner.spite
generic $system_type

enum Phase {
    'update'
}

var system = $system_type()
var found = List<Integer>()

func run(index: Integer) {
    found.clear()
    found.append(index)
    found.append(index)
    run_phase_each()
}

func run_<phase: FunctionDeclaration>_each() {
    system.phase_each(made_argument(found))
}

func made_<argument: Argument>(rows: List<Integer>): argument.class {
    crash rows[argument.index] != null
    var stored_row = rows[argument.index]
    crash Column<argument.class>().values[stored_row]
    return Column<argument.class>().values[stored_row]
}
```
```gdscript title=filled_arguments_doc/filled_arguments_doc.spite entry
uses console = Console()
uses positions = Column<Position>()
uses velocities = Column<Velocity>()

var runner = Runner<Mover>()

func FilledArgumentsDoc() {
    var position = Position()
    positions.values.append(position)
    var velocity = Velocity(2.5)
    velocities.values.append(velocity)
    runner.run(0)
    runner.run(0)
    crash positions.values[0]
    console.print(positions.values[0].left)
}
```
```output
5
```

## Memory belongs to the compiler

A program never names an address or says where an object lives, and there is no class for memory. You write the plain version, and the compiler picks the
place.

If a class needs room for bytes, it holds a [`Buffer`](../standard_library/documentation/bytes.md). Files and sockets give you their bytes as a `Buffer`, and
memory from a C library is one too ([foreign_libraries.md](foreign_libraries.md#memory-c-hands-out)). You can write a container of your own over a `List` or
a `Buffer`. The compiler does nothing for the library's `List` that it wouldn't do for yours.

## How the standard library holds its values

You don't need this to use Spite. It is here for reading the files of the standard library, which are Spite like yours.

A class that holds memory holds a `Buffer` and says how many bytes it needs:

```gdscript inside
var _buffer = Buffer(1)
```

The compiler lays that room out at the front of the object.

### The buffer

A `Buffer` has functions without a body. The compiler writes those, since reading memory can't be said in Spite. There is one to read and one to write each
width:

```gdscript inside
func _read_byte_at(at: Integer): Byte

func _write_byte_at(at: Integer, value: Byte)

func _read_integer_at(at: Integer): Integer

func _write_integer_at(at: Integer, value: Integer)
```

Each is a single instruction of the processor and checks nothing. The public functions of the `Buffer` check: reading outside of it gives `null`, writing
outside of it stops the program.

### The room

How much memory a buffer keeps, and when it grows, is up to the compiler. The library only says what the bytes are:

- `Buffer(reserved_bytes)` asks for that much room.
- Adding something first raises `filled_bytes` and then writes below it. Raising it makes the room.
- A `List` writes its new item at `_length`, and that write makes the room.

```gdscript piece
func append(value: Byte) {
    var at = filled_bytes
    filled_bytes = at + 1
    _write_byte_at(at, value)
}
```

When it grows, the room at least doubles.

### The byte order

Reading `_big_endian` costs the same as reading in the machine's own order. The processor turns the bytes around while it reads them, so nothing is
copied.

### The numbers

A number is a room of its own width: one byte for `Tiny` and `Byte`, two for `Short` and `UnsignedShort`, four for `Integer`, `UnsignedInteger` and
`Float`, eight for `Long`, `UnsignedLong` and `Double`. A `Boolean` is one byte.

```gdscript inside
var _buffer = Buffer(4)

func get_this(): Integer {
    return _buffer._read_integer_at(0)
}

func less_than(other: Integer): Boolean {
    var left = get_this()
    var right = other.get_this()
    return left < right
}
```

Each number class has a cast constructor for each of the others ([values_and_types.md](values_and_types.md#the-casts-between-numbers)).

### The string

A text is a room of bytes and a length:

```gdscript inside
var _buffer = Buffer(16)
var _length = 0

func get_length(): Integer {
    return _length
}

func _byte_at(index: Integer): Byte {
    return _buffer._read_byte_at(index)
}
```

Only a few private functions of the class touch the room. No public function changes a text. Each returns a new one.

### The list

A list is a room of items and a count. The two functions that read and write an item have no body, since an item can be of any type:

```gdscript inside
func _read_value(index: Integer): $element_type

func _write_value(index: Integer, value: $element_type)
```

### The dictionary

A dictionary is a list of keys and a list of values, both in the order in which the keys were first set. A table beside them finds the place of a key. It
has at least two slots for each entry, and each slot holds the place of an entry and a part of the key's hash.

A lookup starts at the slot that the hash points to and goes on to the first empty one. It reads a key only when that part of the hash matches. When the
table is full it doubles, and no key is hashed again. Removing a key moves all later entries one place forward, so it takes longer in a large
dictionary.

### The copy table

A deep copy remembers each object that it copied in a `Spite.CopyTable`, so that an object reached twice is copied once. A reference back, such as a
child's `parent`, is settled at the end: it points at the copy if there is one, and otherwise at the original. In a tree
the language keeps it is `null` instead ([a copied branch](#a-copied-branch-stands-alone)).

---

Next: [Metaprogramming](metaprogramming.md), writing code that writes code for every attribute of a class.
