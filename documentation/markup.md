# Markup: JSX

You can write a tree of objects as tags. That suits a user interface, a scene of a game, or anything else that is made of parts inside parts:

```gdscript
var title = "Inventory"
var children = List<Component>()
var parent: Component? = null

func Inventory() {
    <Panel title={title}>
        <Note content="first" />
    </Panel>
    <Note content="below" />
}
```

A tag makes an object of the class it names. This component has a panel with a note in it, and another note below. If `title` is given a new value later,
the panel shows it.

The compiler turns tags into the statements that you would write by hand, before it does anything else. So all other rules of the language hold for them,
and there is nothing to set up.

## What a tag becomes

```gdscript
func wardrobe(): Theme.Window {
    return <Theme.Window title="Wardrobe" on_close={close_sidebar}>
        <View justify_content='center' padding={24} wrap>
            <Text content="Face" />
            <health_bar filled={health} missing={missing} />
            {badge()}
        </View>
    </Theme.Window>
}
```

is the same as

```gdscript
func wardrobe(): Theme.Window {
    var window_2 = Theme.Window()
    window_2.title = "Wardrobe"
    window_2.on_close = close_sidebar
    var view_3 = View()
    view_3.justify_content = 'center'
    view_3.padding = 24
    view_3.wrap = true
    var text_4 = Text()
    text_4.content = "Face"
    var health_bar_5 = health_bar(health, missing)
    var badge_6 = badge()
    view_3.children = [text_4, health_bar_5, badge_6]
    window_2.children = [view_3]
    return window_2
}
```

- **The class** is named as in code, `<Theme.Window>`. Its constructor takes no arguments.
- **A prop** is an assignment, so it runs the setter if there is one:

| Written | Assigns |
|---|---|
| `title="Wardrobe"` | the text |
| `justify_content='center'` | an enum value |
| `padding={24}`, `on_close={close_sidebar}` | any expression |
| `wrap` | `true` |

- **The children** are built in the order you wrote them and assigned to `children`, as one list.

## Where a tag stands

A tag stands after `return` or after `var name =`. In a constructor without arguments it can also stand on a line of its own. It can't be an argument of a
call. Put it into a `var` first and pass that.

## A constructor assembles its tags

In a constructor without arguments, a tag on its own line becomes a child of the component. The component is the child's `parent`, and the child is added
to its `children`. `Inventory` above is the same as:

```gdscript
func Inventory() {
    var panel_6 = Panel()
    panel_6.title = title
    var note_7 = Note()
    note_7.content = "first"
    note_7.parent = panel_6
    panel_6.children = [note_7]
    panel_6.parent = this
    this.children.append(panel_6)
    var note_9 = Note()
    note_9.content = "below"
    note_9.parent = this
    this.children.append(note_9)
}
```

You can write as many tags as you like, in an `if`, a `while` or a `switch` as well. The classes declare `parent` and `children` themselves, or
[have a `node`](#a-tree-the-language-keeps), which is shorter.

### A brace at the top of a constructor

`{extra}` on a line of its own adds what `extra` holds. If it is a list, each of its entries is added:

```gdscript
var _passed = List<Component>()

func Wrapper() {
    _passed.append(Note())
    {_passed}
    <Note content="own" />
}
```

### The children a tag is passed

What you write inside a component's tag is assigned to its `children`. A component that wants to place them somewhere in its own tree does so in the
setter:

```gdscript
var _children = List<Component>()

func Wrapper() {
    <Frame>
        <Note content="own" />
    </Frame>
}

func get_children(): List<Component> {
    return _children
}

func set_children(value: List<Component>) {
    var frame = _children.first
    fallback frame.class == Frame
    frame.children = value
}
```

`<Wrapper><Note content="passed" /></Wrapper>` puts the passed note into the frame. In a [tree with nodes](#children-made-where-the-brace-is) you write
`{children}` in the place where they go.

## Children

`children` is an attribute like any other. If it is a `List<Component>`, each child has to be a `Component`, or it is an error. A class without `children`
takes none.

You can also hand over a list that you have made, `<View children={buttons} />`, but not both that and nested tags.

## An expression as a child

`{expression}` between tags is one child, in its place. It can be an object, or a call that makes one, as in `{badge()}`.

There is no `condition && <Tag />`. Use an [`if`](#statements-among-the-children).

## Statements among the children

In a constructor, `if`, `while`, `switch` and `var` can stand among the children:

```gdscript
func Inventory() {
    <Panel title="Inventory">
        var used = items.count
        <Note content="{used} of {capacity}" />
        if has_choice {
            <Note content="chosen" />
        }
        var index = 0
        while index < items.count {
            var item = items[index]
            <Note content={item.name} />
            index = index + 1
        }
    </Panel>
}
```

So a child that is there only sometimes is an `if`, and one child for each entry is a `while`.

A line of text that starts with one of these four words is taken as a statement. Put such a text into a prop.

## A choice inside a choice

An `if` and `else` directly inside another is [usually an error](control_flow.md#if). Where the branches place tags it is fine:

```gdscript title=choice_inside_a_choice/choice_inside_a_choice.spite entry
var console = Console()

func ChoiceInsideAChoice() {
    var button = ThemedButton()
    show(button)
    button.disabled = true
    show(button)
    button.themed = false
    show(button)
}

func show(button: ThemedButton) {
    var labels = button.node.find_all_children(Label)
    var label = labels[0]
    crash label
    console.print(label.text)
}
```
```gdscript title=choice_inside_a_choice/themed_button.spite
var node = TreeNode(this)
var themed = true
var disabled = false

func ThemedButton() {
    if themed {
        if disabled {
            <Label text="themed, greyed" />
        } else {
            <Label text="themed" />
        }
    } else {
        <Label text="plain" />
    }
}
```
```gdscript title=choice_inside_a_choice/label.spite
var node = TreeNode(this)
var text = ""
```
```output
themed
themed, greyed
plain
```

## Text between tags

`<Text>Face</Text>` has one child, the text. It may have holes: `<Label>{count} items</Label>`. Line breaks and spaces in it count as one space. The
class's `children` has to take texts:

```diagnostic
'<View>' holds only text, which is one String child, and its 'children' holds 'Component', which a String does not fit: give 'View' children that take a String, or put the text in an attribute, as in 'content="..."'
```

Text beside other tags goes to the attribute `content`. A `{` or a `<` can't be written in text. Use a prop: `content="a < b"`.

### A comment among the children

There are no comments among tags, as there are none in functions:

```gdscript title=a_comment_among_the_children/a_comment_among_the_children.spite entry error
var console = Console()

func ACommentAmongTheChildren() {
    var panel = Panel()
    console.print(panel.node.children.count)
}
```
```gdscript title=a_comment_among_the_children/panel.spite
var node = TreeNode(this)

func Panel() {
    <Box>                       # the outer box
        <Label text="Hello" />
    </Box>
}
```
```gdscript title=a_comment_among_the_children/box.spite
var node = TreeNode(this)
var children = List<Label>()
```
```gdscript title=a_comment_among_the_children/label.spite
var node = TreeNode(this)
var text = ""
```
```diagnostic
a comment may not appear inside a function or a declaration body: a line that needs explaining becomes a named function instead.
```

`<Label>#1</Label>` is text.

## A lowercase tag calls a function

`<health_bar filled={health} missing={missing} />` calls `health_bar(health, missing)` of the same class. The props are the function's parameters, by
name. It is a quick way to make a small component. It takes no children.

## A number given to a prop

`<Sword attack_speed={1.2} />` needs [no name for the number](style.md#a-number-gets-a-name), since the prop is its name. In `width={146 * scale}` it
does.

## A prop that gives the default is removed

If `Ui.Box` starts with `var top = 0`, then `<Ui.Box top={0} left={4} />` becomes `<Ui.Box left={4} />`.

## A brace runs again when what it reads is written

This is what keeps a user interface up to date. In a constructor, a brace that reads something is run again whenever that is written:

```gdscript
var label = "none"
var count = 0
var children = List<Panel>()

func Slot() {
    var shown = "{label} x{count}"
    <Panel title={shown} />
}
```

After `slot.label = "cup"`, the panel's title is `"cup x0"`. Only this one prop is set again. The rest of the constructor doesn't run.

You declare nothing for that. The compiler sees what the brace reads:

| The brace reads | It runs again when |
|---|---|
| an attribute of the component | the attribute is written |
| [a local](#a-local-given-again) | what the local was made from is written |
| [another object's attribute](#another-objects-attribute) | that attribute is written, or another object takes its place |
| [a list or a dictionary](#a-list-a-brace-reads) | it changes, or another one takes its place |
| [what a function returns](#a-call-reads-what-its-function-reads) | what the function reads is written |
| [a lookup in the tree](#a-lookup-read-by-a-live-piece-runs-again) | the tree changes there |

A brace, or a block with tags, that runs again is called a live piece.

### A local given again

The local is made anew first, with all the lines that gave it its value:

```gdscript
func Slot() {
    var shown = "none"
    if count > 0 {
        shown = "{label} x{count}"
    }
    <Panel title={shown} />
}
```

After `slot.count = 2` the title is `"cup x2"`. This works for lines at the top level of the constructor, before the tag.

### Another object's attribute

With `var item = Item()`, `label={item.name}` runs again when `item.name` is written, and when `item` becomes another object. Longer paths such as
`item.owner.name` and `items[0].name` work too. Classes that no brace reads pay nothing for it. Who watches an object belongs to that object: a copy starts
with nobody, and `==` doesn't compare it.

### What another object's function reads

`{hero.total}` runs again when anything is written that `get_total` reads, and at no other write:

```gdscript
var node = TreeNode(this)

func get_total(): Integer {
    var total = 0
    var pods = node.find_all_children(Pod)
    var index = 0
    while index < pods.count {
        var pod = pods[index]
        total = total + pod.size
        index = index + 1
    }
    return total
}
```

So `<Label shown={hero.total} />` runs again when a `Pod` is placed under the hero, moved or taken out, and when the `size` of one of them is written.

The function has to do nothing but read. If it also writes something, uses a singleton or makes tags, the piece runs again at every write of a public attribute
of the hero, and the compiler [tells you](#a-read-the-compiler-cannot-follow).

### A chain that may be missing

Objects on the way may be `null`. While `hero` is `null`, a piece that reads `hero.life.points` waits for a hero. When there is one, it follows it, and when it
goes, it lets go of it.

### An object held as a type

The same works when `hero` is held as a `type`. The compiler knows every class of the program that is given to it, and follows the ones that are. A class of the
standard library can't tell when it is written, so the compiler notes it:

```
shelf.spite: note: a brace reads through a 'Named', and the compiler cannot hear a write to a 'File' given to it: it does not run again when that object is written
```

### A list a brace reads

`items.count`, `items[0]` and `prices["tea"]` follow the list or dictionary, whoever changes it. A list that is stored where the compiler can't follow it,
such as inside another list, may make the piece run more often than needed, and never too seldom.

### A list read item by item

A piece follows the items that it reads, and no others:

```gdscript
var pods = List<Pod>()

func Board() {
    <Label shown={size_at(1)} />
    <Label shown={pods.sum_size()} />
}

func size_at(index: Integer): Integer {
    fallback index >= 0 and index < pods.count
    return pods[index].size
}
```

The first label follows the second pod, the other one all of them. A long list costs only what changed: after an `append` to ten thousand pods, the piece starts to
follow one more.

### What a list is asked

`pods.sum_size()`, `pods.any_ready()` and the other [member templates](collections.md#member-templates-loops-you-do-not-write) read that attribute of every item, so
the piece runs again when one of them is written. It is the same with a function that you hand over, as in `pods.filter(is_big)`.

### An object shown as text

`"{pod}"` runs again when something is written that the [`String(from: Pod)`](values_and_types.md#a-hole-shows-a-value-through-stringfrom) reads, and `"{pods}"`
when the list changes or something in it that is shown. If the object comes out of another object's function, put it into a local first:
`var best = hero.best()`, then `"{best}"`.

### A call reads what its function reads

`title={describe()}` runs again when anything is written that `describe` reads, or a function that it calls. A
[getter](functions_and_operators.md#a-value-worked-out-from-the-object-is-a-getter) counts as such a call.

### A local is followed by what it holds

Inside a function that a brace calls, a local is followed by the object it held the last time:

```gdscript
var items = List<Item>()
var chosen = 0
var children = List<Panel>()

func Board() {
    <Panel title={name_at(chosen)} />
}

func name_at(index: Integer): String {
    var found = items[index]
    fallback found
    return found.name
}
```

A local that names a path, such as `var pods = hero.pods`, counts as that path. One that is given a value several times is followed by each of them.

`board.chosen = 1` runs the piece. While `chosen` is 1, so does a new name for that item. New names for other items don't.

### A live piece only reads

A live piece must not write to the component, since that would run it again:

```
shelf.spite:9: error: 'if shown' is live, so it runs again whenever what it reads is written, and a live piece only reads: it writes in 'count = count + 1'. Write it in a function a handler calls, and let the piece read what it wrote
```

Its own locals, such as the counter of a loop, are fine.

### A write has run its pieces by the next line

There is no frame to wait for. After `slot.count = 2`, the next line already sees the panel's new title. Ten writes run the piece ten times, except in a
loop where nobody could tell the difference. There it runs once, after the loop.

### One change runs a piece once

If a piece hears of the same change in two ways, for example through two names of one list, it still runs once. It never runs because of something that it did
itself, such as placing its own tags in a tree that it reads.

### A piece gives its value to the tag that stands

Working out a brace may replace the very tag that it is for, when the call in it writes something that the parent's tags depend on. So the value is worked out
first and then given to the tag that is there at that moment. If the tag is gone, nothing happens.

### A type the compiler writes is whole

You don't have to write types for the compiler's sake. `[Vector3(1.5, 2.0, 3.0)]` in a live loop works, though nothing says `Vector3<Float>`. Only where the
arguments don't show the type, as in `Vector3(width, 2.0, 3.0)`, does a local that is kept for passed children need it written.

### A read the compiler cannot follow

Some reads can't be followed, such as an attribute of what a call returns, `pick().name`. The piece then runs again whenever any attribute of the component
is written, and the compiler tells you:

```
slot.spite:6: note: '{pick().name}' reads 'pick().name', which the compiler cannot follow while compiling, so it runs again whenever an attribute of 'Slot' is written
```

It is the same for a function kept in an attribute. For an object held as a union, or one of a class of the standard library that is no list or dictionary, the note
says that its writes are not heard. When a function of another object does more than read, the note names it:

```
board.spite: note: a brace of 'Board' reads 'counter.asked', and the compiler cannot follow everything its function reads: it may not run again when something only that function reads is written
```

### An error in a live piece names its line

Errors and crashes in a brace name the line where you wrote it. An error elsewhere whose way goes through your tags says `the markup at shelf.spite:6`.

### A live block among the children

An `if`, `while` or `switch` with tags in it is live as a whole. When something in it or in its condition is written, it runs again, and its new tags take
the place of the old ones. The tags before and after it stay as they are.

### A brace among the children

`{rows()}` between tags is live too. What it returns takes the place of what it returned before.

### A tag in a live block is matched

When a block runs again, its tags don't make everything anew. Each tag takes back the object that it made the last time, with everything that has happened
to it since, and sets its props again:

- **With a `key`**, it takes the object with the same `key`.
- **Without one**, it takes them in order: the first object for the first tag, and so on.

Objects that no tag takes back are dropped. Give a `key` to entries that can change their order. `key` is an ordinary attribute, so the class declares it.

### A tag made while a piece runs is taken back

This also holds for tags in functions that a brace calls:

```gdscript
var names = ["a", "b"]
var children = List<Panel>()

func Board() {
    <Panel>
        {rows()}
    </Panel>
}

func rows(): List<Row> {
    return names.map(row_of)
}

func row_of(name: String): Row {
    return <Row key={name} title={name} />
}
```

After `board.names = ["c", "a", "b"]`, the rows `a` and `b` are the same objects as before, and `c` is new.

Two tags in the source never share an object, not even in two branches of an `if`.

### Branches that make the same tag become one

An `if` whose branches make the same tag with one different prop would make a new object at each change. The compiler rewrites it, so that only the prop
changes:

```gdscript
if selected {
    <Ui.Box position='absolute' background={_selected_fill} />
} else {
    <Ui.Box position='absolute' background={_rest_fill} />
}
```

becomes `<Ui.Box position='absolute' background={box_background} />` and

```gdscript
func get_box_background(): Color {
    if selected {
        return _selected_fill
    }
    return _rest_fill
}
```

The name is made from the tag and the prop. Give it a better one. A `switch` is treated the same way.

## A tree the language keeps

A class joins a tree with one line, `var node = TreeNode(this)`. It then needs no `parent` and no `children` of its own, and it can ask about its place:

```gdscript title=tree_by_node/tree_by_node.spite entry
var node = TreeNode(this)

func TreeByNode() {
    <Camera>
        <Gun />
    </Camera>
    var guns = node.find_all_children(Gun)
    var gun = guns[0]
    crash gun
    gun.aim()
}
```
```gdscript title=tree_by_node/camera.spite
var node = TreeNode(this)
var zoom = 2
```
```gdscript title=tree_by_node/gun.spite
var console = Console()

var node = TreeNode(this)

func aim() {
    var camera = node.find_first_parent(Camera)
    console.print("zoom", camera.zoom)
}
```
```output
zoom 2
```

Every class whose tags stand in such a tree has a `node`. The node belongs to the object, and all questions are answered with objects, never with nodes:

| Ask | Answer |
|---|---|
| `parent`, `root` | the object above, the topmost one |
| `children`, `siblings` | the objects directly below, those beside it |
| `next`, `previous`, `index` | the one after it, the one before it, its place |
| `find_first_parent(Kind)`, `find_all_parents(Kind)` | the nearest one above that is a `Kind`, all of them |
| `find_first_child(Kind)`, `find_all_children(Kind)` | the first one below, at any depth, all of them |
| `find_direct_children(Kind)` | those directly below |
| `find_child_by_key(key)` | the first one below with that `key` |
| `has_child(other)`, `inside_tree` | whether `other` is below it, whether it is in a tree at all |

`Kind` is a class or a `type`. What may be missing is a `T?`.

You can also build the tree by hand, with `append_child(child)`, `insert_child(child, index)`, `remove_from_parent()` and `remove_children(start, count)`.
Placing an object below itself stops the program. A copy never takes the original's place
([a copied branch stands alone](memory.md#a-copied-branch-stands-alone)).

Any two classes with such a node can stand in one tree. A library that wants only its own classes in a tree names their `type`:
`TreeNode<Shop.Component>(this)`.

### Children made where the brace is

In a tree, a component writes `{children}` where the tags go that others write inside its tag:

```gdscript title=passed_where_placed/passed_where_placed.spite entry
var node = TreeNode(this)
var glow = 1

func PassedWherePlaced() {
    <Orbit>
        <Bloom intensity={glow} />
    </Orbit>
    report()
    glow = 3
    report()
}

func report() {
    var blooms = node.find_all_children(Bloom)
    var bloom = blooms[0]
    crash bloom
    bloom.show()
}
```
```gdscript title=passed_where_placed/orbit.spite
var node = TreeNode(this)

func Orbit() {
    <Camera>
        {children}
    </Camera>
}
```
```gdscript title=passed_where_placed/camera.spite
var node = TreeNode(this)
var zoom = 2
```
```gdscript title=passed_where_placed/bloom.spite
var console = Console()

var node = TreeNode(this)
var intensity = 0

func show() {
    var camera = node.find_first_parent(Camera)
    console.print("intensity", intensity, "zoom", camera.zoom)
}
```
```output
intensity 1 zoom 2
intensity 3 zoom 2
```

- The children are made there, below the `Camera`, so `Bloom` finds it above itself.
- They still belong to the one who wrote them: `{glow}` is the `glow` of `PassedWherePlaced`.
- If `{children}` stands in an `if` that isn't taken, they aren't made. If it stands there twice, they are made twice.
- You don't declare `children`. A class without a `{children}` has them directly below itself.

### A local given inside a block is kept for the children

The children may use a local of the place where they are written, such as the counter of a loop. Each keeps the value it had there:

```gdscript title=kept_for_the_children/kept_for_the_children.spite entry
var console = Console()

var node = TreeNode(this)

func KeptForTheChildren() {
    var index = 0
    while index < 2 {
        <Orbit>
            <Note number={index} />
        </Orbit>
        index = index + 1
    }
    var notes = node.find_all_children(Note)
    var first = notes[0]
    var last = notes[1]
    crash first and last
    console.print(first.number, last.number)
}
```
```gdscript title=kept_for_the_children/orbit.spite
var node = TreeNode(this)

func Orbit() {
    <Camera>
        {children}
    </Camera>
}
```
```gdscript title=kept_for_the_children/camera.spite
var node = TreeNode(this)
```
```gdscript title=kept_for_the_children/note.spite
var node = TreeNode(this)
var number = 0
```
```output
0 1
```

If the compiler can't see the local's type, write it: `var item: Item = items[index]`.

### A tag in a block among passed children is matched

Passed children may be in an `if` or a `while`. They take back their objects as in [any live block](#a-tag-in-a-live-block-is-matched):

```gdscript title=matched_among_passed/matched_among_passed.spite entry
var console = Console()

var node = TreeNode(this)
var shown = true
var size = 2

func MatchedAmongPassed() {
    <Orbit>
        if shown {
            <Bloom />
        }
        var index = 0
        while index < size {
            <Bloom key="row {index}" />
            index = index + 1
        }
    </Orbit>
    var before = node.find_all_children(Bloom)
    var lit = before[0]
    var second = before[2]
    crash lit and second
    lit.intensity = 5
    size = 3
    var after = node.find_all_children(Bloom)
    var kept = after[0]
    var still = after[2]
    crash kept and still
    var total = after.count
    console.print(kept === lit, kept.intensity, still === second, total)
    shown = false
    size = 1
    var fewer = node.find_all_children(Bloom)
    var first = fewer[0]
    crash first
    var left = fewer.count
    console.print(first.key, left)
}
```
```gdscript title=matched_among_passed/orbit.spite
var node = TreeNode(this)

func Orbit() {
    <Camera>
        {children}
    </Camera>
}
```
```gdscript title=matched_among_passed/camera.spite
var node = TreeNode(this)
```
```gdscript title=matched_among_passed/bloom.spite
var node = TreeNode(this)
var key = ""
var intensity = 0
```
```output
true 5 true 4
row 0 1
```

### A local among the passed children

A `var` among them is made anew each time the block after it runs, so a counter starts again at 0:

```gdscript title=local_among_passed/local_among_passed.spite entry
var console = Console()

var node = TreeNode(this)
var size = 2

func LocalAmongPassed() {
    <Orbit>
        var line = 0
        while line < size {
            <Bloom intensity={line} />
            line = line + 1
        }
    </Orbit>
    size = 3
    var blooms = node.find_all_children(Bloom)
    var last = blooms[2]
    crash last
    var count = blooms.count
    console.print(count, last.intensity)
}
```
```gdscript title=local_among_passed/orbit.spite
var node = TreeNode(this)

func Orbit() {
    <Camera>
        {children}
    </Camera>
}
```
```gdscript title=local_among_passed/camera.spite
var node = TreeNode(this)
```
```gdscript title=local_among_passed/bloom.spite
var node = TreeNode(this)
var intensity = 0
```
```output
3 2
```

### A lookup read by a live piece runs again

A piece that asks the tree, for example for all lamps, runs again when the tree changes there:

```gdscript title=live_lookup/live_lookup.spite entry
func LiveLookup() {
    var shelf = Shelf()
    shelf.report()
    var added = Lamp()
    shelf.node.append_child(added)
    shelf.report()
}
```
```gdscript title=live_lookup/shelf.spite
var console = Console()

var node = TreeNode(this)

func Shelf() {
    <Lamp />
    var lamps = node.find_all_children(Lamp)
    var shown = lamps.count
    <Label count={shown} />
}

func report() {
    var label = node.find_first_child(Label)
    crash label
    console.print("lamps", label.count)
}
```
```gdscript title=live_lookup/lamp.spite
var node = TreeNode(this)
```
```gdscript title=live_lookup/label.spite
var node = TreeNode(this)
var count = 0
```
```output
lamps 1
lamps 2
```

What it found is followed too. If the piece reads the `size` of each pod it found, a new `size` runs it as well.

#### A brace hears a move that can change what it reads

| The piece asks for | It runs again when |
|---|---|
| `parent`, `find_first_parent` | the node, or one above it, is moved |
| `children`, `find_direct_children` | one of its own children is placed or taken out |
| `find_all_children`, `find_first_child`, `find_child_by_key`, `has_child` | anything below it is placed, moved or taken out |
| `index`, `siblings`, `next`, `previous` | the node or one above it is moved, or something beside it changes |

One move runs a piece once. Moving a branch that no piece looks at costs the same however large it is.

### Placement is proven while compiling

The compiler sees where each tag stands. In the first example, every `Gun` is written inside a `Camera`, so `node.find_first_parent(Camera)` is a
`Camera` and not a `Camera?`, and needs no check. A `Gun` written elsewhere is an error:

```
'Gun' is placed here with no Camera above it, and Gun.aim reads node.find_first_parent(Camera)
```

It stays a `Camera?` where the place is only known while the program runs: when objects are also placed by code, when the tag is in a live block, and
while the object is still being made, for example in its constructor.

## A reload runs the pieces again

With [`--hot-reload`](repl.md#live-reload---hot-reload), a change to a tag shows in the running program as soon as you save. Change `width={30}` to `width={60}`, and
the objects on the screen get the new width. Nothing else in them changes.

### A reload that changes the tags

You can also add, remove, move or wrap tags:

```gdscript
func Login() {
    <Theme.Caption text="ACCOUNT" />
    <Ui.Container>
        <Theme.Field value={_account} />
    </Ui.Container>
}
```

saved as

```gdscript
func Login() {
    <Theme.Caption text="WELCOME" />
    <Theme.Caption text="ACCOUNT" />
    <Ui.Container>
        <Theme.Field value={_account} />
    </Ui.Container>
}
```

keeps the field and what was typed into it. From its first tag on, the constructor runs again, and each tag takes back its object.

This works for a constructor that, from its first tag on, holds only tags, braces, blocks with tags, and `var`s with their assignments. What comes before
the first tag runs once, when the object is made. Any other constructor can't be changed this way, and the reload says so
([repl.md](repl.md#what-a-reload-can-change)).

### A reload keeps the passed children

Children that were passed to another component keep their objects too, when either of the two files changes.

## How it is written

The compiler [formats](style.md#what-the-formatter-rewrites) tags as well: on one line if they fit, otherwise with one prop on each line. A tag without
children is `<Ui.Image />`.

Other fixes are made in a file with tags as in any other, also inside a tag. Where a fix would have to change a statement around a tag, you may get an error in its
place and change it yourself.

### A fix of one value reaches a tag

A fix of a single value changes only that value. `<Label count={_count.sum(1)} text={'calm'} size={2} />` becomes `<Label count={_count + 1} text="calm" size={2.0} />`.

### A fix of a statement reaches a tag

A statement inside a block, such as an `if` or a `while` among the tags, is fixed as well. One that stands directly among the tags stays an error. Three `if`s that
each return a tag don't become a `switch`.

### A local that only returns its tag

`var badge = <Badge text="kept" />` followed by `return badge` becomes `return <Badge text="kept" />`.

### A loop a member template replaces is rewritten in a file that holds tags

This goes for a loop that a function of the list does in one line ([style.md](style.md#the-short-form-is-the-only-form)), and for an attribute that nobody
reads. A loop that writes tags stays.

## Generated names

Crash reports and `--final-classes` show names that the compiler made. `view_3` is the `View` tag on line 3.

## Positions

An error names the line of the prop or the child that it is about, also when a tag goes over many lines.

## What the compiler refuses

```
'<health_bar>' calls 'health_bar', and this class declares no 'health_bar': declare it, or name a class to make an object
'<health_bar>' sets 'colour', and 'health_bar' has no parameter 'colour': it takes filled, missing
'<health_bar>' leaves out 'missing', a parameter of 'health_bar': set it on the tag, as in 'missing={value}'
'<health_bar>' holds children, and a lowercase tag calls 'health_bar', which takes none: build them inside 'health_bar', or name a class whose 'children' takes them
'<View>' sets 'children' and holds children: give them one way, as nested tags or as 'children={list}'
'{buttons}' is a list, and a child is one entry of the children list: hand the whole list as 'children={buttons}' on '<View>', with no nested children
'{is_open}' is a Boolean, and a child is one entry of the children list: there is no 'condition && <Tag/>', so build the list with an 'if' and hand it as 'children={list}'
a tag stands only after 'return' or 'var name =', which it is built before: build it into a local there and pass the local
'<Note>' stands on its own line in 'show', and only a constructor that takes no arguments attaches a tag written there: write it in 'Inventory()', or after 'return' or 'var name ='
```
