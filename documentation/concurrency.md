# Concurrency: waiting without colouring

You write one step after another, and Spite finds out what can happen at the same time:

```gdscript piece
func tick() {
    var physics_steps = physics.simulate(frame)
    var animation_steps = animation.simulate(frame)
    var audio_steps = audio.simulate(frame)
    console.print(physics_steps, animation_steps, audio_steps)
}
```

If the three have nothing to do with each other and are long enough to be worth it, they run on three threads. The program prints the same as if they ran
in order. There is no `async`, no `await`, no thread to start and no lock to take.

## Why one model, and no runtime to bring

- **Waiting changes no signature.** In a language with `async`, a function that waits forces its caller to wait in a special way, and the caller's
  caller, all the way up. In Spite a call is a call.
- **There is one way.** Where a language leaves it to libraries how waiting work is run, each library is written for one of them. In Spite this is part
  of the compiler, so any two libraries work together.
- **The compiler doesn't guess.** Whether two calls are independent depends on everything they read and write. The compiler looks at all of it. A person
  who gets it wrong has a bug that shows once a week.

Where the compiler can't prove that work is independent, the work runs in order.

## What runs at once

| Written | Runs at once |
|---|---|
| calls in a row | if none of them changes what another one uses, and each takes long enough |
| file reads in a row | always |
| `particles.each_step()` | if each step only changes its own item, and the list is long enough |
| `particles.each(settle)`, `particles.map(measured)`, `particles.filter(is_rare)` | the same |
| a `while` over the positions of a list | the same |
| a call that waits, in the loop of a game | the frames go on meanwhile |

Everything else runs in order. That goes for whatever prints or uses files, and for two calls of which one changes what the other reads. To see why a loop
runs in order, build with `--optimization-report` ([compiler.md](compiler.md#read-what-was-not-optimised)).

### Reads in a row start together

```gdscript piece
var first = first_file.read_as_string()
var second = second_file.read_as_string()
console.print(first, second)
```

Files read one right after the other are read at the same time, and the next line finds both answers there. Nothing else may stand
between them: a read that follows a write still sees what was written, and a read of a path that another read answered waits for
that one. A read from the network waits where it is written.

### Calls in a row run at once

```gdscript piece
var left = Worker(3)
var right = Worker(5)
left.work()
right.work()
```

Such a call returns nothing or a number. It may change the object it is called on and what that object holds, as long as the calls beside it don't use the
same things. Two workers that share one list they both change run in order, also when that only shows while the program runs. The call prints nothing, uses no file, no
singleton and no foreign function, and only numbers are worked out between two of them. It also has to be worth a thread, about a million simple steps
([optimizations.md](optimizations.md#calls-in-a-row-that-only-compute-a-number-run-at-once)). When that depends on a number only the program knows, it is asked while
the program runs.

### `each_` on a long list runs in bands

Write `particles.each_step()` and nothing more. The list is cut into pieces, and each processor takes the next piece when it is done with one, so it
doesn't matter if some items take longer ([optimizations.md](optimizations.md#a-loop-whose-passes-write-only-their-own-item-runs-in-bands)).

A step may change its own item, make new objects and keep them in its item, and read whatever no step changes. It may also call a function of a singleton
that only changes the singleton, such as `journal.note("skipped")`. Those calls are made after the loop, in the order of the list.

### A loop over a list's positions runs in bands

A `while` like this one is treated the same way:

```gdscript piece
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

The items may be of different classes, as in a `List<Shape>` where `Shape` is a `type` or a union. Before it starts, the loop checks that no two items share something that a step changes. If they do, it runs in order.
A loop whose steps add to or take from the very list it walks is run as written: it sees the new items and ends where
its list ends.

A step that adds to the list the loop walks, or takes from it, runs as you wrote it: the loop sees the new items and ends where the list ends.

### `each` and `map` given a function run in bands

`particles.each(settle)` and `particles.map(measured)` as well, and also on a range of numbers. `map` returns its results in the order of the list. Name
the function right there. One that you kept in a `var` before runs in order.

### The first crash stops the program

A crash in one thread stops the whole program at once, and one report is printed. A line marked `started` in it names the place where the program wrote the
call.

### Threads that wait for each other forever stop the program

Should two threads ever wait for each other, for example because one holds a singleton while it waits for the other, the program doesn't hang. It stops with a
report that says which lock it was about, and exit code 1. A wait that only takes long is never mistaken for this.

Singletons whose locks cross rarely get there: when a locked function of one can take the lock of another while it
holds its own, and the other can take the first's, the compiler gives all of them one lock, so a thread that holds
one holds them all and nothing waits in a circle
([proofs.md](../compiler/documentation/proofs.md#singletons-whose-locks-cross-share-one-lock)). A program whose
callback thread enters `Second` and then calls `First`, while the main thread is in `First` and calls `Second`,
runs to its end. Only a function that starts calls side by side and waits for them while it holds its lock keeps a lock
of its own, so singletons that cross there end with the report.

### No lock to write

What runs at once never shares anything that one of them changes, so nothing needs a lock. That is why there is no class for a lock, an atomic number or
a thread.

## What the compiler does at a wait

These calls wait: `program.sleep`, reading a line from the console, reading and writing a file, everything on a network, and hashing a password.

In most programs a wait simply stops the program until it is over. When there is something else to do meanwhile, as in the loop of a game, the
compiler splits the function at the wait. It keeps the function's variables, goes on with other work, and comes back when the answer is there. The waiting
itself is done by a helper thread, which touches nothing of your program.

Only one piece of your code runs on the program's thread at a time, and it only changes over at a wait. So nothing changes under your hands between two
lines. A loop that runs in bands isn't a wait: the program goes on when its last piece is done.

The constructor of a singleton may wait too. Work that asks for the singleton meanwhile goes on when it is made, so it never sees a half-made one.

A read from the network always waits for its answer ([network.md](../standard_library/documentation/network.md#tcpclient-tcpconnection)). There is no form that returns "nothing yet".

### A wait in a frame does not hold the frame

A game has a loop that draws a picture and then sleeps until the next. Work in that loop may wait for a file or a server without stopping the pictures.
You write the call and use its answer on the next line:

```gdscript title=frame_waits/report_file.spite
uses program = Program()

var text = ""

func fetch() {
    var a_hundred_milliseconds = Duration(100, 'milliseconds')
    program.sleep(a_hundred_milliseconds)
    var file = File(".spite/documentation_report.txt")
    var read = file.read_as_string()
    crash read != null
    text = read
}
```
```gdscript title=frame_waits/frame_waits.spite entry
uses console = Console()
uses program = Program()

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

`report.fetch()` sleeps, and the loop goes on drawing until the text is there.

The answer can also be used right where you ask for it:

```gdscript title=frame_answers/archive.spite
uses program = Program()

func read_slowly(path: Path): String {
    var a_hundred_milliseconds = Duration(100, 'milliseconds')
    program.sleep(a_hundred_milliseconds)
    var file = File(path)
    var read = file.read_as_string()
    crash read != null
    return read
}
```
```gdscript title=frame_answers/frame_answers.spite entry
uses console = Console()
uses program = Program()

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

What to know about it:

- **The work itself is done in the order you wrote.** It only ends in a later frame.
- **It may be started more than once.** If a frame gets to the line again before the last one has finished, a second one starts. The program doesn't end
  before all have finished.
- **It keeps what it needs.** Make a request, call `request.send()` and forget it: the object lives until the call is done, and its `drop()` runs then.
- **A flag you set after the wait still works.** With `if not started { step() }` and `started = true` at the end of `step()`, the frame waits for the
  call, so it's started once. Set the flag before the wait, and the frames go on.
- **A pass that counts itself is one pass.** `while rounds < 3` with `rounds = rounds + 1` after a wait whose answer the pass reads calls three times:
  the frame waits there, so the loop doesn't ask again before the pass is counted.
- **Only a frame is kept running.** Before the loop begins and after it ends there is no frame to hold, so a call waits where it stands: a file loaded before the
  loop is there on the next line.
- **What stands after the loop sees what the loop started.** A line that needs what a call changes waits until that call is done. Every other line runs at once.
  A call that can't end, like a server whose flag nothing sets once the server is made, is never waited for: the line reads what is there now. `server.close()` runs at once, so you can stop a call that waits for it.
- **Two calls next to each other run at the same time, unless one changes what the other needs.** `writer.write(letter)` and then
  `reader.read(letter)`: the reader begins when the writer is done, and the frames go on meanwhile. `keeper.keep(letter)` and then `eraser.erase(letter)`: the keeper still
  gets the old text. Two calls that share nothing, or only read the same thing, overlap.
  Nothing waits for a call that runs until you tell it to stop, and a server and a client of one frame never wait for each other.
- **What follows still sees what it needs.** `save()` and then `load()` means that the load sees the save, and what a call answers or was handed is finished
  when you read it: `store.begin(job)` and then `job.loans.count`. The caller can be any function of any object. The lines that need the wait move to a later
  frame together with it. Where they can't, because they answer something or set a name made before the wait, the wait stops the frame after all. Two
  that only read files never wait for each other. As soon as one of them writes, moves or removes a file or a folder, they do.
- **The loop itself looks again each frame.** After `report.fetch()` in the body of the loop, the loop's own lines run on and see the text in a later frame, as in
  the first example. Only a line that reads what the call was handed waits for it. In a function the loop calls, such as `step()`, every line after the call
  that needs what it changes does. It makes no difference if `step()` makes the call itself or calls `start()`, which does.
- **No change is lost.** If you read a value before the wait and write it back after, as in `var seen = count`, a wait, `count = seen + 1`, a frame could
  change it in between. So this waits in place too. Read it again after the wait, and it doesn't have to.
- **A crash in it** stops the program, as anywhere.

The compiler decides this for each wait. `--optimization-report` lists those that hold the frame, and why.

## The REPL answers at the waits

With `--repl-port`, you can send a line of Spite to a program while it runs ([repl.md](repl.md)). The line runs when the program waits, so it never sees
something half done. This program loops until someone tells it to stop:

```gdscript title=frame_loop/frame_loop.spite entry
uses console = Console()
uses program = Program()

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

```text
$ spite --repl-port=4000 --eval="running"
{"ok":true,"value":"true","type":"Boolean"}

$ spite --repl-port=4000 --eval="running = false"
{"ok":true,"value":"","type":""}
```

A program that never waits is reached as well. In such a build it looks for a line at the end of each pass of a loop:

```gdscript title=busy_loop/busy_loop.spite entry
uses console = Console()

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
$ spite --repl-port=4000 --eval="running = false"
{"ok":true,"value":"","type":""}
```

## What it costs

A program carries only what it uses:

| The program | Has |
|---|---|
| does everything in order | nothing of all this. A wait is a plain call to the system |
| waits while something else can go on | the functions that wait a second time, in a form that can be left and entered again, and a few helper threads |
| runs calls or loops on several threads | a pool of threads |
| was built for the REPL or for hot reload | a short check at the end of each pass of a loop |

Counting references needs a slower form where several threads count at once. It is used only for the objects that this concerns.

---

Next: [Standard library](standard_library.md), the classes every program can name, and what each one does.
