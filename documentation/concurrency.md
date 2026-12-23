# Concurrency: waiting without colouring

There is no `async` and no `await` in Spite, and there never will be. In JavaScript or C# a function that waits
declares itself `async`, which changes its return type and forces every caller to `await` it, and every caller's
caller, all the way up: the waiting leaks into every signature above it. In Spite a function never says whether it
waits, and a program never says what runs at once: the compiler decides.

## Why one model, and no runtime to bring

Three things went wrong in other languages, and Spite avoids all three by where it puts the decision.

The first is the colour of a function. When the callee declares itself `async`, every caller has to change with it,
transitively, and every return type changes too. In Spite a call is a call: it waits where it is written, or the
compiler lets other work run while it waits, and no signature changes either way.

The second is the runtime you bring. When the language only describes a future and leaves the thing that drives it
to the community, several runtimes appear, and every library has to say which one it was written for. Spite has one
model, in the compiler, and no protocol for an outside driver to implement. A library cannot ask for something
else to run its work, because nothing else exists to ask.

The third is the person choosing. Which calls are independent is a fact about what each one reads and writes, and
the compiler reads every function a call reaches; a person guesses, and a guess that is wrong is a race. So there
is no form to ask for threads or for waiting work: a program calls the function itself.

Whatever the compiler runs at once, the program prints what running it in order prints. Where it cannot yet prove
work independent, the work simply runs in order.

## What runs at once

### Reads in a row wait in turn

Two reads in a row (`read_as_string()` of two `File`s, `read_line()` of two `Tcp.Connection`s) run one after the
other, as written.

### Calls in a row run at once

When two or more declarations in a row each keep the number a call answers, and the calls share nothing one of
them writes, the compiler runs them on threads at once:

```gdscript
func tick() {
    var physics_steps = physics.simulate(frame)
    var animation_steps = animation.simulate(frame)
    var audio_steps = audio.simulate(frame)
    console.print(physics_steps, animation_steps, audio_steps)
}
```

If each `simulate` only computes a number from its arguments, the first two run on threads of the program's pool
and the third on the calling thread, and each is waited for right before the first statement that reads its
name (or that holds a `return` or a `crash`), here the `console.print`. A call whose argument reads the name an
earlier one of the row declared stays in order. The receiver is `this` or an attribute of it, and the shape is
exactly this one: a `var` per call, with no written type. The program reads as one step after another and runs as
fast as the machine allows. The compiler decides it all while compiling, from what each call
reads and writes through every function it reaches, so a program with nothing to overlap carries none of it.

Calls whose order can be seen stay in order: anything that prints, touches a file or a socket, or reads and writes
the same state as another call. A call that does little (a few additions, no loop) is never handed to another
thread, since starting it there would cost more than running it. Two objects of one class count as one: two
`Counter`s passed around and counted through any name share the attribute `total` as far as this rule sees, so
they stay in order. A call only takes
part when it takes and answers numbers, is quiet (it holds no object, text or list, makes no foreign call, is not
recursive and prints nothing) and weighs at least a million simple steps.
[optimizations.md](optimizations.md#calls-in-a-row-that-only-compute-a-number-run-at-once) shows one.

### A loop over different classes runs in order

`systems.each_update()` over a list of a `type` holding several classes calls each element's `update` in the
list's order.

### `each_` on a long list runs in bands

Write `particles.each_step()` and nothing more. The compiler runs the walk in bands across the processors when it
proves each pass touches only its own element and the list is long enough for the bands to pay, and in order
otherwise, with the same output
([optimizations.md](optimizations.md#a-loop-whose-passes-write-only-their-own-item-runs-in-bands)). A pass may
make objects and lists of its own, keep them in its element, and read anything no pass writes (a shared
table): what one pass makes no other pass can see. Uneven elements balance on their own: the list is cut into small
chunks and a thread that finishes one takes the next
([optimizations.md](optimizations.md#a-band-that-finishes-early-takes-the-next-chunk)).

A pass may take `fallback`s, and call a singleton's function that only changes it (one that answers nothing, given
at most two numbers, `Boolean`s, enums or texts written in the source, like `journal.note("skipped")`): a band
writes those calls down and the program's own thread makes them after the loop, in the list's order, so the
singleton ends exactly as running in order leaves it, with no lock
([optimizations.md](optimizations.md#a-call-that-only-changes-a-singleton-waits-for-the-join)). Write the singleton
plainly: the compiler picks how threads share it. A `--trace-fallbacks` build prints a banded loop's fallback lines
when the loop ends, in order.

### A loop over a list's positions runs in bands

```gdscript
func reshape(shapes: List<Shape>) {
    var index = 0
    while index < shapes.count {
        var shape = shapes[index]
        var worker = Worker(shape)
        shapes[index] = worker.transformed()
        index = index + 1
    }
}
```

A `while` that steps a counter by one to a list's `count`, takes the item at that position first and steps the
counter last runs in bands too, when every pass writes only its item, what the item alone reaches (its lists, the
objects in them) and what the pass made (the `Worker` and its scratch lists), and writes back only its own slot.
Whether two items share something a pass writes is known only when the loop runs, so the loop first checks that
each item, and everything a pass writes through it, is held once; anything shared runs the whole loop in order.
A pass that adds to or takes from the very list the loop walks is run as written: the loop sees the new items and ends
where its list ends.
A pass may take `fallback`s, as in `each_` walks. This is how the compiler's own passes over its functions spread across the
processors ([optimizations.md](optimizations.md#a-loop-over-a-lists-positions-runs-in-bands)).
`--optimization-report` lists every such loop heavy enough for bands that still runs in order, under "Loops run in
order", with the first thing its passes do that keeps them in order and the function that does it
([compiler.md](compiler.md#read-what-was-not-optimised)).

### `each` and `map` given a function run in bands

`particles.each(settle)`, `var energies = particles.map(measured)` and their `_with_index` forms, on a `List` of
your classes or of numbers and on a `Range`, run in bands by the same rule as the loop over positions above: the
compiler treats each call of the function as one pass, and when every pass writes only its element, what the element
alone reaches and what it made, and the walk is long and heavy enough, the calls run across the processors. A
`map` still answers its list in the elements' order. The function is named where the walk is written (`measured`,
`simulator.measure`); a function value kept in a `var` and passed later runs in order. When the proof fails the walk
runs in order, as written, and `--optimization-report` lists it under "Loops run in order" with the reason
([optimizations.md](optimizations.md#a-walk-given-a-named-function-runs-in-bands)).

### The first crash stops the program

Work that runs at once may crash, and the first crash that happens stops the program at once: its report is
printed and nothing else runs. When two pieces of work would both crash, either report may be the one printed,
and exactly one is. The report ends with one frame line marked `started`, naming the line where the program wrote
the call that ran apart.

### Threads that wait for each other forever stop the program

A program whose threads wait for each other in a circle, such as a thread that holds a singleton while it waits for
work whose thread waits for that singleton, ends with a crash report instead of hanging: the waiting thread prints
`spite: the program stopped: this thread waits forever for the lock of `Keeper`: the thread holding it waits,
itself or through other threads, for this one` and its frames, and the program exits with status 1. A wait that
ends, however long, is never taken for one: the program stops only when the same circle stood still for four
checks in a row ([proofs.md](../compiler/documentation/proofs.md#threads-that-wait-for-each-other-forever-stop-the-program)).

Singletons whose locks cross never get there: when a locked function of one can take the lock of another while it
holds its own, and the other can take the first's, the compiler gives all of them one lock, so a thread that holds
one holds them all and nothing waits in a circle
([proofs.md](../compiler/documentation/proofs.md#singletons-whose-locks-cross-share-one-lock)). A program whose
callback thread enters `Second` and then calls `First`, while the main thread is in `First` and calls `Second`,
runs to its end.

### No lock to write

Work the compiler runs at once never shares anything one of them writes, so it needs no lock, and there is no
lock, thread-local, atomic or scheduler class in the library; naming anything in `Spite.Internal` is a compile error.
A program that starts a thread counts references with atomic operations where another thread may count them at
the same time, and every other program keeps the plain, cheaper counts: the code around a loop that runs in bands
counts plainly, since no band runs while it does
([optimizations.md](optimizations.md#plain-counts-where-no-other-thread-counts-a-class)).

## What the compiler does at a wait

A wait the compiler lets other work run past (a frame's call, below) is a **state machine** the
compiler writes while compiling. Every function that can reach a wait is compiled a second time as a resumable
version: its locals and parameters live in a small frame on the heap instead of on the stack, and every wait
inside it is a numbered point the function can return from and later jump back to. Starting the work makes that
frame and runs it to its first wait; when the wait is over, the program's event loop runs it again from where it
stopped. There is no stack per piece of work, no stack switching and nothing to ship that a WebAssembly build
could not carry:

| The program writes | While it waits |
|---|---|
| `program.sleep(duration)` | the state machine returns, and is run again once its time has come |
| `Console.read_line()`, reading or writing a `File`, a `Tcp.Server`'s `accept`, a `Tcp.Client`'s `connect`, a `Tcp.Connection`'s `read_line`, `read_as_string` or `read_as_buffer`, a UDP `receive` | the one blocking system call runs on a helper thread of the program's thread pool, and the state machine is run again, on the program's thread, once it has returned |
| `Cryptography.Argon2`'s `hash`, `verify` or `derive` | the hash runs on a helper thread of the pool, as a system call does, and the state machine is run again once it has its answer; `Sha256` and `SecureRandom` do little and stay where they are ([standard_library.md](standard_library.md#bytes-base64-compression-hashes-and-passwords)) |

Code that is not inside a state machine waits where it is: its wait runs the event loop itself, so the state
machines keep going around it until it is done. Only one piece of Spite code runs on the program's thread at a
time, and a state machine only stops at one of these points, so no two pieces of Spite code touch the program's
state at the same time. The helper thread runs the system call and nothing else.

**A network read always waits.** A TCP or UDP read has one form, and it waits for what it answers
([standard_library.md](standard_library.md#tcp)): there is no "nothing yet" for a game loop to poll every frame.

**When blocking is faster, the compiler blocks.** A program with no state machine has no event loop and no helper
threads: every wait is the plain blocking call. Inside a program that has them, a wait is the plain call whenever
nothing else could run, and a program whose only work runs in bands or calls in a row (no frame's call) has no state machine to run meanwhile, so every wait in it is the plain call. It is the same rule as everywhere else in Spite: you write what you mean, and the compiler
picks the fast way to do it.

### A wait in a frame does not hold the frame

A **frame loop** is a `while` whose passes sleep until the next frame: it calls `program.sleep`, itself or through
a function of its own object. Everything its passes do is frame work: the functions it calls, on any object,
through a `type` or a function value, however deep. That work often waits for a file, a socket, a server's answer
or a database, and no wait of it holds the frame. Nothing in the program says so: write the call that waits, and
use its answer on the next line.

The compiler finds the **piece** of frame work around each wait. That is the nearest call around the wait written
as a statement of its own, on any object, a singleton included: `report.fetch()`, `systems[index].update()`,
`socket.listen()`, `client.connect_to(port)`, `log.save()`, or a function of the same object. The piece starts as
a state machine of its own. It runs until its first wait, and then its caller goes on: the rest of the frame runs,
and so do the next frames. When the wait ends, the piece goes on from where it waited, with the answer. When the
wait has no such call around it (its answer is read where it is asked for, or the call answers something nobody
reads, or it is a call into the standard library), the compiler makes one: the rest of that block, up to the
frame's sleep, becomes the piece.

```gdscript title=frame_waits/report_file.spite
var program = Program()

var text = ""

func fetch() {
    var a_hundred_milliseconds = Duration(100, 'milliseconds')
    program.sleep(a_hundred_milliseconds)
    var file = File(".spite/documentation_report.txt")
    var read = file.read_as_string()
    crash read.class == String
    text = read
}
```
```gdscript title=frame_waits/frame_waits.spite entry
var console = Console()
var program = Program()

var report = ReportFile()
var frames = 0

func FrameWaits() {
    var one_millisecond = Duration(1, 'milliseconds')
    var file = File(".spite/documentation_report.txt")
    crash file.write_string("sales are up")
    while report.text.is_empty {
        frames = frames + 1
        if frames == 1 {
            report.fetch()
        }
        program.sleep(one_millisecond)
    }
    console.print("loaded '{report.text}' while frames kept running:", frames > 1)
}
```
```output
loaded 'sales are up' while frames kept running: true
```

Written plainly, `report.fetch()` would have held the first frame for a tenth of a second, and the loop would have
seen the text on its first test. Here it returns at its sleep, and the loop draws frames until the text is there.

The answer can be used right where it is asked for:

```gdscript title=frame_answers/archive.spite
var program = Program()

func read_slowly(path: String): String {
    var a_hundred_milliseconds = Duration(100, 'milliseconds')
    program.sleep(a_hundred_milliseconds)
    var file_path: Path? = path
    crash file_path
    var file = File(file_path)
    var read = file.read_as_string()
    crash read.class == String
    return read
}
```
```gdscript title=frame_answers/frame_answers.spite entry
var console = Console()
var program = Program()

var archive = Archive()
var frames = 0
var text = ""

func FrameAnswers() {
    var one_millisecond = Duration(1, 'milliseconds')
    var file = File(".spite/documentation_answer.txt")
    crash file.write_string("forty-two")
    while text.is_empty {
        frames = frames + 1
        if frames == 1 {
            var read = archive.read_slowly(".spite/documentation_answer.txt")
            text = read
        }
        program.sleep(one_millisecond)
    }
    console.print("read '{text}' while frames kept running:", frames > 1)
}
```
```output
read 'forty-two' while frames kept running: true
```

- **What stays the same.** A piece does everything it did, in the order it is written. It waits where the wait is
  written and goes on with the answer. Only when its waits end has moved, to later frames. A crash inside it halts
  the program with its own report, at its own line, as a crash anywhere does. A call whose function never waits is
  the plain call.
- **What it waits for.** Anything a call waits for: a sleep, a file, a socket, a server's answer. It moves on
  wherever the program waits, which in a frame loop is the frame's sleep.
- **How many at once.** As many as the frames start: a line reached again before its last piece finished starts one
  more, and none waits for another. A frame that starts a one-second fetch every frame, at 60 frames a second, keeps
  about 60 in flight, and the room for them is let go as they finish. A piece that a started piece reaches is
  started the same way, so a server's `door.open()` that accepts in a loop starts one `socket.listen()` per
  connection and goes back to accepting.
- **None is lost.** A started piece nobody waits for still runs to its end: the next time its line is reached, the
  ones that finished are let go, and the program does not end until every one has finished.
- **The frame's own pace stays.** The loop's sleep, and a function of the loop's own object that sleeps, is the
  frame's pace and waits where it is written.
- **Only a frame is kept running.** Before the loop begins and after it ends there is no frame to hold, so the same call
  waits where it is written: a file loaded in the setup code is there on the next line.
- **What follows keeps its order.** Inside a function, `save()` followed by `load()` means the load sees the save.
  So a piece waits where it is written when what follows it might see the difference. That covers the rest of its
  function, and the rest of each function of the same object that called it, up to the end of the frame's pass.
  The piece waits in place if any of that reads or writes an attribute the piece writes, writes one it reads, uses
  the console as the piece does, or uses files when one of the two writes, removes or moves a file or makes a folder.
  Two that only read files never wait for each other. The frame loop's own functions are the exception for memory and
  the console: what they do after a call on another object sees its changes once its waits end, the next frames
  included. Files are not: when such a piece changes files and the rest of the frame's pass uses files, or the other
  way round, the piece waits in place, whichever `File` each of them goes through.
- **A loop keeps waiting.** A piece in a loop that is neither the frame loop nor a counted loop (one that steps a
  counter to a bound) waits where it is written when starting it would leave the loop's pass with nothing to wait
  for. Otherwise the loop would run again at once without end: a server's `while open { take_one() }` keeps waiting
  in `accept`.
- **No write is lost.** The piece and the frame take turns at their waits, so a value one of them read before a
  wait may be out of date after it. When either side would write such a value back (`var seen = count`, a wait,
  then `count = seen + 1`), the piece is not started: it waits where it is written. The value can be a number, a
  `Boolean`, an enum value or text. A parameter read before the wait and stored after it counts where the caller
  hands it a value read from that attribute. So does one statement that reads an attribute, waits and writes it
  (`total = total + waited()`), and so does handing such a value to a change of a list or dictionary. Writing into an
  object the piece made itself is no hazard, since the frame cannot see it. Read the value again after the wait and
  the piece is started.
- **Which objects.** Any: an object of the program, a singleton (the compiler gives what it shares with the frame the
  form that is safe, as for any work running beside it), or one of the standard library, and the call can take any
  arguments: they are worked out before it starts. A wait with no block the compiler can make a piece of (the rest
  of the block returns, changes a name declared before it, or declares a name read after it) waits where it is
  written.

`--optimization-report` lists every piece that waits where it is written, with its reason, under "Waits that hold
the frame" ([compiler.md](compiler.md#read-what-was-not-optimised)).

## The REPL answers at the waits

A REPL build (`--repl` or `--repl-port`, see [repl.md](repl.md)) runs each line **on the program's own thread,
at the same waits**. The line is read without stopping the program, and run the next time the program waits.
Every line therefore sees the program between two steps, never in the middle of one: a frame loop that ends in
`program.sleep` is answered between frames, and once the entry constructor returns, the program waits for nothing
but lines. None of this is written by the program.

```gdscript title=frame_loop/frame_loop.spite entry
var console = Console()
var program = Program()

var frame = 0
var running = true

var _frames_to_run = 200

func FrameLoop() {
    var ten_milliseconds = Duration(10, 'milliseconds')
    while running and frame < _frames_to_run {
        frame = frame + 1
        program.sleep(ten_milliseconds)
    }
    console.print("stopped")
}
```
```output
stopped
```

This session runs against the program above while its loop runs:

```text
$ spite --connect=4000 --command="running"
{"ok":true,"value":"true","type":"Boolean"}

# Run between two frames: the loop sees the change at its next test.
$ spite --connect=4000 --command="running = false"
{"ok":true,"value":"","type":""}
```

A program that never waits is answered too. In a REPL or `--hot-reload` build, and only there, the
compiler ends every pass of every `while` in the program's own code with a **check point**: one load of a flag
that a helper thread raises every 25 ms; only then does the program look for a waiting line (or a changed file) and
run it there, on the program's thread, between two passes of the loop. A busy loop is served between two passes the way a frame loop is served between
two frames:

```gdscript title=busy_loop/busy_loop.spite entry
var console = Console()

var passes: Long = 0
var running = true

var _passes_to_run: Long = 300000000

func BusyLoop() {
    while running and passes < _passes_to_run {
        passes = passes + 1
    }
    console.print("stopped after at least one pass:", passes > 0)
}
```
```output
stopped after at least one pass: true
```

```text
# The loop never waits: the line is run at the end of a pass.
$ spite --connect=4000 --command="running = false"
{"ok":true,"value":"","type":""}
```

A build without those flags has no check points at all, and its machine code is byte for byte what it would be if check
points did not exist. The standard library's own loops have none either, so a command waits
for a library call to return.

## What it costs

Everything on this page is chosen per program, from what the compiler finds in it, and a program in which it finds
nothing carries none of it; the compiler's side of each is on
[optimizations.md](optimizations.md#concurrency-machinery-only-where-it-is-used).

| The program | Carries at run time |
|---|---|
| has nothing the compiler overlaps | nothing: no scheduler, no state machine, no helper thread, no thread pool, plain reference counts; every wait is the plain blocking call |
| has a wait the compiler lets other work run past (a frame's call) | the scheduler and its event loop; a second, resumable copy of each function that work reaches that waits (the plain copy is dropped when nothing calls it); one heap frame per waiting call made inside it; the thread pool, whose threads run each blocking call made while something else could run (a new thread is started only when none is waiting, and stays in the pool); atomic reference counts for the classes another thread can count |
| has calls in a row or a loop in bands that the compiler runs at once | the thread pool, one start per call or band handed to it and a small, fixed number of allocations |
| is built with `--repl`, `--repl-port` or `--hot-reload` | the scheduler, and one check-point call at the end of every pass of every loop of its own code; nothing of either in any other build |

What is never there: a stack per piece of work, a stack switch, a runtime that a WebAssembly build could not carry.

---

Next: [Standard library](standard_library.md), the classes every program can name, and what each one does.
