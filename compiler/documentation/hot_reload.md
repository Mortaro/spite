# Hot reload

You save a file, and the running program goes on with the new code and with everything it held:

    spite: rebuilt Monster

This page explains how the compiler and the program do that together. [repl.md](../../documentation/repl.md) says what a reload may
change, for the morons who use it. [Development builds](development_builds.md) explains how such a program starts.

## A save, from start to end

1. A watcher in the program notices the saved file. At its next check point, the program asks the **compile server** for the new code. The server is a
   second process that keeps the whole compiled program in memory.
2. The server reads the changed file, builds its functions again, and compares them with what the program runs.
3. It writes the changed functions into a small library file, laid out for the place in memory where it will go.
4. The program copies the library in and writes a **jump** at the start of each changed function, so that every call now reaches the new code.
5. It settles the objects: new attributes get their values, and changed defaults reach the objects that still have the old ones.
6. The server then proves the whole program with the new code. If a proof fails, the program prints the error.

The program never stands still for this. It asks, goes on with the code it has, and takes the answer at a later check point.

Most changes take this quick way. The others are compiled in full, by a compiler that the server starts, and are then swapped in in the same way.

None of this is in a build without hot reload: no room for a jump, no watcher and no reload code.

## The parts

- **The room for a jump.** Every function starts with its own code, and eight bytes of room lie before it. Calls, function values and threads all go to
  the function's start, so the jump that a change writes there [redirects all of them](#a-function-gets-its-jump-when-it-changes). Functions start on 32 bytes
  here, so that the code of one doesn't depend on where it lands.
- **The manifest**, `<program>.build_host` with the changes in `<program>.reload_host`, says what the running program has. A reload is compiled against it.
- **The reloader** is ordinary Spite in the standard library: `Spite.HotReload`, with a part for Windows. The compiler writes only
  `Spite.ReloadPoint`, which holds what differs from build to build: the folder, the flags, the folders to watch.
- **The check point** is where a program can take new code: at the end of each pass of a loop in the program's own code, around each call that waits, and
  inside `Program.sleep`. It costs one read of a flag, which a helper thread raises every 25 ms.
- **The library**, `<program>.reload_<n>`, holds the new and changed functions. A call to a function that the program already has goes to that function's
  start, state that the program has is used where it is, and new state comes with the library.
- **The room.** The program reserves 960 MB of addresses 1 GB above itself at its start, near enough for every 32-bit reference. It
  doesn't wait for the first reload, since each thread of a development build reserves 1 GB for its stack, and the system may place
  one there. Where something lies there already, it tries the next 63 places, 1 MB apart, which are all near enough too. A library is never
  unloaded, since a call may still be running in it and values may still point into it.
- **The end of the program.** What a program frees at its end may come from a reload. So `_start` calls a function `_ends`,
  which a reload can change like any other. From then on, a `dispose_foreign_resources()` that loops or sleeps reaches no reload code any more.

## The manifest

One fact on each line, with tabs between the fields:

| Line | Holds |
|---|---|
| `function <key> <start> <digest> <class>` | each function: where it starts, the digest of its machine code and its class |
| `lowered <key> <digest>` | what its [low representation](low_representation.md) was |
| `waiting <key>` | a function that [waits for its first call](development_builds.md#a-function-waits-for-its-first-call) |
| `standard <class>` | a class that only the library writes: [a save doesn't name it](#a-save-names-only-what-you-wrote) |
| `made <key>` | a function the compiler made out of your code, such as the copy of a walked function for one item: a reload that drops one doesn't say `removed` |
| `removed <key>` | a function a save took away and an answer named: later saves don't name it again, until one brings it back |
| `state <name> <address>` | a singleton, a static object, a counter |
| `import <name> <address>`, `library <name> <address>` | the system functions it can call |
| `class <key> <id> <layout>`, `enum <key> <values>` | so that objects and values keep their meaning |
| `default <attribute> <bits> <bytes>` | a default that is a literal, or [how a setting of `Build` is written](#a-changed-setting-of-build-is-made-again) |
| `held <type> <class>` | a class the `type` [was given](#a-type-keeps-every-class-the-running-program-gave-it) |
| `unread <attribute>` | a default that is [never made](#a-reload-makes-a-default-it-reads-again) |
| `quick <name> <kinds> <answer>` | a function that a line can [call without a compile](#a-line-that-only-calls-a-function) |
| `session <variable>` | a variable a typed line declared |
| `file <path> <digest>` | each file of the program |
| `called <key> <digest>` | what one of the program's own functions [takes and answers](#a-function-that-takes-other-things-is-a-new-one) |
| `old <key> <attributes>` | an old body that may still be called, and [what it reads](#an-old-body-never-reads-an-attribute-that-is-gone) |
| `reads <key> <attributes>`, `callers <key> <keys>`, `stops <key>` | what a function of the program reads or writes, who calls it (`!`: code that may be stopped), and that it [may be stopped itself](#an-old-body-never-reads-an-attribute-that-is-gone) |

The first line names the form of the manifest. A manifest of another form, or one with a line that cannot be read, is answered as no manifest: a reload asks for the program
to be built again, and a kept build is [built again](#a-run-starts-from-the-kept-build) instead of started.

It is not written as JSON, because each typed line and each save reads all of it back and compares it with what it says now: for a program of a few lines that is 380 KB in this form and 730 KB in JSON,
and a typed line took 118 ms instead of 72.

**Digests don't depend on places.** A digest of machine code leaves out each reference to somewhere else and puts in the name of what it refers to, so
the same code has the same digest wherever it lies. The number of a foreign call, which a fault report turns into a name and a line, is worked out from its text for the
same reason. Each library brings the table of all of them, the program's and its own.

**State is found by name.** Every piece of data that lowering makes for state gets a name there. State that the generators' routines and a development build add gets
its name on the line after it is made, and `tests/attributes/compiler_names_every_state_it_writes` reads the source for one that doesn't. If changed code reaches data that has neither a name nor a constant
value, the reload is refused.

**Classes keep their ids**, since every object carries one. A new class gets the next free id. A literal object, which has no name, is known by the function that
writes it, by its attributes, and by its place among the literals of the same form there. So a literal that you add before another one doesn't take its id.

The build writes its manifest whole, as `<program>.build_host`. It never changes while the program runs. `<program>.reload_host` holds only what has changed since, line by
line (`Model.ManifestChanges`): `= <line> <count>` takes lines of `build_host`, `+` begins a new line, and `.` ends the file, so a half written one is no manifest. Its second
line is the digest of the `build_host` it was made against. Before the first reload it says `unchanged`. So a save writes about as much as its own code, and everything still
lies on the disk when the compile server crashes.

A reload writes the next changes as `<program>.reload_pending`, and the program renames that file when the code is in. So `build_host` with `reload_host` always describes
the code that runs.

### What a reload never writes is read only

A reload writes the state that the manifest names. It never writes constants without a name, such as the words of a crash or a decimal: a library brings its own copies
of those it reads. So they lie in the read-only part of the executable (`read_only_labels` in `x64/patched/`), and the system counts them as memory only when they are read. For
a large program that is tens of megabytes less at the start. A constant that the manifest names stays writable.

## A reload is refused when

- the program doesn't compile,
- the values of an enum change in another way than by new ones at the end,
- a class gets more attributes than its objects [have room for](#a-reload-moves-objects-to-new-attributes),
- it removes an attribute, or changes its type, and [an old body that may still be called reads it](#an-old-body-never-reads-an-attribute-that-is-gone),
- a function writes more or fewer literal objects of one form than before, since nobody could say which running object came from which literal,
- the routines that all functions share are compiled differently,
- changed code reaches state without a name,
- the room for new code is full,
- a held child would no longer [keep its parent](proofs.md#a-held-child-keeps-its-parent), since the program may hold one that does.

The program then keeps all of its code.

## Swapping

### A function that takes other things is a new one

A call goes to the function's start, and code that still runs hands over what the function took when that code was written. So when a save changes the types, the number or the order
of a function's parameters, or the type of its answer, the old start gets no jump to the new body. The new body gets a start of its own, like a function the program never
had (`RenewedFunctions`, mortaro/spite#1486):

- **Code that still runs**, such as the program's own loop, and a function value that was taken before the save keep the old start. That leads to the old body.
- **Every function that calls it** is written again, also one whose own code came out the same, and calls the new start.
- **An entry that the compiler wrote** for such a function is renewed with it: the one of a function value that holds its owner back, of a callback from C, of started work.

`FunctionModel.call_form` tells whether a call still fits: a digest of the types, followed by the names if two parameters have the same type, since then only the names show
that they changed places. A parameter that only gets a new name keeps the function as it is. The manifest keeps the form for the program's own functions.

A setter, a constructor and a function of a generic class are functions like any other here.

**What stays behind** is the old body, as with every replaced body: a library is never unloaded. It is a fixed amount for each function that
changed, and it doesn't grow while the program runs.

**A function that still waited for its first call has no old body.** If running code calls it for the first time after such a save, the program stops at that call and says
that no function starts there.

### Started work finishes in the code it began in

A [started call](optimizations.md#any-call-the-frame-reaches-that-waits-is-started) that waits keeps its registers in a frame of its own, and is stepped again
when its wait is over. If the next step went in at the function's start, a save that changed the function would run the new body with the old frame: another
numbering of the registers, another size, and the program crashed at the first step after the reload (mortaro/spite#1139). The start is where a reload
[writes its jump](#a-function-gets-its-jump-when-it-changes), so a step goes in by **its resuming entry** instead: a few bytes after the function's last
instruction that do its first one, `push rbp`, and jump on to the instruction behind it (`write_the_resuming_entry`). Nothing writes into these bytes, and the
reload library copies them with the function. So each time a step stops to wait, it writes the address of that entry into its frame (`note_the_body_it_waits_in`,
an address that `is_its_own_body`), and the next step, by the scheduler or by the step that waits for it (`step_where_it_waits`), goes there. A function that
waits for its first call has no body yet and never stops to wait, so it has no such entry.

- **Work that was waiting when the save came** finishes on the old code, as a loop that runs does. What it calls goes through the slots, so it gets the new code.
- **Work started after the save** begins in the new code, since its first step goes through the slot.
- **The reload never waits for started work**, however long it runs: it stops its thread at the next check point, as any other.

Only a build that swaps code does this; another build steps by the function's name.

### An old body never reads an attribute that is gone

A running body that is called as it was knows the objects as they were. An attribute that a save removes or gives another type keeps nothing in objects made
later, and its place may be given to another one. So a reload is refused if an old body that may still be called reads such an attribute, whether both changed in one save or one after the
other.

The manifest holds what this needs, for the program's own functions. Every compile adds to it (`RunningBodies`), so it always fits the code that runs:

- **Who calls each function.** Callers are never taken out again: the program's own loop may still run a body from many saves ago, and calls what that body names.
- **Which functions a check point can stop**: those with a loop, those that wait or call something unknown, and those that call one of them.
- **What each body reads or writes.**

An old body may still be called if a function that a check point can stop calls it, or another old body of which the same is true. If only functions that always
run to their end between two check points call it, nobody can call the old body once the new code is in, and nothing is refused. After the swap the manifest names each
old body that may still be called, so a later save is judged too.

The program doesn't tell when the last caller has returned, so the refusal lasts until the next start. It names the function and the attribute, and
putting the attribute back lets the save in. These cases refuse, always only if the old body reads or writes the attribute:

| The old body is called by | Why |
|---|---|
| a loop that never ends, such as the program's own | it does call it, on every pass |
| a function that has a loop or waits, or calls one that does | the save may have come while it ran, even if it ended long ago |
| whoever holds it as a function value | nothing counts who does |
| a function that C calls back or that runs as started work, or what one of them calls | another thread may stand in it while the new code goes in |

### A function gets its jump when it changes

A function nobody changed runs as it is: its start is its own first instruction, as in a release build, and no call pays for a
detour (D5434). The way is Microsoft's hot patching:

- **The room.** The eight bytes before each start are padding that nothing runs, and the first instruction of each function is at
  least two bytes long. A development build's frame begins with `push rbp`, so there it is written in its two-byte form, `40 55`.
  A function that waits for its first call starts with its call of the stub, five bytes.
- **The first change** of a function writes `jmp <new body>` into the last five bytes of the room, and then the two bytes
  `EB F9` over the start: a short jump back into the room. Both land in one write.
- **A later change** writes only the distance in the room. The start already leads there.
- The new code lies in the room kept 1 GB above the program, so the distance fits in 32 bits, and the compile server refuses a
  library whose jump would not reach (`the new code of '<key>' lands too far from the program to reach it`).

A thread stops only at a check point or a wait, never inside the first two bytes of a function, and a thread that C calls back
into goes through them whole or not at all, since two bytes inside one word are written at once. Every other thread is stopped
while the jumps are written (`_stop_the_other_threads` around them, the same stop [a reload settles
with](#a-reload-settles-with-every-other-thread-stopped)).

Code is written through `_write_code`, the one part that each system does in its own way:

- **Linux** never makes the page writable. It maps a fresh page, copies the running one into it with the jump, makes it runnable,
  and moves it over the old one with `mremap`. A thread that runs there meanwhile runs the old page or the new one, both whole.
- **Windows** can't put another page in the place of one of the executable's own. So it takes the right to run from the page, makes it
  writable, writes, and turns both round again. While that lasts, [nothing may run on the page](#windows-writes-code-from-a-page-of-its-own).

So on both systems a page of code is either writable or runnable, and never both at once.

Each of these system calls makes its own `DynamicLibrary` in the function that calls it, the form the compiler follows while
compiling ([a declaration only a call reads is never made](optimizations.md#a-declaration-only-a-call-reads-is-never-made)), so a
build that swaps code carries no declaration and no reflection for them.

What stays in memory for a change is the page the jump was written into, once for each page. The program has no slot: a function that never
changes costs nothing in writable memory.

### A change reaches every copy of a function

A function may stand in the program more than once, and a change has to reach each of them:

- **Inside other functions**: never here. A build that swaps code
  [inlines nothing](optimizations.md#small-functions-are-inlined) and writes no copy of a callee for one call, so every caller goes through the
  function's start. The callers themselves keep their own code when it changes.
- **Once for each type**: `Pot<Integer>.told` and `Pot<String>.told` are two functions with two starts. A save that changes the generic class writes
  both again, and each start gets its jump.

### Windows writes code from a page of its own

Between the two calls of `VirtualProtect` the page with the jump can't run. Two kinds of thread would fall over that: the one that
writes, since `_write_code` and what it calls are ordinary functions of the program that may lie on that very page, and any thread that comes
back from C or looks whether the stop is over. Being stopped doesn't help there, since a stopped thread still runs the program's code to wait.

So the program makes a page with a little machine code at its first write (`_make_the_writing_page`), and no jump is ever written into that one. It is filled
while it is writable and then only runs, as a library does. Two routines stand in it, and a second page behind it holds a counter:

| Routine | What it does |
|---|---|
| **the writing** (address, bytes, count) | adds 1 to the counter, makes the pages writable and no longer runnable, moves the bytes, makes the pages runnable and no longer writable, adds 1 to the counter, answers whether the system did it |
| **the fault handler** (the first that the system asks) | looks only at a fault because a page can't run, and leaves every other one to the next handler |

The handler decides so about a page that couldn't run:

1. The counter is odd, so a write is going on: it rests for a millisecond and looks again.
2. The system says that the page can run: the write has ended since the fault. The thread goes on at the same instruction.
3. The counter has changed since step 1: another write came in between, so it looks again.
4. Otherwise it's a real fault, and the next handler [reports it](../../documentation/failure.md#what-a-native-fault-reports).

So no thread can ever run half of a jump: it finds the old bytes, or waits and finds the new ones.

The machine code stands in `standard_library/windows/spite/hot_reload.spite`, one text for each step. Distances inside it are fixed: the handler begins at byte 96, the addresses
of `VirtualProtect`, `VirtualQuery` and `Sleep` at byte 512, and the counter at byte 4096.

### A library is runnable or writable

A library's code fills whole pages, and its data begins on the page after. The program maps the library writable, copies it in,
and then makes its code runnable and no longer writable. Its data stays writable and never runs.

### System functions a reload adds

New code may call a function of the system that the program never imported. The library has an empty cell for each such function. Before any jump is written, the
program fills the cells with `LoadLibraryExW`, which looks only in the system's folder, and `GetProcAddress`. If the system lacks the function, the reload is refused. On Linux, a build that swaps code
[already has all of them](architecture.md#the-linux-target).

### Crash reports inside reloaded code

A crash report turns an address into a file, a line and a function with [tables in the executable](optimizations.md#each-text-a-crash-report-reads-is-written-once).
Each library brings its own: where its code starts and ends, its places and its calls. The records are linked from the newest to the oldest, and the
fault handler looks for the one that holds the address. Such a frame says `at=reload+0x...`.

### The record of fallbacks is there from the start

A crash report ends with [the fallbacks before it](../../documentation/failure.md#what-a-crash-reports), which `Spite.Asserts` holds. A program without a
`fallback` has none to tell, and its release build leaves the class out. A build that swaps code always has it. Otherwise the save that brings the first `fallback`, or
takes the last one away, would change every crash in the program and in the library, and a reload that changes the library's own report
[is refused](#a-reload-is-refused-when).

### A changed default reaches the objects already made

If you change `var health = 30` to `50`, the objects that still have 30 get 50. After the swap, `_reload_settle` walks through all live objects, which it finds
[in the allocator's own memory](optimizations.md#a-hot-reload-build-finds-its-objects-in-the-allocators-chunks), and writes the new default where the old one still
stands. A value that the program wrote is left alone. Texts are compared by content. It includes attributes that the program adds to a class of the library,
and so its settings in `Environment`.

A default that makes an object, such as `var insets = Insets(4)`, has no value to keep in the manifest. So a quick reload keeps the statements of the old
`_attribute_defaults` that made it (`OldObjectDefaults`). The settling makes the old default once for each class, at the first object of that class it finds
(`the_old_default`, which keeps it for the walk), and compares every object with it, with `==` (`settle_the_objects`). So a constructor that prints or opens
something runs once at a save, not once for each object, and the old default is let go when the walk is done. Only where they are equal does the new default
go in: an object whose attribute the program replaced, or whose default object it changed inside, keeps what it has. A reload compiled in full has no old
statements, and leaves every object as it is.

Objects made after the save get the new default too: every constructor starts with the class's defaults, so a save that changes one builds the
class's constructors again with it (`QuickReload.starts_with_a_changed_default`).

`_reload_settle` runs once for each reload. The library reaches it through `_settle_the_reload()`, a function without a body that means nothing in other builds.

### A reload settles with every other thread stopped

While the objects are walked, no other thread may make, free or write one. So the program counts the threads that are running its code:

- A thread counts itself when it starts. Code that C calls back counts itself on the way in.
- Around everything that waits, such as a call into C, a sleep, a lock or a join, a thread leaves the count and comes back after it. On coming back it
  stays there until the stop is over.
- At a check point it does the same.

The reloading thread asks for the stop and waits until it is the only one counted. If that takes more than two seconds, it says so once. The routines are
written by `ThreadStopWriting` and the brackets around waits by `WaitBrackets`.

### A thread that holds a singleton's lock is not stopped

If a thread were stopped inside a locked singleton, a default that reads this singleton would wait for ever. So a thread that holds such a lock stays
counted and isn't stopped until it has let the lock go.

### A reload refreshes what reflection answers

A [reflection](../../documentation/reflection.md) object is made when the program first asks for it, by a function that fills it. If a save changes that
function, `_reload_settle` fills the same object again. So a program that holds `Monster.functions` sees the new ones. It runs the fill on whichever thread reaches
the check point, so in a build that swaps code every fill and what it calls count atomically, whoever else calls them (`AloneCounts.settle_with`): the count a
function keeps is part of its digest, and it is settled before the fills are compared. The two steps around a wait, which let a reload stop the other threads, are
part of the digest too, so a fill gets them first (`WaitBrackets.bracket_a_function`).

### A line may describe a class for the first time

A typed value is shown through what the program can say about its class. In a program that never asked for that, the first line that shows a value asks for reflection
objects the running program has no function for. Such an object is made when it is first asked for, so no running code has to change: the server builds what is missing
together with the line (`QuickReload.describe_what_is_new`).

It uses the step with which every build describes its classes (`Builder.fill_the_reflection`), until nothing is missing. That step also brings up to date what the
new code changes about objects described before: a fill that has more to tell now, a function that finds a declaration by its value, `Class.make`. Each of them whose
code came out different is written too, and `_reload_settle` fills the objects made already again. The step runs only when the new code asks for a description or
hands a class to a `type`, or when a class of a changed file is described. The passes and the lowering of the start rewrite the kept fills where they stand, so a fill
counts as made again only if its text changed since the question came (`BuiltTexts.says_something_new`), and is then compared with the text it was first built with.

### A line may use a class nothing used before

A class that nothing in the program names isn't read by a build. The first typed line that names it makes the server read its file, and the manifest lists that file from
then on. So the server keeps the file as it keeps every other file once the line is taken: its digest, its tree and what its classes look like
(`QuickReload.keep_the_new_classes`). The next question finds what the program runs, and a save of that file goes the quick way.

A compile of the whole program lists only the files it read (`ReloadFacts.add_the_files`): it leaves out a class that only an earlier line or an earlier save used, and a
server that starts after it knows nothing of the class. If the whole compile was for a line that names the class, the manifest does list its file: the server goes on as long
as the file is still on the disk as it ran, since it would build the same code from it (`RunningProgram.stands_on_the_disk`). A later line that names the class again gives it the number and the places it had
(`Layout.lay_out_a_new_class`). If its attributes or the values of its enums changed meanwhile, the line is compiled whole, which checks what the running objects allow
(`RunningProgram.class_unlike`).

### A reload moves objects to new attributes

In a build that swaps code, every object is made with spare room: as much again as its attributes take, and at least 64 bytes. When the attributes of a class
change, `Layout.lay_out_to_move` keeps every attribute with the same name and type where it is and puts new ones into the free places. So no object moves in
memory, and every reference to it stays good. The reload compiles a function that sets the new defaults, and `_reload_settle` calls it on every
object of the class. The value of a removed attribute is not released.

### An object a save subscribes gets a back word

An observer [holds the owner of a subscribed function back](proofs.md#a-function-subscribed-to-an-observer-holds-its-owner-back): it counts no reference, and the
owner has a back word that leads to the function values that point at it. In a program where no object of a class was ever subscribed, that class has no such
word. When a save subscribes the first one, the back word takes a free place like a new attribute, and the class's free function is written again, since it empties
what points at the object.

A class of the library gets no free places, so it can't take one later. `Spite.Tree.Place` needs the word as soon as a save or a typed line can leave a
[second place](markup.md#an-object-in-two-lists). So a build that swaps code gives it the word from the start (`Layout.hold_a_place_back`).

### A reload that changes the tags

A constructor that [assembles tags](markup.md) is written as two functions in these builds: what comes before the first tag, and `_live_assemble()` with the
tags. It also gets a number that is worked out from its text.

After a reload, `_live_reloaded` compares the number with the one that the component was assembled with. If they differ, it takes the children out and runs
`_live_assemble()` again. Each tag asks `_live_again_<name>()` for its object, which answers the one that it made before. So a tag that is still there keeps its
object and its state, a new tag makes one, and an object that no tag asks for stays out of the tree. Such an object still lives and hears the
same reload, after the component if it was made later. A wrapper would take its children back then, though the save took them out of it. So the component marks what
no longer stands under it (`Spite.Tree.Place.leave_out`), and a marked object leaves out its pieces on a reload, until something places it again. Tags are named by their path, such as
`panel_tag_2_caption_1`, so that adding one somewhere else doesn't change the others.

The children that a wrapper is handed are taken back in the same way, for the place under which they stood.

### A tag that moved is found again

A component holds each tag's object in an attribute, `_live_site_<name>`, and [a reload keeps an attribute by its name](#a-reload-moves-objects-to-new-attributes). So the
name says which tag is which (`TagNames`):

| Tag | Name |
|---|---|
| the second `Row` in the first `Panel` | `panel_tag_1_row_2` |
| `<Row key="b" />` in it | `panel_tag_1_row_keyed_kb`. It isn't counted, so its place doesn't matter (mortaro/spite#1442) |

The key is taken as it is written: its text, or the text of the expression. A sign that a name can't hold becomes its number, such as `x32x` for a space. The `k`
before it tells it from the count of a class named `Keyed`.

A tag that a save wraps in another one gets another path, and so another name. Before the class is laid out anew, `MovedTags` compares the tags that are gone with those
that are new, and a new one takes the place of one that is gone, if the class is the same (mortaro/spite#1443). It looks first for the same key, then for two without
a key, in the order they are written, and last for a tag that got its key with this save or lost it. Two different keys never fit. All this happens while compiling, in
`Layout.running_places`, so whoever asks what a class held gets the same answer.

Tags in an `if` or a `while` aren't named this way. They are matched [at every run](markup.md).

This works only if everything after the first tag is tags. A constructor that does other work there would do it twice, so a change of its tags is refused.

Every public attribute that a brace could read has a setter in these builds, even if none reads it now. The setter calls `_live_written("<name>")`, and
`_live_reads` says which pieces read that name. So a body that starts to read another attribute changes only `_live_reads`, and the save stays quick.

### A crash in a line or a swap leaves the program running

A crash normally ends the program. In a build that swaps code, a crash in a typed line, or in new code right after a swap, goes back to a kept place instead.
`Development.RescuedCrashes` puts this into the program, and other builds have `No.Rescue`, which writes nothing. There the generator's
`StoppedCrashes` ends a crashed program with the `program_ended` primitive, which each system writes in its own way.

A **rescue record** holds the registers, the stack pointer and an address to go on at. Every way a crash can end the program calls `_crash_rescue`, which looks
for an armed record of this thread, puts the registers back and goes on there.

- **A line** runs through `_crashed_calling(...)`, which arms the record, calls the line, and answers whether it crashed. The report is printed as always and
  is also kept for the answer.
- **A swap** can be taken back only at the end of a pass of a loop in the program's own code. That check point arms the record, and the reloader keeps the bytes
  its jumps replaced and the old manifest. If the new code crashes before the loop comes round again or its function returns, those bytes are
  written back, and the program goes on with the old code. A function called for the first time in between, such as one the crash report needs, is taken
  back with it and waits for its first call again. What the crashed code wrote stays. A save that arrives at another check point waits for such a one,
  up to 20 times, and is then swapped in without this protection. While a swap can still be taken back, every check point raises the flag again
  (`_swap_window_is_open()`), so the loop's own check point is reached on its next pass even when one inside the pass, such as in `Program.sleep`, answered the
  flag first. A crash many passes later in the same function therefore keeps the save. A busy loop inside the pass then comes to a check point on every one of its
  own passes, so the program looks for the server's files at most every 20 ms (`_is_time_to_look`), however often it is asked to.

A stack overflow uses up the page that guards the stack. `_rearm_the_stack_guard` sets it up again, so that the next one is caught too.

## The compile server

### A compile server translates a changed body alone

The run that starts the program also starts the server, in the background and in a console of its own. The server builds the program once, listens on a
free port that the system chooses, so it never takes one your program wants (`Tcp.Server.listen_at_any_free_port`), and writes the port and its own id
into `<program>.compile_server`. Everything it does is written to `<program>.compile_server.log`.

It answers a save itself (`QuickReload`) when

- it holds exactly the build that the program runs,
- the changed files declare the same things as before: the same classes, enums and function signatures. Changed defaults, new private attributes,
  [removed attributes](#a-removed-attribute-is-dropped), [attributes of another type](#an-attribute-of-another-type-is-laid-out-again),
  [enum values added last](#an-enum-value-added-last-is-swapped-in) and [new private functions](#a-new-private-function-is-swapped-in) are fine,
- and what the whole program rests on stays the same: which functions wait, which singletons are locked, what a function may write.

It then builds the functions of the changed files again, lowers those that came out different, and writes them as a library. Everything else gets the answer
`full` and is [compiled in full](#a-full-answer-is-compiled-by-the-server). When a class declares other things than before, the log names every line of the class
that is gone or new after `differing` (`ClassSkeletons.differing_lines`).

A public attribute with a new default also has every function that names it built again.

The functions it builds get the same rewrite as the first build that makes a list's observer only when something first
subscribes ([optimizations.md](optimizations.md#a-list-makes-its-observer-at-its-first-subscription)), so a
`subscribe` the save calls for the first time finds the list's observer missing and makes it.

### A web page cannot ask

The compile server and the REPL port listen on `127.0.0.1`, which a web page open in a browser on the same machine
reaches too (mortaro/spite#1280). A browser always sends its request line first, `METHOD target HTTP/1.1`, a WebSocket
handshake included, and a TLS handshake or any other binary start holds control bytes before its first newline. So a
connection whose first line ends in a word starting `HTTP/`, or holds a control byte other than a tab, is closed at
once: the compile server answers nothing of it, and the REPL closes it before any line of it is run, however the bytes
arrive. The REPL also drops a client that has not sent a whole first line ten seconds after it took it, so one that
never ends its line cannot keep the port from the next one. Every other program on the machine can still reach both
ports.

### The program asks the compile server itself

The program talks to the server over a socket on `127.0.0.1`. It sends `program <address> id=<id>`, with ` line` behind it when a
typed line waits for the answer. The address is where the next library goes. It gets the lines of the answer up to `end`. A server with another id answers `elsewhere`, since a port can have been taken over by the server of
another program.

The program never starts a compiler for a save. If no server is listening, because it is still building or starting again, a save waits and the program goes
on with its old code. A typed line waits too, for ten minutes at most, and says so, but [the program goes on](#a-line-is-compiled-while-the-program-goes-on).

### A save is compiled while the program goes on

A full compile takes seconds or more, and a game should go on drawing meanwhile. So the check point sends the question (`_asked_and_went_on`), leaves the connection open and
goes on. Each later check point looks whether the answer is there, without waiting for it. No thread is added for this, since a second thread would make counting
references slower everywhere.

- **A newer save is asked after the answer.** Of ten quick saves, at most one is being answered and one waits, for the newest files.
- **Finished code is taken, even if a newer save waits.** The server counts the code it handed out as running. If the program dropped it, the server would know another program than the one that
  runs, and would have to build everything for the newer save (mortaro/spite#1924). So the program swaps it in and asks again at once.
- **An answer without finished code is dropped** when a newer save waits: errors that may be corrected already, or a full compile, after which the next server starts from what runs.
- **What the compiler repaired is no newer save.** A full compile may write a repaired source file back, and the program sees that like a save. The answer then holds it already:
  [the content decides](#the-content-decides-whether-a-save-is-newer).
- **An answer is made for one address.** If a typed line took that room meanwhile, the program asks again for the next one.
- **A typed line waits for the save** that is being answered, and is asked after it.
- **A full compile is announced once.** The server first answers `compiles in full`, and the program prints that it goes on with the code it has.
- **When the program ends**, the connection closes, and nobody waits for the answer.
- **Only a changed source file is waited for.** A save may still be going on, so the check point waits until 100 ms have passed without a new change. The server writes the
  new code into `.spite`, which lies in a watched folder too: that is no save, so the program does not wait for it (`_saved_files`).

A program that was started alone does wait at its check point.

### A line is compiled while the program goes on

A typed line needs its code before it can run, but the program doesn't (mortaro/spite#1439). So the line is a question like that of a save. `compile_with` keeps the
session and returns, and each later check point asks `answered_line` whether the answer is there. The line runs at the check point that takes the answer.

- **Saves go first.** While a save is asked, waits or compiles, the line isn't sent, so it always runs with the code that was saved before it. A save that comes while the
  line is asked waits until the line is answered. If the save takes long, because it is compiled in full or no server listens, the program says that the line waits for it.
- **The session is written when the line is sent**, not when it is typed, since the compiler of a save reads that file too.
- **A server that isn't there** is looked for every 100 ms, for ten minutes at most. After a full compile that is the normal case: the next server first builds what runs now.
- **One line at a time.** While a line waits, no other is read, from the console or from the port.

A program that was started alone waits for its line, as it does for a save.

### A save leaves the last typed line alone

The session file keeps the last typed line after it ran. Only a question that says `line` brings a line, so a save that comes later is answered for
the saved files alone: the old line is neither built nor checked again, a save of the same bytes is `unchanged`, and a line the quick checks once refused
doesn't send the save to a whole compile. Before, a save on Linux often came while the next server was still starting, so it was asked alone and counted
as the line once more (`tests/reloading/.programs/repl_a_save_after_a_typed_line_leaves_the_line_alone`).

### A program used on another one does not watch

A tool built as a development build, such as the compiler itself, carries the reloader too, and its sources may change while it works on something else. So a program
watches only when it is the one being worked on (`_is_the_program_worked_on`): when its working directory is the folder it was built from, or one below or above it. A typed line still
reaches it.

### A save during a start is loaded after it

A first start compiles for seconds, and a file may be saved meanwhile. The program's watcher runs only from the program's start, so it never hears of that save
(mortaro/spite#1461). So the server tells it:

1. The program watches its folders, and only then marks itself as running (`<program>.running_<id>`). Then it reads the server's port, and if the server listens already, tells it
   `watches id=<id>`.
2. The server writes its port and then looks for the mark. So one of the two always finds what the other wrote, however late the program starts. Once the server knows of the mark, it looks once whether [a save is newer](#the-content-decides-whether-a-save-is-newer) than what runs (`tell_a_save_during_the_start`). A save
   before the mark shows in that comparison, a later one reaches the watcher.
3. If one is, the server writes a line into `<program>.compile_server_says`, which the program looks at anyway. The program then asks for the new code,
   as after any save.

An unchanged start is told nothing and asks nothing. A program that has already asked for a save leaves the line alone, since the answer to that question came from the same files.
A start from the kept build does the same.

### The content decides whether a save is newer

Whether the files on the disk are newer than a build is decided in one place, `QuickReload.meets_a_save`: by what the compiler read, and not by the time of the save. The manifest
of a build holds the digest of the bytes that were **first** read from each file (`ReadDigests.note_the_first`), or of the text that a repair wrote. A later step of the same
compile may read a file again, and what it finds then isn't what the build was made from. A file that differs from its digest, or that the manifest doesn't know, is a newer save.

- **After a start** the server compares the files with the manifest of the program that runs, and tells the program about a save that its watcher missed.
- **After a full compile** it compares them with the manifest of the new code. If nothing is newer, the answer ends with `holds every save before <time>`. The program then takes the
  answer, also when a file changed while it was compiled, unless it noticed that change after this time (`_holds_the_last_save`). Without this, a save that the compiler repairs
  would be compiled in full twice.

### A program started alone starts its compile server

When you start the executable by hand, or a test does, no run has started a server for it. The program then starts one itself the first time it
needs it, with `Process.start()`, and that server ends with it. Such a server starts its own watcher once it listens, and hands it its port
(`--ends-the-server-at`), so the watcher can tell it to stop even when `<program>.compile_server` went with the rest of `.spite` before the program's
end was noticed. A test removes that folder as soon as its program ends
(`tests/reloading/.programs/hot_reload_a_server_started_alone_ends_without_its_port_file`).

#### One reload waits at a time

The program waits for this server with short pauses, up to ten minutes. `_pause` only rests: it is never a `Program.sleep`, since that is a check point. A save or a typed
line noticed inside the pause would begin a second reload in the room the first has asked for, and the first would then lay its own code over it: the next call would run
into empty room and end the program. A save or a line that arrives meanwhile is noticed right after. [A test](systems.md) keeps it
so on every system.

### A program started alone runs its build

An earlier run may have swapped code in and left its manifest behind. The executable on disk doesn't have that code. So a program that starts alone first puts
back the manifest of its build, `<program>.build_host`.

### A full answer is compiled by the server

The server starts the ordinary compiler with the build's flags and `--reload-at`. That one compiles the program, compares every function with the manifest and
writes the library. If it fails, the program shows its error and the server keeps listening. It says so before it answers: a program started alone starts a server when it
finds none, and its next question may come at once. If it succeeds, the server ends and a new one starts, which builds what the program runs now.

The program takes the new code at its next reload point, and only then does the new manifest (`reload_pending`) become the running program's (`reload_host`). So the new
server waits up to five seconds for that before it compares the files with the manifest. If the program takes longer, the server compares again at the next question.

### Every compile of a session gets the same words

A session compiles the program more than once: at the start, in the compile server, and for each full answer. Every one of these compilers gets the settings as you gave them,
character for character ([`SettingKinds.flag_words`](settings_and_plan.md#a-setting-as-text)). A setting is part of the program, since `Build` holds it. When the
backslashes of `--pattern=a\b` were turned on the way, the program got another value than in a release build, and the first load found `Build` changed.

Only the key of the kept build compares the compiler's own paths as paths (`KeptBuild.as_a_path_is_compared`): on Windows `D:\library` and `D:/library` are one folder, so a run
that names it the other way still starts the kept build.

### A question that ends the server is answered in full

Before it answers, the server writes down which question it is working on, and removes the note when the answer and the checks after it are done. If it crashes, the note
stays. The program asks the next server again, which finds the note and lets the full compile answer.

### What an ended run leaves is not read again

A server that is stopped by force leaves its files. A new run in the same folder asks about the same first address, so it would take the old note for its own. The program
therefore removes that note, what the last checks said (`compile_server_says`) and a manifest of code it never took (`reload_pending`), before it asks anything. Its other files are either written anew by each start or
name one server.

### A failing answer never ends or restarts the server

An ordinary compile may stop at a mistake, or start itself again after it has fixed a file. The server must do neither. It collects mistakes
and answers `full`, so the real compiler tells them. It also never writes a fix into a file that was saved after it read it.

### A hot-reload build says how far it is

A first build of a big program can take minutes. So a development build prints each phase as it enters it, and every 10 seconds how many functions are built, how
many wait and which was the last. It prints this only on a terminal, so what a file or a pipe gets never depends on how fast the machine is.

### A reload tells which errors still count

The server keeps the errors that it told last (`ToldErrors`), by their place and their words. An answer names the changed files, then the places of told errors that are gone
(`void:`), then the new errors in full, and last how many are left and where the old ones are. Whoever reads it needs nothing from before
([what it looks like](../../documentation/repl.md#which-errors-still-count)). An error in a typed line belongs to the answer of that line alone and is never counted. A broken file saved back
to the code that runs is answered `unchanged`. That answer swaps nothing, but it still names what is void and ends `no errors`, so the program shows it. When a
line waits for it, the console doesn't show it and the told errors stay for the next save.

### A waiting line is given every error

Whoever typed a line, or sent it to the port, waits for its answer and may never have read the console. So this answer has every error in full, also those that were
told before (`ToldErrors.a_line_waits`). The program says in its question that a line waits. The session file can't tell, since an answered line stays
in it: the next save would look like a line, and its errors would count as unread. An error that only a line was told is told in full again
after the next save, since the console didn't show it. `void:` and the count are the same as after a save.

### A run starts from the kept build

Beside the executable, a build keeps what it was made from:

| File | Holds |
|---|---|
| `<program>.build_host` | its manifest, with the digest of the bytes read from each file |
| `<program>.build_key` | which compiler built it, with which flags |
| `<program>.build_folders` | what each folder held, since a new folder is a new class |
| `<program>.build_library` | the files of a library given with `--standard-library-path` |
| `<program>.build_seal` | that this user's compiler wrote all of this on this machine |

If all of it is still the same at the next run, the run starts the executable at once, with a new server beside it. That server reads the program while it already runs, and listens
once it is done. Until then, a function that still [waits for its first call](development_builds.md#a-function-waits-for-its-first-call) waits for the server, and so does a typed line.

Building the same files twice gives the same program, so what the new server writes for a waiting function is what the old one would have written. If a file was saved in
between, the server knows that it doesn't hold the program that runs (`runs_the_files_on_disk`). It then answers saves and lines in full, and a waiting function with the
advice to start the program again.

`<program>.build_kept` says what happened: `started the kept build`, or `built again:` and why. A run that asks for something only a compile writes, such as
`--inspect=low-ir`, always builds.

### The kept build is sealed

A `.spite/build` that came with somebody's program may hold any executable, with files beside it that fit the sources. So a run starts only what this user's
compiler wrote on this machine. `<program>.build_seal` holds a sum of the executable's bytes, its path and the files above, made with the same key as the
[cache's](cache.md#sealed-by-this-machine). Where it's missing or doesn't fit, the program is built again, and only `build_kept` says why. A machine without a key builds at
every start.

The seal is checked before any path in those files is read, since a planted list could name a file on somebody's server.

### A compile server ends with its program

Nothing stays in memory when the program ends, however it ends. The run starts the compiler twice more beside the program, in the same way on every system:

- the **keeper** (`--keeps-the-compile-server=<id>`) runs the server, and runs it again each time it ends, until the run is over. A server that ended as it should, such as after a
  full compile, is followed at once. After one that failed or was killed the keeper rests first, so that a server that can't start doesn't keep the computer busy, and it looks for the
  end of the run meanwhile;
- the **watcher** (`--watches-the-program=<id>`) waits for the program, then writes `<program>.compile_server_stop_<id>` and tells the server to stop, so the keeper
  starts no other.

The watcher counts no tries. It waits for locks, which the system lets go of when their holder ends, killed included:

| Lock | Held by | From | Until |
|---|---|---|---|
| `<program>.compile_server_run_<stamp>.lock` | the run you started | before it starts a watcher | its program has ended |
| `<program>.running_<id>_<number>.lock` | the program, and every copy of it that it starts with the same id | as it starts, before its own code | it ends |
| `<program>.running_<id>.lock` (the gate) | a program while it takes its own lock, the watcher while it looks for them | | a moment |
| `<program>.repl_port_<port>.lock` | the program that listens there | before it writes `<program>.repl_port` | it ends |
| `<program>.development_start.lock` | the server that writes a start | before `development_start` says ready | the kept build is written |
| `<program>.compile_server_keeper_<id>.lock` | the keeper | before it starts a server | it ends |

The watcher waits for the run's lock (the run names it in `SPITE_RUN_LOCK`), so a program that starts late keeps its server: nobody has given up on it. Then it waits for
the kept build, then for each lock of a program, and looks again, until there is none. A program killed before it took its lock leaves nothing to wait for. While it
holds the gate and finds none, the watcher writes the stop file and removes its own file, `<program>.compile_server_watch_<id>`. A program that takes the gate later, such as
one whose run was killed before it got this far, finds that file gone and [starts its own server](#a-program-started-alone-starts-its-compile-server). The run itself stops
nothing when its program ends, so a copy that the program started and did not wait for keeps the server, and the end of an older run does not stop a newer run's.

A watcher that can't write the stop file, because somebody is deleting the folder at that moment, tries for three seconds and then tells the server over its port all the same
(`tests/reloading/hot_reload_a_server_ends_when_its_folder_went_first`).

**A program whose keeper is gone says so**, once: "the compile server is gone, so no save and no typed line is taken any more: start the program again". The keeper holds the
lock of `<program>.compile_server_keeper_<id>.lock` as long as it runs, and the system lets go of it when the keeper ends, killed included. Once it holds the lock, it writes its mark,
`<program>.compile_server_keeper_<id>`. The program looks once a second, without waiting (`_is_held_by_another`). The keeper has gone when nobody holds the lock and the mark is there, or
the program has seen the lock held before. One such look is enough, because the mark comes after the lock. A keeper without a mark has only not started. A server that has only ended is told by no more than the line above, since the keeper starts the next one.

A program that waits ten seconds for the code of a function's first call says that it waits for its server. No check point is reached meanwhile.

A server that is busy finds that file itself, [between two steps of its work](architecture.md#a-compile-nobody-waits-for-ends). One that waits for a question
hears it over its port, and someone who connects there and says nothing for five seconds is sent away, so no one keeps it from hearing.

Nothing is stopped by its command line, and every file carries the run's id, so a late watcher leaves the next run alone, and a start never writes a file that
the watcher of the run before still holds. That watcher's own file, `<program>.compile_server_watch_<id>`, tells a server that it has one already.

Two runs of one program can begin together. `<program>.compile_server` tells the program one port, that of the server that wrote it last, so each server also leaves its port in
`<program>.compile_server_port_<id>`, and its watcher reads that one (`tests/reloading/a_server_ends_when_another_took_its_place`). Else the other server would wait for a
question for ever.

One file carries no id: `<program>.development_start_ended`, with which a keeper tells its run that no start is coming. A keeper whose
run is over doesn't write it, because nobody waits for it any more and the next run would take it for its own
(`tests/reloading/a_keeper_whose_run_is_over_says_nothing`). When the folder was deleted and made again meanwhile, the stop file is gone, but the keeper's own mark is gone with it, and that
tells the keeper the same.

A program may end before its server has written the kept build. The watcher then waits for the server's lock, so it waits as long as the server writes, and no longer
when the server is killed. A run that finds such a start still writing waits for the same lock, and `build_kept` says how long. What a killed server left half written is
not used.

A run can also be killed while its first build is still being written. Its lock is free then and nothing marked itself, so the watcher writes the stop file at once. A server that is
about to write a start asks for that file again once it holds the lock of the start, and writes nothing for a run that is over.

### A start whose keeper is killed ends

The run you start waits until its start is ready or refused. The keeper tells a refusal, so nobody would tell it once the keeper is killed. The keeper's mark therefore names a port on
which it listens and never answers, as long as it lives. When the run can listen there itself, the keeper is gone: the run tells the server to stop, waits until nobody writes the
start any more, and builds the program itself. The lock can't tell this here, because asking for it would mean to wait for it.
A keeper that is killed before it wrote its mark is not noticed.

### A port file is believed while its program runs

A program that was stopped leaves `<program>.repl_port` behind, and the next free port is often the same one. So a program of another folder may listen
there, and a line would run in the wrong one. The program therefore holds the lock of `<program>.repl_port_<port>.lock` as long as it listens. `ServedPort`
(`command_line/served_port.spite`) answers the port only while somebody holds that lock. `--eval` and `--repl` ask it, and a start that finds the
lock free removes the file and takes a free port. The port is part of the lock's name, so two runs of one program never wait for each other.

### A kept server ends with its keeper

The watcher may be unable to reach the server: the folder that held the port is gone, or the watcher was killed. So a server that a keeper runs
(`--is-kept-by-a-keeper`) starts one more process once its build stands and it takes questions, `--ends-with-its-keeper=<id>`, and hands it its port. A server that
couldn't start leaves none behind, however often the keeper tries again. Once a second that process looks for three things, and ends the server at the first or the second:

- the stop file of the run is there, or the program's folder is gone, or the keeper's mark is, since a folder deleted and made again holds no stop file. The keeper can't act on that
  itself, because it waits for its server;
- nobody listens at the port that the keeper's mark names, so the keeper ended, killed included;
- nobody listens at the server's port, so the server is gone and the process ends too.

It sends `stop <id>` to the port, which a server waiting for a question hears at once and a busy one after its work. The id in the line keeps it from stopping another run's
server that got the same port. Without a mark it waits for the lock of `<program>.compile_server_keeper_<id>.lock` instead. The system frees that when the keeper ends, and a lock it
cannot take because the folder is gone counts as free. It removes the keeper's file only when the run was stopped, so a
program whose keeper was killed still [says so](#a-compile-server-ends-with-its-program).

A server that a program started alone has no keeper. It starts its own watcher, and hands it its port the same way, so the watcher needs no file to reach it. Before, a folder deleted
right after its program ended left either kind of server in memory for good (`tests/reloading/hot_reload_a_server_ends_when_its_folder_went_first`).

### A start whose folder is taken away ends

`.spite` may be deleted or moved while a start is still being written. The files that would say how it went never come then, so the run doesn't wait for them alone: it
writes the watcher's own file before it starts the watcher, and only the watcher removes it. When it is gone, the folder was taken. The run then
tells the start's server to stop and builds the program itself, as it does when a start was refused. The watcher waits for the run's lock, as always. What writes one of these files makes the
folder again first, or the server would never be told (`tests/compiling/a_watcher_ends_when_its_folder_is_taken_away`, `tests/compiling/a_start_goes_on_when_its_folder_is_taken_away`).

The program's whole folder can go as well, on Linux even while its keeper runs. The file that tells the keeper to stop goes with it, so the keeper also ends once the
folder is gone, instead of starting servers for it. It writes its mark only into a folder that is still there, so it never brings the folder back (`tests/compiling/a_keeper_ends_when_its_folder_is_taken_away`).

## What a quick reload compiles

### A function built the same is not lowered again

The server builds every function of a changed file again, and then compares what it built with what it kept, constants and line numbers included. Only the functions
that differ are lowered. A function whose lines moved counts as different, because crash reports name its lines.

### A reload writes only the functions whose lowered code changed

These builds [don't optimise](#a-development-build-runs-no-optimisation-pass), so equal lowered code gives equal machine code. Each lowered function gets a digest, which
the manifest keeps. A reload, a full one as well, leaves out every function with the same digest. What a function that still waits does is on
[its own page](development_builds.md#waiting-functions-and-reloads).

The digest names data by what it is, not by its number, since a line or a new text moves the numbering of everything after it: a named state by its name alone (two
states that both start as zeroes differ only there, and a reload uses the running program's, whatever the new one starts with), a constant that points nowhere but
into itself (a text) by its bytes (`UnchangedFunctions.data_said`). A ready-made object that points only into itself (a text of the fault report) goes in with its bytes and
its pointers (`is_ready_made`). Other data keeps its number: data that points to other data (the descriptions of classes, ready-made tables) is only made by passes that a build
which swaps code leaves out (they ask `Environment.optimizes_the_program`), so no digest ever holds such a number (`tests/compiling/a_digest_names_no_data_by_its_number` counts them) or follows a pointer from one piece to the next, and new code that reaches data the compiler didn't name is
refused (`check_named_data`). The number of a place in the frame is
left out: the generator gives it, and a quick start works out its digests after writing the program, a full compile before. What a singleton's maker is made of
is the same whoever asks for the singleton first, so it has no place of its own, and the texts it crashes with are left out: which singletons make each other in a
circle, a typed line sees less of than a full compile does. A function the compiler writes without a place counts no lines either, and the classes a `type` may hold are
asked in the order of their numbers, not in the order the build met them. `_start` always notes the program's thread for the cycles, since a later save may be the
first to need it. A function the compiler writes for a piece of data is named after what the data is too (`_let_go_before_<slot>`),
never after its number. What a call knows of its arguments (`Call.known_arguments`) isn't in it: the passes before have used that up, and the machine code
doesn't show it.

The digests are worked out in bands, one function each, which is most of what a typed line needs after it is lowered. A value printed there may only be a number, a
text or a list of them: an object handed over as something printable makes the whole loop run in order.

### A whole compile writes again what an answer wrote

About a function it writes, the server knows less than a full compile: that nothing listens to a list, or that a number stays within its bounds. Its code is right and
says more, so its digest differs from the one a full compile gives. A full compile writes it again in its better form (`tests/reloading/hot_reload_swaps_a_function`).

### A save names only what you wrote

A save often writes functions of the library again, or drops some: a new tag is the first to use a part of `TreeNode`, a chain over your list is joined in another way. You
didn't touch those classes, so the answer doesn't name them, neither as `rebuilt` nor as `removed` (mortaro/spite#1444). It names a class of the library only if a
file of your program adds to that class and the save changed that file. The manifest keeps which classes are the library's own (`standard`), because a class that a save
drops isn't in the new program any more.

### A reload keeps what the class releases

The server lowers only the rebuilt functions (`RunningCode.lowered_alone`), and names them so: `HighProgram.functions_to_lower` is what a lowering lowers, while
`built_functions` stays the whole program the running code was built from. Everything that asks what the program has reads the whole one, as a full compile does:
the release that runs an object's `dispose_foreign_resources()` before it is freed and the one that lets a singleton go, which singletons nothing writes, which stores into an object no
object holds close no cycle, which class objects are written whole, which deferred functions are built, and the bodies a band copy or an unguarded copy is lowered
from. So a `dispose_foreign_resources()` the save did not touch still runs, for objects made before the save and after it, and a function the save left alone still counts for what the
new code may assume.

Three facts come out while the functions of the whole program are lowered: that it runs threads, that it uses the pool, and that its waits are watched. The server
keeps them and hands them to the small lowering before it starts (`LowIntermediaryRepresentation.threads_like_the_running` and its neighbours). So `_release` and every
`_free_<class>` it writes count atomically where the running ones do (`tests/reloading/repl_line_keeps_the_counting_of_the_running_program`). It also knows every singleton the
running program has before it lowers anything (`Lowering.know_the_running_singletons`), so `_ends` lets them go in the order as before.

### A class the program never made is made

A save or a line may make a class that the running program never made. The server writes the function that makes it into the library, like any other function the
program doesn't have. No running code rests on a class not being made: the pass that finds [classes nothing makes](optimizations.md#a-test-of-a-class-nothing-makes-is-false)
rests in a build that swaps code. A chain that became one loop may make a class of its own, and the same holds for it.

### The studies read only the rebuilt functions again

What each call may write, and which functions wait, is kept from answer to answer. The server reads only the rebuilt functions into it again. For waiting,
that is only right if the rebuilt function is simple: no started work reaches it, and it neither starts work, takes functions as values, nor writes a
singleton. Otherwise that study is made again for the whole program.

A function that becomes a function value is asked the same questions: what a call of any function value may write stays as it was
(`StudiedWrites.first_newly_written`), and no started work reaches it (`StudiedWrites.first_started`). Attributes that are new, or belong to a class the program never
had, don't count, since no running code reads them, and neither do writes that [no running function can hold](#a-write-no-running-function-can-hold-changes-nothing).
What the studies answer differently is named by `Differences`.

Lowering a save asks two more questions about the whole program. Which singletons nothing writes after they are made is answered from the writes that the first save
read: a later one adds those of its functions, and a write that went away stays counted, which only leaves an optimisation out. Which stores
[close no cycle](optimizations.md#a-store-into-an-object-no-object-holds-closes-no-cycle) is asked only when a rebuilt function declares a new object, stores an
object into its own `this` or into a local, or calls a local, where the holder can sit in a cycle: only those can be marked. A number stored into an attribute, a
call of a function of the same object and a call through its attribute ask nothing. The server's log says how many functions these two read.

Which classes [show as text](../../documentation/values_and_types.md#values-in-text) is asked again only when a class, an attribute or a function came since, and the texts of
a default are settled again only in a class with a default that changed.

### A write no running function can hold changes nothing

A changed function may write an attribute that it didn't write before: the first `numbers.subscribe(...)` of a program makes the list's observer and fills it.
That matters only to a running function that holds what the attribute gave while it calls the changed one. `HeldWrites` looks for such a function once a new write
is found, and the save compiles everything only when there is one:

- A write to an object that the function has just made counts for nothing. No running function has that object. This holds for the functions it calls on the object
  too, so a body that starts to make a text is swapped in quickly (`MadeObjects`). Once the object is handed on, someone else can have it, but only while the function that
  made it waits. So in a program that starts work side by side only texts are treated this way: a text is complete before anyone else gets it.
- A running function can hold what an attribute gave if it reads the attribute itself, or calls a function that reads it and answers something. It is asked whether it
  reaches the changed function.

### A reload asks again which chains are one loop

[A chain of loops over lists is one loop](optimizations.md#a-chain-of-loops-over-lists-runs-as-one-loop) in every build, since that decides the order in which its members are
called. The loop calls the members and the passed functions and holds none of their code, so a changed member is swapped alone. Two things are asked again:

- If a member now changes the list, the chain has to walk a copy of it: the loop is taken apart as below and merged
  anew over the copy. If it no longer does, the copy stays until the function with the chain is built again. A member that
  now changes what a later step is given changes nothing about the loop.
- The loop does hold a copy of each step's own body (`HighFunction.merged_from` names the steps). When a save changes a step that the program added to `List`, `TakenApart`
  forgets the loops made from it, writes their calls as the steps again and notes the callers in `keys_keeping_a_chain`. The same pass then merges them anew,
  or leaves them step by step if the step is no such loop any more. The `copy` a loop walked is taken off
  as its steps are written again, and the callers are swapped in either way.

A chain that is running when its member changes finishes with the new one. Since that may change the list, the loop takes the count once at its start and never goes past the
present one.

### A line brings along what it reaches

A typed line runs once, at once, so its answer holds everything it needs, and nothing else. Two things decide what the
server lowers and writes for it (`LineReach`), before anything new is studied:

- **What nothing reaches is set aside.** A function that is copied per argument type is built as it was written too,
  so its mistakes are found. In a whole build the pass for unreached functions drops it; in a line
  the copy is the one that runs. The original, and what only the original reaches, is built and checked but neither
  studied nor written, and while it is aside no later study reads it: `count + 1` writes the few functions that show an Integer, not all of `Console.Description`.
  The server keeps what it set aside, and the checks after the swap still look at it. The first line or save that reaches such a function takes it out again, and
  it is then studied and written like a function built that moment. A call the search did not see is answered `full`.
- **What waits for its first call comes along.** In a development build a function the line reaches may still wait for
  its first call ([development_builds.md](development_builds.md#a-function-waits-for-its-first-call)). Left waiting, each one
  stops the line and asks the server for a library of its own. The answer writes all of them into the line's one
  library. A save does not do this: its new code may never run.

The search follows the calls, the objects made (their defaults and their `dispose_foreign_resources`) and the class objects asked for (the
defaults of their kind and their fills), through functions that are new or waiting; it stops at a function the program already runs. The log of the
server counts both: `2 functions studied, 18 brought along, 61 left aside`.
`tests/reloading/repl_line_brings_along_what_it_reaches`.

### A new private function is swapped in

A function whose name starts with `_` can only be called from its own class. So a new one is read into the kept class, and the functions that call it are built.

### A removed private function is dropped

A private function that a save removes leaves the kept class, and the kept program no longer builds it. The answer says `removed`, as a full compile's does. Its file's
functions are built again without it. The answer is `full` in three cases (`RemovedFunctions`):

- something the server kept still reaches the function,
- the program reflects the class, whose `functions` would list one less,
- the program would count other links between its objects without the function. Which [links are counted](proofs.md#a-back-reference-is-picked-from-how-the-program-links-its-objects)
  is studied over the whole program, so the server studies it again and compares every answer that the running program used.

### A removed attribute is dropped

An attribute that a save removes leaves the kept class (`QuickReload.drop_the_removed_attributes`). Its place in the running objects becomes a hole that a later new
attribute may take ([a reload moves objects](#a-reload-moves-objects-to-new-attributes)), and the server lays the class out again, as for a new attribute. Code that
still names the attribute doesn't compile, so the save goes `full` and is refused there. It also goes `full` if
[an old body that may still be called reads it](#an-old-body-never-reads-an-attribute-that-is-gone) (`GoneAttributes.first_read`): the full compile refuses it with the
name of the function and the attribute. `tests/reloading/hot_reload_a_removed_attribute_stays_quick`.

### An enum value added last is swapped in

A running value of an enum is its number, so values added after the others change nothing that runs. The server asks the rule of a full compile
(`Validators.CommandLine.HotReload.check_enum_values`) whether the save only adds values last (`ChangedEnums.keep_their_numbers`), and takes the new values into
the kept enum. Every function whose built text names the enum is built again, in any file, since a value's text and a `match` over the values are written into
the functions that use them. Any other change to the values goes `full`, where the same rule refuses it. `tests/reloading/hot_reload_an_enum_value_added_last_stays_quick`.

### A save that links objects otherwise studies the links again

Which link of a cycle holds no count is [read from how the program links its objects](proofs.md#a-back-reference-is-picked-from-how-the-program-links-its-objects),
once, and the running program keeps that answer. A save may change it: `team` in `Player` holds no count while every body only links a player to the team that
holds it, and has to hold one as soon as a body writes `team = Team("blues")`, or the new team is freed at once.

So once the changed functions are built, the server studies the whole program again and asks every question that was answered since the program started
(`RemovedFunctions.keeps_the_counted_links`). If one answer differs, its answer is `full`. It doesn't look at which statement changed: a new function, a call to
another one, or one more function of the same name can turn an answer as well. The server's log says what the study took
(`links studied again … ms`). In a program of 320 linked classes it was 6 to 7 % of the time from a save until the program showed it.

Most saves change nothing the study reads, and then its answers stay (mortaro/spite#1598). For each changed function the server writes down what the study
can read of it, before and after (`LinkReading`). Numbers, texts and operators are left out, and so are the lines that only work with numbers, `Boolean`s and enum values
under names that no function has. If the two are the same for every changed function, no answer can differ. A new or removed function, another default, a new
class or a `load` studies the program again, and so does a tag in a changed function. The study asks two questions about the whole program only when an
answer needs them, so the server has them answered before it takes the first save (`BackReferences.read_what_is_asked_late`). The log then says
`links not studied again, the saved code links nothing otherwise`.
Checked by tests/reloading/hot_reload_a_save_that_links_nothing_new_keeps_the_study.

The full compile takes the save unless a link that held no count has to hold one now. The objects the running program stored there were never counted, so letting go
of one would free it too early. The manifest lists such links for each class (`^uncounted@`), and the reload is refused with the link's name:
`with this change 'team' of Player has to hold its object, and the running program stored objects there without holding them: start the program again`.
Checked by tests/reloading/hot_reload_a_save_that_stores_a_new_object_into_a_back_link.

### A public function with another signature is swapped in

A function whose parameters or answer changed is removed and added in one save, and [gets a start of its own](#a-function-that-takes-other-things-is-a-new-one). A save
builds every function of the files it changed again, so their calls lead to the new one. Private functions are treated the same way. The answer is `full` if

- a function in a file the save left alone still calls it (`RemovedFunctions.still_called`),
- a `type` has a member of that name, since the class may fill it no longer, or only now (`RenewedLines.fill_no_type`),
- a default takes its type from it, such as `var made = _made(1)`, and that type is another one now (`RetypedDefaults.fit_the_new_functions`),
- it is a getter, a setter, a constructor or `dispose_foreign_resources()`, which the compiler calls where no call is written,
- the program reflects the class.

### A typed function is swapped in

Only the lines of the session can call a function that you typed at the REPL. So a new one is taken like a private function, whatever its name: it is read into the
kept session class and built when a line reaches it (`QuickReload.only_adds_functions`). Typing it again with another body is a changed body. The answer is `full` if you
type it again with another signature, if a declaration disappears, or if the program asks for a list of functions that it
[would have to be in](#a-reload-refreshes-what-reflection-answers).

### A drop kept local is asked again after a save

Some proofs rest on [a `dispose_foreign_resources()` that runs only where its objects are made](proofs.md#a-drop-whose-objects-stay-where-they-are-made-runs-only-there). If a save lets
such an object get out, those proofs are void, and the program is compiled in full.

### A type that holds a new class dispatches again

A call through a `type` is lowered as a choice between the classes that the `type` holds. If new code hands it another class, every function that calls through
that `type`, or asks a value of it for its class, is lowered again. If an attribute of the `type` has one place in every class it held (`Layout.shared_offset_of`), or
something writes through the `type`, the answer is `full`. A development build shares no places, so there each read picks the class's own.

A new class in a `type` can also close a ring: objects of a class the program runs could now hold each other through it, and the running code stores them without looking
for that. The lowering finds the rings of the whole program at each reload. If a running class is in a new ring, or two rings of running classes became one, the answer is
`full` (`KeptCycles.first_that_changed`).

### A reload reaches only what the running program has

New code can use something that the program doesn't have: a class that was never made, or a function that was built and left out because nothing called it. The
server gives such a class a layout and an id, and writes such a function too, with what it calls. In the end it checks that every call goes to something that is there.

The stages of the compiler learn about the running program through `ProgramModel.running`. In an ordinary build that is `NoRunningProgram`, whose manifest is
empty, so [no stage asks](settings_and_plan.md#no-stage-tests-the-mode) whether a program runs.

### A type keeps every class the running program gave it

A typed line or a save may put an object of a class into a `type` that never held that class (`box.held = Link(box)`).
The object stays there when the line is done, or when a later save takes that code out again, so every later reload
must still call through the type for it, although its own code never makes a `Link`. The manifest therefore names, for
each `type`, the classes the running program gave it (`held_classes`), and a reload that builds the whole
program gives them back before it finishes (`Development.RunningClasses`). A class that is gone from the program, or
no longer fits the type, is left out. The compile server's quick answers keep the program itself, and need no such
line.

### A save of the same bytes is unchanged

If no file differs from what the server knows and no file is new, the answer is `unchanged` and nothing is built.

### A save that brings a new file is compiled whole

A new file is a new class, and it can be nearer than the one that a name meant until now: a `game/duration.spite` takes the place of the library's `Duration` for all of
`game/`. So the server looks for new files at every save, also when other files changed with it (`QuickReload.adds_a_file`). A new file leaves the save to a whole
compile only when the program names its class: a name the last build looked up, such as `Duration` in `greeter.spite`. A new file that no name looks for is only remembered
(see the next section).
New means that the file wasn't there when the server read the program's folder.

### A file nothing uses changes nothing

You often write a file before you use it. No build reads it, since nothing names it, so the program doesn't know it. The server does: it remembers every file that lay in the
folder (`UnreadFiles`). Such a file is no change at a later save, and neither is new text in it, nor a new file whose class no name of the program looks for
(mortaro/spite#1571).

Four things still make a save go to a whole compile:

- a saved file names the unused class, or a nearer name now means it: `game/duration.spite` lay there unused, and `game/clock.spite` begins to write `Duration`,
- a saved file asks for a list of classes (`instances`, `nested_classes`, `classes`), which may hold the unused one,
- the unused file begins to `load` a folder, since a build follows the loads of every file,
- it is `build.spite` or `environment.spite`, whose settings count without being named.

A whole compile looks once more at the end whether a file was saved meanwhile. There only a file counts that wasn't in the folder when the compile began.

### A reload asks again which defaults a constructor leaves out

A constructor doesn't make a default that it
[replaces anyway](optimizations.md#defaults-the-constructor-replaces-are-never-made). Development builds do this too, although it is an optimisation, because
without it the compiler's own objects would each make a whole resolver for nothing. Which defaults are left out depends on other classes, so the server asks
again after every save, each constructor from all of the defaults it started with (`HighFunction.whole_defaults`). If the answer changes for a class whose code isn't rebuilt, the save goes `full`. A constructor that the running program never had is no change,
since only new code makes objects with it (`QuickReload.keys_the_running_code_makes_with`). Neither does one whose
left-out defaults the running program already has while the kept program lost it, as after a new compile server read the
files without the lines typed before. `tests/reloading/repl_line_describes_a_class_for_the_first_time`.

### An attribute of another type is laid out again

`var count = 3` writes no type: the attribute takes it from its default. Saving `4.5` there changes the type of the attribute, and with it the layout of the class and every
body that reads it, while the line looks as if only a value changed. The same holds for a written type that changes. The tree of the file then no longer pairs with the
kept one (`RetypedDefaults.keep_their_types`), and the server reads the file's class anew. The attribute of the new type takes the place of the old one in the kept
class (`QuickReload.retype_the_attributes`), the class is laid out again as for a new attribute, and every function that names the attribute is built again, in any file.
The objects already made get the new default whatever they held, since their old value has no meaning in the new type
([a reload moves objects](#a-reload-moves-objects-to-new-attributes)); comparing it with the old default is only for an attribute that kept its type.
An old body that may still be called and reads the attribute sends the save `full`, as for a [removed attribute](#a-removed-attribute-is-dropped).
`tests/reloading/hot_reload_a_default_of_another_type_is_taken`, `tests/reloading/hot_reload_an_attribute_of_another_type_stays_quick`.

### A brace that reads more is compiled in full

A setter tells the pieces of [markup](markup.md) that read its attribute, and it is written in the class of the attribute. So when a brace starts to read something new, or a function that it
reads through does, code outside the changed file changes. `HeardClasses` compares what each class tells and what each followed function reads with the kept ones, and
answers `full` if they differ. The `String(from:)` of an object that a brace shows is such a function.

### An unread attribute waits for the next start

A start judges [attributes nobody reads](../../documentation/style.md#nothing-unused) like a release build. Between two saves it would be too strict, since the code that reads a new attribute is often in a
file that isn't saved yet.

### An unread attribute is told while a session runs

So during a session nothing is removed. An attribute that nobody reads is told as an error right after the save, and the save goes in, whether the attribute is public or private
(`tests/reloading/hot_reload_tells_a_private_attribute_a_save_adds`).

The judge is the one of a release build, `EveryAttributeIsRead`. The server keeps what each function and each file reads (`SessionReads`), from the start it writes itself on, and
replaces that for what a save built again. The start is judged as a release build is. It judges after the answer is sent, so an answer takes no longer. A program with `--repl` or `--repl-port` isn't judged, since a typed line may read any
attribute.

### A reload keeps making what the running program makes

An attribute that the program made and that a save stops reading is still made. The objects hold what the program wrote there, and the next save may read it again. So a reload leaves
out only a default that the running program left out as well (`ReloadHost.makes_the_default_of`).

### A reload makes a default it reads again

A default that [nothing ever reads](optimizations.md#a-default-only-left-out-defaults-read-is-never-made) isn't made at all, and its place holds null. When a save or a line
starts to read it, `_reload_settle` first makes it in every object of the class. For that, a quick answer also lowers `_attribute_defaults` of the class
(`lower_the_defaults_read_again`), though nothing in it changed.

### A changed setting of Build is made again

A field of `Build` can hold an object, such as a `Color` made from a text. There is no old value to compare with then, but none is needed: a program can't write a field of
`Build`, so it always holds its default. The manifest therefore keeps how such a default is written (`default Build.paint made "#ffffff"`). If the text differs after a save,
the default is made again, as for [one that is read again](#a-reload-makes-a-default-it-reads-again) (mortaro/spite#1446). Whoever took the old object keeps it.

## Lines

### Lines typed at the REPL

A typed line is a reload as well. The compiler writes a class `Spite.Session`, in two files:

- **`session.spite`**, which the compiler wrote and which the rules of style don't apply to. It has a getter, a setter or a function for each member of the program, reading them through `_running_program()`, so that a line can
  name them, and for each `var` that you have declared. Such a `var` lives in a singleton of its own, so it keeps its type. That holds for a union, a `type` and a function too. A line
  calls a kept function by its name (`Questions.is_a_kept_function`), although `Spite.Session` has it only as a getter.
- **`typed_lines.spite`**, with what you typed. It is checked like your own files. It holds the functions you typed, and `run_line()` with the line. An expression becomes
  `return "{line_value}"`.

The console hands the session to the compiler in `<program>.reload_session`, and learns the types of new `var`s from the answer. It reads and runs lines at
check points, and once the constructor has returned, until the input ends.

Without a watcher, a line is compiled against the files as the program loaded them. If one was saved since and isn't loaded by the line, the line is refused.

### A line that only calls a function

`step(3)` or `shot("intro", 2)` needs no new code. With `--repl` or `--repl-port`, the session has a function `_quick_<name>` for each function of the entry class whose
parameters are plain values. The answer to such a line is only the name and the arguments, in `<program>.reload_call`. A plain `spite` doesn't have these, since they
would make it build functions that a release build doesn't.

**A line waits for what it reads.** `LineReads` lists the attributes that a line reads and that may still be `null`. The session tests them first, and as long as
one is missing, the line is tried again at each check point.

### A compile server answers a typed line

If the session is the one that the server knows, or [only adds functions to it](#a-kept-variable-and-a-typed-function-are-new-functions-of-the-session), and the line loads no file, only `typed_lines.spite` is read, and
`run_line` is translated like a changed function, together with [a function you typed](#a-typed-function-is-swapped-in). All other lines go `full`: a `load`, and a kept `var` or a typed function written again with another signature.

A server that starts after a line that declares a `var` builds the session before the program has told it the new `var`. So the manifest
holds the session's `var`s with their types (`ReloadHost.session_variables`), and the server takes them from there. The next line that reads the `var` compiles only itself.

The manifest takes the digest of that `typed_lines.spite` (`take_the_typed_digest`), so a `load` of a file nobody changed finds every file as the program runs it and answers
`unchanged`.

### A kept variable and a typed function are new functions of the session

A line that keeps a `var` writes a `get_` and a `set_` of it into the next line's `session.spite`, and a line that types a function writes that function into
`typed_lines.spite`. Both are functions of `Spite.Session` that the kept program hasn't read, and the session's layout stays what it was: its one attribute. So the
server pairs the fresh file with the kept one function by function (`TreePairs.pairs_a_tree`), reads what has no pair as a new function of the class
(`read_the_new_functions`), and builds what the line calls of it together with the line.

A typed function is built by its own line, called or not, so a mistake in it is told there (`QuickReload.read_the_typed_functions`). It is taken back with a refused line. That
also holds for a function typed before any line, when the session has no line to run yet, and for a whole compile: its `serve` names every typed function
(`Session.need_the_typed_functions`). Otherwise a whole compile would accept a mistake that the quick answer refuses, and every later line would be compiled whole.

If the fresh file no longer has a function, the line goes `full`: a `var` typed again has no accessors while its line runs, and nothing takes a function out of the kept
class. `tests/reloading/repl_variable_and_function_are_answered_quickly`.

### A typed line is checked on what it built

Before it lowers the line, the server proves only what the line itself added. The rest of the program is proven afterwards, as for a save, because on a big program that takes
longer than the line.

### A mistake in a typed line is answered by the server

If the first mistake is in the line, the server refuses it with the words of a full compile and listens on. For this, everything that builds a function can go on
after a mistake, with a value that stands in for the missing one.

### A refused line leaves nothing behind

The server builds a typed line into the program it keeps, so a refused line has to leave it again: its functions, the
copies and classes it asked for, the sites it recorded, its walk and its text. `BeforeTheAnswer` holds them before the
line is built (`hold_the_text` before it is read, `hold_the_functions` and a `Building.Checkpoint` before it is built)
and `refusal_of_the_typed_line` and every answer `full` put them back, and `drop_the_typed_functions` takes the
functions the line declared out of the session's class again. What the line recorded is judged before it is
lowered ([below](#a-typed-line-is-checked-on-what-it-built)), so a line the checks refuse writes no library and the
server doesn't count its functions as code the program runs. The kept program then holds the last line that was taken, so the checks
after a later line or a later save never tell the refused line's mistake again, and a line that asks for the same names
builds them anew. A refused line that came while the checks after a swap were running starts them again, as every
answer does. `tests/reloading/a_refused_line_leaves_nothing_behind`.

What the server worked out about the links between the classes while it built the line goes as well, since a link that only the refused line made would otherwise look to the
next line like one the program has, and that line would be compiled in full. A class that only the refused line named is withdrawn: its file stays read, but
nothing in the program uses the class any more (`Instances.withdraw_what_was_read_after`). The next line that names it brings it back with every class that was read for it
(`bring_back`), and only a file that changed meanwhile is read again. So one refused line costs the lines after it nothing
(`tests/reloading/repl_lines_after_a_refused_line_are_quick` counts the whole compiles).

### A refused save leaves nothing behind

What a reload compares a save with is what the running program was given last. A save that changes what a function takes while its caller doesn't fit yet is
refused: the server answers `full`, the full compile finds the mistake, and the program keeps its code. The server lives on, so the program it keeps has to
be as before too. Otherwise the save that corrects the caller would look as if the function had not changed, and the new caller would call the old body with
values of another type.

So `BeforeTheAnswer` holds, for every answer, a save's as much as a line's, what answering changes: the functions, attributes, defaults and enum values of each class that is
read again, what was built and recorded, the walks and the digests of the files. Every answer `full` puts them back. The manifest needs nothing of this, since
only code that the program took writes it. `tests/reloading/hot_reload_a_refused_save_leaves_nothing_behind`,
`tests/reloading/hot_reload_an_enum_value_of_a_refused_save_is_taken_later`.

### A file that cannot be read is refused

Some mistakes are found while a file is read, before its class is built: a function without a body, a text that has no end. The compile of a program stops
there. A compile server that answers a question does not: it keeps the mistake, answers `full`, and the full compile tells it, so the server goes on with
the program it keeps and the next save arrives. `tests/reloading/hot_reload_a_save_refused_while_read_keeps_the_server`.

### What a replaced function recorded goes with it

The proofs judge the sites and the narrowed reads the builder recorded, and the checks after a swap judge all of them.
A function that is built again records its own, so what its body before recorded is let go first
(`Building.RebuiltSites`): a mistake that a save repaired is not found again, and a proof that rested on a body nobody
runs is not asked for.

The count of its sites goes too. A site's number is a digest of its function, its condition and how many sites with the same
condition came before it in the function, so a count that went on from the first body would give every `crash` of it another
number, and a function nobody changed would look changed and be written again. A line that keeps a variable or types a function
builds the whole session again, and a save builds its whole file again, so each `crash` of them was written anew before
(`tests/reloading/repl_lines_among_many_files_build_nothing_whole`).

## Proofs and checks

### The checks run after the swap

A quick answer isn't proven yet. The server sends it first and then proves the whole program, so that you see your change sooner. A mistake is printed at the
program's next check point, and the new code runs on until you fix it. When a newer save arrives, the server stops the checks, answers, and starts them again.

Some mistakes can't wait. Code that can't be built at all is refused at once.

### A message is taken only while nobody writes it

What the server tells a running program goes through `<program>.compile_server_says`. The server holds `<program>.compile_server_says.lock` while it appends. The program,
when it finds the file at a check point, leaves it for the next one while the lock is held, and otherwise holds the lock while it reads and removes it, so it never takes
half a message and never waits for a writer that is at work (mortaro/spite#1864). A file it couldn't read stays. The system lets the lock go when its process ends.

### A proof follows what the pieces read now

In these builds a setter reaches its pieces through `_live_run`, which can call every piece of the class. To a proof it would look as if each setter could
change everything. So the proofs treat `_live_written("<name>")` as calls of only those pieces that read that name now (`PiecesReadNow`). That is what a release build's
setter does, and both kinds of build accept the same programs. Optimisations and the quick reload keep the wider answer, because code stays across swaps.

## What a build that swaps code is like

### A build that swaps code translates each function on its own

A changed function can only be translated alone if the code of a function never depends on what is in the body of another one. So every optimisation that carries a fact
from one body to another is off (`Environment.translates_alone`, [settings](settings_and_plan.md)): no uncounted parameters, no objects inside others, no fused loops, no work in
bands. The program does the same and runs slower.

What belongs to the meaning of the program is still worked out over all of it: which functions wait, what a call may write, which classes can form a cycle, and what
reflection answers.

### A build that swaps code counts with a lock

Which objects [another thread counts](proofs.md#no-other-thread-counts-a-class) is a fact about the whole program, and a save can change it. Code that the save left alone would then still count without a
lock beside a thread that counts too. So these builds count every class in the safe way. A development build with `--hot-reload=false` counts plainly.

### A development build runs no optimisation pass

No function is optimised, the standard library's neither. It would take time at every start, and the digests of the lowered code would mean less.

### A development build keeps each value in its own frame slot

There is no register allocation either (`Allocation.OwnSlots`). Every value has its place in the function's frame, is read from there and written back. On a big
generated function, finding out which values live at the same time took far too much memory.

### A fix in a development build restarts the compile

When the compiler fixes a file, it starts over with the fixed file, as in a release build. So it finds the same mistakes with the same words. Only the server
goes on, since the next reload reads the file again.

## Where to look

| What | Where |
|---|---|
| the program's side | `standard_library/common/spite/hot_reload.spite` and `standard_library/windows/spite/hot_reload.spite` |
| the prompt | `standard_library/common/spite/read_evaluate_print_loop.spite` |
| the server, its start and its end | `compiler/compiler/command_line/compile_server/` |
| what a quick reload does | `compiler/compiler/command_line/compile_server/quick_reload.spite` |
| what may have changed for the running code | `compiler/compiler/command_line/compile_server/kept_cycles.spite`, `compiler/compiler/command_line/compile_server/studied_writes.spite`, `compiler/compiler/command_line/compile_server/differences.spite` and `compiler/compiler/command_line/compile_server/grown_types.spite` |
| what a development build adds | `compiler/compiler/development/` |

---

Back to [the contents](README.md) of the compiler's pages.
