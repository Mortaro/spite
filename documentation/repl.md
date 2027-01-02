# REPL and live reload

You can talk to a Spite program while it runs, and change its code without starting it again. This page explains both.

The **REPL** is a prompt inside the running program. What you type there is ordinary Spite, and it runs in the program, with everything that the program
holds. The examples on this page use this program:

```gdscript title=repl_program/monster.spite
var name: String
var health: Integer

func Monster(new_name: String, new_health: Integer) {
    name = new_name
    health = new_health
}

func roar(): String {
    return "{name} roars!"
}

func is_alive(): Boolean {
    return health > 0
}
```
```gdscript title=repl_program/repl_program.spite entry
uses console = Console()

var player_name = "Hero"
var player_age = 20
var monsters = List<Monster>()

func ReplProgram() {
    var goblin = Monster("Goblin", 30)
    monsters.append(goblin)
    var orc = Monster("Orc", 50)
    monsters.append(orc)
    console.print("player", player_name, "age", player_age)
    var monsters_count = monsters.count
    console.print("monster count", monsters_count)
}
```
```output
player Hero age 20
monster count 2
```

Open the prompt with `spite --repl`. It starts the program, or goes into it if it already runs in this folder:

```text
spite> monsters.count
2
spite> player_name = "Aria"
spite> player_name
Aria
spite> monsters[1]
Monster { name: "Orc", health: 50 }
spite> var ogre = Monster("Ogre", 70)
spite> ogre.roar()
Ogre roars!
```

**Live reload** is on in every plain `spite`. Save a file, and the new code runs in the same program, which keeps everything that it holds.

A plain `spite` also listens for lines [from other programs](#remote---repl-port), such as your editor or a script. `--release` leaves all of this out.

Both work on Windows and on Linux. A [Linux build made on Windows](compiler.md#linux-builds) has neither. A build that can do this runs slower, so
[measure speed only with a release build](compiler.md#measure-only-a-production-build).

## Typing Spite into a running program

There are no commands to learn. To see a value, name it. To print, call `console.print`.

- **An expression** prints its value, the way `console.debug` shows it. **A statement** prints only what it prints itself.
- **The program's attributes and functions** are there by name. `program` is the program itself, so `program.player_name` is the same as `player_name`. A `var program = ...` you type takes that name for the lines after it; the bare names go on working.
  Names that start with `_` stay private.
- **A singleton** is reached by its name, as in your code: `World().entity_count()`.
- **`var` and `func` stay** for the lines after them. Declare the same name again to replace it. A `var` keeps any value, also a union, a `type` or a function:
  `var hello = greet`, then `hello("Ann")`.
- **A block** goes on over several lines until its braces close:

```text
spite> func healthy(): Integer {
...>     var total = 0
...>     var index = 0
...>     while index < monsters.count {
...>         var monster = monsters[index]
...>         total = total + monster.health
...>         index = index + 1
...>     }
...>     return total
...> }
spite> healthy()
80
```

A line obeys the same rules as your files, and a mistake is explained in the same words. A line with a mistake changes nothing:

```text
spite> console.print(monsters.count)
console.print(monsters.count): error: 'monsters.count' is called inside an argument of 'console.print': compute it first into a named 'var' and pass the name
```

Questions about the program are lines too. `Monster.attributes.count` asks [reflection](reflection.md), and `Program().live_allocations()` asks how many
objects are [in memory](memory.md).

A line that only calls one of the program's functions with written-out values, like `step(3)` or `shot("intro", 2)`, doesn't have to be compiled, so it
answers at once.

### A line waits for what it reads

A line runs between two steps of the program: when it waits, for example in `program.sleep`, or at the end of a pass of a loop. It never runs in the middle
of a step.

The program doesn't stop for a line that is still being compiled. That takes a moment, or several seconds while a save is compiled in full. The program goes on
meanwhile, and the line runs once its code is there. If a save comes first, the program prints:

```text
spite: the line waits for the save before it, and runs with the new code
```

While the constructor is still running, some attributes have no value yet. A line that reads one waits until it is set. If the constructor ends without
setting it, the line answers with an error:

```text
'snapshot' is not set yet at this point
```

### A line that crashes

Only the line stops. The program goes on, with whatever the line had changed before:

```text
spite> third()
spite: the program stopped at shop/shop.spite:12 in Shop.third, site 2b3c125e (item is null)
the line crashed, and the program goes on
spite> names.count
1
```

### Input and ending

While the prompt is open, the keyboard belongs to it. A `console.read_line()` in the program gets `null`, as if there were no more input.

To end the program, type `Program().exit(0)`, or end the input with Ctrl+Z and Enter. Ctrl+C stops it at once.

## Loading what you changed

A saved file is loaded by itself. If you don't want that, start with `spite --repl --hot-reload=false` and load a file when you are ready:

```text
spite> load "monster.spite"
rebuilt Monster
spite> ogre.roar()
Ogre roars louder!
```

The path starts at the program's folder. Objects, singletons and your `var`s stay. Until you load a file that you have saved, lines are refused, and the
answer names the file.

### A scratch pad

`spite --repl` needs no program. In a folder that holds none, it starts an empty one, which it keeps in `.spite/scratch_pad`. That is a place to try
something out:

```text
spite> 6 * 7
42
```

`load` also takes a file from anywhere else, with its whole path or a path from the folder you started in:

```text
spite> load "../games/monster.spite"
loaded ../games/monster.spite
spite> var ogre = Monster("Ogre", 70)
spite> ogre.roar()
Ogre roars!
```

Its class is there until the program ends, as if the file lay in the program's folder. `load` brings that one file, so load the classes that it uses too.
The file itself is never moved or changed. To take what you have saved in it since, load it again.

## Remote: `--repl-port`

Every plain `spite` listens on a port of your own computer. It takes the first free one from 41000 on and says which. To choose it yourself:

```bash
spite --repl-port=4000
```

Send it a line from another window, in the same folder:

```bash
spite --eval="player_name"
```

| | |
|---|---|
| `spite --eval="..."` | sends one line, prints the answer as JSON and ends |
| `spite --repl` | a prompt in the program that runs in this folder. When none runs, it starts the program |

Both find the port of this folder's program by themselves. Add `--repl-port=4000` for a program that runs elsewhere.

The lines are the ones you would type at the prompt, in the same session.

- **When the program ends.** With `--repl-port=N` or `--repl`, the program stays open after its last line until a line calls `Program().exit(0)`. Without
  them it ends as written, unless somebody is connected just then.
- **One at a time.** The program talks to one client at a time. A client that has not sent a whole first line ten seconds after the program took it is
  dropped, so a connection left open without a word never holds the port. The prompt sends an empty line as it connects.
- **There is no password.** Whoever can reach the port can run any code in your program. It listens on `127.0.0.1` only, so that is your own computer. Never
  make it reachable from elsewhere. A web page open in a browser reaches `127.0.0.1` too, so a connection that starts like a
  browser's request (`POST / HTTP/1.1`, a WebSocket handshake, a TLS handshake) is closed before any line of it runs
  ([A web page cannot ask](../compiler/documentation/hot_reload.md#a-web-page-cannot-ask)).

## The wire protocol

You send one line of text and get one line of JSON:

```text
$ spite --repl-port=4000 --eval="monsters.count"
{"ok":true,"value":"2","type":"Integer"}

$ spite --repl-port=4000 --eval="player_name = \"Aria\""
{"ok":true,"value":"","type":""}

$ spite --repl-port=4000 --eval="monstrs"
{"ok":false,"error":"monstrs: error: 'monstrs' is not a local, an attribute or a function of 'Spite.Session'"}
```

| | |
|---|---|
| `ok` | whether the line ran to its end |
| `value` | what the prompt would print |
| `type` | the class of the value |
| `error` | why it didn't run, or how it crashed |
| `continues` | `true` when the line opened a block that isn't closed yet |

A line first loads every file that was saved before it. So a tool can save a file, send a line, and be sure that the line runs with the new code. If the new
code doesn't compile, the answer is its error.

The form of the answer may change when something else is easier for programs to read.

## Live reload: `--hot-reload`

Every plain `spite` watches the program's folder and each folder that it loads. When you save a `.spite` file, the program is compiled again, and the
functions that changed are replaced while it runs:

```gdscript title=hot_counter/monster.spite
var name: String

func Monster(starting_name: String) {
    name = starting_name
}

func roar(): String {
    return "{name} roars"
}
```
```gdscript title=hot_counter/hot_counter.spite entry
uses console = Console()

var monster = Monster("Goblin")
var visits: Integer

func HotCounter() {
    visits = 1
    var welcome = greeting
    console.print(welcome)
}

func get_greeting(): String {
    return "hello, visit {visits}"
}

func monster_roar(): String {
    return monster.roar()
}
```
```output
hello, visit 1
```

```text
spite> visits = 42

# hot_counter.spite: greeting() now returns "welcome back, visit {visits}"
spite: rebuilt HotCounter
spite> greeting()
welcome back, visit 42

# monster.spite: roar() now returns "{name} roars louder"
spite: rebuilt Monster
spite> monster.roar()
Goblin roars louder
```

`visits` is still 42. Each save prints one line that says what was rebuilt, or why the save was refused. It names the classes of
your program whose functions were rebuilt, in alphabetical order. A class of the standard library is only named if its own code changed, and not when your new code is the first to
use a part of it.

A development build refuses what a release build refuses, with the same words. The difference is only in speed: it starts soon and runs slower.

### What a reload can change

| You change | What happens |
|---|---|
| the body of a function | the next call runs the new one. A call that is running ends with the old one, also one that a frame started and that waits for a timer, a file or the network |
| what a function takes or answers | code that starts after the save calls the new one. Code that still runs, such as your main loop, and a function value taken before keep calling the old one. If you also remove or retype an attribute that the old one reads or writes, the save is refused and names it |
| a new function | it can be called |
| a function that you delete | it is gone. Who still holds it as a value keeps the old code |
| an attribute's default value | new objects get it. So do objects that still have the old default, compared with `==`: `Insets(4)` reaches an object whose insets still equal `Insets(4)`, and not one whose insets the program replaced or changed |
| a class's attributes | [every object is changed](#changing-a-classs-attributes) |
| the tags of a constructor | every such component is [put together again](markup.md#a-reload-that-changes-the-tags), and keeps the parts that are still there |
| a new enum value after the others | taken |
| any other change to an enum's values | refused, since the program holds values with the old numbers |
| a default in `spite/environment.spite` | the settings are read again |
| a class of the standard library that you [reopen](packages.md#monkey-patching-mods) | everything that uses it is built again |
| nothing that runs, such as a comment | nothing is rebuilt, and the answer says so |

Only the program you work on watches its files: one started in its own folder, or in one below or above it. If you start it from anywhere else, it is a tool that you
use, and a save leaves it alone.

If a save is refused, the program goes on as it was, and the next save tries again. So it does no harm to save a file that is half finished. Where nothing
else helps, the answer says to start the program again.

### Which errors still count

An error is printed in full once. After the next save, you read what changed since:

```text
spite: combat/attack.spite changed
void: combat/attack.spite:12
combat/attack.spite:15: error: 'targets' may be missing: ...
3 errors, 2 from before: combat/arrow.spite:8, world/map.spite:40
```

`void:` names the errors that are gone. The last line always says everything that is left, or `no errors`. The answer to a line that you type or send to the port
has every error in full, also the old ones.

An [attribute that nobody reads](style.md#nothing-unused) doesn't hold up a save, because the code that reads a new one is often still to be written. It is told as an error with
its line, and the save goes in, whether the attribute is public or private. The error is gone once something reads the attribute.

Nothing is removed for it while the program runs: the next start and a release build judge it as always. A program with `--repl` or `--repl-port` isn't asked, since a line that you
type may read any attribute.

### Changing a class's attributes

When you add, remove or rename an attribute or give it another type, every object of the class is changed. An attribute with the same name and type keeps its
value, and a new one gets its default:

```text
spite> load "counter.spite"
spite> counter.total
0
```

There are two limits:

- Every object has some room to grow. When you add more attributes than fit, the save is refused and you have to start the program again.
- If a constructor does other work after its first tag, a change of its tags is refused, since that work would be done twice.

### A reload that breaks what the running code rests on

The compiler [proves things](proofs.md) about your program, for example that a value is never `null`. A change in one file can make a line in another file
wrong. Then the save is refused, and the answer names that file:

```text
spite> load "limits.spite"
gauge.spite:4: error: this value is an Integer, which may not fit in an UnsignedInteger: ...
error: the reload was refused, and the program keeps all of its code: the change to limits.spite breaks what the running code of gauge.spite was proven with, and gauge.spite did not change, so it no longer compiles as it is (the errors above): change gauge.spite to compile with it, or start the program again
```

Another such proof is that a [link back to the holder](memory.md#cycles-are-freed) doesn't have to hold its object: `team` in `Player`, while every line only
stores the team that holds the player. A save that writes `team = Team("blues")` breaks this, and the answer names the link:

```text
error: the reload was refused, and the program keeps all of its code: with this change 'team' of Player has to hold its object, and the running program stored objects there without holding them: start the program again
```

### A reload whose new code crashes

If the new code crashes right after a save, the program goes back to the old code and goes on:

```text
spite: rebuilt Greeter
spite: the program stopped at greeter.spite:4 in Greeter.greeting, site 5d0c3f41 (word is null)
spite: the new code crashed right after the reload, so the program goes on with the code it ran before: save again to reload
```

What the new code had written before it crashed stays. This works for the first pass of the loop in which the code was replaced. A crash after that ends the
program, like any crash.

### Knowing what a reload rebuilt

Some programs make things with their own code, such as pictures or sounds, and want to make them again when that code has changed. `Reload` tells them.
`generation()` is how many reloads there have been, and `rebuilt_since(generation)` names the classes that were rebuilt after that one:

```gdscript title=recooking/recooking.spite entry
uses console = Console()
uses reload = Reload()

var cooked = 0

func Recooking() {
    cook_again_if_changed()
    console.print("cooked with generation {cooked}")
}

func cook_again_if_changed() {
    var rebuilt = reload.rebuilt_since(cooked)
    if rebuilt.contains("Recooking") {
        console.print("the recipe changed: cooking again")
    }
    cooked = reload.generation()
}
```
```output
cooked with generation 0
```

In a release build nothing is ever reloaded, so the check costs nothing there.

### How it works

- A reload writes the new code into memory, and a jump to it at the start of each function that changed. A function that never changes runs without one.
- A second process, the compile server, keeps the compiled program in memory. After a save it compiles only what changed. That is why most saves are quick.
  A larger change, such as a new file or another signature, takes a full compile. The program goes on meanwhile, and says once that it does. If you save again before
  that is done, only the newest save counts.
- The new code is put in while the program waits, or at the end of a pass of a loop. Nothing is replaced in the middle of a step.
- The compiler checks the whole program after a quick swap. If it finds a mistake then, it prints it, and the new code runs on until you fix it.
- The compile server ends with the program. If you start the program again without a change, the last build is used and starts at once.
- If the compile server is gone while the program still runs, the program says so once. It goes on with the code it has, and takes no save and no typed line until you start it again.

The compiler's own pages tell the rest: [development builds](../compiler/documentation/development_builds.md) and
[hot reload](../compiler/documentation/hot_reload.md).

---

Next: [Testing](testing.md), a test is a package that crashes.
