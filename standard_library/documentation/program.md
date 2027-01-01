# `Program`

The program that is running: where it was started, how it waits and how it ends. There is one: `uses program = Program()`.

```gdscript title=short_wait/short_wait.spite entry
uses console = Console()
uses program = Program()

func ShortWait() {
    var a_moment = Duration(5, 'milliseconds')
    program.sleep(a_moment)
    var missing = program.environment("NOBODY_SET_THIS")
    console.print("waited, and the variable is", missing)
    program.exit(0)
}
```
```output
waited, and the variable is null
```

| Write | It does |
|---|---|
| `program.sleep(duration)` | waits for a [`Duration`](time.md), in whole milliseconds. Functions that run at the same time go on. 0 or less only lets those have their turn |
| `program.exit(1)` | ends the program at once. 0 says that all went well, any other number that it didn't. A program that reaches its end leaves 0 by itself. Linux only passes on 0 to 255: 300 arrives as 44 |

| Write | You get |
|---|---|
| `program.environment("HOME")` | the text of a variable of the environment, or `null` if it isn't set. It stays the text it is; where it names a place, `var home: Path? = text` makes it one, with `/`. On Linux it is `null` too if its bytes aren't text. For settings of your own, [`Environment`](#environment) is easier |
| `program.working_directory()` | the folder it was started in, where a path such as `levels/forest.txt` begins: a [`Path`](files.md#path), or `null` |
| `program.executable_path()` | the file it was started from: a [`Path`](files.md#path), or `null`. Windows may put `\\?\` before a long path; that is left out |
| `program.executable_file_name("game")` | the name with the system's program ending: `game.exe` on Windows, `game` on Linux. A name that already ends so (`game.exe`, `GAME.EXE` on Windows) is given back as it is. An empty name **stops the program** |
| `program.command_line()` | everything it was started with, in one text. Again, [`Environment`](#environment) is easier |
| `program.is_asked_to_close` | `true` once somebody asked the program to end: Ctrl+C, a closed console, `SIGTERM` ([asked to close](../../documentation/programs.md#asked-to-close)). A second ask ends it at once |
| `program.live_allocations()` | how many pieces of memory are in use |
| `program.live_bytes()` | how many bytes those are |

The two paths are written with `/` on every system, and are `null` if the system doesn't tell or if they aren't proper text. An environment variable that is set to nothing is `null` on
Windows and an empty text on Linux.

Take `live_bytes` before and after something to see what it left behind. A program that asks counts each piece of memory, which
makes it a little slower. One that never asks doesn't.

```gdscript title=where_it_runs/where_it_runs.spite entry
uses console = Console()
uses program = Program()

func WhereItRuns() {
    var folder = program.working_directory()
    var file = program.executable_path()
    crash folder
    crash file
    var line = program.command_line()
    console.print(folder.is_rooted, file.is_rooted, line.is_empty)
    var before = program.live_allocations()
    var bytes_before = program.live_bytes()
    var words = line.split(" ")
    var more = program.live_allocations() > before
    var larger = program.live_bytes() > bytes_before
    console.print(more, larger, words.is_empty)
}
```
```output
true true false
true true false
```

# `Environment`

The settings that are chosen when the program starts. You declare them, each with a value to begin with, in `spite/environment.spite`
beside the program's folder, and read them as attributes:

```gdscript title=spite/environment.spite
var port_number = 8080
var verbose = false
```
```gdscript title=chosen_port/chosen_port.spite entry vars=port-number:9000
uses console = Console()
uses environment = Environment()

func ChosenPort() {
    load "../spite"
    console.print("port", environment.port_number, "verbose", environment.verbose)
}
```
```output
port 9000 verbose false
```

This one was started with `--port-number=9000`. That is a text, and it is cast to the type of the setting: `port_number` is an `Integer`, so
you can calculate with it right away. A setting can also be a value of an enum, or of any class a text is cast to. Where else a setting can come from, which types it can have and what happens with a
wrong one is in [programs.md](../../documentation/programs.md#run-time-settings-environment).

| Write | It does |
|---|---|
| `environment.load_from_file(".env")` | also takes settings from the lines `NAME=value` of that file. `false` if it can't be read. The command line and the system's environment still win |

```gdscript title=spite/environment.spite
var player_name = "nobody"
```
```gdscript title=settings_file/settings_file.spite entry
uses console = Console()
uses environment = Environment()

func SettingsFile() {
    load "../spite"
    var missing = environment.load_from_file(".spite/no_such_file.env")
    var file = File(".spite/documentation_settings.env")
    crash file.write_string("PLAYER_NAME=Ada\n")
    var is_read = environment.load_from_file(".spite/documentation_settings.env")
    console.print(missing, is_read, environment.player_name)
    crash file.remove()
}
```
```output
false true Ada
```

# `Build`

The settings that are chosen when the program is compiled. They are fixed in the finished program, so a part behind
`if build.debug_memory { }` isn't in it at all when that is `false`. You declare your own in `spite/build.spite`, beside
`environment.spite`, with a default each, and give them to the compiler: `spite --serve=true`. They are cast to their type too
([programs.md](../../documentation/programs.md#compile-time-settings-build)). Which of the two a setting belongs in is in
[Two kinds of settings](../../documentation/programs.md#two-kinds-of-settings-environment-and-build).

```gdscript title=which_system/which_system.spite entry
uses console = Console()
uses build = Build()

func WhichSystem() {
    var path_separator = "/"
    if build.target_operating_system == 'windows' {
        path_separator = "\\"
    }
    console.print(path_separator.length, build.development)
}
```
```output
1 false
```

Your own fields go into `spite/build.spite`: a `Boolean`, a number, a `String`, one value of an enum
(`var mood: Mood = 'calm'`, given as `--mood=angry`) or a class a text converts to (`var paint: Color = "#ffffff"`). See
[programs.md](../../documentation/programs.md#compile-time-settings-build).

These are always there. They are the compiler's own options, and [compiler.md](../../documentation/compiler.md#build-options) says what
each one does.

| Attribute | What it says |
|---|---|
| `build.target_operating_system` | the system it is built for: `'windows'` or `'linux'` |
| `build.operating_system` | the system it was built on |
| `Build.OperatingSystem` | the enum of the systems: `'windows'` and `'linux'` |
| `build.program` | the folder of the program, as a [`Path`](files.md#path): `build.program.joined("notes.txt")` is a file in it |
| `build.development` | whether this is a build for working on the program, not for others to use |
| `build.hot_reload` | whether changes you save go into the running program |
| `build.repl`, `build.repl_port` | whether you can type lines into it, and at which port |
| `build.debug_memory` | whether it reports memory that is never freed |
| `build.trace_fallbacks` | whether it writes a line for each `fallback` it takes |
| `build.executable_path` | the file you asked it to be built into |
| `build.validate_unreached` | whether code that nothing uses was checked too |
| `build.standard_library_path` | the folder the library came from |
| `build.optimization_report` | the file for what could not be made faster |

```gdscript title=how_it_was_built/how_it_was_built.spite entry
uses console = Console()
uses build = Build()

func HowItWasBuilt() {
    var target = build.target_operating_system
    var is_known = target == 'windows' or target == 'linux'
    console.print("built for a known system:", is_known)
    console.print(build.hot_reload, build.repl, build.debug_memory, build.trace_fallbacks)
}
```
```output
built for a known system: true
false false false false
```

# `Reload`

Says whether the running program was changed while it ran, for a program that has to work something out again then. There is one: `var
reload = Reload()`. How changing a running program works is in [repl.md](../../documentation/repl.md#knowing-what-a-reload-rebuilt).

| Write | You get |
|---|---|
| `reload.generation()` | how often it was changed. 0 in a release build |
| `reload.rebuilt_since(2)` | the names of the classes that changed after the second time |

```gdscript title=never_reloaded/never_reloaded.spite entry
uses console = Console()
uses reload = Reload()

func NeverReloaded() {
    var generation = reload.generation()
    var rebuilt = reload.rebuilt_since(0)
    console.print(generation, rebuilt)
}
```
```output
0 []
```
