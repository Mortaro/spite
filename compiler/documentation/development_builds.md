# Development builds

How a `--hot-reload`, `--repl` or `--validate-unreached` build starts from a shared cache and loads lazily, and why its answers
are the release build's answers (mortaro/spite#860, D4530). This is a design; what is built so far is step 2a, the
build plan (`compiler/build_plan/`, mortaro/spite#862: the plan chooses the proof and pass lists, and no pass or proof
tests the mode), step 3, the store, the file entry and the desugared entry with its recorded answers
(`compiler/cache/`, its `contract.md`), and step 4's first form
(mortaro/spite#866: machine code on a function's first call, `compiler/development/`). The rows it asks for are
D4531-D4539 in mortaros_spite/DECISIONS.md, step 3's are D4550-D4555 and D4740-D4743, and step 4's D4570-D4579.

His rule, the one every part below is checked against: "we can have different performances in them, but absolutely
cant have different results".

Words used below:

- **stage**: one folder of `compiler/` that `compiler.spite` runs in its turn (reading, name resolution, building, ...).
- **entry**: one thing the cache keeps: the output of one stage for one unit (a file, a class, a function).
- **key**: the digest that names an entry. Two builds that would compute the same output compute the same key.
- **interface** of a class: what other classes can see of it once names are resolved: its attributes and their
  types, its function signatures, its enums, unions and types, whether it is a singleton, its generic parameters.
  Not its bodies.
- **summary** of a function: the small facts a whole-program question needs from it: what it calls, writes, reads,
  makes, waits on, hands to a `type`, and which reflection it asks for.
- **plan**: the list of stages a build runs, chosen once from the command line.
- **stub**: a function's slot pointing at "compile me" code until the function is first called.

## 1. What each stage produces today, and what it reads

The driver is `compiler/compiler.spite` (`Compiler()` 139-200, `optimized()` 211-256, `lowered_from()` 259-265).

| stage | output | unit it works on | what it reads besides its declared input |
|---|---|---|---|
| command_line | settings, program folder, reload host | process | `.env`, `../spite/build.spite`, environment, the reload manifest |
| mapping | `FolderMap` | whole tree | directory listings, `.git`, `.final-classes` marker |
| reading (abstract_syntax_tree, inside symbols) | tokens and tree of one file, desugared markup | one file | other classes' trees (fixes, validators, desugaring ask questions about them) |
| symbols | `SymbolTable`: every class read, reopenings merged, live watches added | class, read on demand | env and `.env` for `if build.X`, other files on disk |
| name_resolution | `ProgramModel`, `Resolver`, minted generic instances, singleton circles | whole program, worklist | reads more files late (`instances.spite:259-287`) |
| high_intermediary_representation (builder) | `HighProgram`: every reached function built and checked, every program function checked | function, reachability worklist | global counters, the symbol table, the model (it adds classes to both) |
| proofs | facts on the high program; refusals | whole program | whole-program tables |
| fixes | rewritten files, compile restarted | whole program | the file system |
| high_optimization_passes | optimised high program | whole program | whole-program tables |
| low_intermediary_representation | `LoweredProgram` | function, with shared data labels and texts | `symbols.preloads` (`lowering.spite:54-62`) |
| low_optimization_passes | optimised lowered program | cross-function | - |
| generators | machine code, PE/ELF bytes | whole program, one encoder, fixups at the end | - |
| outputs | executable, `.functions`, crash map, reload host | whole program | - |
| compile_server | a kept program; quick answers for saves and typed lines | whole program in memory | file digests, the running manifest |

Only one stage is close to a pure function of one file: lexing and parsing one text. Everything after it works on
the whole program, numbers things in visit order, and asks other classes questions. So a cache cannot simply be
bolted on. The stages must first be made pure at their boundaries (section 9).

### Where the time goes today

| program | measured | where |
|---|---|---|
| a game of 7,896 files | reading and resolution 206-304 s, then building never ends: 304k functions built, 730k waiting, 15 GB, stopped by the memory guard | hb1 STATUS, #857 |
| same, `--validate-unreached` | 45 min and not done, 18.5 GB, one core; 81% in `PlacedLookups.reached_while_making` | hrt STATUS, #853 |
| Slop hot_reload_check | `--validate-unreached` 12 s, hot-reload build 37 s, plain build 47 s; writing the executable 8 s, digests 3 s, freeing at exit 4 s | hr10 STATUS |
| Slop slop_check | 29,131 functions in a plain build, 35,686 in a swap build | hb1 STATUS |
| a large user interface program | kept start 2.3 s; a fresh build 106 s; typed lines 6-8 s; a rested server's first line 110 s | hrt STATUS, #855 |
| the compiler, `--hot-reload` | 136-149 s | hrt, hb1 |

From these, rough per-function costs (one thread):
- front end (read, resolve, build, check): Slop's `--validate-unreached` is 12 s for about 29k functions, about **0.4 ms** a function;
- back end (lower, emit): 37 s minus the check, the write, the digests and the freeing, about 10 s for 35.7k
  functions, about **0.3 ms** a function;
- the 1M+ functions of #857 come from per-class and per-tag specialisations: Slop's `Binding_of_<class>` per
  component class (by design, release makes them too), about 6 walk functions per attribute, and in swap builds a
  `_live_` handle per markup tag (111,815 tags in one large game's map code). hb1's fix leaves compiler-made `_live_`
  attributes out of walks in every build, which removes most of the walk copies.

Start cost follows program size because every start redoes all of this for every file, every time.

### What a start costs (mortaro/spite#1135)

Measured on 2026-12-22 with the installed compiler, `spite --repl` in the program's folder, each with its own cache;
seconds to the program's first line, and to the answer of a typed `1 + 1`, with the compile server resting after
the last run (D4438, before D5239) and without one:

| start | hello: first line | typed | Slop shared_cache_check: first line | typed | peak memory (Slop) |
|---|---|---|---|---|---|
| cold, empty cache | 4.0 | 0.1 | 85 | 7.0 | 4.1 GB |
| same build again, server resting | 0.3 | 2.9 | 3.4 | 139 | 0.4 GB |
| same build again, no server | 2.9 | 0.1 | 80 | 6.5 | 4.2 GB |
| one file changed, no server | 3.7 | 0.1 | 80 | 6.8 | 4.2 GB |
| a new folder on a warm cache | 3.7 | 0.1 | 77 | 6.4 | 4.2 GB |

The typed line after a resting server was taken went `full` every time, and a changed file beside a resting server
held two servers (6 GB, a typed line of 94 s): D5239 ended resting. Where Slop's start goes: built and proved 45 s
cold, 37-39 s on a warm cache (the cache holds only the front end's file entries); lowered 20 s; linked 0.8 s;
written 15-16 s (24,303 functions, 3,263 left to their first call, a 315 MB executable); then, while the program
runs, the digests 5.4 s and the manifest up to 1.1 s, which the first typed line waits for. The spec runner as its
README runs it (`--build`, then `runner.exe`) builds 5-7 s on every start, since `--build` keeps nothing.

## 2. The cache

### Units

| unit | stage outputs kept | why this unit |
|---|---|---|
| file | tokens and tree, desugared, before any cross-file question | parsing is per file and the biggest pure piece |
| class | interface (resolved declarations), the file checks that ask other classes | an edit inside a body leaves the interface alone, so dependents stay valid |
| function | typed body (high IR) with its recorded sites, its summary, its check result; later its machine code | the builder, the checks and the back end all work per function |
| package (a library, Slop, a game) | nothing of its own: it is the set of its files' entries | sharing falls out of content keys: the same Slop file has the same key in every game |

A package is not a unit with its own key on purpose. A package key would change when any file in it changes, and a
game that patches one Slop file would lose all of Slop. With per-file and per-class keys it loses one file.

### Keys

Every key is a digest of:

1. the **compiler digest**: the digest of the compiler's source, which its `.functions` names, so a Windows and a
   Linux compiler of one source share it (the digest of `spite.exe` for a compiler without it);
2. the **stage name** and the version of its output format;
3. the **settings the stage declares it reads** (each stage's contract lists them; a stage that reads a setting it
   did not declare is a bug the step-1 check finds). Most stages read none. `if build.X` loads and folded `Build`
   reads name theirs;
4. the **content digests** of its inputs: the file's bytes and its place (root and path inside the root, which
   decides its namespace);
5. the **answers it was given**: every question a stage asks about another unit (is `Hero` a singleton? what does
   `Hero.grow` take? does `World.tick` wait?) is recorded with the digest of the answer.

Point 5 is how an entry can depend on other units without listing them in advance. An entry is found in two steps:

- The **early key** is points 1-4. It names a small record: the list of questions this entry asked and the answers
  it got.
- The build asks the same questions now. If every answer has the same digest, the entry is used. If one differs,
  the stage runs again and writes a new entry.

So an edit inside a body changes that file's entry and that class's bodies. It changes no interface, so no other
class asks a question whose answer changed, and nothing else is rebuilt. An edit to a public signature changes the
interface digest, and only entries that asked about that class are rebuilt.

A file the build rewrites (the formatter, a fix with one answer) goes on with the tree the formatter's safety check
read back from the text it wrote, under the same settings the first reading had (`AbstractSyntaxTree.again`), so its
entry is kept under the key the next build asks with and the next build hits it (mortaro/spite#889); the text is
parsed once after the rewrite, not again after saving (mortaro/spite#967).

### What invalidates what

| change | rebuilt | kept |
|---|---|---|
| new compiler | everything (a new tree in the cache, see below) | the old tree, for the old compiler |
| a function body | that file's tree; that function's typed body, summary and code; whole-program answers that read its summary, only if the summary changed | every other entry |
| a private attribute or function added | that class's interface (the private part); functions of that class | other classes |
| a public signature, attribute type, enum, singleton-ness | the class's interface; every entry that asked about it | entries that never asked |
| a file added or removed | the folder map; `Class.instances` and anything that asked for it | everything else |
| a `Build` setting | entries that declared they read that setting | the rest |
| a whole-program answer changes (a function now waits) | entries that recorded that answer | the rest |

### Where it lives

In the folder `--cache-path` names, one tree per compiler digest (D5009, mortaro/spite#897): the program's own
`.spite/cache/` by default, or a folder several programs name, which they then share. The flag, `CACHE_PATH` in the
environment or the program's `.env` set it, like any other setting. The sweep removes only a compiler's tree (a folder
holding `last_used`), so a folder named for the cache that holds other things keeps them.

Inside a compiler's tree:

    objects/ab/abcdef0123...        one file per entry, named by its key; never changed once written
    records/cd/cdef4567...          one file per early key: the questions asked and their answers
    temporary/<session>-<n>         files being written (a random name per session)
    last_used                       touched once per session; the sweep reads it

The program's own folder keeps only small session state in `.spite/`: a list of `digest, length, fast hash, path`, and
the last session's start profile (section 3). A file's digest comes from the bytes just read, on every read: when
their length and a 64-bit hash over every byte match the kept ones, the kept SHA-256 is taken (about 13 ms for the
compiler's 11 MB of source in a release build), else it is made anew. A size and a modified time never stand for the
bytes, since a copy, a restored backup, `git checkout` or an unpacked archive gives other bytes the same size and
time; a kept list that does not read whole is dropped
(`tests/a_file_swapped_with_the_same_size_and_time_is_read_again`).

### Many sessions at once

Many compilers, compile servers and test runners write the cache at the same time. The layout needs no lock:

- **Entries never change.** A key names one content. Two sessions that compute the same key write the same bytes.
- **Write, then rename.** A writer writes into `temporary/`, then renames the file to its key with "fail if it
  exists" (`MoveFileExW` without `MOVEFILE_REPLACE_EXISTING`; `link` then `unlink` on Linux). If the rename fails
  because the name exists, someone else wrote the same entry first; the writer deletes its copy. A reader therefore
  never sees half a file.
- **Every entry ends with its own length and digest.** A reader that finds a short or wrong file (a crash, a full
  disk) treats it as missing and builds the entry again. A cache can never make a build wrong; at worst it is not
  used.
- **Two sessions building the same entry** both build it. That wastes some time once and needs no coordination.
- **The sweep** deletes trees of compilers not used for 30 days, and, inside the current tree, the oldest entries
  once the tree passes a size cap. It renames an entry away before deleting it. A session that loses an entry to the
  sweep builds it again.

The distributed cache later is the same `objects/` and `records/` for a compiler digest, downloaded. A downloaded
entry is checked like a local one (length and digest). Trusting someone else's entries needs signing; that is out of
scope for now.

## 3. What a start does before the entry runs, and what waits for first use

### Before the entry runs

1. Map the folders. Find each file's digest from the bytes read (a fast hash over every byte first, the SHA-256 only for what changed).
2. For each reached file: take its tree from the cache, or read it.
3. Resolve names: take each class's interface from the cache, or resolve it.
4. Build and check the typed body of **every function the release build would build** (every program function, and
   every copy the reached code makes), from the cache where the recorded answers still hold.
5. Work out the whole-program answers the translation reads, from the summaries (section 4).
6. Write a small executable: the runtime, the entry, the start profile's functions, and a slot with a stub for every
   other function. Start it.

Steps 2-4 build nothing that the cache already holds. On a warm cache a start is: map, hash what changed, check
records, compute whole-program answers from summaries, link a small executable.

Step 4 is eager on purpose. It is what makes compile errors, and every answer that reads bodies, the release
build's answers, before the program runs (section 4). Open question 1 asks whether he wants it lazy as well.

### How a start runs today (step 4)

A `--hot-reload` (or `--repl`) run on Windows that is not `--build` starts through its compile server
(`BuildPlan.starts_through_the_server`). The run writes `compile_server.cmd`, whose first line runs the compiler
with `--writes-the-start`, its error stream into `<name>.development_start_said`, and waits:

1. The server builds the program and proves it as the run would have, lowers every function, and works out what is
   written whole (below). A server that wrote a fix ends there instead (it writes `<name>.development_start_fixed`
   and the batch file writes `<name>.development_start_ended`): the run prints the fixes the server told and builds
   the program itself, which reads the fixed files again before it builds, as a `--validate-unreached` or a `--build` does after
   a fix (D1833, mortaro/spite#1153). So what runs is what is on disk: a build that went on with the tree from
   before its fix ran code nobody could read, and a fix that wrote refused code passed plain starts while `--validate-unreached`
   refused it. A fix that never settles ends after the same restarts as any compile's
   (`tests/a_start_runs_the_fixed_file`).
2. It writes the executable with every other function's body left to its first call and the functions and crash
   maps, and what the run's settings ask a compile to write, as a `--build` writes it (`--high-ir`, `--low-ir`,
   `--optimization-report`, `--final-classes` with `--desugar`). The run hands the start every setting it was given
   by one walk over `Environment`'s settings, leaving out only the few the start is told otherwise (`--build`,
   `--executable-path`, `--reload-at`, `--compile-server`, `--writes-the-start`), so a setting added later reaches
   it too; the reloads after it leave the outputs out. It writes the port file (it already listens) and writes
   `<name>.development_start` holding its port, so the program starts at once (D4662;
   `tests/a_run_writes_what_its_flags_ask`).
3. The run prints what the server said and runs the executable attached, as before. Meanwhile the server digests
   every lowered function, on every thread (each digest is the function's own), and writes `<name>.reload_host`
   and the kept build, with each source's digest taken from the bytes the build read (`SymbolTable.read_digests`),
   so a save made while it builds or digests is a change like any other; then it answers what was asked
   meanwhile, in order, and goes on answering saves, typed lines and first calls. A first call asked before then
   waits for the server, as it waits for any answer. When the program ends, the server ends with it and writes
   nothing (D5239, [hot_reload.md](hot_reload.md#a-compile-server-ends-with-its-program)); the next run of the same
   build starts the started executable again at once, with a new server beside it
   ([hot_reload.md](hot_reload.md#a-run-starts-from-the-kept-build)).

When the server ends without writing `<name>.development_start` (a compile error), the batch
writes `<name>.development_start_ended`, the watcher started for the program ends at once, and the run builds and
runs the program itself exactly as before, so errors are told the same way. `--build`, `--validate-unreached`, Linux and
`--release` builds never start this way. Since mortaro/spite#729 (D4690, D4700) this is what a plain `spite` run on
Windows is: a build without `--release` is the development build, with the REPL on a free port.

### What is written whole at the start

`Development.Link` (`compiler/development/link.spite`) writes these whole, with everything they call, along the
calls, function addresses and thread starts the lowering found:

- the compiler's own functions (names starting with `_`, which the routines call and which run while the program
  ends), the fault reports (`Spite.Fault.`), the reloader (`Spite.ReloadPoint`, `Spite.HotReload`) and its check
  point, the first-call answer, the deferred and freeing functions and what runs
  before the entry;
- everything `_start` reaches (D4661): the program's own run. On a big program, leaving what the entry reaches to
  its first calls cost more than writing it, since every first call is a round trip that writes and reads the whole
  manifest: Slop's slop_check made 2,659 of them before its first line (mortaro/spite#881). What waits is what
  nothing in the program calls, takes the address of or starts a thread on: an inspectable build's other
  functions (D1385), which a typed line or reflection may still call;
- the last session's start profile (`<program>/.spite/start_profile`: the functions first-called in the first
  10 seconds).

Every other built function is listed in `compiled_on_first_call`: it gets its `jmp [slot]`, then a call of the
first-call stub, and its slot starts at its own body. It has no `lowered` line in the reload host, so a save or a
first call writes it.

### One first call at a time

The stub (`Generators.X64.FirstCalls`, one routine in the routines area) keeps every register, takes
`first_call.lock` for its thread, and calls the generated `ReloadPoint.first_call` with the function's start. That
asks the compile server (`first <room> <start> id=<id>`), which writes the function and what it calls, along the
calls, up to 2000 functions, as one reload library (`CommandLine.CompileServer.FirstCalls`); the program swaps it in
and keeps its manifest. Another thread waits on the lock and then finds the function already written (the server
answers `compiled`); the same thread asking again while it holds the lock stops the program. The stub checks the
slot was written, gives the lock back, puts every register back and jumps to the function's new body.

A program run on its own, not by `spite --hot-reload`, finds no compile server at its first call. It stops at once
and says it runs only beside its compile server, instead of waiting for one.

### A second process takes the code the first one took

A program can start itself again: the test runner runs each test in a new process of the same executable. That
process starts with every slot on its stub, while the server's manifest already counts the code the first process
took as written. Every library lands at a fixed place in the reload room, so the server keeps each library it wrote
by the room address it was asked for. A question from an address that already holds a library is answered `behind`
with that library. The process swaps it in without keeping its manifest, since the manifest on disk is already
newer, and asks again from its next address. In the end, it has taken every library the first process took, in
the same order. Then it asks like any other process.

### A library put back after a crash goes to no other process

A save whose new code crashes right after its swap is put back by the program ([hot_reload.md](hot_reload.md#a-crash-in-a-line-or-a-swap-leaves-the-program-running)):
the slots get their running addresses again and `<program>.reload_before` becomes the running manifest
again. The library still sits at its room address, and a second process would take it `behind` and run the code
that crashed (mortaro/spite#885). So the server keeps, for each library it hands out, the digest of the running
manifest it was swapped in over (`CommandLine.CompileServer.PutBacks`). Before each question it looks at the last
one: when `<program>.reload_before` is gone and the running manifest is again the one that library was swapped in
over, it was put back. The server then writes the library again with no slot in it (`<library>_put_back`: the same
code at the same address, its imports, no slot pair) and answers `behind` with that one, so a second process moves
its next address past it exactly as the first process did and runs the code the first process runs. The compile
server log says `the library at <address> was put back after a crash`.

### A reload writes a waiting function it builds again

A full reload compiles the whole program and compares lowered code, then machine code, to choose what it writes. A
waiting function has only its stub's machine code, and its lowered code differs whenever a data label moved, so the
full reload cannot tell an edited waiting function from an unchanged one: it leaves every waiting function waiting.
A full answer ends the server and a fresh one builds what the program now runs, so a later first call takes the code
of that moment. The fresh server lowers and digests the program as a start does and answers first calls from that
lowering.

The compile server's quick reload lowers only what it built again because its text changed, what a changed default
or layout reaches, and what calls through a `type` that holds a new class. Each of those is written, waiting or
not, so an edited waiting function is named in `rebuilt` as it is in a build where nothing waits, and a dispatch
over a grown `type` is compiled again before anything calls it. A waiting function the reload did not build again
keeps its stub.

### Reflection and dispatch behind a stub

A reflection fill (`<kind>._fill_<described>`) and a function that calls through a `type` are built functions like
the rest: the start writes them whole when the program reaches them and leaves them to their first call otherwise.
Their code is the code any build writes from the same sources, so they answer what a build where nothing waits
answers. A class that appears by a later save is a new file, so the reload is a full one and the fresh server holds
it; a save that hands an existing class to a `type` lowers every function calling through it again (`GrownTypes`)
and writes it, as above. `Class.instances` is a list the reading function builds inline, so it follows the same
rule. A typed line or a save whose new code asks reflection of something the running program never described is
answered `full` (`QuickReload.reflection_grew`), not by a crash of the server.

### The kept build is the started executable

While the server has answered only first calls, it holds the start's lowering, and writes a first call's functions
from it instead of lowering them again. A save or a typed line forgets the start's lowering (a reload answered
`unchanged` keeps it); then a first call lowers its functions again as a save does. Nothing is written when the
program ends (D5239): the kept build is the executable the start wrote, with the functions it left to their first
calls, and the next run of the same build starts it at once beside a new server, which answers those first calls
once it has read the program ([hot_reload.md](hot_reload.md#a-run-starts-from-the-kept-build)).

### What waits for the first call

- **Machine code.** Every function starts with `jmp [slot]` already (hot_reload.md, "The parts"). At start a slot
  holds the address of a shared stub. The stub asks the compile server for the function, the server takes its code
  from the cache or lowers and emits it, the program copies the code into its reload room and writes the slot. This
  is the same path a reload's swap uses today; only the reason is new.
- **Threads.** The first thread to call a stub asks; other threads that call the same function wait on the same
  request. A function's slot is written once, under the same stop a swap already makes.
- **Prefetch.** When the server answers for `F`, it also compiles, in parallel on all threads, what `F` calls,
  following the call graph from the summaries, up to a budget. It also compiles the last session's start profile
  (the functions that ran in the first seconds) before the entry runs. The profile only orders work. It never
  changes an answer.
- **Reflection fills.** A class object is already filled only when its slot is first read (proofs.md, "A class
  object is filled only where it is read"). A fill is a function like any other, so it is compiled on first use.
- **Dispatchers.** A dispatch over a `type` is a function. It is compiled with the set of classes the summaries say
  reach the `type`, and compiled again when that set grows (as D4254 already does for a reload).

The program never waits for code that the whole-program answers do not allow. A stub only delays when machine code
is made, never what it does.

## 4. Whole-program answers stay identical

Two ways to keep an answer exact:
- **from summaries**: the answer is computed by the same code in both builds, from per-file or per-function
  summaries that are complete before anything reads the answer;
- **settled first**: the answer is computed before the first function that reads it is lowered, and the lowered
  code records the answer it read, so a later change rebuilds that code.

There is no third way. No answer is ever guessed, and no answer is "whatever is loaded so far".

| answer | how | hard part and how it is handled |
|---|---|---|
| `Spite.Class.instances` (the program's classes) | from summaries: every program file's declared classes plus the copies it writes (`making.spite:92-113`, `copies_written.spite:61-72`), sorted by shown name as today | it needs every program file, reached or not. A start lists and digests every file (step 1 of section 3), and a file's class list is in its cheap file entry, so no file is parsed again when unchanged |
| `.functions`, `.attributes`, walks over them | from the class's interface entry, in declared order | a walk over a constant list is unrolled into calls of per-class copies (proofs.md, "A walk over known classes"). The copies are built and checked before start (step 4), so a walk's answers and errors are the release build's. hb1's fix must land first: today a swap build lists compiler-made `_live_` attributes and a release build does not, which is already a result that differs |
| tree-shaken reflection (D57) | from summaries: which reflection features any reached function asks for | release emits fills only for what is read; a development build compiles a fill on first read. Both answer the whole list on the first read, so a program sees the same thing. D57's "asks at compile time and gets it whole" holds: what is asked is known from the summaries before start |
| singletons and their circles | from summaries: each class's defaults and constructor calls, through the call graph (`model/binding_circles.spite:10`, `model/call_cycles.spite`) | a circle is a refusal, so it is settled before start. The making order at run time is the code's own, the same in both builds |
| cross-call facts: what a call may write (`Assignments`), which functions wait (`Waits`), locked or shared singletons | from summaries, as a fixpoint over the call graph; recomputed incrementally when a summary changes | a changed answer (a function now waits) is recorded in every entry that read it, so those entries are rebuilt, and running code is swapped through the slots, as `QuickReload.keeps_the_program_facts` already decides today |
| proofs that judge (`rules_after_building`, `switch_cover`, `every_attribute_is_read`, ...) | from summaries, incrementally | they refuse; they never change code. Every build runs them before start (D4671; on Slop they take about 0.14 s), so a development build refuses what a release build refuses, with the same words; only `every_attribute_is_read` waits when typed lines may read later (D5301) |
| proofs that record facts the translation reads (presence, ranges, literal dictionaries) | settled first: before the function is lowered | ranges of attributes nothing writes (`numbers_nothing_writes`) read every body. The answer is recorded in each lowered entry that read it |
| monomorphisation (generic instances, typed copies, walk copies) | from summaries: the set of instances minted is what the typed bodies ask for; instance keys are already content based (`instances.spite:526`) | the set depends on reachability, so all reached bodies must be built (step 4) |
| a `type`'s classes, `==` through a `type` | from summaries: which classes each function hands to which `type` | a dispatcher is recompiled when the set grows |
| conditions decided while compiling, `Build` reads | the typed body folds the same conditions in both builds; a development build reads `Build` fields live today (`build_setting_reads.spite:19`) and answers the same value | in the plan design (section 9) the choice is a `BuildSettings` implementation, folded or live, chosen by the plan, never tested in the builder |
| crash reports, `.fingerprint` | from the function's own entry: sites are per function; a fingerprint comes from the full name (D4442) | today crash sites are one global list in build order (`crashes.spite:121`); step 5 makes them per function and merges them in a fixed order |

The cases that are genuinely hard:

1. **Compile errors inside copies.** A mistake that only one specialisation makes is told when that copy is built
   (architecture.md, "A call copies a function taking a union or a type"). Building copies lazily would let a
   development program run code a release build refuses. So copies are built before start, and their cost is paid
   once per content through the cache. On a cold cache of a never-seen big program this is the slow part (section
   6). Open question 1.
2. **Answers that read every body** (waits, writes, ranges). They need every summary. A summary is small and
   cached, so the cost is the fixpoint, not the bodies. #853 (a proof growing faster than the program) must be
   linear first.
3. **Order-dependent numbering** (temporaries, literal names, class ids, data labels, crash sites). These do not
   change what a program does, but they change bytes, so they block both caching and the identity check. Step 5
   makes each function number its own and moves global numbers to the link (section 9).
4. **Late reads** (`instances.spite:259-287`, `scalars.spite:57-63`). A stage that reads a file in the middle of its
   work goes through the reading stage instead, so the read is an entry like any other.

## 5. Hot reload and typed lines are cache updates

- **A save** changes a file's digest. The build takes the new tree, compares the class's interface digest, rebuilds
  the functions of that file, and checks the recorded answers of everything that asked about it. Functions whose
  machine code changed are swapped through their slots, as today. A function never called is not compiled at all;
  its stub is left pointing at the new typed body.
- **A typed line** is a file (`typed_lines.spite`, as today) with one new function. It is read, checked against the
  cached interfaces, its summary joins the whole-program answers, and its code is compiled. Nothing else is touched.
- **A restart** after an edit is a start on a warm cache where one file changed. `kept_build.spite`
  (`build_host`, `build_key`) is replaced by the cache: there is nothing to keep beside it.
- **The compile server** stops holding a whole program in memory. It holds summaries and the session's index
  (function key to entry). It loads bodies from the cache when it needs them. So a rested server and a fresh one
  answer the same, and #855 (a rested server forgot the typed functions) cannot happen.
- The quick path's checks (`ClassSkeletons.skeleton_of`, `QuickReload.keeps_the_program_facts`, `changed_once_built`) become the
  cache's own comparisons: interface digests, recorded answers, typed-body digests. The quick and full paths can
  no longer disagree (#827: a reordered enum changes the interface digest, so it is never quick).

## 6. Targets

Each target has a script that measures it, so a step can show its number. Times are wall time on Mortaro's
32-thread machine with nothing else building; memory is the peak private bytes of the compiler or server.

| case | today | target | measured by |
|---|---|---|---|
| a new small program on a warm Slop cache: entry running | 37 s (Slop hot_reload_check) | under 3 s, under 1 GB | `scripts/development_start_timing.sh` on a fresh copy of a small Slop program, time to the program's first output line |
| a big program's first start, cold (Slop `checks/slop_check`, 50k functions, a copy the compiler fixes) | 102 s to the first line (fixed_nt1); 424 s and no line (fixed_nt2, #881); 77 s (train nr1) | not slower than the installed compiler, the same lines (D4664) | `scripts/development_start_against.sh <installed compiler> <Slop working tree> checks/slop_check` |
| the 7,000-file game, first start, warm engine and library cache | never finishes (15 GB guard) | under 60 s, under 6 GB | the same script on a copy of the game, with `--hot-reload` |
| the same game, second start, nothing changed | (kept build) | under 5 s, under 3 GB | the same, run twice |
| restart after a one-file edit (one body) | a full build | under 5 s on the game, under 2 s on the large user interface | the script with `edit <file> <old> <new>` (one body changed between runs) |
| a typed line | 6-8 s; 110 s after a rest (#855) | under 0.5 s | the script with `line <text>`: `1 + 1` and a call of a program function |
| `--validate-unreached`, unchanged program | 12 s on Slop; 45+ min on the game (#853) | under 2 s on the game | the script with `-- --validate-unreached` (two runs) |
| `--validate-unreached` after a one-file edit | as above | under 3 s on the game | the script with `edit ...` and `-- --validate-unreached` |
| errors after a typed line with a mistake | (full compile) | under 0.3 s | the script with a wrong `line` |
| a release build | unchanged | unchanged bytes; time lower by the front end's share when the cache is warm | the identity check (section 9) |

The game's cold first start is the one target the cache alone cannot meet: about 300k reached functions at 0.4 ms
is 120 s on one thread. It needs the front end on many threads (#788). Until #788 lands, a cold game start is
measured and reported, not held to 60 s.

## 7. Is a cache faster than an interpreter?

An interpreter for Spite still needs the front end. Types decide what a call does (dispatch, narrowing,
conversions, copies per type), and the whole-program answers need every body's summary. So an interpreter saves only
the back end: about 0.3 ms a function, once per content, ever, because the cache keeps it.

| case | cache and lazy compile | interpreter sharing the front end |
|---|---|---|
| cold start of a never-seen program | front end, plus back end of the functions that run in the first moments, on 32 threads: Slop's 35.7k functions are about 10 s on one thread, about 0.4 s on 32 | front end only; saves those 0.4 s |
| warm start | load code from the cache: copying bytes and fixing references, estimated under 50 ms for 35k functions (step 4 measures it) | the same start; nothing to load |
| restart after a one-file edit | back end of that file's changed functions: milliseconds | milliseconds |
| running speed | unoptimised machine code with each value in its frame slot (D4439) | a tree or bytecode interpreter is usually 10 to 50 times slower than that (an estimate from other languages, not measured here) |

So the interpreter wins only the first call of code never compiled before, by about 0.3 ms per function, which
on 32 threads is under a second for a whole Slop program, and loses at run time for good. A game that runs a frame
at 60 frames per second cannot run interpreted.

A tier (interpret first, compile in the background) makes sense only if the measurement shows it. The trigger:
after step 4 and #788, if a start of a never-seen program still waits more than 1 s on first-call compiles once
prefetch and all threads are in use, propose the tier. Until then, no interpreter (D4539).

## 8. Can a release build reuse the cache?

Yes, for the stages that are the same in both plans:

- **reading** (tokens and trees),
- **interfaces** (resolved declarations),
- **file checks** and the **typed bodies** whose building asked no question a release build answers differently.

It cannot reuse anything after the whole-program optimisation starts. Specialisation by use, inlining, layout
packing, the proofs that rewrite code and tree shaking all read the whole program, and their output for one function
depends on every other. A later step can keep a release function's optimised code keyed by the function's typed
body plus every whole-program fact the passes read for it (the same recorded-answers rule). That is step 9.

The rule: **a release build with the cache is byte-identical to one without it.** This is checked mechanically on
every step: build the compiler and the suite's programs once with an empty cache and once with a warm one, and
compare the executables byte for byte.

## 9. Why the architecture stays clean

Mortaro: "we do not want to litter codebase with "if hotreload" everywhere, might just separate paths at some
point". This section shows that the design removes mode tests rather than adding them (D4531).

### The rule

1. **The build mode chooses a plan once, at the top.** `compiler.spite` asks `BuildPlan` for the plan and runs its
   stages. Nothing below the plan knows which plan it is in.
2. **Stages never test the mode.** Where development and release need different behaviour, they are different
   stages, or different implementations of one contract, each in its own folder. The plan chooses.
3. **Each stage is a pure function from its declared inputs to its output.** Settings it needs are inputs, listed
   in its contract.
4. **The cache sits only at stage boundaries,** keyed by those inputs. A stage does not know whether its output came
   from the cache.

### Before and after

Today:

    command_line ─ settings, Inspection.holds/swaps/... ───────────────┐ (read in 228 places below)
    mapping → symbols(reading) → name_resolution → builder → proofs → fixes
            → high passes → lowering → low passes → generators → outputs
    compile_server: a second copy of the pipeline (kept_program, quick_reload)

After:

    command_line → build_plan ── chooses one of: release, check, development, reload, typed line
                       │
                       ▼
    mapping → reading ─┬─ cache ─┬→ interfaces ─ cache ─→ typed bodies + summaries ─ cache ─→ whole-program answers
                                                                                                 │
      release plan:    proofs → high passes → lowering → low passes → generators(direct) → outputs(executable)
      check plan:      judges (incremental, from summaries) → outputs(report)
      development plan: judges after start → development/link (runtime + stubs) → outputs(executable)
                        → compile server: development/stubs answer first calls (lowering → generators(slotted) → cache)
      reload/typed line plan: the development plan on a warm cache, outputs(reload library)

New folders, each a stage or an implementation with its own `contract.md`:

| folder | holds | replaces or shrinks |
|---|---|---|
| `compiler/build_plan/` | the plans, the settings each stage receives, the one place the mode is decided | `command_line/inspection.spite` (26 lines, 5 predicates) and the 30 dispatch tests outside stages |
| `compiler/cache/` | the store (section 2), keys, records of asked questions, the sweep | `compile_server/kept_build.spite` (147 lines) |
| `compiler/development/` | development-only stages: the link with stubs, the first-call answers, session wiring (`add_the_session`, `serve`), live reload hooks for markup, the reloader setup | `builder.spite` 245-330, `building/reload/`, the reload parts of `lowering.spite`, most of `quick_reload.spite` (1,755 lines) |
| `generators/x64/slotted/`, `generators/x64/direct/` | two implementations of "how a call and a function start are written" | the 22 `hot_reload` tests in the emitters, fixups and executable writers |
| `generators/x64/allocation/frame_slots/`, `.../registers/` | two implementations of value allocation (D4439) | `allocation.spite:22-35`, `splits.spite` 19/261/425 |
| `high_intermediary_representation/layout/packed/`, `.../movable/` | two implementations of class layout | `layout.spite` 146, 713, 48, 275 |

Every existing stage loses lines and gains none: it loses its mode tests and its global counters. Each stage's
contract gains one line: the settings it reads.

### Every mode test today, and where it goes

The count, from a full read of `compiler/` (file:line of each in the appendix): **228 tests inside stages, 30
outside** (command_line, compile_server, validators/command_line, `compiler.spite`).

| group | tests in stages | where each goes |
|---|---|---|
| A. `Inspection.holds` (development, REPL, hot reload): a pass or proof skipped, a builder judge skipped | 36 | passes and proofs: the plan's pass list omits them (each pass's own test deleted). Builder judges (`compared_flows`, `placeholder_defaults`): a judge stage the plan runs before start (release, check) or after start (development). `build_setting_reads.spite:19`: the `BuildSettings` implementation (folded or live) |
| B. `swaps` / `translates_alone` / `hot_reload` / `by_shape_only` | 70 | high and low pass skips (21): the plan's pass list. Layout (2): `layout/packed` or `layout/movable`. Lowering (20): the slotted calling shape is a lowering input; settling, `_ends`, check points move to `development/`. Generators (22): `slotted` or `direct`. `quiet_values.spite` (3): gone with D4520, which drops `by_shape_only` |
| C. session, port, `repl` | 14 | `development/session` (builder 254, 271; `reload/source.spite`); `reads_every_file` (3, symbols): the plan gives reading its list of roots |
| D. `hot_reload` by name | 1 | `development/reloader` |
| E. `pings_on_reload` in the markup desugarer | 11 | the desugarer writes one form in every build (stable tag names); `development/live_hooks` adds `_live_reload`, the listeners and the dispatch after desugaring, per file, cached |
| F. `starts_a_development_program` | 1 | progress is a sink the plan hands the stages |
| G. development-only settings (`prompt`, `reload_check_point`, rescue labels, `walks_the_blocks`) | 54 | prompt, check points, rescue: `development/` lowering additions the plan registers. Allocator block walks (28 in `small_blocks.spite`): two runtime allocator implementations, chosen by the plan |
| H. `reload_host` / `reloads` | 20 | the reload plan: its own output (`outputs` writes a reload library or an executable by the plan's output stage), its own proofs (`reload_changed_classes`, `reload_reaches_moved_objects`) listed only in that plan |
| I. `debug_memory`, `counts_memory`, `trace_fallbacks`, `optimized` | 21 | not modes but program options. They become settings the stages that use them declare (the allocator implementation, the crash site naming). No stage reads the command line |
| **total** | **228** | **0 mode tests inside stages at the end** |

The read also found inconsistencies the plan removes by construction: `split_classes:46`,
`lone_atomic_attributes:27` and `steady_singleton_attributes:21` test whether a flag is present, so
`--development=false` counts as interactive there and not in `Inspection.holds`; `build_setting_reads.spite:18` and
`desugaring.spite:13` ignore `--repl-port`; `unreached_functions/pass.spite:130-136` can never run (the pass returns at
:17 on the same builds); the per-pass low checks repeat `low_optimization_passes.spite:165`.

### Where a stage is not a pure function of its inputs today

| file:line | what it reads | made explicit as |
|---|---|---|
| `symbols/symbol_table.spite:106-123`, `:143`, `:188` | fixes and validators of one file get the whole symbol table | the file entry is the parse alone; the file rules ask through `Symbols.FileQuestions`, recorded in the checked entry (D4888); the fixes still get the table |
| `symbols/desugaring.spite:10-18`, `singleton_attributes.spite:51-55` | desugaring asks whether other classes are singletons and which tags take children | recorded answers in the file's entry |
| `symbols/desugaring.spite:13` | the mode | gone (E above) |
| `symbols/live/watches.spite:30` | rewrites declarations after every class is read | a stage after interfaces, from summaries |
| `symbols/symbol_table.spite:1032-1082` | reopenings merge several files | the class's interface key lists every reopening file's digest |
| `symbols/build_condition.spite:117-135` | flags, environment, `.env` | settings the plan reads once and hands to reading |
| `symbols/files_on_disk.spite:18-27` | `SPITE_MOVE_BEFORE_READING` | moved to command_line |
| `model/scalars.spite:57-63` | reads library files with `File` | goes through the reading stage; after building starts, every reader asks `model/scalar_answers.spite`, settled from the model's classes when building starts (D4885) |
| `mapping/standard_library.spite:4`, `mapping/shown_paths.spite:3` | singletons for the library folder and every root | part of the folder map input |
| `name_resolution/instances.spite:259-287` | reads more files during resolution | asks the reading stage |
| `diagnostics/gathering.spite` via `symbol_table.spite:88-89`, `builder.spite:45-54`, `:690` | global error state decides control flow | each entry carries its own diagnostics; gathering merges them |
| `building/context.spite:25`, `building/values.spite:10`, `call_declarations/notes.spite:20`, `wrappings.spite:105`, `fitting.spite:621` | counters shared across functions name things (`Literal{n}`, `keyed_{n}`) | numbered per function |
| `building/crashes.spite:121` | one global crash site list in build order | per-function lists merged in a fixed order at output |
| `building/typed_copies.spite:260` | a copy records its first caller, in build order | the first caller in the reach order, replayed from the summaries' call lists |
| `high_intermediary_representation/layout.spite:4-5`, `:52-57` | class ids in `program.order` | ids given at link time; code refers to a class by name |
| `lowering/function_lowering.spite:442-452`, `lowering/text_joins.spite:191` | data labels and interned texts shared across functions | per-function data with named references, joined at link |
| `lowering/lowering.spite:54-62` | reaches back to `symbols.preloads` | an explicit input |
| `building/context.spite:4`, `:376`; `building/reload/source.spite:4`, `:176` | `Environment` | settings from the plan |
| `builder.spite:98-121`, `building/checkpoint.spite`, `model_checkpoint.spite` | the check of unreached functions mutates shared state and puts it back | unneeded once building one function writes only its own entry; both files go |

### A function's lowering writes only its own unit

Step 5 (mortaro/spite#867). Lowering one built function writes a `LoweredUnit`
(`low_intermediary_representation/lowered_unit.spite`), never the program:

- its data, under labels of its own (`-2 - index`), and the pointers, constant marks, text sizes and state names on them;
- what is made once per program, asked by name: a text, a class object, a singleton's slot, the empty room
  (looked up in the unit, then in what the program held before any function was lowered);
- the functions it writes, with each function made once per program (a settling check, a held owner's entry, the
  callback place taker) and everything written while making it;
- the singletons' makers it calls, by name only (`WantedMaker`): a maker is lowered once for the program after the
  units are joined, not once per function that asks for its singleton;
- its notes (handed calls, foreign sites, logged calls, unguarded keys) and flags.

`Lowering` lowers every built function into its unit (`map`), then `UnitJoin` joins the units in the order of the
built functions: each label gets the next program label unless the program already holds what it names, a function
made once that the program already holds is left out with what its making wrote, and the instructions are relabelled.
Then every maker a joined unit wanted, first wanted first, is lowered in a unit of its own and joined the same way;
a maker that calls another singleton's maker adds it to the end of that list.
The labels come out as one function after the other would have given them, with the makers after every built
function, whichever thread lowered which unit.

The number classes are settled when building starts: `Model.ScalarAnswers` asks the scalar reader once about every
class of the model that declares `set_this`, and the layout, the singleton forms, the attribute uses and the lowering
read those answers, never the reader, so lowering a function reads no file and writes no diagnostics (D4885). What
still keeps the `map` over the built functions in order (mortaro/spite#866 box 3) is the whole-program questions the
lowering asks of shared objects that answer lazily: `Assignments` fills its call-graph reaches on demand and keeps its
reading in attributes, and the makers' loop notes what it made once in the program. Making those safe for bands is the
compiler's work (D184: a copy per thread, a lock, or settling, as the compiler chooses), not a change to their source.

Names the lowering makes up are the function's own: `_parallel_<function>$<n>`, `_called_from_c_<function>$<n>`,
`_make_<singleton slot>` (in every build).

The builder numbers per function as well: its temporaries and its literal classes' first names start again for each
function, a crash site is kept with its function and the crash map is sorted, and a copy knowing its values or a walk
of a `type` is named by a digest of what it is, not by how many came before.

### What a function's build shares with other functions

Step 6's typed-body entry (mortaro/spite#868) can keep a function's high IR only when building it writes its own
entry and reads nothing but answers it records. `Builder.start` sets 61 of the building context's attributes afresh
for each function; about 145 outlive one function, in four groups:

| group | attributes (`building/context.spite`) | in an entry |
|---|---|---|
| what the function made | sites (vector, switch, statement, guard, presence, check, loop, literal, recorded), crash sites, narrowed reads, site judges, in-flight sites, reported texts, work texts, decimal places, text and other holes | kept with the function's entry; crash sites already are (step 5) |
| what it asked to be built | `waiting`, `queued`, made classes, synthetic functions, fills, unfilled and filled, shape links, type walks | the entry's list of needs, asked again when the entry is used |
| answers about other functions, found while the program builds | copies by argument (known copies, retyped parameters, copied originals and fits), compared flows and function comparers, value finders, describers, written calls, reach and calls settling, late answers and their askers, presence facts, made anew, singleton arguments | answers settled first or from summaries (section 4), recorded with their digests |
| the program built again on purpose | the checkpoints of the unreached check and of finding late questions | gone once a build writes only its entry (the table above) |

The third group decides the order of the work. Those answers grow while the program builds: a comparer is built again
when another flow reaches it, a late question builds its askers again, a copy is minted when a new argument type
arrives. A body kept under its own text would miss the answer a later function adds, so a typed body is cached only
after its family of answers is settled first or read from summaries, one family at a time, each with its own proof
that a release build is unchanged (D4530).

How many bodies those answers block was measured on 2026-12-20 (batch_nr6d, D4891): a copy of the builder built
every source body a second time once the program's build had settled, with the final state, and compared the printed
high IR with the first build. Of the compiler's own 29,491 bodies, 29,485 came out the same. The third group's
answers grow while the program builds, but no ordinary body reads one before it settles: a late asker or a key-map
reader waits until the answers are decided, comparers, finders, describers and fills are synthetic functions built
again on their own, and a copy's name comes from its content. The six that differed were numbering inside the body:
two named a crash report's hidden locals from a count the whole program shared, and four `crash` sites hashed
another identity when built a second time. The hidden locals are now numbered by each function from 1
(architecture.md, "A refusal names what the program wrote"). The four sites were the body's own tree: a `crash`,
`if` or `fallback` on a path through a `T?` is built with each link tested first (`crash found.statement` as
`crash found and found.statement`, `condition_links.spite`: `with_its_links`), and that linked condition was left in the
tree, so a second build hashed the linked text. A linked condition keeps what was written (`written`), and each build
of such a statement starts from what was written (`written_form`), as the first did (D4892), and a fix saves it
(`Fixes.text_to_save`). The same holds for a
late asker, which a normal build already builds twice. So what a typed-body entry still needs is mostly the
record of what its body read (its needs and the answers, the second and third groups), not a new order of work.

Where a development build spends its time, measured with batch_nr6b on 2026-12-19 (D4887), in samples of the
main thread:

| | spec runner, cold `--development --build` (5.3 s) | spec runner, warm `--validate-unreached` (4.8 s) | the compiler's own source, warm `--development --validate-unreached` (cold: 81 s, 2.1 GB) |
|---|---|---|---|
| frame starts (`Frame.Starts.start_what_the_frames_reach`, mortaro/spite#963) | 49% | 58% | under 1% |
| building the bodies | 10.5% | 14% | 28% |
| back references learned from every body (`Model.BackReferences.learn`) | under 1% | under 1% | 15% |
| symbols stage | 13.5% (desugared reading 4.5%) | 14% | 26% (file rules 8%, fixes asking the symbols 5%) |
| proofs | 4% | 7% | 19% |

A warm build takes as long as a cold one today: the file and desugared entries skip only the reading. On a small
program mortaro/spite#963 is the lever; on a program the size of the compiler the typed bodies, the back references
(a whole-program answer from summaries) and the judges are, in that order.

The file rules (`Validators.AbstractSyntaxTree.EveryRule.check`) ran again for every unchanged file. They ask other
classes and the file's place, and not only through the symbol table: `find`, `is_a_singleton`, `may_fix_later`,
`may_rewrite` and the regrouping facts; `Mapping.LibraryFile`, `Mapping.StandardLibrary` and
`Outputs.FinalClassesFolder` about the file's own path; `Model.Scalars` about union members; the linked files the
comment rule reads from disk. An answer missed by a record would keep a stale result, a result that differs (D4530).
So the rules that ask another class now ask through one object, `Symbols.FileQuestions`, which records every
question; the facts of the file's own place go into the key; and a file whose rules found nothing is kept as the
checked entry (`cache/contract.md`, "The checked entry", D4888). The comment rule stays outside it and runs on every
read. The fixes that ask the symbols (`Fixes.AbstractSyntaxTree.EveryFix.fixed_with_the_answers`, 4% of the
compiler's warm check) ask through the same object: the singleton marks of the file's attributes, the singletons it
binds as locals, the conversions a hoisted constructor may be, and whether an absolute `load` is rewritten; a file
they leave alone is kept as the fixed entry (`cache/contract.md`, "The fixed entry", D4890). The tag fixes, which read
a tag's class, run on every read. Asking a kept file's questions again costs about half of what the rules or fixes
cost, almost all of it class lookups (mortaro/spite#963 makes them cheap): on the compiler's warm check the fixes
went from 4.0% of the samples to 2.2%, below what the wall time shows (75.5 s before, 75.2 s after, three runs each;
the spec runner's warm check 5.36 s and 5.32 s, ten runs each).

The back-reference study (`Model.BackReferences.learn`, 17% of the compiler's warm check) reads functions round after
round until no summary grows. Reading a waiting function again only when a summary or made object's class it asked
had changed since its last reading was tried and dropped (D4889): it gave the same compiler byte for byte and no
measurable time, since a function waits in a round because a function it calls grew after its last reading. What
would pay is fewer rounds (callees before callers) or placing only what a callee added; both change the order of a
summary's stores, so the closing-slot study has to stop depending on that order first.

### File budgets

- New: `build_plan/` about 4 files under 300 lines; `cache/` about 6 files under 400; `development/` about 10
  files, mostly moved code.
- Removed: `command_line/inspection.spite`, `compile_server/kept_build.spite`, `building/checkpoint.spite`,
  `building/model_checkpoint.spite`.
- Shrunk: `compile_server/quick_reload.spite` from 1,755 lines to its message handling (under 400);
  `builder.spite` by its reload and session parts; `lowering.spite` by its development parts; both
  `small_blocks.spite` by the walk variant; every skipped pass and proof by its guard.

### What a reviewer checks after each step

1. **Release identity.** The installed compiler and the step's compiler build the compiler itself and every suite
   program with `--build`; the executables and their `.functions` are compared byte for byte
   (`scripts/release_identity.sh <old> <new>`). A step that
   must change names (step 5) says so and compares behaviour instead, once. Each build asks for the optimised one with
   `--release` (`scripts/release_flag.sh`: nothing for a compiler from before mortaro/spite#729), unless the test's
   flags ask for a development build.
2. **Same answers in both builds.** A suite list of programs that print reflection, `Class.instances`, walks,
   singletons and their making order, crash reports, and refusals is run in a release build and a development
   build; the outputs must be equal (`runner --both`, whose list is `spite_spec/runner/same_in_both_builds.txt`).
3. **No stage names the mode.** `scripts/no_mode_in_stages.sh` counts tests of `Inspection.`, `hot_reload`, `repl`,
   `development`, `swaps`, `holds`, `translates_alone` and the names the stages hold the mode in, outside
   `build_plan/` and `command_line/` (its header has the rule). The count may only go down; by the script's rule it
   starts at 260 (the appendix's 228 plus the predicates wrapping `Inspection` and lines the read missed), is 188
   after step 2a, and reads 0 since train nr6 (mortaro/spite#864).
4. **Cache on equals cache off.** Each check above runs once with an empty cache and once with a warm one.

### A test asks for every function to be checked

Since mortaro/spite#872 part 1 (D4540), only `--validate-unreached` builds the functions nothing calls for their mistakes
(`BuildPlan.unreached_checking()`, [architecture.md](architecture.md#checking-the-functions-nobody-calls)); every
other build refuses and fixes only what the program reaches. A conformance or docs test is about a rule, reached or
not, and many of them also need what only a build finds (lowering, the proofs that run when the program is lowered),
so the spec runner compiles them with `--validate-unreached --build` (D5053). The plan reads both flags each time it
is decided (`decide_the_plan`: on the command line, again once the program's `Build` is read, and in the compile
server): `--validate-unreached` sets `checks_every_function`, and `--build` keeps the program lowered, so every
function is checked and the program is still built.

## 10. Steps

Each step lands alone, keeps release builds identical (check 1 above), and has its own timing check. Issues: the
ones #860 superseded were closed into it on 2026-12-11 (#695, #693, #168, #727, #803, #753, #855, #857); the step
that delivers each is named here. Issue texts for filing are in work/batch_dc1_extras/STEPS.md.

| step | what | needs | parallel with | timing check | delivers |
|---|---|---|---|---|---|
| 1 | Guard rails: `release_identity.sh`, `runner --both` with its first programs, `no_mode_in_stages.sh` (260), `development_start_timing.sh`, per-stage timings and function counts | - | 2a, 3 | baseline numbers for every target in section 6 | the checks every later step uses |
| 2a | `build_plan/`: the plan decides once; pass and proof lists per plan; groups A and B's pass and proof skips leave the passes | 1 | 3, 4 | none slower | count 260 down by about 60 |
| 2b | layout, emitter and allocation implementations behind contracts (`packed`/`movable`, `direct`/`slotted`, `registers`/`frame_slots`) | 2a | 2c, 3, 5 | none slower | count down by about 50 |
| 2c | `development/`: session wiring, live hooks out of the desugarer, reloader setup, reload plan's outputs and proofs | 2a | 2b, 3, 5 | none slower | count to 0 with 2b |
| 3 (built) | `cache/` store, the file entry (tokens and tree as parsed) and the desugared entry (the tree after desugaring, under the answers to the questions desugaring asked: the first recorded answers), used by every plan | 1 | 2a-2c, 4 | reading time of Slop and of the game, cold and warm | part of #693 (cache passes between builds), #695 begun (proven equal: check 4) |
| 4 | lazy back end: a development start links runtime, entry and stubs; first calls are compiled by the compile server, prefetched along the call graph, on all threads | 2a (2b helps) | 3, 5 | Slop small program start; game start once building finishes | #753's remaining direction (the program and server already talk), most of #803 |
| 5 | pure functions: per-function numbering, per-function crash sites, class ids, data labels and texts joined at link | 1 | 2b, 2c, 4 | none slower | needed by 6 and 7; open question 2 |
| 6 | interface and typed-body entries with recorded answers; per-file checks; judges and cross-call facts incremental from summaries; `--validate-unreached` on the cache | 3, 5, #853 | 7 | `--validate-unreached` targets in section 6 | #695, #693 |
| 7 | machine code entries, machine-wide: Slop and the library compiled once per compiler | 4, 5 | 6 | warm Slop start under 3 s; game second start | #857 (the start finishes and is fast), #803 |
| 8 | a save and a typed line are cache updates; `kept_build`, the kept program and most of `quick_reload` go | 6, 7 | - | restart after one edit; typed line under 0.5 s | #168, #727, #855 |
| 9 (later) | release reuse of optimised functions keyed by the facts they read; the distributed cache | 6, 7 | - | release time with a warm cache; identity | - |

The first win comes from steps 3 and 4 together: the library and Slop are read once per compiler, and a Slop
program's start stops lowering 35k functions it has not called yet. Step 1 must come first because it is how every
later step proves itself; it is small.

Still needed and not changed by #860 (as the issue's list says, with corrections):
- #854 (naive compile speed per function): still needed; a cold first call compiles.
- #853 (a proof growing faster than the program): step 6 needs it linear. Wrong in release too.
- #788 (front end on one thread): the cold game start target needs it.
- #824 (allocator time and freeing at exit): still needed; the compile server no longer frees a whole program at
  exit once it holds summaries only (step 8), which removes part of it.
- #836, #832, #827, #729, #122, #783: unchanged. #827 is fixed by construction in step 8 (an enum change changes
  the interface digest), so step 8 should carry its test.
- #826 (after-building fixes in tag files) is a fixes bug, not related to #860. It was named in the brief by
  mistake.

## 11. Open questions for Mortaro

1. **Copies before start, or after?** (needs him) A never-seen big program builds and checks every reached copy
   before it starts, so a mistake inside a copy refuses the start exactly as a release build does. That is the slow
   part of a cold game start (about 300k functions). The other choice: start first, build copies on first call, and
   check the rest after start, as D4439 did for the judging proofs until D4671. Then a mistake only one copy makes is
   told on the console after start (or stops the program at that copy's first call) instead of before it. The design
   takes the first choice: no result differs, ever. With the cache, it costs once per content.
2. **Generated names in release executables change once** (settled as D4870, to confirm). Step 5 numbers temporaries and literal names
   per function instead of per program. Release programs behave the same, but their bytes and `.functions` names
   change once, so step 5's identity check compares behaviour, and the byte check starts again from it.

Everything else is Claude's under D1758 (rows D4533-D4539, to confirm): the units and keys, the store and its
layout, eager front end and lazy back end, summaries for whole-program answers, reloads as cache updates, release
reuse, no interpreter for now.

## Appendix: the 228 mode tests inside stages

Paths relative to `compiler/`.

**A. holds (36).** building/compared_flows.spite:17, 39, 69; building/placeholder_defaults.spite:27, 50, 72, 90;
banded_loops/pass_weights.spite:48; constant_texts/pass.spite:6; folded_dictionaries/pass.spite:23;
folded_runs/pass.spite:18; literal_answers/pass.spite:11; overlapped_work/pass.spite:19;
replaced_defaults/unread_attributes.spite:18; static_class_objects/pass.spite:7; static_singletons/pass.spite:7;
unasked_call_declarations/pass.spite:13; unreached_functions/pass.spite:17; unread_fields/pass.spite:32;
unread_fills/pass.spite:11; unsubscribed_observers/pass.spite:28; untouched_attributes/pass.spite:33;
walked_lists/pass.spite:24; proofs: children_stay_with_their_owner/proof.spite:10, constant_text_holders:53,
copies_nothing_changes:21, every_attribute_is_read:27, fixpoint_loops:81, independent_work:19, setup_lists:22,
set_lists:43, steady_class_objects:18; split_classes/pass.spite:26; proofs/lone_atomic_attributes:18;
proofs/steady_singleton_attributes:13; building/build_setting_reads.spite:19.

**B. swaps (67).** builder.spite:245, 589, 919; building/reports.spite:106; layout.spite:146, 713;
folded_lookups/pass.spite:29; banded_loops/pass.spite:18; embedded_attributes/pass.spite:37;
fused_chains/pass.spite:33; inline_items/pass.spite:43; lent_attributes/pass.spite:44; replaced_defaults/pass.spite:32,
40; taken_parameters/pass.spite:21; quiet_values.spite:137, 164, 245; proofs/alone_counts/proof.spite:7;
lowering/lowering.spite:48, 115, 128, 191, 343, 906, 1239, 1600; lowering/unreached_holders.spite:67;
lowering/intrinsics.spite:358, 1084; lowering/singletons.spite:69; lowering/statements.spite:604;
lowering/values.spite:336; lowering/fault_report_writing.spite:81, 92; lowered_program.spite:150;
unchanged_functions.spite:11, 78, 96; low_optimization_passes.spite:165; production_only.spite:10;
compile_time_evaluation.spite:2; specialized_calls.spite:3; identical_functions/pass.spite:18; inlining.spite:2;
late_inlining.spite:3; uncounted_constants/constant_answers.spite:8; windows_x64/windows_x64.spite:19;
x64/emitter.spite:128, 140, 150; portable_executable.spite:138, 161, 284; x64/fixups.spite:16;
x64/small_blocks.spite:192;
executable_and_linkable_format.spite:101, 121, 211;
x64/vector_kernels.spite:81; x64/allocation.spite:35; x64/splits.spite:19, 261, 425; outputs/outputs.spite:38.

**C. session (14).** symbols/symbol_table.spite:844, 1505, 1524; builder.spite:254, 271;
building/reload/source.spite:37, 39, 45, 54, 64, 71; lowering.spite:346; outputs.spite:288;
proofs/reload_changed_classes/proof.spite:37.

**D. hot_reload by name (1).** building/reload/source.spite:30.

**E. pings_on_reload (11).** markup/desugarer.spite:108, 780, 852, 997; markup/live_pieces.spite:232, 827, 1331, 1455,
1483, 1501, 1509.

**F. development start (1).** diagnostics/progress.spite:17.

**G. development-only settings (54).** ownership/taken_parameters.spite:17; unreached_functions/pass.spite:130, 133,
136; lowering.spite:118, 125, 878, 882, 893, 1513, 184, 1215; lowering/statements.spite:947, 1024, 1066;
lowering/prompt_waits.spite:74; lowering/calls.spite:236; lowering/intrinsics.spite:396; written_functions.spite:29;
x64/emitter.spite:55, 56; x64/crash_rescues.spite:92; instructions/call.spite:41; runtime_routines.spite:171;
lowering/reload_settling.spite:60, 90; x64/small_blocks.spite at 73,
163, 199, 205, 215, 440, 454, 644, 730, 945, 994, 1008, 1014, 1123.

**H. reload host (20).** attribute_uses.spite:71; layout.spite:48, 275; lowering.spite:471, 499, 558, 941;
lowering/reload_settling.spite:50; proofs/present_assignments/proof.spite:163;
proofs/reload_changed_classes/proof.spite:6; proofs/reload_reaches_moved_objects/proof.spite:6, 25;
fixes/fixes.spite:189; diagnostics/gathering.spite:113; diagnostics/rounds.spite:16; outputs.spite:74, 80, 86;
builder.spite:313, 326.

**I. program options (21).** lowering.spite:101, 105, 205, 914, 340; lowered_program.spite:110, 121;
loop_invariants.spite:10; proofs/objects_in_the_frame/study.spite:47; small_blocks.spite (both) 85, 158, 537, 1068,
1128; building/crashes.spite:138, 189.

**Outside stages (30)**, which stay in `command_line` or move into `build_plan`: command_line.spite:36, 42, 50, 86,
92, 96, 142; compile_server/kept_build.spite:15, 106; launch.spite:19; client.spite:16; server.spite:25;
quick_call.spite:37, 39, 69; quick_reload.spite:209, 261, 345; validators/command_line/known_flag/validator.spite:75,
86, 90; compiler.spite:153, 158, 163, 171, 194, 239, 243, 246, 250.
