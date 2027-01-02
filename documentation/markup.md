# Markup: JSX

You can write a tree of objects as tags. That suits a user interface, a scene of a game, or anything else that is made of parts inside parts:

```gdscript title=tea_order/order.spite
var customer = "Ada"

func Order() {
    <Label text="Tea for {customer}" />
    <Cups />
}
```

A tag makes an object of the class it names, so this order has a label and a counter of cups. The two are ordinary classes:

```gdscript title=tea_order/label.spite
var text = ""
```
```gdscript title=tea_order/cups.spite
var count = 1

func add() {
    count = count + 1
}

func get_text(): String {
    return "{count} cups"
}
```
```gdscript title=tea_order/tea_order.spite entry
type Drawn {
    text: String
}

uses console = Console()

var order = Order()

func TeaOrder() {
    draw()
    var cups = order.tree_node.find_first_child(Cups)
    crash cups
    cups.add()
    order.customer = "Ben"
    draw()
}

func draw() {
    var drawn = order.tree_node.find_all_children(Drawn)
    var texts = drawn.map_text()
    var line = texts.join(" | ")
    console.print(line)
}
```
```output
Tea for Ada | 1 cups
Tea for Ben | 2 cups
```

Writing `order.customer` changed the label. Nothing was set up for that, and nothing was drawn again: [a brace runs
again](#a-brace-runs-again-when-what-it-reads-is-written) when what it reads is written. And if you save `order.spite` with other tags while the program runs,
the order on the screen [gets them](#a-reload-runs-the-pieces-again) and keeps its two cups.

The compiler turns tags into the statements that you would write by hand, before it does anything else. So all other rules of the language hold for them.

## What a tag becomes

```gdscript piece
func wardrobe(): Theme.Dialog {
    return <Theme.Dialog title="Wardrobe" on_close={close_sidebar}>
        <View justify_content='center' padding={24} wrap>
            <Text content="Face" />
            {badge()}
        </View>
    </Theme.Dialog>
}
```

is the same as

```gdscript piece
func wardrobe(): Theme.Dialog {
    var dialog_2 = Theme.Dialog()
    dialog_2.title = "Wardrobe"
    dialog_2.on_close = close_sidebar
    var view_3 = View()
    view_3.justify_content = 'center'
    view_3.padding = 24
    view_3.wrap = true
    var text_4 = Text()
    text_4.content = "Face"
    var badge_5 = badge()
    view_3.children = [text_4, badge_5]
    dialog_2.children = [view_3]
    return dialog_2
}
```

- **The class** is named as in code, `<Theme.Dialog>`. Its constructor takes no arguments.
- **A prop** is an assignment, so it runs the setter if there is one:

| Written | Assigns |
|---|---|
| `title="Wardrobe"` | the text |
| `justify_content='center'` | an enum value |
| `padding={24}`, `on_close={close_sidebar}` | any expression |
| `wrap` | `true` |

- **The children** are built in the order you wrote them and assigned to `children`, as one list. The class says there
  [what it takes and where they stand](#the-children-a-tag-is-passed).

## Where a tag stands

A tag stands after `return` or after `var name =`. In a constructor without arguments it can also stand on a line of its own. It can't be an argument of a
call. Put it into a `var` first and pass that. The line before never takes a tag in: after `crash name != null`, a `<Row>` on the next line is a tag,
not the second half of a comparison.

## A constructor assembles its tags

In a constructor without arguments, a tag on its own line stands below the component, in the order you wrote them. `Order` above makes a `Label`, sets its
`text`, places it below the order, and then does the same with the `Cups`.

You can write as many tags as you like, in an `if`, a `while` or a `switch` as well. The component declares nothing for that: tags on their own line never go
into its `children`.

A constructor runs once for each object, like every constructor. What changes later is up to the braces.

### A brace at the top of a constructor

`{extra}` on a line of its own places what `extra` holds. If it is a list, [each of its entries](#a-list-in-a-brace-is-followed) is placed. `{badge()}`
places what a function of the class itself returns.

Any other call, such as `{items.copy()}`, is a brace only in a constructor that has a tag, too. Without one, it is a plain block that holds a call.

## A brace runs again when what it reads is written

Many frameworks keep a user interface up to date with signals: special values that you make, read and write through functions, so that the framework notices.
Others run a whole component again, build a second tree and compare the two. In Spite, signals are part of the language. **Every attribute is one**, and you
write it like any other:

```gdscript piece
var label = "none"
var count = 0

func Slot() {
    var shown = "{label} x{count}"
    <Panel title={shown} />
}
```

After `slot.label = "cup"`, the panel's title is `"cup x0"`. Only this one prop was set again. The rest of the constructor doesn't run, no list of what the
brace depends on is written, and there is no second tree to compare with. The compiler reads the brace, sees that its value comes from `label` and `count`,
and puts the call into their setters:

| The brace reads | It runs again when |
|---|---|
| an attribute of the component | the attribute is written |
| [a local](#a-local-given-again) | what the local was made from is written |
| [another object's attribute](#another-objects-attribute) | that attribute is written, or another object takes its place |
| [a list or a dictionary](#a-list-a-brace-reads) | it changes, or another one takes its place |
| [what a function returns](#a-call-reads-what-its-function-reads) | what the function reads is written |
| [a lookup in the tree](#a-lookup-read-by-a-live-piece-runs-again) | the tree changes there |

It doesn't matter where the value comes from: a brace that reads `made.name` runs again the same way when `var made = made_team()` got its value from
a function.

An `if`, `while` or `switch` with tags in it is followed in the same way, [as a whole](#a-live-block-among-the-children). A brace, or a block with tags, that
runs again is called a live piece.

**You pay for what is read.** In a release build, an attribute that no brace reads is written like in any other program: no check, no list of listeners. A
write that a brace does hear has [run it by the next line](#a-write-has-run-its-pieces-by-the-next-line).

## A reload runs the pieces again

A plain `spite` [watches your files](repl.md#live-reload---hot-reload). Save a component, and the ones that are on the screen change, with everything that
happened to them so far. Go on with the program from the top of this page. Its customer is Ben, and he has two cups. Now save `order.spite` with a new text
and one more tag:

```gdscript piece
func Order() {
    <Label text="Fresh tea for {customer}" />
    <Cups />
    <Label text="Thank you!" />
}
```

```text
spite> draw()
Tea for Ben | 2 cups

# order.spite is saved
spite: rebuilt TeaOrder.Order
spite> draw()
Fresh tea for Ben | 2 cups | Thank you!
spite> order.customer = "Cleo"
spite> draw()
Fresh tea for Cleo | 2 cups | Thank you!
```

It is the same order with the same cups. No page was loaded again and no state was put back: the objects never went away.

Nothing about this is simple. The braces are code inside functions that the program is using, the setters that call them are too, and the new constructor
describes another tree than the one that stands. So after such a save, the compiler's part and the program's part meet:

1. The functions that changed are built and swapped, the setters among them. A brace that reads something new hears it from then on.
2. Each running `Order` sees that its tags aren't the ones it was put together with. It takes its children out and runs the tags again.
3. Each tag takes back the object that it made, with all it holds, and sets its props. A new tag makes one. An object whose tag is gone stays out of the tree.
4. Every brace runs and listens to what it reads now.

It is the same for a small change: `width={30}` saved as `width={60}` gives the same object a new width.

### A reload that changes the tags

You can add and remove tags and change their order. What an object keeps:

| | After the save |
|---|---|
| the component's own attributes | stay |
| the object of a tag that is still there | is the same one. The props that the tag gives are set again, all else stays |
| the entries of [a list in a brace](#a-list-in-a-brace-is-followed) | are the same objects |
| the tags of an `if` or a `while` | are matched [as at every run](#a-tag-in-a-live-block-is-matched), by `key` or in order |
| the object of a tag that you deleted | leaves the tree |

A tag with a `key` is known by its class and that key, wherever it stands among the tags around it. So you can swap keyed rows, or write a new one above them, and each
keeps its state. A tag without a `key` is known by its class and its place, counted in the tag around it: the first `Label` of the constructor, the second `Row` in
that `Panel`. A new `Row` without a `key` above others takes the place of the first one.

A tag that you wrap in another one, or take out of one, keeps its object too. If several could be meant, the `key` decides, and without one their order does.

This works for a constructor that, from its first tag on, holds only tags, braces, blocks with tags, and `var`s with their assignments. Other work belongs
before the first tag and runs once, when the object is made. Any other constructor can't be changed this way, and the reload says so
([repl.md](repl.md#what-a-reload-can-change)).

### A reload keeps the passed children

Children that were passed to another component keep their objects too, when either of the two files changes.

## The children a tag is passed

What you write inside a tag is given to the object that the tag makes, in its `children`. That is an attribute like any other. It says what the tag takes, and
`{children}` in the constructor says where they stand:

```gdscript title=passed_where_placed/passed_where_placed.spite entry
type Piece {
    tree_node: TreeNode<PassedWherePlaced.Piece>
}

var glow = 1

var tree_node: TreeNode<PassedWherePlaced.Piece>

func PassedWherePlaced() {
    <Orbit>
        <Bloom intensity={glow} />
    </Orbit>
    report()
    glow = 3
    report()
}

func report() {
    var blooms = tree_node.find_all_children(Bloom)
    var bloom = blooms[0]
    crash bloom
    bloom.show()
}
```
```gdscript title=passed_where_placed/orbit.spite
var children = List<PassedWherePlaced.Piece>()

func Orbit() {
    <Camera>
        {children}
    </Camera>
}
```
```gdscript title=passed_where_placed/camera.spite
var children = List<PassedWherePlaced.Piece>()
var zoom = 2

func Camera() {
    {children}
}
```
```gdscript title=passed_where_placed/bloom.spite
uses console = Console()

var intensity = 0

var tree_node: TreeNode<PassedWherePlaced.Piece>

func show() {
    var camera = tree_node.find_first_parent(Camera)
    console.print("intensity", intensity, "zoom", camera.zoom)
}
```
```output
intensity 1 zoom 2
intensity 3 zoom 2
```

- **`children` is what the component was given. `tree_node.children()` is what stands directly below it.** The orbit was given the bloom, but below it stands
  only the camera. The bloom stands below the camera.
- **The type says what fits.** With `var children = List<Row>()`, a tag that is no `Row` is an error at its line. It can be a class, a `type`, a union or
  `String`.
- **They still belong to the one who wrote them.** `{glow}` is the `glow` of `PassedWherePlaced`.
- **They are made once, and the list holds them.** If `{children}` stands in an `if`, the same objects leave the tree and come back, with everything they hold.
  In the meantime they stand in no tree, and their `tree_node.parent` is `null`.
- **You can also use the list yourself**, for example to count it or to build rows from it. A class that takes children and never uses them is an error where a
  tag gives it some. So is one that declares no `children`.
- **An object stands in one place.** Two `{children}` are allowed only if never both of them stand, as in the branches of an `if` or the cases of a `switch`:

```gdscript piece
var is_wide = true
var children = List<Stage.Piece>()

func Layout() {
    if is_wide {
        <Row>{children}</Row>
    } else {
        <Column>{children}</Column>
    }
}
```

You can also hand over a list that you have made, `<View children={buttons} />`, but not both that and nested tags. A class with a `set_children` gets the
list there, once, after the other props.

## An expression as a child

`{expression}` between tags is one child, in its place. It can be an object, a call that makes one, as in `{badge()}`, or a list, which
puts in each of its entries. While it is `null`, nothing stands there.

There is no `condition && <Tag />`. Use an [`if`](#statements-among-the-children).

### A list in a brace is followed

The items of a placed list are never null, since a tree holds no null: a brace over a `List<Crate?>` is refused. The list
itself may be a `List<Crate>?`, and nothing is placed while it is null.

What you append to the list is placed, what you remove leaves the tree, and the others are not touched. An append costs the same in a long list as in a
short one:

```gdscript title=a_followed_list/a_followed_list.spite entry
uses console = Console()

func AFollowedList() {
    var shelf = Shelf()
    var lamp = Lamp()
    lamp.name = "lamp"
    shelf.items.append(lamp)
    var pot = Lamp()
    pot.name = "pot"
    shelf.items.insert(0, pot)
    show(shelf)
    shelf.items.remove_at(1)
    show(shelf)
    console.print(lamp.tree_node.parent === shelf)
}

func show(shelf: Shelf) {
    var placed = shelf.tree_node.find_direct_children(Lamp)
    var names = placed.map_name()
    var shown = names.join(", ")
    console.print(shown)
}
```
```gdscript title=a_followed_list/shelf.spite
var items = List<Lamp>()

func Shelf() {
    {items}
}
```
```gdscript title=a_followed_list/lamp.spite
var name = ""
```
```output
pot, lamp
pot
false
```

- It can be any list that a brace can follow: an attribute, one of another object, as in `{store.items}`, what a function returns, or `children`. It can be
  in an entry of another list: `{section.items}` in a `while` over the sections follows the list of each section.
- It can be what a list or a dictionary answers, as in `{items.filter_is_on()}`, `{items.sort_by_size()}` or `{lamps.values()}`. That is a new list each
  time, but an entry that is in the old and the new one stays where it is.
- It costs the same inside another component's tag, `<Board>{books}</Board>`, also for `insert` and `remove_at` near the end. Inside an `if` or a `while`
  the whole block runs again: the entries that stay are not touched, but each one is looked at. So it is for a class that has no
  `{children}` or writes its own `set_children` or `get_children`: it gets a new list each time.
- An entry can stand [in two lists](#an-object-in-two-lists) at once. One that is in the same list twice stands where it comes first.
- The entries have to fit where they are placed. A number, a function or another list is no entry for a tree: a child is an object of a class that you
  write. Where `children` takes texts, a list of texts or numbers is shown as text.

### An object in two lists

Two lists that are both placed may hold the same object. It is shown in both, and each place follows its own list:

```gdscript title=object_in_two_lists/object_in_two_lists.spite entry
type Piece {
    name: String
    tree_node: TreeNode<ObjectInTwoLists.Piece>
}

uses console = Console()

var desk = Shelf()
var store = Shelf()

func ObjectInTwoLists() {
    var lamp = Lamp()
    lamp.name = "lamp"
    place_twice(lamp)
    var clock = Clock()
    clock.name = "clock"
    place_twice(clock)
}

func place_twice(piece: ObjectInTwoLists.Piece) {
    desk.items = [piece]
    store.items = [piece]
    show("in both")
    store.items.clear()
    show("out of the store")
}

func show(moment: String) {
    var on_the_desk = desk.tree_node.find_direct_children(ObjectInTwoLists.Piece)
    var in_the_store = store.tree_node.find_direct_children(ObjectInTwoLists.Piece)
    var desk_names = on_the_desk.map_name()
    var store_names = in_the_store.map_name()
    console.print("{moment}: desk {desk_names}, store {store_names}")
}
```
```gdscript title=object_in_two_lists/shelf.spite
var items = List<ObjectInTwoLists.Piece>()

func Shelf() {
    {items}
}
```
```gdscript title=object_in_two_lists/lamp.spite
var name = ""
```
```gdscript title=object_in_two_lists/clock.spite
var name = ""
var tree_node: TreeNode<ObjectInTwoLists.Piece>
```
```output
in both: desk ["lamp"], store ["lamp"]
out of the store: desk ["lamp"], store []
in both: desk [], store ["clock"]
out of the store: desk ["clock"], store []
```

- **It stays one object.** After `lamp.name = "light"` both shelves show the new name, and a lookup from further up finds the lamp once for each place.
- **A class that declares a `tree_node` has one parent.** The clock stands where it was placed last. When it leaves that list, it stands
  again in the one that still holds it, at its place there.
- **Asked from the object, there is one parent too.** `lamp.tree_node.parent` and the other questions upward and beside it answer for the list it was
  placed in last, and for the other one once it has left that. Sorting a list doesn't count as placing.
- **`append_child`, `insert_child` and `remove_from_parent` move the object itself**: they take it out of all the places it has.
- **A shelf that is let go leaves its lamps to the other one.** Only the shelf a lamp was placed in last stays as long as the lamp does, since the lamp can
  still reach it.
- **The same object twice in one list** is shown once, where it comes first.

## Statements among the children

In a constructor, `if`, `while`, `switch` and `var` can stand among the children:

```gdscript piece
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

### A choice inside a choice

An `if` and `else` directly inside another is [usually an error](control_flow.md#if). Where the branches place tags it is fine:

```gdscript piece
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

## Text between tags

`<Text>Face</Text>` has one child, the text. It may have holes: `<Label>{count} items</Label>`. Line breaks and spaces in it count as one space. The
class's `children` has to take texts:

```diagnostic
'<View>' holds only text, which is one String child, and its 'children' holds 'Component', which a String does not fit: give 'View' children that take a String, or put the text in an attribute, as in 'content="..."'
```

Text beside other tags goes to the attribute `content`. A `{` or a `<` can't be written in text. Use a prop: `content="a < b"`.

### A comment among the children

There are no comments among tags, as there are none in functions. `<Label>#1</Label>` is text.

## A tree the language keeps

Everything that a tag places stands in one tree, and `tree_node` is an object's place in it. `child.tree_node.parent` is the object above. That works from
outside for every class. A class that looks around in the tree itself declares it, with the type of what the tree holds, as `Bloom`
[above](#the-children-a-tag-is-passed) does:

```gdscript piece
var tree_node: TreeNode<PassedWherePlaced.Piece>

func show() {
    var camera = tree_node.find_first_parent(Camera)
    console.print("intensity", intensity, "zoom", camera.zoom)
}
```

`Camera` and `Orbit` never look around, so they declare no `tree_node`.

- **You give it no value.** It is there before the constructor runs, and an object made by a tag already knows its `parent` then. An object made in code,
  `Lamp()`, has no parent until something places it. Writing `tree_node` is an error.
- **The type says what the tree holds.** It is a `type`, a union or one class. It is also what `parent` and the other questions answer, if you ask for nothing
  narrower. A tag that doesn't fit is an error at its line. A library names its own: `TreeNode<Shop.Component>`. There is no type for a tree of anything.
- **A `type` that lists `tree_node` is met by every class that stands in a tree** and has its other members, also by one that doesn't declare it. A class stands
  in a tree when the program places it: as a tag, in a list given to a brace, by hand with `append_child`, or by handing it over where the type is asked for. So a
  framework that asks `part.satisfies_type(Shop.Component)` finds your components, and not a class that only happens to have the same functions.
- **A class without a `tree_node` can stand in any tree** where it fits, such as a plain `Label`. One that declares `TreeNode<Stage.Piece>` stands only in a tree of
  `Stage.Piece`.
- **The object that holds the others stands in their tree.** A class with `var tree_node: TreeNode<Crate>` can't place a `Crate` under itself, by a tag, a
  brace or `append_child`, since it isn't a `Crate` and `crate.tree_node.parent` would answer it. Declare a type that both fit,
  `type Piece { tree_node: TreeNode<Shelf.Piece> }`, and `TreeNode<Shelf.Piece>` on the class.
- **A tree lives as long as its topmost object.** An object holds what stands below it, and not what is above. Of a tree whose top nobody holds any more,
  a part that you still hold goes on as the top of its own tree, and its `tree_node.parent` is `null`.

`tree_node.children()`, `tree_node.next`, `tree_node.find_all_children(Gun)` and everything else it can answer is in
[tree.md](../standard_library/documentation/tree.md), and so is how to put a tree together by hand. The answers are your objects. What you look for is a class or a
`type`, and what may be missing is a `T?`.

### A lookup read by a live piece runs again

A piece that asks the tree, for example for all lamps, runs again when the tree changes there:

```gdscript piece
var tree_node: TreeNode<Shop.Piece>

func Shelf() {
    <Lamp />
    var lamps = tree_node.find_all_children(Lamp)
    <Label count={lamps.count} />
}
```

The label counts one lamp. After `shelf.tree_node.append_child(added)` with another one, it counts two.

What it found is followed too. If the piece reads the `size` of each pod it found, a new `size` runs it as well.

#### A brace hears a move that can change what it reads

| The piece asks for | It runs again when |
|---|---|
| `parent`, `find_first_parent` | the object, or one above it, is moved |
| `children()`, `find_direct_children` | something directly below it is placed or taken out |
| `find_all_children`, `find_first_child`, `find_child_by_key`, `has_child` | anything below it is placed, moved or taken out |
| `index`, `siblings()`, `next`, `previous` | the object or one above it is moved, or something beside it changes |

One move runs a piece once. Moving a branch that no piece looks at costs the same however large it is.

### Placement is proven while compiling

The compiler sees where each tag stands. Every `Bloom` above ends up inside a `Camera`, so its `tree_node.find_first_parent(Camera)` is a `Camera` and not a
`Camera?`, and needs no check. A `Bloom` written elsewhere is an error:

```text
'Bloom' is placed here with no Camera above it, and Bloom.show reads tree_node.find_first_parent(Camera)
```

It stays a `Camera?` where the place is only known while the program runs: when objects are also placed or copied by code, when the tag is in a live block, and
while the object is still being made, for example in its constructor.

## What a brace follows

The rest of this page is for looking things up. This part goes through what a brace can read, and the next one through when it runs.

### A local given again

The local is made anew first, with all the lines that gave it its value:

```gdscript piece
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

```gdscript piece
var tree_node: TreeNode<Garden.Piece>

func get_total(): Integer {
    var pods = tree_node.find_all_children(Pod)
    return pods.sum_size()
}
```

So `<Label shown={hero.total} />` runs again when a `Pod` is placed under the hero, moved or taken out, and when the `size` of one of them is written.

The function has to do nothing but read. If it also writes something, uses a singleton or makes tags, the piece runs again at every write of a public attribute
of the hero, and the compiler [tells you](#a-read-the-compiler-cannot-follow).

### A call reads what its function reads

`title={describe()}` runs again when anything is written that `describe` reads, or a function that it calls. A
[getter](functions_and_operators.md#a-value-worked-out-from-the-object-is-a-getter) counts as such a call.

### A local is followed by what it holds

Inside a function that a brace calls, a local is followed by the object it held the last time:

```gdscript piece
var items = List<Item>()
var chosen = 0

func Board() {
    <Panel title={name_at(chosen)} />
}

func name_at(index: Integer): String {
    var found = items[index]
    fallback found
    return found.name
}
```

An answer of the class's own getter is followed the same way: in `return chosen_item.name`, with `func get_chosen_item(): Item?`, a new name
for that item runs the piece.

A local that names a path, such as `var pods = hero.pods`, counts as that path. One that is given a value several times is followed by each of them.

`board.chosen = 1` runs the piece. While `chosen` is 1, so does a new name for that item. New names for other items don't.

### A chain that may be missing

Objects on the way may be `null`. While `hero` is `null`, a piece that reads `hero.life.points` waits for a hero. When there is one, it follows it, and when it
goes, it lets go of it.

### An object held as a type

The same works when `hero` is held as a `type`. The compiler knows every class of the program that is given to it, and follows the ones that are. A class of the
standard library can't tell when it is written, so the compiler notes it:

```text
shelf.spite: note: a brace reads through a 'Named', and the compiler cannot hear a write to a 'File' given to it: it does not run again when that object is written
```

### A list in a class with a generic

An object of a class with a `generic` is followed like any other. With `var grid = Grid<Lamp>()`, `{grid.items}` places the lamps of the grid and follows
their list, and `{grid.items.first.name}` follows that name:

```gdscript piece
generic $item_type

var items = List<$item_type>()
```

### A list a brace reads

`items.count`, `items[0]` and `prices["tea"]` follow the list or dictionary, whoever changes it. A list that is stored where the compiler can't follow it,
such as inside another list, may make the piece run more often than needed, and never too seldom.

### A list read item by item

A piece follows the items that it reads, and no others:

```gdscript piece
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

### A read the compiler cannot follow

Some reads can't be followed, such as an attribute of what a call returns, `pick().name`. The piece then runs again whenever any attribute of the component
is written, and the compiler tells you:

```text
slot.spite:6: note: '{pick().name}' reads 'pick().name', which the compiler cannot follow while compiling, so it runs again whenever an attribute of 'Slot' is written
```

It is the same for a function kept in an attribute. For an object held as a union, or one of a class of the standard library that is no list or dictionary, the note
says that its writes are not heard. When a function of another object does more than read, the note names it:

```text
board.spite: note: a brace of 'Board' reads 'counter.asked', and the compiler cannot follow everything its function reads: it may not run again when something only that function reads is written
```

## When a piece runs

A piece runs inside the write that it hears.

### A write has run its pieces by the next line

There is no frame to wait for. After `slot.count = 2`, the next line already sees the panel's new title. Ten new values run the piece ten times, except in a
loop where nobody could tell the difference. There it runs once, after the loop.

### A write that changes nothing runs nothing

Writing the value that an attribute already has runs no piece, however you reached the object: `slot.count = 2` a second time, or
`slots[0].count = 2` through the item of a list. Numbers, texts, `Boolean`s and enums are compared by value. An object counts as the same only when it
is the very same object, so a new object is a change even when its contents are equal: `blow.spot = Vector2(1.0, 2.0)` runs the pieces every time.

### One change runs a piece once

If a piece hears of the same change in two ways, for example through two names of one list, it still runs once. It never runs because of something that it did
itself, such as placing its own tags in a tree that it reads.

A live block of a component always finishes before it, or another live block of the same component, runs again. If placing its tags changes what one of them
reads, for example because a child calls a function that writes an attribute, that one runs right after it, with the values as they are then. So the tags stay in the order you
wrote them, and one write never runs a block twice with the same values.

### A live piece only reads

A live piece must not write to the component, since that would run it again:

```text
shelf.spite:9: error: 'if shown' is live, so it runs again whenever what it reads is written, and a live piece only reads: it writes in 'count = count + 1'. Write it in a function a handler calls, and let the piece read what it wrote
```

Its own locals, such as the counter of a loop, are fine. A function called from markup may also write into an item of a list, and whatever reads that
item draws again.

### A block that never settles stops

If a block changes what it reads itself on every run, the program stops with an error once the block has run 1000 times in a row:

```text
spite: the program stopped at overheads.spite:6 in Overheads.Overheads, site 5c0f93d1: this live block ran 1000 times in a row: a call between two of its runs below writes what it reads, and a new object is a change even when its contents are equal
```

The lines below it are the calls, the innermost first. The block stands there twice, and the write is in one of the calls between.

### A piece gives its value to the tag that stands

Working out a brace may replace the very tag that it is for, when the call in it writes something that the parent's tags depend on. So the value is worked out
first and then given to the tag that is there at that moment. If the tag is gone, nothing happens.

### A live block among the children

An `if`, `while` or `switch` with tags in it is live as a whole. When something in it or in its condition is written, it runs again, and its new tags take
the place of the old ones. The tags before and after it stay as they are, and so do the ones of its own that it makes again in the same order. A row more at the
end of a long list costs one placing.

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

```gdscript piece
var names = ["a", "b"]

func Board() {
    <Panel>
        {badge()}
    </Panel>
}

func badge(): Badge {
    return <Badge text="{names.count} names" />
}
```

After `board.names.append("c")`, the panel holds the same badge with a new text. A function that returns a list of tags works in
the same way, by `key` or in order.

Two tags in the source never share an object, not even in two branches of an `if`.

### Branches that make the same tag become one

An `if` whose branches make the same tag with one different prop would make a new object at each change. Write one tag and let a getter choose, so that
only the prop changes:

```gdscript piece
<Ui.Box position='absolute' background={box_background} />
```

```gdscript piece
func get_box_background(): Color {
    if selected {
        return _selected_fill
    }
    return _rest_fill
}
```

It is the same for a `switch` whose cases make the same tag.

A type that the tag's class declares is named through it, `Text.Tone`.

### An error in a live piece names its line

Errors and crashes in a brace name the line where you wrote it. An error elsewhere whose way goes through your tags says `the markup at shelf.spite:6`.

### A type the compiler writes is whole

You don't have to write types for the compiler's sake. `[Vector3(1.5, 2.0, 3.0)]` in a live loop works, though nothing says `Vector3<Float>`. Only where the
arguments don't show the type, as in `Vector3(width, 2.0, 3.0)`, does a local that is kept for passed children need it written.

## A lowercase tag calls a function

`<health_bar filled={health} missing={missing} />` calls `health_bar(health, missing)` of the same class. The props are the function's parameters, by
name. It is a quick way to make a small component. It takes no children.

## A number given to a prop

`<Sword attack_speed={1.2} />` needs [no name for the number](style.md#a-number-gets-a-name), since the prop is its name. In `width={146 * scale}` it
does.

## A prop says what differs from the default

If `Ui.Box` starts with `var top = 0`, then `<Ui.Box left={4} />` says it all. `top={0}` would only repeat it.

## How it is written

A tag stands on one line if it fits, otherwise with one prop on each line. One without children is `<Ui.Image />`. A text stands without braces,
`text="calm"`, and a tag that is only returned needs no name: `return <Badge text="kept" />`.

## Generated names

Crash reports and `--inspect=classes` show names that the compiler made. `view_3` is the `View` tag on line 3. No rule about names judges them.

## Positions

An error names the line of the prop or the child that it is about, also when a tag goes over many lines.

## What the compiler refuses

```text
'<health_bar>' calls 'health_bar', and this class declares no 'health_bar': declare it, or name a class to make an object
'<health_bar>' sets 'colour', and 'health_bar' has no parameter 'colour': it takes filled, missing
'<health_bar>' leaves out 'missing', a parameter of 'health_bar': set it on the tag, as in 'missing={value}'
'<health_bar>' holds children, and a lowercase tag calls 'health_bar', which takes none: build them inside 'health_bar', or name a class whose 'children' takes them
'<View>' sets 'children' and holds children: give them one way, as nested tags or as 'children={list}'
'{is_open}' is a Boolean, and a child is one entry of the children list: there is no 'condition && <Tag/>', so build the list with an 'if' and hand it as 'children={list}'
'<View>' holds children, and 'View' declares none: write 'var children = List<Stage.Piece>()' in it, naming what it takes, and '{children}' where they stand
'<View>' holds children, and 'View' never uses them: write '{children}' in its constructor, where they stand
'<View>' holds children, and the 'children' of 'View' is no list: declare it as 'var children = List<Stage.Piece>()', naming what it takes
'{children}' places what the tag of 'View' holds, and 'View' declares no 'children': write 'var children = List<Stage.Piece>()', naming what it takes
'{children}' stands in two places at once, and an object stands in one: keep one of them, or put them in the two branches of an 'if'
a tag stands only after 'return' or 'var name =', which it is built before: build it into a local there and pass the local
'<Note>' stands on its own line in 'show', and only a constructor that takes no arguments attaches a tag written there: write it in 'Inventory()', or after 'return' or 'var name ='
```
