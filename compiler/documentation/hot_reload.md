# Hot reload

Save a file of a running program: the program compiles it again, writes the functions whose machine code changed
into a block of new code, and swaps them in where it already pauses, at a loop's check point or at the REPL's
prompt. Objects and singletons stay. What a reload may change is the language's rule, in
[`repl.md`](https://github.com/mortaro/spite/blob/master/documentation/repl.md) ("What a reload can change"),
and how it works is in [How it works](https://github.com/mortaro/spite/blob/master/documentation/repl.md#how-it-works).

A build without `--hot-reload` carries none of this: no slot, no manifest, no watcher, no reload code. The flag
implies `--development`, an inspectable build.

Target: a changed function reloads in well under 0.1 s of swapping, after the compile it waits for (the original:
1.7 s, most of it a C compiler run).

## The parts

1. **Slots.** In a `--hot-reload` build every function starts with `jmp [slot]`, six bytes, and its body follows.
   The slot is eight bytes of the executable's data that the loader leaves holding the body's address. Every call,
   every function value and every thread entry still names the function's start, so all of them follow a swap: a
   reload writes the new body's address into the slot. Functions are aligned to 32 bytes in such a build, so a
   function's code does not depend on where it lands. Other builds call directly and pay nothing.
2. **The manifest**, `<program>.reload_host` beside the executable: for every function its start, its slot and a
   digest of its machine code; for every piece of state the code reaches (a singleton's record, a static object,
   the counts, the scheduler's state) its name and address; every system function the executable imports with the
   address of its entry; the digest of the shared routines (allocating, freeing, stopping); every class's id and
   layout; every enum's values; and a digest of each of the program's files. A reload compiles against it.
3. **The reloader**, `Spite.HotReload`, library Spite (`standard_library/common/spite/hot_reload.spite`, and
   `windows/spite/hot_reload.spite` for the room, the compiler's run and the swap), which the start of the program
   starts through `Spite.ReloadPoint`. That class is the one part the compiler writes for the build
   (`.spite/build/spite/reload_point.spite`), since it is what varies: the program's folder, the compiler's path, the
   build's flags and the folders to watch, as plain values handed to `start`, and in a REPL build the session and
   the console ([Lines typed at the REPL](#lines-typed-at-the-repl)). A suite test builds the library's class without the flag
   (`tests/hot_reload_library_is_built_without_the_flag`). It watches the program's folders with
   `FileSystemWatcher`, and a check point asks it whether a saved file waits, waiting for a file still being
   written to settle (`settled_changes`). A check point is one load of a flag a helper thread raises every 25 ms; it
   ends every loop of the program's own code but the live pieces the desugarer writes (`_live_*`, which a reload
   runs again itself, so a reload never lands inside one), sits just before and after each call from it into a library function
   that waits, the same waits started work moves on at (`Waits.reaches_a_wait`: `Console.read_line`, `File` reads,
   writes and `lock`, sockets), and runs inside `Program.sleep`, which the
   helper wakes. Then it runs the compiler that built the program with the program's own flags and
   `--reload-at=<address>`, and swaps in what comes back.
4. **The reload compile**, `spite <folder> <flags> --executable-path=<program> --reload-at=<address>`: it reads the
   manifest, compiles the program, and compares the digest of every function's machine code with the manifest's.
   A digest leaves out the four bytes of every reference that leaves the function and puts in its place what it
   names (`call Hero.grow`, `state singleton.World`, `import Sleep`, the text a constant holds), so a function
   whose code is the same compiles to the same digest wherever it lands. A foreign call's site, the number a fault report reads back as `foreign=` and `from=`, is a number worked out from that text, not its place in the compile, for the same reason. Every function whose digest changed, and
   every function the running program lacks, is written into `<program>.reload_<n>`, laid out at the given address,
   with every reference resolved against the running program: a call to a function the program has goes to its
   start (and so through its slot), state the program holds is the program's, and new state and constants are
   copied in. It prints `rebuilt Hero`, `removed Hero.grow` for a function the program has and the new code does
   not, `library <path>` and `manifest <path>`, or `unchanged`, or `no code the program runs changed, so nothing
   was rebuilt`.
5. **The swap.** The program commits the room at the address (it reserved 960 MB at its image's base plus 1 GB the
   first time, so every reference reaches it with 32 bits), copies the code in, flushes the instruction cache,
   writes each changed function's slot, and makes the new manifest the running one. A library is never unloaded: a
   call already running finishes on the old code, and values the old code made stay valid.
6. **The ends.** A reload never swaps `_start`, so in such a build `_start` calls `_ends`, an ordinary function
   with a slot that ends every piece the program holds at exit (the table of pairs being compared, the singletons, the
   callback table). A reload that brings a piece in changes `_ends` and swaps it, so the piece is ended too
   (`tests/hot_reload_frees_a_piece_it_brings_in`), and a later reload whose program no longer has the piece still
   ends the one the running program has (`tests/repl_line_after_a_shown_object_frees_its_guard`). Other builds end the pieces in `_start` itself. Before `_start` lets go of the reload point, it forgets it (`stop_the_check_points`), and a check point that finds no reload point calls nothing, so a `drop()` that runs while the program ends, and loops or sleeps, reaches no freed reload state (mortaro/spite#804, `tests/hot_reload_ends_with_a_drop_that_waits`).

## The manifest

One line a fact, tab-separated: `generation`, `text` (the address of the code), `routines` (the digest of the
shared routines), `function <key> <start> <slot> <digest> <class>`, `state <name> <address>`, `import <name>
<address>` and `library <name> <address>` (the C runtime's), `class <key> <id> <layout>`, `enum <key> <values>` (each `name=number`),
`file <path> <digest>`, `holds <type> <class>`. The classes the compiler makes for itself (a function value's `Spite.FunctionValue`) are
`class` lines too, with `-` for a layout, so a reload keeps their ids (mortaro/spite#691). A reload writes the next one beside it as `<program>.reload_pending`; the program renames it
over `reload_host` once the code is swapped in, so the manifest always describes the code the program runs.

State is matched by name, never by place: each piece of data the lowering makes for state is named where it is made
(`singleton.<class>`, `static.<class>`, `slot.<function>`, `memory.allocations`, `scheduler`, ...). Data that is
neither named state nor a constant (a callback's per-site room) is refused by name when changed code reaches it.

## What a reload never writes is read only

A reload writes the state the manifest names: the slots, the singletons' records, the static objects, the place
table's link to the newest record. It never writes a constant without a name there (the words of a crash, a decimal,
the texts a report reads): a function it brings copies the constants it reads into its own library, and
`check_named_data` refuses a reload that would reach unnamed data that is not constant. Nor does it write the call
table, since each library carries its own. So a hot-reload executable keeps those in its read-only section
(`x64/slotted/`, `read_only_labels`) as every other executable does, and the system does not charge them to the
program's memory when it starts ([optimizations.md](optimizations.md#data-nothing-writes-costs-no-memory-until-read)).
A development build of the compiler had 57 MB of writable data, committed before its first line ran, of which its
call table is 25 MB and the words of its crashes most of the rest (mortaro/spite#985).

A constant the manifest does name stays writable, and so does the place table, whose second eight bytes a reload
writes (`tests/hot_reload_constants_are_read_only`).

## A reload is refused when

The program keeps all of its code, and the answer says why:

- the program does not compile, with the compiler's error;
- a class the program holds objects of has other attributes or other places for them (its objects would be read
  through a layout they do not have), or an enum's values change other than by adding new ones last (a value's
  number included: the answer names both numbers);
- the shared routines are compiled differently (the program starts using threads, say);
- changed code reaches state that has no name;
- the room kept for new code is full or cannot be reserved;
- a function writes more or fewer object literals of one layout than the running program's.

Class ids are seeded from the manifest, so a class keeps the id its objects carry, and a new class takes the next
one after the largest. The compiler's own classes are seeded too: before, a reload that added a class gave it the
running function values' id, so its free routines let those go without letting go of their objects.
An object literal's class is keyed by what does not move when code is added around it: the class and function
that write it, its attributes' names and types in order, and its place among the literals of that same layout in
that function (`Object_<digest>_<n>`). A reload that adds a literal before another therefore leaves the running
literal's id with the literal that made its objects, instead of handing it to whichever literal now comes first.
A reload that changes how many literals of one layout a function writes is refused, since it could not say which
literal the running objects came from.

## System functions a reload adds

Changed code may call a system function the running program never imported (a lock, a thread's wait). The reload
library gives each such function an eight-byte cell in its data, and its calls go through the cell as the
executable's own calls go through its import table. After the slot writes the library lists the cells: a count,
then for each the cell's address and the names of its system library (`kernel32.dll`, or `ucrtbase.dll` for the C
runtime) and of the function. The swap fills each cell with `LoadLibraryA` and `GetProcAddress` before it writes any
slot, and refuses the reload, naming both, when the system lacks the function. The manifest then lists the cell as
that function's `import` (or `library`) line, so a later reload calls through it too. A program that never reloads
pays nothing: its calls go through its import table as before.
A Linux build imports nothing from the system: its calls go through a table of the program's own routines, which a
hot-reload build fills for every routine the target has, so its reload finds each in the manifest
([architecture.md](architecture.md#the-linux-target)).

## Crash reports inside reloaded code

A fault report names its place (file, line, class, function) from the place table: one entry for each run of code
that comes from one line, in order of address, closed by an entry at the end of the code that names no place. An
entry is eight bytes, the run's start in the low half and where its place text sits, counted from the first entry, in
the high half; each distinct text is written once after the entries ([each text a crash report reads is written once](optimizations.md#each-text-a-crash-report-reads-is-written-once)).
The table's second eight bytes hold the address of the newest reload's place record, zero until the program reloads.

A reload library carries a place record for the code it copies: the record before it (the running record when the
reload was compiled, which the manifest keeps as the state `table.places.reload`), where its code starts and ends,
and the entries of every function it copies at their new offsets. One more slot write makes it the newest. The
fault handler walks the records from the newest and reads the table of the one whose code holds the address; an
address in no record and past the executable's code names no place instead of the last function written. The
`spite.function` and `spite.caller` lines name a reloaded frame from the same record (its class and function, as
the place names them), since `<program>.functions` knows only the executable's code, and `at=` gives
`reload+0x<offset>` from the start of that record's code.

A record also holds, after where its code ends, the address of its own call table (zero when the program keeps
none), in the executable's call table's layout with offsets from the record's code: one entry for each call the
copied functions make. A crash report's `spite.frame` lines read the executable's call table for a return address in
the executable and the record's for one in a reload library, so a report through code a reload or a first call wrote
names every frame, as the release build's does (mortaro/spite#866).

## Lines typed at the REPL

A `--repl` build carries the parts above without the watcher (`--repl --hot-reload` adds it): `Spite.ReloadPoint`
then also holds the session `Spite.Session` and the console `Spite.ReadEvaluatePrintLoop`
(`standard_library/common/spite/read_evaluate_print_loop.spite`, and `windows/spite/` for reading the input
without waiting). The start of the program hands the entry instance to the session and starts the console, every
check point asks the console whether a whole line waits, and once the constructor returns the console reads and
runs lines until the input ends. A typed line's value is shown through `Console.Shown`, and a null through
`Null`'s own functions (D4370), so a build with a session counts `Null` among the classes it makes
(`Builder.make_what_a_shown_null_needs`): a line that shows a nullable value then makes no class the program never
made, and the compile server answers it without a full compile (`tests/repl_shows_a_new_class_without_a_compile`).

Each line is a reload. The console writes `<program>.reload_session`: a `var\t<name>\t<type>` line for each
`var` the session keeps, `func\t<count>` and that many lines for each typed function, `load\t<path>` for a file
being loaded, and `line\t<count>` with the line. The compile reads it and writes `Spite.Session`
(`building/reload/session.spite`) as two files of one class, both digested in the manifest like program files.
`.spite/build/spite/session.spite` is the compiler's own code, exempt from the rules like the library: the session
holds one attribute, the entry instance, so its layout never changes: each of the entry's
attributes has a `get_`/`set_` pair reading it through `_running_program()`, each of its functions a function calling it, so
a line names them bare; each kept `var` has a `get_`/`set_` pair over `_loop.kept` and `_loop.keep`, which the
compiler builds as a read and a write of a singleton it writes for the name and the class
(`.spite/build/spite/kept_<name>_as_<Class>.spite`, `Reload.KeptValues`), so a kept value has its own type. `.spite/build/spite/typed_lines.spite` is what the person typed,
checked as program code by every rule (`Mapping.LibraryFile.is_typed_lines`; it is never rewritten), and an error in
it names the typed line as its place (`Diagnostics.TypedLines`): the typed functions, and `run_line(): String?`,
which is the line, `var line_value = <line>` and `return "{line_value}"` for an expression, the statements and a `keep` of
each `var` declared at its top for anything else. An expression that answers nothing is run as a statement there.
The compile's answer tells the type of each such `var` (`session var\t<name>\t<type>`, `outputs/session_facts.spite`),
which the console writes into the next session. A line that does not compile leaves the session file as it was.
What each call may write counts `run_line` as writing anything (`Assignments.is_the_typed_line`): a later line may
write any attribute at a check point, so no code is built on the line written now writing less, and the compile
server can answer the next line without the program's facts growing.

Without the watcher a line is compiled against the files as the program loaded them: a program file whose digest
differs from the manifest's, and that the line does not `load`, refuses the line, naming the file.

## A line that only calls a function

A line such as `shot("intro", 2)` names a function of the entry class and hands it only literals. It needs no new
code, so it compiles nothing (D3741). A build asked for a session (`--repl` or `--repl-port`) writes, in `Spite.Session`, `answer_a_line()` (what the
console runs for each line), and for each function of the entry whose parameters are all `String`, `Integer`, `Long`,
`Float`, `Double` or `Boolean` a `_quick_<name>(call)` that reads the arguments from text and calls it, except a getter or a setter by its name
(`get_shots()`, `set_shots(3)`): a line writes the attribute instead, so such a line is compiled and refused with
the fix it names, as a full compile refuses it. The development build a plain `spite` makes writes none (D4703): a
quick call reaches every function of the entry, so the build would build, and prove over, functions the program
never calls, and the development build builds what the release build builds; its lines all compile. The manifest
lists those functions (`quick <name> <kinds> <answer>`). The line's compile (`CommandLine.QuickCall`) starts by
reading the manifest and the session: when no program file differs from its digest, the session loads nothing, the
line is one call of such a function with literals of the kinds its parameters take, and no typed name hides it, it
writes `<program>.reload_call` (the name, then one argument a line) and answers `unchanged` with the line's
`session value`, without mapping or building anything. `answer_a_line` finds the file, removes it and runs the call;
without it, it runs `run_line` as before. Any other line, and a line compile that falls through, removes a file left
behind, so a stale call never runs.

A line also waits for what it reads (mortaro/spite#738, D3940). `HighIntermediaryRepresentation.LineReads` walks
`run_line`, or the entry function a quick call names, and the entry's own functions they call, and lists the entry
attributes read there that may be `null` and are declared `null` or without a value. A compiled line carries them as
`session reads <names>`, and the manifest's quick line as a fifth field the quick call prints the same way.
`answer_a_line()` first asks `_unset_read()`, which tests each name through `_is_set(name)` (an `if` on the program's
attribute, written for every such attribute); one still `null` makes it call `_loop.hold(name)` and answer nothing,
before it reads a `reload_call`. `Spite.ReadEvaluatePrintLoop` then keeps the line, runs it again at each check point
(reading no other line meanwhile), and once the program serves (its constructor returned) answers
`'<name>' is not set yet at this point` instead.

## A reload writes only the functions whose lowered code changed

A build that swaps code runs no low pass (D3746), so a function's machine code follows from its lowered code alone.
Every such build digests each lowered function (`UnchangedFunctions`, run by the driver and the compile server only
for such a plan: the printed low representation, its flags and its place) and the manifest keeps the digest (`lowered <key> <digest>`). The digest names data by what it is, not by its number, since a line or a new text moves
the numbering of everything after it: a named state by its name (two states that both start as zeroes differ only
there), a constant that points nowhere but into itself (a text) by its bytes, and any other data by its number as well
as its bytes (`UnchangedFunctions.data_said`). A function the compiler writes for a piece of data is named after what
the data is too (`_let_go_before_<slot>`), never after its number. A reload still builds and lowers the whole
program, then leaves out of the emission every function whose digest equals the running one: the program already
runs that code, so only the rest is allocated, emitted and compared. A call into a function left out is resolved
through the manifest like any call into the running program (`Fixups.fix_a_call` leaves it to the reload library),
and a function written again whose `$alone` copy the program runs gets that copy written again too.

A development start (development_builds.md, "How a start runs today") digests every function too, also those it
leaves to their first call, and the manifest marks those `waiting <key>`. A full reload leaves every waiting
function waiting, while the server's quick reload and a first call write every waiting function they lowered
(`UnchangedFunctions.writes_the_waiting`; development_builds.md, "A reload writes a waiting function it builds
again"). A function a reload library writes is no longer waiting.

### A whole compile writes again what an answer wrote

The server's answer knows less than a whole compile about a function it writes: that nothing listens to a list, that a
number never leaves its bounds. Its code is right and says more, so its digest differs from the whole compile's. A
typed line that was the first to need `String._quoted` was followed by a `load` that swapped `_quoted` once more and
named `String`, which nobody had changed. The manifest marks a function an answer wrote `answered <key>`. A whole
compile still writes it again, in its better form, and takes the mark away, but doesn't name its class when that is
a class of the library no file of the program changed
(`tests/hot_reload_swaps_a_function`).

### A reload keeps what the class releases

The server lowers only the rebuilt functions (`QuickReload.lowered_alone`), and names them so: `HighProgram.functions_to_lower()` is what a lowering
lowers, while `built_functions` stays the whole program the running code was built from. Everything that asks what the program has reads the whole
one, as a full compile does: the release that runs an object's `drop()` before it is freed and the one that lets a singleton go, which singletons
nothing writes, which stores into an object no object holds close no cycle, which class objects are written whole, which deferred functions are
built, and the bodies a band copy or an unguarded copy is lowered from. So a `drop()` the save did not touch still runs, for objects made before the
save and after it, and a function the save left alone still counts for what the new code may assume.

Three facts are found while the functions of the whole program are lowered, so a lowering of a few would miss them: that the program runs threads,
that it uses the pool, and that waits are watched. The server keeps them from the whole lowering and hands them to the small one before it starts
(`LowIntermediaryRepresentation.threads_like_the_running` and its neighbours), so `_release` and every `_free_<class>` it writes count atomically
where the running ones do
(`tests/repl_line_keeps_the_counting_of_the_running_program` compares them with the start's). The small lowering also knows every singleton the running program has before it lowers anything
(`Lowering.know_the_running_singletons`, from the manifest's `singleton.<slot>` states), so `_ends` lets them go in the same order as before the
line (`tests/repl_line_keeps_the_order_singletons_are_let_go`).

## A fix in a development build restarts the compile

A build that fixes a file (D1833) runs itself again, so what it builds is the file as written, and a fix the first
fix exposes (a walk rewritten into `items.count(is_cheap)` leaves `total` declared only to be returned) or a refusal
of the fixed code is told as a release build tells it. A `--hot-reload`, `--repl` or reload compile does the same
(D4600, under D4530; it replaced D3747's going on with what the first compile built, which told only the first
round). Only the compile server, which serves until the program ends, writes a fix and goes on: its next reload reads
the fixed file.

## A changed default reaches the objects already made

A build that swaps code can reach every live object with its class number: a build that counts memory
(`--debug-memory`) keeps every allocation in the live list (`memory.live`), and any other, a REPL's included, finds
them in the allocator's own chunks
([optimizations.md](optimizations.md#a-hot-reload-build-finds-its-objects-in-the-allocators-chunks)). The manifest lists every literal default of a scalar or enum attribute of the
program's own classes, and of each attribute the program declares in its reopening of a library class (an `Environment`
setting in `spite/environment.spite` included, so a saved new default reaches the running settings with no
compiler code of their own) (`default <Class.attribute> <bits> <bytes>`: a whole number, a decimal's bits, a `Boolean` or
an enum value's number) and every text literal default of a `String` attribute (`default <Class.attribute> text
<the literal as written>`). A reload whose compile finds such a default changed writes `_reload_settle`: once per reload (it keeps
the generation it settled in the state `reload.settled`), it walks every live object and, in each one of the class,
writes the new default into the attribute when the attribute still holds the old one; a value the program wrote
stays (D3742). A changed text default is compared by content: the reload lowers
`<Class>._attribute_defaults$reload_texts`, which for each changed text writes the new default when the attribute
equals the old text, and `_reload_settle` calls it on every live object of the class (D3750).
`Spite.HotReload.reload_now` calls it right after it swaps the code in and before `Reload.rebuilt`
hears of the reload, through the library's body-less `_settle_the_reload()`, which the lowering turns into a call of
`_reload_settle` in a build that swaps code and into nothing in any other. A build or a reload that changes no default writes it empty.

## A reload settles with every other thread stopped

`_reload_settle` walks the allocator's chunks and writes into objects, so no other thread may allocate, free or write
while it runs (mortaro/spite#836). A build that swaps code keeps a count of the program's threads that run its code
(`reload.stop`, named state: a stop request, the count, the stopping thread) and five routines
(`ThreadStopWriting`):

- **Counted.** The main thread counts itself first thing in `_start`, a pool thread first thing in `_pool_worker`, and
  code C calls back (`_called_from_c_<n>`) on entry; the trampoline stops counting before it returns to C.
- **Waits are not counted.** Around every place a thread waits outside the program's code the lowering
  (`WaitBrackets`) writes `_reload_leave` before and `_reload_come_back` after: a call into C or the system
  (`waits_outside`, every foreign call of the library), a pause, a lock or a condition wait of the thread primitives,
  a thread's join, the waits of `Program.sleep` and the scheduler, and the first-call lock's sleep. Coming back counts
  the thread again and, when a stop is asked, stops counting and waits until it ends.
- **Check points park.** A check point whose flag is raised calls `_reload_park` before the reload point: under a stop
  request it leaves and comes back, so it waits there.
- **The stop.** `_reload_settle` calls `_reload_stop_the_threads` first: it claims the request (another stop already
  asked parks it until that one ends), then raises the check points' flag every millisecond until it is the only
  thread counted; after about two seconds it says once that it waits. The walk, the moves, the defaults and the
  refilled reflection run there, and `_reload_let_the_threads_go` ends the stop. The stopping thread's own waits
  (a fill that reads a file) never park it.

The alarm thread and the fault handlers never run the program's objects and are not counted. No thread is ever
stopped inside the allocator, which waits for nothing through these routines. A build that does not swap code writes
none of this.

### A thread that holds a singleton's lock is not stopped

A thread inside a locked singleton's method holds its lock (the owner at the singleton slot's +40). Stopped there,
it would hold the lock through the stop, and a default or a refilled reflection object that reads that singleton
would wait for it forever (mortaro/spite#883). So `_reload_leave`, `_reload_come_back` and `_reload_park` first ask
`_reload_holds_a_lock`, which compares the owner of every singleton the program locks (`Waits.locked`) with the
thread: a thread that holds one stays counted through its waits and does not park; it parks at its first check point
or wait after it lets the lock go. The stop itself counts and parks with `_reload_leave_always` and
`_reload_come_back_always`. A program that locks no singleton writes the routines as before.

## A reload refreshes what reflection answers

A reflection object (`Psd` as a `Spite.Class`, its `call_declarations`, a `Spite.Enum`) is made the first time the
program asks for it, by its fill function `<kind>._fill_<described>`, and kept in the named state
`singleton.<kind>:<described>` (mortaro/spite#806). A reload whose compile lowers a fill whose digest differs from the
running one has `_reload_settle` fill that object again in place, once, when its slot holds a made object: the
constructor runs again on it, so every reference the program holds answers the new source. `_reload_settle` runs a
fill on whichever thread reaches the check point, so in a build that swaps code every fill and what it calls count
atomically, whoever else calls them (`AloneCounts.settle_with`): the count a function keeps is part of its digest,
and it is settled before the fills are compared. An object the program
never asked for is made from the new fill when it first asks. The compile server does the same for a changed body: it
forgets the constructions the rebuilt functions wrote (`CallDeclarations.Notes.forget_the_calls_of`), notes them again
as it builds them, fills again every reflection object of a class of a changed file or whose constructions changed,
and swaps in each fill whose built code changed; a new fill that asks reflection of anything the running program
never described brings that object's fill along, as [below](#a-line-may-describe-a-class-for-the-first-time).

## A line may describe a class for the first time

A typed value is shown through `Console.Description`, which asks the value's class for its name and its attributes.
In a program that never described anything, the first line that shows a value therefore asks for reflection objects
the running program has no fill for. Such an object is made when it is first asked for, so the running program needs
no change for it: the server builds what is missing with the line and writes it into the reload
(`QuickReload.describe_what_is_new`).

It does so with the step every build describes its classes with (`Builder.fill_the_reflection`), until nothing it
asks for is missing. That step also brings up to date what the new code changes about objects described before: a
fill that has to tell more now, a function that finds a declaration by its value, `Class.make`. Every fill and every
such function whose built code is another one than the server kept is written too, and `_reload_settle` fills the
objects made already again. The step runs only when the new code asks for a description or hands a class to a `type`,
or a class of a changed file is described.

## A line brings along what it reaches

A typed line runs once, at once, so its answer holds everything it needs, and nothing else. Two things decide what the
server lowers and writes for it (`LineReach`), before anything new is studied:

- **What nothing reaches is set aside.** A function that is copied per argument type is built as it was written too,
  so its mistakes are found. In a whole build the pass for unreached functions drops it; in a line
  the copy is the one that runs. The original, and what only the original reaches, is built and checked but neither
  studied nor written, and while it is aside no later study reads it: `count + 1` writes the few functions that show an Integer, not all of `Console.Description`.
  The server keeps what it set aside, and the checks after the swap still look at it. The first line or save that reaches such a function takes it out again, and
  it is then studied and written like a function built that moment. A call the search did not see is answered `full`.
- **What waits for its first call comes along.** In a development build a function the line reaches may still wait for
  its first call ([development_builds.md](development_builds.md#what-waits-for-the-first-call)). Left waiting, each one
  stops the line and asks the server for a library of its own. The answer writes all of them into the line's one
  library. A save does not do this: its new code may never run.

The search follows the calls, the objects made (their defaults and their `drop`) and the class objects asked for (their
fills), through functions that are new or waiting; it stops at a function the program already runs. The log of the
server counts both: `2 functions studied, 18 brought along, 61 left aside`.
`tests/repl_line_brings_along_what_it_reaches`.

## A type keeps every class the running program gave it

A typed line or a save may put an object of a class into a `type` that never held that class (`box.held = Link(box)`).
The object stays there when the line is done, or when a later save takes that code out again, so every later reload
must still call through the type for it, although its own code never makes a `Link`. The manifest therefore names, for
each `type`, the classes the running program gave it (`holds <type> <class>`), and a reload that builds the whole
program gives them back before it finishes (`Development.RunningClasses`). A class that is gone from the program, or
no longer fits the type, is left out. The compile server's quick answers keep the program itself, and need no such
line.

## A reload moves objects to new attributes

In a build that swaps code every object of a program class is made with room to spare: its size is what its
attributes take plus as much again (at least 64 bytes), and `^back@<offset>` in the manifest's layout keeps the
place of its back word. A reload lays such a class out from the running layout (`Layout.lay_out_to_move`): an
attribute of the same name and type keeps its place, a new or retyped one takes the place of one that went, or the
next free place, and the size stays the running one, so every live object already has the room. A back word keeps
its running place too, the one several classes share (a `parent` typed by a union) included
(`Layout.running_shared_back_offset`). Only when the new
attributes do not fit is the reload refused, naming the class (D3743). For each class whose layout changed the
reload compiles `<Class>._attribute_defaults$reload_fill`, the class's defaults for the new attributes alone, and
`_reload_settle` walks every live object: in each one of the class it clears the new places and calls that function
on it, so a new attribute holds its default and every kept one keeps its value. A removed attribute's value is not
released. A change to the compiler's own generated attributes (the `_live_*` state of the tags of an assembly) moves
the objects like any other change when the class assembles again
([A reload that changes the tags](#a-reload-that-changes-the-tags)); for any other class it is still refused: the new
state would start empty while the objects the old tags made stay placed, so the tags would be made a second time
beside them (one program's login screen drew each field twice).

## A reload that changes the tags

In a build that swaps code, the desugarer (`abstract_syntax_tree/markup`) writes a constructor that assembles tags
(its statements from the first tag on are tags, braces, blocks that write tags, `var`s and assignments to them, and
none before it is a `var` but those right before the first tag, which move with the tags: Slop's `Hero` works out
`var facing` first) as two functions: the constructor keeps what comes before the first tag and calls
`_live_assemble()`, which holds the rest and sets `_live_shape`, a number worked out from the constructor's text. Each
tag outside a live block takes its object from `_live_again_<name>()`, which answers the object the tag's handle
`_live_site_<name>` holds, or makes one. A tag is named by its path (`panel_tag_2_caption_1`), so a tag keeps its
handle when tags are added elsewhere. `_live_reloaded`, which every reload calls, compares `_live_shape` with the
number the new code carries: when they differ, `_live_reassemble()` takes the component's own children out, sets the
counts of its live blocks to zero and runs `_live_assemble()` again, so every tag takes back its object (with its
state), a new tag makes one, and an object no tag takes back stays out of the tree; when they match it runs the
pieces as before. The reload's new or removed `_live_*` attributes move the objects in place
([A reload moves objects to new attributes](#a-reload-moves-objects-to-new-attributes)), and the validator lets a class
holding `_live_reassemble` take them (D3749).

A wrapper's brace runs the writer's `_children_of_<tag>` maker again whenever a reload hands the children again or
runs the wrapper's pieces, so in a build that swaps code each tag the maker makes takes back its object
(mortaro/spite#751, D3941): a tag at the top of the passed children calls `_passed_again_<name>(placed_under)`, which
answers the object it made last time for the same place (`_passed_unders_<name>`) while that object is out of the tree
(the brace took its set out just before), and a tag inside another calls `_passed_again_<name>(<holder>)`, which
answers the object it made inside the holder taken back; otherwise it makes one. `_live_reassemble()` first takes out
the children each region placed in an owner a tag takes back, last region first, so a wrapper assembled again holds
its passed children once.

In a build that swaps code, every public attribute a brace could read gets its generated setter (`set_<name>`), even
when no brace reads it now; a plain build writes one only for an attribute a brace reads. So a body edit that stops
reading a public attribute, or starts reading it again (`shown_status` returning a text instead of `status`), changes
no class's functions and the compile server translates the body alone instead of answering full (D3944). Each
generated or written setter of such a class calls `_live_written("<name>")`, which runs through `_live_run(index)`
every piece `_live_reads(index, name)` says reads that attribute now. `_live_run` can call every piece whatever is
read, so what a setter may write stays the same across such an edit (the server answers full when a rebuilt function
may write more than before) and only `_live_reads`'s body changes (the three functions are written by
`compiler/abstract_syntax_tree/markup/written_dispatch.spite` from what `live_pieces.spite` says each piece reads). A private attribute keeps its setter
only while a brace reads it, so adding one stays a quick reload (a new function is not); an edit that makes a brace
stop or start reading a private attribute adds or removes `_set_<name>` and answers full.

## A proof follows what the pieces read now

`_live_run` can call every piece of its class, so through `_live_written` every setter of a class with pieces could
reach every piece, and a piece writes the attributes of the tags it holds. A proof that asks what a call may assign
would then see a setter write far more than the plain build's setter, which calls only the pieces that read its
attribute, and refuse a program the plain build accepts (Slop's heroes_live: `Holder.report_cards` proves
`on_changed`, then an `append` reaches `Hero.set_level`, whose plain setter never runs the piece that writes the
holder's `on_changed`; mortaro/spite#727, D3945). So the proofs read a call `_live_written("<name>")` as calls of the
pieces `_live_reads` says read `<name>` now (`HighIntermediaryRepresentation.PiecesReadNow`, used by
`Assignments.read_for_narrowings`: the narrowings kept across calls and the copies made to narrow), exactly the reach
of the plain build's setter. The generated code keeps the dispatch, and the study the optimisations and the compile
server keep (`high.assignments`) keeps its every-piece reach, since lowered code stays across swaps while every proof
runs again after each swap ([The checks run after the swap](#the-checks-run-after-the-swap)): a save that makes a
piece read more is judged then.

## A build that swaps code translates each function on its own

A build that swaps code is a plain translation (mortaro/spite#727): what the code of one function is must follow
from its own text and the declarations it reads, never from what another function's body does, so that a reload
can translate a changed function alone. Every study whose answer would carry a fact from one body into another's
code gives its general answer instead (the plan's `translates_alone`, `compiler/build_plan`, which registers the
passes below differently or not at all): no parameter is taken without a count
(`taken_parameters`), no object is embedded in or lent to its holder (`embedded_attributes`, `lent_attributes`),
no list stores its items inline (`inline_items`), no chain is fused and no loop banded (`fused_chains`,
`banded_loops`), no making leaves out a default by what the code after it writes (`replaced_defaults` keeps only
what each constructor leaves out, [asked again on every reload](#a-reload-asks-again-which-defaults-a-constructor-leaves-out)), and no attribute counts as one nothing writes
(`numbers_nothing_writes` of the range proof stays: it decides which conversions a program may write). The passes that were already off in such a build stay off. The
program behaves as the plain build; it only runs slower.

Some facts are the language's meaning and still read every body: which functions wait (`Waits`, so which become
resumable and which singletons are locked), what each call may write (`Assignments`), which classes can close a
cycle, and what reflection and `Function` facts answer. A reload therefore still builds the whole program.

## A compile server translates a changed body alone

A `spite --hot-reload` (or REPL) run that starts the program also starts a compile server beside it
(`CommandLine.CompileServer.Launch`): it writes `<program>.compile_server.cmd` beside the executable, which runs the
compiler with the build's flags and `--compile-server=<id>` in the background with nothing on the console, and again
three seconds after each time it ends (at most 1000 times), until `<program>.compile_server_stop_<id>` exists. The
server (`CommandLine.CompileServer.Server`) first checks that every program file on disk is the one the running
manifest digests (a save that is not swapped in yet, or that does not compile, makes it end at once and try again
later), then builds the program once as a reload would, leaving the typed line of the session out and every typed function
the running program's `typed_lines.spite` does not hold (`Builder.without_new_functions`), keeps what it
built, lowers the whole program once for the facts its shared routines rest on, listens on the first free local port
from 47300 and writes `<port> <id>` into `<program>.compile_server`. A server that finds a program file that differs
from the running manifest (the session's generated `session.spite` and `typed_lines.spite` included) builds nothing: it listens at once and compiles every reload in full
([A full answer is compiled by the server](#a-full-answer-is-compiled-by-the-server)). The server ends with its program
([A compile server ends with its program](#a-compile-server-ends-with-its-program)); a run of
another build stops the server an earlier run left. Each answer is logged in
`<program>.compile_server.log` (`answered <first line> in <ms> ms`, `translated <keys>` for the functions the server
built again and `spent` with the time of each step), which is how the spec test sees that only the changed function
was translated.

A reload compile (`--reload-at`) first asks the server (`CommandLine.CompileServer.Client`): it sends `reload <address>`
and prints what the server answers up to `end`, the same lines a reload prints. When the server answers `full`, or no
server listens, the compile goes on as before, and the server ends so the batch file starts a fresh one, which builds
what the program then runs. The run starts the batch file and the watcher through PowerShell's `Start-Process
-WindowStyle Hidden`, so both have a console of their own: a server, and the compiler it starts for a full answer,
keep working after the shell that started the run is gone (mortaro/spite#739).

The server answers a reload itself (`CommandLine.CompileServer.QuickReload`) when
- every file of the program it built has the digest the running manifest holds (it built what the program runs),
- the session holds no typed line, or only a line that calls a function of the entry with literals
  ([A line that only calls a function](#a-line-that-only-calls-a-function): the client writes `<program>.reload_call`
  once the server answered), and the typed code is left out of the comparison,
- a fresh parse and resolution of the program finds each class of the changed files with the attributes, function
  signatures and enums (each enum's values, in order, with their numbers) it had when the server built it, or with private attributes or
  [private functions](#a-new-private-function-is-swapped-in) added (each function is paired
  with the one of the same signature). A changed default takes the new declaration into the kept class, builds the
  class's defaults again (the reload settles the objects already made, as a full reload does) and builds again every
  function of the program that names a changed public attribute, without the range proof (the checks after the swap
  prove them; the manifest keeps the number the running program was proven with, so a reload that puts the default
  back is proven as before). An added private attribute joins the kept class and is laid out from the
  running layout (`Layout.lay_out_to_move`); one that does not fit in the running objects goes `full`. A changed enum
  goes `full` too, so the one rule of an enum's values (new ones only last, every number kept;
  `Validators.CommandLine.HotReload.check_enum_values`) judges it on one path, never a copy of it here,
- every function built from a changed file, built again in the kept program from its new declaration, either prints
  the same as before once its numbers, texts and lines are left out
  (`Printers.HighIntermediaryRepresentation.Printer.masks_constants`), or, when it calls, reads, writes or makes other
  things, the whole-program studies run again on the kept program with the new functions and keep their answers
  (`QuickReload.keeps_the_program_facts`): the same functions wait, the same singletons are locked, shared, atomic or
  steady, the same work is started, and no rebuilt function may write an attribute it could not write before (new
  attributes and those of a class the program never had aside, since no running code reads them). A function that
  becomes a function value is asked the same: what a call of any function value may write stays as it was
  (`StudiedWrites.first_newly_written`), and no started work reaches it (`StudiedWrites.first_started`), or the answer
  is `full`. The new answers then replace the kept ones. New code that
  asks what a function does goes `full`. Code that makes a class the program never made does not: a build that swaps
  code never counts on a class not being made.

It then lowers only those functions (and what the lowering writes for the whole program), leaves out of the reload
every function whose lowered digest the program already runs and keeps every function it did not lower as running
(`UnchangedFunctions.keep_what_was_not_lowered`), and writes the reload library and the manifest as a reload compile
does (`Outputs.written_reload`). A changed body therefore reloads without building, proving or lowering the rest of
the program. Anything else is answered `full`.

## A web page cannot ask

The compile server and the REPL port listen on `127.0.0.1`, which a web page open in a browser on the same machine
reaches too (mortaro/spite#1280). A browser always sends its request line first, `METHOD target HTTP/1.1`, a WebSocket
handshake included, and a TLS handshake or any other binary start holds control bytes before its first newline. So a
connection whose first line ends in a word starting `HTTP/`, or holds a control byte other than a tab, is closed at
once: the compile server answers nothing of it, and the REPL closes it before any line of it is run, however the bytes
arrive. Every other program on the machine can still reach both ports.

## The program asks the compile server itself

A running `--hot-reload` program asks the resident compile server directly (mortaro/spite#753, D3943): on a save or a
typed line, `Spite.HotReload.asked_the_server` reads the server's port from `<program>.compile_server`, writes
`<program>.compile_server_asks` (so running checks stop) and sends `program <address> id=<id>` over a `Tcp.Client`
(with ` line` behind it when a line waits for the answer), with the id the port file names beside the port: a server with another id (one that took a port a server of another
program left) answers `elsewhere` and the program waits for its own. The server
does what the relay compiler did before it: a line that only calls a function is answered `unchanged` with its call
file and its `session value`/`session reads` (`QuickCall.asks`), a session that loads a file answers `full`, a typed
line is taken by the server, and every answer line comes back on the connection up to `end`; the program swaps as
before. No `cmd.exe` and no second compiler start per save, so a save no longer depends on the console the program
was started from (mortaro/spite#739). The program never starts a compiler (mortaro/spite#753, D4161): a `full`
answer is compiled by the server ([A full answer is compiled by the server](#a-full-answer-is-compiled-by-the-server)),
and while no server listens (the first start, a server starting again after a full answer) a save waits: a
program a run started says once `spite: the compile server is not listening yet, so the save reloads once it
listens`, goes on with the code it has, and reloads at the first check point that finds `<program>.compile_server`
again. A typed line cannot go on without its code, so it waits at its check point, asking every 100 ms for up to ten
minutes.

## A program started alone starts its compile server

A run (`spite --hot-reload`, a REPL run) hands the program the id of the server it started in the environment
variable `SPITE_COMPILE_SERVER`, and such a program only waits for that server. A program started alone (its
executable run directly, as the spec runner does) has no run to start one: the first time it needs a server and
none listens, it starts the compiler that built it with the build's flags and `--compile-server=<id>` (the time in
milliseconds and a count, so a stop file an earlier server left never stops it) in the background with the library's
`Process.start()`, which names no system (D4802), and waits at that check point until it answers, as a typed line does
(`_start_a_server_when_alone`, again whenever its server ended without answering): such a program has no one watching it, so a save it saw is taken before it goes on. That is the resident server, not a
compile per save, and it starts again only once a started server has answered and gone (a full answer ends it). A
server whose id `<program>.compile_server_watch.ps1` does not name writes and starts the watcher itself
(`Launch.watch_the_program_for`), so it ends with the program.

## A program used on another one does not watch

A development build of a tool (the compiler itself, built with `--development`) carries the reloader, and its own
sources often change while it works on another program. `Spite.HotReload.start` therefore watches the folders only when
the program is the one being worked on (`_is_the_program_worked_on`): its working directory is the folder it was built
from, one below it or one above it. A run always starts its program there, and so does the spec runner. From any other
folder nothing is watched, so no save is taken, no compile server starts, and the work goes on with the code it began
with. A typed line still reaches such a program (mortaro/spite#979,
`tests/a_development_build_used_on_another_program_never_reloads_itself`).

## A full answer is compiled by the server

When a program's question cannot be answered by translating the changed bodies alone, the server compiles it in
full itself (`Server.answered_in_full`, D4161): it takes its port out of `<program>.compile_server` (so the compile
it starts does not ask it), runs its own compiler with the build's flags, `--executable-path` and `--reload-at` in the
program's folder (the reload compile a program started before, now a child of the server's own console), and sends
its lines up to `end`. A compile that fails sends `stopped <status>` first, so the program refuses the reload with the
compiler's words; the server then writes its port again and keeps listening. A compile that succeeds ends the
server, and the batch file starts a fresh one that builds what the program now runs. The log says
`answered full in <ms> ms ... compiled by the server's own compiler (<why>): status <status>`.

## A question that ends the server is answered in full

The server writes the address it is answering into `<program>.compile_server_answering` before it works on a question
and removes it once it answered and the checks after the swap are done. A server that ends while answering (a fault in
the quick path) leaves it behind; the program then gets no answer, so it does not give up on the save or the line: it
waits for a server as when none listens (a program alone starts one again) and asks again. The next server finds the
same address in the file and answers that question in full with its own compiler (`Server.ended_answering`), which
takes or refuses it as a full compile does, so a question that breaks the quick path still gets the full compile's
answer.

## What an ended run leaves is not read again

A server that is stopped by force (its console closes, or a job that holds the run ends, as the spec runner's does)
leaves its files behind, and a run in the same folder asks about the same first address. So a program removes two of
them when its hot reload starts, before it asks anything (`Spite.HotReload.start`), however it was started: the
address being answered (`compile_server_answering`), which made the first save of the next run a full answer
(mortaro/spite#1186), and what the checks after a swap told (`compile_server_says`), which the next run printed as its
own. The others are safe as they are: the port file and `development_start` are removed by the start that writes them
again, `repl_port` when nothing listens there, `reload_session` and `reload_call` before a line is read,
`compile_server_asks` by the server before each answer, the kept build is compared by its key and digests, and
`compile_server_stop_<id>` names one server only.

## A hot-reload build says how far it is

The first build of a development run (a plain `spite`, `--hot-reload`, `--repl` or `--repl-port`, and of such a `--build`) prints one line on the
error stream as it enters each phase, with the seconds since the compile started: `spite --hot-reload: reading the
program (0 s)`, then `resolving names`, `building`, `proving`, `cleaning the built code`, `lowering`, `noting what a
reload compares` and `writing the executable` (`Diagnostics.Progress` through the `ShownProgress` the plan picks for a
development start, `QuietProgress` otherwise; mortaro/spite#803, #864). While it builds, a line
at most every 10 seconds says how many functions are built, how many wait and the last one built
(`spite --hot-reload: building, 5120 functions built, 312 waiting, last Game.Hero.update (95 s)`), so a stuck build
can be told from a slow one, and a build that keeps making new functions shows which (mortaro/spite#857). A big program's first build
takes minutes, and without these lines it looks stalled. A `--validate-unreached`, a `--release` build, the compile server and the compile
it runs for a reload print none: a check answers in one report, and a reload's answer is the program's to show.
They are printed only on a terminal: redirected to a file or a pipe, none is, so what a caller reads never depends on
how fast the machine is (mortaro/spite#993, D5236).

## A reload tells which errors still count

The server keeps the errors it told last (`CommandLine.CompileServer.ToldErrors`, by place and the words before the
advice). Each answer for the program is written as: one `<path> changed` line per changed file (from the program's
folder), `void: <places>` for told errors the answer no longer finds, the new errors and other lines as the compile
printed them, and the count, `N errors, K from before: <places>` naming the places of errors told in an earlier
answer and still there (`answer_lines`, for an answer in full; `cleared_lines`, for a swap that built, after errors
were told). An answer whose compile finds no error after an answer that did ends `no errors`. The compile in full
checks the whole program, so an error in another file that followed from the changed one is voided like the changed
file's own (D5233, D5236). An error in a line typed into the REPL has that line as its place, not a file: it is
told in that line's answer alone, never counted, kept or voided.

### A waiting line is given every error

A line typed or sent over the REPL's port waits for its own answer, and whoever sent it may never have read the
console, so that answer has every error in full, those told before too: a bare `1 error, 1 from before: <place>` would
leave out the words. The program says in its question that a line waits (`ToldErrors.a_line_waits`): the session file
can't tell, since an answered line stays in it, and the next save would pass for a line and its errors for unread ones.
An error first told to a line is told in full to the next save as well, since the console did not show it; `void:` and
the count stay as they are.

## A failing answer never ends or restarts the server

A compile stops at its first mistake outside a check and runs itself again for a fix it wrote (D1833), which starts the
same command line again (before mortaro/spite#977 a failing check started one more round of it too). In the server that command
line is the server's own, so a second server would start and the first would wait on it forever with the program's
question unanswered (mortaro/spite#805). The server therefore never does either: it goes on after a fix like any
build that swaps code (`Fixes.go_on_after_a_fix`), a failure while it builds the program ends it as a plain mistake
does (`Gathering.serves`, no rounds; the batch file starts it again), and a failure while it answers a question is
gathered (`Gathering.answers_a_question`, as `goes_on` gathers) so the answer goes `full`: the compile the server
runs for it writes the fix and answers the compiler's words, which the program hands to a waiting REPL line as
`{"ok":false,...}`. A typed line the server never answers is refused with words too
(`the compile server did not answer, so the line was not compiled`), never left waiting. A fix the server would write
into a file edited since it read it is not written (`Fixes.leave_a_changed_file_to_the_next_reload`, mortaro/spite#807):
the file keeps the newer save, which reloads like any other, instead of the server reading the program again.

## A crash in a line or a swap leaves the program running

A REPL line that crashes, and a reload whose new code crashes right after the swap, are reported and the program goes
on (mortaro/spite#742, D4160). A build that swaps code keeps two rescue records in its data, `crash.rescue_line` and
`crash.rescue_swap` (named state, so a reload reaches the running ones): each holds whether it is armed, the thread
that armed it, the stack pointer and the address to go on at, and the registers a call keeps (`rbx`, `rbp`, `rsi`,
`rdi`, `r12` to `r15`, `xmm6` to `xmm15`). Every way a crash ends the program (the stop routine, a stop written in
place, a library that cannot be opened, a native fault after its report) calls the routine `_crash_rescue` instead
of `ExitProcess` in such a build (`RuntimeRoutines.exit_after_a_crash` asks the generator's `CrashRescuing`, which the plan
chooses: `RescuedCrashes` writes the rescue routines and calls `_crash_rescue`, `StoppedCrashes` writes none and calls
`ExitProcess`, `BuildPlan.crash_rescuing()` for Windows and `linux_crash_rescuing()` for Linux, each generator its own pair). It takes the armed record of the crashing
thread whose stack pointer is the deepest, opens the crash gate the thread holds (`crash.gate`, so other threads go
on), disarms it, puts the kept registers back and goes on at its address; with no such record it ends the program
as before. Other builds write none of this: their code is unchanged (identity).

- **A line.** `Spite.ReadEvaluatePrintLoop` runs each line through the body-less `_crashed_calling(_run_the_line_now)`,
  which the lowering turns into a call of the routine `_rescued_call`: it keeps the registers in `crash.rescue_line`,
  arms it and calls the function value; it answers `false` when the call returns and `true` when a crash came back to
  it. The crash report is what a plain run prints; in such a build the report the compiler writes for a crash calls
  `Spite.Fault._crashed_for_a_rescue` and `_frames_for_a_rescue` (`Reports.report_name`), which print it as `crashed` and
  `frames` do and also keep it in `Spite.HotReload._crash_report`. The line's answer is then `ok: false` with
  `the line crashed, and the program goes on:` and the report on the REPL port, and `the line crashed, and the
  program goes on` on the console under the report; the program goes on from the check point the line ran at.
  A native fault (a division by zero) is rescued the same way; its report is printed but not kept for the answer.
  A stack overflow uses up the stack's guard page, so both resumptions call `_rearm_the_stack_guard`
  (`StackGuardWriting`) once the stack is back where the record was armed: it calls the C library's `_resetstkoflw`,
  which puts the guard page back under the committed stack, above the thread's 64 KB stack guarantee, so the next
  overflow in the same run is reported and rescued too.
- **A swap.** The check point that ends a pass of a loop of the program's own code calls the routine
  `_rescued_check_point` instead of the check point (a resumable function's does not; `Statements.call_the_reload_check_point`
  writes `_rescued_check_point`): it ends the window of an earlier swap when it is reached at the same depth or
  above (the loop came round), keeps the registers, the caller's frame (`rbp`) and its own return address in
  `crash.rescue_entry`, and calls the check point. A save is swapped in only there: a check point elsewhere (inside `Program.sleep`, around a call
  that waits, in the library) leaves the save for the next one and raises the check point's flag again
  (`_rescues_a_swap_here()`, `_raise_the_check_point()`), at most 20 times, after which it swaps it in unguarded.
  When that check point swaps in saved code, `Spite.HotReload` calls the body-less `_rescue_the_swap()`, which copies
  the entry record into `crash.rescue_swap` and arms it with that frame, and the swap keeps each slot's running
  address (`_put_back_slots`, `_put_back_values`) and the running manifest as `<program>.reload_before`. The window
  lasts until the loop comes round to that check point or the function holding it returns (its every return compares
  the record with its frame and disarms it). The swap raises the check point's flag, and while the window is open every
  check point raises it again (`_swap_window_is_open()`), so the loop's own check point is reached on its next pass even
  when a check point inside the pass (in `Program.sleep`) answers the flag first: a crash many passes later in the same
  function keeps the save. A
  crash in the window (the live pieces a reload runs again included) comes back to the routine, which writes its
  kept return address back (the calls made since returned through that stack word), marks the record and calls the
  check point again: `_crashed_after_the_swap()` answers `true` there, and
  `Spite.HotReload._put_back_the_swap` writes the running addresses back into the slots, puts `reload_before` back as
  the running manifest and says `spite: the new code crashed right after the reload, so the program goes on with the
  code it ran before: save again to reload`. The program then goes on after that check point with the code it ran
  before. What the crashed code already wrote stays written. The compile server built the new code, so the next
  save is compiled in full.

The lowering reaches the rescue through `LowIntermediaryRepresentation.CrashRescue`, held on the lowered program:
`NoRescue` unless the development additions lay out the rescue rooms, which put `Development.RescuedCrashes` there.
The fault report, a `crash` statement, a function value's call, the reload check point and the list of written
functions ask it, so no stage tests whether the rooms are there.

## A compile server answers a typed line

A typed REPL line that is not a quick call is answered by the server too. The client asks `reload <address>
typed`; the server reads the session, writes `Spite.Session` from it again (`Building.Reload.Session`), and when its
`session.spite` is the one the server built or only adds functions to it
([below](#a-kept-variable-and-a-typed-function-are-new-functions-of-the-session)), and it loads no file, it parses the new `typed_lines.spite` alone, pairs `run_line` with the kept one and translates it
as a changed body (`QuickReload.took_the_typed_line`). The manifest takes the digest of that `typed_lines.spite`
(`take_the_typed_digest`), so a `load` of a file nobody changed finds every file as the program runs it and answers
`unchanged` (`tests/hot_reload_adds_and_removes_functions`). The members the compiler writes into a file (`equals`, `copy`,
`deep_copy`, getters and setters) are left out of both sides: `Spite.Session` is a singleton, so the class has none
of them, though the file alone would. The answer carries the line's `session value` as a full compile's
does; an answer to a save or a quick call carries none, though the kept `run_line` is the last typed line's. Any other line (a `load`, a kept `var` or a typed function written again with
another signature) is answered `full` and compiled as
before, and so is a line typed while a program file changed since the server kept it, outside `--hot-reload`
(`QuickReload.line_meets_a_changed_file`): a line is compiled against the files as the program loaded them, so the
full compile refuses it until a `load` takes the change. Whether the server read the files before or after the
program changed one must never change the answer (mortaro/spite#915). A typed line is held to the rules a full compile holds it to
([below](#a-typed-line-is-checked-on-what-it-built)); a line they refuse is answered `full`, so the server's own
compiler gives the refusal a full compile gives (`the checks refuse the typed line`). A line that cannot be built (a name nothing declares) is gathered, not
crashed on: the building goes on with a stand-in value and the server refuses it
([below](#a-mistake-in-a-typed-line-is-answered-by-the-server)). A changed body
or line that hands a class to a `type` that never held it (a `String` or an enum shown through `Debuggable`, say)
dispatches again ([below](#a-type-that-holds-a-new-class-dispatches-again)).

## A kept variable and a typed function are new functions of the session

A line that keeps a `var` writes a `get_` and a `set_` of it into the next line's `session.spite`, and a line that
types a function writes that function into `typed_lines.spite`. Both are functions of `Spite.Session` that the kept
program has not read, and the session's layout stays what it was: its one attribute. So the server pairs the fresh
file with the kept one function by function (`TreePairs.pairs_a_tree`), reads what has no pair as a new function of
the class (`read_the_new_functions`), and builds what the line calls of it with the line. A typed function is built
by its own line, called or not, so a mistake in it is told there (`QuickReload.read_the_typed_functions`), and it is
taken back with a refused line. A function the fresh file no longer has makes the line whole: a `var` typed again
has no accessors while its line runs, and nothing takes a function out of the kept class
(`tests/repl_variable_and_function_are_answered_quickly`).

## A mistake in a typed line is answered by the server

A typed line the full compile would refuse (a name or a member nothing declares, a number too large for a Long, a
call with the wrong arguments) is refused by the server itself, without a compile: the building goes on past the
mistake while gathering (every builder that told a mistake stands in with `Values.unbuilt` or returns, instead of
crashing on what the mistake left missing), and when the first mistake gathered sits on the typed line
(`QuickReload.the_typed_line_was_refused`, its `typed_line` set from the session's shown lines), the server answers
`stopped 1` and that mistake's listing as the full compile prints it, then keeps listening
(`refusal_of_the_typed_line`). The program shows it as it shows a refused full compile. A mistake anywhere else,
or one only the checks after the swap find, is still answered `full`. A saved file the server reads again
(`QuickReload.fresh_model`) goes on past its mistakes the same way: a type nothing declares stands in as `nothing`
(`NameResolution.Types.unresolved`), the gathered mistake answers `full`, and the server keeps listening.

## A refused line leaves nothing behind

The server builds a typed line into the program it keeps, so a refused line has to leave it again: its functions, the
copies and classes it asked for, the sites it recorded, its walk and its text. `BeforeTheLine` holds them before the
line is built (`hold_the_text` before it is read, `hold_the_functions` and a `Building.Checkpoint` before it is built)
and `refusal_of_the_typed_line` and every answer `full` put them back, and `drop_the_typed_functions` takes the
functions the line declared out of the session's class again. What the line recorded is judged before it is
lowered ([below](#a-typed-line-is-checked-on-what-it-built)), so a line the checks refuse writes no library and the
server doesn't count its functions as code the program runs. The kept program then holds the last line that was taken, so the checks
after a later line or a later save never tell the refused line's mistake again, and a line that asks for the same names
builds them anew. A refused line that came while the checks after a swap were running starts them again, as every
answer does. `tests/a_refused_line_leaves_nothing_behind`.

## What a replaced function recorded goes with it

The proofs judge the sites and the narrowed reads the builder recorded, and the checks after a swap judge all of them.
A function that is built again records its own, so what its body before recorded is let go first
(`Building.RebuiltSites`): a mistake that a save repaired is not found again, and a proof that rested on a body nobody
runs is not asked for.

## A typed line is checked on what it built

Before it lowers a typed line, the server proves what building the line recorded, not the whole program
(`SwapChecks.checked_the_line`): the recorded sites (the present values, the proven checks, the loop narrowings,
the guards, the lost writes and the literal conversions) and the narrowed reads that this answer's building added,
the ones past the counts taken before it built (`sites_before`, `reads_before`), and the rules after building on the
line's own fresh walk alone (`check_the_typed_walk`: a call inside an argument, a range's step, an unused name), so a
typed line is refused as a full compile refuses it. A refusal there is answered `full`.
The rules after building on every other file's walk (the line's fresh one is in the list,
`QuickReload.take_a_fresh_walk`) and the whole program's checks then run after the answer, as for a save
([below](#the-checks-run-after-the-swap)), and a refusal they find is printed on the program's console. On a large user
interface program
the whole checks took 64-70% of a typed line's 11-17 s (mortaro/spite#784).

## A type that holds a new class dispatches again

When building a changed body or a typed line hands a class to a `type` that never held it (`Context.fillers_added`
moved: a typed `names[0]` shows a `String` through the session's `_loop.shown_value(Console.Shown)`), the
functions that call through that type, or ask a value of it for its class, were lowered with a dispatch over the
classes it held. The server counts each
type's classes before it builds (`GrownTypes.count_the_fillers`), and when a type grew it lowers again, beside the
rebuilt functions, every built function that calls through it (`dispatches_again`, `asks_a_grown_shape`: a
`ShapeCall` on that type or a `Class.OfValue` of it among its values, read from the representation,
mortaro/spite#842); their built code is unchanged, so no study runs
for them. A type with an attribute that has one place in every class it held (`Layout.shared_offset_of`) is
answered `full`, since the new class may hold it elsewhere. A development build shares no places, so there each read
picks the class's own.

A new class in a type can also close a ring: objects of a class the program runs could now hold each other through
it, and the running code stores them without looking for that. The lowering finds the rings of the whole program at
each reload; when a running class is in one it was not in before, or two rings of the running classes became one, the
answer is `full` (`KeptCycles.first_that_changed`).

## A reload reaches only what the running program has

A quick answer swaps code into the running program, so everything that code makes or calls has to be there already
or be written in the same reload. Building the new code can add a class the program never had: a typed `names[0]`
shows a `String?` through `Console.Shown`, which adds `Spite.Absent` for the absent case. Before lowering, the
server lays out every class of the program that has no layout yet and gives it the next class id
(`QuickReload.lay_out_the_new_classes`, `Layout.lay_out_a_new_class`), as a full build would. After lowering, every
call of a written function must go to a function the reload writes or the program runs
(`WrittenFunctions.first_unwritten_call`, the check a full build crashes on). A call to a function the server built
but the program's build left out (nothing called it) lowers that function too, and so on for what it calls
(`QuickReload.wrote_the_reload`); a call that still goes nowhere is answered `full`, naming the function, instead of
ending the server while it answers.

What the running program has reaches the stages as `ProgramModel.running`, a `RunningProgram` the command line gives
(`CommandLine.running_program()`): `RunningHost` holds the manifest the program wrote, `NoRunningProgram` stands for
a build with nothing running, whose host is empty (no stubs, layouts, defaults, digests or unread defaults, so the
reload fills, the text settles and the settling find nothing to do) and which proves every attribute
([proofs.md](proofs.md#a-reload-keeps-only-what-the-running-program-proved)). No stage asks whether a program runs.

## A save of the same bytes is unchanged

A reload asked when no program file differs from the digest the server kept, and no file of the program's folders
is one the server never built (`QuickReload.adds_a_file` maps the folders again), answers `unchanged`: nothing is
built, lowered or swapped, and no checks run after it, unless a newer question stopped the last ones. A new file
answers `full`. A compile that finds no file changed (a typed line the same as the one before) answers `unchanged` after
the line's `session` lines, so the console still shows the class of what it answers.

## A new private function is swapped in

A changed file that adds a function whose name starts with `_`, and changes nothing else of the class's shape, is
answered quickly, as an added private attribute is: the new declaration is read into the kept class
(`NameResolution.Reading.read_function`), and the functions that call it build it as any function they reach. It has
no kept text, so the whole-program studies run again for it
([The studies read only the rebuilt functions again](#the-studies-read-only-the-rebuilt-functions-again)), and the
reload writes it as a function the running program lacks. A removed or retyped private function still goes `full`.

## A reload asks again which defaults a constructor leaves out

A build that swaps code leaves out the defaults each constructor replaces
([optimizations.md](optimizations.md#defaults-the-constructor-replaces-are-never-made)): a naive build that made them
all made a whole resolver for each of the compiler's helper objects (mortaro/spite#802). A development build is
instant (D4433), and a naive program that makes what it never reads is not: it decides this as the plain build does,
a default only left-out defaults read included ([below](#a-reload-makes-a-default-it-reads-again)). A constructor leaves out a default it writes before anything reads
its object, when the default's value is a constant or makes an ordinary object (no singleton, no `drop`) whose
defaults and constructor change nothing but that object and never stop the program, and no default that stays reads
it. A making that reading as written cannot judge (a list literal appends to the list it makes,
`var names = ["common", "windows"]`, and the append tells the list's observer) is run to its end on what it makes
([optimizations.md](optimizations.md#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet)); a singleton it
reaches is never left out, its first use is kept where the default was; and the rounds go on until no constructor
leaves out more, since a helper's `Context(no_program, no_resolver)` is quiet only once `Context` itself leaves its
resolver out. Option (b) of D4433, the shape of the code alone in one round, left all three out: `Program()` or a
list literal in a helper's defaults kept every object that holds the helper whole, and the naive compiler made a whole
`Context` and resolver for each variable it built, taking over 170 s for a test it had built in 37 (mortaro/spite#854).
The program behaves the same in both builds.

What a constructor leaves out rests on the bodies of the classes its defaults make, so every quick answer asks the
rule again over the kept program with the rebuilt functions in place (`QuickReload.keeps_the_left_out_defaults`,
a few milliseconds). The defaults each constructor runs instead (`<constructor>$defaults`) are lowered with every
answer and swapped when their code changed. When a constructor now leaves out other defaults, it is lowered again
too if it was rebuilt; when it was not, or when the set of constructors that leave defaults out changes (the code
that makes their objects calls the other defaults), the answer is `full`. A constructor the running program never had
does not count as a change: only the new code makes objects with it
(`QuickReload.keys_the_running_code_makes_with`). Neither does one whose left-out defaults the running program already
has while the kept program lost it, as after a new compile server read the files without the lines typed before.
`tests/repl_line_describes_a_class_for_the_first_time`.

## A reload makes a default it reads again

A build that swaps code also leaves out a default only left-out defaults read
([optimizations.md](optimizations.md#a-default-only-left-out-defaults-read-is-never-made)): a helper's
`var no_program = Model.ProgramModel()`, read only by the `Context(no_program, no_resolver)` its constructor replaces,
is never made, and its slot holds null. Without it the naive compiler made a `ProgramModel` and a resolver for each
helper it made and compiled console_error in 67-72 s where hr9's took 34 s; with it, 35 s (mortaro/spite#854). Which attributes
anything reads is studied once over the whole program (`HighProgram.read_attributes`); a quick answer adds what its
rebuilt functions read and asks the rule again, so a reload costs what it rebuilds.

The manifest lists each attribute left out this way (`unread <Class.attribute>`). When a reload or a typed line reads
one of them, it is no longer left out: the reload lowers `<Class>._attribute_defaults$reload_fill` with that
attribute's default, as for [a new attribute](#a-reload-moves-objects-to-new-attributes), and `_reload_settle` makes
it in every live object of the class before the new code runs, so the code that now reads it finds what the plain
build would have made.

A quick answer lowers only the functions it built again, and `_attribute_defaults` is one of them only when the save
adds an attribute or changes a default. So it takes the kept `_attribute_defaults` of each class with an attribute it
reads again too (`QuickReload.lower_the_defaults_read_again`), or there would be nothing to write the fill from: a
save that only changed a body then ran on objects whose slots still held nothing, a fault for an object
(mortaro/spite#1181) and a silent 0 for a number.

## A reload keeps making what the running program makes

An attribute the running program makes and a save stops reading stays made: a reload leaves out only a default the
running program left out (`unread` in its manifest) or one of an attribute it does not have
(`ReloadHost.makes_the_default_of`). Its objects hold what the program wrote there, and the next save may read it
again. Before, a full answer listed it as `unread`, and reading it again filled it with its default in every live
object, so a counter began from 0 after its line was taken out and put back (D5325). A build with nothing running has
an empty host and leaves out everything the rule allows.

## The studies read only the rebuilt functions again

When a rebuilt function calls, reads, writes or makes other things, the server checks that the program's
whole-program answers stay. What each call may write is kept between answers: the server reads only the rebuilt
functions again into the kept study (`Assignments.read_again`: each one's calls and writes take the place of the
old ones, and every reach is worked out afresh when asked), instead of reading every body of the program. Which
functions wait is kept the same way (`Waits.keeps_its_answers_with`): a rebuilt function that no started work
reaches (through `start`, `Parallel` or a function value a started function calls), that takes no function as a
value, starts and hands on nothing new, writes no singleton's
attribute itself and waits exactly when it waited before cannot change which functions wait or which singletons are
locked, shared, atomic or steady, so the kept study takes its new calls and nothing else is studied. Any other
rebuilt function has the whole program studied again, as before.

Lowering a save asks two more questions about the whole program. Which singletons nothing writes after they are made is
answered from the writes the first save read: a later save adds those of its rebuilt functions, and a write that went
away stays counted, which only leaves an optimization out. Which stores close no cycle
([optimizations.md](optimizations.md#a-store-into-an-object-no-object-holds-closes-no-cycle)) is asked only when a
rebuilt function declares a new object, or stores into or calls an object that can sit in a cycle; otherwise the answer
could change none of the functions the save lowers. The compile server's log says how many functions these two read
("2 functions studied" after a changed text), counted once for each question.

Which classes show as text through a conversion ([values_and_types.md](../../documentation/values_and_types.md#values-in-text))
is asked again only when a class, an attribute or a function came since it was last asked, and the texts of a default
are settled again only in a class with a default that changed.

## A drop kept local is asked again after a save

A proof may rest on a class's `drop()` running only in the functions that make its objects
([proofs.md](proofs.md#a-drop-whose-objects-stay-where-they-are-made-runs-only-there)): `show()` keeps a proof
because the object `spare()` makes never leaves it. The kept study keeps what each function makes and lets go of, so
reading the rebuilt functions again asks it again (`LocalDrops.read_again`). When a save or a typed line lets such
an object leave, or makes the class's drop reach a function that makes it, the drop may run anywhere again and the
proofs that rested on it are taken back: the server builds the whole program again and says so, "... and the drop of
<Class> may now run outside the functions that make its objects, which a proof may rest on". A class that only
becomes local after a save stays program-wide until then.

## A function built the same is not lowered again

The server builds again every function of a changed file, but lowers only those whose built code changed: the
printed high representation with its constants, and the line of every statement, compared with what the server
kept (`QuickReload.changed_once_built`). The log's `lowered` line names them. An answer that changes a default or
adds an attribute lowers every function it built again, since what a function's code holds then rests on more than
its own text (the range a default gives an attribute nothing writes, the new layout). A save that changes one function of a
file therefore lowers that function alone; a function whose lines moved is lowered again, so its place table stays
right. A function the running program does not have is lowered whatever its text
(`QuickReload.runs_in_the_program`): the server kept the text of every function it built, also of those the
program's build left out because nothing called them (a session's `get_names` before a typed line reads `names`).

## A program started alone runs its build

A program started alone runs the code its build wrote, whatever an earlier run of the same executable swapped in, so
before anything else (`Spite.ReloadPoint.start_from_the_build`) it puts `<program>.build_host`, the manifest as built,
back as the running `<program>.reload_host`. Without that, the server it starts read the manifest the last run left
behind, took the code that run had swapped in for code this run has, and answered a typed line with a library that
called functions this run never loaded: the second start of a `--repl` executable crashed (mortaro/spite#907). A
program a run started needs nothing: the run put the kept manifest back before it started it
([A run starts from the kept build](#a-run-starts-from-the-kept-build)). `tests/repl_executable_starts_again`
starts one three times.

## A run starts from the kept build

A build that swaps code keeps, beside the manifest, `<program>.build_host` (the manifest as built) and
`<program>.build_key` (the compiler's source digest, which its `.functions` names as the cache's tree does, or the
digest of the executable for a compiler without it, and the build's flags; D4886). A `spite --hot-reload` or REPL
run first looks at them (`CommandLine.CompileServer.KeptBuild`): when the executable is there, the compiler and the
flags are the same, every program file the kept manifest lists has on disk the digest of the bytes the build read
from it, whoever changed it since (the session's files and anything else the build wrote into the program's own `.spite/` aside,
and not a program that itself lies below a folder of that name: `tests/a_program_below_a_build_folder_is_built_again`), and
no folder or `.spite` file was added or removed under the
folders the build mapped (`<program>.build_folders` lists them with a digest of what they held: a folder is a class,
so a new empty folder changes the build too), and, for a library given with `--standard-library-path` (which can
change while the compiler stays the same), every library file the build read still has its digest
(`<program>.build_library`), the run
puts the kept manifest back as the running one and starts the executable at once, without mapping or building
anything, and starts a new compile server beside it as after a build (D5239). That server reads, builds and proves
the program while it already runs, exactly as the server of any start does after the program's first call, and only
then listens. Until it listens, a function the kept build still leaves to its first call (its manifest lists it as
`waiting`) waits for it at that call, as in a first run, and so does a typed line, which says once
`spite: the compile server is still reading the program, so the line runs once it listens`; a save reloads once it
listens. So a second start costs the same whatever the first run left waiting, and nothing of the first run stays in
memory.

The new server builds the same program the kept executable was built from (the same files, compiler and flags, which
the run just checked; the run also forgets the last run's session and puts back the session's generated
`session.spite` and `typed_lines.spite` as the kept build wrote them, kept beside it as `<program>.build_session` and
`<program>.build_typed_lines`), and every build is deterministic, so what it writes for a waiting function is what the first
run's server would have written. A file saved between the run's check and the server's reading is a program the
kept executable was not built from: that server holds no build of what runs (`runs_the_files_on_disk`), answers a
save or a typed line in full, and answers a waiting function's first call with the file that changed, that its
code cannot be compiled for this run and that the program starts again, so the program never runs code of two different builds.

Any other run builds as before. `<program>.build_kept` says which it did, on every such run: `started the kept
build`, or `built again:` and why (there is no kept build, the kept build has no key or no manifest, the compiler
changed, the flags differ, the first program or library file that changed, or a folder or file added or removed; `tests/hot_reload_says_why_it_built_again`,
`tests/hot_reload_waiting_kept_build_starts_at_once`). The standard library is installed with the compiler, so a new
compiler is the only way it changes.

## A development build proves before the program starts

The build that starts a `--hot-reload`, `--repl` or `--repl-port` program runs every proof before the program
starts, as `--validate-unreached` and a release build do (`proofs.md#every-build-proves-before-the-program-starts`, D4671), so it
refuses what they refuse, with the same words, and a refused program does not start. The judging proofs once ran
after the start (D4439); on Slop they take about 0.14 s. A save is still checked after its swap
([The checks run after the swap](#the-checks-run-after-the-swap)).

## An unread attribute waits for the next start

The start judges every attribute as a release build does, so what one removes or refuses the other does too
(mortaro/spite#987, D4530). A save and a typed line leave that one proof, `every_attribute_is_read`, to the next start
(D5300): the code reading a new attribute is often in a file not saved yet, and removing the attribute between the two
saves would lose what was just written. A program started with `--repl` or `--repl-port` leaves it out at its start too
(D5301): its typed lines read any attribute, and show whole objects, where no compile sees it. `--validate-unreached` and a release
build still judge that program.

## A compile server ends with its program

Nothing stays in memory after the program ends (D5239): the server, its start loop and its watcher end with it,
however it ends, killed included (mortaro/spite#740, D3853). The run starts `<program>.compile_server_watch.ps1`
(PowerShell, hidden) beside the program, which waits for the program's process (5 seconds at most for it to appear
once the start is written, so a program killed before it was seen is not waited for) and, once it is gone, writes the
stop file, stops the start loop (the `cmd.exe` running `<program>.compile_server.cmd <id>`) and stops every process with
`--compile-server=<id>` on its command line. Both carry the run's own id: a watcher that is late, on a busy machine,
leaves the loop and the server of the next run alone. A run that ends by itself writes the stop file and tells the server
`stop` as well. The executable is written before the program's first line; the digests, the manifest and the kept
build come right after it, while the program runs, and the server writes `<program>.development_start_kept` once
they are on disk. A program that ends sooner (a short one ends in a second) has the watcher wait for that file, for
as long as the start's own compiler runs (until `development_start_ended`) and two minutes at most, so even a short
run leaves a kept build; the server only finishes writing, it answers nothing more. The server writes its port into
`<program>.development_start`, and a run that finds that start still writing (neither `development_start_kept` nor
`development_start_ended` yet, and the port still held) waits for it before it judges the kept build, at most as long
as the watcher does, so a run started right after a short one starts the kept build as a later run would. A writer
that is gone (its port free) is not waited for. The `build_kept` line says how long the run waited, when it did
(`started the kept build (after waiting 840 ms for the last start to write it)`). A run ended before the start was
written leaves only what it finished; the next run starts the kept build when it is whole on disk and builds again
otherwise (`tests/hot_reload_says_why_it_built_again` runs a program that ends at once;
`tests/hot_reload_kept_build_written_by_a_killed_server` kills the server while it writes).
`tests/hot_reload_server_ends_with_a_killed_run` kills the program and its run and counts what is left.

## The checks run after the swap

The server's quick answer swaps code in without proving it (decision 3 of mortaro/spite#727, D3850). Right after it
has sent the answer, the server runs every proof over the program it keeps, the rebuilt functions in place
(`SwapChecks.checked_after_the_swap`), and logs `checked after the swap in <ms> ms` with what it found. A refusal
(a check the proofs find, a local nothing reads, a lost write) is printed on the program's console at its next check
point (the server appends it to `<program>.compile_server_says`, which `Spite.HotReload` prints and removes, since the
server has a console of its own): `spite: the checks after the swap refuse the code now running`
and the compiler's own listing. The code stays swapped in; the next quick answer runs the checks again, and when they
pass the server prints `spite: the checks after the swap pass again`. The server hands the console its line before
it writes the log line, so whatever waits on the log finds the line already in `compile_server_says`, printed at the
program's next check point (mortaro/spite#901). The checks never hold the next answer: a
reload compile writes `<program>.compile_server_asks` before it connects, the server looks for it after each proof,
and when it is there it stops the checks (`checks after the swap stopped ... for a newer answer` in the log),
answers, and runs every check again after that answer, so the newer code is proven with the older. A reload that goes `full` compiles and proves the
whole program as before, so it refuses or clears the code itself. A refusal that makes the translation impossible
(parse, resolution, building) still refuses the swap at once: the server answers `full`.

A rebuilt function's literal conversions (`var _hint_color: Color = "#ebe4cd59"`) are proven before lowering
(`LiteralConversions.prove_the_new`, mortaro/spite#750, D3942): a site whose conversion and literal an earlier site
already holds takes that site's answer, since the kept program's bodies have been optimised and lowered since and the
evaluator would give up on them; a new pair is evaluated, and the log's `spent` line counts the new ones it could not
evaluate. So the checks after the swap accept what the plain build accepts.

## A development build runs no optimisation pass

A build that swaps code runs no low pass over any function, the standard library's included (D3746, D4433: a
development build is a plain translation and answers at once; only a release build takes the time to optimise). A
development build that does not swap (`--development --hot-reload=false`) runs none either: it holds every function,
since a program that asks for functions by name (`Seat.functions["spend"]`) may reach any, and optimising each of
them took a program with one `FunctionDeclaration` 560 s and 20 MB, where its release build took 7 s
(mortaro/spite#946). `LowPassList` registers the passes only when the build does not hold its functions.
D3751's cleaning of the library functions after the digests is gone with it: it cost about a tenth of a first build
(4 s of 37 on Slop's hot_reload_check) for library code that runs fast enough unoptimised while a program is being
written. The digest is of the lowered code, so a reload compares unoptimised code and leaves out every function the
program already runs.

## A development build keeps each value in its own frame slot

A build that swaps code, and a held development build, gives every value of a function its own frame slot and finds
no lives (`Allocation.OwnSlots`, which the plan chooses for a build that holds its functions, [architecture.md](architecture.md#a-call-shape-and-a-value-allocation-are-chosen-by-the-plan)), as a resumable function
always has: no register allocation, no live sets, no shared slots (D4439, mortaro/spite#810). The live sets were sets
of register and block pairs, and an unoptimised generated body of a big program (a slice of 69 pods) grew one past
268 million entries. Each instruction now reads its operands from the frame and writes its answer back, so
development code runs slower than before; a release build allocates registers as it did. The frame holds one slot per
value, so a very long function takes a big frame: the prologue still touches each page as it lowers the stack.

## Not built yet

What the issues list: a first build that is not the whole program (a run with changed files still builds everything
before the port opens; the kept build only covers a run with nothing changed), the compile server answering a typed
REPL line that keeps a `var` or adds a typed function (it is compiled in full), an edit that removes or retypes an attribute, changes a
signature or an enum, or removes a private function, taking the server's path (it goes `full`), an object default reaching the objects already made, a reload held while a
`Concurrent` waits inside a function it swaps, a REPL `var` of a `union`, a `type`
or a function, `load` of a file outside the program's folders, the scratchpad REPL of a folder with no program, the
studies kept for a rebuilt function that takes a function as a value (it studies which functions wait again,
about 2.4 s on a large user interface program), and the lowering of an answer (about 0.9 s on a large user interface program, mostly the routines the lowering
writes for the whole program).
