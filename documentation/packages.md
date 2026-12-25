# Packages, folders, and mods

A program brings in code by loading a folder:

```gdscript
func Game() {
    load "package"
    load "../plugins/audio"
    load "github.com/example/engine@6c7dca9/core"
}
```

The third line fetches a repository from the internet, at exactly that commit. There is no import, no package manager and no file that lists your
dependencies. What a program needs is written in its `load` lines.

This page shows how folders become names, how a mod changes a class of another package, how you add to the standard library, and how pinned repositories
work.

## Folders are names

- **A loaded folder is a class**, and so is every folder and file in it. After `load "package"`, `package/engine/renderer.spite` is
  `Package.Engine.Renderer`. This works as in your program's own folder ([classes_and_files.md](classes_and_files.md#a-folder-is-a-class)).
- **You can leave the front away** when nothing nearer has that name: `Engine.Renderer()`.
- **Your own folder needs no `load`**, and neither does the standard library.
- **`load` takes a text**, on a line of its own. The path starts at the folder of the file it is written in, and is never an absolute one.
- **Any file can load**, a package's files too.
- **Folder names are `snake_case`.** Your own are renamed for you.

**Which class a name means.** From inside a class, a name is looked up from near to far: what the class declares itself, then each folder around it, then
the standard library, then the other loaded folders. The nearest one wins. A package never sees the classes of the program that loads it, so it means the
same thing wherever it is loaded.

A program or a loaded folder may be named like a class of the library. Inside a program `json`, `Json` is the program's own class and the library's is
`Spite.Json`. In a program that loads a folder `color`, `Color` is the library's class and `Color.Shade` is the class in the folder.

The entry class of a program can therefore be called `Entry`, although `Directory` in the library has something of that name:

```gdscript title=own_entry_class/entry.spite
var name = "mine"
```
```gdscript title=own_entry_class/own_entry_class.spite entry
var console = Console()

func OwnEntryClass() {
    var entry = Entry()
    console.print(entry.name)
}
```
```output
mine
```

An enum, a union or a `type` belongs to the class that declares it. Other classes write `Player.Job`
([classes_and_files.md](classes_and_files.md#naming-another-classs-union-or-type)).

## A class of its own folder is named plainly

Inside a folder, its classes are named without it. In `sidebar/editor.spite` you write `Picker()` and not `Sidebar.Picker()`. The compiler shortens the
longer form for you:

```
sidebar/editor.spite:2: fixed: 'Sidebar.Picker' is written inside the class 'Sidebar', where 'Picker' already names it; wrote 'Picker' (in Editor)
```

It stays if the short name would mean something else there.

## Monkey patching (mods)

A folder can change a class of another package. For that it holds a folder with that package's name. Here `mods/` is loaded after `package/`, and
`mods/package/monster.spite` opens `Package.Monster` again:

```gdscript title=package_demo/package/monster.spite
func describe(): String {
    return "a wild monster"
}
```
```gdscript title=package_demo/package/engine/renderer.spite
func render(): String {
    return "rendering the scene"
}
```

```gdscript title=package_demo/mods/package/monster.spite
func describe(): String {
    return "a modded monster"
}

func taunt(): String {
    return "the modded monster taunts you"
}
```
```gdscript title=package_demo/package_demo.spite entry
var console = Console()

func PackageDemo() {
    load "package"
    load "mods"
    var renderer = Engine.Renderer()
    var rendered = renderer.render()
    console.print(rendered)
    var monster = Monster()
    var description = monster.describe()
    console.print(description)
    var taunt = monster.taunt()
    console.print(taunt)
}
```
```output
rendering the scene
a modded monster
the modded monster taunts you
```

What the mod declares replaces what was there, and new names are added:

- A function keeps its parameters and what it returns. An attribute keeps its type.
- The mod's file holds only what it adds or changes.
- A file directly in `mods/`, such as `mods/monster.spite`, is a new class, `Mods.Monster`. It changes nothing.
- A mod can also change your program's classes, with a folder named like the program: `mods/game/monster.spite`.

### Replacing a loaded class

You can load a second folder with the name of a package, for example `patches/physics_3_d` beside `physics_3_d`. Both make one package:

```gdscript title=patched_world/.packages/physics_3_d/world.spite
var bodies = 0

func add_body() {
    bodies = bodies + 1
}

func describe(): String {
    return "the package's world of {bodies} bodies"
}

func gravity(): String {
    return "bodies fall"
}
```
```gdscript title=patched_world/patches/physics_3_d/world.spite
func describe(): String {
    return "the patched world of {bodies} bodies"
}
```
```gdscript title=patched_world/patched_world.spite entry
var console = Console()

func PatchedWorld() {
    load ".packages/physics_3_d"
    load "patches/physics_3_d"
    var world = Physics3D.World()
    world.add_body()
    var description = world.describe()
    console.print(description)
    var gravity = world.gravity()
    console.print(gravity)
}
```
```output
the patched world of 1 bodies
bodies fall
```

**The last load wins.** When two folders declare the same function, the one loaded later stays, without an error. The order is that of the `load` lines,
from top to bottom, and what a loaded folder loads comes right after it. So load a patch after what it patches.

If the repository keeps its classes in [a folder named like itself](#a-repositorys-folder-named-like-it), the patch has the same folders:

```gdscript title=patched_repository/.packages/kit/kit/texture.spite
var width = 2
```
```gdscript title=patched_repository/patches/kit/kit/texture.spite
func doubled(): Integer {
    return width * 2
}
```
```gdscript title=patched_repository/patched_repository.spite entry
var console = Console()

func PatchedRepository() {
    load ".packages/kit"
    load "patches"
    var texture = Kit.Texture()
    var doubled = texture.doubled()
    console.print(doubled)
}
```
```output
4
```

To see how a class ended up, use [`--final-classes`](#final-classes).

### The `spite` folder beside the program

The standard library is a package named `Spite`, so you change it the same way, from a folder named `spite`. It lies beside your program's folder, and
the entry file loads it with `load "../spite"`:

```
your_repository/
    game/
        game.spite          load "../spite"
    spite/
        string.spite        adds to String
        environment.spite   the program's settings
```

```gdscript title=spite/string.spite
func shouted(): String {
    var upper = upper_case
    return "{upper}!"
}
```
```gdscript title=reopen_string/reopen_string.spite entry
var console = Console()

func ReopenString() {
    load "../spite"
    var greeting = "hello"
    var shouted = greeting.shouted()
    console.print(shouted)
}
```
```output
HELLO!
```

- Settings of your program go into [`environment.spite`](programs.md#run-time-settings-environment), and your own functions for lists into
  [`list.spite`](collections.md#write-your-own-member-template).
- Several programs in one folder can share the `spite/` beside them.
- A package brings its own `spite/` along the same way.
- If you put `spite/` inside the program's folder, the compiler moves it out and adds the `load`. Where it can't, the error says what to do.
- A program can't be named `spite`.

Each operating system's part of the library works like this too ([foreign_libraries.md](foreign_libraries.md#each-operating-system-reopens-what-it-changes)).

### Reopening an enum replaces it

An enum is replaced as a whole. To add a value, write all of them, in the order you want:

```gdscript title=phase_mod/engine/schedule.spite
enum Phase {
    'update'
    'render'
}

var console = Console()

func run_every_phase() {
    Phase.values.each(run_phase)
}

func run_phase(phase: Phase) {
    console.print("running", phase)
}
```
```gdscript title=phase_mod/mods/engine/schedule.spite
enum Phase {
    'input'
    'update'
    'render'
}
```
```gdscript title=phase_mod/phase_mod.spite entry
func PhaseMod() {
    load "engine"
    load "mods"
    var schedule = Schedule()
    schedule.run_every_phase()
}
```
```output
running input
running update
running render
```

A value you leave out is gone, and code that still uses it doesn't compile. So one declaration always shows the whole enum.

## The `Spite` class holds the library

`String` is short for `Spite.String`, and so for every class of the library. `Spite` is where a name is looked up last, so a class of yours with the same
name wins:

```gdscript title=nearest_class_wins/color.spite
var red = 200
```
```gdscript title=nearest_class_wins/nearest_class_wins.spite entry
var console = Console()

func NearestClassWins() {
    var mine = Color()
    var theirs = Spite.Color(0.0, 0.5, 1.0, 1.0)
    var kind: Class = NearestClassWins
    console.print(mine.red)
    console.print(theirs.green)
    console.print(kind.name_with_outer_classes)
    console.print(theirs.class.name_with_outer_classes)
}
```
```output
200
0.5
NearestClassWins
Spite.Color
```

What the compiler writes itself always means the library's class: `1..3` is its `Range`, and a class of yours named `Boolean`, `String` or `List` is a tag like any
other. In a class of yours named `Boolean`, a comparison still answers the library's, so an `equals` there is declared
`func equals(other: Boolean): Spite.Boolean`.

## The `Spite` class is reserved

You can add functions to the library's classes, the ones for [reflection](reflection.md) included:

```gdscript title=spite/class.spite
func dotted_name(): String {
    if _outer_class {
        return "{_outer_class.name_with_outer_classes}.{_name}"
    }
    return _name
}
```
```gdscript title=reopen_spite_class/reopen_spite_class.spite entry
var console = Console()

func ReopenSpiteClass() {
    load "../spite"
    var console_class_name = console.class.dotted_name()
    console.print(console_class_name)
}
```
```output
Console
```

In a class for reflection you can't replace a function that is already there:

```gdscript title=spite/class.spite
func is_singleton(): Boolean {
    return true
}
```
```gdscript title=reopened_reflection_function/reopened_reflection_function.spite entry error
var console = Console()

func ReopenedReflectionFunction() {
    load "../spite"
    console.print(console.class.is_singleton)
}
```
```diagnostic
'is_singleton' is a reflection function of Spite.Class, and reflection functions cannot be replaced: a reopening may add functions of its own, so give this one a name the reflection class does not have
```

You can't add a new class to `Spite`. It belongs into a folder of your own.

A few classes under the library can't be named at all, such as `Spite.Internal`. The error names what to use in its place, for example a `Buffer` for
bytes.

## `load` is a bundle boundary

`load` is read while compiling. Nothing happens on that line when the program runs, and nothing is loaded later.

It can stand under an `if`, as long as the condition only uses [`Build`](programs.md#compile-time-settings-build) and values written in the code:

```gdscript
var build = Build()

func Engine() {
    if build.target_operating_system == "windows" {
        load "../plugins/windows_renderer"
    }
}
```

A condition that the compiler can't decide is an error, and so is a `load` inside a `while` or a `switch`.

Loading a folder twice loads it once. Loading a folder that is inside another loaded one is an error, since its classes are already there.

If a package needs to know something from your program, such as where its files are, it calls a function that you declare in your `spite/build.spite`.

### A loaded package is read as far as it is used

Files of a package that nothing names are not compiled, and a mistake in them doesn't stop your build. `--validate-unreached` looks at all of them.

A `load` of a package from which you use nothing is removed.

## A package declares its own `Build` fields

A package can have settings of its own. It declares them in its `spite/build.spite`, for example `var assets_cooked = false`. You set them like your own:
with `--assets-cooked`, with `ASSETS_COOKED=true`, or in `.env`.

Name such a setting after the package. Two packages that both declare `debug` would share it.

## A package is fixed by its own compile

The compiler [fixes and formats](style.md) the files of your program, and never those of a package. A mistake there is an error, with the package's file
and line. To fix it, compile the package itself: run `spite --validate-unreached` in its folder.

So your build never changes a file that somebody else uses as well, and what is right in a package doesn't depend on who loads it. For example, a check
that isn't needed in your program stays in a package without an error, since another program may need it.
A local made only to be checked, such as `var last = numbers.last`, stays there too when a call stands between it and where it is read.

### A file of the program's repository is grouped by its compile

If a folder you load is in the same git repository as your program, it is yours, so its declarations are put
[in order](style.md#a-file-is-ordered) as well. A small test program can so keep the sources it loads in shape. Files outside of your repository are never
refused because of their order.

## Why a dependency is a line in `load`

In many languages, setting up a project is a subject of its own: build files, lock files, registries, and the tools for them. Here a dependency is an
address and a commit, and compiling fetches it. There is no index that everything depends on and nothing else to learn.

## Loading a repository pinned to a commit

The form is `<repository>@<commit>/<folder>`. The folder is optional. Without one, the repository's top folder is loaded:

```gdscript
func Game() {
    load "github.com/example/engine@6c7dca9/core"
    load "../audio@b41e0d2/plugins/ogg_plugin"
}
```

- **The repository** is an address on the internet, or a path to one on your disk that starts with `./` or `../`. It has to be the repository's own top
  folder.
- **The commit** has 7 to 40 digits, as git shows them. A branch or a tag is an error, since it would move.
- **No part starts with `-`**, neither the repository, the commit nor the folder, since git would read it as an option.
- **Nothing leads out of the repository**: not the folder, nor a `load` or `preload` in its files, nor a symbolic link. A pin follows no links; each is
  written as a small text file with the place it leads to.
- **The first compile fetches it** into `.spite/git/`, using the `git` on your machine. Later ones need no network, and run no git at all.
- **Nothing that came with a program runs while it compiles.** git keeps its copy of each repository in a folder of your own user
  (`%LOCALAPPDATA%\spite\git` on Windows, `~/.cache/spite/git` elsewhere), never inside a program, and a repository on your disk is fetched
  from as from the internet: git reads its history, and none of its settings, hooks or filters run.
- **A copy is believed only when this machine wrote it.** Its record is sealed with a key that only your user on this machine holds
  (`seal.key` beside git's copies). A copy without that seal, one that came with a program, was copied from another machine or was made
  by an older compiler, is fetched again without a word. With no network the error says that the copy wasn't fetched on this machine.
- **A package fetched from the internet stays there:** it can't pin a repository on your disk or on a network share, by a path or by
  `file://`.
- **Only what you load is written**, so a small folder of a large repository stays small: the folder you name, and what its files load or link to in that
  commit. A program that asks for [`source_files`](#files-beside-a-packages-source) gets the whole repository, since it may open any file of it from there.
- **The copy can't be changed.** A file that was changed there is an error. To change a package, change its repository and pin the new commit. To fetch
  it again, delete its folder.
- **A repository on your disk isn't touched.** You can go on working in it.
- **A folder on another computer is refused**, with a commit and without: `load "file://server/share@a3f2c91"`, `load "//server/share"`.
  Compiling would contact that computer. Load the repository by its `https://` or `ssh://` address.
- **If something is wrong**, the error is on the `load` line and says what: no `git`, no such repository, commit or folder.

A package may pin others. If you publish a package, name its dependencies by their address on the internet, since a path on your disk means nothing to
others. In a package pinned from your disk, a path to another repository starts at the package's own repository and not at the copy, so it works the
same whether you build the package or a program that pins it. A `load` without a commit starts at the copy, and can't leave it.

This program loads a folder of Spite's own repository as it was at one commit:

```gdscript title=pinned_widgets/pinned_widgets.spite entry
var console = Console()

func PinnedWidgets() {
    load "../../../..@26e6476/tests/namespaces_load/package"
    var widget = Widgets.Widget("gadget", 3)
    var description = widget.describe()
    console.print(description)
}
```
```output
gadget x3
```

### Two versions of one repository

If your program and a plugin pin the same repository at different commits, both get one package:

```gdscript
func Game() {
    load "../engine@6c7dca9/core"
    load "../minimap@b41e0d2/minimap"
}
```
```gdscript
func Minimap() {
    load "../../engine@41c09e2/core"
}
```

There is one engine here, so the plugin works with the same objects as the game. What both commits declare is taken from the one
[loaded last](#replacing-a-loaded-class), here the minimap's. To decide it differently, load a folder of your own after both that declares it again.

## A repository's folder named like it

Many repositories keep their source in a folder with the name of the repository, `framework/framework/`. Load the repository, `load "../framework"`, and
leave the second name away: `framework/framework/ui/text_field.spite` is `Framework.Ui.TextField`.

## Files beside a package's source

A path such as `File("shaders/sky.spv")` starts at the folder in which the program runs, not at the package. To find files beside its own source, a class
asks where it comes from: `class.source_files` is a list of its files, and `class.source_directories` on a folder's class a list of its folders
([reflection.md](reflection.md#the-spite-classes)).

Those paths are on the machine that built the program. This is good while you develop. A program that you give to others brings its files along.

## Final classes

When several mods change a class, `--final-classes=folder` shows what came out. It writes every class as it is after all loads, and marks each function and
attribute with the file it came from. What it writes is a program that you can compile ([compiler.md](compiler.md#inspect-merged-classes)).

In there you also see functions without a body. Those are written by the compiler, such as the reading of a byte in a `Buffer`. In your own code, a
function needs a body.

---

Next: [Concurrency: waiting without colouring](concurrency.md), running work in parallel without marking functions.
