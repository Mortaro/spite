# How tags become plain Spite

[markup.md](../../documentation/markup.md) in the language's documentation says what tags do. This page says how the compiler does it, for reading what
`--inspect=classes` prints and for changing the code.

There is one idea behind it. A file with tags is rewritten into a file without tags, right after it was read. The rest of the compiler never sees a tag.
Everything a tag can do is therefore something that you could write by hand, and each part below is a private attribute or function added to the
component's own class.

The code is in `compiler/compiler/desugaring/written/tags/`, one of the [forms that become plain Spite](desugaring.md). What the parser, the rules and
the printers need of tags too is in `compiler/compiler/abstract_syntax_tree/markup/`:

| File | Its work |
|---|---|
| `tags.spite`, `desugarer.spite` | goes through the file and replaces each tag |
| `children.spite`, `text_holes.spite`, `visible_types.spite` | what stands between two tags: other tags, text, lists, statements |
| `live_pieces.spite`, `held_reads.spite` | what a brace reads, and the function that runs it again |
| `live_pieces.spite`, `item_reads.spite` | an `if`, `while` or `switch` with tags in it |
| `taken_sites.spite` | taking back the objects of the last run |
| `tree_placing.spite` | the place in the tree that a tag gives its object, and the children passed to a component |
| `reported/following.spite` | the function that hands on one change of a passed list |
| `reload_members.spite`, `reported/dispatch.spite` | what a build with hot reload adds |
| `source_lines.spite` | which line of your file each generated statement belongs to |

`compiler/compiler/symbols/desugared_files.spite` runs this for every file. Once every class is read, `compiler/compiler/symbols/live/` adds what a class needs so that others can
watch it:

| File | Its work |
|---|---|
| `watches.spite` | the observers of the classes that are read, and the functions that watch them |
| `listening_start.spite` | where a constructor begins to listen for a piece: right after the piece stands, so a change further down in it is heard |
| `watch.spite`, `chain_path.spite` | one object at the end of a chain, with every step that may be missing |
| `holds.spite`, `holder.spite` | what a local holds, compared place by place with the last run; items are remembered in a `List<Item?>`, so no change to it can undo a proof about a `List<Item>` of the program |
| `reads.spite` | what a function of another object reads, and whether it does more than that |
| `operations.spite` | what an operation of a list reads of its items, taken from the library's own declarations |
| `nodes.spite`, `reach.spite` | what a lookup in a tree answers, and which moves can change that, taken from the lookup's own body |
| `types.spite`, `names.spite`, `name.spite` | an object read through a `type`, and what a written name stands for |
| `texts.spite` | an object shown as text |

## A brace that runs again

For

```gdscript piece
func Slot() {
    var shown = "{label} x{count}"
    <Panel title={shown} />
}
```

the class gets

- `_live_panel_7`, an attribute that keeps the panel,
- `_live_0()`, a function that makes `shown` again and assigns `title`,
- a call of `_live_0()` at the end of `set_label` and `set_count`. A setter that the class doesn't have is written.

These calls run only when the write changed something. The builder puts them in an `if` (`building/renewals.spite`), so the text of the setter, as
`--inspect=classes` shows it, holds only the store and the calls. A setter the compiler wrote compares the attribute with the value before it stores it. One the
class wrote may store something else, so there the value before is kept and compared with the one after; if the class also writes a getter that does more
than answer the attribute, the calls always run.

Every value that a brace reads has to be followed to the place where it is written:

- **An attribute of another object.** The class of that object gets a private `_jsx_writes`, an `Observer<String>`, and its setters tell it the name of
  what was written. `_live_watching_0()` runs after the piece and subscribes to the object it reads now, if it is another one than before. Only classes
  that some brace reads get this.
- **A list or a dictionary.** The piece uses its `subscribe`. The compiler follows the list through the program to know which changes can reach a piece.
  If it loses track, every list of that type counts.
- **A function of the class.** What it reads is read as if it stood in the brace.
- **A local inside such a function.** It is watched while the piece runs, and what was watched before is let go.

What can't be followed makes the piece run on every write of the component, with a note that names the read.

## A block with tags

An `if`, `while` or `switch` with tags becomes a function `_live_<n>()` as well. It knows where its tags stand among the children of their parent. When it
runs again, it takes out the tags of its last run and puts the new ones in the same place.

While it runs, `_live_placing` is true. A block of the same object that is told meanwhile only sets its `_live_waits_<n>`, and `_live_wake()` runs the
waiting ones, in the order they are written, when the running one is done. A setter whose attribute a block reads calls `_live_told_<name>()`: it marks every block that
reads the attribute as waiting and then runs those that still wait, so a block that ran in between doesn't run twice.
Every run that `_live_wake()` starts stands inside the one before it, so `_live_runs_in_a_row` counts them. Only a block that is told while it runs asks for
the count: at 1000 the program stops, right inside the write.
A crash that leaves the program running can leave `_live_placing` true, so a reload sets it back (`_live_starts_over()`) before it runs the pieces.

Among the children passed to another component, it makes a new list out of the one that was passed and its own part, and hands that over. So the
component's setter sees every change. Only a list in a brace [changes the list that was passed itself](#a-change-of-a-list-hands-on-only-what-it-changed).

## Taking an object back

A tag that runs again looks for the object it made the last time. In a function that a brace calls, the tag can't know which brace that was, so it asks
`Spite.Taking`, a singleton to which each piece says when it starts and when it ends. The objects of the last run are in `_taken_<tag>`, a
`Spite.Taken<T>`. Both classes are ordinary Spite in `standard_library/common/spite/`.

A tag with a `key` looks for the same `key`. Others take the next object, from the end of a list that is turned around before the run, so taking one
moves nothing.

## The tree

Every class whose objects a tag places has a `_tree_place: Spite.Tree.Place`, in which its parent, its children and who listens to it are kept. It is made
with the object, before the constructor runs, and it already knows the place above. `tree_node` is only a typed look at it: `child.tree_node.parent` reads the
place, so a class that declares no `tree_node` pays for no `TreeNode`.

Children written inside another component's tag are made by the class that writes them and gathered in a list, `panel_6_children`, which is assigned to the
tag's `children` once. `{children}` is a brace that reads a list like any other: when it runs, `Spite.Tree.Gathering.put()` keeps
the longest run of entries that already stand in the new order, and only the others are taken out and put in.

What a list holds stands in the tree too: `note_what_the_list_holds` gives its class a place as a tag would, and for a union or a `type` each class it can
be. `validators/high_intermediary_representation/tree_placement` refuses what is no object of a class of the program.

That each such lookup as `find_first_parent(Camera)` finds something is proven in `compiler/compiler/proofs/placed_lookups`
([proofs.md](proofs.md)).

### A change of a list places only what it changed

A brace that shows a list as it is (`{items}`, `{shelf.items}`) keeps the change its list tells in `_live_moved_<n>` while it runs, gives the one entry
that moved to its `Spite.Tree.Gathering`, and asks `put(index, count)` with the entry's place in the list and how many the list holds now. `put()` puts in or
takes out that entry and answers `true`, or answers `false`, and then the brace gathers every entry. `put(-1, -1)` ends a run, whatever the brace holds.

The place in the tree is counted from the end of the children, so nothing before it is looked at. `put()` only follows a change while the tree still shows the
list as the last run left it. The place above keeps that in `_mirrored`: how many entries stand for the brace. It is forgotten when anything else is put
among the children or takes one of them out, and never kept when an object stands twice in the list. Then, and for every other change, the brace runs whole.

The entry comes through `add_child()`, as every entry of a whole run does. Handed over as an argument of its own, it would count as linked by the object that
was just made, and `Place.parent` would no longer be
[a back reference](proofs.md#a-back-reference-is-picked-from-how-the-program-links-its-objects).

### An object in two lists

An object has one `Spite.Tree.Place`, `_tree_place`, and it stands in the list where the object was placed last. When a brace or a tag
places an object that already stands for another brace or tag, `Place._leave_a_second()` puts a second place with the same owner where it stood, and the
object's own place moves on. When that place is taken out, it goes back to where the latest second stands (`_stand_where_it_was()`). So for an object in one list nothing is made, and `parent` answers without a search. Its place is 40 bytes larger, the back word below included.

- `children` holds every place below, seconds included. `shown_children` leaves out the ones that aren't shown, and is the same list while there is no second.
- `_elsewhere`, a `Spite.Tree.Elsewhere`, finds an object's seconds in the order they were left.
- Only the place above holds a second. `Elsewhere` keeps a function of each one, held [as an observer holds its
  readers](proofs.md#a-function-subscribed-to-an-observer-holds-its-owner-back): without a count, through a back word in the place. So a shelf that is let go is freed, though the object lives on
  in another list. `_tree_place` does keep what stands above it, [as in one list](proofs.md#a-held-node-keeps-the-whole-way-up).
- What stands below the object stands below `_tree_place` only. `shown_children` of a second asks `main()` for it, and a change there is told upward through
  `_elsewhere` as well (`_reached_elsewhere()`). The functions that tell call each other in no ring, or a program
  [that hears no move](optimizations.md#a-move-in-a-tree-nobody-hears-walks-nothing) would keep them.
- A class that declares a `tree_node` tells its place so (`_has_one_parent`), and its seconds aren't shown.
- A second is known by its `spot`, as every entry of a brace is. `_index_of()` starts where the last one was found (`SecondsBelow`), so moving or clearing a whole
  list looks at each entry once.
- A place written by hand (`append_child`, spot 0) never gets a second: the object leaves all the places it has.
- A brace that reorders its list takes entries out and puts them back. An object that stands elsewhere too is set aside meanwhile (`_set_aside`), so a new order
  doesn't count as placing it last. A reload does the same with the seconds that aren't shown (`set_the_hidden_aside`).

### A change of a list hands on only what it changed

A list placed inside another component's tag, `<Board>{books}</Board>`, is passed on as a part of the board's `children`. So the brace of the class that
writes the tag doesn't touch the tree: `_live_follows_<n>()` makes the change that `books` told in `children` too, one entry in or out at its place there. The
board's own `{children}` hears that and places one entry, [as above](#a-change-of-a-list-places-only-what-it-changed). A brace that passes its `children` on to a
third component does the same.

It hands a change on only when `books` holds one entry more or less than after the last run, and, before it takes one out, when that very entry stands at its
place. Otherwise, and for every change that is no `append`, `insert` or `remove_at`, the brace runs whole and `children` gets a new list.

`_live_<n>()` then calls the board's `_children_moved()`. It is empty until a piece of a third class reads the board's `children`: then it tells that they
were written, as the setter does.

It always runs whole when the class of the tag has no `{children}`, or writes a `get_children` or a `set_children` of its own, which has to see every change
as a new list. So it does for texts, numbers and enums, also in a union: a value can't be told from another by what object it is. The desugar asks both of the
other classes (`BraceTypes.takes_whole_lists`, `may_be_a_value`).

### The type of a list in a brace

A file is desugared before any type is resolved, yet a brace with a list is written out differently from one with an object. So
[brace_types.spite](../compiler/symbols/brace_types.spite) follows the text of the brace from file to file, attribute by attribute and function by function. What a
`List` or a `Dictionary` answers is read from the library's own file by [answer_types.spite](../compiler/symbols/answer_types.spite): `$element_type` becomes the
type of the entries, and a name such as `filter_is_on` is found through the template `filter_<member>` that stands for it. A type that is still missing, as the
`$answer_type` of `map` is, is what the function returns that the call is given. A local or a parameter that says its class is asked about as if an object of
that class were made there.

An answer that it can't find is empty. The brace then counts as one with a single object, and a list in it is refused at its line.

### An object of a class with a generic

`{grid.items}` with a `Grid<Lamp>` reads a class of the program whose file still says `List<$item_type>`. [filled_classes.spite](../compiler/symbols/live/filled_classes.spite)
is the one place that answers for such an object: it reads the class's own file and puts the types given in the place of its `generic` names. The brace asks it
for the type of the list, and the watch asks it for the file that learns to tell its writes, so `grid.items = other` and `shelf.grid = other` are heard too.

### A list that a called function places

`{board()}` runs again when what `board` reads is written, so the reads of that function belong to the brace. Its locals don't: `{given}` inside it is a list or
not by what `given` is there, and not by what the constructor calls `given`. So while the reads of a called function are gathered, the type of its braces is
asked with its own locals in sight.

## Builds with hot reload

A reload has to find the running objects again when tags were added or moved, so a build with `--hot-reload` or a REPL names each tag by its path among
the tags and not by its line, and keeps every brace as a piece, even one that reads nothing. The symbol table hands these differences to the desugarer as a
set of settings ([architecture.md](architecture.md#markup-is-given-its-live-hooks-by-the-build)). How a reload runs a constructor again is in
[hot_reload.md](hot_reload.md#a-reload-that-changes-the-tags).
