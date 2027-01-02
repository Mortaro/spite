# Programs: the entry and settings

A program is a folder, and it starts with the file named after the folder: `game/game.spite`, the class `Game`. Running the program
makes one `Game`, so the constructor is the program. When it returns, the program ends with exit code `0`.

```bash
cd game
spite
```

Every other `.spite` file in the folder is another class of the program, and every folder in it is a class too
([classes_and_files.md](classes_and_files.md#a-folder-is-a-class)). This page is about what a program is started with: its
settings, the options it is built with, the standard library, and files carried inside the executable.

## The entry constructor takes no arguments

The command line isn't handed to the entry class. A program reads it by name, wherever it needs it:

| Read it with | What it holds |
|---|---|
| `Environment()` | the settings of this run, which the program declares ([below](#run-time-settings-environment)) |
| `Build()` | what was decided when the program was compiled ([below](#compile-time-settings-build)) |

```gdscript title=entry_arguments_error/entry_arguments_error.spite entry error
uses console = Console()

func EntryArgumentsError(name: String) {
    console.print(name)
}
```
```diagnostic
is the entry constructor, and it takes no arguments
```

The entry class can't have `generic` lines, since nobody is there to fill them in. Like in any constructor, `fallback` isn't
allowed. When the constructor grows, split it into functions, and it reads like a table of contents.

### A program that never runs anything

Only the constructor starts a program. A function called `main` doesn't, so a program without a constructor is an error:

```gdscript title=turns/turns.spite entry error
uses console = Console()

func main() {
    console.print("never shown")
}
```
```diagnostic
nothing in this program ever runs: a program runs by constructing its class, and 'Turns' has no constructor
```

You need no constructor when an attribute starts the work, as in `var level = Level()`, or when the folder is only loaded by other
programs. `--validate-unreached` and `--repl` never ask for one.

## Asked to close

A program with a window learns from it that somebody wants it to end ([window](../standard_library/documentation/window.md)). Any other
program asks `program.is_asked_to_close`. It is `false` until somebody asks: Ctrl+C or Ctrl+Break, closing the console, logging off or
shutting down on Windows, and `SIGINT`, `SIGTERM` or `SIGHUP` on Linux. So a server finishes what it was doing and saves first:

```gdscript title=server/server.spite entry
uses console = Console()
uses program = Program()

var served = 0

func Server() {
    while not program.is_asked_to_close and served < 3 {
        served = served + 1
        var pause = Duration(10, 'milliseconds')
        program.sleep(pause)
    }
    console.print("served", served, "and saved")
}
```
```output
served 3 and saved
```

- From the first time a program reads it, the program hears the ask. A program that never reads it ends at once, as before, and carries
  nothing of this.
- In a release build, `program.sleep` ends as soon as the program is asked, and doesn't wait at all once it was asked, so the loop sees it at
  once. A development build, and a program that starts work of its own, still sleep to the end, so keep each sleep short. Reading a line from
  the console and waiting for a connection go on waiting.
- A second ask ends the program at once, so a program that hangs can still be stopped.
- A program that started another asks it with [`process.ask_to_close()`](../standard_library/documentation/processes.md#a-process-you-started).
- On Windows, the system ends a program a few seconds after its console was closed, or when somebody logs off or shuts down.

## Two kinds of settings: `Environment` and `Build`

A program has settings that are chosen when it starts, and settings that are chosen when it is compiled:

| | `Environment` | `Build` |
|---|---|---|
| Use it for | what the person who runs the program chooses: a port, a folder, a language | what makes it a different program: a client or a server, with or without your debug tools |
| You declare it in | `spite/environment.spite` | `spite/build.spite` |
| You give it to | the program: `game.exe --worker-count=4` | the compiler: `spite --serve=true` |
| Or as a variable | `WORKER_COUNT=4` | `SERVE=true` |
| An `if` on it | is asked while the program runs | leaves only the branch that holds in the program |

Both are used the same way. You declare one `var` with a default, bind the class, and read an attribute that already has the right type:

```gdscript title=spite/environment.spite
var worker_count = 1
```
```gdscript title=spite/build.spite
var serve = false
```
```gdscript title=two_settings/two_settings.spite entry build=serve:true vars=worker-count:4
uses console = Console()
uses environment = Environment()
uses build = Build()

func TwoSettings() {
    load "../spite"
    if build.serve {
        console.print("a server with", environment.worker_count + 1, "threads")
    }
}
```
```output
a server with 5 threads
```

What is given on a command line is always a text, and it is cast to the type of the setting for you. `environment.worker_count` is an
`Integer`, so you never look for a flag or turn a text into a number yourself. A value that doesn't fit is an error that says what to write.

The two files stand in a folder named `spite` **beside** your program's folder, not inside it, and the constructor loads that folder:

    repository/
        spite/
            build.spite
            environment.spite
        game/
            game.spite         func Game() { load "../spite" ... }

## Run-time settings: `Environment`

`Environment` is a class of the standard library. A program adds its own settings to it, one `var` with a default for each, in the file
`spite/environment.spite` beside the program's folder:

    program_settings/program_settings.spite    the program, which loads "../spite"
    spite/environment.spite                    its settings

```gdscript title=spite/environment.spite
var endpoint = "local"
var worker_count = 1
var verbose = false
```
```gdscript title=program_settings/program_settings.spite entry vars=endpoint:production,worker-count:4,verbose:true
uses console = Console()
uses environment = Environment()

func ProgramSettings() {
    load "../spite"
    if environment.endpoint == "production" {
        console.print("using the production endpoint")
    } else {
        console.print("using the local endpoint")
    }
    console.print("workers", environment.worker_count, "verbose", environment.verbose)
}
```
```output
using the production endpoint
workers 4 verbose true
```

This run was started with

```bash
.spite/build/program_settings.exe --endpoint=production --worker-count=4 --verbose
```

On the command line a setting is written with hyphens. One that is true or false may stand alone. Each setting takes the first value it
finds:

1. the command line of the program, `--worker-count=4`;
2. the environment, `WORKER_COUNT=4`;
3. a `.env` file, if the program loads one with `environment.load_from_file(".env")`;
4. the default.

`spite` gives the program no flags, so with `spite` use the environment: `WORKER_COUNT=4 spite`.

The default also says the type. For any other type, write it: a setting may be a value of an enum, `var mood: Mood = 'calm'`, or of any class that
[a text is cast to](classes_and_files.md#a-cast-constructor), `var paint: Color = "#ffffff"`. Wrong values never pass silently. A flag nobody declared, a word without a name or `--worker-count=many` stops the program with
exit code 1 and a line that says what to write.

Put the file in `spite/`, not beside the program's other files, where it would be a class of your own.

### A setting with a few values is an enum

Write a setting that the program compares with a few texts as an enum, in `Environment` and in `Build`. Then `--level=hihg` is an error that lists the
values, instead of a program that quietly does something else:

```gdscript title=spite/environment.spite
enum Level {
    'low'
    'high'
}

var level: Level = 'low'
```
```gdscript title=setting_with_few_values/setting_with_few_values.spite entry vars=level:high
uses console = Console()
uses environment = Environment()

func SettingWithFewValues() {
    load "../spite"
    if environment.level == 'high' {
        console.print("everything is printed")
    }
}
```
```output
everything is printed
```

A `var level = "low"` that the program only compares with texts is [healed](self_healing.md#what-it-heals) into this. A text stays one when its default is
empty, since anything may then be given, and when the program uses it as more than one of a few words. Add a value to the enum when somebody may give it and
nothing compares with it.

### A setting goes through its setter

A setting comes from outside the program. If `spite/environment.spite` has a
[setter](functions_and_operators.md#settergetter-interception) for it, the value that was read goes through the setter, as when the program assigns it:

```gdscript title=spite/environment.spite
var most_workers = 8
var worker_count = 1

func set_worker_count(value: Integer) {
    attributes["worker_count"].value = value.clamp(1, most_workers)
}
```
```gdscript title=setting_in_bounds/setting_in_bounds.spite entry vars=worker-count:500,most-workers:16
uses console = Console()
uses environment = Environment()

func SettingInBounds() {
    load "../spite"
    console.print(environment.worker_count, "of", environment.most_workers)
}
```
```output
16 of 16
```

- Settings are written in the order they are declared. `most_workers` stands above `worker_count`, so the setter sees the 16 that was given.
- A setting nobody gives keeps its default, and its setter doesn't run.
- A value of the wrong type stops the program before the setter runs, with the line that says what to write.
- `load_from_file` reads every setting again, so the setters run again for those that were given.

### A `.env` file

```gdscript title=spite/environment.spite
var verbose = false
```
```gdscript title=settings_in_a_file/settings_in_a_file.spite entry
uses console = Console()
uses environment = Environment()

func SettingsInAFile() {
    load "../spite"
    var loaded = environment.load_from_file(".env")
    if not loaded {
        console.print("no .env here, so the command line, the environment and the defaults decide")
    }
    console.print("verbose", environment.verbose)
}
```
```output
no .env here, so the command line, the environment and the defaults decide
verbose false
```

The file holds lines like `VERBOSE=true`. Blank lines and lines starting with `#` are skipped. A name that is no setting is reported and
skipped.

### One set of names

`Environment` and the program's `Build` may not have a setting of the same name, because one command line can hold both:

```gdscript title=spite/environment.spite
var workers = List<String>()
```
```gdscript title=setting_type_error/setting_type_error.spite entry error
uses console = Console()
uses environment = Environment()

func SettingTypeError() {
    load "../spite"
    console.print(environment.workers)
}
```
```diagnostic
so it is declared with a default, and its type is one a text converts to
```

A setting may have the name of an option of the compiler. `--release` given to `spite` and `--release` given to your program are different
things.

## Compile-time settings: `Build`

`Environment` is read when the program runs. `Build` is decided when it is compiled, and its values are written into the program as
constants. A program adds its own in `spite/build.spite`, in the same folder as `environment.spite`:

```gdscript title=spite/build.spite
var serve = false
```
```gdscript title=spite/environment.spite
var name = "client"
```
```gdscript title=build_settings/build_settings.spite entry build=serve:true vars=name:tester
uses console = Console()
uses build = Build()
uses environment = Environment()

func BuildSettings() {
    load "../spite"
    if build.serve {
        console.print("serving as", environment.name)
    } else {
        console.print("this branch is not in the build")
    }
}
```
```output
serving as tester
```

This is `spite --serve=true`, with `NAME=tester` in the environment. Since `build.serve` is `true` in this build, the `else` isn't in the
executable at all.

A field of `Build` takes the first value it finds: the flag, the environment (`SERVE=true`), a `.env` file in the program's folder, the
default.

A field may have every type a setting of `Environment` may have, and a text becomes its value the same way:

| Type | In `spite/build.spite` | Given |
|---|---|---|
| `Boolean` | `var serve = false` | `--serve` or `--serve=true` |
| any number | `var workers = 1` | `--workers=4` |
| `String` | `var name = "client"` | `--name=server` |
| an enum | `var mood: Mood = 'calm'` | `--mood=angry` |
| a class [a text converts to](classes_and_files.md#a-cast-constructor) | `var paint: Color = "#ffffff"` | `--paint=#ff0000` |

```gdscript title=spite/build.spite
enum Mood {
    'calm'
    'angry'
}

var mood: Mood = 'calm'
var paint: Color = "#ffffff"
```
```gdscript title=build_types/build_types.spite entry build=mood:angry,paint:#ff0000
uses console = Console()
uses build = Build()

func BuildTypes() {
    load "../spite"
    switch build.mood {
        'calm': console.print("not in this build")
        'angry': console.print("angry, with this much green:", build.paint.green)
    }
}
```
```output
angry, with this much green: 0
```

A field may also be `null` until somebody gives a value: `var limit: Integer? = null` and `--limit=4`. A setting of `Environment` can't.

An `if` or a `switch` on an enum keeps one branch, as on a `Boolean`. A value that doesn't fit is an error that says what to write, wherever
it was given:

```gdscript title=spite/build.spite
enum Mood {
    'calm'
    'angry'
}

var mood: Mood = 'calm'
```
```gdscript title=build_wrong_value/build_wrong_value.spite entry error build=mood:furious
uses console = Console()
uses build = Build()

func BuildWrongValue() {
    load "../spite"
    console.print(build.mood)
}
```
```diagnostic
the setting Build.mood was given 'furious', which is not one of its values: calm, angry
```

A flag that names no field is an error too:

```gdscript title=unknown_flag_error/unknown_flag_error.spite entry error build=verbos:true
uses console = Console()

func UnknownFlagError() {
    console.print("never built")
}
```
```diagnostic
'--verbos' is not a compiler option, and this program's Build declares no 'verbos'
```

What to know about the fields:

- **Every option of the compiler is a field too** ([compiler.md](compiler.md#build-options)), so `spite/build.spite` can change its default.
  `var optimization_report = ".spite/report.md"` writes the report on every build. Such a default has to be written out: `true`, a number or
  a text.
- **Your own fields** may also be worked out from literals or from another field: `var seconds: Integer = 2 * 60`.
- **`target_operating_system`** is only set by its flag. `operating_system` and `program` are only read.
- **What a flag asks of one compile**, such as `--validate-unreached`, isn't what the program reads: `build.validate_unreached` is the default.
- **A package may add fields** in a `spite/build.spite` of its own ([packages.md](packages.md#a-package-declares-its-own-build-fields)).
  It should name them after itself:

```gdscript title=build_over_package/engine/spite/build.spite
var engine_plugins_folder = "plugins"
var engine_name = "forge"
```
```gdscript title=build_over_package/build_over_package.spite entry build=engine_name:ember
uses build = Build()
uses console = Console()

func BuildOverPackage() {
    load "engine"
    console.print("plugins from", build.engine_plugins_folder)
    console.print("engine", build.engine_name)
}
```
```output
plugins from plugins
engine ember
```

With hot reload, a field you change in `spite/build.spite` changes in the running program, also a `Color` or another
object. An object that you kept from the field before stays as it was: the next read of `build.paint` gives the new one.

### A client and a server from one source

One field is enough to make two programs. Each build holds only what its own branch uses:

```gdscript title=spite/build.spite
var serve = false
```
```gdscript title=arena/components/life.spite
var health = 10
```
```gdscript title=arena/components/sprite.spite
var image = "hero.png"
```
```gdscript title=arena/systems/fight.spite
func update(life: Components.Life) {
    life.health = life.health - 1
}
```
```gdscript title=arena/systems/draw.spite
uses console = Console()

func update(life: Components.Life, sprite: Components.Sprite) {
    console.print(sprite.image, life.health)
}
```
```gdscript title=arena/arena.spite entry build=serve:true
uses console = Console()
uses build = Build()

func Arena() {
    load "../spite"
    var life = Components.Life()
    if build.serve {
        var fight = Systems.Fight()
        fight.update(life)
        tell_what_it_writes(Systems.Fight)
    } else {
        var sprite = Components.Sprite()
        var draw = Systems.Draw()
        draw.update(life, sprite)
    }
}

func tell_what_it_writes(system: Class) {
    var update = system.functions["update"]
    crash update
    var written = update.writes.map_owner_class()
    written.each(tell)
}

func tell(component: Class) {
    console.print("the server sends", component.name)
}
```
```output
the server sends Life
```

`spite` makes the client and `spite --serve=true` the server. Nothing of `Draw` and `Sprite` is in the server, not even the text
`hero.png`.

A build knows only itself. If the client has to know what the server writes, let the server
[ask its own functions](reflection.md#what-a-function-reads-and-writes), as above, and tell the client when it connects.

### The operating system: `operating_system` and `target_operating_system`

`build.target_operating_system` is the system the program is built for, `'windows'` or `'linux'`, and `build.operating_system` the one
the compiler runs on. An `if` on them leaves only one branch in the program:

```gdscript title=target_system/target_system.spite entry
uses console = Console()
uses build = Build()

func TargetSystem() {
    var target = build.target_operating_system
    var known = target == 'windows' or target == 'linux'
    console.print("known system", known)
    console.print("compiled for this machine", target == build.operating_system)
}
```
```output
known system true
compiled for this machine true
```

## How a program is loaded

The compiler reads the standard library, the program's folder and the folders that its `load` lines name. Then it makes the entry
class:

```gdscript title=loaded_program/loaded_program.spite entry
uses console = Console()
uses build = Build()

func LoadedProgram() {
    var named_folder = build.program.name == "loaded_program"
    console.print("loaded from", named_folder)
    console.print("for this machine", build.target_operating_system == build.operating_system)
}
```
```output
loaded from true
for this machine true
```

Nothing hidden runs before your constructor. After it, the singletons are let go, and the program ends with exit code `0`, or the one given
to `Program().exit(code)`.

`load` is explained in [packages.md](packages.md#load-is-a-bundle-boundary). It may stand under an `if` on a `Build` field.

### The standard library needs no load

Every program has the standard library, in the form for the system it is built for.
Loading another copy of it is an error that names the flag for that, `--standard-library-path`
([compiler.md](compiler.md#where-the-standard-library-comes-from)).

## Preloaded files

`preload` puts files into the executable, so a program can be sent as one file. It is written like `load`, with a path relative to the
file it stands in. The files are read through a `Volume` with the name of their folder:

```gdscript piece
uses console = Console()
uses assets = Volume("assets")

func Game() {
    preload "assets"
    var level = assets.file("levels/first.txt")
    var text = level.read_as_string()
    crash text != null
    console.print(text)
}
```

| Written | Its volume | What the volume holds |
|---|---|---|
| `preload "levels"` | `Volume("levels")` | everything in `levels` |
| `preload "levels/first.txt"` | `Volume("levels")` | only `first.txt` |
| `preload "../tools/bin/tool.exe"` | `Volume("bin")` | only `tool.exe` |
| `preload "github.com/x/art@a3f2c91/textures"` | `Volume("textures")` | the folder `textures` at that commit |

`volume.file(path)` and `volume.directory(path)` give the same `File` and `Directory` you use for the disk. Their path says where they are,
`assets://levels/first.txt`, and you can write such a path yourself. A path without a volume always means the disk.

It knows every name in them too. A name it can work out while compiling, written as it is or put together from known
texts, must be there, in `volume.file(...)`, in `volume.directory(...)` and in a path such as `assets://levels/first.txt`:

```text
error: 'texts' holds no 'helo.txt', only 'hello.txt'
```

With several `preload`s of one volume, a name that one of them brings is there. A name only known while the program runs
is looked for then, as on the disk. A function the program never reaches is not asked.

The compiler knows what a preloaded file says, so a `crash` on its text that can only fail is an error when you build and not when a player
starts the game:

```gdscript piece
var source = shaders.file("dissolve.txt").read_as_string()
crash source != null
crash source.contains("uniform float amount")
```

It works out as much as it can in a short time. A `crash` over a very long file, or over a file on the disk, is asked when the program runs.

Volumes can only be read. Writing answers that it failed, and so does starting a process from one: write the file to the disk first.

Files whose names start with `.` are left out. The compiler refuses a path that isn't there, a volume nobody reads or nobody preloaded, two
folders that would give one volume, and a folder called like a drive or a web address (`c`, `https`).

## Configuration is a class

There is no format for configuration files. What differs between runs is a setting of `Environment`, what differs between builds one of
`Build`, and everything else is a class whose constructor sets its values. All of it is Spite, so a value can be computed, and you can
look at it in the [REPL](repl.md).

---

Next: [Values and types](values_and_types.md), the types, variables and literals a program is built from.
