---
name: spite
description: Use when writing, reviewing, fixing or explaining Spite code (.spite files), or when choosing how to build, run or debug a Spite program.
---

# Writing Spite

Spite is a small language with one way to do each thing. The compiler is also its formatter and its linter, it
never warns, and every error names the fix. So the fastest way to write correct Spite is to write the plain
version, compile, and do exactly what the compiler says. Where a mistake has exactly one fix, the compiler makes it
in your file and prints a `fixed:` line. Fixes never undo each other: one that meets a piece another fix rewrote
waits, and the file is fixed again in the same compile, so a fixed file means what you wrote. A fix that would change more words
than it says is not written at all, and told as `compiler fault: this fix would also ...`: change that line yourself.

The whole language, every rule the compiler enforces and the habits from other languages it rejects, is in
[reference.md](reference.md) beside this file. Read it before writing more than a few lines of Spite: each habit
it lists costs a compile round trip to rediscover. The full documentation starts at
[README.md](https://github.com/mortaro/spite/blob/master/README.md).

What the standard library has is in no page of the language: each class, with every function of it, what it answers and
when it stops the program, is on [a page of the library's own folder](https://github.com/mortaro/spite/blob/master/standard_library/documentation/README.md).
[Which class is on which page](reference.md#built-in-classes). Read the page before you use a class for the first time,
and before you write a function the library may have.

Whoever writes Spite is **the moron**: a human or an AI, you included, and the author first. It is said with affection
([why](https://github.com/mortaro/spite/blob/master/documentation/WHY.md)). In every page, message and explanation about
Spite, write "the moron" where another language would say the programmer, the developer or the user. "User" is left for an
account of Windows or Linux and for a user interface.

## The flow: one running program, every change through it

This is the only way to work on a Spite program. Agents that skip it waste minutes per change and machine memory.

1. **Start the program once, in the background, and leave it running:** a plain `spite` in its folder. That is the
   development build: it starts fast (a big program the second time in seconds), watches your files and listens
   for lines on a free port it prints, `spite: repl listening on 127.0.0.1:41000 (pick one with --repl-port=N)`.
   One live program per project: every agent or person working on it shares it, never one compile each. It refuses
   what a release build refuses, with the same words, before it starts. A program whose constructor returns ends as
   written (a check); to keep such a one open for lines, start it with `spite --repl-port=<port>`.
2. **Edit and save.** The reload compiles what changed, writes its fixes into your files and swaps the new code into
   the running program. That is the validation: no separate `--validate-unreached`, no fresh build.
3. **Send a line and read its answer:** `spite --eval="..."` in the program's folder (it finds the
   port). A line first swaps in every save, so its answer is the reload's answer: whether your save compiled (the
   compiler's error, with the fix to write) and what the code now does. Drive the program's own checks this way.
4. **Read your file back** before editing it again: the reload may have rewritten it with a `fixed:` line.
5. **A program that ended**: edit and run `spite` again. The same build starts at once; after an edit
   it builds again.
6. **`--release` only at the end:** `spite --release` for the final build, the tests before calling the work done,
   and any speed you measure. Never measure a plain `spite`.

The listener has no authentication: any program on the machine can run code in the program through it, so it listens
on `127.0.0.1` only; a connection that opens like a browser's request (`POST / HTTP/1.1`) is closed before any line
of it runs, so a web page cannot, and one that sends no whole first line within ten seconds is dropped.

Never reach for `spite --validate-unreached` or a full build to validate a change while a program can run. They compile
everything the program loads, every time. If the loop fails (a reload refuses what `--validate-unreached` accepts, hangs, crashes,
or is slower than `--validate-unreached` would be), that is a compiler bug: report it to the Spite compiler with the program,
the command, the time and the memory, then use the slower way only until it is fixed.

## How to iterate: keep the program running

Do not compile the whole program after every change. Start it once, and let every save swap into the running
program:

```bash
cd game
spite
```

It ends when the program ends, as written. With `spite --repl-port=4000` it keeps running even after its entry
constructor returns, until a line ends it (`Program().exit(0)`). Then, for each change:

1. **Edit and save the file.** The watcher compiles the program again and swaps in every function whose code
   changed, keeping every object's state. A development build accepts every program a `--release` build accepts
   once its server has proved it (the program starts first, and the server's proof report follows on its console);
   a save that breaks what an unchanged file was proven with is refused, naming that file, and the program keeps
   running its old code. A save that changes function bodies or defaults, or adds a private attribute, or adds or removes a private function, swaps in within
   seconds (a compile server started beside the program translates just those functions; the program asks it over its
   port, starting no compiler per save), and so does a typed line
   that keeps no `var` (a typed line with a mistake is refused at once, with the full compile's words); the server compiles any other save or line in full first (the program never starts a
   compiler: before the server listens a save waits and a line waits for it). The server proves the new code right
   after the swap: a refusal is printed on the program's console (`spite: the checks after the swap refuse the code
   now running`) and stays until a save fixes it. A save whose new code crashes right after the swap is reported and
   taken back (`spite: the new code crashed right after the reload, so the program goes on with the code it ran
   before`): fix it and save again, no restart. Another run of the program started meanwhile never takes the code that crashed. Starting the program again with nothing changed runs the last build at once; `.spite/build/<program>.build_kept`
   says on every run whether it did, or why it built again (no kept build, the compiler changed, a file changed).
   A run started while the last start is still writing its kept build waits for it and says how long.
   Its compile server ends with the program; after a restart a new one reads the program while it runs, and a typed
   line sent before it listens waits for it and says so.
   Each build keeps a cache of what it read in the program's `.spite/cache`; `--cache-path=<folder>` (or `CACHE_PATH`
   in the environment or the program's `.env`) names another, and programs naming the same folder share it, so a
   library or engine another program already loaded is read again only when its files change; it never changes a
   result, and deleting it only costs time. A cache inside the program is sealed with a key of this user and machine, so
   a copied `.spite` folder is made again; a folder named by `--cache-path` or the environment's `CACHE_PATH` outside the
   program can be copied to another machine (Windows or Linux, same compiler version) and used there.
   A place the program's files name (`executable_path` in `spite/build.spite`,
   `CACHE_PATH` in `.env`) must end up inside the program's folder, `..` and links followed; the command line and the
   environment may name any place. A link in `.spite` that leads outside is refused too, and a source file that is such a link
   is read but never rewritten (its fixes are errors).
   That server writes the machine code of what the program reaches, and of a function nothing calls (one a typed
   line or reflection may call) at its first call; behaviour is the same as a full build's. Never run `.spite/build/<program>.exe` of a plain `spite`
   run alone: it needs its server (`spite --release` builds an executable that runs alone).
2. **Ask the program instead of printing**, with lines of Spite: `spite --eval="goblin.roar()"`.
   A line sent while the constructor still runs waits until what it reads is set, never running against a
   half-built program (`'snapshot' is not set yet at this point` once the constructor has returned without it).
   A line first swaps in every save the watcher has seen, so it runs against the new code: never poll, never sleep.
   A line that crashes answers `{"ok":false,"error":"the line crashed, and the program goes on:\n<report>"}` and the
   program keeps running: read the report and send the next line.
   Every answer is one line of JSON, `{"ok":true,"value":"Goblin roars!","type":"String"}`, or `{"ok":false,"error":...}`
   with the compiler's error when the line, or the saved code, does not compile.
   - A line is ordinary code run in the program: an expression answers its value, a statement runs. `program` is
     the entry instance and its attributes and functions are named bare (`player.health`, `World().entity_count()`).
   - `var strongest = monsters[1]` and `func healthy(): Integer { ... }` stay for later lines.
   - Reflection answers questions about the program: `Monster.attributes`, `Monster.functions` (also `Monster.attribute_declarations` and
     `Monster.function_declarations`, the names D5060 chose for a class; an instance keeps `attributes` and `functions`),
     `Program().live_allocations()`.
   - A line that only calls a function of the entry with literals (`shot("intro", 2)`, `step(3)`) compiles nothing
     while no file changed: it answers in the time the call takes. Give the entry small functions taking
     `String`, numbers and `Boolean` for what you drive often.
   - A line never rewrites a file of the program; `spite --eval` passes `\"` inside a quoted argument through as `"`.
3. **A function may take or answer something else after a save.** Code that starts after the save calls the new one.
   Code that still runs (a loop in the entry) and a function value taken before keep the old one, until the
   program starts again. If the same or a later save also removes or retypes an attribute that this old code reads
   or writes, the reload is refused and says which: start the program again.
4. **Attribute changes reload too.** A new, removed or retyped attribute moves every live object in place: kept
   attributes keep their values, new ones take their defaults. Adding, removing or moving tags in a
   constructor assembles its running components again: each tag takes back the object it made, with its state, by its
   `key`, or without one by its count among the keyless tags of its class inside the tag around it (a tag wrapped in another
   one, or taken out of one, keeps its object), a new tag is made, a removed one leaves the tree; only a constructor doing
   more than tags after its first tag still refuses it. A changed literal number, `Boolean`, enum value or text
   default reaches every object still holding the old default, while the other threads wait at their next check
   point or wait. An enum's values changed other
   than by adding new ones last are refused, and so is a class that gains more attributes than its objects have room
   for: the answer says to start the program again. Send `Program().exit(0)` and start it again.

There are no commands and no breakpoints: to see a value, send a line; to stop somewhere, add a print and save.

Leave the loop only when you need to:

- `spite --help` lists every compiler flag and how it is written (`--name` or `--name=<value>`), then ends without touching the program's folder.
- `spite --validate-unreached` formats and compiles every file and every function of the program and of everything it
  loads, reached or not (constructors too; a `generic` class only as far as your program calls it), without building or running (every build and reload already checks what the program reaches): for a program that cannot stay running, or a whole-tree proof before a merge, never to validate one edit, (on a terminal it shows a progress line while it reruns, gone before the list); `spite --release` writes the optimised executable, prints its path and never runs it.
  Every compile formats first; there is no `spite format`.
- A full run from a fresh start, and the tests (`spite --test` in their folder, one with `--test=name`, [documentation/testing.md](https://github.com/mortaro/spite/blob/master/documentation/testing.md)),
  before you call the work done.
- A development build proves only locals present, never attributes (a running object may hold a
  `null` an older version stored), so an attribute a normal build proves present is narrowed as usual there.
- Measure speed only on a release (and no `--debug-memory`): `spite --release`, then start the file whose path it prints. A plain
  `spite` is the development build.
- To see what a program runs, sugar included, write its final classes: `spite --inspect=classes --validate-unreached` (in `.spite/build/classes/<program>`, and the path is printed)
  prints every class as written, summed (reopenings merged with a link to the file that supplied each member, markup
  kept as written, plus what the compiler generates besides it, such as the setter a live block's attribute gets, as
  it is), the library's classes under `library/` for reading; `--inspect=desugared-classes` for the view with no markup and no
  sugar: tags as their calls, live blocks as their `_live_*` members, every operator as the call it makes (`a + b`
  as `a.sum(b)`, `a[x]` as `a.get_at(x)`); both views print the accessors, `equals`, `copy` and `deep_copy` the compiler wrote into each class. The printed folder builds and runs as the same program, tags and live blocks included, and compiling it
  rewrites nothing (it is printed by the formatter's own printer).
- A loaded package may reopen `Build` in its own `spite/build.spite`; a field both it and the program declare is the one
  loaded last's (the package's), so a package names its fields after itself (`assets_cooked`, never `production`).

Every compile, a reload included, rewrites your files into the one style first: read a file back before editing it
again. Every error comes as `path:line: error: message` and says what to write instead: write
that, and nothing cleverer. A compile lists every error it found and ends with their number (`3 errors`), and the same mistake
in another place is one short line without the advice, so fix them all before compiling again. A wrong name is told once in each
function, so the next compile may name another in the same one. A file that does not read lists every mistake in it at once:
its spelling mistakes (a mark, text or number Spite does not read) first, and once it spells right every syntax
mistake, one for each broken statement. Nothing nests more than 256 levels deep (parentheses, brackets, blocks, tags,
types, text holes); a generated file names an inner part with `var` instead. A later stage does not run on a broken input: type errors come
once every file reads clean, and the errors that need the whole build (unread names, proven checks, a value that may
be null) once it builds, so a clean list can be followed by a new one. In a running `--hot-reload` session a public
attribute nobody reads yet is told with its line but the save still goes in and nothing is removed, so write it, save,
and read it from the next file; the next start judges it as a release build does. A failure at run time is a `spite: the program stopped at ...` or `spite.fault` line naming the file (from the program's folder, as `shop/orders/cart.spite`), the line
and the values there: open that line, and do not add logging. The REPL is in
[documentation/repl.md](https://github.com/mortaro/spite/blob/master/documentation/repl.md).

Write the plain, readable version first, also where another language would need the fast one: here the plain version is the one the
compiler makes fast. Never write a thread, a lock, a pool or an allocator, and narrow a `T?` only once. Do not hand-optimise: the compiler fuses chains, specialises generics,
makes a loop of a function whose last act is to call itself,
places memory, removes what is unused (a branch only a constant no call passes would run included) and gives freed
memory back to the system on its own (never pool or reuse objects by hand to save memory; an empty `List()` costs
only the list until its first item, so make lists freely;
an object of a class no union or `type` holds and no `.class` test names carries no class word, only its count and
attributes).

## Test what you write

A test is a function named `test_` and something. It does one thing, and says with `crash` what has to be true. `tests/tests.spite` loads the program, and
`tests/cart_tests.spite` holds the tests of the cart:

```gdscript piece
func Tests() {
    load "../shop"
}
```
```gdscript piece
var cart = Cart()

func CartTests() {
    cart.add(3)
}

func test_a_price_is_added() {
    cart.add(12)
    crash cart.total == 15
}

func test_every_test_starts_anew() {
    crash cart.total == 3
}
```

- **Run them:** `spite --test` in the folder of the tests, and `--test=CartTests` or `--test=test_a_price_is_added` for some of them, which compiles only what those use. When one passes, run them all.
  The command decides by itself how many run at once, so there is no order to think about and nothing to set.
- **Give the program and its tests the same `--cache-path=<folder>`**, or set `CACHE_PATH` once. The library and the files they share are then read once, and the disk is written less.
- **Before you hand your work in, run both builds:** `spite --test` and `spite --test --release`. The optimised program is another one, and it has to give the same answers.
- **The name says what is true:** `test_a_price_is_added`, not `test_cart_2`. Whoever reads "failed" knows what is broken without opening the file.
- **Check values with `crash`, never by printing them.** Printed text proves nothing: nobody compares it. A failed `crash` names the file, the line and
  the values. Print only what you want to see while you look for a fault.
- **Compare inside the `crash`:** `crash cart.total == 15` shows both numbers when it fails, and `crash is_right` shows only `false`.
- **See it fail once.** Write the test before the repair, or make the expected number wrong for one run. A test that can't fail checks nothing.
- **Test the edges:** empty, one, the last one, a missing value, wrong input. Write down the value you expect, don't work it out with the code you test,
  and don't copy it from what the program printed.
- **Send in damaged data** where something comes from outside: a file, a message, the command line. Cut it in half, change a byte, write a huge number. The answer is `null` or an error, and
  the program goes on.
- **Tests run at the same time.** A test that writes a file uses a folder of its own, and one that listens takes a free port on `127.0.0.1`.
- **Never compare a measured time.** The computer does other things too, so such a test fails now and then. Count something instead: how often a function ran, how much was read.
- **Sleep as long as the program needs:** a test doesn't wait for `program.sleep`. Its clock jumps to the end, and an hour is over at once. Beside a process, a connection, a watcher, a
  written file or foreign code it waits for real ([when](https://github.com/mortaro/spite/blob/master/documentation/testing.md#a-test-never-waits-for-a-sleep)).
- **A test that fails now and then has found a fault,** in the program or in itself. Look for it, don't run the test again until it passes.
- **Every way through a test reaches a `crash`,** or the compiler refuses it. So write `crash price`, not `fallback price`, for something that has to be there.
- **Only for one system:** start with `fallback build.target_operating_system == 'linux'`. Elsewhere the test counts as skipped. In the same way,
  `fallback not build.development` leaves a test about speed or memory to `spite --test --release`.
- **Each test has its own process and a new object.** The constructor of its class prepares what all its tests need, and nothing is left over from another test.
- **A repaired fault keeps its test.** Never change an expected value only to make a test pass.

More: [documentation/testing.md](https://github.com/mortaro/spite/blob/master/documentation/testing.md).

## Bind a library instead of rewriting it

When a mature library already does the job (compression, a database, a codec, physics, a graphics API), bind it
rather than rewriting it in Spite; rewrite only what is small or what the program is about. Any library with a C ABI
can be bound: C as it is, C++ through `extern "C"`, Rust through `extern "C" fn` in a `cdylib`, Zig through
`export fn`, Go through `//export` in a `c-shared` build.

- Make a `DynamicLibrary()` (a plain class), open the file in the wrapper's constructor with `var opened =
  library.load_file("libpack.so")` (answers whether it opened; `crash opened` or handle `false`), and write each function
  the program calls into `library.declarations` there: `library.declarations["pack_block"] =
  DynamicLibrary.FunctionDeclaration("pack_block", [DynamicLibrary.Argument("packer", DynamicLibrary.CPointer),
  DynamicLibrary.Argument("input", Buffer)], DynamicLibrary.CInt)`. The key is the Spite name, the first argument the
  C name (or a `DynamicLibrary.Export`), then C's arguments in C's order and its answer (`Nothing` for `void` or an
  unread answer). One name written with two different declarations is a compile error.
- Name C's types with the C classes, each made from a Spite value by a cast and cast back: `CString` (`String`),
  `CWideString` (`String` as C's `wchar_t` text: 2 bytes on Windows, 4 on Linux), `CBool` (`Boolean`, 4 bytes), `CInt` (`Integer`), `CLong`, `CSize` and
  `CPointer` (`Long`; C's `long` is 32 bits on Windows, where a number too large for it stops the program). A plain number, `String`, `Buffer`, list of numbers or
  number-only `type` (by address; `DynamicLibrary.CValue<Point>` passes it by value, and an answer declared
  `CValue<Point>` is a new `Point`) still crosses as it does. A C enum is a Spite enum with every value numbered
  (`'r8g8b8a8_unorm' = 37`); an answer it does not list halts at the call. No headers, no C constants: write the number.
- Call it like a `Call`: `var call = DynamicLibrary.Call(library.declarations["pack_block"])`, then
  `call.arguments["packer"] = packer` for every argument (cast to its declared class), then `return call.call()`. An
  entry is not callable itself. An entry written only on some paths (inside an `if`, or outside the constructor) is
  read into a variable and guarded first: `var declared = library.declarations["x"]`, `fallback declared`,
  `DynamicLibrary.Call(declared)`. `library.pack_block(...)` by its C name is a compile error whose words write the
  declaration. A function is looked up at its first call; a missing one halts there, naming the function and file.
- `library.exports()` is a `List<DynamicLibrary.Export>` (`name`, `address`): `exports.find_by_name("lstrlenA")`
  asks whether a function is there. A declaration can name an `Export`, found there or made from an address C hands
  out (`DynamicLibrary.Export("add", address)`), and the call goes through that address.
- Memory C writes into is a room: `DynamicLibrary.CBuffer(size)` (bytes; set `room.count` to what C wrote, then cast
  into `Buffer`, or into `String` for the text before the zero) or `DynamicLibrary.CWideBuffer(size)` (`size` wide
  characters, 2 bytes each on Windows and 4 on Linux, cast into `String`). Write the retry in Spite: call, and while C answers that the room was short, make a bigger one
  and call again. Never size a `Buffer` by hand for it.
- Memory C hands out (a mapped Vulkan buffer) is a `DynamicLibrary.CMemory(size)` passed where C writes the address,
  or a `CPointer` answer cast into a `CMemory` with its `size` set; `var bytes: Buffer? = memory` is a `Buffer` over
  C's memory, written in place with no copy, never freed by Spite, a write past its size halting.
- The standard library's own system calls are public singletons per library in each system's folder:
  `Windows.Kernel32`, `Windows.Ucrt`, `Windows.Ws2`, `Windows.Bcrypt`, `Windows.Icu`, `Windows.Secur32`,
  `Windows.Crypt32`, `Windows.Ncrypt`, `Linux.Kernel`, `Linux.Ssl`, `Linux.Crypto`
  (`uses kernel = Windows.Kernel32()`, `kernel.move_file(from, to, 0)`). Naming `Windows.` builds only for Windows.
- Wrap it in a class of its own, and let nothing else touch the `DynamicLibrary`. Only Spite shapes come out: full
  word snake_case names, a Spite enum for each status (map each C number with an `if` per number, then a bare
  `crash`, so a number it does not list halts at the boundary), `T?` instead of a null handle or a not-found code,
  an object that holds the handle and gives it back in `dispose_foreign_resources()`, and `String` for text.
- A `dispose_foreign_resources()` only gives back to C. Everything an object holds goes by itself, so most classes have none. In it you may call C (or
  a function that does nothing but one such call), read anything, write the object's own numbers and texts, and make values for
  the call. Lines that only let go (`list = null`, `list.clear()`) are taken out; printing, counting, writing another object or a
  singleton, and `held.close()` are errors. A goodbye goes into a function the program calls by name (`close()`).
- What crosses is numbers, `Boolean`, text, lists of numbers and number-only `type`s; a class instance never does.
  Exceptions, generics, varargs and another runtime's memory cannot cross: wrap them on the library's side.

[documentation/foreign_libraries.md](https://github.com/mortaro/spite/blob/master/documentation/foreign_libraries.md#a-binding-speaks-spite)

## Rules that matter most

- A file is a class named after the file; a program is a folder whose entry file is named after the folder. A file
  holds declarations only, in a fixed order, and at most 1200 statements (its file content budget: split a concern
  into a file of its own, never cut at the number); every `var` has a default. Its attributes come in three groups,
  one blank line between them: the singletons it uses (`uses console = Console()`), public, then private (`_name`);
  its functions after the constructor are public, then private. Defaults are given in the order their reads need,
  so a public default may read a private attribute declared below it. A making works out its arguments, then the
  defaults run, then the constructor's body, which sees them.
- **Settings are attributes that are already cast; never parse a flag, a variable or a command line yourself.** Chosen when the
  program starts: `Environment`. Chosen when it is compiled: `Build`, and an `if` on it leaves one branch in the executable.

  `repo/spite/environment.spite`, set with `game.exe --worker-count=4` or `WORKER_COUNT=4`:

  ```gdscript title=spite/environment.spite
  var worker_count = 1
  ```

  `repo/spite/build.spite`, set with `spite --serve=true` or `SERVE=true`:

  ```gdscript title=spite/build.spite
  var serve = false
  ```

  `repo/cast_settings/cast_settings.spite`. The folder `spite/` is beside the program's folder, never inside it:

  ```gdscript title=cast_settings/cast_settings.spite entry build=serve:true vars=worker-count:4
  uses console = Console()
  uses environment = Environment()
  uses build = Build()

  func CastSettings() {
      load "../spite"
      if build.serve {
          console.print("threads", environment.worker_count + 1)
      }
  }
  ```
  ```output
  threads 5
  ```

  The default gives the type: no `Integer` cast, no `== "true"`, no `command_line().split(...)`. A variable
  that is no setting of yours is a text to narrow, then cast: `var given = program.environment("PORT")`,
  `fallback given != null`, `var port: Integer? = given`. A build answers only for itself: a client and a server
  from one source are `if build.serve { } else { }`, each asks its own functions (`.reads`, `.writes`), and they tell
  each other when they connect ([reference.md](reference.md), "Settings").

  A setting with a few fixed values is an enum (`var level: Level = 'low'`), so a wrong word on the command line is an error that lists them. The system is one
  too: `build.target_operating_system == 'linux'` or `'windows'`.

- A folder is a class too, and its file named like it is that class's own file: `framework/framework.spite` is
  `Framework`, `framework/component.spite` is `Framework.Component` (never `Framework.Framework.Component`, rewritten
  with a `fixed:` line). A folder with no such file is an empty class. The entry class is the program's root:
  `game/game.spite` is `Game`, `game/ui/ui.spite` is `Game.Ui` (written `Ui` inside the program, never `Game.Ui`),
  and a file named like a library class (`game/string.spite`) is the program's own `Game.String`, which wins over the
  library's inside `game/` (the library's is then `Spite.String`, also as an answer: `func equals(other: Boolean): Spite.Boolean`); the library is reopened only from a loaded `spite/` folder
  beside the program's folder (`repo/game/` and `repo/spite/string.spite`, `repo/spite/build.spite`,
  `repo/spite/environment.spite`), which the entry loads with `load "../spite"`; a `game/spite/` inside the program
  and a root `environment.spite` or `build.spite` are moved to `../spite/` with a `fixed:` line, and the `load` added
  (refused when `../spite/` already holds that name, or when the program's folder is its repository's top: then move
  the source down, `repo/game/game/` beside `repo/game/spite/`); a file in `spite/` that names no library class is refused, and
  `Spite.Internal` and the compiler's own `Spite.Fault`, `Asserts`, `CopyTable`, `Settings` and `Tree.Placed`
  are never named or reopened (`Fault()` without `Spite.` is refused too; your own class of that name is fine). Every loaded folder is a root class
  named after it (`weather/forecast.spite` is `Weather.Forecast`; a `package/` without `package.spite` gets an implied
  `Package`), reached through it or by the bare name where nothing nearer has it (a repository's source folder
  named like it, `framework/framework/ui/text_field.spite`, is `Framework.Ui.TextField`, its reflected name too); the library's folders make none
  (every library class is `Spite.<Name>`, `Spite.String` or `Spite.Class`, written `String` and `Class` wherever
  nothing nearer has the name: the compiler rewrites `Spite.Class` to `Class` there with a `fixed:` line). A program's file stays in its root (`game/world.spite` is `Game.World`, never a
  reopening of a loaded `World`); a mod reopens another root's class through a folder named like that root
  (`mods/package/monster.spite` is `Package.Monster`, `mods/game/monster.spite` is `Game.Monster`; written
  `Mods.Package.Monster`, it is the hiding error naming both, so a folder meant as a class of its own takes a name no
  loaded root has), and so does a
  loaded folder named like the root itself (`load "patches/physics_3_d"` after `load "physics_3_d"` reopens
  `Physics3D`'s classes); a repository keeping its classes in a folder named like it (`slop/slop/`) is reopened by
  mirroring that folder (`patches/slop/slop/texture.spite`), and a file one folder off is moved there for you, `fixed:`. The last load wins: where several loads declare one member, the one loaded last stays, with no
  error, two versions or pinned commits of one package included; members it does not declare stay. A folder matches in
  either order (loaded first it still reopens, and loses where both declare a name), and `load "fixes/game"` reopens
  the program's own classes, its entry class too. Nesting is naming only (no outer object, no shared attributes). Inside a class,
  every class around it lends its names bare: in `framework/button.spite`, `Component` and the enum `Shade` of
  `framework/framework.spite`; lookup goes own declarations, each outer class nearest first up to its root, then the
  library's root class `Spite` (`Nothing` lives there and cannot be hidden), then the other loaded roots' classes. A
  package's file never reaches the loading program's classes: its bare `Function` is `Spite.Function` even when the
  program declares a `Function`, so write `Function` and `Class` bare in packages too. A class holds one member per name, so an
  `enum Component` beside `framework/component.spite` is an error.
- Full words only: `message`, never `msg`; `Integer`, never `Int`. `snake_case` values and functions, `PascalCase`
  types. No single letters except the axis names `x`, `y`, `z`, `w`. Any word that is not a keyword is free, and a
  class of yours may be called `Lock` or `Color`.
- No `for`, `break` or `continue`. Prefer the list templates (`monsters.filter_alive().sum_health()`,
  `names.each(say_hello)`); a `while` that only does what a template does is rewritten to the template's line (`fixed:`), except in a generic class or a walk, where it is an error naming it. Naming the item or its value first, or reaching the list through attributes (`team.ages`), changes nothing; a loop stays when a call in it could assign another list to that attribute. `prices.sum()`
  is `null` for an empty list: narrow it before it goes where a number is needed.
- A condition is the cast `Boolean(from: x)`: `""`, empty lists and dictionaries, `0` and `null` are false. A union asks
  the member it holds (`0` in an `Integer | String` is false). Presence
  alone is `x != null` (`if count != null` holds for `0`), its opposite `x == null`. For a value that can't be false (a class with no
  `Boolean` cast, an enum) it is `if monster` and `if monster == null`, never `not monster`: `not` asks about true and false; see reference.md.
- A `while` states how it ends: `while true` (or any condition known to be always true) is an error; loop
  `while running` and set `running = false` where it ends, or `while window.is_open` for a game. A program that runs
  on is written the same way, never as a loop without an end. A `while` whose condition reads only locals the body never
  changes, with no call, `return`, `fallback` or `crash`, is an error too, and so is a loop that only waits (`program.sleep`, a
  read, a connection) for a condition no line of the program ever changes (`nothing ever sets 'running' to false`).
  A line that does the same in every pass stands before the loop (`fixed:`): a local made of literals and of locals the loop never assigns, and a `fallback`
  or `crash` at the top when the loop surely runs. A call, an attribute and whole-number arithmetic that may not fit stay where they are.
- Use the operator, never its function: `a + b`, not `a.sum(b)`; `person.age`, not `person.get_age()`; `list[0]`,
  not `list.get_at(0)`.
- Every attribute has a setter and a getter (the compiler writes plain ones where the class writes none, and compiles
  them back to the plain field), and every write and read runs them, inside the class and in the constructor too: a
  bare `age = 1` calls `set_age(1)`, a bare `age` calls `get_age()`. The one way past them is the storage,
  `attributes["age"].value` (a value read from `Json` or a `Buffer` runs the setters too, in the order of declaration, so
  a setter corrects outside data and never crashes on it), which is also the only way `set_age` and `get_age` reach their attribute (a bare `age`
  there is refused, and fixed to it). A private `_open` goes through `_set_open` / `_get_open`. So a function of one
  parameter named `set_age` beside an attribute `age` is its setter: it takes the attribute's type and answers nothing,
  anything else is an error; give a function that does more another name. With no parameter or several `set_age` is an
  ordinary function and `age = 1` only stores; so is a `get_age` with a parameter. The ones the compiler
  writes are functions like written ones: `has_function("set_age")` is true, `.functions` lists `get_age` and `set_age`
  after the written ones (a written private `_spark` included, so a walk and its wrappers reach it; naming it,
  `Seat.functions["_spark"]`, is refused outside `Seat`; `.visibility` of a function or attribute declaration is `'public'` or `'private'`) and the `equals` the compiler gives, and a call by name (`thing.set_age(3)`, a bare
  `get_age()`) is fixed to the write or read it stands for, as a written one's is. The same holds for the `equals`,
  `copy()` and `deep_copy()` every class is given: the compiler writes them into the class as plain Spite right
  after reading it, so a wrapper on any of them runs, reflection lists them and `--inspect=classes` prints them.
  A write or read through a `type` or a union runs the setter or getter of the class the value really is; through a union
  a write must be one every class takes. A read (attribute or function) whose classes answer different types, `Integer` in
  `Cat` and `String` in `Dog`, gives each class's own value: a place that takes either (`console.print`, a hole) takes it,
  and a place of one type (`var years: Integer = animal.age`) is an error naming both classes and types: use a `switch`.
- A getter (`func get_full_name(): String`, read `hero.full_name`) gives a plain value or an object that is already
  there; anything that makes a new object or does something is a function (`body.normalized()`, `hero.copy()`). The
  compiler rewrites both ways: a function without parameters that only gives what is there becomes the getter, a getter
  that makes something on any path becomes the function. `hero.full_name()` on a getter is fixed to `hero.full_name`.
- Metaprogramming is ordinary code on reflection objects, run while compiling: `Monster.attributes.each(describe)` with
  `describe(attribute: AttributeDeclaration)`. A function with a slot in its name (`show_<attribute:
  AttributeDeclaration>(label: Label)`, called `show_text(label)`) is a
  template over that kind of member: `AttributeDeclaration` (read as `monster.attributes[attribute].value`),
  `FunctionDeclaration` (`run_<phase: FunctionDeclaration>_each` walks the `<phase>_each` functions its name says, called as
  `system.phase_each(...)`, which the copy for `update_each` fills to `update_each`, refused if the class also has a
  `phase_each` of its own; used whole, `phase` is that function's `FunctionDeclaration` and a member
  parameter its member's declaration, with `.name` the text; a walk over functions meets every one, the compiler's getters,
  setters, `equals`, `copy` and `deep_copy` too, and `phase.returns == T`, `phase.arguments.count` and `.is_empty` are
  decided in each copy, so `fallback phase.arguments.is_empty` keeps the ones called bare) or `Argument` (spread as
  `system.update_each(made_argument(row))`); the body says which class. A class's `.name` is always its short name
  (a generic copy's with its classes, `Custom<Glow>`, which is also its key in `Class.instances`; the bare
  generic `Custom` is no class there, so any copy is matched with `kind.shares_same_generic_template(Custom<Glow>)`) and `.name_with_outer_classes` the dotted one; `.outer_class` is the folder's class it sits in (`null` at the root),
  `.nested_classes` a folder class's classes; `.source_files` lists the files that declare it; `.call_declarations` lists every construction of it the source writes, each with its arguments as written (`.value`, unless `.is_computed`) and its `.source_file()`, `.source_line` and `.function_declaration` (the constructor it calls, whose `.source_file()` and `.source_line` name the version the program runs), so an asset cook walks `Framework.Psd.call_declarations`. To save or send a class or a function, use its `.fingerprint`: a `Long` (64-bit FNV-1a of `.name_with_outer_classes`, plus `.` and the function's name), the same in every build and every program while the name is, a number in the code when the class is known while compiling; a clash inside one program is a compile error, and a rename changes it. To know that both ends hold the same, compare `Message.attributes_fingerprint`: a `Long` that changes when a public attribute, or a class, enum, union or `type` inside, does. Find classes by walking,
  never by registering them: `Class.instances.each(bind)` (folders' classes included), `Theme.nested_classes.each(bind)` and
  `window.register_classes(Theme)` each make a copy of the walker per class, where the class is a type
  (`Binding<part>()`, `value.class == part` narrows). That proof is followed through the call: `closest(this, Camera)`,
  whose every non-`null` `return` is a local proven by `above.class == wanted`, answers a `Camera?` where it declares a
  `Piece?` (a `Camera` for a `Piece`), with no check at the call (a `type` the same way: `wanted: Type` and
  `above.class.satisfies_type(wanted)` make `closest(this, Zoomed)` a `Zoomed?`); one unproven `return`, or a class known only while
  running, keeps the declared answer. Any copy keeps what it proved: `first_item(items: List<Console.Shown>):
  Console.Shown?` returning `items[0]` answers a `Crate?` when handed a `List<Crate>` (and an `Integer?` for
  `[4, 5]`), so write the function once for the widest type, never as a generic. A build reads only the files something names, packages' included, so a file
  nothing names is not checked by a build, development or release, until a save or a typed line names it, nor is a function nothing calls (`--validate-unreached` reads and checks every file of the program and its packages, and every function in them), and a walk reads only what its next step keeps (`Theme.nested_classes["Dark"]`
  reads `dark.spite` alone). An instance's attributes are typed by what they hold,
  `Attribute<Integer>`, and reached by a name written in the code (`troll.attributes["health"]`, a name the class
  lacks is a compile error), a declaration kept in a `var`, or a walk: `held.attributes.each(set_integers)` with
  `set_integers(attribute: Attribute<Integer>)` reaches only the `Integer` attributes (a class, a union or a
  `type` such as `Console.Printable` names which; a nullable attribute needs a nullable one; a walk nothing fits is an
  error), and a function reading every attribute whatever it holds takes `AttributeDeclaration`. A bare
  `Attribute` is refused, and so is listing an instance's attributes as a value (`var attributes =
  held.attributes`, `.values()`, `.keys()`, a run-time name): walk them, and take names from the class
  (`Monster.attributes.keys()`). `.value = x` writes through the attribute's own class only; `.instance` (the walked object) exists only in a
  walk. `Call` of a declaration known only while running fills no arguments (one a walk
  hands over is known in each copy: `call.arguments[parameter.name] = 3`), and `part()` of a class known only
  while running answers a `Console.Shown`.
- A class handed over (`func told(given: Class)`) is narrowed before what it makes is used, in every copy and while
  running: `fallback given.satisfies_type(Sounding)` (or `crash`, an `if`, `given == Cat`), then `var made = given()`, then
  `made.sound`. Before that, `given()` is a `Console.Shown`: it can be shown, and is refused where a `Sounding` is wanted.
  `given.has_function("rest")` narrows nothing: ask a `type`. `given.name`, `given.functions` and `given()` itself need no check.
- A function declaration carries a list of wrappers that run around every call of it. A package adds one while
  compiling, from a function of its `singleton` class: `function.wrappers.append(logged)` on a function declaration known while
  compiling (a walk's parameter over `Class.functions`, `Door.functions["open"]`; a function value has no wrappers), usually inside a walk such as `Class.instances.each(wrap)`, at the top of its function (pick with a `fallback` the compiler decides in each copy, such as `function.name == "open"` or `function.owner_class.functions["authorize_{function.name}"]`, never an `if`; an undecided one is refused).
  A wrapper is `func logged(wrapped: Function, call: Call<T>): wrapped.returns`, compiled once per wrapped function:
  `wrapped` is the wrapped function bound to the call's object (`wrapped.instance`, `wrapped.name`, `wrapped.declaration`),
  `call.arguments["amount"]` reads or replaces an argument, `call.call()` (or `wrapped(arguments)`) runs the next wrapper
  or the body, and not calling on skips the call. `wrapped(passed_argument(call))` spreads a template over arguments,
  `passed_<argument: Argument>(call: Call<T>): argument.class`, one copy per argument of the wrapped function. A branch `if wrapped.returns == Nothing` that runs `call.call()` and returns
  serves functions that answer nothing. A declaration's `.wrappers` is a `List<Function>` of the wrapper functions, the first to run first. A setter or getter the compiler writes is wrapped like a written one (`Seat.functions["set_gold"]`, `Seat.functions["get_gold"]`): a setter's wrapper runs on every write but a default, a getter's on every read; a getter or setter nobody wraps still reads or writes in place, and the reflection classes' accessors are never wrapped. Spite never has decorators or annotations: wrappers are added only by code. A function nobody wraps costs
  nothing more. [metaprogramming.md](https://github.com/mortaro/spite/blob/master/documentation/metaprogramming.md#function-wrappers)
- No exceptions and no error values. Absence is a `T?` the caller must narrow (`if`, `fallback`, `crash`, `switch`).
  `null` only goes where a `T?` is wanted: given to any type without `?` (assigned, passed, appended, answered or
  declared) it is a compile error, never a silent `0`, `""`, first enum value or default object.
  `if x`, `fallback x` and `crash x` on a `T?` ask its truth, so a `0`, `false`, `""` or empty list that is there is
  turned away too; to ask only whether it is there, `x != null` (`fallback next != null`); an object is never false, so it is
  written bare.
  `fallback condition` ends the function with what its answer type builds with no arguments (`null` for a `T?`,
  `0`, `false`, `""`, an empty list, or a fresh object of a class made with no arguments; an enum or a class whose
  constructor takes arguments has none, so a `fallback` there is an error: answer `T?` or `crash`); answer a `T?` when a
  caller must tell that from a real answer. On an `Integer?`, a `String?` or a list, `fallback next` also leaves at `0` or
  empty; `fallback next != null` leaves only when nothing is there. `crash condition` halts on
  the moron's mistake. Neither takes a message: the crash report shows the values, then a `spite.frame` per
  function on the stack, named as you wrote it (an attribute's getter or setter at the attribute's line, a tag, brace
  or attribute default as its constructor at its own line, a compiler-written `Json(from:)` at its class's file and
  line 1); what the compiler needs only for itself is left out.
  An `if` with no `else` that only returns what a `fallback` would is rewritten into that `fallback` (`fixed:`), and so
  is the last `if` of a function that answers nothing, or one with only the empty answer after it, whose code moves
  left below it (`fallback monster`, then `monster.attack()`; never in a constructor, and several such `if`s in a row stay). `if`s in a
  row that can't both be true are one `if`/`else if` chain, unless the first body ends in `return` or `crash false`: then
  what follows stands on lines of its own, with no `else`. The condition is
  turned around: `<` becomes `>=` only between whole numbers (`fallback count >= 0 and count <= limit`), and a
  comparison of decimals stays under `not` (`fallback not (scaled > limit)`), since NaN fails every comparison.
- `crash flag` and `fallback flag` on a `Boolean?` pass only when it is there and `true`: `crash flags[index]` on a
  `List<Boolean?>` halts on `false` too. To test that it is there alone, write `crash flag == true or flag == false`.
- An `if`/`else` directly inside a branch of another `if`/`else` is an error, unless it places markup tags: name the
  inner choice in a function, or write one `switch` when both ask which member or value a thing is.
- `while place < names.count` proves `names[place]`; when every start of the local `place` is 1 or more and it only grows
  (`place = place + 1`), it proves `names[place - 1]` too. A parameter or a counter from 0 proves no place below it.
- A narrowing, a `[]` proof included, lasts until a write or a call that may undo it or shrink the list (the compiler follows the call, whatever its answer is used for). Narrow again after
  one: the new check stays and tests at run time. A write or a call inside a branch that returns leaves it standing
  below the branch. A call in a condition counts too, also inside a text, a list or an `equals` you wrote: `if rack.item and clear(rack)` proves nothing about `rack.item`
  when `clear` may write it; `if clear(rack) and rack.item` does. A proof made before a `while` and read in its
  body is undone by such a call anywhere in the body, since the next pass reads after it: prove it inside the loop.
  A call earlier in the same statement counts too (`clear_count(rack) + rack.item.number` is refused; read first),
  and a `then` never undoes its `else`. An `else` starts with the opposite of its condition: `if one == null or one.animal == null { }
  else { one.animal.name }` needs no second check (the `else` of an `and` proves nothing). Where a class test rules out every class of a union but one, the `else` is that one: after `if held.class == Lamp { }` a `Lamp | Cat` is a `Cat` in the `else`, in the rest after an `if` that leaves, in the last `else` of an `else if` chain and for `satisfies_type`; a union that may be null or has two classes left isn't narrowed, and testing the last class again is removed (`fixed:`). What follows a `while` starts with it too: after `while value == null { value = next_value() }`, `value.name` needs no check. A path or `path.class == T` proves every
  link before it wherever it stands in a condition (`if is_open and node.next.next { node.next.name }`); being false, or one side of an `or`, it proves
  none, so `if not shelf.items.is_empty { shelf.items[0] }` is refused while `shelf` may be null. A `[]` proof also falls to a shrink through a local, parameter or other attribute that may be
  the same list (`var alias = items`, `alias.clear()`) and to a count kept in a `var` before a shrinking call.
  A call through a function value reaches only the functions that can flow into it, a function value handed to a
  function that never calls it (an `==` of two function values) counts as nothing, and one handed to a
  function that only calls it counts as called where it is handed: `apply(this.listener)` undoes a proof the listener
  may change, so a read of it past that line is refused until you prove it again.
- Narrow a path itself, never a local copied from it: `var lid = crate.lid` then `fallback lid` is rewritten to
  `fallback crate.lid` unless something may change `crate.lid` before a read of `lid`. A call handed anything on the
  path (`clean(crate)`, `crate.clean()`) always counts as one that may, so that copy stays, and so does a second
  `fallback crate.lid` after it; `clean(lid)`, and an own `clean()` after copying an own attribute (`this` is not
  counted), are followed like any call.
- Only a path with no call in it narrows: `if thing.pop().held` proves nothing about a second `thing.pop().held`
  (it calls again); write `var held = thing.pop().held` and narrow `held`. A getter path (`thing.reading`, or `reading` in its own
  class, running `get_reading()`) narrows while the getter only reads; if it may write anything, a second read after the check is an
  error: hold it in a `var` the same way. `thing.pop().class == Thing` still calls `pop` once. A key that runs something (`table["a{next()}"]`, `lamps[cursor + 0]`)
  narrows only while it changes nothing and nothing it reads is written between; otherwise keep it in a local first: `var key = "a{next()}"`.
- In `a and b`, `b` treats `a` as proven: `if stall and stall.animal and stall.animal.class == Dog { }` needs no other
  narrowing, whatever the right side reads, calls or asks of the path.
- `while tree.class == Branch and tree.inner { tree = tree.inner }` walks down a union: a class test narrows in a `while` too.
- `not (not first or not second)` reads as `first and second` and narrows both, in every condition; `not (a and b)` narrows nothing
  where it holds.
- `while given and turns < 2` narrows `given` in the body like an `if`, and each pass tests it again, so the body may
  write it. An `or` narrows nothing inside, except an `or` of class tests of one value: `if value.class == String or
  value.class == Integer { }` compiles the block once per class, each copy narrowed to its class, and a use is refused
  only where one of them does not fit (`a Holder cannot be used where an Integer is needed: ...`). A class is never
  compared with a type: `if value.class.satisfies_type(AnyCustom) { value.key }` asks whether the class fits it and
  narrows a value held as a `type` or a union to that type (`value.class == AnyCustom` is rewritten to it or refused,
  in generic code, walks and code no copy builds too, and `item.class == $wanted_type` where a copy binds it to a type,
  a `switch` case is never a type, and a value of a `type`, `Component?` too, is not switched on); in a generic, `$item_type.satisfies_type(Named)`, never `$item_type == Named`,
  and `Pet.satisfies_type(Named)` is true when every class of the union `Pet` fits. `if amount > 100 or
  amount < 0 { return 1 }` proves both sides below it.
- `==` and `!=` take a `T?` on either side with no narrowing: `maybe_name == "ada"`. A member read through a `T?` is compared with no narrowing only in the condition of a `fallback` or a `crash`: `fallback made.kind == "make"` ends the function when `made` is null (the `T?` in front is read once and asked for presence; `label.length == 0` holds for `""`). Everywhere else (`var`, argument, `if`, `while`, `return`) write `made and made.kind == "make"`; for `!=` choose `not made or made.kind != "make"` (holds with nothing there) or `made and made.kind != "make"`. A `return` in a function answering a plain `Boolean`, or an `if` without `else` that ends a function with no answer, is healed into `fallback made` in front of the line.
- A value that may be null is narrowed before arithmetic, a comparison, an argument, a `return`, a local or an attribute that can't be null, whatever its width; only `==` and `!=` take it as it is. It never becomes 0 by itself: `var count: Integer = maybe` is refused, in a constructor too, and the place is an `Integer?` if null is fine.
- A comparison is a call on its left side (`a == b` is `a.equals(b)`, `a < b` is `a.less_than(b)`), so the right side goes into the left's type like any argument: write the wider number on the left, `total > count` with a `Long` `total`, `color_type == buffer[0]` with an `Integer` `color_type` (a `Byte?`; a missing byte equals no number). The other order is swapped by the compiler with a `fixed:` line when the swapped form fits, and refused naming both fixes (narrow by hand on its own line, or swap the sides) where it cannot rewrite the line. Where neither order fits (an `UnsignedInteger` or `UnsignedLong` beside a signed number) it is the assignment's error: narrow one side first. Arithmetic also wants the wider operand first.
- Comparisons beside each other: `left < 0 == right < 0` is written `(left < 0) == (right < 0)` for you, and `low < value < high` becomes `low < value and value < high` (`fixed:`; with a call in the middle it is refused: keep the value in a `var` first). A `Boolean` has no order: `ready < true` is refused like `ready.less_than(true)`, and `<`, `<=`, `>`, `>=` on an enum and on any class that writes no `less_than`/`greater_than` too (give an enum a function that answers a number: `ranks.sort_by(experience)`). Arithmetic follows its left side: `1 + mood`, `10 - mood` and `1 < mood` take the enum's number, `mood + 1` and `-mood` are refused (`+` and `*` swapped to `1 + mood` where a number is asked). An enum value becomes the value of another enum with the same name: `var tonemap: Gpu.Tonemap = curve` when every value has its namesake there, otherwise `Gpu.Tonemap?`, `null` for a value it lacks; with no name in common it is refused.
- A number put into a narrower one is `null` when it does not fit: `var small: Tiny? = count`, then narrow `small`; `var small: Tiny = count` compiles only where the compiler proves it fits: inside `if count >= smallest and count <= largest { }`, or past `fallback held and held <= largest` for a `T?` local `held`. Where it always fits, `var small: Tiny? = count` with a plain check of `small` behind it is rewritten to the plain type with a `fixed:` line. A decimal into a whole number or a `Double` into a `Float` is written only on its own line, `var whole: Integer? = reading`, or `var whole: Integer = reading` where a condition that holds bounds it on both sides (`if reading >= smallest and reading <= largest { }`); `if reading > largest or reading < smallest { return 0 }` does not bound a decimal, since `nan` fails every comparison and gets past it.
- A whole number of three or more digits (not a power of ten or two) is named by a private attribute
  (`var _days_in_400_years = 146097`), except the answer a test compares in its `crash`: `crash boxes.count == 1001`
  inside a `test_...` function stands as written, and so does a number that is a tag attribute's whole value
  (`attack_speed={1.2}`, `width={146}`, `key={146}`: the prop names it, in a `--hot-reload` build too; `width={146 * scale}`
  still needs a name, and a private attribute read only as one prop's whole value is inlined into the brace for you, `fixed:`),
  and so does a number that is the whole value written to an attribute (`sword.width = 146`, `length = 321`): the attribute names it.
- A tag prop that gives an attribute the constant its class already declares as the default (`top={0}` on a class
  with `var top = 0`, no `set_top` and no function writing `top`) is removed for you, `fixed:`; leave it out.
- Branches (`if`/`else if`/`else`, or the cases of a `switch`) that each make the same tag, differing only in prop
  values, make a new object on every change of branch: write one tag whose prop reads a computed attribute
  (`background={box_background}` with `func get_box_background(): Color`, which switches on the same value for a
  `switch`). The fixer does it for you and names it from the tag and the prop; rename it.
- Never write defensive code: a check on a value the compiler already proves is removed, and says so.
- A local or attribute nothing reads is an error (or removed for you when making it does nothing); a function nobody
  calls and a `type` member nothing reads are not, since other code or packages may use them. Never add a read only
  to silence the check.
- A `crash` whose condition the compiler decides is false, in a function the program always reaches, refuses the build.
- No lambdas, no destructuring, no overloading, no `async`/`await`. Pass a named function; one name is one
  function; the compiler decides what runs at once. A function is passed by its name alone (`_set_body`, never
  `_set_body(null)`, which is a call), and one taking `T?` fits where one taking `T` is needed: write no helper for it.
- A call or a constructor is never an argument of another call: compute it into a named `var` first.
- A user interface tree may be written as tags (JSX), after `return` or `var name =`, or on its own line in a
  constructor that takes no arguments: a top-level tag stands under the component, and the tags inside a tag are passed to
  it as its `children`. A class that takes children declares them, `var children = List<Stage.Piece>()`, and writes
  `{children}` in its constructor where they stand (`<Camera>{children}</Camera>`); passing children to a class that declares none, or
  never uses them, is an error. An `if`/`while`/`switch`/`var` line among a tag's children is a statement whose tags are
  passed to that tag. Each tag is a construction with no arguments, and each attribute an assignment; a lowercase tag calls the function of its own name with its
  attributes as the parameters, by name (`<weapon grade={1} />` is `weapon(1)`), and takes no children. A list in a brace,
  `{items}`, places each entry and is followed: `append`, `insert` and `remove_at` change the tree at once. One object in two such lists is shown in both (if its class declares a
  `tree_node`, only where it was placed last). An entry that
  is no object of a class you write (a number, a function, a list) is an error where no `children` takes text. A tag names a class as
  code does: `<ClassPicker />` inside `sidebar/`, never `<Sidebar.ClassPicker />` (rewritten with a `fixed:` line). A component
  is built from its constructor, with a plain `while` for repeated children, and the code there whose result reaches
  a tag runs again when what it reads is written: every attribute is a signal, so write no `signal`, `state` or dependency list; `render()` is an ordinary function and there is no fragment. Everything a tag places has a place in a tree, `child.tree_node` from outside.
  A class that looks around itself declares `var tree_node: TreeNode<Stage.Piece>` with no value (the compiler gives it; the
  type is what the tree holds), and one that does not declares nothing. `tree_node.parent`, `tree_node.children()` (what stands
  directly under it, not what it was given), `tree_node.find_first_parent(Kind)`,
  `find_all_children(Kind)` and the other lookups take a class or a `type` and answer the objects as asked for; where every tag
  placing the class has `Kind` above it, `find_first_parent(Kind)` is proven present, through a wrapper's `{children}` too. The
  objects a tag passes are made once and held by `children`, so a brace that goes and comes back places the same ones. A live
  `if`/`while` matches its tags by `key` or position. While a brace or live block runs, a tag it makes, even in a
  function it calls (`{badge()}`), takes back the object that tag made on its last run (by `key`, else position), so
  rows keep their state. Where tags are placed, an `if`/`else` may sit directly inside a
  branch of another `if`/`else` when its branches place tags (`if themed { if disabled { <Grey /> } else { <Lit /> } }
  else { <Plain /> }`). A live piece
  only reads: a brace or live block that assigns an attribute, writes through one or changes a list it holds is
  refused (write in a handler). Writing the value an attribute already has runs nothing; a new object always counts as
  a change. The fixer reaches props, braces and statements among tags like any other code
  (`text={"hello " + name}` is written `text="hello {name}"`, `size={_count.sum(1)}` is written `size={_count + 1}`, the
  tag kept as written). See the markup section of [reference.md](reference.md).
- A comment is one line outside functions and nothing but a link to a markdown heading, relative or
  `https://github.com/<owner>/<repository>/blob/master/<page>.md#<anchor>`. Function bodies hold no
  blank lines: name the part and call it. A `# ` after a tag or on its own line among a tag's children is a comment
  too, refused there like any comment in a function (`<Label>#1</Label>` stays text).
- Every object is a reference counted by the compiler. Two objects that hold each other (a parent and its
  children) are plain references: the compiler finds the back reference and frees the cycle. Keep the back
  attribute nullable (`var parent: Parent? = null`), set where the child is made or stored (through any number of
  calls and attributes); it may hold a union or a `type` when every class it may hold keeps the child the same way. A
  child held from elsewhere keeps its parent and the whole family (`child.parent = null` cuts it) when only the
  parent's own attributes, `List`s and `Dictionary`s (of its class, or of one `type` or union) hold the child, and in a tree of one class (`Panel` in `Panel`)
  the whole way up to the root; otherwise `parent` reads
  `null` once nothing else holds the parent. A
  plain `var parent: Parent` frees only when no child outlives its parent: made by it (`Child(name, this)`), kept only
  in its list, used only while the parent is held by `this`, a parameter or an outer-block local never assigned again;
  never returned, stored elsewhere, copied or handed to a function value, and neither class's `dispose_foreign_resources()` reads the list
  or `parent`. Every other cycle is freed too, with nothing written or cleared: the compiler marks where a cycle can be
  closed (never a store into an object nothing else holds yet, such as a tree a function builds before handing it on) and frees it at a drop point (the one that lets it go while such objects are few, later as they grow, at the latest once they have grown fourfold), all its `dispose_foreign_resources()` calls before any of its memory, in a program that
  runs work on threads too (checked where no other thread runs the program's code). Two objects made side by side and linked to each other directly are freed when
  neither leaves that function, through one `partner` attribute both ways too (the compiler clears the slot that
  closed the cycle as the names go, so that `dispose_foreign_resources()` sees `null`), and so is a pair where one is reached through an
  attribute of an object the function made (`last.first`) and the other is held by an outer-block `var`, even when
  another function links them, as long as nothing the function made leaves it and that function is called nowhere
  else (the one reached through the attribute points back); when one leaves it, another function called from
  elsewhere too links them, or a function that calls itself links the pair the other way one attribute deeper, the
  pair is freed by that count instead. A function that calls itself one attribute deeper each call (`pair_down(link.next, second)`) links a pair
  like any other function. An attribute whose default names its own function (`var act:
  Function<Nothing> = rest`) is freed with its object when it is only called, narrowed or set to `null`;
  `copy()` binds the copy's value to the copy. Freeing takes no stack per level: a structure a million levels deep
  frees wherever its depth is (first child, `left`, last link), so build it the way that reads best.
- Singletons are bound once above the attributes (`uses console = Console()`), never called inline and never passed: a
  parameter typed by a singleton class is removed by the compiler, or refused when it can't tell what to write. A `type`
  or `$name` parameter takes a singleton like any other class.
- `console.print` and `console.error` end a line; `console.write('output', "", text)` writes without one (`'error'` for the
  error stream). Color a piece with `Console.Styled(value, look)`: on a terminal only, so output and tests stay plain.
- An attribute the constructor fills on every path has no default (`var pet: Pet`), written below the attributes
  with one; nothing may read it before the constructor gives it (no earlier line, called function, `this` or
  default; a default only naming a function, `var act: Function<Nothing> = rest`, reads nothing until
  something calls `act`); every other attribute has a real default, never `var pet: Pet = null` (`null` only goes where a `T?` is
  wanted).
- Files the program carries in its executable are preloaded, never read beside it at run time: `preload "assets"`
  (written like `load`, a folder or one file) and `uses assets = Volume("assets")` beside the attributes, named by the
  last folder as spelled on disk; `assets.file("levels/first.txt")` is a read-only `File` whose path is
  `assets://levels/first.txt`. A `preload` no `Volume` reads, or a `Volume` nothing preloads, is an error.
- Write the literal, not its type: `var grow = 0.0`, `var count = 0`, `var scale = 1.0` (a `Float`/`Integer` written
  beside a literal that already says it is removed with a `fixed:` line, `var scale: Float = 1` becoming
  `var scale = 1.0`; `Long`, `Double`, `T?`, a `type` or a union stay), and leave out the `<...>` literal arguments
  decide: `Vector3(1.2, 1.3, 1.8)`, not `Vector3<Float>(...)` (rewritten the same way), in a list literal and in
  markup too; `List<Integer>()` and a
  construction with a non-literal argument keep theirs. A type written beside such a construction goes too:
  `var spot: Vector3<Float> = Vector3(1.0, 2.0, 3.0)` becomes `var spot = Vector3(1.0, 2.0, 3.0)` (`T?`, a `type`,
  a union, a parent class or a non-literal argument keep it). None is fixed in a generic class, a walk's copy or a
  file with markup.
- An attribute's type may be left out when the compiler reads it from the default's signatures, as a local's: a literal,
  a list or dictionary literal (a literal is the library's type whatever the class is named), a constructor (a generic
  one's `<...>` read from its arguments, `var still = Vector3(0.0, 0.0, 0.0)`, in a list literal too, `[Vector3(0.0, 1.0, 0.0)]`), a class's function (`var full = Thing.Full()` is what `Full` answers),
  another attribute, a member read (`class.source_files`), a `[ ]` read or a chain of calls whose functions declare their
  answers (`var texture = _source.with_layer("a").texture()`). A default that reads its own type through other
  attributes (`var a = b.next()` beside `var b = a.next()`) is an error naming the circle, and one answering nothing or
  only `null` needs `var base: Thing = ...`.
- JSON is the class `Json` (`value`: a union of `Double`, `String`, `Boolean`, `List<Json>`, `Dictionary<String, Json>`):
  `var json: Json = order` (`Json?` when it holds a `Float` or `Double`: null for infinity or not-a-number; `[]` is an empty list, `{}` an empty object; a literal there is that JSON, `{"name": user_name, "age": 3}`, each value a Json, a text kept as text and never parsed, a `T?` that is null a JSON null), `var read: Order? = json`, `json.text`, `var json: Json? = text` reads JSON text (a text
  is held by `json.value = text`), and chained lookups
  `json["player"]["name"]` that answer a `Json` with a null value when missing. A class
  with special needs writes `Json(from: X)` in the program's reopen of `Json`.
- Between Spite programs and for saves, `var bytes: Buffer = value` and `var read: T? = bytes` carry every value a message holds
  with no code of yours, a lone number, text or `Boolean` included: an enum as its number (number an enum's values
  with `=` so saves survive reordering), `T?`,
  lists and dictionaries of them, a `Class` as its `.fingerprint` (read back from `Class.instances`, the program's own
  classes), and a value held through a `type` of attributes as those attributes (read back as the `type`'s object). Not
  a union, a function value, or a `type` asking for a function or for `class`; the reader makes a class with constructor arguments
  only when its constructor just stores each parameter in a public attribute (`Vector3<Float>`, `Color`). An attribute holding another object crosses as a copy; to name
  an object the other end has, give it a number and write that. What to send, when and to whom is the program's.
- A `[` on a new line starts a list literal, never an index into the line above: `[Root].each(registry.register)`
  is a statement of its own.
- Every place names what it holds: an attribute, a parameter, an answer, a local and a generic's value are a class, a
  union of classes, a `type` of what the value is used through, or a `$name`; no type stands for every class. A
  `type` or union with no members is an error too (only `Nothing` is empty). For "any object" write a `type` of what
  you use: every value has its class, so `type Shown { class: Class }` (what `console.debug` takes) takes any object,
  numbers too, and a component is a `Component`. `console.debug` shows a value with a `count` and a `get_at(index)`
  item by item (`[Parcel { weight: 3 }, null]`) and one with `keys()` and `values()` (both listed in the same order) entry by
  entry (`{"gold": 2}`), text quoted inside them too, so a collection class of your own shows its items by having them. `Class.instances` lists the program's classes. The language's own
  classes name what they hold too (no type only the compiler fills): `Attribute<Value>.value` is a `Value`, and a
  hole or any text of a value of a `type` needs each class reaching it to have its own `String(from:)` (`'Crate' does not fit type
  'Printable': a value shows as text through String(from: Crate), and there is none; ...`); one holding none shows `null`. Only
  `Console.Printable` promises a text, so a `List<Console.Printable>` prints whole and a `List<Part>` of your own `type Part`
  is shown item by item, even if each class fitting it has a text. `troll.attributes[declaration]` is troll's `Attribute<...>`
  everywhere, in a walk or a template too: read and write the field through `.value`
  (`copy.attributes[attribute].value = price.attributes[attribute].value`); any other declaration as the key, in a
  walk too, must be of troll's own class and kept in a `var` given once, and `troll.attributes[health].value` read
  straight off it is troll's `health` with its own type (an `Integer` adds and prints), as is `.value` off a literal
  name and off a `Attribute` kept in a `var` given once from either (`var bound = troll.attributes[health]`, the
  field as it was then). Inside its own class it is bare,
  `attributes[declaration]`, as for its own attributes (`this.attributes` is refused). `troll[attribute]` is `troll.get_at(attribute)` there too, refused on a class without `get_at`; a dictionary takes the walked
  attribute as it is, `keys[attribute]`, keyed by declarations or by their names.
- A function taking a `union` or a `type`, or a generic of one (`List<Shown>`, `List<Named>`), is compiled once per
  argument type a call hands it, and each copy is checked as if written for that type: `shown(healths)` with a
  `List<Health>` compiles while the body only does what a `List<Health>` can, and `items.append(sword)` in it is
  `a Sword cannot be used where a Health is needed: ..., in its copy for (List<Health>) that the call at line 3 in
  Armory.Armory makes`. A list is never cast: a value whose class is known only while running reaches the function as written. Constructors are copied too, and a variadic parameter whose values are all of one class. A copy never reads a line another way: in `func kind_of(value: Console.Printable)`, `value.class` is the value's own class even when an `Attribute` (whose `attribute.class` is its declared class) is handed in.
- `list.sum()` adds the members with their own `+` (numbers, text, any class with `sum(other)`) and answers a `T?`,
  `null` when empty; `list.sum_by(measure)` adds what a function answers for each, in the number class it answers (`Float`, `Long`, `Integer`, ...).
- Bytes are a `Buffer` (`Buffer()`, `append(byte)`, its size `filled_bytes`, no reading position: `read_<number>_at(at)`, `slice(at)`), never a list: `List<Byte>` is an error, written or made (a literal
  of `Byte` items, except `var bytes = [a, b]`, rewritten to `Buffer()` and appends, a call answering one such as `map_<member>` over a `Byte` attribute, a generic class of yours bound
  to `Byte` that keeps a list of it).
- One character of a text is a `Rune`, not a `String`: `text[index]` answers a `Rune?` (byte index; `null` inside a
  character), `rune.unicode` is its number, `Rune(233)` makes one, and its text is `var character: String = rune`. `letter == "/"`
  compares runes: `==` becomes `equals`, and `"/"` casts through `Rune(from: String)` (one character; other text, damaged bytes included, is `null`, so the comparison is false).
- A `String` is immutable: no function writes into it, each answers a new text. Build text by assigning the name a new
  one: `text = "{text}{piece}"`, `text = text + piece`, one character from its number `text = "{text}{Rune(code)}"`
  (appended in place when nothing else holds the text, so a loop of these is linear). `second = first` names the same
  text; `second = "{second}A"` leaves `first` as it was. Bytes become text with `buffer.read_as_string()`.
- `a == b` and `a != b` are `a.equals(b)`: `b` casts to what `equals` takes (the class itself without an `equals`),
  so comparing a `Price` with `"cost"` is a compile error naming `Price(from: String)` unless that cast exists; a text is
  no exception. With a `String(from: Price)` and no such cast it is refused naming the fixes: `"cost" == price`, or
  comparing its text (`var price_text: String = price`, then `price_text == "cost"`). Never expect a comparison across types to be `false`.
- Every class has `equals`: one without its own compares every attribute with that attribute's `==` (private ones
  too, back references such as `parent` included; cycles never loop), so two `Point(1, 2)` are equal, a deep copy
  equals its original, and `list.contains(item)` finds an equal item. A value typed by a `type` or a union
  compares through the class it holds: the same class calls its `equals`, different classes are not equal, two `null`s
  are equal and `null` never equals a value. Two function values are equal when they are the same function on equal
  instances (`reader.changed == other_reader.changed` asks `reader == other_reader`; another function is never equal),
  so `handlers.index_of(screen.show)`, `contains` and `handlers.remove(screen.show)` find and remove a handler in a
  `List<Function<...>>`, generic code too; `===` on them asks for the same function on the very same instance.
  A function named without `()` where a value is wanted (`item.key.length`, a hole, an argument, a comparison
  with a value, a condition) is refused with `'key' is a function of Item: write 'key()'`.
  `==` always means `equals`. To ask whether two names hold the very same object write `a === b` (`a !== b` for
  not), and only where that is truly meant (a copy is a new object, a back reference points at this very node): it
  pins the object, so the compiler can no longer share a copy with its original. `===` works on objects of one class,
  on a `type` value and on a union of classes with no narrowing first (`part === wanted` with a `Part`
  from a list), between values of two `type`s (it compares the objects they hold), and a `T?` side needs none (two missing are the same); on a number, `Boolean`, `String` or enum it
  is an error naming `==`, and `a.is_same_instance(b)` written is refused naming `a === b`. A `Dictionary` keyed by an object still keys by identity.
- Only a generic class takes `<Type>`: `Phase<Integer>` on an enum, a union, a `type` or a number is an error. The
  entry class is never generic; put what needs `generic` lines in a class it makes. A union declared in a generic class
  may use its generics (`List<$left>`): each filled class has its own union.
- A union or `type` that two classes of a folder declare alike is moved by the compiler to the folder's class
  (`farm/farm.spite`, created if missing); every class inside the folder writes `Pet`, a class outside `Farm.Pet`.
- A union lists classes directly: an enum, a `type` or another union as a member is an error at its line; a class written
  with its codegen values (`Crate<Rope>`, `List<Integer>`) is a class of its own and a member like any other, and a
  `switch` names each copy with its values (`Crate<Rope>:` and `Crate<Lamp>:` are two cases). Write the
  inner union's classes into the outer one; for an enum (also `Player.Job`), add the other case to its values, write
  `Mood?` when the other case is no value, or list a class that holds it; for a `type`, list the classes that fit, or take the `type` itself where
  any class that fits will do (a function taking one is copied per class). Every member
  error points at the member's own line, and a union in a generic class nothing makes is checked all the same.
  A union has at least two different members (one written twice counts once); for one class, write the class itself
  (the compiler does it for you).
- Name another class's union or `type` through its class, never bare and never by declaring a copy: `Sibling.Type` in
  the same folder, `Folder.Class.Type` from elsewhere, bare only inside the declaring class and the classes nested in
  it (`func shown(component: Framework.Component)`). It compiles
  exactly as a copy declared in your own class would, so a shared `type` serves wherever several classes meet.
- A class of the file's own folder is written plain, never through that folder: inside `sidebar/`,
  `Picker()`, `List<Picker>`, `Picker.Mode`, `<ClassPicker />`. `Sidebar.Picker` there is rewritten to `Picker` with a
  `fixed:` line, unless the class itself declares a `Picker` (then the path is what tells them apart).
- The compiler fixes what has one fix, and prints `fixed:` for each: declarations out of order, a local or parameter
  with one right spelling, a file or folder of the program with one right spelling (renamed on the disk with every
  `load` naming it: `ToolHelper.spite` becomes `tool_helper.spite`), a keyword one letter off, `import "folder"` or `require "folder"` on its own line inside a function (becomes `load "folder"`), a local or attribute that does nothing and is never read, a
  `load` nothing names (a name in any file of a loaded folder counts, reached or not), a `load` of the standard library (every program has it with no `load`; `--standard-library-path=<folder>` names another), a line ending in `\r\n` or `\r` (a
  Spite file ends every line with `\n`), a check on a proven value (never a truth test on a number, text, list or `Buffer`, which may still be `0` or empty), a `crash` or `fallback` whose condition is known to hold while compiling, an `if` or `while` decided while compiling (never a check that reads a `Build` setting: another build answers it otherwise, so it stays in the file), a class test the value's class already answers (`item == Item` on an `Item` becomes `true`, `ready and item.class == Item` becomes `ready`), statements after a `return`, borrowed syntax with one Spite spelling (`+=`, `++`, `&&`, `||`, `!`, a line-ending `;`, `&Type`, `let`/`const`, `fn`/`def`, `nil`, `elif`, `new X(`, `this.name`, `load("x")`, `2.5e3`, `1__000`), `value[attribute]` in a template over attributes, on a class without `get_at` and `set_at` (becomes `value.attributes[attribute].value`), abbreviated spellings (`sqrt()`, `abs()`, `upper()`), `'word'` where text is wanted, an unknown type with one class it can mean, a class's `type` named outside it, an operator's function called by name (`a.sum(b)`, `names.get_at(0)`, `get_negated()`), `creature == Fish` (becomes `creature.class == Fish`), a getter or setter called by name, a cast constructor called by name where the place already casts, `<...>` on a class that is not generic, an empty constructor, `"a " + name` (becomes `"a {name}"`), an `if` holding only an `if`, a local only returned, and a member named outside snake_case (renamed in every file). A choice stays
  an error. Fixes are written only inside the root's namespace (the program's folder and the `spite/` beside it): a
  loaded package, a loaded folder, a repository pinned to a commit and the standard library are never rewritten, so a
  mistake with one fix there is the error naming the package's file, which the package's own compile (`--validate-unreached` in its
  folder) fixes, except the order of a file: one of the program's own repository (nearest `.git` at or above the
  program) is grouped wherever it sits, one outside it is never refused over its order; what the compiler removes only because of this program's reach (a copy or check across any call or
  through a getter, a value proven present only in this program) stays in the package with no error, so a loaded file
  is judged the same whoever loads it. A check or `if` it would remove because of a narrowing
  stays when a later call or loop pass takes that narrowing back: the compile fails on that instead.
- To tell readers that something changed, hold an `Observer<Value>`: one per watched field, private and named after
  it (`_helmet_observer`), told with `notify(value)` after the field changes; readers `subscribe` one of their
  functions. A `List` or a `Dictionary` tells its own changes (`names.subscribe(rows.changed)`, a `ListChange<T>`
  with `kind`, `index` and `item`). Never keep your own list of function values for this, and never guard a `notify`:
  an observer type nothing subscribes to is left out by the compiler, field and calls. A subscribed function never
  keeps its reader alive, and subscribing thousands costs the same per call as subscribing one.

## Installing this skill in a project

Copy this folder (`SKILL.md` and `reference.md`) into the project's `.claude/skills/spite/`, or into
`~/.claude/skills/spite/` for every project.
