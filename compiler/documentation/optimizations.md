# Optimisations

What the compiler does on its own to make a program faster or smaller, worked out while compiling. Each section
says what the optimisation does, when it applies, when it does not, what a program can observe of it, and shows a
small program. None of them changes what a program prints, returns or crashes with: only its time and its memory.

Not every optimisation here helps every program, and none has to. They are a collection of techniques, and the
compiler applies each one where it finds the case it was made for. It finds that case by what the program does, never
by the name of a class, and it looks while compiling, so a program without the case pays nothing. Which technique helps
which program, with measured times, is on [a page of its own](techniques.md).

## A function does not count its own parameters

A function's parameters are held by its caller for the whole call, so the function does not count them: it reads
them as they are and lets nothing go when it returns. The caller holds what it passes: a name of its own (a local
or a parameter), `this`, a singleton, or an object it has just made and lets go after the call.

**When it applies:** to every parameter the function never assigns. A function that writes `parameter = other`
counts that parameter, since the assignment lets go of what it held. A function that runs as a step of
[frame work](architecture.md#what-the-compiler-writes-itself) (one that can wait) counts its parameters too, since its frame outlives the call that started it.

**What the caller counts instead:** an argument or a receiver read from a place the call may assign (an attribute
the callee, or anything it calls, writes; a list slot; a back reference; the answer of a wait) is counted by the
caller before the call and let go after it, so the call cannot free it under the callee
([An attribute a call cannot assign is passed without counting](#an-attribute-a-call-cannot-assign-is-passed-without-counting)).

**What a program can observe:** nothing but time. `dispose_foreign_resources()` runs at the same moment as before, since the count a
call made was never the last one.

```gdscript piece
func Naive() {
    var rows = List<Integer>()
    rows.append(3)
    var total = first_of(rows, 0)
}

func first_of(rows: List<Integer>, at: Integer): Integer {
    return second_of(rows, at)
}

func second_of(rows: List<Integer>, at: Integer): Integer {
    var found = rows[at]
    crash found != null
    return found
}
```

Neither `first_of` nor `second_of` counts `rows`: `Naive` holds it in a local for both calls.

## An attribute a call cannot assign is passed without counting

An argument or a receiver that is an attribute, or a path of attributes (`settings.limits`), is passed as it is
when nothing the call can run assigns any attribute along the path: the object that holds it holds it for the whole
call. The compiler works out, for every function, the attributes it assigns and the functions it calls, and follows
the calls to the end, so the question is answered for everything the call can reach.

**When it does not apply:** when the call, or anything it reaches, assigns an attribute on the path, assigns one
of that name through a shape, calls a function value whose function may (any function the program takes as a value
counts), runs a `dispose_foreign_resources()` that may (a `dispose_foreign_resources()` can run wherever a count is let go, so every `dispose_foreign_resources()` counts), waits
(`Program.sleep`, a join, a blocking read, where other work runs), or hands a function to C that may call it back.
Then the caller counts the argument for the call. A path through a back reference is always counted.

**What a program can observe:** nothing but time.

```gdscript piece
var readings = List<Integer>()
var settings = Settings()

func measure(at: Integer): Integer {
    return reading_at(readings, at) + offset_of(settings.limits)
}
```

`reading_at` and `offset_of` assign neither `readings`, `settings` nor `Settings.limits`, so both are passed
uncounted. Ten million calls of `measure` went from 0.35 s to 0.22 s.

What each call may assign is found by the high pass `high_optimization_passes/call_assignments`, which records it
for the lowering.

## What a call only works with goes at its end

An attribute that every call from outside its object writes before it reads is only that call's working memory: no
later call can see what it held. The object lets go of it when such a call ends, at each of its returns, in a release
build. A pass that keeps the program it works on in an attribute, and the table a reader is handed for one read, are
let go once the call is over instead of when the next call replaces them or the object goes.

The compiler looks at every function of the class that a call from outside can start: one called on another object,
a constructor, one taken as a function value that may be kept or called later, and one a `type` may call. A function
only called on `this`, or handed as a function value to a call that only calls it while it runs (`items.each(note)`),
runs inside such a call. So does a function only called back through a helper the class made with itself
(`var walking = Walk(this)`, whose `pass.visit()` calls back), when the helper keeps that link from its constructor on,
every helper of its class is made that way, and neither the helper nor its maker hands it on. Each way through a function is followed in order, into the functions it calls on `this` and
the ones it hands to such a call, and the attribute qualifies when no way reads it before a write. After a call that
may start another such call on any object of the class (the compiler follows the calls, a `type` and every function
value that may reach one), the attribute counts as not written again, since that call may have let go of it. A call
through a `type` is matched to the classes that fill that `type`, so a `visit` of another class that no `type` call
can reach does not count as one.

**When it does not apply:** when something outside the class reads or writes the attribute, a `type` the class fills
has a member of its name, the class has a `dispose_foreign_resources()`, what the attribute holds can reach one (through its attributes at
any depth, the classes that fill a `type` it holds, or a function value, when any class whose function is taken as a
value can reach one: the moment a `dispose_foreign_resources()` runs stays where the program put it), the
class is copied, waits, is counted by another thread, is a singleton, a template or the program's own class, or the
attribute is held in its object, lent or a link back. A call that answers its own object, a constructor and the
defaults let nothing go. A debug build lets nothing go.

**What a program can observe:** nothing but its memory: `Program.live_bytes()` is lower after the call.

```gdscript piece
var table = Table(0)
var total = 0

func read(given: Table): Integer {
    table = given
    total = 0
    table.rows.each(add_a_row)
    return total
}
```

`read` writes `table` before anything reads it, and `add_a_row` only runs inside `each`, so a table of 100,000 rows
is let go when `read` returns. A pass that walks with `Rewriting(this)` lets go of the program it rewrote when `optimized`
returns, although the rewriting calls it back for every value.

Which attributes go is found by the high pass `high_optimization_passes/working_memory`, last of the high passes,
which records them on each function that lets them go; the lowering empties them before the function releases its
own names (`lowering/working_memory.spite`). Checked by tests/memory/what_a_call_works_with_goes_at_its_end.

## A name holding an item or an attribute is not counted

`var held = this.part`, `var point = points[position]`, or a list's own
`var held = _read_value(index)`, does not count `held` when nothing after it in its block can write the slot it
came from: no assignment of an attribute on its path and no call that may
write one, no write into a list of that class (`_write_value`, `_forget_value`) and no call that may make one. The
name is then read as it is and let go of nothing when its block ends. This is what makes a list's templates
(`contains`, `index_of`, `join`, `copy`, and the others handed a function that cannot write the list) read their
items without counting them, and a loop that reads `var point = points[position]` and only reads its attributes
neither counts nor lets go of each point (`objects_of_one_class_sit_together`: 94 ms before, 64 ms after;
`report_over_records`: 866 ms before, 517 ms after).

An item that may be missing (`var card = cards[place]`, before `if card`) is held the same way: the item inside the list,
nothing outside it (`tests/optimizing/an_item_that_may_be_missing_is_held_uncounted`). It is counted in a
build that swaps code, in a function that waits, and in a program into which a C library calls from threads of its own, but
for the functions that [share their singleton's lock](#a-function-that-changes-nothing-shares-its-singletons-lock): another
thread could empty the list while the item is in use.

A write into another list of the same class doesn't count when [the two lists never
meet](proofs.md#an-item-held-while-another-list-is-written): `var card = hand[index]` stays uncounted across a call that
puts a new card in `discard`.

**When it does not apply:** when the name is assigned again anywhere in the function, when what it came from is
itself a name that is assigned again, when anything after it in the block may write the slot (by the same rules as
the [attribute passed to a call](#an-attribute-a-call-cannot-assign-is-passed-without-counting)), or in a step of
frame work. Then the name counts what it holds.

An `append` (to this list or any other list of its class) is not such a write: it fills the empty slot past the
end, so it never replaces or lets go of an item a name holds. A loop that reads `var item = items[index]` and
appends to another list of the same class, as `deep_copy()` does when it copies a list into a new one, holds each
item without counting it. Only where the list holds its objects inside its storage (see [a list's objects sit
inside its storage](#a-lists-objects-sit-inside-its-storage)) does an append count as a write, since growing the
storage moves the slot the name points into.

**What a program can observe:** nothing but time.

```gdscript piece
func contains(value: $element_type): Boolean {
    var index = 0
    while index < _length {
        var held = _read_value(index)
        if held == value {
            return true
        }
        index = index + 1
    }
    return false
}
```

## An item a call cannot let go is passed without counting

`buckets[customer].append(order)`, after a `crash buckets[customer]` that proves the read, passes the bucket to
`append` as it is in its slot, with no count taken and none let go, when nothing the call can run writes an item of a
list of that class (`_write_value` or `_forget_value` on it, followed through every call, and every `dispose_foreign_resources()`), the
list itself is a steady path (a name, `this`, a singleton or attributes no call assigns), and the index and the
call's arguments are plain reads or sums, products and the like of them, such as `at * 2`: the slot holds the item for the whole call.

The same holds for an item passed as an argument: `length_of(tracks[at])`, after `crash tracks[at]`, passes the
track as it is in its slot when the call cannot write an item of a list of that class, the list is a steady path,
and nothing read after it for the same call can write one.

What is reached through an item stays in place too: `tracks[at].name == wanted` compares the text where the track holds
it, and `tracks[at].marks[other]` reads the number out of the inner list, with neither the track nor its text nor its
list counted. The call may then not assign the attributes on the way either.

An item written into a row made for the call, as in `worth({left: lefts[at], right: rights[at]}, depth)`, [isn't counted
either](proofs.md#a-row-made-for-a-call-borrows-its-items).

A list's own `deep_copy()` passes each item to its copy in this way, so an item only the list holds has one holder there too
([why that matters](proofs.md#an-object-with-one-holder-is-copied-without-the-table)).

**When it does not apply:** to an item read without its `crash` (the read may be missing), to a call that may write
a list of that class or reach a `dispose_foreign_resources()` that does, to an argument after it that may, to a call through a function
value unless the flow of the whole program says [which functions reach it](#a-call-through-one-of-two-functions-tests-which-it-is) and
none of them may, and in a function that waits. The item is then counted for the call as before.

**What a program can observe:** nothing but time.

## Storing an object into a list counts it only when it changes the slot

Writing an object into a list's slot compares it with what the slot holds. When it is the same object, nothing is
counted and nothing is written; otherwise the new object is counted and the old one let go, as before.

**When it applies:** to every write of an object, a union, a shape or a function value into a `List`
slot.

**What a program can observe:** nothing but time.

```gdscript piece
var held = names[at]
crash held
names[at] = held
```

Ten million such write-backs went from 0.36 s to 0.23 s.

## Defaults the constructor replaces are never made

`var values = List<Integer>()` written beside a constructor that sets `values = List<Integer>()` itself made the
default list and freed it at once. Every constructor starts with the class's defaults
([classes_and_files.md](../../documentation/classes_and_files.md#defaults-run-first-in-every-constructor)); a constructor
that assigns an attribute before anything can read it has that default taken out of the ones it starts with, so the
default is never made.

**When it applies:** to an attribute the constructor assigns in its own body, outside any `if` or loop, before
any statement that reads it or that names `this` other than to assign or read an attribute (a call on `this`, or
`this` passed on). The default left out must be quiet: a constant, a text, or an object whose making calls nothing
the compiler cannot see the end of, cannot stop the program (a check on its arguments that the constants given to it
decide is followed), and whose class has no `dispose_foreign_resources()`. A making that reads only what is left out with it only touches
objects it made itself, so it may write through their attributes (`state.symbols = starting_symbols`); an append to
a list of its own is followed through the list's own code by the
[run below](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet), with no rule of its own.

A default may read an attribute that is left out with it: `var writing = Writing(state)` beside `var state = State()`
goes when the constructor replaces both. Each constructor's left-out defaults count when the compiler asks whether
making that class is quiet, so a tier of objects that each hold the next, and each replace what they hold, makes
nothing it replaces at any depth. The compiler asks again until nothing more can be left out.

The answer for a class depends only on the class and what its making reaches, never on the order the classes are
asked in or on another class's question: a function refused only because the question already runs it (a recursion)
is refused for that question alone, and asked afresh by the next one (mortaro/spite#783). Two identical classes in
one program both get their copy of the defaults (tests/memory/identical_classes_both_leave_out_replaced_defaults).

**A singleton a default uses first:** making a singleton can be seen, so a default left out still uses every
singleton it would have used, in the same order and at the same place among the other defaults: its object is not
made, and the singleton's first use stays. The default is not quiet at all if it holds on to the singleton in any
other way than an attribute of the object it makes (a local, an argument, a union), reads anything of the
singleton, calls it, or uses it only on one side of an `if`.

**When it does not apply:**

- an attribute that stays reads it: a later default that reads an attribute whose own default is left out keeps both;
- it reads an attribute that stays, or a left-out attribute that holds one, unless the constructors of its makings
  only keep what they are given (each statement stores into the new object, with no call and no write through what
  it is handed), and the constructor reaches it having run only plain writes, touching nothing that stays:
  `var values = Values(context)` goes beside a `context` that stays when `Values` only stores it. Holding what stays
  is carried along a chain: `var writer = Writer(keeper)` stays when `keeper` holds a kept object and `Writer` could
  change it. The plain writes keep the moment a `dispose_foreign_resources()` runs where it was: what a left-out default held is still
  held by what stays until the constructor replaces that default;
- the class's defaults name `this`, or write anything but an attribute of `this`: the class is made from all of its
  defaults. The defaults are given in the order their reads need
  ([classes_and_files.md](../../documentation/classes_and_files.md#defaults-are-given-in-the-order-their-reads-need)), so none
  reads an attribute before its default is written;
- a singleton is written, called or passed on anywhere in the making, which is a change the rest of the program can
  see; output, a foreign call, a wait, a loop, arithmetic and a check the constants do not decide are not quiet either
  (the [run below](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet) follows more of these);
- the constructor returns first or names `this` before it assigns the attribute.

**What a program can observe:** fewer allocations. A default left out is not made, so nothing it would have made
is ever counted, dropped or freed.

```gdscript piece
var counts = Counts()

func Holder(start: Integer) {
    counts = Counts()
    counts.add(start)
}
```

`Holder(start)` never makes the default `Counts`. Three million objects with a list and a text as defaults went from
3.1 s to 1.5 s; such simple defaults are now [taken out of the file itself](fixes.md#a-default-the-constructor-replaces-is-removed).

```gdscript piece
var state = State()
var writing = Writing(state)
var reading = Reading(state)

func Concern(starting_state: State) {
    state = starting_state
    writing = Writing(starting_state)
    reading = Reading(starting_state)
}
```

`Concern(state)` makes one object, however many concerns hold the next: its constructor's makings are all it runs.
A compiler split this way (#302) went from 17.5 s to 0.56 s to check `tests/enums/enum_reflection`, against 0.62 s for the
same compiler before the split, and the compiler as it stands from 0.70 s to 0.52 s, since `Values(context)`, made
all over its builder, no longer makes another `Context`.

A copy written by the compiler (`copy()` and `deep_copy()` of a class that has none of its own) assigns every attribute
itself, so it makes its object with no defaults at all, also when it copies a graph through a table: copying an `Order`
whose defaults make a `Customer` and a `List<Line>` makes neither
(`a_deep_copy_is_written_per_class_with_a_table_only_where_a_graph_needs_one`: 37 ms before, 22 ms after).

The trimmed defaults are decided by the high pass `high_optimization_passes/replaced_defaults`, which records them
for the lowering.

A build that swaps code (`--hot-reload`, `--repl`) leaves them out the same way, except that no making leaves out a
default by what the code after it writes. It asks again on every reload
([hot_reload.md](hot_reload.md#a-reload-asks-again-which-defaults-a-constructor-leaves-out), mortaro/spite#802).

## A call to itself that ends a function is a loop

A function whose last act is to call itself on the same object needs nothing of its own any more, so the call is a jump
to its start:

```gdscript piece
func sum_down(left: Long, total: Long): Long {
    if left <= 0 {
        return total
    }
    return sum_down(left - 1, total + left)
}
```

The pass `high_optimization_passes/last_calls` writes the body as a loop before every other high pass, so they see an
ordinary loop: `while left > 0`, with `total = total + left` and then `left = left - 1` in it, and `return total` after it. A function
that doesn't start with such a way out gets a loop that only its own `return`s leave.

- **How the arguments are handed on**: in their order, each straight to its parameter, unless an argument after it reads
  that parameter: then it is worked out into a name of its own (`handed$on1`) and given to the parameter after the
  others. An argument that can neither stop the program nor do anything (a name, a constant, or a step by one that the
  loop's condition proves to fit, `index + 1` under `index < count`) is handed on after all the others, so it needs no
  name of its own. That way `return sum_from(index + 1, count, total + index)` becomes `total = total + index` and then
  `index = index + 1`, the loop a person writes, and the passes for loops find it: a walk over a list's positions
  [runs in bands](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands) and a sum
  [is kept in lanes](#a-sum-over-a-loop-is-kept-in-lanes) as when it was written as a `while`.
- **Where the call stands**: in a `return`, or as the last thing of a function that answers nothing; at the end of any
  branch, as long as nothing the function still does comes after it. What stands behind an `if` whose other branch
  leaves moves into the branch that goes on.
- **It stays a call** when an object that a `dispose_foreign_resources()` cleans up, or something that holds one, is made in the function or
  handed on: the loop would let it go before the next round, and the call only after it. `HeldDrops` says which types
  may hold one. A list of a `type` may hold any class that fits it, so a function that prints stays a call for now. It stays one too when a list that stands in the frame is handed on, since the next round writes its own
  there, when it is called on another object, and in a build that swaps functions while they run, since the next call
  must reach the new one.
- **What a crash shows**: the rounds share one frame, so a report names the function once and has no `repeated=` for
  them. How many rounds there were isn't kept, since counting them would cost each round.
- **Checked by**: tests/optimizing/a_last_call_to_itself_is_a_loop, and for the passes that find the loop
  `test_a_last_call_is_a_loop_the_loop_passes_find` in tests/optimizing.

## A making that runs to its end on what it makes is quiet

```gdscript piece
var no_program = Model.ProgramModel()
var no_placing = HighIntermediaryRepresentation.Layout.Packed()
var layout = HighIntermediaryRepresentation.Layout(no_program, no_placing)

func Layout(starting_program: Model.ProgramModel, starting_placing: ClassPlacing) {
    program = starting_program
    placing = starting_placing
    offsets["Spite.FunctionValue.address"] = 16
    program.order.each(note_the_back_references)
    placing.seed_the_class_ids(this)
}
```

`Layout(no_program, no_placing)` loops, writes a dictionary and calls through a `type`, so the rules
[above](#defaults-the-constructor-replaces-are-never-made) cannot call it quiet. But the program it is handed is one
its own defaults just made: its lists are empty, so every loop stops before its first turn, and the placing is a
`Packed` it made, so the call through `ClassPlacing` runs `Packed.seed_the_class_ids`, which does nothing. When a default left out is not quiet by those rules, the compiler runs its making
while compiling, on what the making itself makes ([the proof](proofs.md#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing)):
numbers, `null`, text constants and the objects it makes are known, everything else (a decimal, a parameter of the
class whose default it is, an object handed in) is not. The run knows what the functions without a body do that a list or
a `Buffer` grows by (`closed/intrinsics.spite`): one it doesn't know ends it, so a new one is added there too, or no
list literal is quiet any more. If the run reaches its end, the default is quiet and goes. Every `FunctionLowering`
the lowering makes (one per lowered piece of code) replaced a `FunctionLoweringState` whose defaults made a whole
`ProgramModel`, `Layout` and `LoweredProgram`; it now makes none, and `tests/enums/enum_reflection` builds in 1.22 s instead
of 1.79 s (median of 10, #326).

**When it applies:** to a default the constructor replaces, or one nothing reads, whose making
`high_optimization_passes/replaced_defaults` asks about. The run follows calls into the functions of the objects it
made (a call through a `type` on one of them runs the function of the class it holds, mortaro/spite#864), `if`s and loops whose conditions it knows, and the standard library's own code for lists, dictionaries and
buffers like any other code, so a program's own class built on a `Buffer` is followed the same way. It knows a text
constant as the `String` the lowering writes for it (its length and its bytes, never written to), and each compiler
intrinsic that code meets by what the lowering makes of it, written once in
`low_intermediary_representation/lowering/meanings.spite` and worked out by the machine's own arithmetic
(`low_intermediary_representation/numbers.spite`): a buffer's typed reads and writes over the bytes it holds,
`_resize_room` as a real resize, `_copy_bytes` ([a run of bytes copied at once](#bytes-are-copied-in-one-block)) byte by byte up to 512 of them, a list's `_item_size`, `_read_value`, `_write_value` and `_forget_value`, `_key_bits`,
the bit operations and wrapping arithmetic of whole numbers (unsigned ones compared unsigned), and a narrowing by the
bounds the lowering checks. A function of a whole number it knows runs as well, such as the one that writes an `Integer` as text. No class is
named: `List.append` and `Dictionary.set_at` run their own code.

**A default that reads settings:** what a singleton holds while the program runs is not known, but reading it changes
nothing, so a making may decide by it:

```gdscript piece
var settings = Choices()

var steps = 0
var is_quick: Boolean

func Plan() {
    is_quick = settings.asks_again and settings.system != "linux"
    if settings.port > 10 {
        steps = 2
    }
}
```

At a condition the run does not know it follows every way the program could take, so `Plan()` is quiet whichever way
that is, and a helper whose defaults make a `Context` that holds a `Plan` makes neither. A function called on a
singleton, or on anything else the run did not make, is followed too: reading is quiet, and its first write gives the
run up. A loop with a condition the run does not know is followed when it counts to its end: its condition compares a
whole number with something the loop leaves alone, and every turn adds a constant to that number.

**When it does not apply:** the run gives up, and the default is made as written, at anything it cannot follow: a loop
that does not count to its end, a write on an object it did not make, a write into a text constant, a `crash` or
a stop it may reach, a singleton first used on only some of the ways, a conversion or arithmetic that could stop the program, an intrinsic with no meaning written (a
foreign call, the system, a wait, a function value's bits), a function value called, a class with a `dispose_foreign_resources()`, a
singleton called or made with arguments, more than 100000 steps or 48 calls deep. A singleton the making
uses first keeps that first use, as above. A `fallback` the run takes is followed (its quiet record of the
taken fallback is not output), so a making left out leaves no line in the trail of taken fallbacks a crash report
prints.

**What a program can observe:** fewer allocations and less time. The run is the making's own work, so leaving it out
leaves out nothing but that work.

## A default handed another left-out default runs on it

```gdscript piece
var no_functions = List<HighFunction>()
var facts = Facts(no_functions)

func Study(starting_facts: Facts) {
    facts = starting_facts
}
```

`Facts` loops over the list it is handed, so its making is only quiet when it can be
[run](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet), and the run doesn't know what `this.no_functions`
holds. But `no_functions` is left out with `facts`: it is a list this class's own defaults make, and nothing else ever
sees it. So the compiler gives the run an object of its own, writes the defaults left out so far into it, in their
order, and then runs the making on that (`Closed.Makings.runs_to_its_end_after`). `Study(facts)` makes one object.

**When it applies:** to a default the constructor replaces, or one nothing reads, whose making is handed an attribute of
its own class and cannot be run without it. If one of the defaults before it cannot be run, neither is this one. When a
default it reads turns out to stay, because something that stays reads it too, this one is judged again as any default
that reads what stays, so a making that could change it stays as well.

**What a program can observe:** fewer allocations and less time (mortaro/spite#960,
`tests/memory/a_default_handed_a_left_out_default_is_never_made`).

## A default only left-out defaults read is never made

```gdscript piece
var no_program = Model.ProgramModel()
var no_resolver = Resolver(no_program)
var context = Context(no_program, no_resolver)

func Fitting(starting_context: Context) {
    context = starting_context
}
```

The constructor replaces `context`, so [its default goes](#defaults-the-constructor-replaces-are-never-made), but it
never assigns `no_program` or `no_resolver`, whose only reader was that default. Nothing can tell those two were made,
so they go with it: `Fitting(context)` makes one object. The compiler split into concerns held this way (#301) made
84,692 symbol tables to check `tests/enums/enum_reflection`, one more set per concern it made; it now makes 283, and checks
it in 12% less time than before the split, and builds it in 3% less.

**When it applies:** to an attribute no built function reads or writes, other than the defaults of its own class
reading it through `this`, whose default is quiet by the rules above and reads only what is left out with it, when
every default that reads it is left out by that constructor. Its slot stays and holds null, which nothing reads and
letting go of the object skips. A build that swaps code leaves it out too, and a reload that starts
reading it makes it in every live object first ([hot_reload.md](hot_reload.md#a-reload-makes-a-default-it-reads-again)).

**When it does not apply:**

- any other read or write of it, a `copy()`, a walk over the class's attributes or a read through another object
  included, or a default that stays reading it (for that constructor: another constructor may make it);
- it is the name of a member of any shape, since a read through a shape or a struct handed to a foreign call does not
  name the class;
- the classes whose layout others rely on (`Buffer`, `String`, `ForeignCallback`, `Spite.*`) and the attributes the
  lowering reads by name.

**What a program can observe:** fewer allocations and time. A default that prints, writes through what it reads, can
crash or holds a `dispose_foreign_resources()` is not quiet, so it stays and runs in order; a singleton it uses first is still used there.

## A default replaced right after its making is never made

```gdscript piece
func built(): Panel {
    var panel = Panel()
    panel.title = "outer"
    var note = Note()
    note.content = "first"
    panel.children = [note]
    return panel
}
```

`Panel` declares `var children = List<Component>()`, and `built` replaces it before anything reads it, so the panel is
made with a copy of its defaults that leaves `children` out: the default list is never made. A tag
(`<Panel><Note /></Panel>`) is written this way, so every tag with children made a list and dropped it at once:
`tests/memory/jsx_nested_tags_set_children` went from 1337 allocations to 833.

**When it applies:** to a local declared with a making (`var panel = Panel()`), for each attribute assigned on it
(`panel.children = ...`) in the statements right after, in the same block, before any statement that reads the
local. A statement in between may declare, assign and call anything that does not name the local: until the local
is read, nothing else holds the object, so nothing else can read its attributes. Its constructor, if it has one,
must not read the attribute or name `this` other than to assign or read an attribute; the making then calls a copy of the
constructor whose defaults leave the attribute out. The default left out follows
the [rules of a default the constructor replaces](#defaults-the-constructor-replaces-are-never-made): it is quiet,
no default that stays reads it, and a singleton it uses first is still used there.

**When it does not apply:** an `if`, a loop, a `return` or a `crash` before the assignment, a statement that reads
the local (passing it, calling it, reading any attribute of it) or assigns it, an assignment whose value reads the
local, a singleton, a class whose layout others rely on (`Buffer`, `String`, `ForeignCallback`, `Spite.*`), a
making that leaves out nothing more than its constructor already does, and a build that swaps code (`--hot-reload`,
`--repl`), where the making's code would rest on what its constructor's body reads; what each constructor leaves out
still goes there ([hot_reload.md](hot_reload.md#a-reload-asks-again-which-defaults-a-constructor-leaves-out)).

**A constructor that waits keeps all its defaults.** In a frame loop a call that waits runs in steps, and a trimmed copy has
none: with it, nothing else would go on while the constructor sleeps or reads a file. `waits_inside` in
`high_optimization_passes/replaced_defaults/pass.spite` asks for exactly the constructors that run in steps, or that wait
themselves. A wait in any other place stops nothing: work that was started is finished right after the frame loop, and a
function that holds a singleton's lock runs nothing beside its wait. The copy is lowered with the same knowledge of locks and
waits as the constructor it stands for, so it takes the lock of a singleton it writes from outside.

**What a program can observe:** fewer allocations. Each such making runs its own trimmed copy of the defaults (of the
constructor, when it has one), shared by every making that leaves out the same attributes.

## A default waits for the branch that may replace it

```gdscript piece
func read(tags: Tags?): Node {
    var node = Node()
    if tags {
        node.tags = tags
    }
    return node
}
```

`Node` declares `var tags = Tags()`, and the function replaces it when it was given something. The default is now made in the
`else` the compiler adds, so it is made once or not at all. Reading an object from `Json` is written this way: one question for each
attribute, "is its name there?". Reading a node with an object in it a thousand times made that object two thousand times
(tests/memory/a_default_waits_for_the_branch_that_may_replace_it).

**When it applies:** to a local declared with a making without a constructor of its own, and an attribute written in an `if` without `else`, in
the same block, when nothing before it and nothing else in the `if` names the local. The default must make an object, and must
be one that [a write right after the making](#a-default-replaced-right-after-its-making-is-never-made) could leave out: a default that
prints, counts or does anything else that can be seen runs once, where it always did. A plain write further down counts too, also after
an `if` that returns: the object is let go with an empty slot, as if the default had been let go before.

**When it does not apply:** the default reads another attribute, its class has a `dispose_foreign_resources()`, the local's class has a `dispose_foreign_resources()` (it could
ask for the attribute), the `if` has an `else`, or the local is named anywhere before. At most 64 statements in a row that don't name the
local are passed over.

**What a program can observe:** fewer allocations. The passes are in `high_optimization_passes/replaced_defaults` (`late_defaults`).

## A receiver nothing reads is made without its defaults

A cast constructor or a preset constructor is called on an object of its class that the compiler makes for the call and nobody else
sees: `call.arguments["text"] = text` crosses into a `DynamicLibrary.CString` through `CString(from: String)`, so every
foreign call handed a text made a `CString` for the cast constructor to run on, ran its defaults (`_text = ""`) and let it go
at once. When the function called never names `this` (no read or write of its attributes, no call on it, no `this`
handed on), nothing reads what the defaults wrote, so the object is made with a copy of its defaults that leaves out
every one that is quiet, by the [rules of a default the constructor
replaces](#defaults-the-constructor-replaces-are-never-made). Where every default is quiet, nothing is left to run and
the object is [never made](#a-receiver-nothing-reads-is-never-made).

**When it applies:** to the object a cast constructor or a preset constructor is called on, when the built function names no `this`,
in a build that does not swap code; the defaults left out are the quiet ones, a singleton they use first is still used
there (`high_optimization_passes/replaced_defaults/unread_receivers.spite`).

**When it does not apply:** a cast constructor that reads an attribute of its class (`console.print(label)` in
`Meters(from: String)`) reads the defaults, so its object is made with all of them; a default that is not quiet stays;
a class with a `dispose_foreign_resources()`, which runs when the object is let go and may read any of them; a singleton, a class whose layout others rely on (`Buffer`, `String`, `ForeignCallback`, `Spite.*`), and a build that
swaps code (`--hot-reload`, `--repl`), which makes it as written.

**What a program can observe:** fewer allocations under `--debug-memory`: a foreign call handed a text makes no
`CString` (mortaro/spite#837).

## A receiver nothing reads is never made

Where the function called names no `this` and making its receiver does nothing anybody could see, the call is given no
object at all: there is nothing to allocate, count or let go. `var text: String = 42` runs `String(from: Integer)` on
such a receiver, and making it cost an object for every cast wherever the
[placement](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) could not put it in the frame.

**When it applies:** to a receiver of the [section above](#a-receiver-nothing-reads-is-made-without-its-defaults) whose
defaults are all quiet and use no singleton first, when the function has a body, is called at once and finishes without
waiting (`high_optimization_passes/replaced_defaults/unread_receivers.spite`). A cast constructor the compiler wrote itself, such as
the two between an [enum](../../documentation/values_and_types.md#enums) and its text, names no `this` in any program, so its
call is written without a receiver from the start, in every build (`Values.receiver_of_a_conversion`).

**When it does not apply:** a call that runs as work of its own, a function that may wait, and a function without a
body keep their receiver, as something other than the call may hold it; so does a class with a `dispose_foreign_resources()` and every
other case the section above leaves alone.

**What a program can observe:** fewer allocations under `--debug-memory` (mortaro/spite#1184).

## An object replaced before anyone reads it is never made

```gdscript piece
func shown(count: Integer): String {
    var label = Label("{count} names")
    label = Label("{count} of them")
    return label.name
}
```

The first `Label` is made, given its text and let go by the next line, and nothing ever reads it. So it isn't made. The text it was given
is still worked out, as it may do something. An object that only holds numbers was already left out
[in the machine code](#an-object-let-go-before-anything-reads-it-is-never-made); this does the same for one that holds texts, lists
and other objects, with everything its class makes for itself
(tests/memory/an_object_replaced_before_anyone_reads_it_is_never_made).

**When it applies:** to a local declared with a making and given another value further down in the same block, when no line in between
names it and the new value doesn't read it. The new value is asked the same, so of three makings given to one name in a row only the last
is made. Its defaults and its constructor must be quiet, by the
[rules of a default the constructor replaces](#defaults-the-constructor-replaces-are-never-made): they print nothing, count nothing,
call nothing that could be seen and can't stop the program. What the constructor was handed is still worked out, in the same order.

**When it does not apply:** the local is read, called or handed on first; it gets its new value only inside an `if` or a loop; the
constructor changes what it was handed; the class is a singleton or one whose layout others rely on; and a class that holds, at any depth, something
with a `dispose_foreign_resources()`, a `type`, a function or a handle, since that would be let go earlier. At most 64 statements in between are passed over.

**What a program can observe:** fewer allocations. The pass is `high_optimization_passes/replaced_defaults`
(`overwritten_locals`).

## A deep copy is written per class, with a table only where a graph needs one

The builder writes each class's `copy()` and `deep_copy()` (`high_intermediary_representation/building/copying.spite`)
when the class declares none: a new object made with no defaults, and every attribute assigned from the original,
through its own class's `deep_copy()` for an object, a union or a shape, and as it is for a number, a `String` or a
singleton. A copy keeps the original's shape (D2545), so a class copies through a table (`Spite.CopyTable`), made
for that call, which remembers every object copied, unless [the proof](proofs.md#a-deep-copy-copies-a-graph-with-its-shape)
shows nothing its copy reaches can be reached twice; such a class's copy is a plain sequence of copies and stores,
with no table, no lookup and nothing remembered.

```gdscript piece
var id = 0
var customer = Customer("", 0)
var lines = List<Line>()
```

`order.deep_copy()` copies the customer and the lines through their own functions, with no table at the `Order`,
since nothing an `Order` holds leads back to it and nothing a `Customer` reaches is a `Line` or a `List<Line>`.
The lines themselves go through one table, since two of them can be one object.

**When it does not apply:** a class that declares its own `deep_copy()` is copied through it. **What a program can
observe:** nothing but time and allocations: the copy is what [the rule](https://github.com/mortaro/spite/blob/master/documentation/memory.md) says.

## A deep copy nothing changes is the original

A copy is worth making only if something tells it from the original: a write to one that the other must not see,
or a question about which object it is. Where the proof [a copy nothing changes is the
original](proofs.md#a-copy-nothing-changes-is-the-original) holds, `var copies = orders.deep_copy()` (or `copy()`)
makes nothing: the high pass `high_optimization_passes/shared_copies` declares `copies` from `orders` itself, so it
is the original counted once more, let go at the end of its block like any name. The functions that would have made
the copy then go with [what only a replaced call reached](#a-function-only-a-replaced-call-reached-is-not-compiled),
so a list whose objects nothing else hands out still holds them [inside its storage](#a-lists-objects-sit-inside-its-storage).

**When it applies:** the copy is the whole value of a `var` of the copied class, made from a local, `this` or an
attribute read from one of them, by a `copy()` or `deep_copy()` the compiler writes or the library's `List` or
`Dictionary` has. From the copy to the last statement of its block that reads it, or a name given something of it, nothing writes anything but the numbers, `Boolean`s and enums in attributes of classes the
copy holds no object of (`tally.total = tally.total + copies.sum_total()`): no other attribute, no list, no bytes of
a buffer, in the statements or in any function they call (or any `dispose_foreign_resources()` a release could run), and nothing calls a
function value or a foreign function or makes a function value; a name declared before the copy is assigned only
a number, a `Boolean` or an enum, and a `return` answers only one of those, so nothing of the copy outlives it. A
copy passed on to a call is shared too, since a call that writes nothing keeps nothing. The copied classes (the
class and everything its attributes, items, keys and values hold) are the program's own or the library's `List`,
`Dictionary`, `String` and `Buffer`, have no `dispose_foreign_resources()`, hold nothing through a back reference, never lead back to
themselves, are not singletons, and nothing in the whole program asks which object one of them is (an
`===` or `!==`, or an `==` that still compares identity; a test against `null` aside)
or keys a `Dictionary` with it. An `==` through the `equals` a class is given asks only the attributes, which a shared
copy answers like the original, so it does not stop the sharing. No code on another thread
(a loop in bands, a callback handed to C) can reach one of the copied classes, so a loop in bands elsewhere changes
nothing; the program has no frame work, the function does not wait, and the build is not a development build.

**When it does not apply:** a copy that is changed, kept or answered (unless [nothing ever changes its class](#a-copy-of-a-class-nothing-changes-is-the-original)), or of a class compared by identity anywhere,
is made as written (one `===` on the class anywhere in the program keeps every copy of it, which is why
the docs ask for it as little as possible); and so is every copy in a block that writes a list, a text or an object kept in an attribute, or
a number of one of the copied classes, even to an object the copy never reaches.

**What a program can observe:** fewer allocations under `--debug-memory`, and the time: every value read through
the copy is the original's, which nothing changes while the copy lives.

```gdscript piece
var sum = 0
var round = 0
while round < 4 {
    var copies = orders.deep_copy()
    sum = sum + copies.sum_total()
    round = round + 1
}
```

No round copies the orders: `copies` is `orders`.

## A copy of a class nothing changes is the original

```gdscript piece
var made = original.copy()
kept.append(made)
```

`Crate` gets its weight and its name in its constructor, and no line of the program writes them again. So the copy in the list can't be told from the original, now or later, and the
list holds the original itself. The same goes for a copy kept in an attribute, answered by a function, or made by the `deep_copy()` of a list for each of its items.

**When it applies:** to every `copy()` of a class whose objects [nothing changes once they are made](proofs.md#a-copy-of-a-class-nothing-changes-is-the-original), and to a `deep_copy()` when that
is true of all it reaches.

**When it does not apply:** one write to such an object anywhere in the program, and every copy of the class is made as written. Then only
[a copy that is read and let go](#a-deep-copy-nothing-changes-is-the-original) costs nothing.

**What a program can observe:** fewer allocations under `--debug-memory`. 1000 copies of one crate kept in a list went from 1009 allocations to 9 (mortaro/spite#98).

**Checked by:** tests/memory/a_kept_copy_of_a_class_nothing_changes_is_the_original (allocations of the copies: 0).

## Arithmetic a range proves is not checked

A `+`, `-` or `*` on whole numbers halts when its answer does not fit its type. Where the compiler proves while
compiling that it always fits, the check is left out and the operation is one machine instruction. The proof is a
range for each operand (the proof `proofs/ranges`), the rule of
[`proofs.md#a-range-proves-arithmetic-fits`](https://github.com/mortaro/spite/blob/master/documentation/proofs.md#a-range-proves-arithmetic-fits):

- a literal is its own range; a local or a parameter of a whole-number type of at most four bytes has its type's
  range until a `var` or an assignment gives it its value's; a `Long` has no range until one is given to it;
- `count()` of a library `List` or `Dictionary`, and `length()` of a `String`, run from 0 to
  2147483647; `x % n`, `x / n`, `minimum`, `maximum`, `clamp`, `to_long` and `to_integer` are bound by their
  operands;
- a comparison narrows the local it compares inside a `while` or an `if` whose condition says so, on each side of an
  `and`, after a `fallback` or a `crash` of it, and after an `if` that leaves; `counter + c < bound` narrows `counter`
  by `bound - c` too;
- the two branches of an `if` join, and before a `while` every local its body assigns takes its type's range, except
  a counter only ever stepped up by constants: it keeps the floor it entered with and, under `counter < bound` with
  no step in a nested loop, at most the bound's largest value plus its steps;
- a total assigned once in a loop, at the top of its body, as `total = total + term` (or `total - term`, or
  `term + total`), with a term that is not the total itself, holds before that assignment its range on entering
  the loop plus between none and one fewer than the loop's passes of the term's range, and after the loop as many
  as its passes; the passes are counted by a counter the body steps once, at its top, by a constant, under
  `counter < bound`. So a `Long` total of `Integer` terms over a list's items keeps no check, since the count is an
  `Integer`.

```gdscript piece
func total(values: List<Integer>): Long {
    var sum: Long = 0
    var index = 0
    while index < values.count {
        sum = sum + values[index]
        index = index + 1
    }
    return sum
}
```

`index + 1` is written unchecked: `index` runs from 0 to 2147483646 under the loop's condition. `sum + values[index]`
is unchecked too: the loop runs at most 2147483647 passes, so before the addition `sum` holds at most 2147483646
items, each an `Integer`, which a `Long` always holds.

When it does not apply: an operand that is an attribute (but [one nothing writes](#a-named-bound-proves-what-its-number-proves)),
a list item or a call's answer has its type's range, so an operation on two of them keeps its check. A `--repl`,
`--repl-port` or `--hot-reload` build proves ranges as every build does: a range is about one function's own locals,
which no REPL command and no reload can write (a call already running finishes on the code it started in). What a moron can observe: `--inspect=low-ir` shows each check kept as a line
`check that it fits, at line N`.

## A named bound proves what its number proves

An attribute that no built function writes outside its default, whose default comes to one number while compiling
(`100`, or `_hundred * 2` when nothing writes `_hundred` either), always holds that number, so the range proof reads it as the number
([proofs.md](proofs.md#an-attribute-nothing-writes-is-read-as-its-default)). A bound given a name proves arithmetic
as the literal does:

```gdscript piece
var _hundred = 100
var _thousand = 1000

func scaled(amount: Integer): Integer {
    var floor = amount.maximum(0)
    var bounded = floor.minimum(_hundred)
    return bounded * 1000
}

func guarded(amount: Integer): Integer? {
    fallback amount < _thousand
    fallback amount > 0
    return amount * 1000
}
```

Both products are written unchecked: `bounded` runs from 0 to 100, `amount` from 1 to 999. An attribute anything
writes outside its default keeps its type's range, and so does one in a reload whose running program did not have
the same number ([proofs.md](proofs.md#a-reload-keeps-only-what-the-running-program-proved)). What a moron can observe: `--inspect=low-ir`
has no `check that it fits` line for such an operation.

## Arithmetic whose operands' bounds prove it fits is not checked

[Ranges](#arithmetic-a-range-proves-is-not-checked) are proved on the high representation, before inlining, so
arithmetic a function receives from an inlined callee (`value * 2 + 3` in `score`, given `index % 100`) is checked
again in the caller. After inlining, the proof [the range of a register](proofs.md#the-range-of-a-register) gives
every register the bounds its writes prove, and the pass `checked_ranges` reads them: a checked sum, difference or
product whose operands' bounds (at 2^31 or less on each side) prove it fits its width is not checked, since it can
never overflow.

It does not follow a register written from itself (a loop's counter, `total = total + item`), nor bounds wider than
2^31 on either operand of what it unchecks, and it never unchecks a division.

```gdscript piece
func score(value: Integer): Integer {
    return value * 2 + bonus
}
```

Inlined where `value` is `index % 100` and `bonus` is the constant 3, `value * 2` lies between -198 and 198 and the
sum between -195 and 201: neither is checked.

## A test its operands' bounds decide is answered while compiling

The same bounds answer comparisons. A comparison of two registers, each written once with known bounds, whose answer
is the same for every pair of values in them is replaced by that answer. A block's last branch on a register whose
last write in the block is a constant (directly or through copies) becomes a jump, even when the register is
written elsewhere too (a test joined with `and` writes one register twice): a
`bits_and` with 63 is never below 0, a byte read is never above 255, and a value below 10 is never equal to 20. An
unsigned comparison is answered only when neither side can be negative. A register written more than once (a loop's
counter) has no bounds here, so its tests stay; [a bound a signed test already
proved](#a-bound-a-signed-test-already-proved-is-not-tested-again) covers a loop's counter.

```gdscript piece
func digit_of(alphabet: String, group: Integer, shift: Integer): Integer {
    var value = group.shifted_right(shift).bits_and(63)
    return alphabet.byte_at(value)
}
```

`byte_at` halts on an index outside the text: here only `value < alphabet.length()` is tested, since `value >= 0`
holds for every value a mask with 63 can give.

**What a program can observe:** nothing but time; a test the bounds do not decide still runs and still halts with
the same report.

### A branch the ranges decide leaves no block behind

A branch that becomes a jump leaves the other way unreached. The bounds are settled a last time after the last jump
threading (`checked_ranges/settled_ranges`), so the pass clears the blocks that only the other way reached itself, in the
functions where it took a branch, instead of leaving them to be written into the executable: in the workbench they were
1,377 instructions in 150 functions, found by [another turn](architecture.md#another-turn-for-every-pass) of the jump
threading. Checked by tests/optimizing/a_branch_the_ranges_decide_leaves_no_block_behind.

## A proven read tests only its bounds

`values[index]` where a bound proves the read (`while index < values.count`) is a call to the list's `get_at`, which
answers a `T?`, and a test that halts when the answer is missing. For a library `List` whose items are not `T?`
(numbers, `Boolean`, enums, objects, unions, types and function values), the compiler writes the read in place instead:
one unsigned comparison of the index with the list's length, which halts the same way when the index is below 0 or the
list changed, one load of the item (two for a union that holds numbers, whose second word names its class), and for an
item that is counted the count the call's answer would have taken. In a loop whose own test proves the index, the
comparison goes too, and nothing is tested. `count()` of a library `List`, and `length()` of a `String`, is one load of its length.

```gdscript piece
func rises(values: List<Integer>, threshold: Integer): Integer {
    var count = 0
    var index = 1
    while index < values.count {
        if values[index] - values[index - 1] > threshold {
            count = count + 1
        }
        index = index + 1
    }
    return count
}
```

The loop calls nothing: `values.count` is a load, and each read is a comparison and a load.

When it does not apply: a list of `T?` items still calls `get_at`, whose answer may be missing though the index is
inside. Its bound test is left out where the loop's test already proved it, so what stays is the test the program wrote
for a missing item. A `List` whose `get_at` or `count` a program replaces by reopening the class calls the replacement.
A union, a type or a function value read this way is counted while it is used, as `get_at` counted it, and is never
borrowed as an object is: the collector [counts those moments](#a-cycle-is-freed-by-a-count-that-knows-it), so a cycle
through a function value would be let go later.
Checked by: tests/optimizing/items_of_every_kind_are_read_behind_one_test,
tests/reflection/an_item_of_every_kind_is_held_while_its_list_is_emptied,
tests/functions/a_function_value_leads_only_to_what_flows_into_it.
What a moron can observe: nothing but the time; the message of a read outside its list is the same.

## Text joined in one piece

`"{first} meets {second} at the gate."` is one join, not a chain of pairs. The compiler works out every piece
first, left to right as written, adds up their lengths (a written piece's length is known while compiling, a
hole's is read from its text, a number's is counted), makes the text once with exactly that room, and copies each
piece's bytes into it with one block copy (`copy r<n> bytes from r<a> to r<b>` in `--inspect=low-ir`, a `rep movsb` in the
machine code). A written piece is copied straight from the executable's data, with no text made for it; a hole's
text is let go once the join is written. A hole's text the join only borrows (an attribute's, a singleton's) is
counted until the join is written when a later piece calls a function, since that call may let it go
(`"{name} then {rename()}"`). A chain of pairs would make a whole new text at every piece and copy
everything joined so far into it.

```gdscript piece
func greeting(first: String, second: String): String {
    return "{first} meets {second} at the gate."
}
```

A template reaches the passes as [its plain joins](high_representation.md#a-text-template-is-its-joins), the sums of
its pieces, and a join is [read from the shape](architecture.md#a-join-is-read-from-its-shape) of those calls. The same
code writes a written text on its own (`"gold"` is one allocation and one copy) and an
[append in place](#text-appended-to-itself-grows-in-place).

When it does not apply: a join written as calls (`first.sum(second)`) is a call, and a program that replaces
`String.sum` by reopening `String` keeps calling its own. What a moron can observe: one allocation for the whole
join, and the time.

## A number joined into text is written in place

`"line {index} of {round};"` reads as turning each number into a text and joining the pieces. Inside a join, an
`Integer` or a `Long` piece is written as digits straight into the text being joined: the compiler counts the
digits (and the `-`) before the text is made, so they are part of its one room, and then writes them from the
last, so no text is made for the number.

```gdscript piece
func label(index: Integer, round: Integer): String {
    return "line {index} of {round};"
}
```

The digits are the ones the library's `String(from: Integer)` writes: a `-` for a number below 0, and `0` for zero.
A hole is turned into text by a call of that cast constructor, `String(from: index)`, and the join reads the number from
its argument (`lowering/number_texts.spite`, `constant_texts/compared_joins.spite`), since a program cannot declare a
second `String(from: Integer)`. It applies inside an
[append in place](#text-appended-to-itself-grows-in-place) too (`log = "{log}{index},"`). When it does not apply: a
number that is the whole text (`"{index}"`), which calls the cast constructor, and a number of another type. What a moron
can observe: fewer texts made, and the time.

## Text appended to itself grows in place

`built = "{built}item {index},"`, `text = text + piece` and `joined = joined.sum(separator)` name the text they
assign on their left. When the text is held only by that name (its count is 1 when the line runs), the pieces are
appended to it where it is, with the [one-piece join](#text-joined-in-one-piece)'s code: their lengths are added,
the room is grown once if they do not fit (at least doubled, so a loop of appends copies each byte a constant
number of times), and the bytes are copied in. When something else holds the text too, it is copied first, with
twice its length as room, and the name is given the copy, so what the other holder sees never changes. The test and
the copy are `String._ready_to_grow$made`, which the high pass `high_optimization_passes/appended_texts` writes itself (D1735). The
pass runs in every build, after the constant texts are settled, so every proof before it reads the plain assignment.
A template that opens with a hole [starts from an empty text](architecture.md#a-join-is-read-from-its-shape); the pass looks past it.

```gdscript piece
func words(count: Integer): String {
    var text = ""
    var index = 0
    while index < count {
        text = "{text}word {index} "
        index = index + 1
    }
    return text
}
```

When it does not apply: a piece that names the text itself (`text = "{text}{text}"`), which is an ordinary join, a
`String?` or a symbol, an assignment to an attribute or a list slot, and a program that replaces `String.sum`. What a moron can observe: the time, and
the text's room, which can be up to twice its length.

## Short text lives inside its `String`

A `String` is a 24-byte object that holds its length and a `Buffer` of its bytes, and a `Buffer` holds a pointer
to its storage. Every text is one allocation: the `String`, then its `Buffer`, then the bytes. A written text, a
join and a slice get [the room their bytes need](#a-text-takes-the-room-its-bytes-need); a `String()` whose length is
not known where it is made (a number's text, a text built piece by piece) gets the room its default
`Buffer(16)` asks for, at least 47 bytes. A `Buffer(n)` made for 1 to 47 bytes has room for 47 bytes inside
itself too, so a short buffer is one allocation and not two ([an empty or a large one has
none](#a-buffer-carries-room-inside-only-when-it-is-made-for-a-few-bytes)). When the bytes outgrow the room, they move to storage
of their own, and the room inside is not used again.

```gdscript piece
func labels(count: Integer): List<String> {
    var made = List<String>()
    var index = 0
    while index < count {
        made.append("r{index} of {count}")
        index = index + 1
    }
    return made
}
```

Each label is one allocation of 24 + 32 bytes and its characters' room, and one free. The `String` and its `Buffer` mark in their own
padding (the unused upper bytes of the 32-bit length and count slots) that they were made together. Freeing the
`String` frees the block; when something still holds the `Buffer` (a program that reopens `String` and hands
`_buffer` out), the block stays until that holder lets the `Buffer` go, and that release frees it.

When it does not apply: a program whose `String` keeps an attribute other than `_buffer` and `_length` in its
objects, or whose `String` or `Buffer` has a `dispose_foreign_resources()` or is held back by a cycle, makes the `String` and its
`Buffer` apart (still with the room inside the `Buffer`), and so does a `String()` whose reopened defaults are
anything but `_buffer = Buffer(n)` with a number written out and `_length = 0`. What a moron can observe: one allocation per text, 48
more bytes per `Buffer`, and the time.

## A text nobody needs afterwards takes its last piece itself

```gdscript piece
func sentence(words: List<String>): String {
    var line = joined(words)
    return "{line}."
}
```

`joined` lets a text grow in a loop and answers it, so that text has room left. `"{line}."` copied all of it into a new text, and let
`line` go right after. Now the point goes into the room of `line` itself, and `line` is what the function answers. `console.print`
does the same with the end of its line: a printed number made two texts and now makes one
(tests/memory/a_printed_line_takes_its_end_itself).

**When it applies:** when the program runs and the text is held only by this name and has room for the piece. Otherwise the two are
joined as written, so it never costs more. One function, `String._take_the_last$made`, asks that, takes the piece and answers whether it did; the join stays where it was written. The compiler calls it
(`high_optimization_passes/finished_texts`) for a local that holds the answer of a function that lets its own local [grow in place](#text-appended-to-itself-grows-in-place), where the join is the last line of its block
that names the local: an answer, or one argument of a call whose others are names and constants.

**When it does not apply:** more than one piece, a piece that is no text, a local read again afterwards or first made outside this block, and
builds that are not optimised.

**What a program can observe:** fewer allocations under `--debug-memory`.

## A text takes the room its bytes need

A text whose length is known where it is made is made with room for its bytes and their ending zero, rounded up to 8
bytes, and no more: a name of 7 letters is a block of 72 bytes with its tag, where room for 47 letters made every
short text one of 112. Programs hold many short texts for long (names, keys, words of a file), so this is most of what a text costs.

```gdscript piece
func initials(names: List<String>): List<String> {
    var made = List<String>()
    var index = 0
    while index < names.count {
        var first = names[index].slice(0, 1)
        if first != null {
            made.append("{first}.")
        }
        index = index + 1
    }
    return made
}
```

**When it applies:** to a join, a written text, a text C hands back, and a `String()` whose next line gives it a run
of bytes with the library's `_append_part` or `_append_bytes` (what `slice`, `split`, `trim`, `substring` and reading
a text out of a `Buffer` do), where the run's length is a number, a local or one minus the other. A longer slice is
one allocation for the same reason, where it made the 47 bytes of room first and then storage of its own.

**When it does not apply:** a `String()` filled any other way, and a program that makes a `String` and its `Buffer`
apart (above). A text that is appended to after it was made moves its bytes to storage of their own, at least twice
its length, as every text that outgrows its room does. The room inside a `Buffer` that is not a text's stays 48 bytes
when it has one: a text's `Buffer` is told apart by its mark (1 inside a text, 2 in the frame).

The text of a text is the text itself: a text in a printed list and a text read through a type make no
copy. So `console.print("a", 1, 2)` starts its line from the one text and appends to it, and a text nobody appends to is
printed without being copied.

**What a program can observe:** the memory, and `program.live_bytes()`.

## A short text that never leaves its function lives in the frame

A text a function makes (a written text, a join, a number's digits, a `slice`) and only reads, compares, looks up
or hands to calls that keep nothing of it is room in the function's frame instead of a heap block, when its bytes
fit 47 bytes of room [inside its `String`](#short-text-lives-inside-its-string): the `String`, its `Buffer`
and the bytes are the same 120 bytes, cleared where the text is made, and nothing is allocated. Whether a join fits
is known only when it runs, so the compiler writes both: a join whose length fits takes the frame's room, a longer
one is made on the heap as before. The text marks itself as living in the frame (its flag is 2 where a text made
in one block holds 1), its count is kept as on the heap, and the release that brings it to 0 lets go of bytes that
outgrew the room and, seeing the mark, leaves the room alone.

```gdscript piece
func tagged(count: Integer): Integer {
    var total = 0
    var index = 0
    while index < count {
        var digit = index % 10
        var text = "id{digit}"
        total = total + text.length
        index = index + 1
    }
    return total
}
```

Each `text` is the frame's room: ten million of them allocate nothing (0.22 s before, 0.17 s after; `tests/strings/short_text_allocations` has
for the counts).

**When it applies:** to a text that never leaves its function by the rules of [objects that never leave their
function](#objects-that-never-leave-their-function-live-in-registers-or-the-frame), where its buffer, the bytes
inside it and the buffer read from its slot count as the text (read, written through, compared, copied from, or
handed to a call that keeps nothing of them), made at most one at a time in a loop or outside every loop, in a
program where no function keeps a text's `Buffer` (none stores, answers or retains what it reads from a text's
`_buffer`, or hands it to a call that keeps it), and only when texts are held whole.

**When it does not apply:** a text stored into a list, a dictionary, an attribute or a singleton, answered by
`return`, or handed to a call that keeps it, a text in a program that hands a text's `Buffer` out, and a text in a
function that waits. There it is a heap text made in one block, exactly as before. A text longer than 47 bytes is
made on the heap even where it could live in the frame. A foreign call handed a text in the frame reads its bytes
where they are, as it reads a heap text's, and `Buffer(from: text)` copies them into a `Buffer` of its own.

**What a program can observe:** fewer allocations under `--debug-memory`, `program.live_allocations()` and
`program.live_bytes()`, and the time. Text, comparisons, hashing and every function on `String` answer the same.
Holding short text inside a 16-byte `String` value, so that it allocates nothing when it is stored or passed on
too, is the next step (mortaro/spite#394).

## A short text a function answers is written into its caller's frame

`from.trimmed`, `text.slice(...)` or a function that answers `"id{number}"` makes a text for its caller. When the caller only reads it and lets it
go, the text needs no block of its own, but the function can't put it into its own frame, which is gone when it returns. So
the caller lends it a room:

```gdscript piece
func label(number: Integer): String {
    return "id{number}"
}

func width_of(number: Integer): Integer {
    var text = label(number)
    return text.length
}
```

`label` gets a copy, `label$lent`, that takes the address of a room as one more parameter. A text of up to 47 bytes goes there and carries
the mark of [a text in the frame](#a-short-text-that-never-leaves-its-function-lives-in-the-frame); a longer one is made on
the heap as before. The caller lets go of either in the same way, since the text itself says where it lives.
`Double(from: String)` trims its text first, so each number read from a text made one text; now a short one makes none.

**When it applies** (`low_optimization_passes/lent_text_rooms`), after every function was cleaned and before releases are written in place:

- in the function, to a text that never leaves it but by `return`, made at most one at a time. Another `return` may answer any other text;
- at the call, to an answer that never leaves the caller by the same rules, made at most one at a time in a loop;
- to a function that answers what such a function answered, up to three deep: it hands the room on;
- to a function of at most 100 instructions, since its copy may stand beside it. When every call lends a room, the
  function itself is [not written](#a-function-nothing-reaches-any-more-is-not-written).

**What it costs.** 128 bytes of the caller's frame for each such call, 16 calls in a function at most. The room is written only by the function
that uses it.

**When it does not apply:** to a function called through a value or a `type`, a function that waits, and a function that has
two such texts at the same time, such as one that lets a text grow in a loop and answers it. Nor does it apply to a name that
holds the answer or a fixed text, whichever came last.

**What a program can observe:** fewer allocations, and the time.

## An object a function answers is made in its caller's frame

A function that makes an object and answers it can't put it into its own frame, which is gone when it returns. So its caller
makes the object and hands it over to be filled:

```gdscript piece
func spot_of(amount: Integer, depth: Integer): Spot {
    if depth <= 0 {
        return Spot(amount, depth)
    }
    var below = spot_of(amount, depth - 1)
    var other = spot_of(amount, depth - 2)
    return Spot(below.left + other.right, below.right + other.left)
}
```

`spot_of` gets a copy, `spot_of$filling`, that takes the object as one more parameter and answers nothing. The caller makes `below` and
`other` right before it calls. They are then objects like any other that it made itself, and
[live in its frame](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) by the same rules. A loop that
asks `spot_of` 1000 times with a depth of 6 allocated 4,008 times before, and 8 times now.

**When it applies** (`low_optimization_passes/lent_object_rooms`), right before the last placement:

- to a function in which each `return` answers an object of one class that it made itself, and no way through it makes two
  of them. Nothing else has to be proven about it, since the object is made either way, a moment earlier;
- at a call, when [the placement](proofs.md#objects-that-never-leave-their-function-live-in-the-frame) finds that the object never leaves the
  caller. Any other call stays as it is;
- to a function of at most 100 instructions, since its copy may stand beside it, and an object of at most 128 bytes. When every call
  hands an object over, the function itself is [not written](#a-function-nothing-reaches-any-more-is-not-written).

**What it costs.** Room in the caller's frame for the object of each such call: 1,024 bytes in a function at most, and 256 in one that
[may call itself](proofs.md#a-function-that-may-call-itself-gets-no-further-rooms), so that it still reaches as deep as before.

**When it does not apply:** to an answer that may be missing, an answer that the caller keeps, hands on or answers itself, one that is still
held when the same call makes the next one, a function called through a value or a `type`, and a function that waits. An object that holds
others is placed only in a function that doesn't call itself.

**What a program can observe:** fewer allocations, and the time. The test is
`tests/optimizing/an_object_a_function_answers_is_made_in_its_callers_frame`.

## A text copied for a foreign call lives in the frame

C reads a text up to its ending zero, so a text handed to a foreign call is passed where its bytes are when a zero
already follows them, and is otherwise copied with one added. The copy lives only for the call: it is let go right
after it. When the text is shorter than 256 bytes, the copy is room in the calling function's frame instead of a heap
block; a longer one is made on the heap and freed after the call, as before. Whether it fits is known only when the
call runs, so the compiler writes both, as for [a short text in the
frame](#a-short-text-that-never-leaves-its-function-lives-in-the-frame).

```gdscript piece
func length_of(text: String): Long {
    var call = DynamicLibrary.Call(c_runtime.declarations["length_of"])
    call.arguments["text"] = text
    return call.call()
}
```

`length_of("{index} items")` copies the joined text into the frame and makes nothing.

**When it applies:** to every text a foreign call or a system call is handed, in a function that does not wait. A
function that waits (its values live in a heap frame across a suspension) copies onto the heap.

**What a program can observe:** fewer allocations under `--debug-memory` (one per `console.print` of a joined line,
mortaro/spite#837), and the time. C gets the same bytes and the same ending zero, and cannot keep the copy in either
place: it was freed after the call before.

## A text literal is made once in the program's data

`"gold"` is the same text each time it runs, so where no write can reach it the compiler writes it once into the
executable's data, laid out as a text made in one block (its `String`, its `Buffer` and its bytes, with the
pointers between them filled in when the executable is written) and with counts that never reach zero. Evaluating
it is its address: no allocation, no copy, nothing let go. Equal literals share one text.

```gdscript piece
func tally(words: List<String>): Integer {
    var found = 0
    var index = 0
    while index < words.count {
        var word = words[index]
        if word == "gold" {
            found = found + 1
        }
        index = index + 1
    }
    return found
}
```

Each `"gold"` used to be a text made and let go per pass of the loop; it is now one address. A literal handed to a
function that keeps it (a fallback's site text kept by `Spite.Asserts.failed`, a key stored in a dictionary) is
counted up and down like any text and is never freed.

**When it applies:** to every literal of a program where [a text is written only while nothing else holds
it](proofs.md#a-text-is-written-only-while-nothing-else-holds-it), in a program whose texts are held whole (see
[short text lives inside its `String`](#short-text-lives-inside-its-string)).

**When it does not apply:** a literal that starts a local the function then writes into (`var made = ""` followed by
`made._append_code(code)`, which only the library and a program reopening `String` can write, since every public
function of `String` answers a new text, D4090) is made on each evaluation, as before, and so is every literal of a program that breaks
the proof, of a development build, or whose texts are not held whole. Text appended
in place (`text = "{text}more"`) starts from the literal in the data and copies it at the first append, since
its count is never 1. The compile-time evaluation reads such a text as a copy with the same count, so it copies it
at the first append too.

The report of a crash or a fault is the exception: the literals of `Spite.Fault` lie in the data in every build
(`MadeEachTime.keep_the_texts_of_a_report`), since [a report needs no memory](../../documentation/failure.md#a-report-needs-no-memory) and nothing in it writes into a
text. A hot-reload build made each of them anew, so a program with a damaged memory ended without a word
(mortaro/spite#1460).

**What a program can observe:** fewer allocations under `--debug-memory`, `program.live_allocations()` and
`program.live_bytes()`, and the time. Two evaluations of one literal answer the same object. In `--inspect=low-ir` a literal read
from the program is `address of data N`, and one still made on each evaluation an `allocate ... class_key=String` or a room in the frame
(`tests/optimizing/text_literals_made_on_each_evaluation`, `tests/optimizing/text_literals_all_made_when_a_text_is_shared`).

## A text read from a preloaded file is a constant

```gdscript piece
uses console = Console()
uses shaders = Volume("shaders")

func Drawing() {
    preload "assets/shaders"
    var source = shaders.file("dissolve.txt").read_as_string()
    crash source
    console.print(source)
}
```

The file lies in the executable, so what the read answers is known while compiling. The read runs while compiling, over the
bytes the executable will hold and through the library's own code, the way
[a crash over a preloaded file](proofs.md#a-crash-over-a-preloaded-file-is-worked-out) does, and its answer is written as
[a text in the program's data](#a-text-literal-is-made-once-in-the-programs-data). Nothing is looked up, copied or let go when the program
runs, and a read in a loop costs an address.

**When it applies:** to a call that gives a text and is the whole value of a `var`, an assignment or an attribute's default, when it
read a preloaded file and every local it names is known. It is made in the high pass
`high_optimization_passes/preloaded_texts`, for the release build. A singleton the read uses first is still made there, in front of it.

**When it does not apply:** a read inside a larger expression, a name worked out while the program runs, a file of the disk, a text
that is not UTF-8 (it answers `null`), and a file of more than 100000 bytes. Those read when the program runs, as written.

**What a program can observe:** fewer allocations under `--debug-memory`, and the time. The executable holds the text a second
time, beside the file (`tests/memory/a_text_read_from_a_preloaded_file_is_a_constant`).

## A text that only ever holds constant texts is compared by its address

Every distinct text literal is laid out once in the program's data ([a text literal is made once in the program's
data](#a-text-literal-is-made-once-in-the-programs-data): `LoweredProgram.constant_texts` gives one label per
text), so the address of a literal is a number fixed while compiling, one per distinct text in the build, and two
literals are equal exactly when their addresses are. Where [a text only ever holds constant
texts](proofs.md#a-text-that-only-ever-holds-constant-texts-is-compared-by-its-address) on both sides of the
library's `String.equals` (what `==` and `!=` between texts call), the call is lowered as one compare of the two
addresses. Nothing is turned back into text: the number is the address of the text itself, so printing, joining,
`length`, slicing and every call that takes any `String` read the literal as before. A dictionary whose keys are
all such texts hashes them by their address too ([below](#a-dictionary-whose-keys-only-ever-hold-constant-texts-hashes-their-addresses)).

```gdscript piece
var _sites = List<String>()
var _counts = List<Integer>()

func failed(site: String) {
    var newest = _sites.last
    if newest == site {
        var at = _counts.count - 1
        var count = _counts[at]
        crash count
        _counts[at] = count + 1
        return
    }
    _sites.append(site)
    _counts.append(1)
}
```

When every call of `failed` hands it a literal, `_sites` only ever holds literals, and `newest == site` is one
compare instead of a walk over two texts that usually share their first fifty bytes. This is the fallback ring of
`Spite.Asserts.failed`, unchanged in the library: the compiler passes each `fallback`'s site as a literal, so in the
compiler's own `--validate-unreached` the ring's comparisons are gone: `Spite.Asserts.failed` went from 8.3% of the samples to
3.1% and `String._matches_at` under it from 4.5% to none. With the dictionaries below as well, the run went from
109.4 s to 100.3 s (median of five, alternating, on a busy machine) and a self-build from 1185 s to 1101 s.

The [compile-time evaluation](#calls-on-constants-are-run-while-compiling) reads a literal as a copy of its own,
which keeps the literal's count as at run time (so it is never freed there and an append copies it first); two copies
of one literal compare as the same object there, and a copy a folded call answers is written as the literal's address
instead of being made again, so evaluating a call while compiling keeps the identity this needs (and makes one
allocation fewer). A comparison of a copy whose bytes changed is left to run.

**Why the answers are unchanged:** `String.equals` answers whether two texts hold the same bytes, and reads nothing
else. A literal living in the data is never written ([a text is written only while nothing else holds
it](proofs.md#a-text-is-written-only-while-nothing-else-holds-it)) and never freed, and two equal literals share one
label, so two such texts hold the same bytes exactly when they are the same object. The proof marks a call only
when every value either side can hold at run time is such a literal; the call is the library's own `equals` (a
program that declares its own `equals` on `String` is never marked), which has no effect but its answer.

**When it applies:** to `==` and `!=` between two texts, each of which is a literal, or a name, a parameter, a
function's answer, an attribute, a list's item or a dictionary's value every source of which is one, in a program
where literals live in the data and texts are held whole.

**When it does not apply:** a side that may hold a text made at run time (a join, a slice, a `String()`, a text read
from a file or the command line), one that went through a union, a shape, a function value, a foreign call or a
function the proof does not follow, and every comparison of a development build.
There the texts are compared byte by byte as before.

**What a program can observe:** the time. Every answer, every text printed and every count under `--debug-memory`
is the same.

## A dictionary whose keys only ever hold constant texts hashes their addresses

A `Dictionary` with `String` keys hashes a key by walking its bytes and compares two keys byte by byte
([a dictionary hashes a key once](#a-dictionary-hashes-a-key-once-cheaply)). Where [every key a dictionary class is
ever handed is a literal living in the data](proofs.md#a-dictionary-whose-keys-only-ever-hold-constant-texts-hashes-their-addresses),
the class hashes a key by its address (one multiply by the dictionary's own multiplier, whose high 32 bits are the
slot's tag) and compares two keys by their addresses: in that class's `_tag_of` the call of `_text_hash` and in its
`_same_key` the call of `_same_text` are lowered to those instead. The library is unchanged.

```gdscript piece
var counts = Dictionary<String, Integer>()

func noted(kind: String) {
    var count = counts[kind]
    if count {
        counts[kind] = count + 1
    } else {
        counts[kind] = 1
    }
}
```

When every call of `noted` hands it a literal, `counts` is hashed and searched by addresses.

**Why the answers are unchanged:** the order of a dictionary is the order of its key list, which a hash never
touches (`keys()`, `values()`, `each` and `==` read the lists), so only where a key's slot is changes.
Every key of the class, set or asked, is a literal of the data, and two such keys are equal exactly when their
addresses are, so equal keys get one tag and one slot as before. The decision is per class, so a copy, a deep copy
and `==` between two dictionaries of the class (which hashes one's keys into the other's table) all use the same
hash. The address may differ from run to run; nothing a program reads depends on where a slot is.

**When it applies:** to a dictionary class (one `Dictionary<String, V>` of the program) every `get_at`, `set_at`,
`contains` and `remove_at` of which, on any dictionary of the class, is handed a key that only ever holds literals,
and none of whose dictionaries goes where the proof cannot follow (a union, a shape, a function value, a foreign
call, a function the proof does not walk), in a program where literals live in the data.

**When it does not apply:** one key from anywhere else in any dictionary of the class (a join, a text read from a
file, a key built from a number) keeps the whole class hashing bytes, and so does a function of the class taken as
a value. The compile-time evaluation does not fold a lookup that hashes an address.

**What a program can observe:** the time. Every answer, order and text is the same.

**Checked by:** tests/optimizing/texts_compared_by_address.

## A text split only to search it is scanned in place

`key.split(" ").contains("r{register}")` reads as making a list of texts and searching it. Where the list is only
searched, the compiler calls `String._holds_piece(separator, piece)`, which it writes itself
(`high_optimization_passes/constant_texts/scan_forms.spite`): it finds each separator from the start as `split`
does and compares the piece where it lies, so no list and no text is made. An empty separator, whose pieces are the
characters, still splits.

```gdscript piece
func names_any(key: String, registers: List<Integer>): Boolean {
    var words = key.split(" ")
    var index = 0
    while index < registers.count {
        var register = registers[index]
        if words.contains("r{register}") {
            return true
        }
        index = index + 1
    }
    return false
}
```

`words` is never made: each `words.contains(...)` scans `key`. This was how `common_subexpressions`
looked for a register in a key, 7.8% of a self-build then.

**When it applies:** to `text.split(separator).contains(piece)` written in one piece, and to a local holding a split
that nothing reads but `.contains(...)`, whose text and separator are literals, `this` or names nothing assigns
again and the function writes no text into, with the library's `String.split` and `List.contains`, in a program
where [a text is written only while nothing else holds it](proofs.md#a-text-is-written-only-while-nothing-else-holds-it),
so the text holds the same bytes at every search.

**When it does not apply:** a split read any other way (indexed, counted, walked, stored), a program that reopens
`String` or `List` with its own `split` or `contains`, and a program that breaks the proof. **What a program can
observe:** fewer allocations under `--debug-memory`, and the time; the answers are the ones the list gave.

## An interpolation only compared is compared in place

`if words.contains("r{register}")` reads as making the text `r12` and searching for it. Where an interpolation is
only compared (by `==`, `!=`, `contains`, `starts_with`, or as the piece of [a split only
searched](#a-text-split-only-to-search-it-is-scanned-in-place)), the compiler works out its holes left to right as
the join would and hands them, with its written pieces, to a comparison it writes itself on `String`
(`high_optimization_passes/constant_texts/piece_forms.spite`): `_equals_pieces_tw`, `_contains_pieces_tw`,
`_starts_with_pieces_tw` or `_holds_pieces_tw`, named by the kinds of its pieces (`t` a text, `w` a whole number).
Each walks the other text from a start with `_pieces_end_at_tw`, which compares each text piece where it lies and
each `Integer` or `Long` hole digit by digit (`_whole_ends_at`, the digits its text has, with the `-`), so
no text is made.

```gdscript piece
func names_any(key: String, registers: List<Integer>): Boolean {
    var words = key.split(" ")
    var index = 0
    while index < registers.count {
        var register = registers[index]
        if words.contains("r{register}") {
            return true
        }
        index = index + 1
    }
    return false
}
```

`words` is never made, and neither is `"r{register}"`: each search calls `key._holds_pieces_tw(" ", "r", register)`.
A short interpolation [lives in the frame](#a-short-text-that-never-leaves-its-function-lives-in-the-frame) and
costs no allocation either way; comparing it in place still saves clearing the frame's room, writing the digits
and copying the written piece (twenty million `key == "r{register}"` take 0.26 s instead of 0.69 s, with no
allocation in either), and it saves an allocation for one longer than 47 bytes.

**When it applies:** to an interpolation (a join of two or more pieces) handed straight to the library's
`String.equals`, `contains` or `starts_with`, or to `_holds_piece`, whose pieces are written texts, `String` values
and `Integer` or `Long` holes, in a program where [a text is written only while nothing else holds
it](proofs.md#a-text-is-written-only-while-nothing-else-holds-it), so its written pieces live in the program's data.
An interpolation on the left of `==` is compared in place when the right is a local, `this` or a literal, so
nothing it calls runs in another order.

**When it does not apply:** an interpolation stored in a local first, one with a hole of another type (a decimal,
an enum, a `String?`), `"{index}"` alone (a number's own text), a program that reopens `String` with its own
`equals`, `contains`, `starts_with` or `sum`, and a program that breaks the proof. **What a program can observe:**
fewer allocations under `--debug-memory` for an interpolation longer than 47 bytes, and the time; the answers are
the ones the made text gave.

## Bytes are copied in one block

The library copies a run of bytes the plain way, one byte read and written per pass of a loop (D1735):

```gdscript piece
var index = 0
while index < wanted {
    var copied = other._read_byte_at(start + index)
    _write_byte_at(kept + index, copied)
    index = index + 1
}
```

The compiler (`high_optimization_passes/copied_runs`) makes such a loop one block copy, `rep movsb`, through
`Buffer._copy_bytes`, an intrinsic it declares itself. The copy runs forwards like the loop, so even runs that
overlap end as the loop leaves them; the compiler's own copies of whole objects, which never overlap that way, also
run backwards when the target is after the source. A loop of that shape is one that reads one byte of a buffer at
a start plus the index, writes it to a buffer at a start plus the index, and steps the index by one up to an end,
where the buffers, the starts and the end are names the loop does not assign. `String`'s `_append_text`, `slice`, `sum`,
`replace`, `split`, `trim`, `Buffer(from: text)`, `upper_case` and `lower_case`, and `Buffer`'s `append_buffer`, `copy`,
`read_buffer_at` and `read_string_at` are each one copy per run instead of a call per byte. `equals`, `starts_with`, `ends_with`,
`contains`, `index_of`, `split` and `replace` compare eight bytes at a time (one 64-bit load from each side), and
look for a match only where the first byte matches. `last_index_of` searches from the end, so it stops at the
place it answers (`tests/strings/.programs/a_texts_last_place_is_searched_from_its_end`). A text compared with itself, or with a copy
that shares its bytes, is equal without reading them: `equals` and a dictionary's look at a key first ask whether both
read the same `Buffer` (`tests/strings/.programs/the_same_text_equals_itself_at_once`). A number's text counts its digits, makes room once
and writes them from the last, into the text it answers.

```gdscript piece
func shout(line: String): String {
    var words = line.split(" ")
    var joined = words.join("! ")
    return joined.upper_case
}
```

When it applies: every call of these functions. What a moron can observe: the time.

## Bytes appended one by one are copied in one block

A decoder writes out a run it has met before by appending it byte by byte, often from the very buffer it writes:

```gdscript piece
func repeat(output: Buffer, distance: Integer, length: Integer) {
    var from = output.filled_bytes - distance
    var index = 0
    while index < length {
        var copied = output[from + index]
        crash copied != null
        output.append(copied)
        index = index + 1
    }
}
```

The pass `high_optimization_passes/appended_runs` asks once before such a loop whether it would run at all, and whether
every byte it will read is there (`Buffer._holds_the_run`), and then makes room once and copies the run (`Buffer._append_the_run`, whose loop is
[one block copy](#bytes-are-copied-in-one-block)). In a buffer that repeats itself a byte is there as soon as the one
before it is written, so its first one is enough; the copy runs forwards, so a run longer than its distance repeats like
in the loop. The loop stays behind it, with nothing left
to do. Where a byte is missing it runs as written, so it stops or leaves at the same one, with the same report. It also
runs as written for fewer than 32 bytes, since a block copy takes longer to start than such a loop takes to end.

When it applies: the loop reads one byte with `[ ]` at a start plus the index, leaves by a `crash` or a `fallback` when there is
none, appends it and steps the index by one up to an end; the buffers, the start and the end are names it doesn't
assign. The byte may have a name or be written twice (`crash source[index] != null`, then `output.append(source[index])`).
A development build keeps the loop. What a moron can observe: the time.

### Bytes written at a place one by one are copied in one block

The same pass takes a loop that writes each byte at a place of its own instead of appending it:

```gdscript piece
func repeat_from(output: Buffer, from: Integer, at: Integer, length: Integer) {
    var index = 0
    while index < length {
        var copied = output[from + index]
        crash copied != null
        output[at + index] = copied
        index = index + 1
    }
}
```

It asks once whether every byte to read and every place to write is there (`Buffer._holds_both_runs`), and then copies forwards
(`Buffer._copy_forward`). So a run written over what it still has to read repeats, as in the loop. Writing at a place changes no length,
so the end may also be an attribute, as in `while index < from.filled_bytes`, and the read needs no `crash` where the compiler has proven it. A
loop that steps two counters, or reads or writes every second byte, stays as written. Checked by `tests/bytes/bytes_written_at_a_place_one_by_one` and
`test_bytes_written_at_a_place_are_one_step`.

## A number's own value is its register

Inside a number's class, `get_this()` reads the number from the `Buffer` the class declares as `_buffer`. The
compiler writes a read at 0 of the number's own type from that room as the number itself, with no `Buffer` made,
so `"{index}"`, `index.absolute` and the rest of the numbers' functions cost no allocation. A read of
another type or offset (a number's bytes) still makes the room, and lets it go once read.

```gdscript piece
func digits(count: Integer): String {
    return count
}
```

What a moron can observe: no allocation for `get_this()`, and the time.

## Letting go of an object of a known class is direct

Letting go of an object whose class is not known while compiling calls `_release`, which counts down and, at
zero, finds the object's free function from its class number by a binary search (a few compares, not one per
class). Where the class is known (an attribute or a list's item whose declared type is a class of the program or
the library), the count is taken down in place and the class's free function is called directly, with no search. The same holds
for a local, a parameter and an answer nobody keeps: the release carries the class its type names
(`Call.freed_class`, noted by `Counting.note_the_freed_class`), and [a release written in place](#letting-go-of-an-object-counts-down-in-place)
calls that class's free function. A value two types were noted for is searched as before.
A `Spite` class (`Spite.Function`, which holds a function value of another class) is let go through `_release`.

```gdscript piece
func Lists() {
    var names = List<String>()
    names.append("ada")
}
```

Freeing `names` takes each text's count down in place and calls `_free_String` for the ones that reach 0. What a
moron can observe: the time.

## A list item read only to test it is not counted

`list[index] is present` on a library `List` of items that cannot be null is the test
`index < count`, compared as unsigned so a negative index is outside too: the item is never read, so it is never
counted and let go. `crash velocities[entity] and healths[entity]` is two such tests, and its report, made only when
one fails, reads the items as before.

What a moron can observe: the time. When it does not apply: a list of nullable items (an item there can be missing
inside the bounds), a `Dictionary`, and any other function than `get_at`.

## A singleton a function answers is not counted

A singleton lives from its first use to the program's end, so its count never decides when it goes. A function
whose declared answer is a singleton class returns it without counting it, and every call of such a function
(a plain call, a call through a function value, a call in a function that waits, and the read of an attribute
rebuilt where it is read) takes the answer without letting it go afterwards. In
`thread_safety_for_singletons_the_cheapest_safe_form`, `counter.record(step)` reads `counter` through its
rebuilt attribute; that read answered the `HitCounter` counted, so four threads took and gave back the same count
atomically on every call (about 180 ms); now it is one load (about 135 ms).

When it does not apply: a function whose declared answer is a `type`, or a union with a class that is no singleton,
even when it answers a singleton: its callers count what any member could be. What a moron can observe: the time.

A local declared from a singleton (`var rules = Rules()`, or from a call answering one) and never assigned again
is not counted either: it is the singleton, read as it is and let go of nothing when its block ends.

## A place that can only hold singletons is not counted

A list of a singleton class (`List<Rules>`), a local, a parameter and an answer whose type is a singleton class or a
union of nothing but singletons hold singletons whatever happens to them. So writing, reading, replacing and removing
an item counts nothing, a freed list doesn't walk its items, and a local that is assigned again lets nothing go
(`counts_in_a_place` in `lowering/function_lowering.spite`):

```gdscript piece
union Judge {
    Rules
    Laws
}

func judged(number: Integer): Integer {
    var judge: Judge = rules
    if number % 2 == 0 {
        judge = laws
    }
    return judge.counted
}
```

A value taken out of a wider type arrives with a count (`reader` may be a `CaseFile` too, and holds a `Judge` here).
The place that takes it uncounted lets that count go at once.

This rests on how a singleton ends: after its last use, never because its count reached zero. A singleton freed by its
count would leave each of these places naming freed memory.

**When it does not apply:** a `type`, because which classes fit it is asked at every place on its own; an attribute,
because a write through a `type` or a union doesn't know which class's attribute it reaches (it is written once as a
rule, when its object is made); a program that takes changes while it runs, where a reload may add a class to the union
while lists of it exist.

**What a moron can observe:** the time. `tests/optimizing/a_place_that_can_only_hold_singletons_is_not_counted` reads its own low
IR. `tests/memory/a_singleton_taken_from_a_wider_union_is_let_go_once` balances its counts.

## A data constant is never counted

A text literal laid out in the program's data, a static object and [the shared empty room of every
list](#an-empty-list-holds-no-room-of-its-own) live for the whole run, so taking and letting go of their counts decides
nothing. Where [a register holds a data constant](proofs.md#a-data-constant-is-never-counted)
on every path, followed through copies, picks and joins and through the answers of functions that answer only
constants, its retains and releases are left out; so is the retain of a name a block has just given a constant
(`name = "right"` in one branch of an `if`), though the name is let go of as before where the paths join. In a program with threads those were locked updates of count
words every thread shares, so they also stop bouncing a cache line between the cores.

```gdscript piece
func holds_a_word(key: String, register: Integer): Boolean {
    var words = key.split(" ")
    return words.contains("r{register}")
}

func label_of(index: Integer): String {
    if index % 2 == 0 {
        return "even"
    }
    return "odd"
}
```

`" "` and `"r"` were counted up before the scan and down after it on every call, and `label_of`'s answer was
counted up in it and down in its caller; now neither is counted. In the compiler's own build the locked count
updates on a constant's address went from 36,030 to 0, and its locked instructions from 235,476 to 156,320.

**When it applies:** to every register every write of which is such an address, a `0`, a copy or pick of such
registers or the answer of such a function, after every other pass and right before releases are written in place
(`low_optimization_passes/uncounted_constants`).

**When it does not apply:** a constant read back from a list or an attribute, or handed in as a parameter, is
counted as any text (a list that lets go of it takes its count down, which starts at 2^60 and never reaches zero);
under `--hot-reload` no function is taken to answer only constants. What a moron can observe: the time.

**Checked by:** tests/optimizing/data_constants_are_never_counted_in_the_low_ir (low IR: counted 0).

## Letting go of an object counts down in place

A release of an object whose class is not known while compiling is written where it stands: the test for no
object, the count taken down (one atomic subtraction in a program with threads) and, only when it reaches zero, a
call of `_free_by_class`, which finds the free function from the class number, or of
[the class's own free function](#letting-go-of-an-object-of-a-known-class-is-direct) where the release names the class. Before, every release was a call of
`_release`, which made the same steps behind a call. The passes before it still see one `_release` call, so it is
written last, after every other pass (`low_optimization_passes/released_in_place`).

What a moron can observe: the time, and a larger executable where releases are many.

### Code that runs once takes no copies

Written in place, a release is up to sixteen instructions instead of a call, and in a program that looks for cycles the end of every statement that lets go of
something asks for them in place too. That pays where code runs often. Code that runs once at most keeps the calls (`low_optimization_passes/run_once.spite`): what
the program starts with, and every function that is named in one place in the whole program, when that place is itself such code and stands outside every loop.
A function whose address is taken, or that two places call, may run often and is written in place as before.

```gdscript title=shop/shop.spite entry
uses console = Console()

var _shelves = ["bread", "milk", "tea"]

func Shop() {
    fill_the_shelves()
}

func fill_the_shelves() {
    var index = 0
    while index < _shelves.count {
        var label = "shelf {index}: {_shelves[index]}"
        console.print(label)
        index = index + 1
    }
    var closing = "open with {index} shelves"
    console.print(closing)
}
```
```output
shelf 0: bread
shelf 1: milk
shelf 2: tea
open with 3 shelves
```

`Shop` and `fill_the_shelves` run once, so what they let go of outside the loop, such as `closing`, is a call. In the loop, `label` is counted down in place.

A large program starts by describing its classes, one function after the other, and lets go of a text or a list in every line of them.

## Freeing a chain takes no stack per link

The free function the compiler writes for a class runs the object's `dispose_foreign_resources()`, lets go of what the object holds and
gives its memory back. One release goes last, after the memory is given back: the last owned attribute, or for a
list its last item. A text or a buffer runs no `dispose_foreign_resources()` and no back reference reads one, so one declared after the
last link is let go before it. When that last release brings the count to zero, the free function's last step is
the call that frees the next object, and the generator writes that call as a jump, its own frame already gone
(`generators/x64/instructions/call.spite`). Freeing a chain of a million links, a list whose last item holds
the next list, or a union value that wraps the next one takes the stack of one free, where it took one frame per link
and overflowed the stack.

**When it applies:** to the free functions only (`_release`, `_free_by_class` and each `_free_` function), when the
call frees the last link and nothing but the return follows it. A last link of a union that holds a number tests its
class word before the call and jumps around it for a number, so the call is followed by a jump to the bare return,
which the generator takes as the same (`is_a_last_free`); `tests/unused/a_deep_chain_through_a_number_union_is_let_go`
lets go of 200,000 such links and of a `Json` built 10,000 levels deep by hand. Every other call keeps its frame, so a crash report
names its callers as before.

**When it does not apply:** a link that is not the last owned one, such as the first of two children, can hold a
structure as deep as the one being freed; such a class is freed onto a pending list instead
([Freeing a deep structure takes no stack per level](#freeing-a-deep-structure-takes-no-stack-per-level)).

**What a program can observe:** nothing but the stack it needs. Every `dispose_foreign_resources()` runs in the same order as before (the
object's own first, then what it holds in order, each with everything it alone holds), and every object that has a
`dispose_foreign_resources()` or can be read through a back reference is let go in the same order. What moves is never seen: a text or a
buffer let go before the last link, and the memory of the object given back before it, when its count is already zero
and a back reference to it reads `null`.

```gdscript piece
var next: Link? = null
var label: String

func Link(given: String) {
    label = given
}
```

A chain of `Link`s, each holding the one made before it, frees link by link in a loop: `next` is the last link, and
`label`, a text, is let go before it.

## A link whose freeing is never seen goes last

Freeing an object is seen only through a `dispose_foreign_resources()` it runs and a back reference that reads `null` once its object is
gone. A class is seen freed when it declares `dispose_foreign_resources()`, is held back by a back reference, is a singleton, a
`FunctionValue` or a `Work`, or holds a link (an owned attribute, or a list's items) that may hold a class seen freed or
one the compiler cannot name; every other class, with all it may hold, is never seen freed, and letting go of it
earlier or later than its declared place cannot change a program's output
(`low_intermediary_representation/lowering/deep_links.spite`). The compiler finds the seen classes by walking back from
the ones seen on their own along the classes that hold them.

So the link a free function lets go of last ([Freeing a chain takes no stack per link](#freeing-a-chain-takes-no-stack-per-link))
is picked by its depth, not by its declared place: the last seen link when it can lead back to the class being freed,
else the last never-seen link that can, else the last link as before. Links that are seen keep their order. A link
leads back when one of the classes it may hold reaches the freed class again through links (both are in one component
of the graph of which class holds which, found once per program).

**When it applies:** to every class freed by its parts, when a never-seen link that leads back is declared before a
link that does not.

**What a program can observe:** nothing but the stack it needs.

```gdscript piece
var next: Step? = null
var note = Note()
```

`Note` declares no `dispose_foreign_resources()` and holds only texts, so a chain of `Step`s lets go of `note` first and of `next` last, by a
jump: it frees in the stack of one free, where `note`, declared last, would have made `next` a link that is not the last
one.

**Checked by:** tests/optimizing/a_link_never_seen_freed_goes_last.

## Freeing a deep structure takes no stack per level

A class is freed onto a pending list when a link that is not its last one can hold a structure as deep as the one being
freed: the link is not the last one picked
([A link whose freeing is never seen goes last](#a-link-whose-freeing-is-never-seen-goes-last)), or it is a list's
items, and a class it may hold is in the freed class's component of the graph of which class holds which. Such a class
gets two functions (`low_intermediary_representation/lowering/freeing.spite`):

- `_free_onto_{key}(object, pending)` runs the object's `dispose_foreign_resources()`, puts its links on the pending list in reverse (the
  attributes from the last declared, then the items from the last), then lets go of a text, a buffer or a back
  reference at once (after the items, which a list keeps in its buffer, are read), gives the object's memory back and
  answers the list;
- `_free_{key}(object)`, which every caller keeps calling, runs `_free_onto_{key}` with an empty list and then
  `_free_the_pending`.

`_free_the_pending` takes the link on top until none is left: `_free_a_pending` counts it down, and at zero
`_free_onto_by_class` frees it by its class, onto the same list when its class is freed that way and by its
`_free_{key}` otherwise (`pending_frees.spite`). The list is one block: how many links wait, how many fit, the links.

### A pending list starts in the frame

The block of `_free_{key}` is 144 bytes of its own frame, room for 16 links, of which only the first two words are written. Most
structures never have more links waiting. A list that is full moves to a block twice as large from the system's
heap (`heap_block`, `heap_block_grown`), which is given back when the list is empty (`heap_block_given_back`): a room of more than 16
says that it did. That block is outside the program's own, so it is no object of the program and `--debug-memory` never counts it. The loop
that leaves a list's items pending writes each link in place, and calls `_free_later` only when the list is full.

The first link of an object is on top, so it is counted down, and what it alone holds is freed, before the object's
second link: every count goes down, and every `dispose_foreign_resources()` runs, in the order a call per link gives. A `dispose_foreign_resources()` that lets
go of an object starts a list of its own, so what it frees is freed before it returns, as before.

**When it applies:** to classes freed by their parts in a component with such a link. A left spine of a million
branches, a tree whose first child holds the next level, and a list whose items hold lists all free in the stack of one
free, and nothing limits the depth but memory.

A function value holds one thing, the object its function is called on, and lets go of it last, after its own memory is
given back, so a chain held through function values is freed by jumps like any other
([Freeing a chain takes no stack per link](#freeing-a-chain-takes-no-stack-per-link)). In a program with a class freed onto
a pending list, a function value found on that list puts the object on it too (`_free_onto_Spite.FunctionValue`), in place
of starting a second list inside the first. A chain of a million `Link`s, each holding `reach` of the one before, is let go
in the stack of one free (`tests/numbers/free_a_long_chain_of_function_values`); it overflowed the stack before.

```gdscript piece
var held: Function<Integer>?

func Link(given: Function<Integer>?) {
    held = given
}

func reach(): Integer {
    if held {
        return 1
    }
    return 0
}
```

**When it does not apply:** a `Work` and a box. Neither can make a structure deep: a program can't name the class of a started call, so no
attribute and no list holds one, and a box holds a value without links. A `Work` lets go of its answer by a call, and that answer is freed like any other structure
(`tests/memory`, `what_functions_and_started_calls_hold_is_freed_flat`).
The pending list costs 144 bytes of the stack while a structure is freed, a heap
block when more than 16 links wait, and a call per link that is not a list's item.

**What a program can observe:** nothing but the stack it needs: the same `dispose_foreign_resources()` calls in the same order, and the same
`--debug-memory` counts.

**Checked by:** tests/optimizing/a_freed_structure_waits_in_the_frame.

### A tree that keeps its children in a list keeps its pending list

A class holding a `List` of its own kind could be freed as a [turned tree](#a-tree-nobody-sees-freed-is-turned-into-a-chain) too, with the parent
kept in the count word of the child it goes into and the list's own length as the place to go on. That was built (#630) and taken out again,
because it is faster only for some trees. Freeing them in a release program, first on fresh memory and then in the seventh round, once the
memory of the rounds before is handed out again:

| The tree | Pending list, first round | Turned, first round | Pending list, seventh round | Turned, seventh round |
| --- | --- | --- | --- | --- |
| 1,000,000 deep, a leaf beside each level | 68 to 75 ms | 55 to 59 ms | 199 to 206 ms | 300 to 367 ms |
| full, 4 children to a node, 349,525 nodes | 12 to 14 ms | 14 to 16 ms | 34 to 35 ms | 34 to 49 ms |
| one node with 1,000,000 children | 22 to 38 ms | 11 to 13 ms | 60 to 81 ms | 36 to 38 ms |
| 100 children to a node, 1,010,101 nodes | 20 to 34 ms | 11 to 12 ms | 58 to 83 ms | 44 to 47 ms |

Cachegrind counts one round of all four: 1,198 million instructions with the pending list and 748 million turned, 254 and 138 million reads, but
6.3 and 7.2 million reads that miss the first cache. So the turned walk does less and waits more. Each of its steps loads the object, its list,
the list's storage and the last item, and every load needs the one before it, so misses can't overlap. A deep tree with two children to a node
pays that twice for each node: down into the leaf, back up through the count word, and down into the next. The pending list reads each next
object from its own block, which stays in the cache. A node with many children is the other way round: the pending list then grows onto the heap
and writes and reads every link once more, where the turned walk only counts down the list it already has.

Which kind of tree a program builds is only known while it runs. What is left to try: a child that has no children of its own is freed where it
lies, without going into it, so a leaf costs no way back up; and a list that holds more than the 16 links the frame has room for is turned,
where a short one waits on the list.

### A tree nobody sees freed is turned into a chain

A class whose objects are linked only to their own kind, through two or more attributes, is freed without a pending list (#630): the tree
is turned into a chain while it is freed, in the memory of the objects that are going anyway.

```gdscript piece
var left: Branch? = null
var right: Branch? = null
```

The last of those attributes is the chain. `_free_the_tree_{key}(object)` (`low_intermediary_representation/lowering/turned_trees.spite`) looks at the others
first. A child that something else still holds only loses a count. A child that is gone too trades places with its parent: what stood at the end of the
child's chain goes where the child was, the parent goes to the end of the child's chain, and the child is next. When no such child is left, the object's
texts and other parts are let go, its memory is given back, and the next of the chain follows. A parent put on a chain is marked with the lowest
bit of its address, since its count has already been taken down.

Each trade makes the chain one object longer and each object is freed once, so there are at most as many trades as objects. No object needs a call, and no list
grows on the stack or the heap. `_free_{key}` still lets go of the two children one by one, so an object that lives
[in the frame](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) is read as before.

**When it applies** (`DeepLinks.note_a_turned_tree`, asked on every compile):

- freeing an object of the class is [never seen](#a-link-whose-freeing-is-never-seen-goes-last): no `dispose_foreign_resources()` runs in it or below it, and nothing refers back to it;
- at least two attributes hold the class itself, and no other attribute and no list of it leads back to the class;
- no store in the program can close a cycle through the class, and no parent is kept by its children.

**When it does not apply:** every other deep class takes the pending list. So does a build that swaps code, since an edit may give the class a `dispose_foreign_resources()` (`tests/programs`, `free_a_deep_structure` asks for both).

**What a program can observe:** the time, and nothing else. The objects of a tree go in another order, which only a `dispose_foreign_resources()` could show.

Measured in instructions (`valgrind`), for a program that builds a tree of small objects and lets it go: a tree 1 000 000 deep with a leaf at each level took 491.7 million and takes
244.1 million; a full tree of 20 levels (1 048 575 objects) took 260.6 million and takes 135.3 million. The tests in `tests/optimizing` are `a_tree_is_freed_without_a_list`,
`trees_are_freed_on_several_threads` and `a_tree_that_may_hold_a_cycle_keeps_its_list`.

### A shape holds only the classes that fill it

In the graph of which class holds which, a link of a `type` holds the classes that fill it (`ProgramModel.fillers_of`,
the closed set the lowering dispatches a call through that `type` over), as a union's link holds its members
(`DeepLinks.add_the_fillers`, D4884). Before, it held anything, so every class holding a `type` the build picks (a
diagnostics telling, a progress showing, a lowered program's header) joined one component with every class, and all
of them were freed onto a pending list.

**When it applies:** to every link of a `type` with at least one filler, none of them a `type`.

**When it does not apply:** a `type` nothing fills yet, or one filled by a `type`, still holds anything.

**What a program can observe:** nothing: the same `dispose_foreign_resources()` calls in the same order. A class whose links reach no class of
its own component frees in the stack of one free, with no heap block for the pending list. A hot reload that adds a
class filling a `type` keeps the frees written before it; only a structure made deep through the new class then takes a
frame per level.

**Checked by:** tests/optimizing/a_link_that_reaches_no_other_waits_on_no_list.

## A cycle is freed by a count that knows it

A cycle the compiler proves no simpler way (a back reference, a pair cleared where its names go, a parent that cannot
be null, a held-back function value) is freed by a count that knows it, written only where a cycle can be closed
(`low_intermediary_representation/lowering/closing_stores.spite`, `suspect_walks.spite`, `trial_deletion.spite`):

- **Where a cycle can be closed.** The graph of which class holds which through a counted link (an attribute that is
  released, a list's items, a function value's receiver, which is
  [the class of a function that flows into the place it is held in](#a-function-value-leads-only-to-what-flows-into-it), a union's members, the classes fitting a `type`, and anything for a type the compiler cannot narrow) gives
  its components; a class is cycle capable when its component has two classes or it holds itself. A store closes a
  cycle when its holder is cycle capable and its value may be a class of the holder's component: an attribute store
  that is not the constructor's first store of a fresh slot and not an attribute default, and `append`, `prepend`,
  `insert` and `set_at` on a `List` or a `Dictionary`. A list of a union or a `type` appends through
  [a copy for the class it is given](proofs.md#a-function-taking-a-union-or-a-type-is-copied-per-argument-type),
  which closes a cycle as the written function does. A store into an object no other object reaches yet can never
  close a cycle, so a function value made, an object literal or a default costs nothing.
- **The suspects.** A closing store calls `_cycle_suspect(holder)`: bit 63 of the holder's count marks it, and it goes
  into a hash set (on the process heap, never counted by `--debug-memory`). Every runtime cycle holds the holder of
  the store that closed it last, so every cycle holds a suspect. A suspect stays in the set while it lives.
  A node that keeps its parent in a tree of one class carries the same bit, and its link is walked like an attribute
  ([proofs.md](proofs.md#a-held-node-keeps-the-whole-way-up)).
- **Letting go.** Every place that counts down (`_release`, its copies in place, a known class's direct release, the
  pending list) tests for zero as before; only on the path where the count stays above zero does a negative word (a
  suspect) call `_cycle_let_go`, which frees a suspect whose count reached zero (bit 63 alone). An object that is never a suspect pays one test there and nothing else. A count down the compiler writes in place for a value whose class can hold no cycle (`frees_no_suspect` on the release) leaves even that test out.
- **Collecting.** An event is a drop point (a block letting go of a local that may be in a cycle) or a suspect's count
  going down while it stays alive (`_cycle_let_go`). A word of the record counts the events down from the threshold,
  and is set to zero once the suspects have doubled; the drop point is written in place
  (`released_in_place/drop_points.spite`: the count down and a test, after a test that no other thread runs in a
  program with threads, written after inlining, which weighs a drop point as nothing, so a function inlines as it
  would with no collector) and calls `_cycle_when_due` only when the word reaches zero, which calls
  `_cycle_collect`, which runs trial
  deletion from every suspect over the cycle-capable objects, with lists instead of the stack: it takes away the counts
  they hold of each other (gray), gives them back to whatever is still counted from outside and what it reaches
  (black), and frees the rest (white): first their counts of the black ones are given back, then every white's
  `dispose_foreign_resources()` runs while all of them still live, then their slots holding each other are cleared, then each is freed by
  its class's `_free_{key}`, which skips the `dispose_foreign_resources()` by the mark the count holds. The walk is due again after
  `kept / 4 + kept * kept / 256 + 1` events, `kept` being the objects it walked and kept, or once the suspects are
  more than four times the ones it kept: a small structure is checked at the event that lets a cycle go (a walk of a few
  objects per event), and a large one waits longer than its size, so the walks over it become a vanishing share of
  the events, while the growth of the suspects (every cycle holds one) keeps the cyclic garbage that waits at most
  three times what lives, the way a tracing collector sizes its heap. With only `kept / 4 + 1` the compiler's own
  trees, whose recursive classes make every list append a closing store, were walked about once per four drop points:
  `--validate-unreached` of the compiler took 1176 s instead of 105 s. The end of the program collects before the singletons go and again after, until a walk frees nothing (a singleton such a cycle still holds outlives its turn, [A singleton still held at exit outlives its turn](#a-singleton-still-held-at-exit-outlives-its-turn)), when that can be seen: a
  cycle-capable class declares `dispose_foreign_resources()`, or the build counts memory (`--debug-memory`, a prompt or a release program that reads
  its live allocations) or reloads; otherwise the process ending frees it all the same, and the walk is left out.
- The colors live in bits 61 and 62 only while the walk runs, when no code of the program does. Immortal objects
  (a count of 2^60) and the whites' mark (2^59) are never walked, and a cycle-capable class never lives in a frame.
- **Threads** (`cycle_threads.spite`, written only into a program that starts a thread). The walk needs every count
  of a cycle-capable object to hold still, so it runs only where no other thread runs code of the program. A word of
  the record counts the others: `_pool_submit` adds one before a piece of work can start and the pool's worker takes
  it back after the work has let go of everything (bands, calls run at once, the helpers of a wait), and the
  trampoline of a `ForeignCallback` adds one while C runs it on a thread of its own (on the program's thread it
  adds nothing). A drop point and a closing store count an event and try the walk only while that word is zero,
  so bands and helpers never collect and never write the shared event count; the collector then claims the word
  with one compare-exchange (zero to a flag), and a `ForeignCallback` that arrives meanwhile waits at the
  trampoline until the walk is done. The flag is given back before the first `dispose_foreign_resources()` runs, so a `dispose_foreign_resources()` may
  start work or wait for C as anywhere else. The suspect set is shared, so marking (a compare-exchange on the count
  word, which another thread may be counting) and taking a suspect out take a spin lock; the walk itself takes none.
  Resumable functions, the prompt and the reloader run on the program's thread, so they collect like any other code:
  a waiting call's frame holds counts like any holder. In a prompt or a `--hot-reload` build the collector is
  written whenever a class can close a cycle, so a line or a reload that writes the first closing store swaps in
  ordinary functions; its record is named state (`cycles`) and its class table a constant.

- **The list of suspects** is compacted when it is full and at least half of it is suspects already gone, not only
  after a walk: a program that made 24.5 million suspects between two walks and kept 1.3 million of them held a list of
  268 MB.

**When it applies:** to every program that writes a closing store: one thread or many, the prompt and a
hot-reloaded build. A program with no closing store carries none of it.

**When it does not apply:** a cycle through a work handle is never walked.

**What a program can observe:** a cycle's `dispose_foreign_resources()` calls run at the next collection instead of never, all of the cycle's
before any of its memory goes; `--debug-memory` balances.

**Checked by:** tests/memory/a_ring_of_many_links_is_freed.

## A goodbye in a cycle comes with its statement

The count that knows cycles looks for one at a drop point, where a block lets go of a local. A store that overwrites the
last hold on a cycle (`kept = null`) is no such place, so the cycle's `dispose_foreign_resources()` ran at some later drop point, after the
next statement or much later. Now the end of a statement that may have let go of such a cycle is a drop point too
(`_cycle_drop_point`), and the cycle goes before the next statement runs.

- **Which classes ask.** `ClosingStores.holders_of_goodbyes` walks the graph of who holds whom backwards twice: from
  every class with a `dispose_foreign_resources()` to the classes on a cycle that lead to one, and from those to everything that holds
  them, a box around a cycle too. The answer is kept in `LoweredProgram.goodbyes_in_cycles`. A build that swaps code
  counts every cycle, since a save may add the `dispose_foreign_resources()`.
- **Which statements ask.** One that overwrites a value of such a class (`release_overwritten`), throws one away
  (`discard`, `release_later`), or calls a function of a `List` or a `Dictionary` of them other than `append`,
  `prepend` and `insert`. A `return` and the end of a block ask for what they let go of when no drop point stands
  there. `Counting.await_a_goodbye` notes it and `let_the_goodbye_come` asks once, after everything the statement
  held is let go and after its lock is given back. The library's own functions never ask: the statement that called
  them does, when the list is whole again.
- **It counts as an event.** The object that was let go is often not the one that waits as a suspect: of a pair that was
  joined, only the one whose store closed the cycle is. Letting go of the other lowers a plain count and nothing more,
  so a statement that only asked would find the search not due and leave the pair for the next drop point.
- **What it costs.** At such a statement a word goes down by one and is compared, as at every drop point, and the search
  comes after as many events as before. The first values of an object being made let go of nothing, so they never ask.

**When it applies:** to a program with a `dispose_foreign_resources()` that runs when a cycle is freed.

**When it does not apply:** a program whose cycles run no `dispose_foreign_resources()` is compiled as before, without a single such call.

**What a program can observe:** the `dispose_foreign_resources()` calls of a cycle run before the next statement, as long as the program keeps
few such objects ([memory.md](../../documentation/memory.md#every-other-cycle-is-freed-by-a-count-that-knows-it) says how
many); otherwise at a later search, as before.

## A cycle let go where its function runs once is freed there

mortaro/spite#1487. The search for cycles runs less often the more objects it kept the last time, so a structure of a
hundred thousand objects that hold each other stayed in memory long after its last name was gone: made in a function
the program calls once, it waited for the end of the program. Now a drop point in a function that surely runs once, and
outside every loop of it, makes the search due at once (`_cycle_drop_point_at_once`), so the cycle goes before the
next statement runs.

- **Which functions run once** (`lowering/once_drop_points.spite`, once the whole program is lowered): the start
  (`_start`), and a function called from exactly one place in the whole program, when that place stands in a function
  that runs once and outside every loop of it. A function whose address is taken, that starts a thread, that the
  runtime names or that a fault reaches is never one, and neither is a resumable one.
- **Outside every loop** means a block in no cycle of the function's blocks (its strongly connected components). So a
  loop the lowering writes itself, around a call of a function value or a walk of a list, counts as a loop too.
- **What it does.** It sets the word the events count down to zero and asks `_cycle_when_due`, which collects as a
  drop point does when the search is due: only where no other thread runs code of the program, and never inside a
  search that is running. It is the same drop point, so a search can already come there today; only its moment is
  decided. Inlining weighs it as nothing, like a drop point.
- **What it costs.** Nothing in a loop: each such drop point runs at most once, and its search walks what the
  suspects reach, once. Beside a million living objects fifty such statements walked them fifty times, 6 seconds for
  what took 2 milliseconds. So these searches have a budget: what they walk and don't free is added up
  (`_walked_for_nothing`), and once that is more than twice the largest such walk and 4,096 objects, the drop point
  counts an event like any other. All of them together walk at most about three times the largest structure for nothing.
  And where several names end together, only the last one's drop point searches. A program without cycles has no drop
  points and is compiled as before.

**When it applies:** to a program that collects cycles, in both builds, since the moment of a `dispose_foreign_resources()` can be seen.

**When it does not apply:** a function called from two places, in a loop or through a function value; there the
search comes as before.

**What a program can observe:** a large cycle let go in such a function is freed, and its `dispose_foreign_resources()` calls run, before the
next statement, unless the searches before it used up the budget; then it goes at a later search. A build with hot reload has more
drop points, since it copies and lets go more, so it uses the budget up sooner. Checked by:
tests/memory/a_ring_let_go_once_is_freed_there, tests/memory/searches_that_free_nothing_have_a_budget.

## A function value leads only to what flows into it

A function value holds the object its function is called on, so a cycle can run through it. Which classes that may be is
asked for each place that keeps one: an attribute of a class, or the items of a list class. The answer is the classes
whose functions [flow into that place](proofs.md#a-call-through-a-function-value-reaches-what-flows-into-it)
(`FunctionValueReach.stored_at`). A `door.on_open` that is only ever given `bell.ring` leads to `Bell`, and to no other
class one of whose functions is taken somewhere. Before, one function of a class taken as a value made the class
reachable from every function value of the program, so classes that can never form a cycle were marked, counted at
their drop points and walked.

- **A library class that keeps a function it is given** (`Spite.Attribute`, a `List` of functions) is followed the same
  way, for each class it is made for. An `Observer` leads nowhere, as before: it
  [holds its subscribers back](proofs.md#a-function-subscribed-to-an-observer-holds-its-owner-back). A library function
  that only calls what it is handed (`each`, `map`) keeps nothing, so it leads nowhere either.
- **A function that is called through another one**, because [it also takes
  null](../../documentation/functions_and_operators.md#a-function-that-also-takes-null-fits) where the place never hands one, leads to the
  function value behind it, and from there to what flowed into that one.
- **Where the flow is not known** (a value cast from a union, answered by a foreign call), the place leads to every
  class one of whose taken functions has the place's parameters and answer, and to every class with a taken function
  when none has.
- **What stays wide:** a union or a `type` that a function value fits leads to every class one of whose functions is taken,
  and so does every place in a prompt or a `--hot-reload` build, where a later line may let another function flow in.

**What a program can observe:** nothing but time and size. A real cycle through a function value is freed where it was.

**Lives in:** `low_intermediary_representation/lowering/closing_stores.spite` (`add_what_is_held`).

**Checked by:** tests/functions/a_function_value_leads_only_to_what_flows_into_it,
tests/memory/a_function_value_stored_in_another_object_is_freed, tests/memory/an_own_function_value_set_by_index_is_freed,
tests/memory/a_copied_class_keeping_its_own_function_value_is_freed, tests/memory/function_value_read_through_a_type_is_freed,
tests/memory/a_cycle_through_a_function_that_also_takes_null_is_freed,
tests/memory/a_ring_in_a_list_of_a_type_is_freed, tests/memory/a_link_from_a_list_of_a_type_keeps_its_parent.

## A store into an object no object holds closes no cycle

A store closes a cycle only when the value stored can reach its holder, and an object no other object holds can be
reached by nothing: a cycle needs every one of its objects held by another. So the compiler proves, before it writes
the closing stores (`low_intermediary_representation/lowering/unreached_holders.spite`), the holders that only locals
and parameters ever hold, and a store into one marks no suspect, whatever it stores. One proof over the program's
stores and calls, for attribute stores and `append`/`set_at` alike:

- **What keeps a value.** A parameter is kept by its function when it, or a local copied from it, is stored (as an
  attribute's value, or handed to a parameter that is kept, a constructor's included), returned, taken with a
  function value, handed to a shape, a function value or C, or boxed. A receiver is kept when the function it is
  called on keeps `this`. A function the program does not build keeps every argument; one the compiler writes in place
  (`_write_value`) keeps its arguments but not its receiver. Functions that call each other in a circle get
  [one answer together](#a-question-that-runs-in-circles-is-walked-once).
- **What no object holds.** A local just assigned an object made there by a constructor that keeps no `this`, from
  that assignment until the function first keeps it, read in order: a branch that falls through counts in both
  ways, a branch that always leaves (`return`, a stop) does not, and a loop counts what its whole body keeps before
  its first pass. An attribute of such a local whose objects only their owner holds: every store of the attribute
  stores an object just made (by a constructor that keeps no `this`), no read of it is kept anywhere, no `copy()` of
  its class is built and nothing writes it by reflection. So a tree built downward (a node made, its children
  appended, then the node returned) and a list filled before it is handed on mark nothing. A parameter (not `this`) of a function the
  program calls only directly, never as a value, not a constructor, `dispose_foreign_resources()`, an operator's function or a function the
  compiler calls itself, when every call passes a holder no object holds. In a prompt or a `--hot-reload` build, or a
  program that calls by reflection (`Spite.Call`), parameters are not followed, since calls are made that the build
  does not see.
- **Why it is safe.** Such an object lives only in frames for its whole life, so no slot of any object points at it,
  and it is in no cycle; a store into it cannot close one. Anything the proof cannot settle keeps its suspect.

The same proof leaves out the drop point of a local that only ever holds such objects: letting it go cannot leave
a cycle that was held from outside, and any cycle its object held is checked at the next drop point.

**What a program can observe:** nothing but fewer suspects and drop points; a cycle is freed as before, at the
latest at the next drop point.

**Checked by:** tests/optimizing/a_tree_built_downward_marks_no_suspect.

## A question that runs in circles is walked once

"Does this function keep what it is given?" leads to the same question about every function it hands the value to, and those may hand it
back. `lowering/circle_walk.spite` answers such questions with one walk over the calls:

- **A question that is being worked out** is put on a stack. One that comes back to a question on the stack notes how far back it leads, and goes on.
- **A question that leads no further back than to itself** ends its circle. If nothing was found on the way, the answer is no for all of the circle.
- **As soon as something is found**, the answer is yes for everything on the stack: each of those questions leads to one that is still being worked
  out, and that one led here.

So each question is walked once, however the calls run. Before, an answer that rested on an open question was thrown away and worked out again, and
16 classes that all held each other kept the compiler busy for more than 40 minutes (mortaro/spite#1702).

**What a program can observe:** nothing, the answers are the same. A build takes less time.

**Lives in:** `low_intermediary_representation/lowering/circle_walk.spite`, asked twice by `lowering/unreached_holders.spite`: for the values a
function keeps, and for the parameters that only hold what no object holds.

**Checked by:** tests/memory/classes_that_hold_each_other_are_walked_once, which [counts the walks](architecture.md#counting-the-walks).

## An object may hold itself before it is made

A store into an object that nothing holds yet closes no cycle, so the defaults of a class and the first stores of its
constructor marked no suspect. That is wrong once the object has handed itself out: `var act: Function<Nothing> = rest`
stores a function value that holds the object, `var acts: List<Function<Nothing>> = [rest]` a list of them, and
`var act = chosen()` may answer one. Such an object was never freed, nor were its texts and the function value.

The same walk that finds the holders no object holds (`lowering/unreached_holders.spite`, `this_is_kept`) reads each
function in order and notes on every store into `this` whether `this` was kept by something before it, the stored
value included (`Assign.Attribute.may_hold_its_object`). Such a store marks the object a suspect when its value may
close a cycle, also in a default and in a fresh slot.

**When it applies:** to a class that hands itself out while it is made and whose cycle no simpler proof frees, for
example one whose function attribute is replaced somewhere in the program.

**When it does not apply:** a function value that [holds its owner back](proofs.md#a-function-value-bound-to-its-own-owner-holds-it-back)
and a part that links back without a count hold nothing, so a class whose function attribute is only called marks no
suspect and is never searched.

**What a program can observe:** the object is freed, with its `dispose_foreign_resources()`, when its last other holder goes.

## Counts are atomic only in a program with threads

Taking and letting go of a count is a plain addition and subtraction on the object's count, unless the program can
run code on another thread: one that starts pool work (a banded loop included), makes work and calls a function
that waits (a thread of the pool runs it), or makes a `ForeignCallback`, which C may call from a thread of its own. Only such a program takes a count with a locked
addition (`lock inc`) and lets one go with a locked subtraction; the allocator's own lists take their lock only there
too. Whether threads can enter is asked once, before anything is lowered
([Whether threads can enter is asked before lowering](#whether-threads-can-enter-is-asked-before-lowering)), and the
generator and the passes that write counts (`released_in_place`, the free functions) read that answer.

```gdscript piece
func Counts() {
    var names = List<String>()
    names.append("ada")
    console.print(names.count)
}
```

Nothing here starts a thread, so the text's count is taken and let go with plain arithmetic. What a moron can
observe: the time. A program with frame work and no pool work runs its tasks on its own thread and counts
plainly, unless it calls a function that waits, which a thread of the pool may run for it.

## Whether threads can enter is asked before lowering

A program's functions are lowered each alone, in parallel, before they are joined, so a mark one function's lowering
left (a callback it writes, a thread it starts) would reach the others only after they were written. The answer is
therefore asked of the built program before any function is lowered (`Waits.lets_threads_enter`): threads can enter
when it starts pool work or a banded loop (`Waits.started_in_parallel`), reaches a `ForeignCallback`
(`Waits.has_callbacks`), or makes work and calls a function that waits, which a thread of the pool may then run for it
(`helped`); a hot reload keeps the running program's answer (`threads_like_the_running`). In a build that swaps code
they always can (`Environment.swaps_code`): the next save may bring the first call that waits, and the routines every function
shares can't be swapped under the running program. A program whose only work
is frame work that calls nothing that waits runs on one thread and counts plainly. `Lowering.answer_whether_threads_enter`
gives it to `LoweredProgram.answer_whether_threads_enter`, once, and every pass reads the same `uses_threads`; reading
it before it is answered stops the compiler, and lowering a thread's start or a callback where the answer is no stops
it too (`FunctionLoweringState.note_it_uses_threads`), so a missed way in is a compiler crash, never a plain count
on two threads. Every halt the compiler writes and every crash report enter the crash gate by that answer
([The first crash stops every thread](#the-first-crash-stops-every-thread)), the lock-ring report of a program whose
threads come only from a callback included.

**What a program can observe:** nothing; a program whose threads came only from a callback reports one crash
instead of possibly two.

## Plain counts where no other thread counts a class

In a program with threads, most classes are still counted by one thread only: a worker that sums numbers never
touches the program's `Point`s. The proof [no other thread counts a class](proofs.md#no-other-thread-counts-a-class)
finds every class whose objects code on another thread can count, and every count of an object of any other class
is plain arithmetic, in the whole program, while the classes another thread counts keep their atomic counts.

```gdscript piece
func PlainCounts() {
    var summer = Summer(1000000)
    var sum = summer.total()
    var points = List<Point>()
    var index = 0
    while index < 1000 {
        var point = Point(index, index * 2)
        points.append(point)
        index = index + 1
    }
    console.print(sum, points.count)
}
```

Where the compiler runs `summer.total` on a worker, that worker lets go of `summer` when it is done, so `Summer` counts atomically; the
thousand `Point`s and their list are counted only by the program's own thread, so each append takes its count with
a plain addition and the list's release lets each go with a plain subtraction.

A count is plain where its object's class is known while compiling: a name's, a parameter's, an argument's, an
attribute's or an item's declared class, or [every class a union or a `type` there may
hold](#a-union-a-type-or-a-function-value-no-other-thread-counts). A count whose class is not known there (a count the
compiler's own machinery writes, `_release` itself when it is called rather than written in
place) stays atomic in a program with threads. A program that makes a `ForeignCallback` counts atomically only the
classes [the callback's code can count](proofs.md#a-callback-counts-only-the-classes-it-reaches). What a moron can observe: the time
(`plain_reference_counts_where_no_thread_reaches_a_class`, 25.6 ms with every count atomic, against 22.4 ms with
no thread at all). `tests/programs/plain_counts` and `tests/classes/thread_counted_classes` (a class counted on both threads, beside
one only the program's thread counts) show it.

## A union, a type or a function value no other thread counts

A value declared as a union is counted plainly when no other thread counts any member, and one declared as a `type`
when no other thread counts any class that fills it. A function value is counted plainly when no code on another
thread names one. A union with a number keeps its lock: the number may lie in an object of its own,
and no proof says which thread counts that object.

```gdscript piece
union Pet {
    Cat
    Dog
}

func raised(seed: Integer): Integer {
    var pets = List<Pet>()
    var oldest: Pet = Cat(seed)
    pets.append(oldest)
    return pets.count
}
```

Where a loop's passes run in bands and only they make cats and dogs, `oldest` and `pets` count without a lock, as a
local of the class `Cat` did before. What a moron can observe: the time. `tests/optimizing/plain_counts_of_a_union` and `plain_counts_of_a_function_value` read the low
representation, and a build that
[watches every count](architecture.md#a-test-build-watches-every-count) checks it while the program runs.

## A class only a band's passes make is counted plainly

A loop over a list's positions that [runs in bands](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands)
runs its passes on other threads, so every class its passes name would be
[counted by another thread](#plain-counts-where-no-other-thread-counts-a-class) and take locked counts everywhere
in the program. A class whose every object the passes handle was made by the pass itself is the exception: an
object one pass made is seen by no other band, and by the rest of the program only once the bands are joined, so
two threads never count it at once.

```gdscript piece
func transformed(): Shape {
    var tallies = List<Tally>()
    var round = 0
    while round < _rounds {
        var tally = Tally(round * shape.seed % 13)
        tallies.append(tally)
        round = round + 1
    }
    shape.total = shape.total + tallies.sum_value()
    return shape
}
```

Each `Tally` and the `List<Tally>` are made in the pass and dropped in it, so both keep plain counts; the `Shape`
items are reached through the list and keep locked ones.

**Why the output cannot change.** The proof that lets the loop band follows where every value its passes handle
comes from ([passes that write only what they alone reach](proofs.md#passes-that-write-only-what-they-alone-reach));
it records each class some value of which was made in the pass (`Writes.fresh_classes`), and the type of every
value that was not, and of everything a pass writes through its item (`Writes.held_types`), since a write there
may let go of what the slot held. [No other thread counts a class](proofs.md#no-other-thread-counts-a-class) then
walks each band on its own, and leaves out of its classes those made in the pass that nothing held can reach
(the held types followed through the attributes that have a slot, list items, union members and shape fillers).
Code that only ends the program counts every class it names, since the proof does not follow it.

**What a program can observe:** the time. Only a loop over positions that bands is covered; an `each_<member>()`
walk in bands, pool work and overlapped calls count every class they name, as before. A class reached through
an item stays locked: two items may share an object the passes only read, and the bands check only what they
write is held once.

**Checked by:** tests/optimizing/plain_counts_in_bands.

## A function only one thread runs counts plainly

A program whose loops run in bands has other threads only while a band runs, and the code around the bands runs
alone: the bands are started and joined inside one function, and once the join answers, every count a band took
or let go is settled. A count in a function no band and no overlapped call can reach is therefore
plain arithmetic, whatever its class, even a class the bands count too, a union, a shape or a function value's
captured object.

```gdscript piece
func gathered(shapes: List<Shape>): Integer {
    var even = List<Shape>()
    var index = 0
    while index < shapes.count {
        var shape = shapes[index]
        if shape.seed % 2 == 0 {
            even.append(shape)
        }
        index = index + 1
    }
    return even.sum_total()
}
```

The bands of `reshape` read and write every `Shape` and the `List<Shape>` that holds them, so both classes are
[counted by another thread](#plain-counts-where-no-other-thread-counts-a-class). `gathered` runs only after
`reshape` has joined its bands, and nothing a band runs calls it, so its appends count each shape with a plain
addition and `even` is let go with a plain subtraction.

**Why the output cannot change.** [A function only one thread runs](proofs.md#a-function-only-one-thread-runs-counts-plainly)
walks everything the compiler starts on the pool and everything it reaches, the same walk that keeps code run at
once from building a list's index. A function the walk does not reach runs only on the thread that started the
program while no other runs, so no two threads ever update one count at once in it. The lowering then follows
every call it wrote from every other function and counts atomically again any plain function one reaches. A
program that hands a function to C (`ForeignCallback`), keeps work running past the block that started it, or is
built for the prompt or hot reload counts as before.

A function both the bands and the code around them call (the library's list and text functions, mostly) is written
once, and [asks before it locks](#a-function-both-kinds-of-code-call-asks-before-it-locks).

**What a program can observe:** the time. A count is still the read and write of one word,
so the gain is the lock: about twenty cycles a count on Mortaro's machine.

**Checked by:** tests/optimizing/a_function_only_one_thread_runs_counts_plainly (low IR: no locked count in the function after the join).

## A function both kinds of code call asks before it locks

A band and the code around the bands often call the same function: `append`, `slice`, a tree's `each`. In the band its
counts need a lock, around it they don't. Such a function is written once, and each of its counts asks the pool first:

```text
cmp dword [pool.unfinished_works], 0
je  over the next byte
lock
inc dword [object + 8]
```

The pool counts the works it was given and that aren't finished (`_unfinished_works` in `lowering/pool_writing.spite`). While it
says 0 the jump passes over the `lock` byte, and the same instruction counts plainly.

**Why it is right.** The number goes up before a work can be taken, and a work takes it down after the last thing it lets
go of. So code that runs beside a work, or in one, never reads 0. Code that reads 0 runs on the program's own thread, which is
the only one that can start a work, and it is busy counting. This holds only in a program where every other
thread is one of the pool's, which is what [the proof](proofs.md#a-function-only-one-thread-runs-counts-plainly) asks for the
whole program before it says anything about a function.

**When it applies:** to each function that code run alone calls and other code reaches as well (`AskingCounts` in
`low_intermediary_representation/asking_counts.spite`). A function only the pool's works reach locks without asking, and a function
only code run alone reaches counts plainly without asking. The function that hands a loop to the bands asks as well, and so does what
its passes call, since a list too short for bands runs in order on the program's own thread. A list of one worker, which moved
5,000,000 references, took 140 milliseconds there with locked counts, and takes 27 ms without.

**What it costs.** Nine bytes for each count, a load and a jump the processor guesses right. Before, each of these functions was
written twice, and in the compiler itself the second copies were a third of its code.

**What a program can observe:** the time and the size of the executable.

**Checked by:** tests/optimizing/a_count_in_a_pass_asks_the_pool_first.

## Registers are given out ahead of the writing

Which register or frame slot each value of a function lives in depends on that function and on nothing another one left
behind, and working it out is most of what the generator does. So the generator takes the functions in stretches of 1024,
gives out the registers of a whole stretch first (`Emitter.emit_a_stretch`, a `map`, so it runs on every thread), and
then writes the machine code of the stretch one function after another, as before. The executable is the same to the last
byte on any number of threads.

- **Why in stretches:** what is known of a function's values takes more memory than its code. A stretch keeps it for 1024
  functions, never for the whole program.
- **What only the giving out needs goes at once:** where each value starts and ends, what it weighs and in which blocks it
  is read take most of that memory, and the writing never asks for them. They stand in a class of their own
  (`AllocationWork`), which is dropped as soon as the function has its registers. So at most one function for each thread
  has them at a time, not a whole stretch. `Allocation.let_go_of_the_work` drops it by hand; it goes when the compiler
  sees by itself that nothing reads an attribute any more (mortaro/spite#1410).
- **A written function is let go:** nothing reads a function's blocks once its code is written, so the
  end of a stretch gives their memory back (`Direct.let_go_of_the_written`). A build whose functions are replaced while
  the program runs keeps them (`Patched`), since a reload writes from them again.

**When it does not apply:** a build whose functions wait for their first call, which gives out nothing for them; the copy
of a function that counts alone, whose registers are given out as it is written.

**What a moron can observe:** the time of a build and the memory it takes.

**Lives in:** `generators/x64/emitter.spite`, `generators/x64/allocation_work.spite`.

## Small blocks come from the compiler's own free lists

Every object, list storage, text and task frame used to be one `HeapAlloc` and one `HeapFree` (about 60 ns each on
Mortaro's machine). The generator now writes its own allocator into every program that allocates
(`generators/x64/small_blocks.spite`): a block of up to 1016 bytes takes one of 127 size classes, 8 bytes
apart from 16 bytes up, and comes from that class's free list; a class whose list is empty carves blocks from a
64 KiB chunk taken from the system (the `pages` primitive), and a freed block goes back on its class's list. Larger blocks
are the system heap's, and a thread keeps some of those it lets go of ([below](#a-thread-keeps-the-large-blocks-it-lets-go-of)). Each block carries 8 bytes in front of it, its tag: its size class and whether it is
live or free, in a program with threads the number of the thread that owns it, and the class number of the object
made in it ([below](#the-allocators-tag-carries-the-class-number)). With size classes 8 bytes apart an object of 40
bytes takes a 48-byte block with its tag; 16 bytes apart, every object whose size is a multiple of 16 lost 8 bytes
to the rounding.

- **The size class is worked out while compiling.** An allocation whose size is a constant (every object, every
  box, every frame) of up to 1016 bytes is written in place: a load of its class's list head, a test, two moves to
  unlink the block, its tag, and the stores that clear it, with a call to the shared routine only when the list is
  empty. Up to 120 bytes are cleared by one store for each 8 bytes, more by a loop of five instructions that stores 16 at a time
  (mortaro/spite#84). In a program with threads the place first finds the thread's own lists through its thread slot (two loads
  and two tests), and calls the routine when the thread has none yet. A size known only at run time calls the
  shared routine, which works the class out from the size.
- **Freeing is a few instructions in place**: the block's tag gives its class, the block is marked free and pushed
  on its list. In a program with threads the block is pushed in place only when it belongs to the thread freeing it
  (the owner's number in its tag is the thread's own); a block of another thread's, or a thread with no lists yet,
  calls the shared routine. A block of the system heap goes back to it.
- **Threads**: in a program with threads every thread keeps its own lists in a block of its own, found through a
  thread slot read straight from the thread's own block (`gs:[0x1480]`), so no allocation takes a lock. A block
  freed on another thread than its owner's is pushed with one compare-exchange onto the owner's returned list,
  which the owner takes back whole, with one exchange, when its own list for a class runs dry. When a thread that
  pool work started finishes, its lists are kept for the next thread that starts, so starting threads again and
  again does not grow the memory.
- **Nothing is silent**: memory is cleared as `HeapAlloc` cleared it (a grown block's new bytes are 0), freeing
  memory twice stops with `the program freed the same memory twice`, freeing or resizing a pointer the allocator
  never handed out stops with `the program freed memory it never allocated` (or `resized`), a size past 2^40 bytes
  stops with `the program ran out of memory`, and so does a failed chunk.

Nothing counts the blocks: no counter is kept beside an allocation or a free. Only a `--debug-memory` build
keeps the two counts it reports at exit, and it puts 32 bytes in front of every block: the next and previous live
blocks (one list of every live block, under a lock of its own), the size asked for and the class of the object
made in it (0 for memory that is not an object). Fresh memory is `0xA5` there: every `Allocate` names how many of
its first bytes the code relies on as zero (`zeroed_bytes`: an object's header and attributes, but not a `Buffer`'s
room after them; a task frame, the header of a work block, a `ForeignCallback` block, an object the compile-time
evaluation writes out whole), the allocator writes those zeros and fills the rest, and its resize moves the bytes it
keeps into a new block whose new bytes are `0xA5`. The frame room an object placed in its frame gets is filled the
same way past its zeroed bytes. The compile-time evaluation fills the memory it allocates the same way, so what it
folds is what the program would read. In every build, a text handed to a foreign function is read at its end byte just
before the call: when that byte is zero the text's own bytes are passed, and otherwise a copy that ends in a zero
byte, freed right after the call (D1748). The byte is never written in place, since the room past a text's bytes
can belong to something else, so no build relies on fresh memory for it. At exit, when the allocations and frees differ, it walks the list
once and prints `spite: --debug-memory: N allocation(s) leaked` and a `  <Class>: N leaked object(s)` line for
each class with objects still live, before `allocations: N frees: N`. None of it is in any other build: the
routines, the list and the report function are written only for `--debug-memory`.

**When it does not apply:** a program that allocates nothing carries none of it; blocks above 1016 bytes come from the
system heap; a `--debug-memory` build calls its routines for every allocation and free.

**What a moron can observe:** only the time and the memory. Memory freed into a class serves smaller sizes too
([below](#a-free-block-is-cut-into-smaller-ones-before-a-new-chunk-is-taken)), and larger ones once its whole chunk is free
([a chunk whose blocks are all free goes back to the system](#a-chunk-whose-blocks-are-all-free-goes-back-to-the-system)). A pointer the program frees and then uses is reused sooner than the system heap reused it, so a
fault of the compiler that reads freed memory shows at once instead of by luck.

```gdscript piece
var count = 0

func Points() {
    var index = 0
    while index < 1000000 {
        var point = Point(index, index)
        count = count + point.x
        index = index + 1
    }
}
```

Each `Point` (two `Integer`s) is its size class's list head popped and pushed back, with no call into the system; measured on
the cases in the report (`objects_that_never_leave_their_function_live_in_the_frame`, `report_over_records`, ...).

**Checked by:** tests/optimizing/a_loop_finds_its_free_blocks_once.

## A free block is cut into smaller ones before a new chunk is taken

mortaro/spite#84. A freed block goes on the list of its size class, and only that class took from it. A program that let go of
many large objects and then made many small ones held both: the free blocks of the first and new chunks for the second.

```gdscript piece
func FreeBlocksAreCut() {
    var kept = some_of_many_texts()
    var chain = chain_of(600000)
    console.print(kept.count, chain.number)
}
```

`some_of_many_texts` makes 40,000 texts of 900 letters and keeps each fourth. No page is all free, so nothing goes back to the
system. The chain's objects took 14 MB of new chunks beside 27 MB of free blocks. Now they lie in those blocks.

Before the shared routine takes a new chunk from the system, it looks for a free block at least twice as large as the one asked
for, from the largest class down (`cut_larger_free_blocks` in `generators/x64/small_blocks.spite`):

- It cuts the block into blocks of the asked size, one after the other, and goes on with the next block of that class until it
  has at least 32 of them. So a run of new objects lies side by side (D5614), and the look over the lists is paid once for 32.
- What is left of each block goes on the list of its own size. 8 bytes are too few for a block. They count as cut away from
  the chunk, so the chunk still goes back to the system once all its blocks are free.

**Why it never takes more memory.** Blocks are only cut when the thread has no free block of the asked size and its chunk is used
up. So the blocks of a size never come to more than that size needed at its peak and one round of cutting. Before, the thread held the
sum of the peaks of all sizes. That is still the most it can hold.

**When it does not apply:** small free blocks aren't joined into a larger one. Only a whole free chunk or page does that, through the
system. A block less than twice as large stays whole, because it would give one block and a rest. A `--debug-memory` build, a REPL
session and a build that swaps its code keep each block in its class, since they find their blocks by it.

**What a program can observe:** the memory.

- **Checked by**: tests/optimizing/free_blocks_are_cut_for_smaller_objects

## The first thread's free blocks stand at a fixed address

mortaro/spite#196. In a program with threads an allocation finds the lists of its thread through the thread slot: it reads the
slot's number, tests it, reads the lists' address and tests that. A program without threads has one set of lists in its
data, and takes their address as a constant.

The thread the program began on now has its lists in the program's data too. `_start` puts their address in the thread slot before
anything is allocated (`emit_the_starting_routine` in `generators/x64/small_blocks.spite`), so code that asks the slot finds the same
lists. And a function [only that thread runs](#a-function-only-one-thread-runs-counts-plainly) doesn't ask:

```gdscript piece
func chain_of(length: Integer): Piece {
    var first = Piece(0)
    var made = 1
    while made < length {
        var piece = Piece(made)
        piece.next = first
        first = piece
        made = made + 1
    }
    return first
}
```

| | before | now |
| --- | --- | --- |
| find the lists | 2 loads, 2 tests | the address, as a constant |
| let go of an object | the same, then a load and a comparison with the thread's number | the address, then one comparison with 0 |
| let go of an object [only this thread makes](proofs.md#objects-of-a-class-made-on-one-thread) | the same | the address |

The first thread's number is 0. A block whose tag holds another number came from a thread of the pool. Its free calls the shared
routine, which hands it back to its thread.

**When it does not apply:** code that a band or started work reaches, and a function that starts work itself. A program that hands a
function to C, since C may call it on any thread. `--debug-memory` builds, REPL sessions and builds that swap their code.

**What a program can observe:** the time. The program asks the system for its thread slot when it starts, and no longer at its
first allocation.

- **Checked by**: tests/optimizing/the_first_thread_finds_its_free_blocks_without_asking,
  tests/optimizing/objects_of_other_threads_go_back_to_them

## A loop on the first thread lets objects go without asking

mortaro/spite#196. An object goes with a call of `_free_<Class>`, which is written once for all code. Any thread may run it, so it looked for
the lists of its thread, compared the thread the block came from and asked at every count whether to lock, also when only
[a function one thread runs](proofs.md#a-function-only-one-thread-runs-counts-plainly) called it.

```gdscript piece
while round < 200 {
    ledger.enter(round)
    round = round + 1
}
```

Each round makes an `Entry` and lets the one before it go. A call in a loop of such a function now goes to a copy, `_free_Entry$alone`
(`low_optimization_passes/frees_on_the_first_thread`). Only the first thread's code calls the copy, so it is a function one thread runs
as well: it counts plainly and finds [the lists at their fixed address](#the-first-threads-free-blocks-stand-at-a-fixed-address). When it lets go of
what the object held, it calls the copies for those classes too. With the fixed address this saves 14 instructions for each object made and let
go, counted over 1,000,000 of them.

**When it does not apply:** a call outside of a loop, which would cost a copy and save little. `_free_by_class`, for an object whose class isn't
known. A class whose objects only the first thread's code lets go of anyway, whose one function is enough. A program without
threads, a development build, `--debug-memory` and a build that watches the counts.

**What a program can observe:** the time, and a few hundred bytes for each class with a copy.

- **Checked by**: tests/optimizing/the_first_thread_finds_its_free_blocks_without_asking,
  tests/optimizing/objects_of_other_threads_go_back_to_them

## A loop finds its thread's free blocks once

mortaro/spite#123. In a program with threads each allocation and each free in code that bands or started work run
[looked for the lists of its thread](#small-blocks-come-from-the-compilers-own-free-lists): it read the number of the thread slot, tested
it, read the lists' address and tested that. In a loop all of them find the same lists.

```gdscript piece
func chain_of(number: Integer): Piece {
    var first = Piece(number)
    var made = 1
    while made < 100000 {
        var piece = Piece(made)
        piece.next = first
        first = piece
        made = made + 1
    }
    return first
}
```

The last low pass (`low_optimization_passes/own_free_blocks`) looks for an allocation or a free that runs in every pass of its loop. It
puts one question in front of the outermost loop around it: `r40 = the free blocks of this thread`. It calls a routine of the allocator,
which makes the lists when the thread has none yet, so the answer is never missing. Every allocation and free in the loop gets that register
(`Allocate.lists`, `Free.lists`) and neither reads nor tests the slot.

The answer always lies in the frame (`LowFunction.lists_of_free_blocks`, read by `Placement.place`), so an allocation reads once instead of
twice and tests nothing. In a processor register it cost more than it saved: in the program above the new object had to leave its own
register for it. Counted over 1,280,000 objects in a `map`, it is 5 instructions less for each.

**Why the lists stay the same.** A function stays on its thread from its start to its end. A thread that waits for the pool takes on other
work in the meantime, but on itself, with its own lists. The lists are let go of in one place only, when the function that started the
thread ends.

**When it does not apply:** a resumable step, which may go on with another thread. A function that ends a thread. `_start`, and a function
[only the first thread runs](#the-first-threads-free-blocks-stand-at-a-fixed-address), which knows its lists' address. Code outside of a
loop, and a loop that makes objects only in some of its passes, where the question could cost more than it saves. A program without threads, a `--debug-memory` build and a REPL session.

**What a program can observe:** the time.

- **Checked by**: tests/optimizing/a_loop_finds_its_free_blocks_once

## Scattered free memory is grouped while a loop fills it with objects that stay

A free list hands out the block freed last. After a program let go of many objects in any order, the list jumps all over
the memory, and whatever is made next lies just as scattered. Making the objects takes no longer. Walking them does,
because the processor waits for memory at every step.

Here a shop cancels orders in any order and then lines up new ones, each holding the next:

```gdscript piece
var open = List<Order?>()

func queue_of(length: Integer): Order {
    var first = Order(0)
    var made = 1
    while made < length {
        var order = Order(made)
        order.next = first
        first = order
        made = made + 1
    }
    return first
}
```

Measured with 1.5 million orders made and 1.3 million of them cancelled in any order, then a million new ones (middle of
7 runs):

| | made | walked once |
|---|---|---|
| each order holds the next, before | 82 ms | 80 ms |
| each order holds the next, grouped | 156 ms | 5.5 ms |

Grouping has a price, and a chain pays it back at once: whoever reads a chain walks it, and letting it go is one more walk. A
whole program that fills a list, empties it in any order, makes 700,000 linked orders, walks them once and ends takes 336 ms
instead of 571. The worst that was found is a program that links its orders again and again and then never follows a link: 1523
ms instead of 1502.

**A list doesn't pay it back.** Its objects can be fetched ahead, because their addresses stand side by side, so a walk
saves only a quarter as much. A program that fills a list again and again and empties it without a walk took 1157 ms instead
of 1074. So a loop that only puts its objects in a list isn't asked.

The compiler finds such a loop and groups the free blocks once, just before they are used: all the free blocks of one
64 KiB chunk in the order of their addresses, then all of the next. The new objects then lie nearly as they would in fresh
memory, and the processor can fetch the next one before it is asked for.

**Which loops have the case:**

- Every pass makes an object of a size known while compiling, up to 1000 bytes.
- The object is linked to one of another pass: it holds the one made before it, or is held by it.

A loop that knows how often it runs asks once, before it starts, and is not changed inside. Any other loop counts its
objects down in a register and asks after 1024.

**What happens when a loop asks** (`emit_the_grouping_routine` in `generators/x64/small_blocks.spite`). The routine does nothing unless
the thread has at least 16384 free blocks and the loop makes at least one for every two of them. Otherwise most of the
grouped blocks would lie unused: 250000 new orders walked 17 times as fast, but needed eight walks to earn the grouping
back. A loop that counts asks again once it made half as many objects as there were free blocks. Then the routine looks at
the free list, 64 blocks at a time. If they lie in more than 16 stretches, they are put with the others of their chunk, and it
looks at the next 64. It stops at the first 64 that lie together, so a block is grouped at most once until it is used and
freed again.

**What it costs the others: nothing.** Freeing, allocating and the thread's state are as they were, and the routine is only
in programs with such a loop. The first try asked at every free where the block lies, and made the compiler 8 % slower.

**When it does not apply:**

- a loop whose objects are only put in a list, a dictionary or an attribute, since a few walks don't earn the price back
- a loop that keeps only the newest object, since that is the same block again and again
- an object made only in some passes, or in a function the loop calls that was not written into it
- a list that [keeps its objects in its storage](#a-lists-objects-sit-inside-its-storage), since those take no blocks of their own
- blocks another thread freed, until their owner has taken them back
- a function that waits, and a development build

**What a moron can observe:** only the time.

**Lives in:** `low_optimization_passes/grouped_blocks` finds the loops (`objects_that_stay.spite`) and writes the question (`pass.spite`).
`--inspect=low-ir` shows it as `group the next free blocks for r7 bytes, after r8 objects made`.

## A thread keeps the large blocks it lets go of

A block of more than 1016 bytes comes from the system heap, which every thread of the program shares behind one lock. A
list that grows asks for one at each doubling and lets go of the one before, so bands that each fill a list waited for
each other there. A thread now keeps the blocks of 1017 bytes to 256 KiB it lets go of, at most 1 MiB of them, and takes
them again before it asks the heap (`take_a_kept_large_block`, `keep_a_freed_large_block` in
`generators/x64/small_blocks.spite`).

    func names_of(rows: List<Row>): List<String> {
        var names = List<String>()
        rows.each(keep_the_name)
        ...

- **Where they are kept.** The thread's own state has 38 lists behind its small ones, four for each doubling of the
  size, and the bytes it keeps. Nothing of it is shared, so nothing waits.
- **Which one is taken.** The first of the list for the size asked for, when it is large enough, or else the first of the
  next list, whose blocks all are. Nothing is searched. A block keeps its own size in the 8 bytes in front of its tag, so
  it goes back to the list it came from.
- **It reads like new memory.** The whole block is cleared when it is taken, so a growth inside it finds zeros as
  well. A block that shrinks but keeps at least half its size stays where it is and its end is cleared; a larger shrink is
  the heap's, which gives the rest back.
- **A growth moves.** Within these sizes a grown block is a new one, the bytes copied and the old one kept, and doesn't take
  the heap's lock when the thread has one that fits.
- **Which thread keeps it** is the one that lets go of it, whoever asked for it: the heap knows no owners.
- **A thread that stays asleep keeps none.** A pool thread first sleeps for at most a quarter of a second. When no work came by then, it gives
  every block it keeps back to the heap (`kept_memory_given_back`), and its free chunks to the system
  ([below](#a-thread-that-stays-asleep-gives-its-free-chunks-back)), and sleeps until there is work. So the threads of a game
  that works in each frame keep theirs, and a program that went quiet has them back a quarter of a second later. A thread wakes
  once for that and not again.

A block the thread keeps is marked as let go of, so freeing it twice stops the program as before. When a thread that
pool work ran on ends, its lists go to the next thread with its small ones.

**When it does not apply:** blocks above 256 KiB, whose pages the system hands out already cleared and takes back at
once; a thread that keeps 1 MiB already; a build that reloads code, whose large blocks are all on one list it walks.

**What a moron can observe:** the time, and up to 1 MiB for each thread that works. The program's own thread, which never sleeps in
the pool, keeps its share until it ends.

## A chunk whose blocks are all free goes back to the system

The chunks small blocks are carved from are 64 KiB each, taken with the `pages` primitive so each starts at a multiple of
64 KiB, and the first 96 bytes of a chunk are its own: where its carving has reached, the counts a sweep uses (for
the chunk and for each of its sixteen 4 KiB pages) and the bytes it has cut away. A
block's chunk is its address with the low 16 bits cleared. A thread sweeps its own lists when it asks for a block of
1 MiB or more (a new large block, or a large block grown to that size), or lets go of any large block, when what it
did since its last sweep comes to at least 16 MiB and to at least an eighth of all the chunks it holds: the new chunks
it carved, the large blocks of 1 MiB or more it asked for, and 64 bytes for each small block it let go more than it
took again from its lists (a free adds one to its thread's own count and taking a listed block takes one away, nothing
else), so a program that keeps making and letting go of objects of the same sizes never sweeps for them. So the end of a phase that let go of many small objects, which
lets go of their lists' storage too, gives their chunks back then, not only when the thread next asks for a large
block: it adds up the free bytes of each chunk
and page over every list, takes out of its lists the blocks of every chunk all of whose carved bytes are free (but
the chunk it is carving from) and gives those chunks back (`pages_given_back`). In a chunk that keeps live blocks, a
page (but the first, which holds the chunk's own bytes) whose carved bytes all lie in free blocks is given back on its
own: the blocks on it are taken out of the lists, and their bytes, those on the pages beside it included, count as
cut away, so the whole chunk still goes once every other block of it is free. Only the owner touches its lists, so the sweep
takes no lock; a block another thread let go and the owner has not taken back yet keeps its chunk.

So a phase that made a few gigabytes of small objects and let go of them (a whole-program study, the lowering's
scratch) gives them back as it ends, instead of the program keeping its peak of each size
until it ends. Measured on the compiler's own build (mortaro/spite#684): about 3 GB of free blocks were held
from the low passes on.

A program that lets go of everything and makes the same again would give its chunks back every round and fetch them again
at once: a third of the time of one that builds a tree of 524,288 objects 40 times (mortaro/spite#1364). So a thread keeps
an account. A new chunk counts as fetched again as long as fewer came than its sweeps gave back, and no sweep runs while
sixteen times that is more than all the thread asked for and let go of: the large blocks it asked for, and 64 bytes for each
small block its lists gained or lost between two looks. A phase that ends once pays nothing and is swept at once. A
program that repeats itself sweeps in its first rounds and then about once for every sixteen times it lets go of as much.

A sweep can find only what was let go of since the one before it, and it walks every free block to look. A program that kept
one object in 64 of eight million has free blocks on every page and no page that is free. There, 200 lists of a million
numbers took 9 to 11 seconds instead of 0.7, because each doubling of a list counted as enough to look again
(mortaro/spite#1441). So a sweep notes how many free blocks it left on the lists, and the next one waits until it is paid
for: four for each small block let go of since, and one for each 256 bytes of large blocks and new chunks asked for, must
come to as many. Objects that go little by little add up until then, so at most a quarter as many blocks again wait as the
last sweep left. It costs one counter in the thread's state, written by a sweep alone.

A sweep ends by setting the counts of every chunk and page it kept back to zero, and nothing is decided by the count of a
chunk's first page. So `tests/other_languages/a_growing_list_does_not_look_for_free_chunks_again_and_again` writes a one
there, and a zero says that a sweep passed. It asks for ten lists of four million numbers beside the kept objects, and
none may sweep. The system's count of touched pages would not do, since it also grows when other programs need the memory
(mortaro/spite#1887).

**When it does not apply:** a chunk with a block still live, or one another thread let go of and the owner has
not taken back, stays; a thread that never asks for a large block never sweeps; a sweep walks the thread's free
lists once to count and once to keep, so it waits until the thread has asked for an eighth of what it holds again.

**What a moron can observe:** only the memory (private bytes go down after such a phase) and the time of a sweep,
which is one walk of the free lists. A program that repeats itself keeps what one round needs.

**Checked by:** tests/classes/many_objects_take_few_mappings_on_linux.

## A program that ends looks for no free pages

A [sweep](#a-chunk-whose-blocks-are-all-free-goes-back-to-the-system) walks every free block of its thread, most of them
long out of the cache. At the end of a program the objects it kept go one after the other, many blocks become free at once,
and each large one among them asked for a sweep again. All of that memory goes back to the system a moment later, when
the program ends. In a build of the compiler by itself these sweeps took over a second after the executable was written.

So once the entry constructor has returned and the work it started is done, `_start` notes in the thread's account that
looking again never pays (`free_pages_left_alone`, `SmallBlocks.leave_the_free_pages_alone`). The condition that holds back
a sweep which would find little then holds back all of them. Objects are still let go of in the same order, and every
`dispose_foreign_resources()` runs.

The entry constructor lets go of its own names before it returns, and in the compiler those names hold all it built: the
program, its functions and their machine code. So the entry writes the same note where its body ends and at each `return`
in it, before its names go (`EntryEnds`). Where the program makes work, what it started may still run on this thread
afterwards, so the entry notes it only when none of that is running (`_scheduler_any_running`). Without it, the compiler of
landing 49 spent 0.5 of the 9.1 seconds it took for the workbench sweeping after it had written the executable
(mortaro/spite#2109).

The entry constructor's own end is treated alike: a drop point after which it only lets go of its last names doesn't
[search for cycles at once](#a-cycle-let-go-where-its-function-runs-once-is-freed-there), since the program searches once more
on its way out anyway (`OnceDropPoints.the_program_only_ends_after`).

**When it does not apply:** the note is left out of a program of fewer than 500 functions, where such a sweep is rare and the code
is better small, and the entry writes none in a build that swaps code, whose prompt runs after it. The search at the entry's end stays where a cycle may hold an object with a `dispose_foreign_resources()`, since its moment can be seen.

**What a moron can observe:** a large program ends sooner. Its memory goes back a moment later, with the program.

**Checked by:** tests/memory/a_large_program_ends_without_looking_for_free_pages.

## A thread that stays asleep gives its free chunks back

mortaro/spite#1532. A sweep runs when a thread asks for large blocks or lets go of them. A pool thread that made many small
objects, let go of them and went to sleep asks for nothing any more, so its free chunks stayed with it until the program
ended. Nobody else could use them, and it grew with the number of threads:

```gdscript piece
var sums = numbers.map(worked_out)
rest()
```

Here each call of `worked_out` makes a chain of 100,000 objects and lets it go. While the program rested, 3 MB stayed with every thread.

So a pool thread that found no work for a quarter of a second does three things before it goes on sleeping
(`emit_the_returning_routine` in `generators/x64/small_blocks.spite`):

- it gives the [large blocks it keeps](#a-thread-keeps-the-large-blocks-it-lets-go-of) back to the heap
- it takes back the small blocks other threads let go of in the meantime. Only the owner can put them on its lists, and
  a thread that sleeps never does
- it sweeps ([above](#a-chunk-whose-blocks-are-all-free-goes-back-to-the-system)), without waiting for the 16 MiB a working
  thread waits for (`emit_the_sweep_of_a_resting_thread`)

The sweep takes no lock, because only the owner touches its lists. It is left out when the thread holds a single chunk, or when a
sweep would look at more free blocks than were let go of since the last one, by the same price as every other. What it
gives back isn't counted as fetched again, so it doesn't hold back the sweeps of the next phase.

**What stays half empty.** Counted in the compiler while it built itself (2,850 MB at its highest), by reading the tag of every block every 27 seconds. Four of those moments:

| Seconds since the start | Chunks | Free in them | Chunks less than half in use | A free block whose next one lies in the same chunk |
| --- | --- | --- | --- | --- |
| 86 | 13,257 | 32 MB of 828 | 3 % | 3 % |
| 301 | 26,595 | 422 MB of 1,662 | 29 % | 57 % |
| 548 | 16,651 | 633 MB of 1,040 | 63 % | 45 % |
| 575 | 1,237 | 19 MB of 77 | 25 % | 60 % |

Between the last two rows the compiler gave 963 MB of chunks back, and that didn't scatter the free blocks. A sweep takes the blocks of a whole page or chunk out of the lists and leaves the others in their
order, and after it more of them have their next one nearby. What stays half empty goes to the next objects: [a free block is
cut](#a-free-block-is-cut-into-smaller-ones-before-a-new-chunk-is-taken) for sizes that have none.

**When it does not apply:** the thread the program began on and threads a C library made, which never sleep in the pool. Work
that comes back within a quarter of a second, such as the bands of a game's frames, finds the memory where it was.

**What a moron can observe:** only the memory. Work that comes after a longer rest asks the system for its chunks again, one
for each 64 KiB.

- **Checked by**: tests/optimizing/a_thread_that_stays_asleep_gives_its_small_blocks_back, tests/optimizing/a_loop_in_bands_keeps_its_threads_blocks

## A hot-reload build finds its objects in the allocator's chunks

A reload that changes a default or moves a class's attributes has to reach every live object of the class
([hot_reload.md](hot_reload.md#a-changed-default-reaches-the-objects-already-made)). A `--hot-reload` build used to
find them on the live list a memory-counting build keeps, so every allocation and every free called the counting
routines: 32 bytes in front of every block, one lock for the whole program and two shared counts. The compiler built
that way spent 49% of a compile in those routines and 36.9 s on `tests/programs/console_error`, against about 2 s for the
optimised compiler (mortaro/spite#824).

A `--hot-reload` build now allocates as every other build does, with the small blocks written in place
([above](#small-blocks-come-from-the-compilers-own-free-lists)), and finds the objects in the allocator itself:

- each thread's lists list their chunks too (a chunk's bytes 96 to 111 link it to the next and the one before, so its
  blocks start at byte 112), and a chunk given back is taken off its thread's list first;
- a large block has 32 bytes in front of it and sits on one list of every large block, under a lock of its own;
- the allocator's tag holds the object's class number, as in an optimised build
  ([below](#the-allocators-tag-carries-the-class-number)), and a resize that moves a block keeps it.

`_reload_settle` walks the chunks of every thread's lists, each block by its size class from byte 112 to where the
chunk's carving has reached, and the list of large blocks, and hands each live block that holds an object to
`_reload_settle_an_object`, which does what the walk of the live list did, with every other thread stopped
([hot_reload.md](hot_reload.md#a-reload-settles-with-every-other-thread-stopped)). A page whose blocks are all free stays with
its chunk in such a build, so every block of a chunk can be read; a whole chunk still goes back to the system.
The walk is the program's `ObjectFinding`, set with the blocks' layout (`ReloadAdditions.lay_out_the_blocks` sets
`WalkedBlockFinding`, which walks the chunks and settles the allocator's state; a build that counts memory keeps
`LiveListFinding`, which walks the live list), so the settling asks no mode.

**When it does not apply:** a build that counts memory keeps the live list: `--debug-memory` and a program of more
than 30000 classes. A session (a REPL, where a typed line can ask `Program().live_allocations()`) and a program that
reads its live allocations walk as well and count in each thread's state
([below](#a-session-counts-its-memory-in-each-threads-state)). A save that first reads the live allocations is not swapped into a build that does not count them: the
reload answers that the routines every function shares are compiled differently, and the program starts again.

**What a moron can observe:** only the time: a development build allocates and frees as an optimised build does, and a
reload settles the same objects (`tests/reloading/hot_reload_settles_objects_in_every_block`).

## A session counts its memory in each thread's state

A build with a session (every development build, D4700, and `--repl`) must answer `Program().live_allocations()` and
`live_bytes()` the moment a typed line asks, so it once kept the counting allocator: a call per allocation and free,
32 bytes in front of each block, and one lock every thread took. The plain development build of the compiler spent
most of its time there (mortaro/spite#824). Such a build now allocates in place as a hot-reload build does
([above](#a-hot-reload-build-finds-its-objects-in-the-allocators-chunks)) and counts in the allocator's state of the
thread that allocates or frees, with no lock:

- each thread's state counts its allocations (byte 1104), its frees (byte 1112) and the bytes asked for less the
  bytes freed (byte 1120); a block freed by another thread counts against that thread, so only the sum means anything;
- a small block keeps the bytes it was asked for in its last 8 bytes, so its size class is chosen for 8 bytes more
  (blocks of 1008 bytes and less are small); a large block keeps them in its header, 16 bytes before the object;
- a resize changes the bytes by the difference and leaves the live count as it was, in place or moved, as the
  counting allocator does;
- `live_allocations()` and `live_bytes()` add the counts of the lone state and of every state in `blocks.table`;
  states are kept for the next thread, never given back, so a thread that ended still counts;
- the allocations and frees are not written inline, so each one passes the counting.

**When it applies:** a hot-reload build with a session or whose code reads its live allocations; `--debug-memory`, a
release build that reads them and more than 30000 classes keep the live list, and a reload counts as the running
program does. **What a moron can
observe:** only the time: `live_allocations()` and `live_bytes()` answer what the counting allocator answers.

## The allocator's tag carries the class number

Letting go of an object whose class is not known while compiling (`_release`, then `_free_by_class`, the pending
frees and the cycle collector's walks) needs its class number to find its free function. That number is written into
the allocator's tag, the 8 bytes in front of every block (its last 16 bits), when the object is allocated, so the
release path reads it from there and never from the object. A `--debug-memory` build reads it from the record it
keeps in front of every block, which held it already. An object that is never let go this way (a constant in the
data, inside its holder or in its list's storage) has no tag and needs none; an object placed in the frame (a short
text, a buffer, any object whose free function may still be called) gets 8 bytes of frame in front of it holding its
class number the same way. Freeing a block clears its class number, so a release of memory already let go finds no
class, as reading the freed word found none before. A program with more than 30000 classes reads the class number
from the object, as before.

What a moron can observe: one more store per allocation. It is what lets
[the next optimisation](#a-class-word-nothing-reads-is-left-out) leave the word out.

## A class word nothing reads is left out

Every object starts with two words: its class number and its count. The count is read by every retain and release;
the class number only by what tells classes apart: a `switch` or a `.class` test, a call or an attribute read through
a union or a `type`, equality between the members of a union, reflection's `.class` of a value, and the release path,
which [reads it from the allocator's tag](#the-allocators-tag-carries-the-class-number) instead. A class whose objects
none of the others can ever be handed (no union or `type` it fills, no test or reflection that names it) carries no
class word: its first attributes take the object's first 8 bytes, and the object is 8 bytes smaller. Nothing writes
the class number into it, in the heap, in the frame, in a list's storage or in the data.

```gdscript piece
var low: Long
var high: Long
var count: Integer
var is_exact: Boolean

func Sum(starting_low: Long, starting_high: Long, starting_count: Integer) {
    low = starting_low
    high = starting_high
    count = starting_count
    is_exact = starting_low == starting_high
}
```

A `Sum` nothing tells apart from another class is its count and 24 bytes of numbers: 32 bytes, a 40-byte block with
its tag instead of 48. A `Circle` with the same attributes that fills a `union Shape` keeps its word, because a
`switch` on a `Shape` reads it (`tests/unused/a_class_word_nothing_reads_is_left_out`). The decision is
`high_optimization_passes/layouts_by_use/class_words.spite`: a class a union or `type` may hold, a class a test or a
reflection names, `String`, `Buffer`, the `Spite.` classes, the scalar classes and the singletons keep their word.
The passes that took the store at offset 0 for the class number (the known headers, the frame placement, unread
objects) take it from the allocation instead.

**When it does not apply:** a build that keeps every layout (every development build), and a
program with more than 30000 classes. What a moron can observe: the memory, nothing else; reflection lists every
declared attribute as before.

## What reads an object's header and its tag

mortaro/spite#686. An object on the heap has three parts besides its attributes: the allocator's tag in front of its
block, its class word and its count. Each is kept only while something reads it.

| Part | Read by |
|---|---|
| the tag's size class | every free of the block, and the count watcher of a `Buffer` |
| the tag's class number | a release whose class is not known while compiling (`_release`, `_free_by_class`), the pending frees, the cycle collector's walks, and a hot reload looking for every live object of a class (`lowering/reload_settling.spite`) |
| the class word | a `switch` or `.class` test, a call, an attribute read or a write through a union, a `type` or a shape, equality between the members of a union, reflection's `.class` of a value, and the test whether a function value holds its owner back |
| the count | every retain and release, a text or buffer that grows in place while it is held once, and, after a free, the mark of a memory-counting build |

A crash report reads none of them: it names the place from the `.crashes` file. So the class word is
[left out where nothing reads it](#a-class-word-nothing-reads-is-left-out), and an item of a list held
[in one array per attribute](#a-lists-objects-sit-in-one-array-per-attribute) has no header at all. An item that
[sits whole in its list's storage](#a-lists-objects-sit-inside-its-storage), and a constant in the data, keep a count
that no release brings to zero, and so does every class whose objects are never counted: that word is still
there. The tag stays in front of every block: a free needs its size class whatever the object is.

## A class word takes two bytes

An object whose class word something reads keeps it, and a class number is at most 30000: the word is the object's
first 2 bytes, and the 6 after it hold attributes. An attribute of 4 bytes goes to offset 4, a `Boolean` or an enum
to 2 or 3, before any room past the count is taken, so most objects with a word and one small attribute are 8 bytes
smaller, as if they had none.

```gdscript piece
var is_written = false
var name: String
var line: Integer

func Entry(starting_name: String, starting_line: Integer) {
    name = starting_name
    line = starting_line
}
```

An object of this class is its class word, `is_written` and `line` in the first 8 bytes, its count and the pointer to
`name`: 24 bytes, a 32-byte block with its tag, where it was 32 and 40. A `String` and a `Buffer` are laid out the
same way: a `String` is 24 bytes (its mark at 2, its length at 4), and a `Buffer` 32 (its marks at 2 and 3, its count
of bytes at 4), so [a text's block](#short-text-lives-inside-its-string) is 16 bytes smaller and a `Buffer`'s 8.

The word is written and read through `LoweredProgram.class_word_write` and `class_word_read`, and `Layout`'s packing
takes 2 bytes for it instead of 8. The passes that follow a class word (known headers, the frame placement, the
evaluation while compiling) follow a store of that width.

**When it does not apply:** the same builds as above, which keep every layout and a word of 8 bytes, the `Spite.`
classes, whose attributes stay where the runtime reads them, and a member several classes keep at one shared offset,
which is placed past the count. What a moron can observe: the memory.

## A singleton still held at exit outlives its turn

At exit the singletons are let go of newest first, after the ones that use them on their way out
([architecture.md](architecture.md#the-list-let-go-at-exit)), each at its turn: its `dispose_foreign_resources()` runs and its attributes (and a
generic singleton's items) are cleared and let go of (`_destroy_{key}` in
`low_intermediary_representation/lowering/freeing.spite`). Its memory is not given back then: the turn puts the
object on a list (`singletons_kept_to_the_end.spite`), and the list's blocks go back after the last collection at
exit, the last thing before the program reports its memory and ends. So an object still holding a singleton after
its turn (an object in a cycle that the last collection frees, or one a later singleton held) counts it down in
memory that is still the singleton's. The turn never counts the singleton down, so its count, which its slot holds
one of, never reaches zero on the way, and nothing depends on every holder counting it exactly.

Before (mortaro/spite#687) the turn gave the memory back at once, so such an object wrote into freed memory: a
`Codec` of a render program holding the `Sha256` singleton, freed by the last collection at exit. Since the sweep
gives back pages whose blocks are all free
([A chunk whose blocks are all free goes back to the system](#a-chunk-whose-blocks-are-all-free-goes-back-to-the-system)),
that write could land on a page given back, and the program faulted at exit. A `dispose_foreign_resources()` at the turn also set the
count to one, so a holder letting go later freed the singleton a second time (`tests/templates/class_walk`'s `File`s holding a
`DynamicLibrary`).

**When it does not apply:** a program with no singleton.

**What a moron can observe:** nothing but when the memory goes back; `dispose_foreign_resources()` calls run at the same turns, and
`--debug-memory` balances. An object still holding a singleton after its turn reads its number attributes as they
were and its other attributes as `null`.

**`--debug-memory` checks the counts:** right before a kept singleton's memory goes back, its count must be the
one its slot holds; any other count is a holder that never let it go (or one that let go twice), and the program
writes `spite: --debug-memory: the singleton Spite.Session has 2 count(s) at exit, where its slot holds the only
one` beside the allocation balance. It is how mortaro/spite#691's holder was found: a reload had handed the
running program's function values to a class it added.

## A block written after its free stops a memory-counting build

In a build that counts memory (`--debug-memory`, a prompt or a release program that reads its live allocations) every
freed small block of 9 bytes or more gets a mark in its second word (where an object with a class word keeps its count), and taking a
block from the free lists again checks the mark first. A block whose mark changed was written after it was freed,
and the program stops with `spite: the program wrote memory after freeing it`, instead of going on with a count or
an attribute that belongs to nobody.

**When it does not apply:** a build that does not count memory; a block of 8 bytes or less, and a large block,
which goes back to the system at once; a write after a free whose block is never taken again.

**What a moron can observe:** only a program that writes memory it freed, which stops when the block is taken again.

## Maths on constants is worked out while compiling

A `+`, `-` or `*` on whole numbers whose operands' ranges are each one value, read from constants, locals and other
such operations, is worked out while compiling and written as its answer. A local given a constant is a constant
where it is read, until something assigns it again (the ranges of
[Arithmetic a range proves is not checked](#arithmetic-a-range-proves-is-not-checked)).

```gdscript piece
func area(): Integer {
    var width = 12
    var height = width * 3
    return width * height + 4
}
```

`area` returns 436 with no arithmetic left. When it does not apply: an answer that does not fit its type keeps the
operation, which halts as it would have. A division, a call and a decimal are left to the lowered program, where
[calls on constants are run while compiling](#calls-on-constants-are-run-while-compiling). What a moron can
observe: nothing but the time.
Every optimisation the compiler makes, one section each: what it does, when it applies, when it does not, what a
user can observe, and a small program that shows it. None of them changes what a program prints, returns or
crashes with; they change only its time and its memory.

## A question on a codegen type folds

`$T.is_singleton`, asked of a class a generic class is specialised for, is answered while compiling, so an `if` on it
keeps only its taken branch in each specialisation, and the other branch is never built: in `Store<Pet>` the first branch
below is not made, and so not refused though a `Pet` has no `points`.

```gdscript piece
generic $component_type

func describe(): String {
    var component = $component_type()
    if $component_type.is_singleton {
        return "one for the whole program, with {component.points} points"
    }
    return "one of many, called {component.name}"
}
```

When it does not apply: a codegen type bound to a number, a text or a `T?`, and the other questions, are read from
the class object at run time. What a moron can observe: nothing but the time, and a branch that could not be built
for that class is no longer refused (`tests/generics/a_question_on_a_codegen_type_folds`).

## Layouts by use (the design)

A class is one class to the program and several layouts to the compiler. The program sees `Player` with its forty
attributes; the compiler sees only what the program does with them, and lays out each object with what its uses
need, so an attribute a use never touches costs it no memory, no default and no release. Attributes that the
uses read together, across classes, sit together in one block that every class lays out the same way, so code
that reads them walks one dense layout whatever the class. The goal of every choice below is the least memory
for what is not needed and data laid out for the CPU cache: dense, aligned, read in order.

Everything here is decided while compiling. A program that has no class to shrink carries nothing of it: no
table, no tag, no check.

### What a use is

The compiler builds the high representation as a worklist, so when it is quiet every function the program can
reach is built and nothing else. A **use** of an attribute is anything in a built function that reads or writes
it:

- an attribute read or write in the program's code;
- a read or write through a union (`shape.name` reads `name` of every class that fills the union);
- the functions the compiler writes for the program: `deep_copy()`, the JSON and binary readers and
  writers, reflection walks (`Class.attributes.each(...)`) and templates over attributes. They are built like any
  other function, so their reads count;
- the attributes the generated machine code reads by name (a list's `_buffer` and `_length`, a library's
  `handle`, a callback's `address`, `context`, `_function` and `_cell`, a buffer's `item_count`): these always
  keep their place.

An attribute's default, in the class's `_attribute_defaults`, is not a use: it is what a use would find.

### The steps

1. **Uses per attribute.** One walk over every built function records, per attribute (`Class.name`), whether it is
   written, and every read with where it stands: the receiver of a call, the value of a local, or anywhere else.
   Reads and writes through a union record the union member too.
2. **Untouched attributes have no slot.** An attribute no use touches, whose default is pure (literals, and the
   constructors and functions of the library's collections and texts), gets no slot, and its default is not run.
   Nothing releases it, because nothing was ever stored.
3. **Attributes nothing writes are rebuilt where read.** An attribute that no use writes always holds what its
   default made. When that default is pure and reads nothing of the object, and every read stands where the
   value cannot be changed or kept (a scalar or an enum anywhere; an object only as the receiver of a call that
   does not change its receiver and does not answer it, or as the value of a local used only that way), the
   attribute gets no slot and each read builds the default in place: a number is a constant, a table is built
   where it is looked up. An object that never reads the attribute pays nothing for it.
4. **Shared blocks.** For each union, the members read or written through it that every class filling it holds
   as an attribute of the same type form a block. The compiler places that block at the same offsets in every
   filling class, right after the header, so a read through the union is one load, with no test of the class.
   A class that fills two unions takes the first union's block first and places the second's members at offsets
   free in every filler, or, when no offset is free in all of them, keeps the test of the class for that member.
5. **Dense, aligned slots.** The rest of each class is packed by size: 8 bytes (references, enums, `Long`,
   `Double`), then 4 (`Integer`, `Float`), 2 and 1 (`Boolean`, `Byte`, and the presence byte of a `T?` number),
   each at its natural alignment, so nothing pads and a `Boolean` costs one byte, not eight. Within a size the
   declared order holds, so attributes declared together and read together stay on one cache line.

### Per allocation site (the next step)

The steps above decide one layout per class from the whole program. The full design decides one layout per
**set of objects** that meet: the compiler follows each `Player(...)` it builds to every place the object can
reach (locals, parameters, attributes, lists, unions) and records the attributes read and written there. Sites
whose objects never meet another site's are laid out on their own: a `Monster` made by the level loader that only
the renderer reads carries only what the renderer reads. Where objects of two sites meet (one list, one
parameter, one attribute), the compiler either merges their layouts into the union of both, or compiles the code
past the meeting point once per layout. It chooses by cost: the bytes each object would carry for nothing, times
the objects the site makes in a loop, against the size of the code it would copy. A meeting point reached
through reflection or a function value merges, because its code cannot be copied per layout.

### Objects of one class sit together

Every object today is its own allocation. The layouts decide each class's size while compiling, so objects of
one class made in a loop can come from one run of memory for that class, freed objects of the class reused
first, so a walk over them reads memory in order. A class made at one site and never kept past its loop is a
run the loop owns.

### A list's storage is chosen while compiling

A `List<T>` holds its items in a block, and the layouts decide the block: the attributes of `T` every use of the
list reads are stored item after item (an array of structures) when the uses read most of each item's
attributes together, and attribute after attribute (one array per attribute) when each walk reads one or two of
them, as an entity system's systems do. The program's code is the same either way.

### What a moron can observe

Only memory and time: an object is smaller, and a read through a union takes one load. Reflection still lists
every declared attribute, because it lists the declaration, not the slots. A development build
keeps every attribute of its own classes in its declared place, because code
added later may read any of them; only `String` is shrunk there too (see the section on `String`'s words below).

Every layout is decided by the high pass `high_optimization_passes/layouts_by_use`, which records it as
`HighProgram.layout` for the passes after it and the lowering.

## A reflection field nothing reads has no slot

The reflection classes of `spite_standard_library/common/spite/` take every field in their constructors, and the
compiler makes them through those constructors. A field whose reader the program never reaches costs nothing: no slot
in the object, no default, no write in the constructor and no argument at the call. `high_optimization_passes/unread_fields`
looks at the whole program: an attribute of a reflection class that no built function reads is absent, its writes go,
and a constructor parameter nothing reads then goes with its arguments, unless an argument could do something (a call).
A write that goes leaves an evaluation of its object and of its value wherever one could do something, so a call or a
making whose defaults or constructor do something still runs, and the evaluation lets go of what it answered; only
literals, locals, reads and quiet makings go with the write. A making with no arguments is
quiet when `HighIntermediaryRepresentation.QuietValues` proves it, the same question an argument is asked; one with
arguments is kept, since its constructor may change what it is handed.
What such a field would have held is not worked out either: the builder asks whether its reader is queued
(`building/features.spite`), and makes the wrappers and facts only then, or a program reading one name would
build every function of the class. The default of a field read and replaced by the constructor is left out as any other
([below](#defaults-the-constructor-replaces-are-never-made)); `_not_made`, the default of a function field, only names
itself, so it does not stop that, and it is [no comparer candidate](#a-placeholder-default-is-no-comparer-candidate).

A program that reads no reflection makes none of these classes, so it is unchanged. Builds that keep everything
(`Environment.optimizes_the_program` is false) keep the slots too.

**Checked by:** tests/optimizing/reflection_unread_field_has_no_slot (high IR).

## A tree nobody asks about is not kept

Every object a tag makes stands in a tree ([markup.md](../../documentation/markup.md#a-tree-the-language-keeps)), and its place there takes two
blocks: the place and the list of the places under it. In a program where no built function reads a place, nobody can tell whether there is one:
no class declares `tree_node`, no live piece puts a child back where it stood. `high_optimization_passes/unasked_tree_places` counts the reads of
places over the whole program, and leaves out the reads that only hand a place on to the next object made. When none is left, no place is
made, and the attribute that held it goes with the other [untouched attributes](#untouched-attributes-have-no-slot).

A build that keeps everything (`Environment.optimizes_the_program` is false) keeps the places, since a save may declare a `tree_node`. Checked by
tests/memory/jsx_nested_tags_set_children, whose count of allocations is that of the objects and their own lists.

## The call declarations nothing asks are left out

`Spite.Class` holds a `List<Spite.CallDeclaration>` (the constructions its source writes,
[reflection.md](../../documentation/reflection.md#the-calls-written-in-the-source)), so every program that makes a
class object names `Spite.CallDeclaration`, its `Argument` and their lists, even when nothing reads them and
[the field has no slot](#a-reflection-field-nothing-reads-has-no-slot). `high_optimization_passes/unasked_call_declarations`
runs just before the layout is made (`layouts_by_use`), once the unread fields and untouched attributes have gone: when no built function of any other class makes, calls, holds or is handed one of them, and
no attribute still laid out holds one (a write of an absent field in `_attribute_defaults`, which goes later anyway, does not count, and the empty list it would write goes now), those classes and their functions leave the program, so they take no class
number and the program is byte for byte what it was before the classes existed. A program that reads
`.call_declarations` keeps them. Builds that keep everything (`Environment.optimizes_the_program` is false) keep them too.

## Untouched attributes have no slot

An attribute that no built function reads or writes, whose default is pure, takes no slot in its object, its
default is not run when the object is made, and nothing releases it. A pure default is made of literals, locals
the default itself declares, and the constructors and functions of `List`, `Dictionary`, `String` and `Buffer`;
a default that calls anything else (a constructor that prints, a function that counts) keeps its slot, so it
still runs once per object.
The class's defaults and every constructor's leading copy of them leave out the same attributes
(`UntouchedAttributes.leave_out_what_the_class_left`).

It applies to the library's classes and to attributes read only from functions the program never reaches: the
program's own attributes must be read somewhere, or the compiler refuses them as never read.

```gdscript piece
uses console = Console()

func Inventory() {
    var name = "sword"
    console.print(name.length)
}
```

`String` holds the inflection tables (`irregulars`, `uncountables`) beside its buffer and length. This program
never pluralizes, so no text carries them: a text is 24 bytes, its buffer and its length, and making one runs only
those two defaults.

### A default worked out while compiling leaves with its attribute

A default can also call other functions and still do nothing that anybody notices. `Build` holds
`var standard_library_path: Path = "standard_library://"`, and making a `Path` splits and joins texts. When no built function reads
such an attribute, the compiler runs its default while compiling, the way it runs [a making that ends on what it
makes](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet). A default that comes to its end, uses no singleton and changes nothing
outside of what it makes leaves together with the attribute. The items of a list written out are judged one by one the same way, so
`[Tint("red", 1), Tint("blue", 3)]` leaves when nothing reads it, and stays when a `Tint` has a `dispose_foreign_resources` or prints.

A singleton is judged by the same question. One whose defaults and constructor only fill its own attributes that way isn't made for an
attribute nobody reads. So a program that asks `build.development` in a `fallback`, which is decided while compiling, holds neither the
`Build` object nor the code of `Path` (tests/optimizing/a_setting_object_nobody_reads_is_not_made). A singleton that prints, writes or
calls the system is still made (tests/optimizing/a_singleton_that_says_something_is_still_made).

Only an attribute nobody reads is judged this way. One that is read keeps its slot, because working its default out again at each read
would cost more.

## An attribute only its bytes know has no slot

The attributes of a class are the format of its bytes, so a program that makes a `Message` from a `Buffer` keeps every one, also those it
[never reads](proofs.md#a-class-made-from-bytes-reads-every-attribute). Such an attribute takes no room in the object: the function that fills it from
bytes reads and checks the value, moves on behind it and lets it go. A text that isn't valid still makes the whole message `null`.

```gdscript title=received_messages/message.spite
var score = 0
var story = ""
var name = ""
```
```gdscript title=received_messages/received_messages.spite entry
uses console = Console()

func ReceivedMessages() {
    var file = File("message.bytes")
    var bytes = file.read_as_buffer()
    var message = message_in(bytes)
    if message {
        console.print("from", message.name)
    } else {
        console.print("no message yet")
    }
}

func message_in(bytes: Buffer?): Message? {
    fallback bytes
    return bytes
}
```
```output
no message yet
```

A program that holds a thousand such messages and prints their `name` holds a thousand names and no story.

`high_optimization_passes/filled_from_bytes` takes the write out of the fill (`Buffer.fill_Message`) when no built function reads the attribute, by its name
or through a `type`, also where the value may be `null` and the fill asks a flag first. Nothing writes it any more then, and it goes with the other [untouched attributes](#untouched-attributes-have-no-slot). A program that
writes the class as bytes too, or as `Json`, compares or walks it, reads every attribute there, and keeps them.

An attribute whose default makes an object of the program's own class (`var inside = Message()`) goes as well when [making it only fills the object
itself](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet). Its bytes are still read and checked. When the program has a `dispose_foreign_resources()` of its own, only numbers, enums and texts go: a list of objects would be let go earlier than its holder. Development builds and
sessions keep the slots, since code added later may read them.

- Checked by tests/optimizing/an_attribute_only_its_bytes_know_has_no_slot.

## Attributes nothing writes are rebuilt where read

An attribute that no built function writes always holds what its default made, so the compiler gives it no slot
and makes the default where the attribute is read, when that cannot be told apart:

- a number, a `Boolean` or an enum: the read is the default itself, a constant when the default
  [comes to one number](#a-named-bound-proves-what-its-number-proves), or a call that computes it;
- a text whose default is one literal that is [made once in the program's
  data](#a-text-literal-is-made-once-in-the-programs-data): the read is the literal's address, inside a loop and in a
  singleton too, and its length is a number known while compiling (`known_headers`). So with a private `_alphabet` of 64
  letters, `_alphabet.byte_at(place)` after `var place = value.bits_and(_lowest_six)` tests nothing
  (tests/optimizing/a_text_an_attribute_keeps_is_read_in_place);
- any other text: the read builds the text, unless it is read inside a loop;
- any other object: only when every read is the receiver of a call that does not change its receiver and does
  not answer it (the facts the compiler keeps on every function say which), or is the value of a local used only
  that way, and none of those reads is inside a loop. Its default must also be one making without items, such as `List<String>()`. A
  table with items in it that can't stand in the data (`[7, null, 3]`) keeps its slot, because filling it again at each read costs far more than a load
  (mortaro/spite#71).

An attribute whose default is a singleton (`var rules = Rules()`) is read as the singleton itself wherever it is
read, inside loops too, and takes no slot, when the singleton's defaults and its constructor only assign its own
attributes from pure values and no `dispose_foreign_resources()` of the program reads it: the singleton is the same object at every
read, so only when it is made can move, and making it does nothing a program can see. A singleton's or the entry
class's attribute keeps its slot, and so does every such attribute of a singleton that a `dispose_foreign_resources()` reads, since a
`dispose_foreign_resources()` at exit may read it after the singleton is destroyed, which the slot's count keeps from happening. What a
`dispose_foreign_resources()` reads is followed through every call it makes (`untouched_attributes/drop_reach.spite`): a singleton it
reads is one that any value it reaches has as its type. A `dispose_foreign_resources()` that calls through a function value or a shape,
names a class as a value, or that calls C in a program that makes a `ForeignCallback`, could reach anything, so there
every singleton keeps its count (`tests/optimizing/a_singleton_no_drop_reads_is_not_counted`,
`tests/optimizing/a_singleton_a_drop_reads_keeps_its_count`). See [a singleton is made on first use, by a function of its
own](#a-singleton-is-made-on-first-use-by-a-function-of-its-own).

It never applies to an attribute written anywhere outside its default, read through a union, read from an
object the read computes (`maker().items`), or whose default is not pure. A singleton's and the entry class's
object attributes keep their slots, because there is one object, so a slot costs once and a rebuild costs at
every read. A list of constants isn't built at all: [it is made once](#a-list-of-constants-nothing-changes-is-made-once).

```gdscript piece
var name = "slime"
var health = 100
var attack = 9
var loot = List<String>()

func describe(): String {
    var carried = loot.count
    return "{name} {health} {attack} {carried}"
}
```

If nothing writes `name`, `attack` or `loot`, a monster holds only `health`: `attack` reads as the constant 9,
`name` is built where `describe()` reads it, and `loot.count` counts an empty list made in place.

## A list of constants nothing changes is made once

An attribute whose default is a list written out of constants (`var _commands = ["CALL", "CD", "CLS"]`,
`var _weights = [3, 5, 8]`) holds the same items in every object of its class, always, when nothing changes it. Such a
list is written once into the executable's data: the list, its room and the items, or their addresses for texts, with
the pointers between them filled in when the executable is written and with counts that never reach zero. Reading the
attribute is the list's address. No object has a slot for it, and no code fills it, at the start of the program either.

```gdscript piece
var _commands = ["CALL", "CD", "CLS", "COPY", "DEL", "DIR", "ECHO"]

func is_a_command(name: String): Boolean {
    return _commands.contains(name)
}
```

Each object of this class used to hold seven texts' addresses in a list of its own, or, when no loop read
`_commands`, each call of `is_a_command` built the list anew.

**When it applies**, in a release build, in every class, singletons and the entry class too:

- the attribute's type is a library `List` or `Dictionary` whose items and values are `String`s, numbers of any width, decimals too,
  `Boolean`s or an enum's (written out or as `Kind.values`), never nullable, whose keys are no decimals, and its default is written out of constants, no key twice. Each
  text must be one that [lives in the data](#a-text-literal-is-made-once-in-the-programs-data);
- nothing writes the attribute outside its default, and it's read only through the object itself (`this`). Every read
  is the receiver of a call that neither changes the list nor answers it (`contains`, `join`, `each`, `count`, ...),
  inside a loop or outside, or names a local used only that way. Or every read of it is a plain read (`count`,
  `is_empty`, `list[index]`, `first`, `last`, `contains`, `index_of`) or hands it to a parameter that its function only
  reads that way or hands on to such parameters, followed through the whole program;
- nobody subscribes to a change of such a list or dictionary;
- the dictionary, or the index below, hashes what its keys say. Where [every key a program asks is a constant
  too](#a-dictionary-whose-keys-only-ever-hold-constant-texts-hashes-their-addresses) their addresses are hashed, which
  is faster and isn't known while compiling, so such a table stays its object's own.

A list of 16 items or more that may keep [a hash index](#a-list-used-as-a-set-keeps-a-hash-index) stands in the data
with its index finished, so `contains` and `index_of` are one lookup from the first search on, and nothing ever writes
the list. A shorter one never gets an index. The slots are worked out by `lowering/static_slots.spite` with the hash of
the library's `Dictionary`; `tests/dictionaries/a_dictionary_of_constants_is_made_once` fails when the two differ.

**When it does not apply** the object gets its own list as before: when a function keeps, answers or changes the list,
on an `===` between lists, a read through another object, a `type`, a union or a conversion, a `copy()` of the object,
a write by a cast constructor filling the object (from a `Json` or a `Buffer`), and for a list of objects. A development,
`--repl` or `--hot-reload` build gives each object its own list, because the next save may start changing it, and then
two objects made before the save must not share it (`tests/reloading/hot_reload_starts_changing_a_constant_list`).

**What a program can observe:** fewer allocations (`program.live_allocations()`, `--debug-memory`), smaller objects, a
smaller executable, and the time. In a Slop crowd scene each of 9,243 `Deflate`s held five such tables and every
`Sha256` two. Threads read the list without a lock, and a local that names it doesn't count it.

**Where:** the pass `constant_tables` goes early, right after the observers, so the passes after it have fewer
statements to read: a list of 43 names is 45 statements of its class's defaults. It takes out of the defaults

- each table of constants, a dictionary too, that nothing reads: it has no slot;
- each list or dictionary that is shared: its attribute has no slot either, and its making moves into a function of
  its own (`_rebuilt_<name>`), which later passes see and the lowering leaves out;
- the tables of `String` (`irregulars`, `uncountables`), which are rebuilt where read or shared, as each text would make
  them.

`HighProgram.constant_tables` names the shared ones, and `lowering/constant_tables.spite` writes each different table
once. If [a text turns out not to live in the data](#a-text-literal-is-made-once-in-the-programs-data) in a program
that writes texts in place, or the keys' addresses are hashed, `untouched_attributes` puts the table back into the
defaults (`tables_in_the_data.spite`). Why it may: [a list of constants nothing
changes](proofs.md#a-list-of-constants-nothing-changes).

## A read of a constant table by a constant key is its entry

mortaro/spite#764. When [one table in the data](#a-list-of-constants-nothing-changes-is-made-once) stands for the attribute of every
object, what it holds under a key written out is known while compiling:

```gdscript piece
var _prices: Dictionary<String, Integer> = {"apple": 3, "pear": 5, "plum": 7}

func price_of_two_pears(): Integer {
    var price = _prices["pear"]
    crash price != null
    return price * 2
}
```

The read is the number 5, and the test for `null` is decided with it, so the function answers 10: nothing is hashed and nothing is
looked up. A key the dictionary doesn't hold is `null`. The same goes for a list read at a place written out (`_names[2]`).

Reads by a key only known while the program runs look it up in the table as before. When no other read is left, the table
isn't written into the executable either.

**When it does not apply:** where the attribute is no such table (something may change it, it holds decimals or
objects, or the build is a development, `--repl` or `--hot-reload` one), a place past the end of a list, and
a read inside a function the table was handed to.

**What a moron can observe:** only the time and the size of the executable.

**Where:** `high_optimization_passes/constant_tables/entry_reads.spite`, before the tables leave the defaults.

- **Checked by**: tests/dictionaries/a_constant_key_of_a_constant_dictionary_is_its_entry

## A dictionary that never changes is looked up by its keys

mortaro/spite#2097, D5814. When [one table in the data](#a-list-of-constants-nothing-changes-is-made-once) stands for a dictionary
attribute, the compiler knows every key it holds. A read by a key only known while the program runs is then a call of a function
made for exactly these keys, `_known$<attribute>(key)`, which answers what the dictionary would, `null` for a key it lacks:

```gdscript piece
var _worths: Dictionary<Integer, Integer> = {2: 3, 4: 4, 6: 5}

func worth_of(chosen: Integer): Integer? {
    return _worths[chosen]
}
```

Nothing is hashed. The function asks:

- for up to 8 numbers or enum values, each in turn;
- for 9 to 64, whether the key is below the middle one, again and again, and then each of the 4 or fewer left. An `UnsignedLong`
  above the largest `Long` is held as a negative number while compiling, so such keys are put last, where the comparison of the run expects them;
- for up to 8 texts, each in turn, its length before its bytes;
- for more texts, first the length, and then each text of that length.

When more than 4 texts have one length, the dictionary is asked as before: comparing them one by one was slower than hashing.
So is one with more than 64 numbers: the function grows with every key, and nothing larger was measured.

When no other read of the dictionary is left, the dictionary isn't made at all. A read such as `keys()`, `values()` or `count` keeps it, with
its order.

**When it does not apply:** where the attribute is no such table, a key that may be `null`, and a read inside a function the
table was handed to.

**What a moron can observe:** only the time and the size of the executable. Measured with 20 million lookups, the middle of five runs: 2
to 64 numbers took 47 to 93 ms in place of 150 to 205, as many enum values 20 to 89 in place of 97 to 142, 2 and 4 texts 90 and 130 in
place of 277 and 318, and 8 and 16 texts of different lengths 137 and 188 in place of 347 and 313.

**Checked by**: tests/dictionaries/a_dictionary_that_never_changes_is_looked_up_by_its_keys,
tests/dictionaries/the_largest_numbers_are_found_in_a_constant_dictionary, tests/dictionaries/a_large_constant_dictionary_is_hashed.

**Where:** `high_optimization_passes/constant_tables/known_lookups.spite`, before the reads by a constant key are folded.

## A read through a constant list of objects is its constant

mortaro/spite#764. A list written out of objects that are made with constants holds the same values always, when nothing writes what is read:

```gdscript piece
singleton

var all: List<Tint> = [Tint("red", 1), Tint("green", 2), Tint("blue", 3)]
```

```gdscript piece
func third_name(): String {
    var chosen = tints.all[2]
    crash chosen
    return chosen.name
}
```

`third_name` answers the constant "blue": the list isn't read, the `crash` is decided, and no object of it is looked at. The compiler runs
`Tint("blue", 3)` [the way a making is run](proofs.md#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing) and takes what
`name` holds then. When no other read is left, the list and its tints aren't made either.

**When it applies**, in a release build:

- the list is the default of an attribute nothing writes, each item is an object made there from numbers and texts written out, and [every read of the
  list is a plain one](proofs.md#a-list-of-constants-nothing-changes), so nothing appends to it or takes from it;
- the place is written out and inside the list. It is read directly, or through a local that is declared once and never assigned;
- a dictionary goes the same way, when its keys are texts or whole numbers written out and every read of it is `[key]`, `contains` or
  `count`: `pantry.by_name["pear"].name` is the name the jar was made with, and a key it doesn't hold is `null`, so
  `pantry.by_name["cherry"] != null` is `false` with no lookup;
- the attribute read holds a number, a `Boolean`, an enum's value or a text, and no line of the program writes it after its object is made, of any object of that class.

**When it does not apply** the read stays as written: `door.layers` when some line says `door.layers = 2`, a place past the end, a list something is
appended to, and an attribute that holds another object, a decimal or `null`.

**What a program can observe:** fewer allocations, and the time.

- **Lives in**: `high_optimization_passes/constant_tables/object_entries.spite`.
- **Checked by**: tests/lists/a_read_through_a_constant_list_of_objects, which counts the makings left in the optimised code: none of a
  tint that is only read, and every one of a list something is appended to; tests/dictionaries/a_read_through_a_constant_dictionary_of_objects,
  which finds no lookup left in a dictionary of jars, and finds one in a dictionary something writes into and in one whose scale gets heavier;
  tests/dictionaries/dictionaries_of_objects_that_change.

## A constant table is read while compiling

The entry reads above see a key that is written out at the read. Often it's written one call further out:

```gdscript piece
singleton

var _squares: List<Integer> = []

func Squares() {
    var index = 0
    while index < 8 {
        _squares.append(index * index)
        index = index + 1
    }
}

func square_of(at: Integer): Integer {
    var square = _squares[at]
    crash square != null
    return square
}
```

`squares.square_of(3)` knows its place only after `square_of` is [written into its caller](#small-functions-are-inlined). Then the
machine code would load the count of the table, compare 3 with it, load where the items lie, and load the item. All of that stands in the
[executable's data](#a-list-of-constants-nothing-changes-is-made-once) and never changes, so the compiler reads it itself: the call is the
number 9.

With a place that only the run knows, the test of the bound stays, against a number instead of a load. Where the place is proven to
be in the table (`round % 4` of four items), the test goes too, and what is left is one load from a known address.

**When it applies:** to each load whose address is a table of constants plus a distance known while compiling. A number becomes
the number, and a pointer the address it leads to, so a test whether it's `null` is answered as well. The counts inside a table are left alone, since holding the table writes them.

**What a program can observe:** nothing but time.

**Where:** `low_optimization_passes/table_reads`, before each round of the placement, so the passes after it see the numbers.

- **Checked by**: tests/optimizing/a_constant_table_is_read_while_compiling

## A table the program fills by itself is worked out

```gdscript piece
singleton

var _remainders: List<Integer> = []

func Checksum() {
    var index = 0
    while index < 256 {
        var remainder = index
        var step = 0
        while step < 8 {
            remainder = halved(remainder)
            step = step + 1
        }
        _remainders.append(remainder)
        index = index + 1
    }
}
```

Nothing in this loop depends on the run, so its numbers are the same in every run. The compiler runs the constructor while
compiling, the way [a making is run](proofs.md#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing), and takes the list it
comes to as if it were written out in the source. From there on it's [a list of
constants](#a-list-of-constants-nothing-changes-is-made-once): it stands in the executable's data, no object has a slot for it, and
the constructor is empty (mortaro/spite#78). A list that a function answers goes the same way: `var _remainders = made_table()`. So does a list of texts, also when the loop puts each
of them together (`_names.append("{letter}{row}")`), and a dictionary whose keys are texts or whole numbers (`_squares[index] = index * index`): the
compiler writes it out in the order the run put its keys in, so `keys()` and a walk over it answer as before.

**When it applies**, in a release build:

- the list, or the dictionary's values, holds whole numbers, `Boolean`s or an enum's values, at most 4,096 of them, or at most 256 texts; a
  dictionary's keys are texts or whole numbers, with the same limits;
- it could stand in the data [if it were written out](#a-list-of-constants-nothing-changes-is-made-once). If not, the loop stays as it is
  written, since a loop is shorter than its numbers;
- its default is one call, or the constructor fills it. Such a constructor is the only one of its class, takes no
  parameter, has a loop, and changes nothing else of its object. It may read a number or a `Boolean` of it and call its functions;
- the run comes to its end within 100,000 steps and knows each number. It makes no singleton and calls nothing outside the program.

**What a program can observe:** fewer allocations, no time at the start, 4 bytes in the executable for each `Integer`.

The run is `constant_tables/worked_out_tables.spite`, asked by the pass `constant_tables`; `filled_tables.spite` finds the constructors, and
takes a change back if the list can't be shared after all.

- **Checked by**: tests/memory/a_table_the_program_fills_is_worked_out, tests/memory/a_dictionary_the_program_fills_is_worked_out,
  tests/memory/filled_dictionaries_answer_the_same, tests/memory/a_table_filled_beside_a_choice (a constructor that also sets something only
  sometimes keeps its loop)

## Dense, aligned slots

Each class's remaining attributes are packed by size, 8 bytes first (references, `Long`, `Double`, an enum with a
number past 255), then 4 (`Integer`, `Float`), 2 and 1 (`Boolean`, `Byte`, `Tiny`, [an enum of few
numbers](#an-enum-of-few-numbers-takes-one-byte)), each at its natural alignment; the presence of a
`T?` number is one byte, and the object rounds up to 8 bytes. Within one size the declared order holds. A class
whose layout the generated code knows by offset keeps its declared layout: `Buffer`, `ForeignCallback`, the
number classes and the compiler's own `Spite.` classes.

```gdscript piece
var alive = true
var health = 100
var flying = false
var target: Monster? = null
```

Declared order would take 8 bytes a slot, 32 after the header; packed, `target` takes 8, `health` 4 and the two
`Boolean`s one each, 16 after the header.

## An enum of few numbers takes one byte

An enum whose numbers are all between 0 and 255 is one byte wherever it is kept: an attribute, an item of a list, a
slot of a column. It is read as an unsigned byte and compared, switched on and passed as the number it always was, in
a register of its own. Most enums count their values from 0, so most enums are one byte.

```gdscript piece
enum Phase {
    'idle'
    'running'
    'done'
}

var phase: Phase = 'idle'
var visible = true
var health = 100

func described(): String {
    return "{phase} {visible} {health}"
}
```

Packed, `health` takes 4 bytes and `phase` and `visible` one each, where `phase` took 8 before. A `List<Phase>` of a
thousand values holds 1,000 bytes, not 8,000.

What stays 8 bytes, and why:

- **An enum with a number past 255 or below 0**, such as a C constant numbered `0x80000000`: its numbers need the
  room.
- **A `Phase?`**: it travels as two words, a value and its presence, and its list items stay 9 bytes.
- **A build that swaps code in, `--hot-reload` or a development build**: a reload may add values to an enum, and the
  objects and lists of the running program keep their widths, so such a build keeps every enum at 8 bytes.

A C function still gets the number in a whole register, so what crosses to C does not change.
`Model.ByteEnums` decides once per build, before anything is built, and the layout, the loads and stores, the list
items and what the compiler works out while compiling all ask it.

## Attributes read together through a union share one block

When code reads or writes a member through a union (`fighter.attack`, `fighter: Combatant` where `Combatant` is
`Player` or `Monster`), and every class of the union holds that member as an attribute of the same type, the
compiler places it at the same offset in every one of them, before anything else is packed. The read is then one
load, with no test of the object's class. The members a program reads together through one union end up side by
side in every class, one dense block, as an `attacker` would be.

It does not apply to a member some class of the union answers with a function, to a `T?` number, to a back
reference, to [a slot the lowering writes](architecture.md#the-slots-the-lowering-writes-are-known-by-their-declaration),
or when the classes cannot agree on a free offset because another union already placed the member elsewhere in one of
them: that member is read by testing the class, as before. A program's own `handle` or `filled_bytes` is placed like
any other member.

```gdscript piece
union Combatant {
    Player
    Monster
}

func hits(fighter: Combatant): Integer {
    return fighter.attack - fighter.defense
}
```

`attack` and `defense` sit at the same two offsets in `Player` and `Monster`, so `hits` reads two numbers and
never asks which class it was given.

## A call through a union tests only the class

A call through a union (`figure.add(step)`, `figure: Figure`) reads the class word of the object and goes to the
member of the class it finds. When the union value cannot be null (its type is `Figure`, not `Figure?`), nothing tests
it for null first: the compare and the branch to a stop are gone. A value proven present tests for null only when
the value it was proven from is a `T?`. With no test of the object in the loop, the attributes such a call updates
[stay in registers](#an-attribute-a-loop-updates-lives-in-a-register-until-the-loop-ends) through it; the stop when
no class matches is a way out that only stops the program, and does not keep them in memory.

It does not apply to a `Figure?`, proven present at the call: that one is still tested. What a moron can observe:
nothing but the time.

## `String`'s words cost a text nothing

`String`'s irregular and uncountable words are its attributes `irregulars` and `uncountables`, and a program
changes them by reopening `String` and declaring the attribute again. Every text is a `String`, so the compiler
never stores them, or any other attribute of `String` but its buffer and its length, in a text: one no use reads
is left out, and one that is read is rebuilt wherever it is read, as the receiver of a call, in a reflection walk,
through a union or in a loop. A text is 24 bytes whether the program inflects words or not, and `pluralize()`
builds the table once per word it inflects, as a function answering the table would. Each read answers a table
of its own, so changing the table a read answered changes only that copy. A program that writes one of them,
or whose reopened default is more than literals, is refused, because each text would then carry the tables and
making the tables makes texts:

    the attribute 'irregulars' of String would be made with every text, and its default makes texts, so making a
    text would never end: never write it, and make its default only of literals, so the compiler rebuilds it
    where it is read

## A walk over a list its setup filled calls each item directly

A class whose setup fills a list with objects it makes there, and nothing else ever changes, holds exactly those
objects in that order; a loop over that list that calls a function through the list's `type` on each item is
written as one direct call per item, to the function of the class the item is, with no test of its class and no
loop. This is how each stage of the compiler runs its passes: its setup registers them, and its `run` calls them.

```gdscript piece
type Step {
    applied: Function<Tally, Nothing>
}

var steps = List<Step>()

func Steps() {
    var doubling = Doubling()
    register(doubling)
    var adding = Adding()
    register(adding)
}

func register(step: Step) {
    steps.append(step)
}

func run(tally: Tally) {
    var index = 0
    while index < steps.count {
        var step = steps[index]
        step.applied(tally)
        index = index + 1
    }
}
```

`run` becomes `Doubling.applied` then `Adding.applied`, each called directly on the item read from its slot.

**When it applies:** the list is an attribute of the class read only by functions whose one statement appends their
parameter to it and by such loops, and written by nothing but the attribute's default, which makes it empty; those
functions are called only from the
class's setup, directly or through functions of the class called only from it, whose every statement makes an object
of a known class into a local, hands such a local to that function, or calls another such function; the loop counts
a name from 0 below the list's `count()`, reads the item at it, makes one call through the item's `type` with plain
names as arguments, using no answer, and steps the name by one; the class's function has the same parameters and
answer as the `type`'s; and nothing the setup calls, the objects it makes included, reaches the function that walks. The proof is `proofs/setup_lists` ([a list its setup fills holds what the setup
made](proofs.md#a-list-its-setup-fills-holds-what-the-setup-made)) and the rewrite
`high_optimization_passes/setup_list_calls`.
**When it does not:** anything else reads or writes the list, an item is made anywhere but in the setup's own
statements, a function that appends is also called through a `type` or taken as a value, the loop keeps the answer of
its call, the setup walks the list while it fills it, a `--repl`, `--repl-port` or `--hot-reload` build: the loop runs as written, testing each item's class.

**What a program can observe:** only the time. The items are read from the list as before, so a list that is somehow
shorter halts on the read, naming it.

## What runs after lowering

These run in this order on the low representation, then in the x64 generator:

1. [inlining](#small-functions-are-inlined) (`low_optimization_passes/inlining`), over the whole program;
2. [running calls on constants](#calls-on-constants-are-run-while-compiling)
   (`low_optimization_passes/compile_time_evaluation`), over the whole program;
3. per function, [object placement](#objects-that-never-leave-their-function-live-in-registers-or-the-frame)
   (`object_placement`);
4. per function: [constant folding](#maths-left-on-constants-after-lowering-is-worked-out-too) (`constant_folding`),
   [jump threading](#jumps-to-jumps-go-straight-to-the-end) (`jump_threading`),
   [copy propagation](#a-copy-of-a-value-that-never-changes-is-the-value) (`copy_propagation`),
   [dead code](#a-value-nobody-reads-is-not-computed) (`dead_code`),
   [counted pairs](#a-count-taken-and-let-go-with-nothing-between-is-never-taken) (`counted_pairs`),
   [common subexpressions](#the-same-computation-in-a-block-is-made-once) (`common_subexpressions`), copy propagation
   again, [proven bounds](#a-bound-a-signed-test-already-proved-is-not-tested-again) (`proven_bounds`), constant
   folding and jump threading again,
   [remainder tests](#a-remainder-by-a-power-of-two-tested-against-zero-is-a-mask) (`remainder_tests`),
   [loop invariants](#what-a-loop-does-not-change-is-computed-before-it) with
   [attributes in registers](#an-attribute-a-loop-updates-lives-in-a-register-until-the-loop-ends)
   (`loop_invariants`), copy propagation again, dead code again,
   [copy coalescing](#a-value-computed-only-to-be-copied-is-computed-in-place) (`copy_coalescing`), and dead code
   again;
5. in `generators/x64`, shared by the targets: [block layout](#blocks-are-laid-out-along-the-likely-path) and
   [register allocation](#values-live-in-registers) (`allocation.spite`); in the target's emitter, instruction selection: the
   [immediates and compares](#constants-are-immediates-and-a-compare-is-the-branch),
   [addressing modes](#an-address-sum-is-the-addressing-mode),
   [division by a constant](#dividing-by-a-constant-is-a-multiplication), the
   [arithmetic checks](#arithmetic-checks-cost-one-jump-on-the-hot-path).

A function that waits (a resumable function, whose values live in a heap frame across a suspension) is left as
the lowering wrote it by every pass, and its values stay in its frame: the frame is sized from its registers
before these passes run, and a value must be in the frame when the function resumes.

## A walk over known classes makes no reflection object

`Monster.name`, `Part.nested_classes.count`, `Part.nested_classes.map_name().contains("Alpha")` and a walk over
`Spite.Class.instances` are answered while the function is built (`building/folded/constants.spite`,
[proofs.md](proofs.md#a-walk-over-known-classes-is-decided-while-compiling)), so no `Spite.Class` is made for
them and no table is filled; `Part.nested_classes.first`, `.last`, `[0]` and `["Alpha"]` make only the item's object, never the list. A `crash` that holds there writes nothing, a `fallback` a walk copy folds false records no trace, and the local holding a
known list is not declared. A walk over every class of the program, `Spite.Class.instances.each(bind)`, is one call per
class of a copy of `bind` that binds it, so a `has_function("render")` test folds in each copy and a class it does not
take leaves an empty copy; a class handed to a function (`window.register_classes(Theme)`) makes that
function's copy for it, so the walk inside folds the same way. The list of every class and the table behind it are not
made unless something else reads them. What such a walk leaves is a call of a copy per item that does next to nothing; not every copy is inlined away yet (mortaro/spite#299's check leaves about 1600 of them).

The compile-time evaluation's budget (`fits`, in `partial_evaluation.spite`) compares a function's registers with
`most_cells / blocks` rather than multiplying them, so a function too large for the evaluation is one it leaves alone, whatever its size,
and never an `Integer` that does not fit.

**Checked by:** tests/optimizing/reflection_list_first_folds.

## A function looked up by name is not listed with the others

`owner.functions["authorize_{function.name}"]`, asked of a class the compiler knows, is answered while the function is built
([a walk over known classes](#a-walk-over-known-classes-makes-no-reflection-object)). The answer is the function of that name
that the class lists, in [the order it lists them](#a-class-lists-its-functions-in-one-order): its own, then the getters and
setters of its attributes, then what it is given. So the compiler asks for that one name in each group
(`ListedFunctions.listed_named`) and never makes the whole list for it. A walk over every function of every class that looks
up a second function for each one took the time of the functions times the functions times the attributes of a class; now it takes
the functions times the functions and attributes.

```gdscript piece
uses console = Console()

func Seat() {
    Seat.functions.each(look)
}

func look(function: FunctionDeclaration) {
    var owner = function.owner_class
    if owner.functions["authorize_{function.name}"] {
        console.print("guarded {function.name}")
    }
}

func open(): Integer {
    return 1
}

func authorize_open(): Boolean {
    return true
}
```

**When it does not apply:** a look-up of an attribute (`owner.attributes["name"]`) still reads the list of the class's
attributes, which takes no more than its attributes. A walk over `functions` lists them once for each class it walks.

**What a program can observe:** nothing but the time and memory of its build. `SPITE_COMPILER_CHECKS=listings` tells how
often a whole list was made: as often for a class of 30 functions as for one of 10
(`tests/reflection/a_function_looked_up_by_name_lists_no_other`), where each look-up made one before.

## A read of what a class object holds is its answer

A class object is made at run time by the fill the compiler writes for it, the first time something reads it: each
read tests the object's slot and runs the fill when it is empty. What the fill gives most attributes is written in
it as a constant (the class's name, whether it is a singleton, an enum, a list or optional, its outer class), and
[nothing changes it afterwards](proofs.md#what-a-class-object-holds-is-known-while-compiling), so the compiler reads
it there instead: a call of a function that only answers such an attribute, on a class object it knows, is that
constant.

```gdscript piece
func describe(monster: Monster) {
    var alone = Monster.is_singleton
    var described: Class = Monster
    var its = monster.class
    console.print(alone, described.name, described.is_enum, its.name_with_outer_classes)
}
```

`describe` reads no class object: `false`, `"Monster"`, `false` and `"Monster"` are its constants, and once nothing
else reads it, `Monster`'s class object is never filled. A known class object is one written in the code, one
another such read answers (`Monster.outer_class.name`, the outer class's name), and a local given one and never
assigned again (`high_optimization_passes/class_object_reads`, after `folded_dictionaries` and before
`unread_fields`).

A class object held by an attribute that only its class's defaults give one
([proofs.md](proofs.md#an-attribute-only-its-defaults-give-a-class-object-holds-it)), read on a local or `this`, is
known too: with `var held: Spite.Class = Monster` in `Keeper`, `keeper.held.name` is `"Monster"`.

When it does not apply: an attribute that is a list or a dictionary (`attributes`, `functions`, `generics`), one the
fill works out from a late answer (`is_stateful` of a program class), a class object read from a list, an
attribute something else writes or a parameter of a function that is not a copy for one class, and builds that keep everything
(every development build). What a moron can observe: nothing but the time; `--inspect=high-ir` shows the
constants where the calls were (`tests/optimizing/class_object_reads_fold`).

## A class object nothing reads is never filled

A fill is compiled for every class object the code named while it was built, and each fill names the class objects
it hands on (a class's outer and nested classes, the classes of its attributes and generics, an enum's owner). Once the reads above
are constants, and the reflection fields nothing reads have gone with their writes, many of those objects are read
by nothing: the pass `high_optimization_passes/unread_fills` (after `unread_fields`, right before
`unreached_functions`) walks every function
that is not a fill for the class objects it reads (a class object written in it, and each class a `.class` may
answer), then the fills of those, and hands each fill nothing reached to `unreached_functions`, which drops it with
what only it called ([proofs.md](proofs.md#a-class-object-is-filled-only-where-it-is-read)). The functions that make
the lists of a declaration's `.reads` and `.writes` (`Context.reach_fillers`) are called by fills alone, so the
classes they name count only when such a fill is reached.

```gdscript piece
enum Part {
    'wing'
}

uses console = Console()

func Parts() {
    console.print(Part.owner)
}
```

`Parts`'s class object is read, so its fill stays; the fill no longer hands on its attributes' classes once nothing
reads `attributes`, so `Console`'s fill, and the fills only that one reached, are not compiled. Builds that keep
everything (every development build) keep every fill. What a moron can observe: a smaller
executable (`tests/unused/unread_fills_are_left_out`).

## A class object is static data

Each class object the program keeps is an object in the executable's data, at an address fixed when the executable
is written: its class number and a count that never reaches zero. A read of it is that address, with no test that it
is filled, no claim of it by a thread and no wait for another one. The fills run once each, one after the other,
before the entry runs; a fill that names another class object stores its address and fills nothing itself, so no
fill runs inside another and the start-up keeps no list of fills still to run
([proofs.md](proofs.md#a-class-object-is-static-data)). A fill no longer makes the
collections of the reflection fields nothing reads, nor the class objects only those named
([proofs.md](proofs.md#a-fill-makes-nothing-but-its-objects)).

```gdscript piece
enum Part {
    'wing'
}

uses console = Console()

func Parts() {
    console.print(Part.owner, Part.name)
}
```

`Part`'s `Spite.Enum` and `Parts`'s `Spite.Class` are two objects of the data. The enum's fill makes its values and
stores the address of `Parts`'s object as its owner; `Parts`'s fill no longer makes the dictionary of its attributes
that nothing reads.

A class object a `dispose_foreign_resources()` reads is one of them too (`tests/classes/class_object_read_in_a_drop_is_static`).

**When it does not apply:** builds that keep everything (every development build).

**What a program can observe:** one allocation fewer under `--debug-memory` for each class object, and the
collections a fill makes are made at start-up, so a class object the program reads only on a path that does not run
counts its collections too. Nothing else: the fills do nothing a program sees, and what they made is let go at exit
as before (`tests/classes/static_class_objects`).

## What a class says about itself is a table in the data

A build that keeps everything (every development build) keeps the fill of every class object. A release
keeps the fills its program reads, and that is every one of them when it calls something it only knows while it runs. A
fill is one long list of the same few statements: make an `Argument`, make a `FunctionDeclaration`, append it, put it
under its name. Such a fill is a table in the executable's data instead of code. Each row names a function that does one
statement and carries what that statement is handed: a place in the texts of the fill, a number, the slot of a local or
the function that reads another class object. A text that [lives in the data](#a-text-literal-is-made-once-in-the-programs-data)
is handed over by its address, so nothing is made or freed for it. Statements that differ only in those share one function, made once for the
program, and one loop, `_filled_from_a_table`, walks the rows. What puts one attribute on the lists of the functions that
reach it (`_reach_of_<slot>`) is such a table too.

```gdscript piece
uses console = Console()

func Ledger() {
    console.print(Ledger.functions["entries"])
}

func entries(): Integer {
    return 3
}
```

`Ledger`'s class object is still filled at its first read, by the same constructors with the same arguments, so nothing
a program reads about a class is different. A class nobody asks for costs its rows and no time.

In a program with a `Test`, or one that builds a `Spite.Call`, each `FunctionDeclaration` also holds a function value that calls it on an
instance given later. Its row names `_bind_<function>`, which makes that value. What the compiler knows by then, such as whether a class keeps
state, is a number in the row.

**When it does not apply:** a fill with a statement or a value of another kind (a function value that is bound to an object, a decimal
number) stays code, and so does a fill of a release with at most 16 statements. One such value keeps the whole fill as code.

**What a program can observe:** a smaller executable
(`tests/classes/what_classes_say_of_themselves_takes_little_room_in_development` and `..._with_hot_reload`). A reload that changes
a class writes that class's table again and fills the object the program already holds, as it did when the fill was code
(`tests/reloading/hot_reload_tells_a_held_class_what_changed`).

## What a class says about itself is data of the executable

mortaro/spite#1588. In a release, a class object [is static data](#a-class-object-is-static-data), and a fill that only
calls the class's constructor with constants is written into the data too. A fill that first makes the dictionaries of
what the class says (its attributes, its functions) is written the same way, when it is made only of:

- `var table = Dictionary<String, ...>()`, a dictionary of the library with text keys, empty;
- `var said = Spite.FunctionDeclaration(...)` or another class whose constructor only stores its arguments, each a
  constant text, a whole number, `null`, a class object in the data, such a class object as a value of a union of
  objects (what a function `returns`) or one of the lists below;
- `var arguments = List<Spite.Argument>()`, a list of the library whose items are objects, empty, and
  `arguments.append(said)`, each item one of those objects;
- `table["name"] = said`, each key a constant text, once;
- the class's constructor, given constants, class objects and those dictionaries.

Each dictionary is then its keys, its values, its slots and its counts in the data, as
[a dictionary of constants](#a-list-of-constants-nothing-changes-is-made-once) is, and each value is an object of the
data, and each list its count and its items in the data. Their counts never reach zero. The fill is not built and does not run at the start, so walking what a class says
makes and holds nothing:

```gdscript piece
uses console = Console()

func Ledger() {
    Ledger.functions.each(show)
}

func show(function: FunctionDeclaration) {
    console.print(function.name)
}

func entries(): Integer {
    return 3
}
```

`Ledger`'s `functions` is a dictionary of the data whose values are `FunctionDeclaration`s of the data. The proof is
`low_intermediary_representation/lowering/only_read_descriptions.spite`: no call outside the fills may write such a
dictionary or declaration (`Facts.callee_writes`, for the object and what it holds), or answer one of its parts that is
not itself such an object or a class object (what `returns` answers), and none is turned into a union, a shape or a function value. Such a dictionary hashes what
its keys say, never [their address](#a-dictionary-whose-keys-only-ever-hold-constant-texts-hashes-their-addresses),
which isn't known while compiling: the class objects' high pass lists its class in `HighProgram.hashed_by_content`. What a function handed to such
a call writes (the `note` of `functions.each(note)`) is not counted for the call: that function is read like every other
one outside the fills, so a change it makes to a declaration or a dictionary is a call the proof judges there.

**When it does not apply:** a development build, a fill with any other statement, and every fill of a program where
the proof fails. A list of the fills counts for the proof like a dictionary: a program that changes its own list of
the same class keeps the fills as code (`tests/reflection/arguments_a_program_adds_to_are_made_at_the_start`,
`arguments_a_program_turns_round_are_made_at_the_start` and `arguments_kept_in_a_list_of_the_program`). Those fills run at the start as before.

**What a program can observe:** the memory: `program.live_bytes()` counts nothing for what a class says, before the
first line and after a walk (`tests/reflection/what_a_class_says_takes_no_memory_in_a_release`), also for a walk over
the arguments and answers of the functions (`tests/reflection/arguments_and_answers_take_no_memory_in_a_release`), and for threads that ask at once
(`tests/reflection/arguments_asked_on_every_thread`). A declaration read twice is the
same object, as before.

## A class is described when the program asks it something

mortaro/spite#1588. What a class says about its functions names other classes: the class of each argument, of each
answer, of the owner. Filling one class object used to fill every one it names, those filled the ones they name, and so
on through the library. So in a build that keeps everything (every development build), a class
object, and an enum, union or `type` that a program can ask, has two moments:

- **Placed:** the first time anything names it, `_place_<kind>_<name>` makes the object, empty, and puts it in its slot.
  There is one for each class, whichever thread comes first, so comparing two of them works as before.
- **Described:** the first time the program reads anything of it, `_describe_<kind>_<name>` runs its fill, once. The
  object carries that function's address in a word of its own behind its attributes
  (`Layout.question_offset_of`); every read of one of its attributes tests that word, and the fill empties it when it is
  done. A second thread that reads meanwhile waits, and the thread that fills goes on with the unfinished object.

```gdscript piece
uses console = Console()

func Ledger() {
    Ledger.functions.each(show)
}

func show(function: FunctionDeclaration) {
    console.print(function.name)
}
```

This describes `Ledger`. `Integer`, `String` and the others that its functions name are placed and stay empty.

**When it does not apply:** a release, where a class object
[is static data](#a-class-object-is-static-data) or is filled at its first read as before.

**What a program can observe:** the memory (`tests/reflection/asking_one_class_describes_only_that_class`). A reload fills
again only what was described; what is only placed is described later, with what the source says then.

## A late answer keeps only its taken branch

`function_waits` and `function_writes_parameter` are answered only once every function is built (D673), so both
branches of an `if` on one are built and checked. Once the proof `compile_time_facts` has answered them, the high
pass `high_optimization_passes/answered_facts` replaces each such `if` (its condition the answer or its `not`) by the
branch the answer takes, and drops the other, before the functions nothing reaches are removed:

```gdscript piece
if Mixer.function_waits("blend") {
    started_slowly()
} else {
    started_at_once()
}
```

keeps only `started_at_once()` when `blend` never waits, and `started_slowly` is not in the executable. When it
applies: every `if` on a late answer, in every build. What a moron can observe: the executable's size; the branch not
taken must still compile (`tests/optimizing/late_answer_branch_dropped`).

## A test of a class nothing makes is false

In a release build, once every function is built, the compiler knows every class the program makes (each
construction, copy, literal and cast asks for the class's defaults). A program class nothing makes has no
object, so a test that a value is one is false: `value.class == LootRoll` and the class test of a `type` or union
member are answered `false`, the branch they guard goes, and so does the rest of a block past a `crash` that now
always halts. What only that code called is left out with it:

```gdscript piece
func checked_roll(piece: Piece): Integer {
    crash piece.class == LootRoll
    return rolled_twice()
}
```

Nothing makes a `LootRoll` in this build, so the `crash` always halts. The `return` is dropped, and `rolled_twice` with it.

**When it applies:** in builds that are neither held nor swapped (a development or hot-reload build may make the
class later), to a program class (not the standard library's, not a singleton, and not one the compiler writes
without a file, such as `Spite.Absent`, the stand-in a null takes when it is shown through a `type`, which only the
lowering makes) that no built code makes, tested by
`.class ==` against the class or by the class test of a `type` or union member, when the value tested is a local,
`this` or an attribute read of one (a call in it would run, so it stays). An `and` folds when its left side is
false, or is true and its right side is false. It is made in the high pass `high_optimization_passes/answered_facts`
(`unmade_classes.spite`), with the late answers.

**What a program can observe:** the executable's size and its `.functions` map: the test was false at run time
anyway, and a `crash` that halts still halts with the same report
(`tests/testing/a_test_of_a_class_nothing_makes_is_dropped`).

## A class nothing makes is not dispatched to

A call through a `type`, or a write to one of its attributes, picks the function by the class of the object it holds.
In a release build, a program class nothing makes (the same classes as [above](#a-test-of-a-class-nothing-makes-is-false))
has no object, so no call through a `type` or a list of a `type` can reach it: its arm is not written, and each of
its functions that nothing names outright is left out, with what only it called:

```gdscript piece
var held: LootRoll? = null

func started(pieces: List<Piece>): Integer {
    var total = 0
    var index = 0
    while index < pieces.count {
        var piece = pieces[index]
        total = total + piece.start()
        index = index + 1
    }
    return total
}
```

Nothing makes a `LootRoll` in this build, so the executable holds no `LootRoll.start`.

**When it applies:** the same builds and classes as the test above. A function a call names outright (on a value of
that class, a function value, `Class.functions`) is kept: such a value can only be missing, but the call is still
written. It is made in the high pass `high_optimization_passes/answered_facts` (`offer_the_never_made`), which offers
the class's functions to `unreached_functions`, and the lowering's `Layout.reached_fillers`.

**What a program can observe:** the executable's size and its `.functions` map
(`tests/compiling/a_class_made_only_under_a_build_flag_leaves_nothing_in_the_other_build`).

## A check of a narrowing the ranges prove is not made

A number narrowed into a `T?` is `null` when it does not fit, so the library writes `crash`, `fallback` or `if` on
the local it lands in. Where the proof `ranges` shows that the value always fits, the narrowing answers its number
with no test, and a check of a local every `var` and assignment of which in its function is such a narrowing (not a
parameter) is a late answer: the high pass `high_optimization_passes/answered_facts` keeps only the branch it takes
(`fitted_narrowings.spite` finds the locals), so the check, its report and its cold path are not in the executable:

```gdscript piece
var masked = value.bits_and(15)
var maybe: Tiny? = masked
crash maybe
```

is the narrowing alone. In a file the compiler may correct, the simple form of such a check doesn't stay written either
([proofs.md](proofs.md#a-check-of-a-number-that-always-fits-is-taken-out)). It is proven on every compilation, per function and per copy of a generic class, and never
read from the source. When it applies: every build that lowers. What a moron can observe: the executable's size; the
output is unchanged (`tests/constructors/fitted_narrowing_check_is_not_made`).

## A crash's report is a cold call

The code that reports a failed `crash` (every value it shows, the `spite: the program stopped` line and the
frames) runs only once, as the program halts, so the compiler moves it out of the function before inlining: every
run of blocks that can only end the program, eight instructions or more, becomes a function of its own
(`<function>$cold<n>`) that takes the values it reads, and the guard calls it. The passing path is unchanged, and
the function holding the guard is as small as it was without it, so it is inlined again. Decimal steps move like every
other: a report that shows `place * -1.0` stands apart too (`tests/optimizing/decimal_steps_are_judged_by_what_they_do`). So does a
report whose [list lives in the frame](#a-local-list-of-known-size-lives-in-the-frame), as the texts it prints do: the room
moves into the cold function's own frame, which stays until the program has stopped.

    func checked_half(value: Integer): Integer {
        crash value >= 0
        return value / 2
    }

is inlined into its caller as a compare, a branch to `checked_half$cold0(value)` and the division. The report reads
the same: the cold function's calls carry no frame line of their own, and the call to it carries the guard's line,
so `spite.frame` lines name the guard's function and its callers as before. In the
[function map](architecture.md#what-the-compiler-writes-itself) its row says `-`, as for all code the compiler wrote for itself.

Every register the moved blocks write is renamed in one step, past the values passed in, so a call that answers a
value and its presence (`Boolean?`) keeps the two apart: renamed one at a time, the value's new number was the
presence's old one, and the report read a present `false` as missing (#488). The cold function holds only those
registers, numbered in the order they had, not the caller's whole register count, and the blocks the move left empty
leave the caller, whose jumps are renumbered past them (#546). A cold function's frame holds a slot per register, so
before this each one carried the caller's frame: 73 178 slots for `rank_of$cold0` in
`tests/settings/many_crash_arms_in_a_row_still_build`, whose `rank_of` kept 8 824 blocks around its 13 instructions.

The search for the runs is linear in the function's blocks per run it moves: which blocks can still return is
settled by one walk back from the blocks that return (before, rounds over every block until none changed, a round
per block in a chain), the entries are marked in one sweep, and the region, the registers it writes and the
registers written outside it are marks, not lists searched with `contains`. The walk finds the same blocks: a block
returns when it may return itself, leaves to a block outside the function or reaches one that returns, and the walk
marks exactly the blocks that reach a returning one, the least answer the rounds settled on too.

## Data nothing writes costs no memory until read

The executable's data is two sections. What the running program writes (the import table, text literals and static
objects, whose counts a list can take up and down, the foreign slots, every state a reload swaps) stays in the
writable `.data`; what nothing ever writes goes to a read-only `.rdata`: the place table and the call table a crash
report reads, the words of every crash and stop, the decimal constants, the cycle table and the unwind tables.
Windows charges every page of a writable section to the program's committed memory when it loads, read or not,
while a read-only page is the file's own page, shared by every process running the executable and read in only
when touched. A program that never crashes never reads its crash words, so they cost it nothing.

**When it applies:** every executable. One built for hot reload keeps writable what a reload writes, the place table
among it, and its constants and call table are read only
([hot_reload.md](hot_reload.md#what-a-reload-never-writes-is-read-only)).

**What a moron can observe:** the executable has three sections instead of two, and the memory. The compiler's own
image committed 265 MB of `.data` at load before; it is now (see `work/batch_mm2_extras/MEASURE.md` while it lands)
the writable part alone. A write into a read-only label would stop the program with an access violation instead of
changing a constant, so a mistake here is never silent.

The layout is `generators/windows_x64/portable_executable.spite` (and the Linux writer beside it); the call shape the
build chose names the labels nothing writes (`CallShape.read_only_labels`): the ones the lowering and the generator
already mark constant (`LoweredProgram.constant_labels`, the labels the compile-time evaluation reads as read-only),
with the two tables.

**Checked by:** tests/optimizing/what_nothing_writes_is_read_only_data.

## Each text a crash report reads is written once

The read-only data holds each identical text once, and every place that reads it points at that one copy:

- **Crash and stop words.** Labels nothing writes and nothing fills with an address (`LowIntermediaryRepresentation.LoweredProgram.constant_labels`
  minus `pointer_labels`) whose bytes are the same text share one offset: the generator lays out the first and points
  every later one at it. A function inlined in a thousand callers carried its overflow words a thousand times.
- **The place table.** Each entry is eight bytes: its code offset in the low half and where its text sits, counted
  from the first entry, in the high half; each distinct place (`file:line`, class, function) is written once after
  the entries. A reload library's place record is laid out the same way.
- **The call table.** Each call site is eight bytes: its return offset in the low half and its frame text's number
  in the high half. Each distinct frame text lists where its lines sit, counted from the start of the texts; each
  distinct frame line is written once after them.

The crash report reads the same texts, so the report, the frames and their order are unchanged
(`spite_standard_library/common/spite/fault.spite`, `place_in` and `call_text`). Before, the compiler's own `.rdata`
held 307 MB, of which 258 MB was text with only 11 MB distinct (mortaro/spite#758).

**When it applies:** every executable not built for hot reload;
the place and call tables are laid out this way in every build, a hot-reload one and its reload libraries included.
A hot-reload build keeps every label at its own offset: sharing would be safe there too
(a reload copies the constants it reads into its own library), but a debug build stays a plain translation and spends
no time comparing labels (`hot_reload.md`, mortaro/spite#727).

**What a moron can observe:** a smaller executable, and nothing else: the same output and the same crash reports.
The compiler's own went from 474.6 MB to 205.6 MB (`.rdata` 313.7 MB to 44.6 MB: the place table 13.2 MB, the call
table 26.1 MB, the crash words 5.2 MB); a benchmark's from about 1.41 MB to 0.91 MB (`.rdata` 635 KB to 133 KB, the
median of the 85). A label nothing writes cannot tell it shares its bytes; a
write into one stops the program with an access violation, as before.

The layout is `generators/windows_x64/portable_executable.spite` (`shared_text_of`), the tables are
`generators/x64/places.spite` with `place_entries.spite` and `shared_texts.spite`, which both targets share. A Linux
build lays them out in `generators/linux_x64/executable_and_linkable_format.spite`, since `Fault`'s readers in the
library's common/ read both systems' tables.

**Checked by:** tests/templates/each_crash_text_is_written_once (copies of the overflow words in the executable: 1).

## A reported call's answer is let go after its check

A call in a `crash` condition is run once, into a hidden local the check and the report both read
([failure.md](../../documentation/failure.md#what-a-crash-reports)). The hidden locals and the check are built as a
block of their own, so the answer is let go as soon as the check passes, not when the function ends:

```gdscript piece
func check(seed: Integer) {
    crash probe(seed).value > 0
    console.print("after the check")
}
```

lets go of the `Probe` that `probe(seed)` answers (its `dispose_foreign_resources()` runs) before `after the check` is printed. When it
applies: every `crash` whose report holds a call's answer. What a moron can observe: a `dispose_foreign_resources()` runs right after the
check, and the memory is free for the rest of the function (`tests/unused/reported_answer_freed`).

## A failed class test shows nothing present

`crash called != null` on a `List<String>?` fails only when `called` is missing, so its report names what is
missing and writes no code that would show a present value. A condition asking anything else beside presence still
shows its values. Without it every such crash built the text of its list, and a fixed-point loop holding one was no
longer proven (`tests/optimizing/fixpoint_loops_reported`). What a moron can observe: a smaller executable.

**Checked by:** tests/optimizing/a_failed_presence_check_writes_no_value.

## A crash's condition lives beside the executable

The text of a `crash` or `fallback` (its condition, `values[pick]`, `index >= 0 and index < _length`) is not in the
executable: every site is a number, and `<program>.crashes`, written beside the executable, maps each number to the
site's file, line, column, class, function, kind, condition and the names and types of the values its report
prints, each with the line and column it is read at (`value:Integer@2:11`; `# spite crashes 1`, then one line per
site, tab separated). A `fallback` of several parts joined by `and` is a site per part, so its trace line names the
part that failed. The crash line carries its site's id (`, site 1a2b3c4d`), so `grep` finds it in the map. The executable keeps only what the report
prints as the program halts: the place and each value with its name.

```gdscript piece
func half_of(value: Integer): Integer {
    crash value >= 0
    return value / 2
}
```

holds no `value >= 0` in the executable; `grep` of the site's number in the `.crashes` file gives it. When it
applies: every `crash` and `fallback` site, in every build. What a moron can observe: the report reads as it would
with the text inside, and an executable moved without its `.crashes` file still prints the place and the values.

**Checked by:** tests/optimizing/what_only_a_crash_needs_stands_apart.

## The fault handler is in every program

A native fault (a null read inside a foreign library, a stack overflow) can happen in any program, and a silent end
is a bug, so every program installs the handler `Spite.Fault` at its start, from the library
(`spite_standard_library/common/spite/fault.spite`), whatever else it uses. Nothing of it runs until a fault: it is fixed code, not a
runtime. The names of the functions it reports are not in the executable either: they are in
`<program>.functions` beside it ([architecture.md](architecture.md#what-the-compiler-writes-itself)), which the
report reads when the fault happens. What a moron can observe: a fault prints a report instead of nothing, and every
executable carries the handler's code.


A call to a function that waits for nothing and holds at most 24 instructions (an accessor, a list's `get_at` and
`set_at`, a tiny helper, a read of a singleton), at most 24 when it calls other functions too, at most 40 when it
makes an object or is passed one the caller made, or at most 40 when it calls nothing, makes nothing, takes no
address and has no loop (a class's `_attribute_defaults`, which only writes each attribute's default), is replaced by a copy of
the function's body. A call inside a
loop that is passed an object the caller made is inlined up to 128 instructions, when the function is written in
the program (not by the compiler) and makes no object itself: the row a walk fills (`fill_attribute(row, found,
entity)`, unrolled into one function per attribute) then lives in the loop's registers instead of on the heap
(`a_walked_crash_lines_read_is_the_rows_read`). The blocks that can
only stop the program (a failed `crash` calling its [cold report](#a-crashs-report-is-a-cold-call)) are not counted,
and their call to the report does not count as a call, so a guard costs a function nothing toward its size. The
address of a singleton's slot or of a function is copied like any other instruction, so a function that reads a
singleton is inlined too. A function the compiler wrote (the scheduler's, a list's machinery) that calls others is
inlined only up to 12 instructions (a [set's search](#a-list-used-as-a-set-keeps-a-hash-index) is not one: it
carries the place of the list function it stands for), and not at all when it takes an address and calls anything but a singleton's
maker, so the frames a call inside it reports stay those of the call it was written for. Its parameters become the caller's argument registers when the body never writes
them, and a copy otherwise; its answers are copied into the call's answer registers; its blocks are added at the
end of the caller and the call becomes a jump into them. A call to a function whose whole body is a bare `return`
(an empty `_attribute_defaults`, a making's `$defaults` with nothing to set) is removed.

It applies when the callee makes no foreign call, starts no thread and calls no library but the system (a lock's
wait, its atomic exchange and the thread's number are copied), takes and answers no decimal in a register (only a
function handed to foreign code does), and the caller is not resumable, is under 4000 instructions and has inlined
fewer than 64 calls. Inlining runs again once every function has been cleaned up, with
[the larger budget for calls in loops](#a-function-called-in-a-loop-is-inlined-into-it), on the sizes the cleanup
left; that round copies no function with a loop of its own, whose loop the evaluation while compiling has already
unrolled or answered where it stands. A function the compiler wrote, which has no place in the source,
is inlined too; its blocks report the caller's place. The function that holds the passes of a loop cut into bands
stands at the loop's line, so what a pass calls is inlined into it as into the loop itself (mortaro/spite#1346).
Inlining a callee that calls others is what lets an object
the callee makes and answers, such as `Offset.scaled`'s result or `Point.copy()`'s copy, be
[placed](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) in the caller.

What a moron can observe: nothing in a program's output. A crash in inlined arithmetic names the function it was
written in (each copied instruction keeps its owner); a native fault in inlined code reports the inlined
function's place, because each copied block carries that place and the place table gets an entry where the code
changes place. The executable holds the callee's body once per call site, and the callee itself too.

```gdscript piece
func Lists() {
    var marks = List<Integer>()
    marks.append(0)
    marks[0] = 1
}
```

`marks[0] = 1` is `set_at`'s bounds check and store, written in `Lists` with no call.

## Small functions are inlined

A call costs more than the work of a very small function. So the pass `low_optimization_passes/inlining` puts a copy of
the function where the call was, anywhere in the program:

| The function | Copied up to |
|---|---|
| calls nothing, makes nothing and has no loop | 40 instructions |
| makes an object | 40 |
| calls something | 24 |
| was written by the compiler and calls others | 12 |
| anything else | 24 |

A constructor that starts with
[defaults](../../documentation/classes_and_files.md#defaults-run-first-in-every-constructor) is weighed as two
functions: its own lines by the table, and the defaults, which may hold 40 instructions. Counted together, an object with
a few defaults that hold objects would never live in the frame of the function that makes it. When the parts don't fit,
the constructor may still fit as a whole, like any other function, for example [in a
loop](#a-function-called-in-a-loop-is-inlined-into-it). The defaults are the blocks marked `runs_defaults`, and a copy
of a block keeps the mark.

What only stops the program, such as the report of a `crash`, doesn't count. How much a caller takes goes by
[its own size](#a-program-is-copied-only-so-far), and it takes no more once it holds 4000 instructions or 64 copies.
A crash report still names the function as if it had been called. A build that swaps
code inlines nothing, since every call has to find [the newest code](hot_reload.md#the-parts).

## A function called in a loop is inlined into it

A call inside a loop is inlined when the callee is written in the program and holds at most 96 instructions,
whatever it calls or makes, or at most 400 when that call is the only call to it in the whole program. This is
what clang did to the C the compiler used to write: a body run millions of times pays no call, its answer lands in
the caller's registers, and an object it makes and answers (a `Matrix4` product, a transformed `Vector3`) is
[placed](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) in the caller's loop instead of
on the heap. A singleton's function, whose body claims and lets go of the singleton's lock and reads the thread's
number, is copied with that lock, so a loop of calls to it (`index = tally.add(index)`) runs the lock's test in
place of a call. A function holding either (a call through a function value, a lock) is copied only into a loop,
whatever its size: elsewhere it stays one call, as before. A `Buffer`'s growth (`reserve`, which reallocates) is
never copied: it is the cold path of every append, and copied into a loop it fills the loop's registers. A call that a function value makes (`change(value)`) is copied too, so a small function that only
calls the function it is given is inlined, and once the closure it is given is known the call becomes direct. After
[a call given a known closure gets its own copy of the callee](#a-call-given-a-known-closure-gets-its-own-copy-of-the-callee),
inlining runs once more, so that copy is inlined into the loop that calls it and the closure, read by nothing any
more, is never made. A callee whose `if` already became [a pick with no branch](#an-if-that-only-adds-or-picks-a-value-has-no-branch)
is copied with its picks, so the late inlining still copies a function whose loop was unrolled and whose tests were
turned into picks by the first cleaning.

It does not apply to a function the compiler wrote (the scheduler's, a list's machinery) that calls others, unless it
holds at most 24 instructions and only calls a [cold part](#a-crashs-report-is-a-cold-call), to a function that has a
loop of its own, other than a lock's wait that sleeps until another thread lets go (its call costs little beside the
loop, and the loop is [run in lanes](#a-counted-loop-over-numbers-runs-eight-at-a-time) or [in
bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) where it stands), to a call outside every loop, or
when the caller already holds 4000 instructions, has inlined 64 calls or has
[no room left](#a-program-is-copied-only-so-far).

"The only call" is asked when the call is copied, not once before all copying. When a copy brings calls of its own along, those
count from then on, and when it takes the place of the last call, that call is gone. A function that took in
a large callee because it was the callee's only caller is itself copied only when it has one call: otherwise the
large body would be written once for each of them.

A `--hot-reload` build inlines nothing, and neither evaluates calls while compiling nor writes a copy of a callee
for a call: every call goes to the callee's start, where a reload writes its jump, so a loop that is running when a reload swaps a function
calls the new code at its next pass ([hot_reload.md](hot_reload.md#a-function-gets-its-jump-when-it-changes)).

What a moron can observe: nothing in the output. The executable holds the callee once per call site.

```gdscript piece
func transform_all(model: Matrix4<Float>, point: Vector3<Float>): Float {
    var total = 0.0
    var step = 0
    while step < 1000000 {
        var moved = model.transform_point(point)
        total = total + moved.x
        step = step + 1
    }
    return total
}
```

`transform_point` is written into the loop, and the `Vector3` it answers is three registers: the loop makes no
object.

## A loop makes the first test of a call itself

A function too large to be inlined into the loop that calls it, but that opens with a cheap test and leaves at once when it fails,
is called only when the test passes: the loop makes the test itself.

```gdscript piece
func push(mover: Mover, place_in_line: Integer) {
    fallback mover.speed > 0.0
    mover.step(place_in_line)
}
```

`push(movers[index], index)` in a loop reads `speed` in the loop and calls `push` for the movers that move. The function keeps
its test, for every other caller. With `--trace-fallbacks` the loop notes the taken `fallback`
([a taken `fallback` is noted](#a-taken-fallback-is-noted-on-a-trail-of-the-thread)) the way the function would have.

It applies when the first block holds at most 12 steps that only read and compute, and the failing side returns nothing and
does nothing but note a traced `fallback`. It lives in `low_optimization_passes/inlining` (`guarded_call`). What a program can observe:
only the time; a crash report lists the same fallbacks in the same order (`tests/optimizing/decimal_steps_are_judged_by_what_they_do`).

## A program is copied only so far

A copy saves a call and costs the callee's instructions once more, so what copies may add goes by the size of the
function that takes them:

- What is copied is the callee as it was before it took copies itself. A function that calls the one before it
  twice, which calls the one before it twice, would otherwise double at every step. The calls in the copy are
  looked at again where they now stand, against the room that is left there.
- Calls in loops come first. They may add as many instructions as the function has, and 400.
- Calls outside loops may then add a quarter of the function's own instructions, and 40.
- A callee with one call in the whole program is free, and so is one no larger than the call it replaces: nothing
  is written twice.
- A block that only stops the program takes no copies.

```gdscript piece
func step_2(number: Integer): Integer {
    var first = step_1(number + 1)
    var second = step_1(first)
    return (first + second) % 1000
}

func step_3(number: Integer): Integer {
    var first = step_2(number + 2)
    var second = step_2(first)
    return (first + second) % 1000
}
```

However many steps follow, each is about as large as the one before it, and the program grows in a line with the
number of its functions.

The numbers were chosen by measuring. Three programs were built with each setting: six loops that call small functions,
a list searched as a set, and a small set searched in a loop. Where a loop lies in the executable alone can change its
time by a sixth, so each program was built four times with a few lines more at its start, and the middle of the four
counts. Nothing may take more than 3 % longer than when every call that fits is copied, unless its own four builds
differ by more. Of the settings that keep to it, the smallest program wins:

| Outside loops | In loops | Program | Small set | Dictionary | Texts | Grid |
|---|---|---|---|---|---|---|
| **a quarter and 40** | **as much again and 400** | **91 %** | **-1 %** | **0 %** | **-1 %** | **0 %** |
| a quarter and 20 | as much again and 400 | 89 % | +3.3 % | -5 % | -5 % | 0 % |
| a quarter and 20 | as much again and 200 | 88 % | +5 % | +17 % | -13 % | -24 % |

The last one shows what size alone can't tell: with less room a loop over a grid gains a quarter, and one that counts in
a dictionary loses a sixth.

**Checked by:** tests/functions/a_chain_of_small_functions_grows_in_a_line.

## The class of an object made in the function is known

An object made in the function has its class number written into its first word once, right after it is made, and
nothing writes that word again (a class whose objects nothing tells apart has no such word:
[a class word nothing reads is left out](#a-class-word-nothing-reads-is-left-out)). A read of that word through the register that holds the object, or a copy of it,
is that number, so a test of the object's class (a function taking a type, given a `Crate` or a number boxed for
it, chooses what to run by its class) is decided while compiling and the other sides are gone before objects are
[placed](#objects-that-never-leave-their-function-live-in-registers-or-the-frame). The object is then read the way
only its own class reads it, and is placed in registers like any other. A block nothing reaches is emptied at the
same time, so its reads (the other classes' attributes, at other widths) do not stop the object from being placed.

It applies when the object is made in this function, held in a register written once (and its copies), and its
class word is written once, in the block that makes it, before anything else reads the object. A class number read
from an object passed in, read from memory, or of an object made in a loop's other branch is read at run time.

```gdscript piece
func measure_all(steps: Integer): Double {
    var total: Double = 0.0
    var crate = Crate(1.0, 2.0, 3.0)
    var step = 0
    while step < steps {
        crate.width = step % 7
        total = total + doubled(crate)
        total = total + doubled(step % 10)
        step = step + 1
    }
    return total
}
```

Once `doubled` is inlined, its test of its argument's class is decided for `crate` and for the boxed `Integer`, so
each call is the arithmetic of `Crate.to_double` or of a number, with no box made.

## A function value whose function is known is called directly

A call through a function value (`change(value)`) reads the function's address out of the value and calls that
address. Once the value is [placed](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) in
the caller, the address it reads is the address of one function, written where the value was made
(`scorer.score`); every write of the register the call reads is followed through copies, and when all of them name
the same function, the call becomes a plain call to it, with the same arguments. A plain call can be
[inlined](#a-function-called-in-a-loop-is-inlined-into-it), so a function value made and called in one loop costs
what the function's body costs. This runs after the first cleanup of every function, before inlining runs once
more.

Where the address comes from a parameter or from memory, the call is direct when
[the flow of the whole program](proofs.md#a-call-through-a-function-value-reaches-what-flows-into-it) lets only one
function reach it, and [one of two is tested](#a-call-through-one-of-two-functions-tests-which-it-is). It does not
apply to a function that waits, or takes or answers a decimal in a register (one handed to foreign code).

What a moron can observe: nothing; the function value still describes its arguments when asked.

```gdscript piece
func apply_all(scorer: Scorer, count: Integer): Long {
    var applied: Long = 0
    var index = 0
    while index < count {
        applied = applied + apply(scorer.score, index % 100)
        index = index + 1
    }
    return applied
}
```

## A call through one of two functions tests which it is

Where the flow of the whole program is known and lets exactly two functions reach a function value, a call through it
compares the address it holds with the first one and calls that function directly, and the second one otherwise. Both
calls can then be [inlined](#a-function-called-in-a-loop-is-inlined-into-it). The functions are asked for while
lowering (`FunctionValueReach.known_to_reach`), and `low_optimization_passes/direct_calls` writes the test. A value
whose flow is not known (cast from a union, answered by foreign code) and one that three functions or more reach are
called by address. A function that was [joined with a copy for another type](#copies-per-type-that-are-the-same-are-joined-first)
before is looked for under the name it was joined into, since that is the address its values hold: looked for under its
own name, it seemed not to reach the call, and the call went straight to the other function.

Measured on 500 million calls of one of two small functions: 1.85 s before, 1.18 s after.

What a moron can observe: only time.

## A call that returns at once on a test is tested in place

A call inside a loop to a function too large to inline, whose first block only reads and compares (loads,
constants, copies, comparisons, unchecked arithmetic, whole or decimal, at most twelve instructions, none writing a
parameter) and then returns nothing on one side of its branch, makes that test in the caller: the call runs only on the other side. A
list's `reserve()` called by every `append` is a compare with the capacity, and the call is made only when the list
grows. The function is called as before when it runs, and reads its test again. A call tested in place stays
marked so when the function holding it is inlined, since its test is copied in front of it, so it is never tested twice.

**When it does not apply:** to a function the compiler wrote, one that answers a value or waits, or a call outside
any loop. **What a program can observe:** nothing but time.

## Objects that never leave their function live in registers or the frame

After inlining, each function's objects are followed from where they are made: every register a copy joins to the
one an allocation writes forms a group. A group **leaves its function** when one of its registers is a parameter, is
written by anything but an allocation or a copy, is stored into memory, is passed to a call (other than its own
release, or a call that [keeps nothing of it](#what-a-call-keeps-nothing-of)), is answered with a presence, waited
on, or used in any other way; reading and writing its attributes at fixed offsets, retaining it, releasing it and
[comparing it](#an-object-compared-for-sameness-lives-in-the-frame) do not make it leave. A group that does not leave is placed in one of three ways, the first that fits:

1. **One object at a time, in registers.** When no register of the group still holds an earlier object whenever
   the group makes a new one (a loop that makes one row, one copy or one buffer each pass and lets it go before the
   next), every attribute the function touches is one register, shared by the whole group. A read is that
   register, a write sets it, the allocation sets them all to zero (what fresh memory holds), and the object is
   never made. Its count is a register too when the class releases attributes when it is freed (a row of items):
   a retain adds one, a release takes one away and, when it reaches zero, releases those attributes, exactly as
   freeing the object would have.
2. **Several objects, each in its own registers.** When objects of the group overlap in time (a velocity added to
   itself each pass: `velocity = velocity + pulled` makes the new one while the old is still read) but every copy
   of a register is its last use, so no two registers name one object, and the class releases nothing when it is
   freed, each register of the group gets its own register per attribute and a copy copies them all.
3. **In the frame.** Otherwise, when the class is at most 4096 bytes, and the function makes at most one object of
   the group at a time, makes it outside every loop or lets
   [each place's object go before that place makes the next](#each-place-that-makes-an-object-has-its-own-room), the allocation becomes
   room in the function's frame (`FrameRoom`, cleared to zero where it is made) and its address in a register;
   its retains and releases are dropped, and so is the write of its count when nothing reads it (no load of the
   count in the function, and no callee it is handed to loads it, reads through an address made from it or copies
   its bytes).

An object of a group placed in registers that is answered by `return` is made at the return, with every attribute
written from its registers and a count of one, so a function that builds its answer through a loop of temporary
objects makes one object, not one per pass.

The free function of the class says which attributes it lets go of: each one it reads from the object and either
passes to `_release` or counts down in place and frees with the attribute's class's own free function (how
[letting go of an object of a known class is direct](#letting-go-of-an-object-of-a-known-class-is-direct) writes
it). A row of items (`{position: positions[entity], velocity: velocities[entity]}`) passed to an inlined
`update_each` is therefore registers, with no allocation per pass
(`a_row_of_borrowed_items_lives_in_the_frame`: 753 ms before, 530 ms after).

An object whose class has a `dispose_foreign_resources()` is placed only in the frame, where [its `dispose_foreign_resources()` runs when it is let
go](proofs.md#an-object-with-a-drop-lives-in-the-frame).

It does not apply to an object whose class is held back by back references or frees its attributes
in another way than releasing them, to an object read at an offset that overlaps another read, to one whose
attribute is read both as signed and unsigned, to one of more than 32 attributes in registers, or to anything in a
function that waits. A whole number attribute narrower than 64 bits read back from a register is cut and extended
as the read would have done.

What each field holds where a block starts is found by rounds over the blocks until one changes nothing, with no
round limit (#495, #548). A block is reached first through a reached predecessor (the first block from nothing
known), and from then on what enters it only loses values: it is what its reached predecessors leave, kept where they
all agree, and a block leaves less when less enters it (an allocation sets its fields to zero, a store sets or forgets
one, a retain or a release moves a known count). So a field at a block only goes from unreached, to one known value,
to unknown, and the rounds end within (fields + 1) x blocks changes. The compiler needs at most 66
rounds (`Intrinsics.typed_access`), the spec programs at most 70 (`function_value_in_frame`).

What a moron can observe: only time and memory. An object in registers or in the frame is never allocated, so
`--debug-memory` counts fewer allocations and frees. A `dispose_foreign_resources()` runs as often, as early and in the same order as before.

```gdscript piece
func simulate(steps: Integer): Offset {
    var position = Offset(0.0, 0.0, 0.0)
    var velocity = Offset(1.0, 0.5, 0.25)
    var step = 0
    while step < steps {
        var moved = velocity.scaled(0.001)
        position = position + moved
        step = step + 1
    }
    return position
}
```

`scaled` and `+` are inlined, `moved` and every `position` but the answer live in registers, and the one object
made is the answer, at the `return`.

### Each place that makes an object has its own room

A room in the frame belongs to the allocation it replaces, not to the variable, so objects of one group may overlap
as long as no two of them come from the same place. In `picked = tally.tripled` the new function value is made while
the old one is still held, and each lies in its own room. What each register may hold is followed from every
allocation in a loop: where the function reaches that allocation again and a register that is still read may hold
its earlier object (`before = now`), the objects stay on the heap.

An object whose class lets go of attributes keeps its count in its room: a retain and a release count there without a
lock, and the release that reaches zero lets go of the attributes and frees nothing. So a function value picked
while running and only called allocates nothing, whether the callee is inlined or not
(`each_place_that_makes_an_object_has_its_own_room`).

When it does not apply: in [a function that may call
itself](proofs.md#a-function-that-may-call-itself-gets-no-further-rooms), where every room counts once a level.

What a moron can observe: fewer allocations.

### An object compared for sameness lives in the frame

`==` and `!=` between objects without `equals` compare addresses. A group compared that way does not leave its
function, but it is placed only in the frame (the third placement), never in registers, where it would have no
address: its room is an address no other object has while it lives, and the group holds one object at a time
there, so the comparison answers what it would on the heap. A loop that makes an object each pass and compares it
with one made before the loop made one object per pass before (`compared_object_in_the_frame`: 1022 allocations
for 1000 passes before, 20 after, the one less a written text in the frame). An ordering comparison of an address still makes the object leave.

**Checked by:** tests/memory/compared_object_in_the_frame (allocations with --debug-memory).

### A row's count is followed while compiling

What a class lets go when it is freed is read from its compiled `_free_` function, whether that releases each
attribute with a call or with the release written in place (a test for null, the count taken down by one and the
object's own `_free_` where it reaches zero), so a row of a `type` holding objects is placed in registers like any
other. Where the count of an object placed in registers is known (one when it is made, one more at each retain, one
less at each release, followed along every path), a retain and a release write the new count and nothing else, and
the release that brings it to zero lets go of the row's attributes in place, with no test.

### What a call keeps nothing of

A call keeps nothing of its argument at a position when, in the called function, the parameter and every copy of it
are only read through, written through, copied from or compared, or passed on to a call that keeps nothing of it
in its turn, [the function itself included](proofs.md#a-parameter-handed-to-the-same-place-of-the-same-function-is-kept-by-nothing): never stored, answered, retained or released. An
object passed only to such calls can still live in the frame (the third placement above), since nothing can hold
its address after the call returns. A call that stores an address made from its parameter (the parameter plus an
offset) into the parameter itself keeps nothing of it either: that is how a `Buffer` points at the room inside it,
and the address lives exactly as long as the object.

**Checked by:** tests/optimizing/a_function_that_calls_itself_keeps_a_small_frame.

### Joined registers stay one step from their root

The [proof that places objects](proofs.md#objects-that-never-leave-their-function-live-in-the-frame) joins the registers
a copy ties together, so that what one of them does counts for all. Each register points at another of its group, up to
the one that stands for it. While registers are joined, each question for that one also shortens the way it took, and
before the uses are studied every register points straight at it (`PlacedObjects.shortened_root_of`,
`shorten_every_way`, and `KeptParameters.root_of`). A chain of n copies used to be walked in full at every question, n
times n steps (mortaro/spite#1160). Which register stands for a group is the same as before.

### The parts of an object kept in registers are let go as its free function lets them go

When an object lives in registers, its free function is not called: the pass that places it lets go of each part the
free function would have let go of. It lets go of a part with the same count, plain or locked, that the free function
uses for it, and the free function decided that by the part's class
([plain counts where no other thread counts a class](#plain-counts-where-no-other-thread-counts-a-class)). Before,
every such part was let go with a locked subtraction in a program with threads.

```gdscript piece
func labelled(seed: Integer): Integer {
    var note = Note(seed)
    notes.append(note)
    var label = Label(note)
    return label.note.seed + 1
}
```

When bands run somewhere else in the program and no other thread counts a `Note`, `label` lives in registers and lets
go of its note with a plain subtraction. A part whose class another thread counts, such as a `String` the bands make,
keeps its lock.

**Why it is right.** The free function is written for the class, and its counts hold wherever an object of the class
is let go. A part the free function lets go through a call of its own, or takes apart in a way the pass does not read,
keeps its lock (`InlinedFree.counts_plainly`, `PlacedObjects.plain_children`).

**What a program can observe:** the time. Checked by `tests/optimizing/parts_of_a_placed_object_count_as_their_class`.

## A buffer that never leaves its function lives in the frame

A `Buffer` that a function makes and that never leaves it (a local list's storage, a variadic list's, a list made
with `List()` and filled by appends) is room in the function's frame instead of a heap block: the room is cleared
where the buffer is made, and the buffer is marked as living inside another value, the mark a buffer inside a
`String` carries. Its count is kept as before, and the release that brings it to zero runs the buffer's own free
function, which lets go of its bytes when they grew out of the room inside it and, seeing the mark, leaves the
buffer itself alone. A buffer whose bytes fit in the room inside it (48 bytes) therefore costs no allocation at all. One
that would be made [without that room](#a-buffer-carries-room-inside-only-when-it-is-made-for-a-few-bytes) gets it in the
frame, where it costs nothing to keep, and isn't marked as having none.

**When it applies:** to a buffer that never leaves its function by the rules of [objects that never leave their
function](#objects-that-never-leave-their-function-live-in-registers-or-the-frame), made at most one at a time in a
loop or outside every loop, of at most 4096 bytes, in a function that never touches the mark itself, and only when
texts are held whole (the buffer's free function reads the mark). The object that held it is often placed first
(the list in registers), so the placement runs a second time right after the first cleaning, when the buffer is
handed only to its own functions and released.

A buffer whose constructor ran while compiling is written out finished, with the address of its own room in it. That address
is the buffer's own as long as it is only read through, compared, or stored into the buffer itself.

**When it does not apply:** a buffer stored in an object that stays on the heap, answered, or passed to a call
that keeps it.

**What a program can observe:** fewer allocations under `--debug-memory`, and the time.

```gdscript piece
func largest(...values: List<Integer>): Integer {
    var biggest = 0
    var index = 0
    while index < values.count {
        if values[index] > biggest {
            biggest = values[index]
        }
        index = index + 1
    }
    return biggest
}
```

Inlined into `var biggest = largest(round % 10, round % 7, round % 13, round % 3)`, the list is registers and its
buffer is room in the caller's frame: the four items fit inside it, so the call allocates nothing.

## A buffer starts with the room it is proven to use

`Buffer(size)` is a starting size, a suggestion and never a promise (D1757): where the compiler proves that fewer
bytes are ever used, the buffer starts with those, and it never starts one larger than asked.

**When it applies:** to a local made by `Buffer(n)` with `n` a number, declared once and outside every loop, never
assigned again, whose every read is a call of its own on it: appends of one number (`append`, `append_integer_little_endian`
and the like, each adding as many bytes as the number's class holds, read from its `set_this`), made outside every
loop, its `filled_bytes`, and functions that read or write only bytes already appended (`is_empty`, `get_at`, `set_at`,
the `read_` and `write_` functions, `truncate`, `clear`, `copy`, `slice`). The bytes appended in all are its start, when they are fewer than
`n`. A start that fits the room inside the buffer (48 bytes) then needs no block at all
([a buffer that never leaves its function lives in the frame](#a-buffer-that-never-leaves-its-function-lives-in-the-frame)).

**When it does not apply:** a buffer passed, stored, answered or handed to a foreign call, appended to in a loop,
given a run of bytes (`append_buffer`) or written past its count (`take_written`).

**What a program can observe:** fewer allocations under `--debug-memory` (`tests/memory/trimmed_buffer`), and the time.

## A buffer grows where its count does

How a `Buffer`, a `List` and a `String` make room is the compiler's, never code the library or a program can name
(D1735). The library says only what the bytes are: `Buffer(size)` sets `_capacity`, the room it was given; an append
raises `item_count` and writes the bytes below it; a list writes its new item at `_length`. The compiler writes the
rest in `high_intermediary_representation/building/room_forms.spite`:

- setting a buffer's `_capacity` first makes that much room, through `_resize_room`, an intrinsic the compiler
  declares on `Buffer` itself;
- raising a buffer's `item_count` first calls `Buffer._reserve(count)`, and writing a list's item at its `_length`
  first calls `List._reserve(_length + 1)`, functions the compiler writes: when the room is short it grows to twice
  what it held, or to what is wanted when that is more (a list to at least four items), so a run of appends copies
  each byte a constant number of times;
- a join in one piece grows its text once for all its pieces through `String._make_room_for`, which it writes the
  same way.

The functions are placed at the attribute they serve, so a crash inside one names that line, and they are
[tested in place](#a-call-that-returns-at-once-on-a-test-is-tested-in-place) and inlined like the library's own.

```gdscript piece
func squares(count: Integer): List<Integer> {
    var made = List<Integer>()
    var index = 0
    while index < count {
        made.append(index * index)
        index = index + 1
    }
    return made
}
```

**When it applies:** every count a buffer raises and every write at a list's end. Setting a count or a capacity to
a written `0` makes no room. **What a program can observe:** nothing but the time and the room, which is at most
twice the bytes held.

**Checked by:** tests/optimizing/a_buffer_and_a_list_move_only_as_they_double.

### A room that cannot double grows to the largest there is

Twice a room past 1 GiB (1073741823) does not fit in an `Integer`, so `_reserve` doubles only a room at most that
large. A larger one grows once, to the 2147483647 bytes an `Integer` can count: at most twice what it held, as below
1 GiB. A text or a buffer filled piece by piece past 1 GiB then keeps growing instead of stopping at a doubling that
does not fit (mortaro/spite#1324), and copies its bytes once more, not at every append. A list doubles without asking:
its `_reserve` stays short enough to be built into its callers, so a short list made in a function needs no room of its
own in the heap. A text that `_ready_to_grow` makes ready for its first append asks the same (`RoomForms.doubled_when_it_fits`).
Checked by: tests/other_languages/a_buffer_past_one_gibibyte_has_room_for_more.

### A text too long for its count stops the program

A text counts its bytes in an `Integer`, so it holds at most 2147483647. mortaro/spite#1324. A join adds the lengths of its pieces as 64-bit
numbers, and used to keep the lowest 32 bits of a larger sum: two texts of 1.5 GB joined to one whose `length` was -1294967296.

- A text [joined in one piece](#text-joined-in-one-piece) compares the sum with that limit before it asks for the room (`TextJoins.stop_when_too_long`).
- A text that is appended to compares the length it will have in `String._make_room_for`.

Both stop through `String._length_that_fits`, a function of the library whose `crash` says there is no room for a text past 2147483647 bytes
(`room_for_a_text_past_2147483647_bytes is null`), then the lines of the program. The name of that local is the message, and the report does not
show how long the text would be: a line printed from here, or a second comparison, costs objects in every program that joins texts
([short texts](#a-text-takes-the-room-its-bytes-need)). **What it
costs:** one comparison and one branch never taken for each join with a text in it and two pieces or more. A text made of one piece, and one
made of numbers and written words only, is never that long and compares nothing.

- **Checked by**: tests/strings/a_joined_text_too_long_for_its_count_stops, tests/strings/an_appended_text_too_long_for_its_count_stops.

## A stop inside the library names the program's lines

mortaro/spite#1324. A number that does not fit, and a division by zero, stop with a line written by the machine code
itself (`ColdStops`), which names where the operation stands. Inside the standard library that names no line of the
program, so there the stop also walks the calls (`RuntimeRoutines.walk_the_calls`, `Spite.Fault.frames`) and prints
their `spite.frame` lines, as `crash` does. **What it costs:** one call in the code that only runs when the program
stops, and one entry in the table of calls. A stop in the program's own code already names its line and walks
nothing.

A function the compiler writes (`List._reserve`) has no line and no operation anybody wrote. Its stop walks the calls too, and says "a size" where the
operation would stand.

- **Checked by**: tests/failure/an_overflow_in_the_library_names_the_programs_line, tests/failure/a_full_buffer_names_the_programs_line (a buffer
  over memory of C that already counts 2147483647 bytes, so nothing that large is ever taken).

## A loop that fills sets its room aside once

A loop that counts up says before it starts how often it runs, so a `Buffer` or a `List` it adds to on every pass gets
its room once, before the loop, instead of growing by doubling on the way (D5427, mortaro/spite#85).

```gdscript piece
func filled(size: Integer): Buffer {
    var bytes = Buffer()
    var index = 0
    while index < size {
        bytes.append(7)
        index = index + 1
    }
    return bytes
}
```

For a `size` of 100,000 the buffer ends with 100,000 bytes of room, where it ended with 131,072, and its bytes were never
copied. `high_optimization_passes/filled_rooms` runs last among the high passes and writes two statements before the loop:
the count wanted in all, `filled_bytes + amount * (size - index)` worked out as a `Long`, and, when that many items fit
the 2147483647 bytes an `Integer` can count, a call of [`_reserve`](#a-buffer-grows-where-its-count-does), which does
nothing when there is room already. A count of zero or below, and one that does not fit, are therefore as before.
`_reserve` still at least doubles, so a function that adds three items and is called a thousand times copies each item a
constant number of times.

**What an append is.** No name is asked for: a call adds `n` items when the function it calls first reserves the room for
`count + n` of its own object (`rooms_asked.spite`), which is what the compiler writes into every function that raises a
count by a number: `append`, `append_integer_little_endian` and the rest. Several in one pass add up.

**When it applies:** in a build that sees the whole program, to a `while` with `index < bound`, whose last statement is
`index = index + 1` and the only one to assign `index`, when

- the append is a statement of the loop's own body, on a local, on `this`, or on an attribute read from one of them that
  nothing in the loop assigns;
- nothing in the body returns;
- the bound is a number written in the program, a local the loop does not assign, or an attribute or the count of a list,
  a `Buffer` or a text that nothing in the loop assigns or shrinks;
- and, unless the bound is a written number or such a count, the body surely runs to its end every time: it has no
  `crash`, no loop, no arithmetic that may not fit, and calls nothing that may halt. A size read from a file or the
  network can so never claim memory the loop doesn't fill. A count needs no such care: that many items are already in
  memory.

A call of a function that does nothing but such a walk over its own list, handing each item to a function (`each`), is
the same loop: `items.each(made.append)` sets aside `items.count`. `map` and the other functions of the library that
fill a list in a `while` of their own are read like any other.

**When it does not apply,** the room grows as before. Each append still compares the count with the room, except where it is
[written in place](#a-new-list-of-numbers-is-written-in-place).

**What a program can observe:** the time, the room (`reserved_bytes`), and fewer allocations under `--debug-memory`.
Checked by: tests/loops/a_loop_that_fills_sets_its_room_aside_once, tests/optimizing/a_loop_that_may_end_early_sets_no_room_aside.

## A list starts with the room its tests needed

`spite --test` notes how many items each list a line of the program makes comes to hold, and a release build made in the same
folder gives a list made there that room at once, instead of growing it by doubling on the way (D5433, mortaro/spite#1379).
Only a count decides, never a time, so the same tests give the same notes and the same bytes (D5674).

```gdscript piece
func long_words(words: List<String>): List<String> {
    var kept = List<String>()
    var index = 0
    while index < words.count {
        var word = words[index]
        if word.length > 3 {
            kept.append(word)
        }
        index = index + 1
    }
    return kept
}
```

No loop says how many words are long, so [the loop](#a-loop-that-fills-sets-its-room-aside-once) sets no room aside. A
test that hands it a hundred words, sixty of them long, five times, notes for `Shelf.long_words 2` five lists that grew to a
room of 64, and the release build writes `kept._reserve(64)` right after the list is made.

**In a development test build** (`spite --test`) `high_optimization_passes/noted_rooms` adds a call before each `return` of such a local, and at the
end of the block it is declared in, that notes its count under the function and the line it is made on. What it notes is
the room the list reached: a list grows from 4 items by doubling, so its count falls into one of 15 steps, 4, 8, 16 and on
to 65,536, and the note adds one to that step. The notes go to a singleton the compiler writes for the test run (`testing/tested_rooms.spite`). The pass gives each line a slot
while it compiles, and the test run makes all of them before anything else, so noting allocates nothing and a test that
counts its own allocations counts the same. Each test runs as a process of its own, and one that passes writes what it
noted to a file of its own, `.spite/build/tested_rooms/<test>` beside the executable, only when that file says something
else (D5577): a second run of the same tests writes nothing. A test that passes and notes nothing removes its file. A list
made in a `test_` function is never noted: it doesn't exist in a release build.

`spite --test --release` notes nothing and leaves the folder as it is, since its calls into the singleton would make the
functions it tests other code than the release build has. It reads the notes like a release build, so it tests the code
that ships.

**In a release build** `high_optimization_passes/rooms_from_tests` runs after the loops have set their rooms aside. It
reads every file of `.spite/build/tested_rooms` of the program's folder and adds up the steps of each line. The room is
the largest step that at least three quarters of the lists made there reached, and `_reserve` is called with it right
after the list is made. So one test that fills a list once with 40,000 items doesn't give that room to the thirty calls
that hold ten: they get 16, and the large one grows as before. Where most lists hold three items and one holds 60,000, the
room is 4, and nothing is reserved. The counts are added up as `Long`, so no number of tests makes them overflow.

**When it applies:** to a local of the program's own files, not of the library and not of a `test_` function, that is made as an empty list
(`List<String>()`) in its declaration, declared once and never assigned again, and not kept in the frame; when
that room is more than four items, the room every list gets at its first item. The room is at most 65,536 items. A local whose room a loop sets aside already gets nothing more: what the code proves comes first.

**What a program can observe:** the time, the room (`reserved_bytes`) and the bytes it holds (`program.live_bytes()`). The count under
`--debug-memory` stays, since a list that grows isn't counted as an allocation. A note is a guess, never a
promise: a list that is given more grows as before, and one that is given less holds the room its tests needed until it
goes. A build that finds no notes, such as one of a program without tests, is the same as before.

**Not yet:** a file that a test which is gone or now fails left behind stays and counts, until the folder is removed;
a dictionary, a `Buffer` or a text; a list that is held in an attribute or handed on before it is filled;
objects that are made and freed together taken from one block; and tests that are a program of their own, which loads
the program it tests: they write their notes beside their own build, where the release build of that program doesn't
look.

Checked by: tests/optimizing/a_list_starts_with_the_room_its_tests_needed.

## A loop that adds pieces sets their room aside

A pass may add a whole run of bytes, or a piece to a text. How long it is stands in the piece, so the loop above it says as much as one
that adds single items: `passes * length`.

```gdscript piece
func repeated(piece: Buffer, times: Integer): Buffer {
    var bytes = Buffer()
    var index = 0
    while index < times {
        bytes.append_buffer(piece, 0, piece.filled_bytes)
        index = index + 1
    }
    return bytes
}

func ruled(word: String, times: Integer): String {
    var line = ""
    var index = 0
    while index < times {
        line = "{line}{word}-"
        index = index + 1
    }
    return line
}
```

`filled_rooms/added_amount.spite` reads the amount out of the function that is called: what it reserves beyond its own count is one of
its parameters, or the count of one, and the call says what that is. Written texts and numbers add up, and one piece may have a length
that is only known at run time. A text is first made [ready to grow](#text-appended-to-itself-grows-in-place), as its first pass would
make it, and only when there is a pass.

**When it applies:** to the loops of [the section above](#a-loop-that-fills-sets-its-room-aside-once), when the piece's length is a count
nothing in the loop changes. Then the loop must surely reach its end, and the append must not be able to halt, whatever the loop counts
to: a count of 50,000 is in memory and so is a piece of 50,000 bytes, but not their product. `append_buffer(piece, 0, piece.filled_bytes)`
can't halt; with another start or count it may, and its room grows as before. The texts a piece is joined from (`"{word}-"`) are
part of the amount, so their sum fits whenever the room does, and joining them can't halt either.

**When it does not apply:** a piece that differs from pass to pass (`"{text}{index}"`), two pieces whose lengths are both only known at run
time, and a piece that is the buffer itself. The report names the reason.

**What a program can observe:** the time, the room, and fewer allocations.
Checked by: tests/loops/a_loop_that_adds_pieces_sets_their_room_aside.

## A new list of numbers is written in place

A loop that fills a new list of numbers knows, once its [room is set aside](#a-loop-that-fills-sets-its-room-aside-once), where each
number goes: pass `index` writes item `index`. So it needs no `append` that compares the count with the room and raises it.

```gdscript piece
func numbered(count: Integer): List<Integer> {
    var made = List<Integer>()
    var index = 0
    while index < count {
        made.append(index)
        index = index + 1
    }
    return made
}
```

`filled_rooms/in_place.spite` asks for the room of all items before the loop, turns the `append` into a plain write at `index`, and sets the
count once, after the loop. Without a call and a comparison per pass, such a loop is shorter, and it often
[runs eight at a time](#a-counted-loop-over-numbers-runs-eight-at-a-time).

**When it applies:** where the room is set aside for one list, with one `append` in the loop's own body, and

- the items are numbers or `Boolean`s, and `append` does nothing but write and count: nobody listens to such a list, and it keeps no index.
  `append` of a single byte to a new `Buffer` is the same;
- the list is a local made empty, and the counter is set to 0, in the block the loop stands in. Nothing between the two and the loop
  names either, and the loop names the list only in the `append`. So nothing can read the list while its count is behind. A pass that
  halts leaves a list nobody can reach, and freeing a list of numbers does not look at the count.

**When it does not apply,** the room is set aside as above and each `append` stays.

**What a program can observe:** only the time. A list that would need more than the 2147483647 bytes a list can have halts before
the loop, where it halted in one of its passes.

## A part that is only read is read where it stands

A part of a `Buffer` or a text (`slice`, `read_buffer_at`) is a copy: an object, and a block for its bytes. A program that only reads the
part needs neither. It reads the bytes where they are, in the whole (D1714, mortaro/spite#111, mortaro/spite#225).

```gdscript piece
func summed(bytes: Buffer, at: Integer): Integer {
    var part = bytes.read_buffer_at(at, 2048)
    fallback part
    var total = 0
    var index = 0
    while index < part.filled_bytes {
        total = total + part[index]
        index = index + 1
    }
    return total
}
```

`high_optimization_passes/parts_in_place` keeps three values instead of the part: the whole, the place the part begins at and its count,
which is -1 where the program would have got `null`. `part != null` asks the count, `part.filled_bytes` is the count, and each function
that is called on the part, or given it, is called in a copy that takes the whole, the beginning and the count.

`part/maker.spite` knows a function that makes a part by its shape: it answers `null` or a new object filled by one copied run of its own
bytes. `part/reading.spite` writes the copies of the functions that read. What it finds no such reading for keeps the part as it was.

**When it applies:** in a build that sees the whole program, to a part declared in a local that is never assigned again, when

- each use of it asks whether it is there, reads its count, reads a number out of its bytes, or calls a function that does only that;
- [nothing writes bytes while the part is read](proofs.md#nothing-writes-the-bytes-while-a-part-is-read).

**When it does not apply,** the part is copied: when it is answered, kept in an attribute or a list, printed (a `crash` that names it
prints it too), changed, handed to a function value, or when a text is built, a buffer filled or a function of C called between its declaration
and its last use.

**What a program can observe:** the time, and fewer allocations.
Checked by: tests/optimizing/a_part_that_is_only_read_copies_nothing, tests/optimizing/a_part_is_copied_when_bytes_may_change,
tests/optimizing/a_part_is_copied_when_c_writes_the_bytes, tests/optimizing/a_part_is_copied_when_a_wait_changes_bytes.

## A part of a list that is only read is read where it stands

A part of a list is a new list that shares the items at some of its places (D5462). A program that only walks it, counts it or reads
its items needs no list for it: it reads the items where they are, in the first list (mortaro/spite#1432).

```gdscript piece
func letters(names: List<String>): Integer {
    var part = names.copy()
    var total = 0
    part.each(count_the_letters)
    return total + part.count
}
```

It is [the pass for bytes](#a-part-that-is-only-read-is-read-where-it-stands), `high_optimization_passes/parts_in_place`, with the
same three values: the first list, the place the part begins at and its count. `part.count` is the count, `part[index]` reads the
first list at the beginning plus `index`, and `each`, `get_at` and every other function called on the part, or given it, is called in
a copy that takes the three.

`part/run_of_items.spite` knows a function of a list that makes a part by its shape: it makes an empty list, walks a counter up by one
while it is below an end that the walk doesn't change, appends the item at the counter, and answers the list. Before that it may only
work out numbers and answer the empty list. The part begins where the counter starts and counts the places up to the end, none when
the end isn't past the beginning. Today the library's `List.copy()` is such a function; `names[1..2]` (mortaro/spite#1431) gets the same
when it is written this way.

**When it applies:** in a build that sees the whole program, to a part declared in a local that is never assigned again, when

- each use of it reads its count, reads an item, or calls a function that does only that;
- [nothing changes a list of its class while the part is read](proofs.md#nothing-changes-a-list-while-a-part-of-it-is-read), and no
  other thread counts one.

**When it does not apply,** the part is a list as written: when it is answered, kept in an attribute or another list, changed, handed to a
function value, compared with `===`, or when anything writes a list of its class or calls C between its declaration and its last use.
A part nothing changes that is [the whole list](#a-deep-copy-nothing-changes-is-the-original) is shared before this pass sees it.

**What a program can observe:** the time, and fewer allocations: no list, no room for its items, and its items are not counted.
Checked by: tests/optimizing/a_part_of_a_list_that_is_only_read_copies_nothing, tests/optimizing/a_part_of_a_list_is_copied_when_a_list_changes.

## A buffer carries room inside only when it is made for a few bytes

A `Buffer` is its head, its counts and a pointer to its bytes, 40 bytes, and one made for a few bytes carries 48 more
right after them, so a short buffer is one allocation and not two. That room is wasted in a buffer that stays empty
(Slop's crowd scene keeps 270,000 `Buffer`s alive, most of them empty: 13 MB of room) and in one whose bytes never fit
it. So `Buffer(0)`, and `Buffer(n)` with `n` written as a number over 47, are made without the room, and their first
bytes take a block of their own; `Buffer(n)` with `n` from 1 to 47 carries it as before. When `n` is a local, the
making asks it when it runs (two comparisons beside the allocation): a dictionary's new table, a `slice`.

```gdscript inside
var bytes = Buffer(0)

func Note() { }

func write(value: Integer) {
    bytes.append_integer_little_endian(value)
}
```

A `Note` nobody writes to holds 40 bytes of `Buffer` where it held 88, and no block for bytes it doesn't have. One written to takes a block of 48 bytes for
its first bytes at the first append, the room it would have carried.

- **Who keeps the room.** `high_optimization_passes/buffer_rooms` marks a making that is about to be filled
  (`MakeObject.keeps_its_room`): a local `Buffer` that a later line of its function appends to, in its block or in
  one inside it, and an attribute's default `Buffer` that every constructor of its class appends to on its own lines.
  Such a making carries its room whatever it asks for.
- **A list's own `Buffer`.** A list that grows out of [the shared empty room](#an-empty-list-holds-no-room-of-its-own)
  makes its `Buffer` with the room when the four items of its smallest first growth fit it, so for items of up to 8
  bytes, and without it for larger ones, whose first growth never fits. The size of an item is known while compiling, so
  `_reserve` holds one way to make the `Buffer`, small enough to be copied into a function: there the list and its `Buffer`
  [live in the frame](#a-buffer-that-never-leaves-its-function-lives-in-the-frame), and no test for the room runs. A
  dictionary's table takes no room it would leave behind.
- **A `Buffer` in the frame** always has the room
  ([above](#a-buffer-that-never-leaves-its-function-lives-in-the-frame)).
- **The mark.** A `Buffer` made without its room has a flag byte set (`Layout.roomless_flag_offset`): beside the marks
  of a text's `Buffer` and of an orphan in the spare bytes of the count's slot, or, when classes take a two-byte word,
  in the first byte a packed `Buffer` leaves free (after its `Boolean`, in the padding of its 32 bytes). Only `_resize_room` reads it, on the way where the storage is still
  null: a `Buffer` with the mark takes a block of its own once it is asked for a byte (`lowering/intrinsics.spite`,
  `carries_its_room`). Every
  other place finds the room as before, by comparing the storage with the address right after the `Buffer`, which a
  block of its own never has: freeing (`free_the_storage`), a hand-over to C (the storage, or eight zero bytes in the
  program's data when there is none, so C reads an empty text and never a null; `lowering/calls.spite`), copying
  (`copy`, `slice`), the count watcher (the tag in front, never the
  size), `--debug-memory`'s report (each block's own size), a text's `Buffer` (always made with its room, never
  marked), the shared empty room and lists in the data (written with their storage, never marked), and
  the evaluation while compiling (a plain load). A build for hot reload makes every `Buffer` with its room, so a
  reload never compares layouts of two sizes.
- **The first block.** A `Buffer`'s first growth from no room asks for at least 47 bytes
  (`building/room_forms.spite`), so the first bytes of one made without room take one block of 48 and move no more
  until they outgrow it, as they did in the room inside.

**When it does not apply:** a build for hot reload; a `Buffer` made with room from 1 to 47, or with room any other value
than a number or a local (`copy()` asks for its `filled_bytes`), which carries it as before.
**What a program can observe:** the memory, `program.live_bytes()`, and one allocation more under `--debug-memory`
for a buffer made without room that is written later
(`tests/other_languages/a_buffer_made_for_no_bytes_carries_no_room`).

## An empty list holds no room of its own

A list's items live in a `Buffer` the list holds (`var _buffer = Buffer(0)`), and a `Buffer` is 80 bytes: its header,
its counts and 48 bytes of room for short contents. Most lists a program makes are never given an item (an empty
list of parameters, of joins, of notes kept in case): in the compiler's own `--validate-unreached` 6.9 of its 7.7 million live
lists were empty at the peak, and their buffers were 0.66 of its 2.3 GB of objects. Every list made with `List()`
(a local, an attribute's default, an item appended, an argument, an answer) starts with one shared empty `Buffer` in
the program's data instead of a block of its own, and the first time it grows (`List._reserve`, which [the compiler
writes](#a-buffer-grows-where-its-count-does)) it makes its own `Buffer` and grows that, so a list that never holds
an item costs only the list.

**When it applies:** to a `List` made with no arguments, whose items are not [held in one array per
attribute](#a-lists-objects-sit-in-one-array-per-attribute) (those grow through their own room code), in every
build except one for hot reload. The making is lowered without the list's defaults (its numbers start at 0) and
stores the shared `Buffer`'s address, a `Buffer` written into the data with a count no release brings to zero
(`low_intermediary_representation/lowering/values.spite`). A list with another slot (an observer someone subscribes
to) is made with its defaults, and the defaults store the shared address in place of `Buffer(0)`
(`lowering/statements.spite`), so it shares the room too. Before it grows, `_reserve` calls
`_resize_the_shared_room()` (`high_intermediary_representation/building/room_forms.spite`), an intrinsic the lowering
writes as a comparison of `_buffer` with that address and, only when they are the same, a new `Buffer` stored in its
place with nothing let go (`lowering/intrinsics.spite`). Nothing ever writes into the shared `Buffer`: every write
of an item comes after `_reserve`.

Three passes know the shared address, so a list that starts with it is optimised as one with a `Buffer` of its own:

- **The frame.** The `Buffer` `_reserve` makes at a list's first item [lives in the
  frame](#a-buffer-that-never-leaves-its-function-lives-in-the-frame) when the list never leaves its function, like
  the one a list's defaults made before. A register given the shared address does not make the buffers it is joined
  with leave the function (it holds no object of theirs, and a buffer in the frame is still let go by its own
  release, which takes the shared one's count down as before), and a copy of a register that holds the shared
  address on every path into it (followed through the blocks: the address hoisted out of a loop for the comparison)
  joins no group, so that copy does not keep a buffer of the loop alive when the next one is made
  (`proofs/objects_in_the_frame/study.spite`). Only a group of buffers may hold the shared address; any other group
  that does stays on the heap.
- **The evaluation while compiling.** The shared address is a constant to it, like a text literal: a function that
  makes a list and asks `_reserve` still runs while compiling (`var shown: String? = ratio` is a text in the data
  again, `tests/memory/text_cast_to_optional_text_is_released` 30 allocations to 14). It reads the shared `Buffer`'s count
  as the count it starts with, and lets a retain or release of it pass, since no release brings it to zero and
  nothing else reads it (`low_optimization_passes/machine.spite`).
- **Inlining.** Taking the shared address does not count as taking an address (the rule that keeps a singleton's
  making out of line), so an attribute's default that makes a list is still copied into its caller and the object
  holding the list can live in registers.

**What a program can observe:** one allocation less under `--debug-memory` for every list that never holds an item
(`tests/memory/empty_lists_share_their_room`, `tests/memory/local_lists_share_their_room`), and the memory; a list that grows
makes its own `Buffer` at its first item instead of when it is made, and in the frame when the list never leaves its
function (`tests/memory/buffers_in_the_frame`, `tests/memory/a_held_list_grows_in_the_frame`).

## An empty list default is shared until it is changed

An attribute whose default is an empty list (`var frames = List<String>()`) gave every object a list of its own, even
when almost none of them ever holds an item: while the compiler built itself, 4.66 million such lists were alive and
empty, 213 MB. Now the default is the address of one empty list of that class in the program's data, with a count no
release brings to zero, and an object gets a list of its own only when something may change it.

```gdscript piece
var frames = List<String>()

func note(frame: String) {
    frames.append(frame)
}

func get_is_deep(): Boolean {
    return frames.count > 8
}
```

`is_deep` reads the shared list. `note(frame)` first asks whether `frames` is the shared list and, only then, calls
`_own_frames$shared()`, one function of the class that gives the object a new list; the `append` goes into that one. That
store lets go of nothing, since the shared list is never let go. Only the default is the shared list (written by the defaults or by a constructor on its own object): a list made
anywhere else, also `frames = List<String>()` in another function, is the object's own, so a call inside the statement that
makes one can't put the shared list back after the test (`tests/memory/a_call_in_the_statement_can_empty_the_list_again`).

**When it applies**, in a release build, to an attribute of a class of the program (not the library's, not a singleton,
not the entry class) whose default is a library `List` made with nothing (`List<T>()`, `[]` typed as one), when:

- nobody subscribes to a change of a list of that class, so the list holds nothing but its counts and its room;
- the attribute is not reached through a `type` or a shape, and its object is not laid inside its holder or lent;
- no code that [can run on another thread](proofs.md#no-other-thread-counts-a-class) names the holder's class: two
  threads that both find the shared list would both give the object a list, and one would let go of the list the other
  reads (`tests/optimizing/an_empty_list_read_by_bands_gets_no_guard`);
- the program makes objects of the holder's class in a loop, or in a function called from one (as below): the saving
  is one list for each object, and a class made a few times saves a few lists and pays for the test's code
  (`tests/optimizing/programs_keep_to_their_size`);
- no use that may change the list stands where every pass of a loop reaches it, in a function that calls itself, or in a
  function called from such a place or taken as a value (directly or through the functions it calls). A use under an
  `if` inside the loop counts as rare. So a program that fills the list of every object it makes pays no test
  (`tests/optimizing/an_empty_list_filled_on_every_pass_is_not_shared`), and one that reads the lists of all and fills
  a few saves each list it never fills;
- its class is neither a parent [its children keep](proofs.md#a-held-child-keeps-its-parent) nor such a child, and
  the list's items have no attribute of the holder's class (for items of a `type` or a union, no class has one): the
  lists of a kept parent carry a flag in their count, and storing another list into it takes the marks of its children
  off;
- every use that may change, keep or hand on the list reads it through `this` or a local, outside the condition of a
  `while`. Behind an `and`, an `or` or in the condition of an `else if` it must be `this`: the test stands in front of the whole
  statement, where a local may still be `null` (`if box and filled(box.marks) > 0`). Such a use gets the test in front of its statement. Inside a loop that writes none of these attributes and
  calls none of the program's own functions, a test on `this` stands once in front of the outermost loop instead, so
  the loop writes nothing of its object and keeps its attributes where they are
  (`tests/optimizing/attributes_kept_beside_threads`).

A use that only reads gets no test: a call on the list that writes nothing of it and answers nothing it holds (`count`,
`is_empty`, `contains`, `join`, a walk, `==`, `copy()`), a read of one of its items, and a local that holds the list
when every use of the local is such a call and nothing between can reach the program's own code (only library calls of
plain lists and texts, no function values; a function the program adds to `List` is its own code). A call that is also given
what runs the program's code (`marks.contains(added())`) gets the test, since that code may give the object its own list
while the call already holds the shared one. A function of the program that the list is handed to only reads it when
each use of that parameter is such a call, a read of a number it holds, or the same hand-over to a function that only
reads it, and when nothing it calls may fill a list of that class: it could be the holder's own, and the parameter would still be
the shared one (`tests/memory/a_list_filled_while_it_is_read`, `tests/memory/an_empty_list_handed_to_a_reader_makes_nothing`). Anything else, the list handed to a function
that may write it, kept in another object,
answered, compared by `===`, copied with its object by `copy()`, is a use that may change it. A development build, or
one that swaps code, gives each object its own list.

An attribute nothing writes has no slot and is [rebuilt where it is read](#attributes-nothing-writes-are-rebuilt-where-read).
When its default is an empty list and every read only reads, each read is the one empty list in the data, as for
[a list of constants](#a-list-of-constants-nothing-changes-is-made-once), instead of a new list.

**What a program can observe:** fewer allocations (`--debug-memory`), a compare and a branch in front of each
statement that may change such a list, one call the first time an object changes its list, and the memory. Reading, walking or comparing a list that stayed empty makes nothing
(`tests/memory/empty_list_defaults_take_no_room`).

**Where:** the pass `high_optimization_passes/shared_empty_lists` marks the default (`MakeObject.is_shared_while_empty`)
and writes the tests as calls of `_is_the_shared_empty_list()` and of `_own_<attribute>$shared()`, whose store says
`replaces_a_shared_list`; `read_parameters.spite` decides whether a function only reads the list it is handed. The lowering writes the list once into the data as an
[empty constant table](#a-list-of-constants-nothing-changes-is-made-once) (`lowering/shared_empty_lists.spite`); when the
layout can't write the list whole, the default is an ordinary list and the test answers no.

## A list's objects sit inside its storage

A `List` of a class of the program whose objects are only ever put into it fresh and read back from it holds the
objects themselves, one after another in its storage, instead of a pointer to each: `append` copies the new
object's bytes into the next slot, `list[index]` is the slot's address, and the objects of the list sit together in
memory, so a walk over them reads memory in order and loads no pointer. The slot keeps the object's header, with a
count no release can bring to zero, so the code that reads an item is the code that reads any object of the class.

**When it applies:** the whole program is read while compiling, and a list class is held this way when all of these
hold:

- its element is a class of the program, not a singleton, with no `dispose_foreign_resources()`, held by no back reference, whose
  attributes are all numbers, `Boolean`s, enums, [texts or other
  objects](#a-lists-objects-may-hold-texts-and-other-objects), or objects it holds inside it (see [an object only its holder
  holds lives inside it](#an-object-only-its-holder-holds-lives-inside-it)) when the list's objects can then sit in
  one array per attribute (below) or are [small enough](#an-item-with-a-part-lies-whole-only-while-it-is-small);
- every function of the list that the program can reach is its making, `append` (and what it calls to grow),
  `get_at`, or one whose body keeps the rules below: each item it reads
  (`var item = _read_value(index)`) is kept in a local that is only read for attributes, written for attributes or
  called on, it writes no attribute of the list, and it calls nothing on the list that has no body to read. So the
  library's `sum_`, `count_`, `any_`, `all_`, `map_` and `each_` templates, a chain fused into one loop
  (`items.map_owner().sum_age()`) and a template a program adds to `List` are held to one rule, the one a loop
  written in the program's own functions is held to (mortaro/spite#1143,
  `tests/templates/own_walks_keep_items_in_the_storage`);
- every `append` is given a local made with the class's constructor and read nowhere else
  (`var point = Point(x, y)` then `points.append(point)`), one that is only [read for attributes after
  it](#an-object-read-after-its-append), or an object a literal makes in place. A local made before a loop that appends
  it is one object put in several slots, so it keeps the list of pointers;
- every `list[index]` is tested (`if`, `crash`), read for an attribute or a call of the class, or kept in a local
  that is only read for attributes, written for attributes, called on or [handed to a function that only reads
  it](#an-item-handed-to-a-function-that-only-reads-it), and after which nothing in its block may
  grow or write the list (the rule of [a name holding an item](#a-name-holding-an-item-or-an-attribute-is-not-counted));
- no function of the element class lets `this` go anywhere but its own attributes and its own functions;
- the list is never turned into a shape, a union or a function value, and no function of the list or the class is
  taken as a value.

**What a program can observe:** only time and memory. A local made by a constructor and appended by the very next
statement, or [by a later one](#an-object-is-finished-in-the-slot-it-will-have), is made in the list's next slot (the list grows first, then the defaults and the constructor run on the
slot, then the count grows by one), when neither the constructor nor the defaults can write the list's items or
change which list the receiver is; any other object appended is made, copied into its slot and let go of, so
`--debug-memory` counts it. The list's storage is larger by the objects it now holds.

```gdscript piece
func sum_points(): Long {
    var total: Long = 0
    var position = 0
    while position < points.count {
        var point = points[position]
        total = total + point.across + point.down
        position = position + 1
    }
    return total
}
```

With every `Point` made as `var point = Point(index % 1000, index % 30)` and then appended, `points[position]` is an address in
the list's storage (`objects_of_one_class_sit_together`: 64 ms before, 39 ms after; `report_over_records`: 517 ms
before, 433 ms after).

The functions named above are the only ones the pass knows by name, each because of what no body can say: a list is
filled with attributes of its own when it is made, `append` takes a fresh item in, and `get_at` hands one out (it is
judged where it is called: `list[index]` is a place, a bare call hands the item on).

**Not built:** a template that reads its items with a bare `get_at(index)`, and the list's functions that move or hand out items (`find_by_`, `sort_by_`,
`remove_at`, ...).

It is decided by the high pass `high_optimization_passes/inline_items`, which records each stride in the layout.

### A list's objects may hold texts and other objects

```gdscript piece
var person = Person("Ada")
people.append(person)
```

`Person` has a `name`. The `Person` lies in the storage of `people`, and its slot holds a pointer to the text with a count of its own, as
the object on its own would. So 1,000 persons are 1,000 allocations for the texts and 2 for the list, where the persons made 1,000 more.

- **Put in.** An object made in the slot starts with its pointers empty, since the slot holds whatever lay there before. One that is copied
  into the slot gets one more count on each thing it holds, and the object it was copied from lets go of its own.
- **Grown.** The list copies its bytes and no count changes: the old place is never read again.
- **Let go.** The function that frees the list walks the slots and lets go of what each one holds.

What an item holds must [never lead back to itself](proofs.md#a-class-that-can-never-lead-back-to-itself), because the cycle collector
looks at objects, and an item in its list isn't one.

Checked by: tests/optimizing/items_holding_texts_or_objects_sit_in_their_list.

### A list held only by another list lies in its slot

```gdscript piece
var row = List<Integer>()
row.append(index)
rows.append(row)
```

A `List` is an object like any other, so the rows of a `List<List<Integer>>` lie in the storage of the outer list
under the same rules, each with a count on its buffer. 1,000 rows are 1,000 allocations for the buffers, where the rows made 1,000
more. A row that is kept elsewhere, returned or replaced (`rows[index] = other`) keeps the whole list on pointers.

- **A row of objects or of lists** lies in its slot too, when what it holds [can never lead back to itself](proofs.md#a-class-that-can-never-lead-back-to-itself).
  Its own items may lie in its buffer in turn: the rows of a `List<List<Spot>>` and of a `List<List<List<Integer>>>` all do. Freeing the outer
  list lets go of what each row's items hold, then of the row's buffer. A row copied into its slot leaves its items there: the
  list it came from is emptied first, so letting it go frees nothing the slot still holds.
- **A row asked for whether it is there and holds anything**, as `crash rows[3]` asks, is a name for its slot while that is asked.
- **A row of texts** stays on pointers as long as the program has a list of texts with [a hash index](#a-list-used-as-a-set-keeps-a-hash-index):
  the index is a `Dictionary<String, Integer>`, whose keys are a list of texts again, so the class can lead back to itself.

Checked by: tests/optimizing/a_list_held_only_by_a_list_lies_in_its_slot and tests/optimizing/rows_of_objects_or_lists_lie_in_their_slot.

### An object is finished in the slot it will have

The row above is made, filled and only then appended. It is made in the next slot at once, so nothing is copied and nothing
is made only to be let go of again. That is so when the statements between its making and its `append` can't
grow the outer list, write its items, change which list it is, read another item of it through a name taken before, or leave
the function, and when no call of the program runs beside another. Otherwise the object is made on its own and copied into its slot.

Checked by: tests/optimizing/a_list_held_only_by_a_list_lies_in_its_slot.

### An object read after its append

```gdscript piece
var enemy = Enemy(40)
enemies.append(enemy)
enemy.health = 5
```

The list holds a copy of the object, so the lines after the `append` have to reach that copy. They get a name of their
own: the pass writes `var enemy$kept = enemies._read_value(enemies._length - 1)` right after the `append`, and every
later read of `enemy` reads that name (`inline_items/appended_and_read.spite`). It is then a name holding an item like
any other, so it is an address in the list's storage, or a place in each of its arrays.

**When it applies:** the local is declared in the block that appends it, once, and is only read for attributes, written
for attributes or called on, before the `append` and after it. From the `append` to the last line that names the
object, nothing may grow or write a list of that class or change which list it is. When only growing is in the way, the object is
[read by its place](#an-object-read-after-its-list-grew-again). Otherwise the list holds pointers, as before.

Checked by: tests/optimizing/an_object_changed_after_its_append_sits_in_its_list.

### An object read after its list grew again

```gdscript piece
var first = Pair(index)
pairs.append(first)
var second = Pair(index)
pairs.append(second)
first.size = first.size + 1000
```

The second `append` may move the storage, so an address of `first` taken before it is worth nothing after it. The list only ever grows
at its end, though, so `first` keeps its place in the order. The pass writes `var first$place = pairs._length - 1` after the first `append`, and
each statement that reads `first` gets a name of its own right before it, `var first$read1 = pairs._read_value(first$place)`
(`inline_items/read_by_place.spite`).

**When it applies:** nothing between the `append` and the last line that names the object writes an item of such a list or changes
which list it is, and no single statement both reads the object and may grow the list. The condition of a loop and of an `else if` may not
read it, because no name can be given right before those.

Checked by: tests/optimizing/an_object_changed_after_its_append_sits_in_its_list.

**Checked by:** tests/optimizing/an_object_read_after_its_list_grew_again.

### A name that outlives the place of its list

```gdscript piece
var box = boxes[1]
boxes = List<Box>()
fill_something_else()
total = total + box.width
```

`box` is an address in the storage of the list, and a count on it keeps nothing alive. When the last holder of the list lets go
of it, the storage goes too, and `box` would read whatever lies there next. So the pass follows the way to the list (`this`, a local that is
never given another value, the attributes and the items in between). When something between the read and the end of the block may
change that way, the list gets a name of its own, `var box$list = boxes`, right before the read, and the item is read through it. That name
holds the list, which stays as long as `box` does.

A function called on an item (`boxes[1].told(this)`) has the same question, and no name to hold anything by. If the call may grow the list,
write one of its items or change the way to it, the list holds pointers, as before.

A list that may itself lie in the slot of another list can't be held this way, because an object in a slot has no count that keeps it.
Where an item read through such a list would need the hold (`var spot = rows[2][0]`, and then `rows` grows), the lists of such lists
hold pointers instead, and the row's own count keeps it.

Checked by: tests/optimizing/an_item_outlives_the_place_of_its_list and tests/optimizing/what_moved_into_a_list_outlives_it.

### A name read through an object that moved into its list

```gdscript piece
var spot = row[0]
rows.append(row)
rows = List<List<Spot>>()
total = total + spot.size
```

Before the `append`, `row` is an object of its own. After it, `row` lies in the storage of `rows`, or has left its items there, so `spot`
lives only as long as `rows` does, though no line between its making and its reading names `row`. So the way to a list follows a local into
every list the function appends it to (`inline_items/given_to_lists.spite`, and `lists_holding` in the lowering): a write of that list's items,
or anything that may change which list it is, counts as a change of the way to `row`. An attribute of an object that moved
(`holder.spots`) is followed the same way.

Objects may hold each other (`first.friends.append(second)` and `second.friends.append(first)`), two blocks may use the same names the other way
round, and one object may move into many lists. So a walk follows each name once. A name met again is answered with yes, which is
safe: the first meeting already put every class and attribute on its way among the watched ones, and a way that can't be followed ends the
whole walk with no, wherever it was met. What is watched is compared with the statements only after the walk. The work so grows with the
names and their appends, where thirty objects that each moved into two lists would have taken a billion steps.

Checked by: tests/optimizing/what_moved_into_a_list_outlives_it and tests/optimizing/objects_moved_in_a_circle_are_followed_once.

### A name for an item in its slot is never counted

`var door = doors[1]` names an address inside the list's storage when the items lie there, or `null` past the end. Its count says nothing, so
none is taken and none is given back. Giving one back would write into the storage, and a block lets go of its names in the order they
were declared: `doors` first, and then `door`, whose storage is gone by then.

Checked by: tests/optimizing/what_moved_into_a_list_outlives_it.

### An object made from an item is made before the list grows

```gdscript piece
first.settle()
var second = Pair(index, first.size)
pairs.append(second)
```

`second` would be [made in the next slot](#a-lists-objects-sit-inside-its-storage), so the list grows before `Pair(index, first.size)` is
worked out, and `first` lies where the list was. An object whose constructor is handed anything of a named item is therefore made on its own
and copied into its slot.

Checked by: tests/optimizing/an_item_outlives_the_place_of_its_list.

### An item read out of a list nobody else holds

```gdscript piece
var wide = filled()[index].wide
console.print(wide)
```

`filled()` makes a list that only the first statement holds. An item that is a pointer gets a count before the list is let go. An item that
lies in the list has nothing to count, so the list is let go when the statement is done, or the call the item is read for.

Checked by: tests/optimizing/an_item_outlives_the_place_of_its_list.

### An item handed to a function that only reads it

```gdscript piece
var person = people[index]
person.attributes.each(add)
```

An item may be handed to a function when [that function only reads what it is
handed](proofs.md#a-function-only-reads-what-it-is-handed), and when the call can't grow the list, write its items or
change the way to it. The function gets the address of the slot, and reads the object there as it reads any other. A walk over
an object's attributes [becomes such calls](#walks-over-classes-values-and-members-are-unrolled-while-compiling), one for each attribute, so a list
of 1,000 objects that reflection walks makes 2 allocations instead of 1,002. The items are whole then, never in one array per attribute.

Checked by: tests/optimizing/items_handed_to_a_reader_sit_in_their_list.

### An item in its list's storage is held once

```gdscript piece
func raise_prices(round: Integer) {
    var index = 0
    while index < orders.count {
        var order = orders[index]
        if order.customer % 40 == round {
            order.price = order.price + 1
        }
        index = index + 1
    }
}
```

The loop writes each item, so [its bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) ask first whether each
item is held exactly once (`_item_held_once$made`), and when one is not, whether another place of the list holds the same object
(`_same_object$made`); a chunk with such an item runs in order. An item that lies in its list's storage, whole or in one array per attribute,
has no other holder: the first answer is `true` without a load, and two such items are the same object only at the same place of the same list.
So neither question keeps a list out of its storage.
Before, a list of orders that one loop wrote in bands held a pointer to each order, and every other walk over it followed them.

Checked by: tests/optimizing/items_written_in_bands_sit_in_their_list, and for what the items say afterwards
tests/optimizing/band_neighbours_keep_their_own and tests/optimizing/items_of_a_band_hold_shared_owners.

## A list's objects sit in one array per attribute

A list whose objects [sit inside its storage](#a-lists-objects-sit-inside-its-storage) goes one step further when
nothing ever needs one of its items whole: its storage holds one array per attribute, the widest first, each as
long as the list's room, and no header at all. `points[position].down` is a load from the `down` array at
`position`, so a loop that reads one attribute reads only that array, four bytes an item for an `Integer` where the
whole object took twenty-four. `append` copies each attribute of the object into its array, and growing the list
moves each array to its place in the larger room.

**When it applies:** to such a list whose element's attributes are all numbers, whole or decimal, held in their own slots, whose
items are only read and written for attributes (never the receiver of a function of the class, `sum_fingerprint` with
a function member included), and never named by a read that may find nothing (`var door = painted[1]`, then `crash door`), since an array
has no item there to name. The list's `get_at` as a function is never called
then; if it were, it would stop the program saying the item cannot be handed out whole.

An object an item holds inside it is laid out the same way, one array per number it holds: an `Item` holding its
`Owner` inside it has a `price` array and an `owner.age` array, `items[index].owner.age` is a load from the second,
and a name given `item.owner` or `items[index].owner` stands for that item's place in those arrays. There is no whole
`Owner` to hand on then, so a list stays out of the arrays, and its items stay objects of their own, when a function is
called on such a part (`items[index].owner.grow(4)`) or the part is replaced by a new object (`item.owner = Owner(9)`).
Checked by tests/unused/a_part_of_an_item_is_read_from_its_column and tests/lists/a_part_a_list_needs_whole.
A list of drops with a `Float` position keeps one array of positions too: tests/optimizing/decimals_of_a_list_sit_in_one_array_each, and
tests/optimizing/decimals_in_one_array_keep_their_bits for infinities, `nan` and minus zero.

A `Double` or a `Float` takes its array like a whole number, eight or four bytes an item. A walk over a million `Particle`s, each a `Double`,
a `Float` and an `Integer`, that adds up the `Double`s took 0.85 to 0.90 ms while the objects lay whole in the storage, and takes 0.65 to 0.70 ms
(tests/optimizing/items_with_decimals_lie_in_one_array_per_attribute).

**What a program can observe:** only time and memory.

```gdscript piece
func sum_points(): Long {
    var total: Long = 0
    var position = 0
    while position < points.count {
        var point = points[position]
        if point.down >= round {
            total = total + point.across + point.down
        }
        position = position + 1
    }
    return total
}
```

`point` is the position, and `point.down` and `point.across` are reads of two arrays.

It is decided by the high pass `high_optimization_passes/inline_items`, which records each such list in the layout.

### An item with a part lies whole only while it is small

An item that holds another object inside it, and that doesn't fit one array per attribute (it has a text, or a function is given
the item whole), lies whole in its list's storage when it takes at most 80 bytes with its header. A larger one is an object of its own, and the
list holds a pointer to it.

The storage of a list moves each time it grows, and a large item makes that move cost more than the separate object did. The worst case is a list
whose length nobody knows before, filled once and read once. With 50,000 items in such a list:

| Bytes of an item | Apart | Whole in the storage | Instructions apart | Instructions whole |
| --- | --- | --- | --- | --- |
| 72 | 1.57 ms | 1.57 ms | 11.5 million | 9.3 million |
| 96 | 1.90 ms | 2.05 ms | 12.4 million | 11.3 million |
| 184 | 3.19 ms | 4.44 ms | 15.5 million | 18.5 million |

Reading a list of 184 bytes an item ten times doesn't make up for it either (5.79 ms and 6.75 ms). It is only faster when the length is known before
the list is filled (2.74 ms and 2.21 ms), and the limit doesn't look at that yet.
Checked by tests/optimizing/an_item_with_a_part_lies_whole_only_while_it_is_small.

## A list used as a set keeps a hash index

A `List` of texts or whole numbers that the program only appends to, searches and reads keeps a hash index beside
its items, so `contains` and `index_of` take the same time however long the list is. The list is the same list: its
items stay in their order, `list[index]`, `count()` and `each` read them as before, and the index only answers where
an item first sits.

**When it applies:** to every list the proof [a list used only as a set](proofs.md#a-list-used-only-as-a-set) finds.
Lists that can meet (through names, parameters, answers, attributes, and the items of other lists and dictionaries)
are one family, and a family is indexed when code that no other code runs beside searches it (`contains`,
`index_of`, or the loop below) and:

- nothing writes its lists but `append` and `truncate`: no `list[index] = `, `insert`, `prepend`, `remove_at`,
  `remove_last`, `remove_first`, `clear`, `reverse`, `swap`, template or function the proof does not know (comparing
  two lists with `==` only reads them, so a class's given `equals` comparing a list it holds keeps it a set);
- none of its lists goes where the compiler cannot follow it: to a foreign function, a function value or a call
  through a `type` some class fills with something other than a function the program builds, into a union or a
  shape, or as the receiver of a function taken as a value (a call through a `type` every filler answers with a
  function of its own is followed into each of them, like a plain call);
- its items are `String`s or whole numbers (a decimal's `NaN` is not equal to itself, so a list of decimals is never
  hashed);
- the build is not inspectable.

Reading in order does not stop it, since the items stay where they were, and an `append` with no `contains` before it
does not either: the index keeps the first place of an item appended twice. A copy, a filtered list or a deep copy is
a new list outside the family.

**A search that may run at once with other code only asks:** in a band of a banded loop, a call of overlapped work, a
frame loop's started call, what their starter does until the join, and everything those reach, a search is
`contains$asked` or `index_of$asked`. It asks the index when the list has one and reads the items as written when it
has none, and it writes nothing: neither the count of items read nor an index, so any number of threads search one
shared list at the same time. An `append` or a `truncate` keeps the index there too, since it writes the list
anyway: whatever keeps other threads off the list keeps them off its index. A search in a band of a loop over a
list's positions, on a list the band's pass made itself or on the list such a loop gathers into, still counts and
builds: no other thread reaches that list. A function called through a parameter is reached from such code only when
a call run at once hands it, so `list.each(f)` in a band does not bring in every function handed to `each`
elsewhere. A list only such code searches never has an index, so it stays as written, without the two slots.

**What runs instead:** the list holds two more slots: its index, empty at first, and how many items its searches have
read. Without an index, `append` appends and `contains` reads every item, as written, adding the list's count to
what its searches have read. Once a list of at least 16 items has been searched for 16 times as many items as it
holds, the search indexes the items the list holds, and from then on each `append` places its item in the index
(when it is not there yet) and `contains` and `index_of` ask the index. A `truncate` that shortens the list drops
its index and what its searches have read, and truncates (`truncate$set`): the next searches read the items as
written and index them again once they have paid for it, so a list put back to an earlier count (the compiler's own
queue of functions to build, when a build is taken back) keeps answering at once (D4271). Building the index costs about what 16
searches of the list did, so a list searched rarely (made and dropped after a few searches, as the common
subexpressions make theirs) never pays for one, and a list searched often pays once. A list that came from
elsewhere (a copy, a reader) starts with no index, like a new one.

A search with no index yet costs what the plain search costs, plus a few counts. `contains$set`, `index_of$set` and
the test of whether the index is paid for (`_index_paid_for$set`) carry the place of the list function they stand
for, so they are [inlined](#small-functions-are-inlined) like a function written in the program, and so is the
plain search inside them: where the search is written there is a test of the index, the count and the items read so
far, then the plain scan, with no call. Only building the index (`_index_built$set`) and asking it stay calls. The
items of a list literal are appended with the plain `append`, since a list just made has no index and only a search
builds one: a run of `append`s of texts or whole numbers right after the list is made, before anything else reads
it.

**What a program can observe:** only time and memory: the index is a `Dictionary` the list holds and lets go with
it, made once the searches have paid for it, and `--debug-memory` counts it.

```gdscript piece
func mark(slot: String) {
    var entry = "{current_key}|{slot}"
    if not written.contains(entry) {
        written.append(entry)
    }
}
```

`written` is only appended to, searched and passed to functions that search it, so each `contains` is a lookup
(the compiler's own `Facts`, `AttributeUses` and common subexpressions).

**Not built:** a list some other write reaches keeps searching item by item, and so does a list of objects or of
decimals. So does a list whose `append` or `count`, or whose `Dictionary<Item, Integer>`'s `contains`, `get_at` or
`set_at`, a pass already dropped as unreached; and when the program does not already call the writers among them
(`append` of the list and of `List<Integer>`, the dictionary's `set_at`), so they would be built for the index, a list whose program has a number of the list, of `List<Integer>`, of the
`Dictionary<Item, Integer>` or of `Buffer` that the range proof reads as its default because nothing wrote it: those
functions could write it after the proof.

It is proven by `proofs/set_lists` and made by the high pass `high_optimization_passes/indexed_lists`, which writes
`contains$set`, `index_of$set`, `contains$asked`, `index_of$asked`, `append$set`, `_index_paid_for$set` and
`_index_built$set` for each indexed list class; they are in the function map. `tests/loops/small_set_searched_in_a_loop` searches a 22-item set made from a literal
three million times, checks it answers as a list that is not a set does, and that the low representation asks the index.

### A search loop over such a list is one lookup

A loop that walks such a list from its first item and answers the place of the first item equal to a name is the
list's `index_of`:

```gdscript piece
func flowing_index(key: String): Integer {
    var index = 0
    while index < flowing_keys.count {
        var known = flowing_keys[index]
        if known == key {
            return index
        }
        index = index + 1
    }
    return -1
}
```

The loop is one lookup in the index, and `index` holds the count after it, as the loop leaves it. It applies when
the counter is set to 0 by the statement right before the loop, the loop's body is exactly the read, the test (either
way round, of the item and a name the loop does not change) answering the counter, and the step by one, and the list
is a name or an attribute of `this`.

**Checked by:** tests/optimizing/a_written_out_search_is_the_library_lookup.


### Only the lists used as a set hold the index

The index is two attributes: 16 bytes in each list and two stores when one is made. A program that uses one
`List<Integer>` as a set and makes a million others would pay for them a million times. So the lists of the set get a class of their
own, `List_of_Integer$set`, and every other `List<Integer>` stays as it is written: 32 bytes.

```gdscript piece
var seen: List<Integer> = []

func visited(places: List<Integer>): Boolean {
    return places.all(is_seen)
}

func is_seen(place: Integer): Boolean {
    return seen.contains(place)
}
```

`seen` is searched and holds the index. The lists handed to `visited` are only read, and hold none.

**When it applies:** in a release build, to a class of lists of which some are a set and some are not, when [the lists of each of
its sets can part](proofs.md#the-lists-of-a-set-part-from-the-other-lists-of-their-class) from the others. Otherwise every list of that
class holds the two attributes, as before.

**What it costs:** the functions a set is used with are written twice, once for each class. A class whose lists are all sets, or none, costs nothing.

**What a program can observe:** only memory and time. Both classes have the name `List<Integer>`, and the error of a `crash` shows that.

**Where:** `high_optimization_passes/indexed_lists/parted_classes.spite` makes the second class and gives it to every name, parameter,
answer and attribute the proof lists in `HighProgram.parted_lists`.

**Checked by**: tests/lists/a_list_beside_a_set_holds_no_index (mortaro/spite#434), and where it must not apply
tests/lists/a_set_that_meets_other_lists_keeps_their_class

## A list used as a queue keeps where it starts

A `List` the program only appends to, takes from the front, counts and peeks at keeps the place of its first item
in a slot of its own, so `remove_first` takes the same time however long the list is. A queue drained in a loop is
the plain form, and it costs what walking the list by an index would:

```gdscript piece
func drained(): Integer {
    var waiting = List<Job>()
    var first = Job(1)
    waiting.append(first)
    var total = 0
    while not waiting.is_empty() {
        var next = waiting.remove_first()
        crash next
        total = total + next.size
        if next.size < 1000 {
            var bigger = Job(next.size * 2)
            waiting.append(bigger)
        }
    }
    return total
}
```

**When it applies:** to every list the proof [a list used only as a queue](proofs.md#a-list-used-only-as-a-queue)
finds: its lists are called only through `append`, `count`, `is_empty`, `remove_first`, `first`, `get_at` and
`clear`, they go nowhere the compiler cannot follow, no list or dictionary holds them as items, and no code run at
once takes from them (a band of a loop over a list's positions whose pass reaches the list only through its own
element, or made it, takes only from its own: the run's walk proves each element's list held once before the bands
start, mortaro/spite#1192); and when the list's `_move_values` and `_shrink_to` are already built (they are, since the
plain `remove_first` calls them through `remove_at`). The build is not inspectable.

**What runs instead:** the list holds one more slot, where its first item sits, 0 at first. The items before it
are already let go (their slots hold nothing, so freeing the list, which lets go of every slot, lets go of each
item once). `remove_first$queue` reads the item at the start, lets go of its slot and moves the start on by one,
with no item moved; once the start reaches the end, the list is emptied in place and starts again from its first
slot, and once at least 32 items and at least half of the slots are behind the start, the items still held are
moved to the front, once, so a queue that never empties holds at most twice its items. `count$queue`,
`is_empty$queue`, `first$queue` and `get_at$queue` count and read from the start, and `clear$queue` empties the
list and sets the start back to 0. `append` is the plain one: it writes after the last item, as before. Each
function carries the place of the list function it stands for, so it is
[inlined](#small-functions-are-inlined) where a written one would be.

**What a program can observe:** only time and memory. The list tells no change to an observer: nothing subscribes
to a queue, since `subscribe` is a call the proof does not know.

**Not yet:** the compiler's own waiting functions are not found a queue in the compiler's build, most likely because the
builder is reached from code run at once, and because it cuts the list back; a small class of the builder counts what
was taken instead ([the waiting functions are built in the order they were asked for](architecture.md#the-waiting-functions-are-built-in-the-order-they-were-asked-for)), until the proof keeps it (mortaro/spite#828).

**Not built:** a list some other call reaches (`each`, `contains`, `list[index] = `, `insert`, `remove_last`, a
copy, a `join`, a walk) keeps moving its items on each `remove_first`.

It is proven by `proofs/set_lists` and made by the high pass `high_optimization_passes/queued_lists`, which writes
`count$queue`, `is_empty$queue`, `first$queue`, `get_at$queue`, `remove_first$queue` and `clear$queue` for each
queued list class; they are in the function map. `tests/lists/a_list_used_as_a_queue_takes_from_its_front` drains a
queue of a million numbers, which took the plain list 85 seconds, checks that it takes from its front through
`remove_first$queue`, and checks that a list read by `each` or held in another list
answers as before.

## A development build's list keeps where its front is

A development build makes no proof over the whole program, so it finds no
[list used as a queue](#a-list-used-as-a-queue-keeps-where-it-starts). There every list keeps where its front is:
`remove_first` lets go of the first item and moves the start of the room on by one item, and no item moves.

**How:** a list reads its room's address at every access, so moving that address costs the other reads and writes
nothing. `remove_at` asks `List._takes_off_the_front` first, which answers yes for the first of two or more items:
it moves the address (`Buffer._move_the_start`, which the lowering writes), notes the bytes left behind in
`Buffer._skipped_bytes` and counts one item less in the list and in its room. A list with no room left asks
`List._has_room_again` before it grows: it puts the address back at the start, moves the items there and goes on
without growing when they and the new one fill at most half of the room, so a queue moves each item at most once for
every item it took. Freeing the room gives back the address it started at.

`remove_at` asks in the library's own text: `if not _takes_off_the_front(index)` stands before the move. A build
whose lists keep no front, a release build, answers that call `false` while it builds it, as it answers a build
setting (`FrontForms.answered_by_the_plan`, asking `Environment.optimizes_the_program`, not a flag), and so builds only the move: no proof sees
the call, and the code is the same as without the question. A class of the program with a function of that name is
not answered. The builder writes the second question, before the room grows
(`high_intermediary_representation/building/front_forms.spite`), only where the class is built anyway, so no
walk over the program is added and a reload asks for nothing new.

Moving the address is a write of that one `Buffer`, so a pass that fills a list only it holds still runs in a band
(`Owned.Writes.supplied`): `tests/optimizing/a_development_build_fills_lists_of_its_own_in_bands`.

**What it costs:** one slot more in each `Buffer` of a development build. A release build asks neither question, and
its `Buffer` has no such slot: it keeps the proven queue above, and any other list moves its items.

**What a program can observe:** only time and memory. `tests/other_languages/a_list_keeps_its_front_in_every_build` drains a list of a
hundred thousand items in both builds, and inserts, grows, copies, walks and clears lists taken from before.

## A list used as a priority queue is kept as a heap

A `List` the program appends to and takes its smallest item from, by a plain scan for the smallest key, is
kept as a binary heap: the take reads the item at the root and moves at most a branch of the heap, instead of
walking every item and then moving every item behind it. The open list of a pathfinding search is the plain form:

```gdscript piece
func cheapest(open: List<Step>): Step {
    var chosen = 0
    var index = 1
    while index < open.count {
        var step = open[index]
        var best = open[chosen]
        crash best
        if step.estimate < best.estimate {
            chosen = index
        }
        index = index + 1
    }
    var taken = open[chosen]
    crash taken
    open.remove_at(chosen)
    return taken
}
```

**When it applies:** to every list the proof [a list used only as a priority queue](proofs.md#a-list-used-only-as-a-priority-queue)
finds: the take is that loop, written with `<` or `>` (the first of equal keys wins) or with `<=` or `>=` (the last
of equal keys wins), with the key read from both items, or kept in a name beside `chosen` (`smallest = step.estimate`
when `chosen = index`, starting from the key of `open[0]`), or with ties broken by a whole-number attribute
(`step.estimate < held.estimate or step.estimate == held.estimate and step.node < held.node`); the key is a whole-number or decimal (`Float`,
`Double`) attribute of the item, or a function of the item that only answers such attributes (a decimal one may
add, subtract, multiply and divide them and decimal literals), and only the constructor of the item's class writes
those attributes; and the lists are otherwise only appended to, counted, tested for emptiness and cleared; and
when the list class has its `_read_value`, `_write_value`, `_reserve`, `_shrink_to`, `remove_at` and `clear`, and
`Buffer` its long reads and writes. The build is not inspectable.

**What runs instead:** the list holds two more slots: a `Buffer` of one `Long` per item, the order in which each
item was appended, and the next order to give. `append$smallest_by_<key>` writes the item after the last one,
gives it the next order and moves it up while it comes before its parent; an item comes before another when its
key is less, or when the keys are equal and its tie-breaking attribute is less, or when those are equal too and it
was appended earlier (later, for `<=`), which is the item the scan
would have chosen. For a whole-number key the loop of the take becomes `chosen = 0`, so `list[chosen]` reads the
root. `remove_at$smallest_by_<key>` moves the last item into the taken place and moves it up or down while it is
out of order; on an empty list it calls the plain `remove_at`, which stops the program as written.
`clear$smallest_by_<key>` empties both and starts the orders again from 0. The helpers `_before$smallest_by_<key>`
and `_swap$smallest` compare and swap two items with their orders. `_swap$smallest` moves the two items as words
of the list's storage, so a list of objects swaps without counting either item. A key read through a function is
computed by the same expression, written into `_before`. Each of these functions is placed where the plain function
it stands for is written (`append`, `clear`, otherwise `remove_at`), so the low inlining treats it as written code
and inlines the helpers into the loops that move an item.

A decimal key can be `nan`, which compares false with everything: the scan never moves `chosen` to a `nan` item
nor away from one, so it answers the first item when that one is `nan`, and otherwise the first smallest of the
items that are not `nan`. The heap keeps that answer exactly. `_before` puts every `nan` key after every number
(and two `nan` keys by order), the list also counts its `nan` keys (`_unordered$smallest`, kept by `append` and
`remove_at`), and the loop of the take becomes `chosen = list._take_place$smallest_by_<key>()`: with no `nan` key
it answers 0, the root; with one, it finds the item appended first and answers its place when its key is `nan`,
and 0 otherwise. While a `nan` key is in the list a take walks the orders once, as the plain scan would have walked
the items; with none, it is a heap.

**What a program can observe:** only time and memory. Each take answers the item the scan would have answered,
ties and `nan` included, and nothing else reads the items by position. The list tells no change to an observer:
nothing subscribes to it, since `subscribe` is a call the proof does not know.

**Not built:** a key computed with whole-number arithmetic, which can stop the program on an overflow at another
time than the scan would have, and any other comparison of two conditions; such a take walks the list as written.

It is proven by `proofs/set_lists` and made by the high pass `high_optimization_passes/smallest_lists`, which
writes `append$smallest_by_<key>`, `remove_at$smallest_by_<key>`, `clear$smallest_by_<key>`,
`_before$smallest_by_<key>`, `_take_place$smallest_by_<key>` (decimal keys) and `_swap$smallest` for each list
class kept as a heap; they are in the function map. `<key>` is the attribute's name, `through_<function>` for a key
read through a function, followed by `_then_<attribute>` when ties are broken by one, and ends in `_latest` for
`<=`.
`tests/lists/a_list_used_as_a_priority_queue_takes_its_smallest_quickly` searches a 600 by 600 grid around a wall with
such an open list and checks the path, the order of every take, and that the search takes through the heap where
the same search with a plain scan does not; measured there, the search takes 61 to 71 ms, where the plain scan
took 648 to 741 ms. `tests/numbers/a_list_used_as_a_priority_queue_with_decimal_keys_takes_as_its_scan_does` does the same
with a `Float` estimate (about 80 ms against 370 ms), and checks a run of 30000 appends and takes with `nan`,
`-0.0`, `0.0` and both infinities against the plain scan, take for take.
`tests/programs/a_priority_queue_taken_another_way_is_kept_as_a_heap` checks `<=`, a key kept in a name, a key read through
a method and through a function, and ties broken by a smaller id the same way. A navigation search over a 400 by 400
grid written with such a list (ties by the smaller node) takes 11 ms where its plain scan took 70 to 72 ms, as long
as a hand-written heap (11 to 12 ms); written with a dictionary from node to cost it takes 13 ms where the plain
scan took 209 to 212 ms.

## A dictionary used as a priority queue is kept as a heap

A `Dictionary` from a key to a number, whose smallest entry the program takes by a plain scan of its keys, is kept
as a binary heap in the same way. An open set of a pathfinding search that improves a node's cost by writing it
again is the plain form:

```gdscript piece
func cheapest(): Integer {
    var nodes = open.keys()
    var best = nodes[0]
    crash best
    var best_cost = open[best]
    crash best_cost
    var index = 1
    while index < nodes.count {
        var node = nodes[index]
        var cost = open[node]
        crash cost
        if cost < best_cost {
            best = node
            best_cost = cost
        }
        index = index + 1
    }
    open.remove_at(best)
    return best
}
```

**When it applies:** to every dictionary the proof
[a dictionary used only as a priority queue](proofs.md#a-dictionary-used-only-as-a-priority-queue) finds: the take
is that loop over `keys()`, with `<`, `>`, `<=` or `>=`, the held value kept in a name or read again from the
dictionary at `best`, or with ties broken by the smaller key (`cost < best_cost or cost == best_cost and node <
best`, for a whole-number key); the values are whole numbers or decimals; and the dictionary is otherwise only
read, written, asked whether it holds a key, counted, tested for emptiness, removed from by key and cleared.

**What runs instead:** the dictionary's own `_keys` and `_values` lists are kept in heap order, its slots, which
answer the place of a key, follow every move, and a `Buffer` (`_slot_of$smallest`) keeps the slot of each place,
so moving an entry renumbers its slot without hashing its key again. `set_at$smallest_by_<order>` hashes the key
once and walks its slots once: it either finds the key, and writes the new value in its place
(`_replaced$smallest_by_<order>`) and moves it up or down, or stops at the free slot the new entry takes; writing
a better cost again is the heap's decrease of a key. `remove_at$smallest_by_<order>` and `get_at$smallest_by_<order>`
first ask whether the key is the root's, the one the take just answered, and then use the root's place (and its
slot from `_slot_of$smallest`) instead of hashing the key; any other key is found as before. `remove_at$smallest_by_<order>`
closes the entry's slot and moves the last entry into its place. An entry moves up or down through a hole: the
moving entry is held in names, each entry it passes is written once into the hole, and the held entry is written
once where it stops. Two entries are compared by their values first; their keys and orders are read only when the
values are equal or a value is `nan`. The orders and slots past the last entry are left where they are and written
over by the next entry, so neither a take nor a write resizes them. The entry's order is the one it was first
written in, which a write of a held key does not change, as in `keys()`. `keys()` in the take becomes a read of
`_keys` (no copy), and the loop becomes `best = open._take_key$smallest_by_<order>()`, the key at the root, or the
key of the entry written first when its value is `nan`, as for a list. `<order>` is `value`, `value_latest` or
`value_then_key`.

**What a program can observe:** only time and memory: each take answers the key the scan would have answered,
ties and `nan` included. The dictionary tells no change to an observer, since nothing subscribes to it.

It is proven by `proofs/set_lists` (`Smallest.EntryTake`) and made by the same high pass.
`tests/dictionaries/a_dictionary_used_as_a_priority_queue_takes_its_smallest_quickly` checks it against the plain scan, and
`tests/strings/a_dictionary_with_text_keys_used_as_a_priority_queue_takes_as_its_scan_does` does the same with `String`
keys, whose moves count each key.

## A local list of known size lives in the frame

A list literal kept in a local (`var weights = [4, 3, 2, 1]`) that the function only counts and reads by index is
never made: its items are written into room in the function's frame (`FrameRoom`), its `count` is the number of
items written, and `list[index]` tests the index against that number and loads the item from the room. No list, no
buffer and no count is allocated, so nothing is freed either.

**When it applies:** to a literal, or a `List<T>()` filled by `append` on the lines right after it, of at most 4096
bytes, kept in a local that is never assigned again, and whose every use in the function is `count` or `list[index]`
(read, tested with `crash`, `fallback` or `if`). Its items are numbers (any `Integer`, `Long`, `Byte`, `Float`,
`Double`...), texts or objects, never nullable, and of the texts and objects at most 32 are anything but a written
text, since each one is let go on its own wherever the function ends. The proof is `proofs/lists_in_the_frame`
([local and variadic lists in the frame](proofs.md#local-and-variadic-lists-in-the-frame)), which records the count
on the list's declaration for the lowering.

**Texts and objects.** The function holds each item itself, as if every one had a name of its own declared where the
list is: the item is counted when it is written into the room and let go where the list would have been, in the order of
the list, at the end of the block, at a `return` and at the end of each pass of a loop. An item that is read and kept
(answered, stored, held by another name) is counted by whoever keeps it, so it outlives the frame.

**A list handed on, or read by other functions of `List`,** is written into the frame whole: the list, its `Buffer`
and its items in one room, laid out like [a list in the program's
data](#a-list-of-constants-nothing-changes-is-made-once), with counts that never reach zero.
Its address is handed on like any list's. This is done late, after the passes that rewrite functions, and only where every
function that is given the list only reads it: `each`, `any`, `first`, a call of the program's own that isn't built in
place, one that calls itself. A list of numbers that fits in the room of a `Buffer` (47 bytes) is written whole only when
the function it is handed to stays a call: it calls itself (also when the list is made inside that very
function: `tests/optimizing/a_short_list_for_a_function_that_calls_itself_lives_in_the_frame`), or it has a loop and isn't called in one, or its loop calls a
function it was given, which is known too late for the list to become registers. Otherwise the call is
[built in place](#small-functions-are-inlined), where the list becomes registers, which is better still.

**When it does not apply:** a list that is appended to later, written to, answered, kept in an attribute or by a function
it is handed to, or held by a function that waits is made as before, and so is a list whose name the function declares more
than once (in two blocks, say), and one of objects that sit [inside its
storage](#a-lists-objects-sit-inside-its-storage) or [in one array per
attribute](#a-lists-objects-sit-in-one-array-per-attribute). Handed on, a list whose items can lead back to themselves is
made too, since the cycle collector could remember its address, and so is one searched through [a hash
index](#a-list-used-as-a-set-keeps-a-hash-index) (`contains`, `index_of`), which is written into the list. A development build and one that swaps code place
only lists of numbers that are counted and read by index.

**For the passes after lowering** the list is still one the function made (`FrameRoom.holds_a_list`), so nothing they did for
a list on the heap is lost. A small function that is copied only where it is given an object made there is copied for it too.
The evaluation while compiling (`Machine`, `Flow`) takes the room for a new object that holds zeros, which is what the room is
when the function reaches it, and lets go of it where the function that has it in its frame ends: a call given a constant
list is still worked out, and a loop over one still unrolled (`tests/optimizing/a_condition_of_two_parts_tests_each_once`), and writing the
list makes nothing else unknown. The other rooms a function takes stay unknown to it.

**What a program can observe:** fewer allocations under `--debug-memory`. An index outside the list still stops
the program with the same report.

```gdscript piece
func largest_remainder(round: Integer): Integer {
    var remainders = [round % 10, round % 7, round % 13, round % 3]
    var weights = [4, 3, 2, 1]
    var biggest = 0
    var index = 0
    while index < remainders.count {
        crash weights[index]
        var weighted = remainders[index] * weights[index]
        if weighted > biggest {
            biggest = weighted
        }
        index = index + 1
    }
    return biggest
}
```

Both lists live in the frame: four stores each, a count of 4 and loads at fixed offsets
(`a_local_list_of_known_size_lives_in_the_frame`: 695 ms before, 98 ms after).

```gdscript piece
func sum_from(numbers: List<Integer>, at: Integer): Integer {
    fallback at < numbers.count
    return numbers[at] + sum_from(numbers, at + 1)
}
```

`sum_from([4, 3, 2, 1], 0)` allocates nothing: the list is written into the caller's frame, and `sum_from` only reads it
(`tests/memory/a_list_handed_to_a_reader_lives_in_the_frame`).

## A list made only to be walked is never made

A list literal of at most 8 items (`[face]`), held by at most one more name and handed straight to a call, is never
made when the callee only walks it: every statement of the callee's body is `items.each(walker)`, with `walker` a
function of the callee's own class taking one item. The call becomes a call of the callee's copy for that many items
(`add_all$walked1_0`), which takes
each item as a parameter and calls each walker with each item, in order. No list, no buffer and no appends are made,
and the callee, `each` and `append` go when nothing else calls them
([proofs.md](proofs.md#a-list-its-callee-only-walks-is-never-made)).

```gdscript piece
func show(face: Face) {
    var shown = [face]
    skeleton.add_all(shown)
}
```

`add_all` is `items.each(add)`: the call is `add_all$walked1_0(skeleton, face)`, whose body is `add(face)`, the code
the hand-written `skeleton.add(face)` made.

**When it applies:** to a list made in the function with `List()` or a literal, filled by `append`s of plain values
(names, `this`, attributes of them, literals, and their conversions) right where it is made, read by nothing else in
the function, and passed as an argument of a call statement whose receiver and other arguments are plain too, to a
function of a class that is not a singleton, answering nothing, whose body is only walks of that parameter. A callee
that also counts, indexes, keeps or hands on the list, a walker that is a function value it was given, or more items
keep the list. A build that can be inspected or reloaded (every development build) keeps every call
as written.

**What a program can observe:** fewer allocations under `--debug-memory`, and the copy, named
`<function>$walked<items>_<position>`, in the executable's function map. A crash report names the callee, as before
(`tests/memory/walked_lists`).

## Maths left on constants after lowering is worked out too

An arithmetic instruction or a comparison whose two operands are constants (a register written once, by a
constant) becomes a constant; a branch on a constant becomes a jump; a block nothing reaches is emptied.

It applies to `+`, `-` (operands below 2^62), `*` (below 2^31), `/` and `%` (by a divisor that is neither 0 nor
-1), and the bit operations, signed and unsigned, when the exact answer fits the instruction's width. When it does
not fit, the instruction is kept, so the program still halts at run time with the same report.

A retain or a release of a register known to hold nothing (the 0 an attribute of a fresh object reads) is removed.

An answer counts as a constant from the next instruction on, so a chain of 20,000 additions is folded in one round over
the function. It took one round per addition before, and time that grew with the square of the chain (#1354).

## Walks over classes, values and members are unrolled while compiling

A walk whose list is known while compiling is no loop in the program: the compiler writes one call per element.
`Folder.nested_classes.each(walker)`, with `walker` taking a `Spite.Class`, makes one copy of `walker` for each class
nested in the folder's class, in which the parameter is that class (`Runner<system>()`, `system.has_function(...)`,
`system.name` are all constants); `Enum.values.each(walker)` calls `walker` once per value, with the value as a
constant; and a template called by its own name (`fill_attribute(row)`, `run_phase_each()`) is one call of the template's copy
for each member it ranges over. `$type.values`, where the generic is bound to an enum, is a constant list of its
values. Nothing of a walk is left at run time: no reflection object is made, no list of classes or values is
kept, and a walker nobody walks is not compiled.

```gdscript piece
func Schedule() {
    System.nested_classes.each(add_system)
}

func add_system(system: Class) {
    var runner = Runner<system>()
    runners.append(runner)
}
```

It applies when the folder's class or the enum is named directly (or `$type` bound to an enum) and the walker is a
function of the same class taking one parameter. A list of classes or values reached at run time
(`thing.class.outer_class.nested_classes`) is walked as an ordinary list of reflection objects. What a moron can observe:
the order of the calls is the order of the folder's files and of the enum's values, the same as the walk at run
time would take.

### A walk over a known function or argument list

`each` over `C.functions` (written directly, or through a local made from `C.functions` or
`C.functions.filter(test)` that nothing assigns again), or over the `arguments` of a function that is itself known
this way, is unrolled when its walker needs the item known: it passes the item to a function whose answer is typed
by it (`made(argument): argument.class`), or walks the item's arguments with such a walker. The compiler writes one
copy of the walker for each function of `C`, in the order `C.functions` lists them, or for each argument, and calls
it with the item the list holds at run time when that item has the name the copy was made for; the item's name is
compared once per item, and a list that holds an item the compiler did not list stops the program naming the walk.
Inside a copy, a call that hands the item to a function typed by it is compiled once for that argument, as a walk
over attributes is.

```gdscript piece
func ReflectionWalks() {
    var walked = Runner.functions.filter(walks_each)
    walked.each(run)
}

func run(function: Function) {
    function.declaration.arguments.each(describe_taken)
}

func describe_taken(argument: Argument) {
    var fresh = made(argument)
}

func made(argument: Argument): argument.class {
    return argument.class()
}
```

What a moron can observe: the filter's test still runs at run time, once per function, and the reflection objects
are made as they would be; a walker that needs nothing known walks the list as an ordinary loop.

**Checked by:** tests/templates/reflection_walks, tests/functions/argument_handed_on_per_argument.

## Calls on constants are run while compiling

A call whose arguments are all known while compiling, and whose function touches nothing but its own memory, is run
by the compiler, and the call is replaced by its answer: a number becomes a constant, and an object (a `String`,
a list, any graph of objects the call made) becomes the instructions that allocate it and write its bytes, so the
program gets exactly the object the call would have made, without running the call. A maths function on known
operands (`0.5.cosine()`) is such a call, Spite code like any other, and so is every
instruction left with known operands: a decimal operation, a conversion, a read of a text's bytes or of an object
made in the same block.

```gdscript piece
func label(count: Integer): String {
    var plural = "cactus".plural
    return "{count} {plural}"
}

func turn(point: Point) {
    var turned_across = point.across * 0.5.cosine() - point.down * 0.5.sine()
    point.across = turned_across
}
```

`"cactus".plural` is the text `cacti` made in three allocations, with none of the inflection tables built or
searched; `0.5.cosine()` and `0.5.sine()` are the constants whose bits are `0x3f60a940` and `0x3ef57744`.
Measured on a loop that reads `"cactus".plural` a million times: 1.74 s while the inflection ran every time, 8 ms with it
answered while compiling (`tests/optimizing/a_call_that_lets_objects_go_is_worked_out_while_compiling`).

How it works (`low_optimization_passes/compile_time_evaluation`): the pass runs twice, once before inlining (so a
call like `"cactus".plural` is answered while it is still one call, before its body is spread into the
caller) and once after it (for the calls inlining leaves with known arguments); before the first run each function's
constants are folded and its jumps threaded. Each block is followed from its start with a model of memory in which
only the objects the block itself allocates exist, and the model carries on into the next block when that block is
entered only from this one: through a jump, or through a branch whose condition the model knows, which is then
written as a jump (so a text literal, whose room is chosen by a branch on its length, is known whole). A register is known when it holds a
constant (a register written once, by a constant, anywhere in the function), the address of a text or other constant
data (written once too, and read again in each block that needs it; a register written once as a copy of it holds the
same text) or what a known instruction computed;
an object stays known as long as everything that touches it is known. A call whose arguments are all known runs in
the compiler's interpreter of the low representation (`machine.spite`), instruction by instruction, with the
machine's own semantics: the same wrapping and the same checks for whole numbers, the same IEEE operations for
decimals, the C library's own functions for the maths, every allocation zeroed as `HeapAlloc` zeroes it, and a
copy of bytes from a constant text or from another known object (pointers it copies stay pointers when they sit
on whole words). An object
let go inside the call is freed there too: its class number is read from
[the allocator's tag](#the-allocators-tag-carries-the-class-number), which for an object the call made is the class it was
allocated with. Then:

- when the call changed none of the objects that existed before it, its answer replaces it, and the objects it
  made are written out as allocations and stores (a pointer to another of them becomes its register, a pointer to
  a text the address of that text);
- when it changed objects the block made, and nothing else, the call stays, and the block goes on knowing what the
  call left in them, so `"cactus"` built by its `_append_code` calls is known when `plural` is asked of it.

A third evaluation, after these two, follows each function over all its paths and through its loops (see [what a
function knows is followed through all its paths](#what-a-function-knows-is-followed-through-all-its-paths)), so a
call whose arguments become known only across blocks is run there.

When it does not apply: the call, or anything it calls, reads or writes a singleton or any memory the block did
not make, calls the system or another library (anything but the maths functions), takes a frame's address, starts
or joins a thread, waits, would halt (an arithmetic check, a `crash`, a division by zero, a call of a crash's
cold report), answers not-a-number,
runs past two million instructions (twenty million for each of the two runs), or leaves an object it made held by
nothing; and an object the block made stops being known as soon as it is passed to something that is not run, so
nothing an unknown function could have written is ever read. The call is then left as it was. A call that failed
once on the same numbers is not tried again. A function is not ruled out ahead of time for what only its paths
that halt or let go of an object could do (a cold crash report, `_release` and the free functions, which may close
a handle): those are refused when a run reaches them, not because the function could reach them.

What a moron can observe: the time, and fewer allocations under `--debug-memory` (a folded call's own work
allocates nothing; the objects of its answer are still allocated where it was). A program whose maths is folded
gets the maths library of the machine that compiles it, which is the one it runs on when both are the same
Windows; `sqrt`, `floor`, `ceil`, `trunc`, `round` are exact everywhere, so only the transcendental functions can
differ, by their last bit, between two versions of the C library.

### A call reads a constant table while compiling

[A list or dictionary of constants nothing changes](#a-list-of-constants-nothing-changes-is-made-once) stands once in
the program's data, with its index finished. A call that reads one is still run while compiling: inside the call the
model holds the table as one known object, with its texts, made the first time the call comes by it. `"cactus".plural`
looks up its irregular words this way, and neither the inflection nor its tables stay in a program that asks for nothing
else.

Retaining and releasing change only the counts in the table (`table_counts` says where they stand), so an answer that
holds the table points at the one in the data. The table met inside a call and its address met outside are one pointer,
so a test of whether a list is [the shared empty one](#an-empty-list-default-is-shared-until-it-is-changed) holds as it
will in the run (`tests/lists/a_constant_list_attribute_is_one_list_in_the_data`). A table met outside a call is its address and nothing more, and the
[walk through a function's paths](#what-the-evaluation-while-compiling-stops-at) doesn't read tables: each block would
carry their words along.

**Checked by:** tests/optimizing/a_call_that_lets_objects_go_is_worked_out_while_compiling.

## What a function knows is followed through all its paths

After inlining, every function is evaluated once more, over all its paths at once: the compiler walks its blocks
until what it knows at the start of each block stops changing, and what it knows is the value of every register
it can tell and the contents of every object it can tell. A register is known as a number, as a pointer to a
known object at a known offset, as "a pointer into that object, at an offset only the run knows", or not at all.
An object is known from the moment it is allocated with a known size, or made by a call the compiler runs (see
[calls on constants are run while compiling](#calls-on-constants-are-run-while-compiling)), and each of its words
is known as a value, as "a number only the run knows", as "a pointer into that object", or not at all. Where two
paths meet, what both know alike is kept and the rest is forgotten word by word; a loop is followed until its
start knows nothing new. So a list filled before a loop is still known inside it, as long as nothing in the loop
can write it, and every instruction left with known operands becomes its answer: a read from a known object is
the number it holds, a test on known values is a jump, and a call on known values is run as before.

```gdscript piece
var steps = List<Step>()

func Checkout() {
    steps.append('discount')
    steps.append('tax')
    steps.append('discount')
}

func price(amount: Integer): Integer {
    var total = amount
    var index = 0
    while index < steps.count {
        if steps[index] == 'discount' {
            total = total - total / 10
        }
        if steps[index] == 'tax' {
            total = total + total / 5
        }
        index = index + 1
    }
    return total
}
```

A loop that makes a `Checkout()` and calls `price` ten million times reads, after inlining, the count of a list it
made itself and three of its items: all known, so with the loop unrolled (next section) `price` is the three
steps written out, `total - total / 10`, `total + total / 5`, `total - total / 10`, each a multiplication by a
constant ([dividing by a constant is a multiplication](#dividing-by-a-constant-is-a-multiplication)).
Measured on `a_table_filled_once_is_read_as_constants`: 90 ms before, 27 ms after; on
`an_argument_its_caller_holds_is_passed_without_counting`, whose header list is made in the thread's function and
whose rows list is written in its loop, 25 ms before, 8 ms after.

What can change a known object is followed exactly: a store at a known place writes that word (a value only the
run knows makes it "a number only the run knows", or "a pointer into" its object); a store through a pointer
into an object at an unknown offset forgets every word of that object, keeping "a pointer into it" for the words
that pointed into it; a count taken or let go changes only the count. Anything that could reach a known object
without the compiler seeing which, so that its words could be written behind its back, makes the function forget
every object it knows from there on: a known object passed to a thread or an atomic operation, its pointer stored
into memory that is not a known object, a store or a count through a pointer that may point at a known object, and
bytes copied out of a known object that hold pointers. A known object passed to a call that is not run is the one
exception, below. A path that halts forgets nothing for the others.

### An unknown call forgets only what its arguments reach

A call the evaluation does not run can write the known objects it is handed and every object their words point
to, and keep them, so those are forgotten from there on, for good. Nothing else can reach a known object: one that
was ever stored where the compiler cannot see, or handed to a thread, made the function forget everything then. So
the other known objects keep what is known of them across the call. An argument that may point at a known object
without saying which, or a known object one of whose words may point at one without saying which, still forgets
every object. A pick with no branch may point wherever either side does. A foreign call is handed its `Buffer` through one
(the bytes, or an empty room when there are none), and C may write what it is handed, so what was known of those bytes is
forgotten there. This is what lets the copy of a walk that fills a list keep its closure known: `list.map(shown)`
appends each answer to the list it makes, a call the evaluation does not run, and before, that append forgot the
closure too, so the call through it stayed a call through a pointer and no copy was kept
([a call given a known closure gets its own copy of the callee](#a-call-given-a-known-closure-gets-its-own-copy-of-the-callee),
mortaro/spite#813).

**Checked by:** tests/optimizing/a_walk_of_a_range_makes_no_function_value.

### A made function value never changes

The object behind a function value gets its function's address and its receiver when it is made, and nothing writes
either again. So the evaluation keeps both even once it forgot everything else about the object: a walk that hands each
item, a pointer it doesn't know, to the given function still calls that function directly in the next round. Where two
paths meet with different function values in the same place, neither is kept.

Retaining an object the evaluation doesn't know changes one count and nothing else. That count can stand anywhere: the
object may be a part inside a known one, as a `Buffer` is inside its `String`. So every number a known object holds is
forgotten there, and what points at an object or a function is kept.
Where two paths meet and one of them forgot an object, everything that object may point at on the other path is forgotten
too, and every object when one of its words may point anywhere.

When it does not apply: a function that waits; one of more than 20 000 instructions, or whose registers times
blocks pass 600 000; and a function whose walk passes 20 000 instructions plus 40 for each of its own is left as
it was. A call is run on at most 100 000 instructions, with 300 000 for each function and 20 000 000 for the
program; past them it is left as written. Nothing is guessed: what is not known is left as the program wrote it.

How it works (`low_optimization_passes/compile_time_evaluation/known/`): `flow.spite` walks the blocks in reverse
postorder, sweeping until nothing changes; a register written once in the function keeps one value for the whole
function (its reads are walked again when it changes), and only registers written more than once, and those an
allocation or a call writes, are kept per block (`registers.spite`); `state.spite` holds a block's registers and
its objects, sharing each object's words with the states it was copied from until one of them writes it. The
lowered program's interpreter (`machine.spite`) computes every instruction with the machine's own semantics.

What a moron can observe: the time; nothing else, since only instructions whose answer is known while compiling,
and that could not halt, are replaced.

## Short loops on known counts are unrolled

A loop whose number of passes the evaluation can count from what it
knows at the loop's start, is written out as that many copies of its body when it runs at most 16 passes and the
copies hold at most 1024 instructions. Each copy then knows the counter's value, so the reads and the tests on it
fold: a walk over a list of three known items becomes three straight pieces of code, each with its item known.
The count is found by following the loop pass by pass from its start; a pass must decide at least one of the
loop's exits from known values, so a loop whose end only the run knows stops being counted at its first pass. A
loop that ends early on a value only the run knows (`while all and index < headers.count`) is still unrolled:
each copy keeps that test.

```gdscript piece
func match_into(entity: Integer, found: List<Integer>): Boolean {
    var index = 0
    var all = true
    while all and index < headers.count {
        crash headers[index]
        var place = entity % headers[index]
        found[index] = place
        all = place >= 0
        index = index + 1
    }
    return all
}
```

With `headers` known to be `[1, 2, 3]`, the loop is three copies: `entity % 1` is 0, `entity % 2` and `entity % 3`
are divisions by constants, and every bound check is gone.

The unrolled function is evaluated again, and the copies are kept only when that evaluation proves the original
loop is never reached any more; otherwise the loop is left as written. After a loop is unrolled the loops around
it are counted again, up to 8 unrollings in a function.

What a moron can observe: the time, and a larger executable where a loop was written out.

### A loop around another loop

A loop may hold one that can't be written out, because only the run knows how often it goes round. The outer one is still written out
when that decides a test inside the inner one (mortaro/spite#81):

```gdscript piece
func weigh(numbers: List<Integer>): Integer {
    var total = 0
    var step = 0
    while step < 3 {
        var index = 0
        while index < numbers.count {
            if step == 1 {
                total = total + numbers[index] * 2
            } else {
                total = total + numbers[index]
            }
            index = index + 1
        }
        step = step + 1
    }
    return total
}
```

The result is three loops over `numbers`, one after another, and none of them asks for `step`. Before, each item asked.

To count the passes, the compiler follows the inner loop inside one pass of the outer one until what it knows stops changing. The outer
loop stays as written when no test inside the inner one is decided by its pass: three copies of the same loop would only be longer.
The limits are the same: 16 passes, 1024 instructions for all copies.

- **Checked by**: tests/optimizing/a_loop_around_another_is_written_out

## A call given a known closure gets its own copy of the callee

A call that passes a closure the caller knows (an object it made holding the address of a function) to a
function that calls it is given its own copy of that function, evaluated knowing the closure: the closure's
function is called directly, and the copy is inlined into like any function, so the function given to `each`,
`count` or any walk runs inside the walk with no call through a pointer. The copy is kept only when knowing the
argument let the evaluation make a call direct, decide a test or read a known value; at most 64 copies are made
in a program, each of a function of at most 4 000 instructions, and a chain of copies ends where it would copy a
function it already copied on its way (#601).

```gdscript piece
func turn_all(points: List<Point>) {
    var round = 0
    while round < 200 {
        points.each(turn)
        round = round + 1
    }
}
```

`points.each(turn)` calls a copy of `List_of_Point.each` in which `turn` is inlined. Measured on
`maths_on_constants_is_worked_out_while_compiling`: 60 ms before, 21 ms after.

What a moron can observe: the time, and the copies, named `<function>$known<n>`, in the executable's function map.

### A closure its copy reads only for its receiver is never made

Once the copies are made and evaluated, a copy called from one place that reads the closure it is given only for
the object the function is bound to (`Spite.FunctionValue.receiver`; any other word it reads, such as the
function's address, is read by nothing any more) is given that object instead: the caller reads it out of the
closure right before the call and passes it, and the copy uses what it is given where it read the closure. The
closure is then only made, read and let go in its caller, so it is
[placed](#objects-that-never-leave-their-function-live-in-registers-or-the-frame) there and never made: a walk
written as `(0..count - 1).each(visit)` or `items.map(shown)` with a function of the program allocates no more
than the loop it replaces (mortaro/spite#813). It does not apply to a copy called from more than one place, or to
a closure the copy hands on, stores, compares or counts. What a moron can observe: one allocation less per such walk.

**Checked by:** tests/optimizing/a_walk_of_a_range_makes_no_function_value.

## A question the loop cannot change is asked before it

```gdscript piece
var total = 0
var is_squared = false

func add(value: Integer) {
    if is_squared {
        total = total + value * value
    } else {
        total = total + value
    }
}
```

`values.each(meter.add)` is one loop after [inlining](#a-function-called-in-a-loop-is-inlined-into-it), and the load of `is_squared`
[stands before it](#a-loop-makes-the-first-test-of-a-call-itself), because nothing in the loop writes it. Only the jump was left, asked for
each value. Now it's asked once: if it holds, one loop squares every value, if not, another one only adds. Both are simpler than the one
they came from, so later passes can do more with them (mortaro/spite#72).

**When it applies:** to a branch in a loop that holds no other loop, when

- the register it asks is written nowhere in the loop, and both answers stay in the loop;
- the loop has at most 40 operations, and a function gets at most 120 of them in addition. A larger loop isn't doubled;
- nothing in the loop calls, allocates or frees. Beside that, one jump costs nothing.

**When it does not apply:** a question whose answer the loop may change, itself or through another thread, is loaded in each round, so its
register is written in the loop. Where both answers are short sums, [the cleaning](architecture.md#the-low-passes-in-order) has already
made one loop that picks the value without a jump, and that stays: it's smaller than two loops.

**What a program can observe:** nothing but time. A loop that never runs asks the question once more than before, and reads
nothing for it that wasn't already read.

**Where:** `low_optimization_passes/questions_before_loops`, on every function after the late inlining. The cleaning before it has moved the
loads, and the functions it changed are cleaned once more, which clears both loops.

- **Checked by**: tests/optimizing/a_question_is_asked_before_its_loop

## A class is split where a constant attribute decides its branches

A class whose objects keep a value known while compiling in an attribute is compiled once per value its objects
are made with: each function that tests the attribute gets a copy per value, with the test decided and the other
branch gone (D1846, building D1845, which replaced `Boolean` codegen values, mortaro/spite#309). An attribute qualifies
when the constructor sets it from a parameter before doing anything else (its first statements only set
attributes from parameters), nothing else in the program writes it, and it holds a number or a `Boolean`.

1. **Which objects hold which value** (the high pass `split_classes`). A `Meter(true)` holds `is_squared = 1`.
   The pass follows that through locals, parameters, `this` and answers, over every built function until nothing
   changes, and marks each call whose receiver or argument holds one value on every path, with the attribute and
   the value (`Call.known_arguments`). An object read from a list, an attribute or a function value, or made from an
   argument that is not a literal, holds no known value. A parameter is followed only for a function every caller
   of which the pass sees: not one a function value, a call through a `type` or the compiler's own calls
   (`dispose_foreign_resources`, a value's text, `deep_copy`) can reach.
2. **The copy** (`low_optimization_passes/compile_time_evaluation`, before the calls given a known closure). A
   marked call gets its own copy of the callee in which each read of the attribute through that parameter is the
   value, and the copy is evaluated like any function: it is kept only when that decided a branch. The lowering
   carries the marks to the low call; if any function the pass followed a parameter of is reached in a way it did
   not see (a function address, a call from code the compiler wrote), nothing is split.

```gdscript piece
func measure(values: List<Integer>, plain: Meter, squared: Meter) {
    var index = 0
    while index < values.count {
        var value = values[index]
        plain.add(value)
        squared.add(value)
        index = index + 1
    }
}
```

With `Meter(false)` and `Meter(true)` made by every caller, each call of `add` that is still a call once small
functions are inlined gets a copy that adds without testing `is_squared`, as `Meter<false>` and `Meter<true>` did.
An `add` small enough to be inlined into `measure` gets none: its test is then part of `measure`, which is copied only
if it stays a call too. Measured on
`deciding_conditions_at_compile_time` with the flag as a constructor argument: no slower than the `Boolean` codegen
value it replaced (mortaro/spite#309).

Not yet: the attribute keeps its slot (the layout is decided before the copies are made), and an object kept in a
list or an attribute is not followed. The proof is [proofs.md](proofs.md#a-split-class-behaves-as-the-class).

What a moron can observe: the time, and the copies, named `<function>$split<n>`, in the executable's function map.

## A call given known numbers gets its own copy of the callee

A call that hands a function a number written in the program (a number, a `Boolean`, an enum value or `null`) gets a
copy of the function made for that number, when the function asks for that number again and again: it tests the
parameter inside a loop, or anywhere when it calls itself (mortaro/spite#81). A test asked once a call is not worth
a second function, and a small function is inlined anyway, which decides it.

- **What is copied**: the callee is not resumable, holds at most 400 instructions, never writes the parameter, and
  a branch asks the parameter itself or compares it with a constant. The copy is evaluated like any function and
  kept only when that decided a branch. Calls that hand on the same numbers share one copy. A program gets at most 64.
- **A function that calls itself**: a call inside the copy that hands on the same parameter, or the same number,
  goes to the copy, so the whole recursion runs without the test. The copies of
  [a class split by a constant attribute](#a-class-is-split-where-a-constant-attribute-decides-its-branches) do the
  same when they hand on the same object.
- **What stays**: a number worked out while running, a decimal number, and a call through a function value.

```gdscript piece
func summed(from: Integer, is_squared: Boolean): Integer {
    fallback from > 0
    var added = from
    if is_squared {
        added = from * from % 1000
    }
    var first = summed(from / 2 - 1, is_squared)
    var second = summed(from / 3 - 1, is_squared)
    return (first + second + added) % 1000
}
```

`summed(count, true)` and `summed(count, false)` are two functions, and neither asks for `is_squared`.
What a moron can observe: the time, and the copies, named `<function>$given<n>`, in the executable's function map.
The proof is [proofs.md](proofs.md#a-copy-made-for-a-number-is-only-given-that-number).

## A pure function of few inputs becomes a table of its answers

mortaro/spite#2090. A call whose answer depends only on one or two whole numbers that can take few values is a read
from a table the compiler worked out while compiling:

```gdscript piece
var _steps = 200
var _modulus = 1009

func mixed(seed: Integer): Integer {
    var value = seed
    var step = 0
    while step < _steps {
        value = (value * 31 + step) % _modulus
        step = step + 1
    }
    return value
}
```

Called in a loop as `mixed(round % 64)`, with `round` counting up from 0, the seed lies between 0 and 63. The compiler
runs `mixed` for each of the 64 seeds, writes the 64 answers into the executable's data, and the call becomes the seed
less the lowest one, shifted by the size of an answer, added to the table's address, and one load.

- **Which calls**: the callee reads at most two of its parameters (a receiver it never reads does not count), none of
  them a decimal number, and answers one whole number, a `Boolean` or an enum value that can't be `null`. Each
  parameter it reads is a `Boolean`, an enum, or a number whose range the [register ranges](proofs.md#the-range-of-a-register)
  prove at the call. The values between the lowest and the highest are at most 1 024, for two parameters their product.
  An enum's values that it doesn't hold have an entry that is never read.
- **Only where it wins** (D5644): the call stands in a loop, or the callee is called from at least 8 places, and every
  answer took at least 24 steps of the [evaluation while compiling](#what-the-evaluation-while-compiling-stops-at). A
  shorter function is inlined and costs less than the read.
- **What keeps the call**: an input whose answer stops the program (a `crash`, a division by zero, a number that does not
  fit), touches anything outside (memory the program changes, the console, a file, a thread), answers an object, or is not
  worked out within 100 000 steps. The call then runs as written, so a stop keeps its message and its line.
- **What it may cost**: a table is given up at the first answer that is too cheap, and when its answers together pass
  1 000 000 steps. All tables of a program have 20 000 000 steps, as the evaluation while compiling has. The ranges of a
  function are only worked out when it holds a call that could be worth a table.
- **The read stays where the call stood.** The range may hold only there, behind a test (`if seed < limit`). So the read is
  not marked as one that can't fault or that reads the same everywhere: marked so, a loop would do it once before the test,
  with a seed the table has no place for.
- **An answer's size**: each entry takes the fewest bytes its answers need, 1, 2, 4 or 8, read with their sign.
- **Where**: the low pass `low_optimization_passes/answer_tables`, right before the inlining, so the callee is still a
  call. Calls with the same callee and the same inputs share one table, and at most 4 tables are tried for one callee.
  A development build runs no pass.
- **Which values a parameter holds**: the lowering notes them for a `Boolean` (0 and 1) and an enum (its numbers) on
  `LowFunction.parameter_values`. When [copies per type](#copies-per-type-that-are-the-same-are-joined-first) that
  hold different values are joined, the one that stays forgets them.

What a moron can observe: the time and the size of the executable. Measured once (2027-01-02, Linux, release builds,
200 000 calls of a function of 200 steps): with a number from 0 to 63, 175 ms to 1 ms; with an enum of four values,
180 ms to 1 ms.

- **Checked by**: tests/optimizing/a_pure_function_of_few_inputs_is_a_table, which also holds the calls that stay: an
  open range, a call outside a loop, a cheap function and an input that stops. The answers themselves are in
  tests/optimizing/a_table_of_answers_keeps_every_answer, with a seed that only its test keeps in range.

## What the evaluation while compiling stops at

The evaluation while compiling (`low_optimization_passes/compile_time_evaluation`) has budgets, not round limits: past
each one it leaves that code as it was written, so a budget costs speed or size, never a wrong answer, and no answer
it keeps is one it stopped before it settled (#548).

- A function of more than 20 000 instructions, or whose registers times blocks pass 600 000, is not evaluated
  (`fits`).
- Following a function's paths stops after 20 000 steps of work plus 40 per instruction, and then nothing it found
  is used: the function stays as written.
- A loop is followed pass by pass for at most 16 passes to count them, and its copies hold at most 1 024
  instructions; a longer loop is not unrolled. At most 8 loops are unrolled in a function. Each is kept only once
  the function is evaluated again and the loop is unreached, so stopping after the eighth leaves a function whose
  evaluation is complete, with its other loops as written.
- A call run while compiling stops after 100 000 steps, 300 000 in one function's evaluation, or past 4 194 304
  words of memory (`Machine`); a call that does not finish is not answered and stays a call. The program as a whole
  has no budget here: what one function finds would then depend on the functions before it.
- At most 64 copies for known arguments and 64 split copies are made in a program, each of a function of at most
  4 000 instructions; a call past them calls the function as written. They are size budgets: a chain of copies (a
  copy evaluated knowing its arguments that finds a call to copy again, as a recursion does) ends where it would
  copy a function it already copied on its way (`chain_of`), since a program has finitely many functions (#601).
  Before, only the 64 ended it.

What is known where a block begins is one object for each block. Walking the block works on a copy of it, since a
later way in may join into it. Where the walk ends, the last block it goes on to keeps that copy itself, and only
the ones before it get their own; the walk that writes the function anew comes to each block once and works on the
object itself.

Measured (#548): building the compiler, the copies for known arguments stop at 64 of 2 529 candidate calls, 17
functions unroll 8 loops, 383 loops pass 16 passes, and 936 functions are too large to evaluate; no function's work
and no call's steps run out. Over the spec programs no program reaches 64 copies or 64 split copies (at most 27 and
2), 60 functions unroll 8 loops, calls run out of steps 41 times and
find their function's steps spent 6 004 times; no function's work runs out.

Measured (#601): building the compiler, the 64 copies stop with 2 478 candidate calls left, and every copy is the
first of its chain; over the 3 143 spec programs 172 copies are made, in chains of at most 2, none of which reaches a
function already on it, so the chain rule changed no program.

### Each function is evaluated beside the others

A function is evaluated on a copy of its blocks (`FunctionEvaluation`), and the call it runs while compiling reads the
callee as it stood before the pass. So no function's evaluation sees another's, the loop over the functions runs on
all threads, and what comes out is the same on one thread and on many. When every function is done, each takes its
new blocks in the program's order, and the calls worth a copy are listed in that order too
(`EvaluatedFunction.hand_over_to`). What is known of the program (its functions, their places, which data is only
read) is gathered once and only read after that (`KnownProgram`).

The copies for known arguments are made one after another, since each may bring calls that are worth a copy again.

The loops in it settle with no limit. The impure functions are found by rounds that only mark functions, so they end
within one round per function. The dominators the unrolling finds are settled by rounds (#495), and two walks up
them, `meeting` and `dominates`, end because every reached block's dominator is numbered before it in the
depth-first order (the block's parent there is a predecessor handled earlier in the same round, and a meeting only
climbs), so each step lowers a number that cannot go below the first block's 0. They stopped at 100 000 steps
before, which no walk can reach: it takes at most one step per reached block, and the compiler's and the spec
programs' longest meeting took under 50 (#548).

## Compile-time evaluation starts each block from one frame

The evaluation while compiling starts every block it does not reach by a straight line from the same state: the
registers that one `Constant` alone writes hold their value, and every other register is unknown. It made that state
anew for each block, a frame of every register of the function, so a function cost its blocks times its registers
(#547: a function of 9 449 blocks and 73 178 registers built 690 million slots). The frame is now made and seeded once
per function and kept as its start (`Frame.keep_as_the_start`); the frame notes each register it sets or forgets, and
before the next block only those registers go back to their start (`back_to_the_start`). A register past the start's
count, written by the evaluation since, is added unknown, as the new frame had it.

The output is unchanged: before each block the frame holds exactly what the new seeded frame held (every register a
block changed is restored from the start, every other one still is the start, and the block and position are 0), so
every instruction is evaluated against the same values as before. The cost is the registers a block changes.

## Every loop after lowering settles with no round limit

The passes after lowering repeat a step until a round changes nothing, with no round limit (#495, #569): a limit
that stops early may keep an answer that has not settled. Each loop ends because what it changes only goes one way
over finitely many things:

- [Maths left on constants](#maths-left-on-constants-after-lowering-is-worked-out-too) (`constant_folding`): an
  instruction is replaced at most once, by a constant, a copy or a jump, which are never replaced again, and
  nothing is added, so every round that folds leaves one fewer instruction to fold.
- [A value nobody reads](#a-value-nobody-reads-is-not-computed) (`dead_code`): every round that changes something
  removes an instruction, and nothing is added.
- [Counted pairs](#a-count-taken-and-let-go-with-nothing-between-is-never-taken) (`counted_pairs`): every round
  removes a retain and its release, and nothing is added. A block found to lead only to a stop stays found, and a
  round that finds none ends the search.
- [What a loop does not change](#what-a-loop-does-not-change-is-computed-before-it) (`loop_invariants`): every
  round moves an instruction out of the loop's blocks, which stay the same while it runs. A singleton's test moved
  out of a loop lands just before it, inside one loop fewer, so the sum of the tests' loop depths falls each time.
- The slots of singletons made at start (`made_singletons`): a register or a load is marked at most once and never
  unmarked.
- The objects a register may hold, for [exact decimal sums](#a-decimal-sum-is-split-into-lanes-only-where-every-partial-sum-is-exact)
  (`vector_loops/holders.spite`): a set only gains places, and becomes unknown past 8, over the program's
  registers, answers and places.
- The dominators (`dominance.spite`): a block's dominator only moves up the tree towards the first block (each new
  one is the meeting of the old one with another predecessor's), as in the unrolling's.
- [A branch its predecessor decides](#a-branch-its-predecessor-decides-goes-straight-to-its-side)
  (`jump_threading`): where a jump goes next depends only on its own block and the block it goes to, so a jump
  that came back to a block it went to before would go round forever (a loop of tests that decide each other).
  A jump goes to each block at most once, and stops where it would come back.
- [Common subexpressions across blocks](#common-subexpressions-across-blocks): once a block has been followed, what
  it leaves only loses computations: what a round finds is kept only where the round before found it too, with the
  same register. A block leaves at most 128. Before (#569), what a block left could also gain a computation in a
  later round (room freed under the 128, or a computation made again in another register), so some functions went
  round forever, and 16 rounds then shared nothing across blocks.
- The registers a caller makes, which [inlining](#a-function-called-in-a-loop-is-inlined-into-it) looks for in a
  call's arguments: a register is added once and never removed. Before (#569), two passes missed a copy written
  before the copy it copies.
- [A register that only ever holds one constant](#a-register-that-only-ever-holds-one-constant-is-that-constant)
  (`available_copies`): a register goes from no write seen to one constant to many, never back.
- [Straight runs of blocks](#straight-runs-of-blocks-are-one-block): every merge leaves a reachable block that had
  one way in out of reach for good, so a function merges at most as many times as it has blocks.
- [Copies read through](#a-copy-is-read-through-wherever-it-still-holds): what leaves a block starts as every copy
  and only loses copies, since what enters a block is what all its predecessors leave in common, and a block
  passes it on less the copies whose registers it writes, plus the copies it makes. Following a register to the
  source it copies ends too: the copies that hold at one place never form a ring, since of the copies of a ring
  the one made last writes the register another copy of the ring reads, which ends that copy. Before (#576), the
  following stopped after 8 copies.
- [Jump threading](#a-branch-its-predecessor-decides-goes-straight-to-its-side)'s last step, a jump to a block
  that only jumps on: it follows such blocks and stops at a block it passed already, where they jump round in a
  ring (a loop that never ends), so each block is passed at most once. Before (#576), it stopped after 16 and a
  ring had no guard of its own.
- [Exact decimal sums](#a-decimal-sum-is-split-into-lanes-only-where-every-partial-sum-is-exact) follow a
  buffer's register to the register it copies while it is written once, and stop at one they passed (8 steps
  before, #576). [A sum over a loop](#a-sum-over-a-loop-is-kept-in-lanes) follows its chain of additions, and
  each link reads the sum further on in the loop's body, so the chain ends at the body's end (8 links before).
- [Identical functions](#identical-functions-are-folded-into-one): every round that folds marks a function as
  folded, and a folded function is never unfolded or folded again. A function is folded only into one not folded
  yet, so following who a function was folded into passes each function at most once (16 rounds and 64 steps
  before, #576).
- [A decimal lives in a decimal register](#a-decimal-lives-in-a-decimal-register): the generator hands a decimal's
  size on through copies until a round hands on nothing. A register only goes from no size to a size, never back,
  so a function settles in at most one round more than it has registers. Before (#581) it stopped after 4 rounds,
  which cost speed, not a wrong answer: a register left with no size lives in a whole-number register, and a copy
  between the two kinds moves the bits whole (`movd`, `movq`), so the value read is the same.
- [What a loop does not change](#what-a-loop-does-not-change-is-computed-before-it) follows a register to the one
  it copies, to find the tests a loop makes on an address and where the address comes from, and stops at a register
  it passed (copies in a ring, or a copy of a register written more than once, which it does not follow), so it
  passes each register once (8 copies before, #581).
- [Exact decimal sums](#a-decimal-sum-is-split-into-lanes-only-where-every-partial-sum-is-exact) find the buffer an
  address reads and what an address or argument points into by following registers written once through copies
  and additions, and pass each register once: one met again is either on the way here (a ring) or answered nothing
  already, since the first answer found is the walk's answer, so it answers nothing again. The owner of a buffer
  must agree over every write of a register, so it stops only at a register on the way to it (a ring), which owns
  nothing known, as the old limit did (8 steps before, #581).
- [An address sum is the addressing mode](#an-address-sum-is-the-addressing-mode): the generator finds the
  instruction that writes an address, which is written once, by looking back to the start of the block (16
  instructions before, #581).
- The weight of a value's use ([values live in registers](#values-live-in-registers)) is 32 to the power of the
  loops that hold it, at most 4: that is not a walk but the rule of the weight, and the loop ends at the depth.

Measured (#581) building the compiler and the 3 027 spec programs: the address an instruction reads is written up
to 78 instructions before it in the compiler (121 functions past 16, `GenericConstraint.Validator.check_a_written_form`)
and 98 in the spec programs (`LoneHoleUnaffected`), which are now folded. The walks to what an address points into
pass more than 9 registers in 149 of the compiler's functions and 49 of the spec programs' (a count of registers
passed, not of how deep the old walk went, so it does not say whether 8 changed an answer). A decimal's size never
needed more than 4 rounds, and no copy chain of a loop's tests and bases, nor of a buffer, came near 8.

Measured (#569) building the compiler and the 3 027 spec programs: the blocks that only lead to a stop need up to
273 rounds (`OperatorCall.Validator.refuse_an_operator_name`), where 8 stopped them in 708 of the compiler's
functions; constant folding needs up to 66 (`native_fault_stack`'s constructor; 8 stopped 7 functions); the made
registers up to 7 passes, where 2 stopped thousands of calls' checks; jump threading up to 50 rounds
(`AnsweredFacts.keep_the_taken_branches`) and no jump comes back; common subexpressions up to 52 rounds
(`ShrunkLists.keys_watching`); counted pairs 22 rounds; dead code 12; the holders 15; the singleton tests 6; the
singleton slots 3; the dominators and the hoisting never more than 3 and 4. Each limit that stopped a loop early
stopped it on the safe side (fewer constants folded, fewer pairs or values removed, fewer calls inlined, nothing
shared), so the programs printed the same before.

Measured (#576) the same way, for the loops above it added: a run of blocks that only jump on is up to 5 771
blocks long in the compiler (`OperatorCall.Validator.refuse_an_operator_name` and other long chains of tests) and
8 816 in `many_crash_arms_in_a_row_still_build`, where 16 stopped jumps part of the way in 1 775 of the compiler's
functions (they then went through the rest of the run); no ring of such blocks was met, and that program
builds in the same time. A block merges up to 39 blocks after it in the compiler and 305 in the spec programs,
where 64 stopped three (`ForeignSiteIsTheFaultingThreads`, `Color.named_hex`,
`CallsInARowThatStayInOrder.recursive_pair`). The copies that hold settle in up to 74 rounds (96 in the spec
programs), far under the old 1 000; following a copy takes at most 7 steps, the steady constants 4 rounds, the
identical functions 4 rounds and 4 steps, a buffer's copies 2 steps and a sum's chain under 8 links, so those
limits never stopped anything.

### Budgets, not round limits

Some walks stop at a size, and past it leave the code as written, so a budget costs speed, never a wrong answer
(#569):

- `unread_objects`: at most 32 objects are tried in a function (`most_tried`), and following who holds one stops
  after 20 000 blocks (`_most_walk_steps`), which keeps that object. The walk itself ends without it: what enters a
  block only gains holders.
- `inlining`: finding whether a call is in a loop stops after 4 000 blocks (`_most_successor_steps`), and the call
  is then taken as not in a loop. The walk ends without it: it follows each block's successors once.
- `vector_loops/decimal_translating.spite`: finding what a decimal holds before a loop stops after 400 blocks
  (`_most_blocks_walked`), and the total then keeps the loop's order. The walk ends without it too.

- `compile_time_evaluation`: the 64 copies for known arguments (`most_clones`) and 64 split copies (`most_splits`),
  [above](#what-the-evaluation-while-compiling-stops-at).

Measured (#569): 32 objects are reached in 17 of the compiler's functions and 36 of the spec programs'; the
4 000 blocks only in `text_escapes`' `texts_after_a_hole`; the 20 000 and the 400 blocks never.

Measured (#602) building the compiler and the 3 145 spec programs: a quiet singleton's check goes 1 singleton deep in the compiler and 4 in the spec programs (3 before the new
`quiet_singleton_chain_five_deep`), so the old 4 never stopped it.

### The hottest code gets the budgets first

A program can want more copies than a budget allows. The code that runs most then gets them, and code that runs once stays as it was
written (#584). How hot code is comes from the program itself, never from a measured run, so every build answers the same.

- **How hot a block is** (`low_optimization_passes/heat.spite`): the loops around it in its function (`LoopDepths`), and the loops around the calls that lead to
  that function. A function called from a loop inside a loop starts at 2. The hottest way in counts, blocks marked rare pass nothing on, and a function whose
  address is taken counts as called from one loop more, since a walk may call it for every item. Past 8 everything is equally hot, so a recursion ends.
- **Copies for known closures, for known numbers and of split classes**: every call that wants a copy is found first. When they are more than the 64 of the
  budget, the hottest get them (`HottestFirst`), and equally hot ones in the order of the program. A copy that wants copies itself is as hot as the call
  it was made for.
- **Inlining into loops**: when the calls in a function's loops want more than the 400 instructions of its room, the innermost loops are served first.
  The calls outside loops come last, as before.
- **Unrolling**: with more loops in a function than the 8 it may try, the loops inside other loops are tried first.

A program within its budgets is compiled exactly as before, because the heat is only worked out when a budget is too small. Nothing here is a proof: which
calls get a copy never changes what the program does.

The tests count calls in the optimised code: `hot_calls_get_the_copies_first`, `the_innermost_loop_is_inlined_first` and
`the_inner_loop_is_unrolled_first` in `tests/optimizing`.

### Why each budget is there

| Budget | Stops at | Why there is one |
|---|---|---|
| `most_clones`, `most_splits`, `most_number_copies` | 64 copies in a program | the size of the program: one function can be wanted for every closure, class or number it meets |
| `most_clone_size`, `most_copied_size` | 4 000 and 400 instructions in the function copied | the size too: a call costs nothing beside a body that long |
| `_room_in_loops`, `largest_caller`, `most_inlined` | 400 instructions in loops, 4 000 in all, 64 calls | a loop that outgrows the processor's instruction cache runs slower than the calls it saved |
| `most_trips`, `most_unrolled_instructions`, `most_unrolls` | 16 passes, 1 024 instructions, 8 loops | each try evaluates the whole function once more |
| `most_instructions`, `most_cells` | 20 000 instructions, 600 000 registers times blocks | the evaluation keeps what it knows of every register for every block, which is memory |
| `steps_per_call`, `_function_step_limit` | 100 000 steps a call, 2 000 000 where nothing is unknown, 300 000 a function | the compiler runs the program's own code here, and that may never end |
| `most_memory_words`, `deepest` | 4 194 304 words, 200 calls deep | the same, for memory and for the compiler's own stack |
| `most_tried`, `_most_walk_steps` | 32 objects, 20 000 blocks | each object walks the whole function, so a long constructor would take the square of its length |
| `_most_successor_steps` | 4 000 blocks | asked for every call, and the walk may cross the whole function |
| `_most_blocks_walked` | 400 blocks | asked for every decimal a loop adds to |
| the count known from `if items.count > n` (`read_a_counted_member`) | 64 items | each item known to be there is a fact of its own, looked through at every read |
| `largest_function` of common subexpressions, loop invariants and signed tests | 400 blocks | what holds is kept for every pair of blocks or for every block and value |
| `largest_function` of dominating tests and paired divisions | 2 000 blocks | the same, with less kept for a block |
| `_most_instructions` of a sum per key (`keyed_sums/keyed_loop.spite`) | 24 instructions on one way through the loop | the pass only recognises the small body of a sum per key and follows each way through it; a longer one does other work too |
| `_largest_function` of narrow sums (`narrow_sums/pass.spite`) | 400 blocks | the blocks of each loop are looked through again for its chains, so an inner block is read once for every loop around it |
| `largest_function` of the limits before the loop (`limits_before_the_loop/study.spite`) | 400 blocks | each loop is held to every block, and what lives where is kept for every register and block |
| `largest_cells` of the available copies | 4 000 000 words of 64 copies | the same |

The rows of `largest_function`, `_largest_function` and `largest_cells`, `_most_blocks_walked`, `most_tried` and the evaluation's sizes leave out a whole function, an object or a value by its size. No order helps them: one function's
budget isn't taken from another's.

### Two whole passes repeat until a round changes nothing

`loop_invariants` moves what each loop does not change over all the loops, and again (the next round moves out of
an outer loop what the last moved out of an inner one), until a round moves nothing; `live_values` finds the lives
and removes unread values until a round removes nothing (#583). Before, both ran exactly two rounds.

- They settle: a `live_values` round that changes something removes an instruction and adds none. A
  `loop_invariants` round that changes something moves an instruction into a loop's preheader, which lies in one
  loop fewer than the block it left (loops nest, so the preheader of a loop inside another is inside that one),
  or lifts a region of a loop into a register, which each loop and region does once (`was_promoted`) and only for
  region names the function already has; the blocks, their edges and dominators stay as they are. So the lifts run
  out, and between two lifts the sum of the instructions' loop depths falls with every move.
- The output is unchanged wherever the old two rounds were enough: a round that changes nothing leaves every
  input of the next round as it was (the function, its edges, dominators and definitions, the regions already
  lifted), so the next round would change nothing either. Every change goes through `hoist`, which marks the
  round, so a round that marks nothing is such a round. A function where the first round of `loop_invariants`
  moves nothing now stops there instead of running the second round for nothing.
- Measured (#583): the compiler built by the settled passes is byte for byte the one two rounds built (the fixed
  point of the change is its first round), and the 3 255 spec programs print the same. As #569 measured, a third
  round moves nothing in the compiler or the spec programs, and removes more values only in two spec programs'
  constructors (`singleton_guard`, `singleton_lock_calls`), which now lose them. A self-build round took 974 s
  before and 949 s after, within the noise of a shared machine: `live_values` runs in bands, so a round it saves
  barely shows on the wall clock.

## Every loop before lowering settles with no round limit

The passes on the high representation repeat a step until a round changes nothing, with no round limit (#495,
#576), for the same reason as [the passes after lowering](#every-loop-after-lowering-settles-with-no-round-limit):
what each changes only goes one way over finitely many things.

- [An object handed to the place that keeps it](#an-object-handed-to-the-place-that-keeps-it-is-not-counted)
  (`ownership/taken_parameters.spite`): a parameter found to be kept is never unfound, and a program has finitely
  many parameters (32 rounds before).
- [A class split where a constant attribute decides](#a-class-is-split-where-a-constant-attribute-decides-its-branches)
  (`split_classes`): a name's value goes from not seen to one value to unknown, never back (32 rounds before,
  which then split nothing).

- [A quiet singleton](#a-singleton-the-entry-class-makes-is-never-tested-again) (`untouched_attributes`): whether
  a singleton's defaults and constructor only assign its own attributes asks the same of each singleton they make,
  and stops at one already on its way, which answers not quiet (a ring, which the compiler refuses before anyway:
  singletons initialise each other in a circle). A program has finitely many singletons, so the walk ends (4 deep
  before, #602).
- [A back reference](proofs.md#a-back-reference-is-picked-from-how-the-program-links-its-objects)
  (`model/back_references.spite`): a function's summary of the stores it makes, followed through calls, only grows,
  and a call inside a cycle of calls never makes a key longer (a store it would place deeper, `walk(node.next)`, is
  folded to the first parts of its keys), so each summary is drawn from finitely many stores and the rounds end, with
  no limit on a key's parts (four before, #602, #618, #634).
Measured (#576) building the compiler and the 3 027 spec programs: the kept parameters settle in at most 5
rounds and the split classes in 6, so the limits of 32 never stopped them.

Measured (#618) building the compiler: the back-reference summaries settle in 27 rounds (26 under the four-part
budget) and hold 350 748 stores with keys up to 11 parts; 4 776 stores a recursive call would place deeper are left
out, writing 73 attribute names (874 916 stores and 98 names past the budget before). The compiler's decisions stay
the same (it builds itself to the same bytes as the installed compiler builds it) and its build takes as long as
before (938 s and 842 s against the installed compiler's 1 045 s and 846 s, alternating, with two other suites
running). `a_back_reference_found_many_calls_down` settles in 74 rounds and leaves nothing out;
`back_reference_recursive_call_deeper` leaves out the 2 stores its recursive call would place deeper.

Measured (#634) building the compiler: with deeper stores folded the summaries settle in 35 rounds and hold 425 518
stores, 53 525 of them folded (74 attribute names), keys up to 11 parts. No attribute of the compiler changes side (it
links one back reference, `Context.constants`, before and after, and builds itself to the same bytes as the
installed compiler builds it). Its build takes no longer: 1 763 s and 1 226 s against the installed compiler's
2 111 s and 1 365 s, alternating on a loaded machine; `enum_reflection` takes a median 1 097 ms to check and 3 217 ms
to build against 1 059 ms and 3 221 ms.

Measured (#645) building the compiler: no pair of the compiler is reached through an attribute path, so the group walk
never runs on it; it still links one back reference, `Context.constants`, and builds itself to the same bytes in two
rounds. `enum_reflection`, alternating with the installed compiler and #634's on a loaded machine, takes at best
636 ms to check and 2 262 ms to build against 627 ms and 2 322 ms (installed) and 641 ms and 2 271 ms (#634); the
medians (820, 676, 684 ms and 2 497, 2 339, 2 457 ms) move with the load.

## Whether a function sleeps is worked out once

[A wait in a frame](proofs.md#a-wait-in-a-frame-is-started) is started only in a loop that sleeps: its body calls
`Program.sleep`, or calls on `this` a function of its class that sleeps (`frame/starts.spite`). Before (#668), every
loop gathered the body of every own function it reached again, and a loop that did not sleep was searched again for
the loops inside it, so a build gathered loops times reachable bodies. Now:

- Each function's body is gathered once per build, into the own functions it calls and whether it calls
  `Program.sleep` itself.
- Whether a function sleeps is whether such a direct sleeper is reached from it through those calls. Asked about a
  function not settled yet, the compiler first collects every function reached from it that is not settled, then
  marks as sleeping, round after round, each one that calls a sleeping one, until a round marks nothing, and only
  then settles them all. A function is marked at most once, so the rounds end. Nothing is settled while a cycle of
  calls is still open, so a cycle cannot answer "does not sleep" too early: the rounds give the least answer, which
  is exactly reachability. A function's calls on `this` reach only functions of its own class, so the answer does
  not depend on which loop asks.
- The answer is the one before. Before, each loop searched depth first, marking a function seen before gathering
  it and stopping only on a sleeper; a search that ends without one has gathered every function reachable from the
  loop's body, so it answered reachability too.
- Only the outermost loops are gathered. A loop inside another is gathered as part of the outer body; if the outer
  body does not sleep, none of its calls reaches a sleeper, so no inner loop can sleep, and the search inside it,
  which never noted a loop, is gone. If it sleeps, the outer loop is the one noted, as before.

Measured (#668): the compiler builds itself to the same bytes as the installed compiler builds it, and the spec
programs' frame tests build to the same bytes. Its own `--validate-unreached` takes a median 104.6 s against the installed
compiler's 107.2 s (five runs each, alternating, on a loaded machine); its build takes as long (1 328 s against
1 312 s side by side, with 1% fewer CPU samples).

## A frame loop with nothing to start studies nothing

Deciding whether a piece of frame work is started needs what every function of the program writes and returns
(`Frame.Starts.study_every_function`, a whole-program study). `Frame.Reach` first walks only what the frame loops
reach, with no study: it notes every call that could be a piece, every wait written in a function, and which
functions wait in place once the pieces are started (`may_start_any`). The program is studied only when one piece
would start. A sleep loop that only waits for a file or polls, the compile server's loop of mortaro/spite#737 at
e56aab12, starts nothing and so costs nothing: `--validate-unreached` of that source went from 112 s to 53 s with the batch hr5
compiler (54 s without the loop).

## Any call the frame reaches that waits is started

D4941 (mortaro/spite#821). `Frame.Reach` walks the passes of every frame loop and every function they reach,
through calls, shapes, constructors and function values. A call through a value reaches only the functions that
can flow into it (`FunctionValueReach`, the flow the narrowing proof and the comparisons of function values use,
built once per frame study and only when a value call is met: `Frame.ValueTargets`); a function value handed to a
call counts as called there, so a call through a parameter is followed at each caller, with what that caller
hands it, and not in the callee: `names.each(note)` reaches `note`, never every function of one parameter the
program takes as a value. A site counts what it is handed too (`Reach.note_what_is_handed`), so
`through_a_value(counter.hand)` is started when `hand` waits. The frame loop's own pass, which has no caller to follow, takes its parameters' flow.
A started call's frame keeps its arguments: `{key}$frame` counts each object or text it is handed, and the step
lets them go when it ends (`Working.keep_what_it_uses`), so a text the call statement made (`note("word {n}")`,
or any constant in a development build) outlives the statement that made it, however late the step first runs.
A **site** is a statement that calls a function answering nothing, on a class of the program (a singleton
included), with any receiver and any arguments; a function of the frame loop's own class that sleeps, itself or
through functions of that class, is the frame's pace and is no site (`Frame.Reach.settle_the_sleeps`: a sleep on
another object, as in a piece that reads `waiter.read()`, does not make it the pace). The functions that **wait in place** are
those that call a wait (`Program.sleep`, the blocking library calls, a join) or call such a function through anything
but a site; a site is started when its function waits in place. So the innermost call around each wait is the
piece: `Client.dial` starts `Dialer.dial`, which waits in `connect`, and `Dialer.dial` starts `Socket.listen`, which
waits in its read, and `Client.dial` itself runs plainly. Waiting in place is settled once with every site that is
not held cut: a site whose function waits only through other sites does not wait in place, and every path from it
to a wait crosses a started site, so cutting only the started ones settles to the same functions.

Making an object runs its constructor, and without one its defaults (`MakeObject.key_it_runs`). Both count as called there: `var door = Door()` runs
`uses shop = Shop()` of `door.spite`, and with it a wait or a loop in the constructor of `Shop` (mortaro/spite#1956). The defaults of a library class
aren't followed when the order of a started call is kept: they can't name a class of the program, and `Tls.Client()` only opens the system's own library
there, for which no save has to hold the frame.

**Checked by:** tests/optimizing/a_call_that_pauses_in_a_loop_does_not_hold_the_frame,
tests/optimizing/three_calls_in_a_row_let_the_frames_go_on.

## A started call holds the object it is called on

mortaro/spite#1464. `var request = Request("https")` and then `request.send()` is how anybody writes a request: make it, send it, forget it. The
statement's block ends while `send()` still waits. So a call that may pause counts its object the way it counts its arguments: `{key}$frame`
takes the count, and the step holds the object in its outermost scope and lets it go when it ends, at every `return`. When
nothing else holds the object, its `dispose_foreign_resources()` runs right there, once.

- It holds for every way to such a call, since all of them make the same frame: a plain call, one through a `type`, one through a function value.
- A singleton is never let go and a number isn't counted, so neither is held. Nor is the object of a constructor, which its maker holds,
  nor that of a `dispose_foreign_resources()`, whose count is already gone (`FunctionLowering.held_type_of_its_object`).
- A call that can't pause has no frame, and counts nothing.

## Which classes may hold a started call is found once

Before a function that may pause lets an object go, the calls that the object still holds must have ended
(`Settling.wait_until_settled`). Most classes can't hold one, and for those nothing is written. Which can is found
once, before the lowering (`HeldWork.classes_holding_work`): it starts at the classes with an attribute or item
that is a started call and goes up to everything that holds them, so each class and each attribute is looked at
once, however the classes hold each other. A singleton is never let go, so it isn't followed.

## A started call outside a frame loop waits in place

mortaro/spite#1319. A started call is one statement in a function, and that function may be called before the frame
loop as well as from it: `desk.give(job)` in the setup code and again in a frame. Outside a frame loop there is no
frame to keep running, so there the call waits where it is written. The compiler can't tell the two apart at
the statement, so the running program does, with one test at each started call: the table of started work counts the
frame loops that run (`StartedCalls.enter_a_frame_loop`, `leave_a_frame_loop`, and every `return` out of the loop,
which leaves it before its answer is worked out), and a started call that finds none runs the plain call kept beside
it (`Evaluate.waited`). After the last loop ends, a call waits in place again. A program that starts nothing has no
table and no count.

Only the thread the program began on starts calls, and only its loops are counted, because it alone goes on with started
calls until they end (`_scheduler_drain`). A thread of a C library that calls back into the program waits in place, whatever
loops run elsewhere, also in a frame loop of its own. It used to start the call too: that call stopped at its first wait
for good, and the program was stopped with it (mortaro/spite#1428). Such a thread begins no pass (`_begin_a_pass`) and
waits for no running call (`FlightWriting.work_to_wait_for`), since those belong to the program's thread. The table keeps that
thread's number, which `_start` notes.

**Calls that wait for each other** would stand still for ever. Started calls alone can't do that: each one waits only for
calls it started itself. A circle needs a singleton that one call makes and another asks for, and it closes where the
singleton is asked for. So it's looked for there, and the program stops with the names of the singletons. When nothing goes
on and nothing sleeps, the scheduler stops the program too (`every_started_call_waits_for_another=true`). A step of a call
looks for nothing: looking at every step of every call made 1,500 calls that sleep at once cost 3.3 seconds of processor time.

**A wait in place inside a started call** steps the other calls itself (`_scheduler_run_once`), so one walk over the calls can
run inside another. Only a function that has no steps waits so: one that C calls back, whose stack holds C's own calls, and the constructor of a
singleton that the program's own code makes. What such a function calls in a frame loop is started too, and nowhere else does a started call start another: it waits for what it calls. A call that ends
in the inner walk is one the outer walk never counts, and it leaves no deadline behind. So a walk that sees a call end also notes that something
is due at once. The outer walk then goes round again and finds who waited for that call, where it used to stop a correct program as if
nothing could go on (mortaro/spite#1584). A later walk may forget that note, but it steps every call that isn't busy, so whoever waited has gone on by then.

- **Checked by**: tests/functions/a_call_that_ended_during_a_wait_in_place_is_seen, tests/functions/calls_that_stand_still_are_told (two functions
  that C called back wait in place, the upper one on the stack for the lower one: a standstill that is real, and told),
  tests/singletons/a_singleton_waits_for_a_call_that_waits_for_it (a constructor starts a call that waits for whoever waits for its singleton).

- **Checked by**: tests/functions/a_call_from_another_thread_ends_there and tests/foreign/a_call_from_a_thread_c_made_ends_there (a call from a
  thread the system or a C library made, on Windows and on Linux), tests/templates/two_threads_each_run_a_frame_loop (a frame loop on
  such a thread beside the program's, whose own calls keep their order), tests/other_languages/a_started_call_waits_for_the_pool_and_goes_on
  (a started call beside work on the pool).

## A call keeps its singleton's lock between its steps

mortaro/spite#1958. A function that holds its singleton's lock has steps like any other, so it gives up the stack while it waits. It used to wait in
place: then a second locked function above it on the stack could wait for the first, which couldn't go on below it, and a correct program was stopped.

The lock stays taken until the function ends, and its owner is still the thread. A call never changes its thread, and the other calls of that thread always
walked into a lock that it holds, so what shuts out what is as before: another thread waits, a call of the same thread only goes deeper. The depth is a
count, so the calls may end in any order. A function with steps never [shares its lock with readers](#a-function-that-changes-nothing-shares-its-singletons-lock):
whoever wants to change the singleton waits until no reader is left, and on the same thread the reader left between its steps could not go on.

Since any part of the program can now run while the lock is held, two proofs count such a lock as held everywhere (`KeptLocks`):

- a loop whose passes take it runs in order, for a band [would wait for the thread that waits for the band](proofs.md#a-band-never-waits-for-a-lock-held-while-it-runs);
- its holder can ask for every other lock, so a singleton that can ask for this one while it holds its own [shares one lock with it](proofs.md#singletons-whose-locks-cross-share-one-lock).

- **Checked by**: tests/functions/locked_functions_that_wait_both_go_on, tests/functions/a_loop_beside_a_call_that_keeps_its_lock_ends,
  tests/functions/a_call_that_keeps_its_lock_shares_it_with_who_asks_for_it.

## A call that asks for a singleton being made waits for it

mortaro/spite#1957. `func Book()` of a singleton sleeps, and a second started call asks for `Book()` meanwhile. Both calls run on one thread, so
comparing the threads can't tell the second call from a `Book` that reaches itself: that correct program was stopped.

**The makings have steps.** `Waits.make_resumable` also follows what a making runs (its constructor, or its defaults), so every function that
reaches a making that sleeps can be left and gone on with. `waits()` and `pauses()` don't follow makings, as before. What only a crash's report makes doesn't
count, since nothing goes on after it. A wait of the library, such as `Program.sleep`, never gets steps for what it makes: the step that calls it has its own way to wait. `_make_Book` then comes three times:
plain, and as `$step` and `$frame`. Inside a step, `singleton_of` still loads the slot and compares it with 0 first, so reading a singleton costs the same.
Only when it isn't made yet, `_scheduler_may_make` answers whether this call makes it or is left until the other one has. When a making ends, something is
due at once, or a call waiting for it would sleep until an unrelated deadline. A singleton whose making never waits keeps the code it had.

**A call that only waits for makings is plain once they are made.** `SingletonMakings` lists the singletons that a function may ask for, when it
waits for nothing else. A step that calls it looks at their slots first and calls it plainly when each is made, so an object whose `uses` line names such a
singleton gets no frame. That costs one read and one test for each of these singletons. A function that reaches more than 256 others gets its frame each time.

**Who waits for whom** (`MakingWaits`). Each running call and each thread's loop keeps the innermost singleton it is making (64) and the one it waits for (72).
A slot keeps who makes it (72) and the making around it (80). A call started inside a making takes that over. The program is stopped, with the circle named, when

- the singleton is being made around the call that asks for it: its constructor reached itself, also after a wait or through a call it started;
- or following whom each waits for, a singleton's maker or a started call, comes back to the one that asks: two singletons whose constructors ask for each other.

Classes that bind each other in a circle take the half-made object there, and nowhere else.

**A plain call** (the program's own code, a function that C calls back) can't be left. It steps the others in place until the singleton is made. When the call that makes
it lies below on the same stack, it could never go on, so the program is stopped and told so.

- **Checked by**: tests/singletons/a_call_waits_for_the_singleton_another_call_makes, tests/singletons/a_constructor_waits_for_the_singleton_another_call_makes,
  tests/singletons/a_locked_function_waits_for_the_singleton_another_call_makes,
  tests/singletons/a_singleton_that_asks_for_itself_after_a_wait_is_told, tests/singletons/singletons_that_two_calls_make_ask_for_each_other,
  tests/functions/frame_starts_past_a_function_nothing_waits_in (in a build with hot reload, where `Program.sleep` reaches a making that waits).

## A function value waits through the functions that reach it

Whether a call waits also decides what a frame loop may start: a function that writes an attribute from a value it
read before a wait holds the calls that could write it meanwhile
([a wait that carries a value](#a-wait-that-carries-a-value-holds-the-frame)). So the study of the waits follows
function values the way `Frame.Reach` does (`Facts.follows_values`, on for a frame's study only):

- A function handed to a call counts at the call that hands it: `tests.each(before.append)` waits only when `append`
  does. That another part of the program hands `each` a function that waits changes nothing here.
- A call through a value that is no parameter waits when a function that can flow into it does
  (`ValueTargets.targets_of`). When what flows there isn't known, every function of its signature the program takes as
  a value counts.
- Inside a function, a call through its own parameter waits when any function handed to it anywhere does
  (`Facts.waits_inside`), so a value it carries across that call still holds the frame.
- The functions a frame reaches include the ones it hands over (`Mentions.reached_callees`): `pauses.each(add_after)`
  is held when `add_after` writes back what it read before its sleep.

Counted by the number of its arguments, as every value call outside a frame's study is, one waiting function handed to
an `each` made every `each` of the program wait. A server whose loop also noted something with
`tests.each(before.append)` then started none of its calls and stood in its first `accept` for ever
(tests/functions/frame_starts_past_a_function_nothing_waits_in). And a handed function was not looked into, so a write it carried
across its wait was lost (tests/functions/frame_waits_kept_through_a_function_value).

## A started call keeps the order of what follows it

A site is checked against what follows it (`Frame.Order`): the rest of its function, and the rest of every function
that calls that function, on any object and however many calls up (mortaro/spite#1319), up to the end of the frame's
pass (a frame loop's next pass is not "what follows"). A caller through a `type` or a function value counts as one:
what stands after `give(job)` in a function handed `desk.give` follows `desk.give`. What follows is worked out once for
each caller and called function (`Order.following_in`). The frame loop's own functions poll: a statement there that calls another object and
reads no answer is followed, for memory, by the rest of its block alone
([below](#what-stands-after-a-started-call-goes-with-it)). The piece's reach
and what follows (with their reach) are summed as attributes read and written, named by their class
(`Store.saved`), and whether they use files or the console. An attribute of `this` read or written in a constructor
counts for neither, since the object is new. The same holds for an object the function makes into a local
(`var room = Buffer(4096)`) until the local is read for anything but its attributes and its calls, assigned, or a
loop starts (a loop's next pass may come after the local was handed on): its attributes, and what the functions
called on it do to `this` (`room.append(byte)` writing `item_count`), count for neither, and so do the calls those
functions make on `this`. A function that hands `this` on (as an argument, a value or an attribute's new value), or
calls on `this` one that does, makes its object shared again: its effects, and those of the calls made on the
object, then count (`Frame.Order.reached_from_an_access`). A crash's path (a block that ends in a stop) counts only the
attributes it reads itself, the values its report shows: the text it builds is its own, and every call into
`Spite.Fault` runs after `Spite.Fault.crashed` has claimed the crash gate, when no other thread runs on
([the first crash stops every thread](#the-first-crash-stops-every-thread)). So a `crash` after a started call's
answer is read, or one inside a library function the piece reaches, no longer holds it in place. The site waits in place when one side writes what the other reads or writes, when one side changes files (writes,
appends, removes, moves, locks, or makes a folder: `LibraryNames.changes_files`) and the other uses files, or when both
use the console. Two sides that only read files never hold each other. What Linux keeps
in files and Windows in the system (the program's arguments and environment, the machine's name tables, the libraries it
opens) is read by `Linux.Kernel._whole_file`, not through `File`, so it counts as no file on either system. `Program.sleep` reaches nothing either side counts: it waits for a while and
touches only what it makes for the system, which on Linux is the two `Buffer`s it hands to `nanosleep`, so a frame's
own sleep after a piece never holds it (mortaro/spite#962). The frame loop's own functions keep the rule from before D4941 for memory: what they do
outside the block of a call on another object sees its changes once its waits end. Files are held by no object, so such a site is
still checked for them: it waits in place when one side changes files the other uses (mortaro/spite#1306: a frame loop that marked a file through
one object and checked it through another read the file before the mark was written). The console is not checked
there: lines in another order are what the rule accepts, and a frozen frame is not. A held site uncuts the paths through it, so a
site that waited only through it now waits in place: the hazards are checked again, with the waits settled anew,
until no site is held (`Frame.Starts.hold_the_hazards`), and a site is never started before its hazards are checked.

**Checked by:** tests/unused/a_caller_calls_up_reads_what_a_started_call_changed.

## What stands after a started call goes with it

mortaro/spite#1319. `desk.give(job)` calls `store.lend(job)`, which starts `begin(job)`; then `give` reads what `begin`
changes. `begin` waits in place there, and that alone would hold the frame. So once the hazards are known, the pieces
of [the next section but one](#a-wait-the-frame-reads-the-answer-of-becomes-a-piece) are looked for again
(`Starts.move_what_follows`): the statement of the frame that called `give` now waits in place, and it becomes a piece with the
rest of its block. The program is studied again when a piece was made, and the hazards are checked again, until neither
a piece nor a held site is new. Each round makes a piece or holds a site, and a program has finitely many of both.

A call that waits in place stays whole: the later rounds look for pieces only in what the frame reaches without going through a
held call (`Reach.keys_outside_a_held_call`). A piece cut out inside it would let it return early after all, and a value
it read before its wait would become an argument of that piece, where
[the check of carried values](#a-wait-that-carries-a-value-holds-the-frame) no longer sees both sides.

In a function the frame loop calls on its own object (`step()`), the same goes for a call on another object whose answer
nobody reads. In `store.begin(job)` followed by `job.loans.count`, the read stands in the same block and touches what `begin`
changes, so both go into one piece, up to the frame's pace. In that piece the call waits in place, and the frames go on. Where the
rest can't move (it returns, or sets a name declared before it) the frame waits. What stands
outside the block polls: `if frames == 1 { desk.ask(shelf) }` and then `if shelf.loans > 0` sees the loan in a later
frame (`Site.takes_its_rest`, `Rests.take_the_rest`).

What counts there is narrower than elsewhere, since moving a line that has nothing to do with the call would delay it: after
`server.serve()`, a `console.print("serving")` must print at once, though both fill a `Buffer`
(`Order.conflict_in_the_block`). Counted are:

- every attribute of a class of the program the rest of the block reaches;
- of a class of the library, only what a line touches on the object it names (`job.loans.count` reads the length of that
  list), not what the library's functions do inside;
- everything a line reaches, when it mentions an object the call was handed (`store.begin(job)`, then `print("{job.name}")`).

A call on another object that is started on its own, or starts one further in, is a piece beside this one and doesn't count here:
calls that stand next to each other in a frame overlap, unless
[they share something](#a-started-call-waits-for-the-ones-before-it-that-it-shares-something-with).

The body of the frame loop itself polls. There only a line that mentions an object the call was handed counts. So after
`worker.work()` the loop may set the flag `worker` waits for (`worker.is_let_through = true`), or look at how far it is: moved
behind the call, that flag would never be set (tests/failure/crash_under_a_resumable_function,
tests/a_waiting_getter_behind_a_type_gives_way).

## A started call waits for the ones before it that it shares something with

mortaro/spite#1421. `writer.write(letter)` and `reader.read(letter)` in one frame were both started at once, and `read`
finished before `write` had changed the letter. Now the second call is started too, and its first step waits until the first
call is done. The frames go on meanwhile, and no other line moves.

**What is compared.** `Frame.Turns` walks each pass of a frame loop in order and collects the statements that start a call or
reach one that does. `Frame.Touches` lists what each of them reads and writes, and of a started call also what it writes after
its first wait (`late_writes`): what it writes before that is there when the next line runs. The later call waits when it reads
or writes something the earlier one may still write.

**Which object.** Two loaders each write `Loader.loaded`, and must overlap. So what is touched carries a place, not only the
name of the attribute:

| Place | Means |
| --- | --- |
| `this` | the object of the frame loop |
| `local …` | an object made in this function that nothing else holds |
| `receiver` | the object the statement is called on; which one is compared while the program runs |
| `handed …` | an object the function was handed; it may be any object, also one that an attribute or a local of its caller keeps to itself |
| `any` | nothing is known about it, so it may be every object that isn't kept by one attribute or local |

`Frame.Handings` finds which locals, parameters and attributes hold an object that nothing else gets: it follows each one through
assignments, arguments and answers. An attribute that keeps its object to itself adds a step (`receiver/Loader.names`), so the
lists of two loaders differ as soon as the loaders do. Two paths of a different number of steps
are never the same object, and past eight steps a place is only `deep`. What a call makes for itself, and what happens inside the library's own
singletons, counts for nothing. An attribute of a program's own class that a list function reads or writes, as `beds.sum_slept()` does, counts with
the place `any` (tests/other_languages/a_sum_after_a_frame_loop_waits_for_what_it_started). Files are one place.

An object that may be let go when the call ends counts with everything its `dispose_foreign_resources()` touches, and so does what the call lets go on
its way. A singleton is never let go before the program ends, so its `dispose_foreign_resources()` doesn't count. An object taken out of a list while a
call on it still runs is let go when that call ends; that one isn't counted.

**How it waits.** `Rests.queue` makes the later call a piece. Its body begins with a loop: while `_waits_for_a_flight(…)` holds,
join the work `_flight_to_wait_for(…)` answers. The table of running calls (`FlightWriting`) keeps for each one the bit of the
place in the program that started it, the object it was called on, and a ticket, a number that only rises.
More than 62 such places share bits, which only waits for too much.

**Which calls it waits for.** The rule holds for any depth, and for calls started before or after their starter's first wait:

- The **starter** of a call is the innermost started call whose step runs at that moment, whether that one is in the table yet or not
  (`starter_of_the_call` walks from the running step outwards).
- The table is a list in the order of the program as it is written. A new call is put **directly before its starter**, so after
  everything the starter started earlier, and a call without a starter is put last (`make_a_place`). No two entries ever change places.
- A call waits only for calls that stand **before its own place** and share something with it. Of these a call that a frame loop started takes the ones of
  its pass, by their tickets, and a call that a started call started takes the ones of its family: they all carry one ticket and the object
  the family's first starter was called on, so whoever waits for that starter waits for the whole family.
- So every wait points towards the front of one fixed list, and **no circle can form**. A call never waits for its starter, which stands behind it.
  Nothing is compared to find the order but places, so no number can run over. (Tickets are 64 bits wide.)

A call that starts others before its own first wait isn't in the table yet. What it starts is marked (`_has_no_family`), and joins its family
when that call returns to its starter (`begin_a_family`). A started call that runs a frame loop of its own is a frame for what the loop starts: each such call begins a family.

Before mortaro/spite#1488 the order came from the tickets alone. A call then didn't wait for what an earlier one had started on its way out,
and two calls could wait for each other when the starter wasn't in the table yet. Only a `dispose_foreign_resources()` that starts calls showed it, and a `dispose_foreign_resources()`
only gives things back to C now (mortaro/spite#1543).

**A call that is told to stop is never waited for.** `server.serve()` runs `while is_open { … }` around a wait, and `server.close()`
writes `is_open`. Waiting for `serve` first would wait for ever. So nothing waits for a call when it writes what a waiting loop of that call asks
(`Touches.lets_it_end`), unless that call writes it too.

**Two kinds of calls are never waited for beside them**, since the wait could stand still for ever:

- One that runs until it is told: a loop with a wait asks a `Boolean` attribute that the call never writes and something else does
  (`Touches.runs_until_it_is_told`). Nobody knows how many frames later that comes.
- A server and its client. When one of the two calls waits for a client (`accept`, a datagram) and the other uses the network at all, each
  may be what the other waits for (`Touches.talk_to_each_other`).

Such calls overlap, as they did before mortaro/spite#1421.

A started call that follows never makes the earlier one wait in place: the queue keeps their order. Where the later call can't become
a piece, the earlier one waits in place. A call that waits in place inside a started piece
holds only that piece (`Rests.runs_beside_the_frame`).

## What the earlier call still reads counts too

mortaro/spite#1465. `keeper.keep(letter)` sleeps and then reads `letter.words`. `eraser.erase(letter)` on the next line changed it meanwhile, and
the keeper kept "empty". Now the later call also waits when it writes something the earlier one reads after its first wait
(`late_reads`). What the earlier call reads before that was read when the next line runs. A line after the frame loop
waits the same way.

A server reads what it answers with for as long as it runs. Holding whoever changes that would hold them for ever, or until
a client comes. So these late reads hold nobody (`Touches.may_be_changed_beside`):

- those of a call that runs until it is told, or that can't end;
- those of a call that waits for a client.

Two tests used to expect the opposite, tests/constructors/frame_starts_past_an_object_a_call_makes and tests/failure/frame_starts_past_a_crash: a call read
`visitor.arrived` after its wait, to see that the visitor on the next line had started beside it. In the order of the lines the visitor
comes afterwards, so the answer is `false`. They now ask from the frame loop, whose own lines poll.

**Checked by:** tests/unused/a_later_call_changes_what_a_running_call_still_reads,
tests/unused/a_server_that_only_reads_never_holds_who_changes_it.

## What follows a call to an own function follows what it started

mortaro/spite#1465. `step()` calls `start()`, which starts `writer.write(note)`, and then reads `note.words`. The rest of `start()` was looked at,
the line in `step()` wasn't. `Frame.Turns` walks into the functions of the frame loop's class anyway. So it also notes the lines that
stand in the same block after a call to such a function, up to the frame's pace, and which started calls that function led to
(`Turn.led_by`), however many functions lie between. Each line is compared with them the way two calls are. The first one that shares something
becomes a piece with everything after it in the block, and
[waits like a later call](#a-started-call-waits-for-the-ones-before-it-that-it-shares-something-with) (`Rests.queue_the_lines`). The frames go on.

- In the body of the frame loop, only a line that mentions an object the started call was handed counts, as for a call that stands there itself
  (`Turn.given`). By the time the loop runs, its object isn't new any more, so its attributes count, although the loop often stands in a
  constructor (`Order.in_a_constructor`).
- What such a line starts itself doesn't count (`Touches.leaves_out_the_started`): in `load_the_first()` and `load_the_second()` two loaders overlap.
- Lines that can't move, because they return or set a name declared before them, make the started call wait in place.

**Checked by:** tests/functions/own_functions_that_start_different_things_overlap,
tests/functions/what_follows_an_own_function_sees_what_it_started.

## What follows a frame loop waits for what it started

mortaro/spite#1420. After `while frames < 3 { counter.count_later() … }` the line `console.print(counter.count)` ran before the
calls were done. `AfterLoops` looks at every statement after a frame loop: in its block, in the blocks around it, and in each function that calls
the one with the loop. Before the first one that reads or writes what a started call may still write it puts the same loop of waits
as above, for calls of every frame. It waits in place, since no frame is running any more.

- A statement that shares nothing with those calls doesn't wait.
- A call that can't end holds nothing, [as below](#a-call-that-cant-end-is-never-waited-for).
- A line that tells such a call to stop runs at once, as above.
- Nor does a line before that one wait for the call: it can't end until the later line runs (`AfterLoops.note_what_ends_later`).
- A second frame loop doesn't wait: its body looks again each frame.
- The callers are followed only up to a call that is started (mortaro/spite#1528). A frame that starts `keeper.keep()` in an
  `if` goes on at once, so the lines after that `if` in the loop see the value of their frame and wait for nothing. Only a call
  made in place (not started) carries the search further, as above. `AfterLoops.holds_the_target` answers false for a started
  call, so nothing after it in its caller is looked at.

In a caller, which object is `this` isn't known, so there the name of the attribute alone decides.

## A line of a later frame may end a call

A started call may have a loop of its own that goes on until a flag changes, and the line that changes it may stand in the same frame loop, in
another branch: `if frames == 1 { server.serve() … } else if frames == 50 { server.close() }`. In the pass that starts the call, that line never
runs. In a later pass it does. So for what stands right after the call, every line of the frame loop's body counts as a later one, also those
above it and those in the other branches (`AfterLoops.look_at_the_next_frame`). That holds past a started call too: nothing behind the start waits, but the
frame loop around it is still looked at for what ends the call (`AfterLoops.follow_the_callers_past_a_start`). Such a line only answers whether it ends the call and never
gets a wait itself. The look at such a line ends where a loop begins that waits, as in `server.serve()`, since nothing behind that loop runs yet.
Each branch of an `if` starts that look anew, so a first branch that starts the call doesn't hide the second one that ends it
(`Touches.walk_an_if`). Without this the line after `server.serve()` waited in the first frame for a flag that only the fiftieth sets, and the program stood
still (tests/functions/a_call_that_runs_until_it_is_told_holds_no_other_call, tests/other_languages/a_call_ended_in_a_later_frame_is_not_waited_for).

## A call that can't end is never waited for

A game starts `server.serve()`, whose loop asks a flag that nothing sets once it is made, in its frame loop and prints `server.visitors` when the player quits. If that line waited for the
call, the program would stand still without a word. So neither a line after the loop nor a call beside it waits for such a call: each reads what
is there now.

`EndlessLoops` says which loop has no end: one with a wait inside, no `return`, and a condition that nothing changes. That is a local
the loop doesn't assign, an attribute that is written only while its object is made, or a count that only grows and is asked to be large enough (`while visitors >= 0`). `Touches` follows the started call into the functions it calls and
notes it when it meets such a loop on any way (`Touched.endless_sites`). A call with a `return` before the loop counts too: standing still is worse than an old value.

The same holds for a line right after the call in a function of the frame loop's class: `server.serve()` and then `seen = server.visitors`. It would have gone along with the
call and never run (`Order.is_never_waited_for`).

A counted loop, `while index < beds.count` with `index = index + 1` as its last line, ends by itself. So a later line that writes what it asks doesn't end it, and it
is waited for like any other call (`Reach.is_counted`, tests/loops/a_line_after_a_frame_loop_that_runs_twice_waits).

A loop that something can end is still waited for.

## A moved line never decides whether its call runs again

mortaro/spite#1319. `if not started { step() }`, and in `step()` a `store.begin(job)`, a read of `job.loans.count` and then
`started = true`. When the whole of `step()` goes on in later frames, the flag is set some frames late, and every frame until then starts
the call again: 37 starts in 60 frames instead of one. So `Frame.Reruns` compares what the program's own lines write after the wait,
also through the functions they call, with what the way to that wait asks. If they meet, the call waits in place, the frame with it.

It asks twice: before a rest is cut into a piece (`Rests.make_a_piece`), and for every call about to be started
(`Starts.hold_a_hazard`), since a started function has its own lines after its wait (`Frame.StartedWork`).

A way (`Frame.Routes`) holds every condition around the call, every one that left the function earlier (`fallback not started`)
and what the locals in them were given, through each caller up to the frame loop, and on into the called function to its first wait. What
is asked behind that wait is asked by the call already running, never by a second one.

What doesn't count:

- **The condition of the frame loop itself, when a function called by the frame changes it.** It decides whether there is another
  frame, for every line in it. Counted, a `step()` that can end the program would stop its frames. A line of the loop's own body
  that changes it after the wait does count (`Reruns.reason_of_the_loop`): `while rounds < 3` with `rounds = rounds + 1` behind
  `var loans = desk.give(shelf)` is three passes and three calls. Moved, the line came some frames late, and the loop called 23 times.
- **A way the lines before the wait closed already.** `busy = true` under `if not busy` lets no second call begin, whatever `busy = false`
  after the wait does. A constant given to an attribute of the own object is known until something may change it.
- **A way through one frame alone.** A counter that every write in the frame only raises (`frames = frames + 1`, `Frame.Steps`) equals
  a number once, so nothing behind `if frames == 1` runs again, unless a line after the wait writes the counter.
- **What the library writes inside its own functions.** A list or a text of the program counts through the attribute that holds it:
  `fallback names.is_empty`, a wait, `names.append(name)`.
- **What is written to an object the function made itself.**

**Checked by:** tests/functions/a_call_that_runs_in_one_frame_alone_holds_none,
tests/settings/a_flag_set_after_a_started_call_starts_it_once.

## A loop whose only wait is started keeps it

A `while` that is neither a frame loop nor counted (its condition compares a counter below a bound and its last
statement adds a whole number to that counter) must still wait in place after its sites start, or it would run
again at once. `Frame.Reach.hold_what_a_loop_needs` holds every started site its pass reaches without crossing a
started site when nothing else in the pass waits, and the waits are settled again until nothing changes.

## A wait the frame reads the answer of becomes a piece

A statement of synchronous frame work (reached from a frame loop's pass without crossing a started site) that waits
in place, that is not a site (it reads what it waited for, its call answers something nobody reads, or it calls into
the standard library), and that is not the frame's pace, starts a piece the compiler writes (`Frame.Rests`): the rest of
its block, up to the first statement that is the frame's pace, moves into a new function of the same class
(`name$waitsN`, placed as the function it came from, so a crash names that function and line), whose parameters
are the names the moved statements read and do not declare, with the types they were declared with. The block
calls it in their place, and the call is a site like any other. Nothing is moved when the statements return, change
a name declared before them, or declare a name read after them; the moved statements go back when their site is
not started.

## A wait that carries a value holds the frame

A frame loop starts no call while a function it reaches writes an attribute from a value it read before a wait,
since a started call could write that attribute meanwhile. A value handed in as a parameter is followed to where
it came from (mortaro/spite#879): a function that stores a handed value after a wait records which attributes it
writes (`Frame.Starts.parameter_writes`, settled by repeating the study until nothing grows), and the call is a
hazard only where its caller hands it a value read from one of those attributes. Before, a parameter carried over a
wait matched any attribute the callee wrote: on Linux, where turning a text into an `IpAddress` reads the hosts
file (a wait), `Tcp.Client.connect(address, port)` from a frame loop held every started call of the class because
`port` "could become" `_connection`, and tests/programs/frame_helper_thread_waits deadlocked on its own file lock.
An attribute is matched with its class, not only its name (mortaro/spite#962). On Linux, a call handed the
text `Machine.in_a_text` builds from `name` across a wait reaches `DynamicLibrary.Export`'s constructor, which
writes the export's own `name`, so the machine was held in place and tests/attributes/state_machine_keeps_written_order
printed false.

The branch of a failed `crash` is left out, in the function and in what it calls: it shows the values around it and
ends the program, so nothing it writes is there for the frame to lose (`If.only_reports_a_crash`). Counted, the text
it makes of a `counted = bytes.filled_bytes` read before the wait was a write to a `Buffer`, and
`crash peer.write_line("got {counted} bytes")` in a server started from a frame loop held the frame its client
needed, for ever (tests/programs/tls_exchange, tests/failure/frame_starts_past_a_crash).

A write to an object the called function made itself is no write to the caller's object of the same class.
`Tcp.Connection._chunk(limit)` fills a `Buffer` it makes; handed a number read from another `Buffer`'s
`filled_bytes`, it counted as writing that one, and an `Http.Server` or `WebSocket.Server` started from a frame loop
held the frame. The writes a call reaches are followed with the object they are made on (`Mentions.written_on`,
`called_on`): `this` of a function called on a made object is that object, and a constructor's `this` is always new.
A made object counts as someone else's again when its function also stores it in an attribute, a list or a
dictionary, hands it to a constructor, gives it a second name, starts a call with it or takes a function of it. Handed
to a function, it is followed into the parameter (`Frame.Starts.keeps`): one that stores the parameter, answers it or
hands it on to a function that does keeps the object, and so does a call through a `type` or a function value, which
nobody follows. A function the compiler writes is read like any other (`Frame.Starts.body_of`): it joins the program
after this study, and `Buffer._reserve`, called before each write of `filled_bytes`, taken for an unknown one made
every `Buffer` kept. A function of the system is no keeper: it stores nothing where Spite code finds it
(tests/constructors/frame_starts_past_an_object_a_call_makes).

Each function is read once for this, once for a `this` its caller made and once for any other, and gets a number
(`Frame.Starts.read_a_step`, `Frame.ReachedStep`). What a call reaches is then a walk over numbers: the study asks it for
thousands of calls, and most of them reach the same functions.

A value read from an object only this function has is no value the frame could write meanwhile, whatever the call
writes (`Frame.Starts.shared_reads`). Such an object is made here, or answered by a function that made it and kept it
nowhere (`answers_its_own`), nobody it is handed to keeps it, and it is no singleton. Without this a `Tls.Connection` that sends fills
its own `Buffer` attributes, which counted against the size of the bytes a server had just read, and `Tls.Server`
started from a frame loop held the frame (tests/optimizing/library_calls_that_wait_let_the_frame_go_on, one piece of work for
each class of the library that waits).

## A read from a known object cannot fault, and goes when nothing reads it

A read of a word the evaluation proves lies inside a live known object is marked as one that cannot fault, and the
dead-code pass removes it when nothing reads its answer: an unrolled walk over a known list no longer reads the
list's storage in every copy only to throw the pointer away.

## Arithmetic by 0 and 1 is no arithmetic

A remainder by 1, and a product or a bitwise and with 0, are the constant 0, whatever the other side is; on 64-bit
values a division or product by 1, and a sum, difference, or, exclusive or or shift by 0, are a copy of the other
side. The evaluation knows the answer, so what follows folds too: `entity % 1 >= 0` is a jump. None of these can
halt, so a check they carried has nothing to report.

## A cast literal is its answer

`var count: Integer = "42"` has its answer in hand once the proof `literal_conversions` has run
([proofs.md](proofs.md#a-cast-literal-is-a-t)). The high pass `literal_answers` writes a number or an enum value
in place of the call, and `unreached_functions` drops the parsing when nothing else reaches it. `Float` and `Double`
read through `strtof` and `strtod`, which the low evaluation never runs, so this is what takes them out of the
executable. A cast that answers an object (`Color`, `Date`) stays a call, which the low evaluation folds where it
can. A build that inspects the running program (every development build) keeps the call.

## A call that is repeated is made once

When a function asks the same question twice and nothing changed in between, the second call reads the first one's answer. A program doesn't have to keep
an answer by hand for that (D5647).

```gdscript title=twice/twice.spite entry
uses console = Console()

var numbers = List<Integer>()

func Twice() {
    fill()
    var first = odd_ones(numbers)
    var second = odd_ones(numbers)
    numbers.append(7)
    var third = odd_ones(numbers)
    console.print(first, second, third)
}

func fill() {
    var index = 0
    while index < 1000 {
        numbers.append(index)
        index = index + 1
    }
}

func odd_ones(from: List<Integer>): Integer {
    var found = 0
    var index = 0
    while index < from.count {
        if from[index] % 2 == 1 {
            found = found + 1
        }
        index = index + 1
    }
    return found
}
```
```output
500 500 501
```

`odd_ones` runs twice here and not three times: `second` is `first`, and `third` is counted again, since the list got a number more.

- **Which calls.** A function of the program that [only answers](proofs.md#two-equal-calls-with-nothing-between-them-answer-the-same), with a number, a
  `Boolean` or an enum's value, and that holds a loop or calls something that does. A short function costs less than the thought.
- **Where.** In one block, and in the blocks inside it: a call before an `if` is known in both branches. One inside a branch is known after the `if`
  when every other branch leaves (`if ready { var found = at_least(numbers, 3) } else { return 0 }`): the answer is kept in a name declared before
  the `if` (`repeated$joined1`), and the branch gives it `found` at its end. A branch without an `else` is a way on where nothing was asked, so there
  the call is made again. The same call in two branches that both go on is never written: the compiler asks for it once before the `if`.
- **In a loop.** A call at the top of a loop whose arguments and reads the loop doesn't change is made before it, inside an `if` with the loop's own
  condition. So a loop that makes no pass makes no call, and a crash comes when it came before.

Measured on a notebook, asking twice how many of 100 million numbers have a rest of 3 when divided by 7: 154 ms when nothing stands between the calls, so the
numbers are walked once, and 419 ms when `numbers.append(7)` stands between them and both walks run.

Lives in `high_optimization_passes/repeated_calls`, before loops are split over threads, since the copy for the threads hides the call.

**When it does not apply:** a build that swaps code or a development build; a program that starts calls, is called by C, or has a `dispose_foreign_resources()` of its own; a call given
anything but locals, attributes, singletons, numbers and texts; an answer that is an object, a text or a list, since sharing one could be noticed.
**What a program can observe:** the time. Checked by
`tests/optimizing/a_repeated_call_is_made_once`, `tests/optimizing/a_repeated_call_beside_a_started_one_is_made_again` and
`tests/optimizing/two_equal_lookups_are_made_once`, whose lookup in a dictionary of numbers is asked once.

## A call given a copy nothing changes is the same call

```gdscript piece
func get_both(): Long {
    var beside = numbers.copy()
    var first = weight_of(numbers)
    var second = weight_of(beside)
    return first * 2 + second
}
```

`weight_of` runs once: [the copy is the original](#a-deep-copy-nothing-changes-is-the-original), so `second` is `first`. A program
doesn't have to know that a copy it makes is never told apart from what it copied (mortaro/spite#2089).

- **How.** Once `shared_copies` has declared `beside` from `numbers`, the pass that [makes a repeated call once](#a-call-that-is-repeated-is-made-once) runs
  again, over the functions that give such a name to a call they make twice. A name declared from a local, `this` or an attribute read from one of them, that is declared once and
  never assigned, stands for what it was declared from; when it was an attribute, nothing in the whole function may write that attribute, and it is no back reference.
- **The same goes** for a copied object whose function is called on both, and for a copy written straight into the argument, which the compiler first
  declares on a line of its own.

Lives in `high_optimization_passes/repeated_calls` (`after_shared_copies.spite`, and `SameValues.note_the_aliases_in`), after `shared_copies` and
`kept_copies`, whose originals it reads the same way.

**When it does not apply:** where the copy is made, and where [a repeated call is made again](#a-call-that-is-repeated-is-made-once). A copy changed
before either call, or between them, keeps both calls.
**What a program can observe:** the time, and fewer allocations under `--debug-memory`. Checked by
`tests/optimizing/a_call_given_an_untouched_copy_is_made_once` (the calls and the copies, read from the high representation) and
`tests/memory/a_copy_read_before_a_print_makes_no_object` (the allocations).

## A function asked often keeps its answers

A function of the entry class, or of a singleton the entry class binds with `uses`, that [only answers](proofs.md#two-equal-calls-with-nothing-between-them-answer-the-same),
holds a loop or calls one that does, and may be asked again with the same input keeps one answer for each input it was asked, up to four
(D5647, D5644, D-next): it is asked inside a loop, or in two places that don't both pass constants, or twice with the same constants. Its
parameters and its answer are whole numbers, `Boolean`s or an enum's values, so a kept answer holds no object and no memory. The class that
holds the function gets, for each such function, a count `_keptN$filled` of the inputs kept, a turn `_keptN$next`, and for each of its four
places the answer and the arguments it was given. A function only asked with constants gets as many places as it has different inputs. The
function asks first: each place up to the count whose arguments are the ones passed answers its kept answer. Each of its answers is kept
before it is given, in the next free place, or once all are taken in the place whose turn it is, so the oldest goes first.

Every write to what the function reads [marks the answers as old](proofs.md#a-kept-answer-is-marked-old-after-every-write-to-what-it-read):
one store of 0 in the count, after the statement that writes. A loop that writes and never asks the function is marked once, before
it, and not at each turn. For a singleton, the entry class's own writes store through its `uses` name: the entry class's defaults made the
singleton before any of its functions run.

**Never for a function cheaper than looking:** a function whose loops are all written to run at most 16 times, with nothing it calls
holding a loop, keeps nothing, since looking through four places costs about as much. A function that reads nothing but its parameters,
with at most two, each a `Boolean` or an enum, keeps nothing either: its answers become [a table worked out while compiling](#a-pure-function-of-few-inputs-becomes-a-table-of-its-answers) (D5847).

**When it does not apply:** a build that swaps code or a development build; a program that starts calls, is called by C, or has a `drop()` of its
own, since a second thread could see half an answer; a program that makes its entry class a second time; a function given a list, a text, an
object or a decimal number, since keeping it would hold the object or compare `-0.0` with `0.0`; a function asked once, or only with constants that all differ, since
[calls in a row](#independent-calls-in-a-row-run-at-once) run such calls at once and a kept answer would stop that; a function
that reads a list of constants the compiler [makes once](#a-list-of-constants-nothing-changes-is-made-once), and any function of a class
(or, for a singleton, of an entry class) with an attribute the compiler made again, took out or folded, since the new attributes would not fit that class's shape; a statement that writes
what the function reads through a function of another class and also asks the function, since the write could come first; a function
that is asked by one taken as a function value, or by one with the name of a function of a type, since that call shows nowhere; a singleton
that only other classes bind, since their writes could come before the singleton is made. A program without such a function is compiled as before.
**What a program can observe:** the time. Checked by `tests/optimizing/a_function_asked_often_keeps_its_last_answer`,
`tests/optimizing/a_function_keeps_an_answer_for_each_input`, `tests/optimizing/a_function_of_a_singleton_keeps_its_answers`,
`tests/optimizing/a_function_beside_a_started_call_keeps_nothing`, `tests/optimizing/a_function_beside_a_constant_list_keeps_nothing`
and `tests/optimizing/a_kept_answer_asked_out_of_sight_stays_right`.

Lives in `high_optimization_passes/kept_answers`, after the passes that work out answers while compiling, which a written function would stop,
and before loops are split over threads.

## A call that does nothing is left out

```gdscript piece
func grant_everything(level: Integer) {
    fallback build.server
    var vault = SecretVault()
    vault.unlock(level)
}
```

With `--server=false` nothing of the body is left, and nobody should learn from the executable that the function was
ever there. A `fallback` a `Build` setting decided is not noted in the ring of fallbacks a crash report shows
(`building/statements.spite`), so its line and the names in it are not written. The high pass `emptied_calls` then finds
each function whose statements are all gone, or only return the same plain answer: a number, a text, null or an empty
collection. A call of it is left out, and where its answer is used the plain answer stands there.
`unreached_functions` drops the function, so its name, its file and its line leave the executable, and so does a class
only such functions made. A function that only calls functions like that is one itself.

What the call was handed is still worked out when that does anything (`[first, second]` as an argument is still made).

**When it does not apply:** a function that does something before the condition is reached keeps its name, since it still
runs. One that is held as a value, called through a `type` or asked for by reflection stays callable; it has no place in
the table a crash report reads, so its name is in the executable only where the program itself asks for it. A
development build decides no `Build` setting and keeps every call.

## A lookup at one distance reads its parents

`tree_node.find_first_parent(Kind)` walks its parents and compares each one's class. Where the placement proof shows the answer is
there ([proofs.md](proofs.md#a-lookup-every-placement-proves-is-present)) and every tag placing the class, through each
wrapper's brace too, puts the nearest `Kind` the same number of parents up, the walk is that many `_parent` reads and
the `_owner` read of the last: `Gun` placed only in `<Stand>` inside `<Camera>` reads `node._parent._parent._owner`
for `tree_node.find_first_parent(Camera)`, with no loop, no class test and no call (mortaro/spite#707 part 5, D3468, D3540).

How: `proofs/placed_lookups` counts, for each proven lookup it judges, the distances at which the class asked for
is first met above each placement (`steps_of`, remembered per class) and keeps the one distance on the call
(`placed_steps`). The high pass `folded_lookups`, after `literal_answers`, replaces
each such call by the reads, each step a `proven` conversion that halts with a message where the proof would be
wrong instead of reading through `null`; the copy `closest_over_<Kind>` nothing else calls is then tree-shaken.

It does not apply, and the walk stays, when the class asked for is more than one distance up depending on where the
object is placed, when a placement is known only while running (the class, or one above it, made by code, placed or
taken out by hand, placed by a live block, or placed through a value typed by a `type` or a union), when the lookup
is read while the object is made, and in a build that swaps code (`--hot-reload`, `--repl`), where code added later
may place an object by hand. A live piece reading a lookup still listens to the node, so it
runs again when the tree changes. Only `find_first_parent` is folded; `find_all_parents`, `find_direct_children`, `find_all_children` and
`find_first_child` walk
as written. `TreeNode` keeps no index (no lookup table by class or key), so there is no unused index to leave out; its
`Observer` is left out when no live piece listens ([below](#an-observer-nothing-subscribes-to-is-never-told)).

**Checked by:** tests/optimizing/a_lookup_at_one_distance_reads_its_parents (low IR: lookups that walk their parents: 0).

## A setter's calls run once after a loop of writes

A setter that stores its value and then calls functions of its object (a live piece's setter, mortaro/spite#483:
`set_level` storing `level` and calling `_live_0()`) runs those calls on every write of another value. In a loop whose body is only
such writes and locals, `folded_runs` stores in the loop and runs each call once after it, guarded by a flag the
loop sets, when every call is silent: it only stores into attributes, through plain stores or through setters of the
same kind, values that cannot stop the program (a constant, a local, an attribute read, a presence-tested read, a
comparison, arithmetic proven to fit), returns early only when an attribute of its own object is missing, and reads
nothing it or another call of the loop writes; and the loop reads nothing those calls write, gives the written object
again nowhere, and calls nothing else ([proofs.md](proofs.md#a-setters-calls-in-a-loop-of-writes-are-seen-only-after-it)).
A call that builds a text, makes an object, prints or may stop keeps running on every write. Not in an inspectable
build. What a moron can observe: the time.

**Checked by:** tests/optimizing/live_writes_in_a_loop_run_the_piece_once (low IR).

## An observer nothing subscribes to is never told

An `Observer<Value>` whose `subscribe` no reached function calls never holds a function, so telling it anything does
nothing ([observer.md](../../standard_library/documentation/observer.md)). The first high pass,
`unsubscribed_observers`, finds each `Observer` class whose `subscribe` was not built and leaves out every `notify`
and `unsubscribe` on one of them, with the values only that call read: the change a `List` or a `Dictionary` made to
tell (`ListChange`, `DictionaryChange`) and the item it read for it, when making and reading them do nothing else.
An attribute holding such an observer that nothing else reads or writes is then absent, its default
making nothing, and the observer classes and change classes no kept code names leave the program's class order with
their functions, so every other class keeps its id. A list nothing observes is the list it was
before observers existed: the same layout and the same code, only the library's line numbers in its crash texts
moved. The functions a later pass builds go through the same
pass (`FunctionBuilding.build_the_needed`). It is decided per `Observer` class, so one subscription to a
`List<Integer>` keeps the telling in every `List<Integer>`. A build that inspects the running program
(every development build) keeps every observer, made at its first subscription
([below](#a-list-makes-its-observer-at-its-first-subscription)). What runs before the pass reads such an
observer the same way: a call through a function value inside it reaches nothing, for what a call may assign
(`Assignments`) and whether it waits (`Building.Facts`), since nothing was ever stored for it to call
(`HighIntermediaryRepresentation.UntoldObservers`), so a list that tells nobody does not make its callers wait or
lose their proofs.

## A class no piece watches tells nobody

A brace reading through a `type` makes every class of the program with that `type`'s members able to tell its writes
([markup.md](../../documentation/markup.md#an-object-held-as-a-type)), and which of them are given to the `type` is known
once the program is built. A class whose `jsx_watch_writes` no reached function calls has nobody in its hidden
`_jsx_writes`, so `HighIntermediaryRepresentation.UntoldObservers` lists its `_jsx_tell` beside the observers nothing
subscribes to, and `unsubscribed_observers` leaves out each call of it, with the `if` around it and the comparison only that `if` read
(mortaro/spite#1462), then the attribute `_jsx_writes` with its default.
A write to such a class is the plain store again and its objects are as large as before (mortaro/spite#1195). What runs
before the pass (`Assignments`, `Building.Facts`) reads such a call as reaching nothing, so it undoes no proof and
makes nobody wait. A build that inspects the running program keeps it, as it keeps every observer.

## A move in a tree nobody hears walks nothing

A piece listens to a place in the tree by subscribing to up to four `Observer`s of it (`Spite.Tree.Place`): `_place_watchers` when it reads
what is above, `_children_watchers` when it reads the place's children, `_beside_watchers` when it reads what is beside it (`index`,
`siblings()`), `_branch_watchers` when it reads everything below. `Symbols.Live.Reach` takes that from the lookup's own body in `TreeNode`:
`_place.parent` is above, `_place.children` are the children, the children of its parent are beside, and the children of any other place are
the branch (mortaro/spite#1248, mortaro/spite#1249). So a brace showing `{tree_node.parent}` is not told of a move below it. Placing an object
in a tree, moving it or taking it out runs `Place._tell_the_move`, which tells who reads the children of the place above and who stands
beside, who reads the branch of it and of each place above it, then who reads the moved place and those below it, the last child's branch first.
Each place keeps in `_watched_count` how many places of its branch, itself included, have `_place_watchers`. The first such listener of a place
adds one to it and to each place above it, and a move takes the branch's count from the old place and gives it to the new one, before anyone is
told. So a branch with a count of 0 is never walked, however many places it has, and the walk through another one skips each child whose count
is 0 (mortaro/spite#1210). Moving a branch of 20,000 nodes 400 times with a listener beside it looked at 16,002,400 nodes, and looks at 1,600:
those above the two places. With a listener inside the moved branch every child beside the way to it is still asked for its count, so 20,000
direct children of the moved node are 20,000 looks. An observer a telling finds empty, since who listened was freed, is let go and taken from the
counts.

When no reached function calls that `Observer`'s `subscribe`, no node can have a listener, so
`HighIntermediaryRepresentation.UntoldObservers` lists the place's `_tell_the_move` beside the observer, and
`unsubscribed_observers` leaves out each call of it and the functions only it called. So nothing reads what a place keeps for a listener, and the
places lose the four observers and both counts: a move does nothing for a listener, not even a test. It is decided while
compiling. The calls stay when the program
replaces a function of `Tree.Place`, which may do more than tell, and in a build a later save or a prompt can add a listener
to (every development build).

**Checked by:** tests/optimizing/a_move_in_a_tree_nobody_hears_walks_nothing.

## A change is made only for an observer someone subscribed to

```gdscript piece
func append(value: $element_type) {
    var change = ListChange<$element_type>('appended', _length, value)
    _write_value(_length, value)
    _length = _length + 1
    _observer.notify(change)
}
```

A build that inspects the running program (every development build) keeps every observer, since a
save or a typed line may subscribe later. There, `unsubscribed_observers/told_when_subscribed.spite` makes the change
only when someone will hear it (mortaro/spite#965). Each `notify` of a library `Observer`, read without effects, that
tells a local made from a library class whose making does nothing else, and that only such tellings read, becomes
`if observer._count > 0 { observer.notify(<the making>) }`. The making's arguments are still read where the making
was (each in a local of its own, unless it is a local nothing assigns), so `append` tells the length it had before
the write. With no link, `notify` calls nobody, so the program does the same, minus one object made and freed and one
call for every list or dictionary change nobody hears. Before, that was about a quarter of a naive compile of
console_error. It is a plain rewrite of one function at a time, so a naive build stays a translation. A production
build has no need of it: there an observer class nothing subscribes to is never told at all (above). The
`if` stands inside one more, which asks whether the observer was made at all
([below](#a-list-makes-its-observer-at-its-first-subscription)).

## A list makes its observer at its first subscription

```gdscript piece
var _observer = Observer<ListChange<$element_type>>()

func subscribe(function: Function<ListChange<$element_type>, Nothing>) {
    _observer.subscribe(function)
}
```

A `List` or `Dictionary` gets its `Observer` (104 bytes) when something first subscribes to it, and most never do.
A build that inspects the running program keeps every observer: in a compiler built for development, those observers
were 62 of the 368 MB the spec runner needed (mortaro/spite#985). A release build leaves out the observers of a list
type nobody subscribes to ([above](#an-observer-nothing-subscribes-to-is-never-told)), but one subscription to a
`List<Integer>` kept an observer in every `List<Integer>`; now only the lists something subscribed to have one.

`unsubscribed_observers/made_at_first_use.spite` takes the default `Observer<...>()` out of the class's
`_attribute_defaults`, so the slot holds null until it is needed. It applies to an attribute a library class holds
whose class is a library `Observer` without a constructor and that cannot be null; nothing outside the library can
read such a private attribute. Then, one function at a time:

- a `notify` or `unsubscribe` on it, given only locals, is told only when the observer is there:
  `if this._observer is made { this._observer.notify(change) }`. With no observer there is nobody to tell, and
  nothing to unsubscribe;
- `told_when_subscribed` puts its `if observer._count > 0` inside the same test;
- any other read (`subscribe`) is preceded by `if not made { this._observer = Observer<...>() }`, once per block,
  and not inside a test that already found it made.

Two threads may make the observer at the same time: the write keeps the first one (`keeps_the_first`, one compare and
exchange) and the other thread lets go
of its own, so both subscribe to the same observer. Bands never come to that: a loop whose pass reaches an observer's `subscribe`
runs in order, over one shared list or over each item's own. A `notify` that finds no observer yet comes before every
subscription, so it had nobody to tell. The pass runs after the passes that decide the
layout, and leaves alone an attribute that is read through a `type`, absent, rebuilt, folded, a back reference or
inside its holder. An attribute some function reads through anything but `this` or a local (a list read inlined from
an attribute, `holder.items._observer`) keeps its observer made with the list, since only those reads can be guarded
without reading their holder twice. Once it ran, `FunctionBuilding` gives every function a later pass builds the same rewrite. The
slots left empty are noted (`HighProgram.empty_slots`), so the run of [a making while
compiling](#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet) knows that a list just made has nobody to tell, and
a default that fills a list still counts as quiet.

A reload builds the functions of a save with the same rewrite (`QuickReload.rebuilt_functions`), so a function a save
calls for the first time, like `subscribe` on a list that was made before, finds its observer the same way. Making the
observer later changes nothing a program can see: making it does nothing else, and an empty observer tells nobody.

## An observer finds an equal subscriber by its hash

`Observer.subscribe` keeps an equal function bound to an equal owner once (D2614), and `unsubscribe` finds it, without
comparing with every link: each link keeps a hash of its function value, and the links also form a tree by the bits of
that hash (`_zero`, `_one`), so a lookup compares only the links on one path, about the logarithm of their number
(mortaro/spite#662). The hash is the compiler's (`Observer._hash_of`, built per function type beside the comparers
in `building/function_comparers.spite`): the candidate function's number, mixed with the owner's `Integer`, `Long`,
`Short` and `Byte` attributes that only its constructors set (no other function in the program assigns that name,
`model/own_function_values.spite`, `is_set_only_while_made`) when the owner's class uses the given `equals`, so equal
values always hash alike, also after a reader changed; an owner with its own `equals`, a number or a singleton adds
nothing, and such subscribers share one path. The end of the links is kept (`_last`), a link that unsubscribes or
whose reader was freed is a hole until the holes outnumber the links, and a full walk letting go of freed readers runs
when the links have doubled since the last one, so `subscribe` and `unsubscribe` cost the same on average whatever the
number held; `notify` walks the links in the order they subscribed and closes the holes, and the tree is laid again by
the next `subscribe` or `unsubscribe`, so `notify` reaches none of the tree's code. Nothing of it is built for a
program that never subscribes: the hash and held-back functions are made only where `subscribe` is built, and the
model reads the program's own stored function values only when a function attribute is assigned or a list of
functions is appended to.

**Checked by:** tests/functions/a_subscriber_is_found_in_a_few_steps_among_many.

## A placeholder default is no comparer candidate

```gdscript inside
var _called: Spite.Function<Nothing> = _not_made

func Function(starting_name: String, starting_declaration: Spite.FunctionDeclaration, starting_called: Spite.Function<Nothing>, starting_value: Spite.Function<Nothing>) {
    _name = starting_name
    _declaration = starting_declaration
    _called = starting_called
}
```

Comparing two function values (`==`, `Observer.subscribe`, `list.contains(handler)`), hashing one and holding its
owner back are each a function the compiler builds per function type, with a branch for every function taken as a
value with that type, which compares the owners with `==`. A function taken only as the default of an attribute that
every constructor writes before anything reads it, like `Spite.Function._not_made` above, never exists while the
program runs, so it gets no branch
([the proof](proofs.md#a-function-taken-only-as-a-replaced-default-is-never-compared)) and its owner's `equals` is not
built for it. `Spite.Function.equals` was built only through that branch, and it reads `Spite.FunctionDeclaration`
whole, so [every reflection field kept its slot](#a-reflection-field-nothing-reads-has-no-slot) in any program that
compares a function value and runs `Test`: Slop's `network_check` went from 995 s, 5.2 GB and a 247 MB executable to
297 s, 3.0 GB and 133 MB, with its fills' allocation sites back from 315,121 to 84,233 (mortaro/spite#717).

**When it does not apply:** the function is taken anywhere else, or the class is made without such a constructor (a
copy, a making with no constructor, a singleton, the entry, a class object), or the build can be inspected or
reloaded.

**What a program can observe:** a smaller executable and a shorter build, and nothing else.

**Checked by:** tests/optimizing/a_placeholder_default_is_never_compared (high IR).

## A function value is compared only with the functions that reach the comparison

```gdscript piece
func Room() {
    var lobby = Lobby("hall")
    var field = Field(lobby.typed)
    var news = Observer<String>()
    news.subscribe(listener.heard)
}
```

Each function-value comparer, hash and holder (what `==`, `Observer.subscribe` and `list.contains(handler)` call) is
built per function type, with a branch for each function that can be compared. That used to be every function of the
type taken as a value anywhere in the program, so `Lobby.typed`, handed only to a `Field` that calls it, got a branch
in the `Function<String, Nothing>` comparer an `Observer<String>` uses, and with it `Lobby.equals`, the given `equals`
of everything it reads, and a hold on `Lobby` objects. Now a branch is made only for the functions that the flow over
the whole built program carries to the comparer's argument
([the proof](proofs.md#a-function-value-is-compared-only-with-the-functions-that-flow-to-the-comparison)): here only
`Listener.heard`. Slop's `network_check` went from 133,979,648 to 133,313,536 bytes, with its build time (267-279 s
against 271 s) and peak memory (3.04 GB) unchanged: after
[the placeholder defaults](#a-placeholder-default-is-no-comparer-candidate) its comparers had few candidates left, and
the functions still named there (`Ui.TextField`, `Ui.Button`, the live pieces' `_live_heard_*`) do reach an
`Observer`'s `subscribe` or `unsubscribe` (mortaro/spite#723).

**When it does not apply:** where the flow cannot follow the value (a cast from a union, a foreign call,
a `Function.Fact`, a parameter of a function nobody calls or one handed to C), or the build can be inspected or
reloaded, the comparer keeps every function of its type.

**What a program can observe:** a smaller executable and a shorter build, and nothing else.

**Checked by:** tests/optimizing/a_function_value_is_compared_only_with_what_flows_to_it.

## An operand the evaluation knows is written as a constant

When an arithmetic or a comparison is left with one operand the evaluation knows but the register holding it is
written elsewhere too (a counter, a value that differs on another path), the known value is written into a fresh
register just before it, so the generator sees a constant: a division by it is a multiplication, and a comparison
with it takes an immediate.

## A number's own bits are read in place

A number class reads its value through the bytes of its room (`Float.get_this()` is
`_buffer._read_float_at(0)`), and the room of a number is made only when its bytes are needed. A read of the room
at offset 0, of the number's own width and sign, is the number itself: no `Buffer` is made, written and read back.

```gdscript piece
func half_of(value: Float): Float {
    return value / 2.0
}
```

`divide` reads both operands with `get_this()`, and each read is the register that holds the number. Before, every
`get_this()` allocated a `Buffer` of four bytes, stored the number in it and loaded it again, so every library
function of a number (`sum`, `minimum`, its text, `bits`, the maths) paid an allocation per operand. When it does
not apply: a read of more than one byte at another offset or of another width, and a `Buffer(from: value)` that is used
as a whole, which still copies the bytes into a `Buffer` the caller keeps ([one read byte by byte](#a-byte-of-a-number-is-read-from-the-number)
is not made). What a moron can observe: the time, and no allocation under `--debug-memory`.

## A byte of a number is read from the number

A program that writes `var bytes: Buffer = number` and then only asks for `bytes[index]` never has the `Buffer`: the name
holds the number, and each byte is the number shifted and masked. The pass `high_optimization_passes/numbers_by_byte` reads each function, and hands
the reads to the number's private `_byte_at(index)`, which answers nothing for an index outside the number, as the `Buffer`
does. The lowering reads any byte of a number's room this way (`low_intermediary_representation/lowering/intrinsics.spite`).

```gdscript piece
var _modulus = 65521

func digest_of(value: Integer): Integer {
    var bytes: Buffer = value
    var digest = 0
    var index = 0
    while bytes[index] != null {
        digest = digest * 31 % _modulus + bytes[index]
        index = index + 1
    }
    return digest
}
```

Two or four bytes at once (`bytes.read_short_little_endian_at(2)`) are read the same way. The pass copies the `Buffer`'s own function for the
class of the number (`parts_of_numbers.spite`): the test that the bytes are inside asks the number's size, and the read is the number shifted down,
then cut to the width with its sign. The copy gives `null` where the `Buffer`'s function does.

When it does not apply: the name is given another value, or is used for anything but `bytes[index]` and those reads (its count, a slice, a read
of bytes in the other order, a call it is handed to, a crash report that shows it), when the number is a `Float` or a `Double` and more than a byte
is read, and in a development build. What a program can observe: the
time and the size of the frame. Tested by `a_byte_of_a_number_is_read_from_the_number` and `two_bytes_of_a_number_are_read_from_the_number`.

## The stack guard is a call of the system

The maths functions are not this: `sine()`, `cosine()`, `tangent()`, the arcs, `power(exponent)`,
`exponential()`, the three logarithms, `floor()`, `ceiling()`, `truncate()`, `round()` and `remainder(other)` on
`Float` and `Double` are Spite code in the standard library's `common` folder, written once for every system (D4813),
and `%` on a decimal is a call of `remainder`, so they are ordinary calls the compiler inlines and runs while
compiling when their operands are known ([calls on constants](#calls-on-constants-are-run-while-compiling)), and a
Windows and a Linux build answer the same bits. `square_root()` stays one `sqrtss` or `sqrtsd`.

What is left of the system is the stack guard a REPL build re-arms after a line overflowed its stack: one
`ImportCall` of the family `stack` named `rearm_the_guard`, its name neutral in the shared lowering (D4802, D4810).
Windows calls the C runtime's `_resetstkoflw` through the import table (`generators/windows_x64/system_names.spite`
holds the name, so the executable imports the C runtime only when it re-arms the guard); Linux answers it with a
routine of its own. When it does not apply: a program that is no REPL build never re-arms the guard. What a moron
can observe: nothing but the time.

## A call to a system library is an import

A call that the standard library declares through a `DynamicLibrary` whose file is a library every Windows system has (`kernel32.dll`,
`ntdll.dll`, `user32.dll`, `gdi32.dll`, `advapi32.dll`, `bcrypt.dll`, `crypt32.dll`, `ncrypt.dll`, `secur32.dll`,
`ws2_32.dll`, `ucrtbase.dll`; the list is `system_libraries` in `generators/windows_x64/system_names.spite`)
reads the function's address from the executable's import table, filled by Windows when the program starts, instead
of asking `GetProcAddress` at the call's first run and keeping the answer in a slot (mortaro/spite#893). The
`Windows.*` singletons of the standard library (D4802) are all such calls, so `Windows.Kernel32().close_handle(h)`
costs what a call of the C library costs. The generator (`generators/x64/instructions/foreign_address.spite`, with `windows_x64/windows_emitting.spite` for a system library's import)
gives every library its own import descriptor (`portable_executable.spite`: `laid_out_the_imports`), and folds
`kernel32.dll` and `ucrtbase.dll` into the two it already has.

**A call that the program declares** is no import, because Windows refuses to start a program with one it doesn't have, and says nothing. A name written wrong,
or one that only a newer Windows has, would do that to a program that may never call it. So its address is looked up at the first call, which stops the program with
the function's name when there is none, and kept in a slot. A system library is always the same one, so a later call only reads the slot and asks whether it is
filled, without comparing the library (`look_up_once`). **Checked by**: tests/foreign/a_c_function_the_system_lacks_stops_with_its_name.

**When it does not apply:** a development or hot-reload build (it keeps looking each address up, so a reload library
needs nothing new from its host), a Linux build (`Linux.Kernel` already makes its system calls directly), a call
through an address, and a library that may be missing (`icu.dll`, any other file): that one keeps D4190's lazy
loading, with no error until its first call. The fault site of the call and the error code it keeps are written as
before, so a fault inside a system function reports the same. **What a moron can observe:** nothing but the time; a
program whose system library is missing does not start, which Windows never does for these.

**Checked by:** tests/compiling/a_system_library_call_is_an_import.

## A count taken and let go with nothing between is never taken

A `retain` of an object followed, on the only path from it, by a release of the same object (through any copy of
the register that holds it) with nothing in between that can let any object go is removed together with that
release: the count would only have gone up by one and down by one. Nothing in between may call a function, free
memory, release another object, or read or write a count (offset 8 of an object). The path may leave its block
through jumps and through branches whose other side can only stop the program (a failed `crash` or a halted
arithmetic check, with no release on the way), as long as every block it enters has no other way in. A branch whose
one side only computes and jumps to the other side (`if test(item) { counted = counted + 1 }` in `count_where`) is
crossed too: the block they meet in has those two ways in and no other, and the side writes nothing, calls nothing,
holds no stop or exit that would end the program there instead of at the meeting block, and gives no new value to
the register that holds the object. An arithmetic check may stand in it, as on the path itself: a failed check halts
the program, and no count matters after that. The pairs are
found from the last `retain` of a block backwards, again and again, so a count taken twice and let go twice goes
in two rounds, and a pair inside another pair is removed before the outer one.

**When it applies:** to what the lowering counts for a moment: an item read from a list into a row and let go when
the row goes, an argument counted for a call that was inlined, a singleton answered by a function and let go after
one read. With a [row placed in registers](#objects-that-never-leave-their-function-live-in-registers-or-the-frame),
the row's attributes are let go where its count reaches zero, so the item's count and its release meet in one path
and both go.

**When it does not apply:** across any call that is not inlined, across a release of another object (that one could
be the same object, and its release the last but for ours), across a loop's head or any other block two paths
enter, and in a function that waits.

**What a program can observe:** nothing but time. `dispose_foreign_resources()` runs at the same moment, since the count removed was
never the one that reached zero.

```gdscript piece
func ticks(positions: List<Position>, velocities: List<Velocity>) {
    var index = 0
    while index < positions.count {
        crash velocities[index]
        var moving = {position: positions[index], velocity: velocities[index]}
        mover.advance(moving, 2)
        index = index + 1
    }
}
```

The row is registers, `advance` is inlined, and neither the position nor the velocity is counted: the loop reads
both, moves the position and goes on (`reading_through_a_type_without_counting` went from 0.77 s to 0.12 s).

## A branch its predecessor decides goes straight to its side

A jump, or one side of a branch, that leads to a block which only computes a condition and branches on it goes
straight to the side that block would take, when what the jumping block leaves is enough to decide it: a constant it
wrote last (`missing = 0`), a copy of one, or, on a branch's side, the branch's own condition (false on the false
side; true on the true side when the condition is a comparison). The block jumped over may compute constants,
copies and comparisons that nothing outside it reads, and release a register that is known to be null there. A register
written once in the whole function, by a constant, is known in every block, wherever that constant stands.

```gdscript piece
crash velocities[index]
```

reads the item, and when the index is out of range writes `0` and jumps to the test of `0 != 0`: that path now goes
straight to the report, so the test is entered only from the path that read an item, and the item's count can meet
its release ([counted pairs](#a-count-taken-and-let-go-with-nothing-between-is-never-taken)). A counted loop's first
test of a constant start (`index = 0`, `index < 200`) is decided the same way.

**What a program can observe:** nothing but time.

## Jumps to jumps go straight to the end

A jump or branch to a block that only jumps on goes to where that block jumps (through at most 16 such blocks),
and a branch whose two targets are the same block is a jump.

## A copy of a value that never changes is the value

A copy `t = s`, where `t` is written only by that copy and `s` is a parameter never written or a register written
once earlier in the same block (with no read of `t` in between), is removed by reading `s` wherever `t` is read. So
is a copy whose every read is later in its own block, with nothing writing `s` before the last of them, whatever
writes `s` elsewhere: `r5 = angle; r9 = r5 + step` reads `angle` itself. Copy propagation runs once more after
[attributes are put in registers](#an-attribute-a-loop-updates-lives-in-a-register-until-the-loop-ends), whose reads
are such copies, and [copy coalescing](#a-value-computed-only-to-be-copied-is-computed-in-place) also moves decimal maths,
comparisons and conversions into the register they are copied to.

## A value nobody reads is not computed

A constant, copy, comparison, unchecked arithmetic, decimal arithmetic, address or load that can't fault is made only when somebody
needs its answer. The pass starts at what has to run whatever is read: checked arithmetic, division, stores, calls,
branches and returns, since each of them can halt the program, change memory or decide what runs next. What those
read is needed, and so is what the makers of a needed value read. Everything else goes.

So a value that only feeds itself round a loop goes too. In `position = position + velocity`, where only `position.x` is
read after the loop, `y` and `z` are each read by their own next sum and by nothing else: the loop keeps one addition of three.
A register is followed as a whole, with all its writes, so nothing asks in which order they run.

## A value computed only to be copied is computed in place

`t = a + b` followed in the same block by `x = t`, where `t` is written and read only there and `x` is neither
read nor written in between, becomes `x = a + b`. This is what turns `index = index + 1` into one `add`.

## A copy is read through wherever it still holds

Across the whole function, a register written only by a copy `t = s` reads `s` wherever that copy reached it on
every path with `s` not written since, following chains of such copies, so `t` is gone. A register written in
several places (a loop's variable, an object's attribute [kept in a register](#objects-that-never-leave-their-function-live-in-registers-or-the-frame))
is not read through: its own register lives anyway, and reading its source instead would keep both alive at once
and push decimals out of their registers. A copy into such a register from a value written once
(`position = moved`) is read the other way inside its block: later reads of `moved` read `position`, so the sum is
[computed in place](#a-value-computed-only-to-be-copied-is-computed-in-place) in `position`'s register. The copy itself is left for
[the next pass](#a-value-overwritten-before-it-is-read-is-not-computed) to remove when nothing reads `t` any more.
It runs right after the first removal of unread values, and once more at the end of the cleanup.

## A comparison tested against zero is the opposite comparison

`t = a > b` followed by `u = t == 0`, with nothing but constants between them, where `t` is read nowhere else, is
`u = a <= b` (and `u = t != 0` is `t` itself), so the branch on `u` is one compare and jump instead of a compare, a byte set, a test of it and a
jump. A list's growth test (`if not count > capacity`) is written that way. Only whole numbers are inverted: a
decimal comparison against a value that is not a number is false both ways. The opposite still says that it was turned, so a test
for a missing value stays one, and what follows a missing value is written after the function.

## A register that only ever holds one constant is that constant

A register every write of which is the same constant, or a copy of a register that only holds it (a loop's object
header kept in a register, written once before the loop and copied back on every pass), is read as a constant
written once at the start of the function. Its writes then have no reader and go, and the constant is an immediate
wherever the generator can use one.

## Straight runs of blocks are one block

A block that jumps, or falls, into a block nothing else reaches, with the same place in the source (or where one of
the two cannot fault, so its place is never reported), takes that block's instructions in; the block left behind
is empty and reached by nothing. This runs once loops have been [run in lanes](#a-counted-loop-over-numbers-runs-eight-at-a-time),
which read a loop's blocks as lowering wrote them, together with the
[inverted comparisons](#a-comparison-tested-against-zero-is-the-opposite-comparison) and the
[steady constants](#a-register-that-only-ever-holds-one-constant-is-that-constant), and is followed by computing
values in place and removing what nothing reads. The passes that work inside one
block ([computing a value in place](#a-value-computed-only-to-be-copied-is-computed-in-place),
[the same computation made once](#the-same-computation-in-a-block-is-made-once)) then see the whole run, which
inlining and placing objects cut into many small blocks.

## A value overwritten before it is read is not computed

A constant, copy, comparison, unchecked arithmetic, decimal arithmetic, address or load that cannot fault is
removed when no path from it reads its answer before the register is written again: the function's live registers
are worked out across every block, so `r5 = 0` followed on every path by `r5 = x` is gone, and so is a copy every
reader of which now [reads its source](#a-copy-is-read-through-wherever-it-still-holds). Fewer values live at once,
so more of them stay in registers.

How the live registers are found is [below](#each-register-is-followed-on-its-own).

```gdscript piece
func ended(steps: Integer): Offset {
    var position = Offset(0.0, 0.0, 0.0)
    var velocity = Offset(1.0, 0.5, 0.25)
    var step = 0
    while step < steps {
        var moved = velocity.scaled(0.001)
        position = position + moved
        step = step + 1
    }
    return position
}
```

The attributes of `position`, `velocity` and `moved` are decimal registers; their zero defaults and the copies
between the three objects are gone, and the loop is three multiplications and three additions.

### Each register is followed on its own

`low_optimization_passes/live_values` reads each block once, from its end, and keeps two lists: the registers the block
needs from before it, and the registers it writes. A register no block needs from before lives inside its blocks and is
settled by reading them. Any other is followed on its own, from each block that needs it back through the blocks before,
until a block that writes it. So the work is the instructions, plus for each register the blocks it lives in, and not
every register times every block: a table of both filled 32 MB for a function of 20,000 blocks, and a larger function
was left as it was (mortaro/spite#1160).

Removing an instruction may leave a register needed by one block fewer. Only such registers are followed again, and only
the blocks that write one no longer needed after them are read again, until nothing changes. What is removed is the same
whatever the order, since a value nothing reads stays unread when others go.

## A decimal is never masked to its own width

`t = s bits_and 4294967295`, where every write of `s` is a `Float` operation, a conversion to `Float`, a 32-bit
unsigned load, a constant that fits in 32 bits, or a copy of such a value, is a copy: such a value already holds nothing above its low 32 bits. Placing a `Float` attribute in
a register used to write that mask, and the mask made the value an integer, which moved it out of its decimal
register and back on every use.

## The same computation in a block is made once

Within a block, an unchecked arithmetic, a decimal arithmetic or conversion, an address of data or of a function,
or a load, that repeats one made earlier in the block on the same registers, with neither register written in
between (and, for a load, no store, call, allocation or other write of memory in between; a retain only changes
the count, at offset 8), copies the earlier answer instead. `a + b` and `b + a` are the same for `+`, `*` and the
bit operations.
Two decimals put beside each other in one register are the same only when both of them are, and a sum of two
at once is never the same as a sum of one.

### What is computed from a shared value is shared too

`values[index]` is three computations: the place of the item from its index, its address, and the load. When the first one is shared, the second one
reads a register that only copies the shared answer, so it still looks like a computation of its own. So when an answer that was shared feeds another
computation, the copies are read through (`CopyPropagation`) and the same function is looked at again, until nothing more is shared. A function where nothing
is shared, or where no other computation reads what was, is looked at once. `if values[index] > most { most = values[index] }` reads the list once and
[picks without a jump](#an-if-that-only-adds-or-picks-a-value-has-no-branch). Tested by `an_if_that_adds_has_no_branch`.

### Common subexpressions across blocks

Across blocks, the same holds for a computation whose answer's register is written once in the function: when it
is made on every path to a block (found by following the blocks forward, keeping only what every path leading in
made, forgetting loads at every write of memory, and forgetting a computation wherever a register it reads is
written again), a repeat in that block copies the answer. A computation over a loop's counter (written before the
loop and on every pass) is shared between two blocks of one pass, since nothing writes the counter between them.
The following runs until it settles ([every loop after lowering settles](#every-loop-after-lowering-settles-with-no-round-limit)).
A block is visited after one that leads to it. A function copied in has its blocks behind the ones it leads to, and
in the order they are written a block would be read before anything about the ways into it is known. It would then
note an address or a load of its own as the first one, and the earlier one would be lost for every block after it.
Before it follows anything, the pass gives each computation a number and writes down, block by block, which numbers
a block makes and which it forgets. So the rounds compare numbers, never texts, a block is followed again only when a
block that leads to it leaves something else, and a function that makes no computation twice is not followed at all.
`list.count` read before a loop and again in the loop's bound test is one load when the loop writes nothing.
The sharing runs again after [what a loop does not change is computed before
it](#what-a-loop-does-not-change-is-computed-before-it), so two loads of one singleton's slot moved out of a loop
from two inlined calls are one register, not two.

A constant other than zero repeated in a block is one register too (a `Vector3`'s three `0.016` are one decimal
register, not three); zero is left alone, since a whole `0` and a decimal `0.0` share its bits and would then share
a register neither kind can keep.

### A sum that was checked is not checked again

An operation that is checked stands before its check. When it is made again from the same registers, its answer is the earlier one, and that one
passed its check, so the copy needs none: the operation and its check both go. The program stops where it stopped, at the first of the two.
Base64's `text[at + 1]` beside `bytes[at + 1]` is one sum and one check. Tested by `a_sum_made_twice_is_checked_once`.

It does not apply to a division or a comparison (which is better made again just before the
branch that reads its flags), nor across blocks to a computation whose answer's register is written more than once
or in a function of more than 400 blocks. A load the compiler knows never changes (see [a singleton the entry class makes is never tested
again](#a-singleton-the-entry-class-makes-is-never-tested-again)) is not forgotten at a write of memory or a call.

## A value stored is read back from its register

A store `[a + k] = v` stands, for what follows, for a load of the same width and offset from the same `a`: a load
that repeats it, with no write of memory, call or allocation in between and neither `a` nor `v` written again, copies
`v` instead, in a block and across blocks under the same rules as a repeated load. A 64-bit store stands for both a
signed and an unsigned load; a 32-bit store only when `v` is known to fit what the load would give back: a checked
32-bit addition or subtraction of that signedness, a 32-bit load of that signedness, a constant in range, or (for
an unsigned load, which gives back the same 32 bits with nothing above them) a `Float` that decimal maths made.

```gdscript piece
var running = 0

func add_attribute(attribute: Attribute<Integer>) {
    running = running + attribute.value
}
```

Unrolled over the four attributes of a `Stats`, the sum is four additions in registers, each stored, instead of a
chain where every addition waited for the store before it to come back from memory
(`reflection_on_constants_folds_and_unrolls` went from 110 ms to 34 ms, with the next section).

**What a program can observe:** only the time. Every store is still made, so another thread or a later read sees
the same memory.

## A write to one attribute keeps what was read from another

A load or store of an object's attribute carries the attribute it reaches (its region), and two different
attributes are never the same memory. A store to one attribute therefore forgets, of what the block (or every path
into it) has already read or stored, only the loads of that same attribute and the loads that carry no attribute;
what was read from or stored into every other attribute stays known. A call, an allocation, a free, a copy of bytes
or a store that carries no attribute still forgets every load.

```gdscript piece
func step() {
    velocity_y = velocity_y - 9.8 * 0.016
    position_x = position_x + velocity_x * 0.016
    position_y = position_y + velocity_y * 0.016
}
```

`velocity_y` is read once: the store to `position_x` between its store and its second read no longer forgets it,
so the second read is the register the subtraction made.

**What a program can observe:** only the time. Every store is still made.

## The bytes of a buffer are no attribute's memory

A byte or a number written into a `Buffer` or read from it carries a region of its own, `Buffer.[]`: those bytes lie in
the buffer's storage, never in an object's slots. So writing them cannot change `filled_bytes`, `reserved_bytes` or where
the storage is, and a loop that writes a buffer reads these three once, before it starts
([an attribute a loop only reads](#an-attribute-a-loop-only-reads-is-read-before-it)). The test each write makes
(`index <= filled_bytes - 1`) is then proven by the loop's own condition, as it is for a loop that reads
([an index below a count](proofs.md#an-index-below-a-count-is-at-most-one-less)).

```gdscript piece
func fill(bytes: Buffer) {
    var size = bytes.filled_bytes
    var index = 0
    while index < size {
        bytes[index] = 7
        index = index + 1
    }
}
```

Each pass is one store and the step of the counter.

**When it does not apply:** the bytes may share memory with the items of a list (`List_of_Float.[]`), since a list keeps
its items in a `Buffer` too: a write to one forgets what was read from the other, and neither is held in a register while
a loop touches both. A loop that changes how long the buffer is (`truncate`, `clear`), or calls something that may, keeps
the test. A width above one byte (`write_integer_little_endian_at`) keeps it too, unless the loop's condition names it.
Which regions may share memory is asked in one place, `low_intermediary_representation/regions.spite`.

**What a program can observe:** only the time (mortaro/spite#1358,
tests/optimizing/a_buffer_written_in_a_counted_loop_tests_nothing, tests/bytes/a_buffer_shrunk_while_it_is_written_is_tested).

## An attribute a loop updates lives in a register until the loop ends

Every load and store of an attribute through an object whose class is known exactly where it is read (not a union,
a shape or a type parameter) carries the attribute it reads, its region (`Tally.total`; `--inspect=low-ir` prints it as
`in Tally.total`). Two regions never share memory: an object has one class, and two attributes of one class have
their own slots, so a store to `Tally.calls` cannot change what a load of `Tally.total` or `Counter.rounds` reads,
whichever objects the registers hold. A load or store the compiler wrote itself (a count, a list's buffer, a
singleton's lock) carries no region and may touch anything, except a list's count and buffer and a buffer's
storage, which carry the regions `List_of_Float._length`, `List_of_Float._buffer` and `Buffer.$storage`, and an
item of a list or vector of numbers, which carries the region of its class's items (`List_of_Float.[]`): items live
in a buffer's storage, never in an object's slots.

A loop in which every memory access carries a region, and which makes no call, allocation or other write of memory,
keeps each region it stores to in a register when all its accesses go through one register written before the loop
at one offset: the attribute is loaded once before the loop, each read inside is the register, each store writes
the register (narrowed to the attribute's width when the value might not fit it; a counter every write of which is
a number of 32 bits fits an `Integer`), and it is stored once at each
way out of the loop. It applies when the object is known to be there before the loop runs (the register is the
slot of a singleton made at start, the loop's first block reads through it, or nothing in the loop tests it) and
every way out leads only from the loop or only stops the program. In a program with threads it applies only to the
attributes of a singleton that takes its lock, since those are only touched while the lock is held, and to the
attributes of a class [no other thread touches](#an-attribute-a-loop-only-reads-is-read-before-it); any other
object's attribute is still loaded and stored on every pass. The regions a loop only reads are read once before it,
by the same rule.

A call, an allocation, a load or store that carries no region, the freeing of something the loop made, an exit or a
report that lets the program go on is allowed on a cold path of the loop: a block that does not run on every pass (it
does not dominate the way back to the loop's start) and is in no loop inside it. Each attribute kept in a register
is stored just before such an instruction and loaded again just after it, so what is called reads and writes the
attribute's memory as before and the loop goes on with what it left there. A list's growth (`rare.append(total)`)
and a call to a function that is not inlined are both such paths. A loop with such a path also keeps the attributes
it only reads in registers, loaded before the loop and again after each such instruction. In a program with threads
all this holds for the attributes of a class no other thread touches.

Two widenings of the rule that every access carries a region. Accesses at one offset of one register whose regions
differ (the branches a call through a union takes, `Circle.total` and `Square.total` at the same place) are one
place, kept in one register and stored without a region. And a loop whose every access goes through one register,
at offsets that do not overlap, keeps the places it writes in registers even when they carry no region (an object
reached through a shape, `counting.total`), when each such place is reached on every pass and the program has no
threads.

```gdscript piece
func advance() {
    var step = 0
    while step < 1000 {
        angle = angle + speed * 0.001
        if angle > 6.28318 {
            angle = angle - 6.28318
            turns = turns + 1
        }
        step = step + 1
    }
}
```

`angle` and `turns` live in registers for the thousand passes (`angle` in a decimal register), `speed` is read once
before the loop, and `angle` and `turns` are written once, after it, also when `advance` runs in a
[band](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands).

```gdscript piece
func count_up(limit: Integer) {
    var step = 0
    while step < limit {
        total = total + step
        if step % 97 == 0 {
            rare.append(total)
            trim(_limit)
        }
        step = step + 1
    }
}
```

`total` lives in a register for every pass; it is stored before the list grows and before `trim`, which reads and
writes it, and loaded again after each.

```gdscript piece
func add(amount: Integer) {
    total = total + amount
    calls = calls + 1
    if amount > largest {
        largest = amount
    }
}
```

Called from a counted loop that [holds `Tally`'s lock](#a-counted-loop-of-calls-to-one-singleton-takes-its-lock-once),
`total`, `calls` and `largest` live in registers for the whole loop and are stored once when it ends
(`a_counted_loop_of_calls_to_one_singleton_takes_its_lock_once` went from 42 ms to 22 ms,
`thread_safety_for_singletons_the_cheapest_safe_form` from 8.4 ms to 2.1 ms).

The same holds when the object is the receiver of a function value the loop calls: a function value's function and
receiver are read and written as places of their own (`Spite.FunctionValue.address`, `Spite.FunctionValue.receiver`),
which no attribute shares, so `values.each(tally.count_value)` reads `tally` once before the loop and keeps
`tally.total` and `tally.large` in registers.

**What a program can observe:** only the time. A loop that stops the program halfway (a crash, an addition that does
not fit) leaves the attribute as it was before the loop, which nothing can read afterwards.

## A block nothing reaches leads nowhere

A block no path from the function's start reaches (an empty block left after a branch was decided, the making of a
singleton proven made) has no successors for the passes that follow blocks and for the register allocator: it is
no loop's back edge, it makes no value live, and it is not counted as a way into the block after it. Before, such a
block falling into a loop's body hid the loop from [what a loop does not change is computed
before it](#what-a-loop-does-not-change-is-computed-before-it), cut the values [shared across
blocks](#the-same-computation-in-a-block-is-made-once), and, laid out after the function's end and falling back
into the middle, made every value live into its successor live to the end of the function and counted every block
between as one loop deeper, so values that fit in registers were spilled. **What a program can observe:** only the
time.

## What a loop does not change is computed before it

A loop is found from each jump back to a block that dominates it. When the loop is entered from exactly one block
that only goes on to it, an instruction in the loop is moved to the end of that block when every register it reads
is written only outside the loop (or by an instruction already moved), it writes a register nothing else writes,
and it is a constant, an unchecked arithmetic, a copy, a decimal arithmetic or conversion, or an address. A load
moves too when it is in the loop's first block (which every pass runs) and nothing in the loop writes memory or calls
(a retain only blocks a load of the count), and an attribute's load under the wider rule of
[an attribute a loop only reads](#an-attribute-a-loop-only-reads-is-read-before-it). Each instruction moved runs once
instead of once per pass. A block no path from the function's start reaches is no part of any loop.

It does not apply to a function of more than 400 blocks or that waits, to checked arithmetic, divisions and
comparisons, nor to a load past the loop's first block that is not an attribute's, since a pass that leaves early
would not have made it. In a program with threads a load without a region never moves: another thread may write
what it reads, and a loop waiting for that write (`while not gate.is_open() { }`) would never see it and spin
forever; a load with a region moves only under the rule of
[an attribute a loop only reads](#an-attribute-a-loop-only-reads-is-read-before-it). A load the compiler knows never
changes and can always be made (the slot of a singleton made at start, an attribute of a steady one) moves from any
block of the loop, whatever the loop writes or calls.

## A loop entered from several places gets one block in front

What leaves a loop is written into the block before it, so a loop needs one block that leads to it and nowhere else. A
loop behind a question often has none. Here the question is answered in three places, and each of them goes straight on to
the loop:

```gdscript piece
var scale = 3

func weighed(limit: Integer, is_known: Boolean): Integer {
    var total = 0
    var index = 0
    if is_light(limit, is_known) {
        return total
    }
    while index < limit {
        total = total + scale * index
        index = index + 1
    }
    return total
}

func is_light(limit: Integer, is_known: Boolean): Boolean {
    fallback is_known
    fallback limit < 10
    return limit % 2 == 0
}
```

So before `loop_invariants` moves anything, every way into such a loop leads to a new block that only goes on to the loop
(`loop_invariants/loop_fronts.spite`). [What the loop doesn't change](#what-a-loop-does-not-change-is-computed-before-it),
like `scale`, is read there, and so is [an attribute the loop updates](#an-attribute-a-loop-updates-lives-in-a-register-until-the-loop-ends).
A new block that stays empty is taken out again, so a loop that gives nothing away keeps its code.

**What a program can observe:** only time. **When it does not apply:** a function that waits, a loop that begins with the
function's first block, and a loop with two ways back to its start, whose second way back counts as another way in.

## A remainder by a power of two tested against zero is a mask

`x % 2^k` read only by `== 0` or `!= 0` is `x` with its low `k` bits kept (`and`), signed or not: a whole number is
divisible by `2^k` exactly when those bits are zero. `if index % 2 == 0` is a `test`.

## An if that only adds or picks a value has no branch

An `if` with no `else` whose body only adds to (or takes from) a running number, or sets a variable to a value,
is run without a jump: the test becomes a mask of all ones or all zeros and the amount added is cut by the mask, and
a value picked is one conditional move (`test` and `cmovnz`, from a `Select` in the low representation that names the
test and both values). A test the processor cannot guess (`if point.down >= round` over points in no order) then
costs nothing when it is wrong. In a [loop that runs eight at a time](#a-counted-loop-over-numbers-runs-eight-at-a-time)
the pick is mixed in through the mask in every lane (`kept xor ((picked xor kept) and mask)`); a body that rewrites its
own test before the pick keeps that form too.
A pick between two decimals, or one that a comparison of decimals decides, is mixed in the same way: the mask cuts bits, so a
`-0.0` and a value that is not a number come out as they went in.

**When it applies:** to a body of at most twelve instructions reached only from its test (through blocks that only jump
too: what is left of a test inside the body that was proven away), that only computes
(numbers, copies, loads through an object or address the code before the test already read), whose every checked
addition or subtraction adds to the variable it updates, or to the value the block before the test copied into it, and whose test is a comparison. A body that calls, stores,
divides, makes or lets go of anything, or that the test guards from a fault (a load through what the test checks),
keeps its jump. A variable may also be set to a decimal the body computes (`total = value * 2.0`): making one that nobody takes changes nothing else. A
decimal division keeps its jump, since making one each time costs more than most wrong guesses, and so does a decimal made from the one it replaces
(`speed = speed * 0.75`), since every pass would then wait for the one before.

A decimal that is added is cut to `-0.0` where the test fails, and one that is taken off to `0.0`: these two leave every running number as it is, a `-0.0` and
a number that is none included. The cut stands outside the chain of additions, so a pass still waits for one addition only.

**What a program can observe:** only time. The body's sums still halt on overflow exactly when they would have:
an addition the test skips adds 0. Tested by `an_if_that_adds_has_no_branch`, `a_pick_between_decimals_has_no_branch`,
`a_computed_decimal_is_picked_without_a_branch` and `a_product_or_difference_that_fits_is_picked`.

```gdscript piece
var biggest = 0
var index = 0
while index < 4 {
    var weighted = remainders[index] * weights[index]
    if weighted > biggest {
        biggest = weighted
    }
    index = index + 1
}
```

`biggest` is picked through the mask, with no jump.

## Blocks are laid out along the likely path

The generator writes a function's blocks in the order of their likely path rather than in the order the lowering
made them: after a block comes the block it jumps to, or the true side of its branch, and the false side is written
once the path that went the other way ends. A loop's exit comes after its body, and the body of an inlined call
right after its call. A jump to the block written next costs nothing, and a branch whose true side comes next is
inverted.

## Which values live in a block is a sorted list

A value that is live into a block, or live at its end, is noted in that block's list, and nowhere else. The
values are followed one after the other in the order of their numbers, so each list is sorted without sorting it,
and asking whether a value lives there is a binary search. The room is four bytes for each value in each block
where it lives. A dictionary with a key for each value in each block needs many times that, and it needs it at
once for every function whose registers are being given, which in a large program is many functions.

```gdscript piece
var entering = BlockRegisters()

entering.note(register, block_index)
if entering.holds(register, block_index) {
    keep_it_there(register)
}
```

## Values live in registers

Every value of a function that does not wait lives in a machine register when one is free, and in its frame slot
otherwise. Liveness is found over the blocks (a value live into a block is live at the end of every block that
leads there, up to the blocks that write it), and each value lives in the stretches of the layout where it is
live: in each block, from the block's start (or its first write there) to the block's end (or its last read
there). A linear scan takes the values in the order they start and gives each a register that no value holding it
is live in any of the same stretches, so two values share a register in each other's gaps: a value read only in a
release or a report laid out after the loop does not hold its register through the loop's body.

- The registers given are the ones the target's calling convention keeps across calls
  ([the targets](architecture.md#the-targets)), on Windows x64 the seven `rbx`, `rsi`, `rdi`, `r12` to `r15`,
  saved in the frame by a function that uses them and restored at each return, and the three scratch registers
  `r10`, `r9` and `r8`, and on Linux `rsi` and `rdi` too (all but `r10` not for a parameter, which may arrive in them) for a value
  none of whose stretches holds a call or an instruction that may call (an allocation, a free, a copy of bytes).
  A checked or dividing arithmetic does not count: its crash report calls the console only on the way to stopping
  the program, and it first copies any number it shows from a scratch register to the number's frame slot. `rax`,
  `rcx`, `rdx` and `r11` stay the scratch registers instructions work in.
- A value takes `r10` first when it is free over the value's whole life, then a kept register, then another scratch register.
- When no register is free for the whole value, a scratch register may hold it everywhere but the blocks where one
  of its stretches holds a call ([below](#a-value-leaves-a-scratch-register-only-around-a-call)).
- When no register is free, the value whose uses weigh least for how long it lives is spilled (of the new value
  and each value that is alone in the way on a register): each use or write weighs 32 to the power of how many loops
  hold it (at most 4), and the weight is divided by the number of instructions its stretches cover (plus eight). A
  value made and read at once keeps its register; one that lives across a whole loop and is read once in it goes to
  its slot, where each read is one load. A value spilled this way may still take a scratch register around its
  calls.
- A value spilled and given no scratch register lives in its frame slot for its whole life.

What a program can observe: nothing but time; a crash report reads its numbers from wherever the values live. Tested by
`base64_keeps_its_values_in_registers`: the loop that writes four letters for three bytes reads at most two values from the frame.

## Values whose lives do not overlap share a frame slot

A value's frame slot is not its own for the whole function: values whose lives do not overlap share one. Each value
is live from the first to the last position of its stretches ([above](#values-live-in-registers)), counting a write
nothing reads and a parameter's arrival at the function's start. A scan over the positions gives each value, when
its life starts, a slot freed by a value whose life ended at an earlier position, or a new one; the frame holds as
many slots as values were ever live at one position. A value read and written in one instruction holds both its
slot and the slot of the value it replaces, since both lives reach that position.

Every load or store of a slot happens where its value is live: a read, a write, a store around a call, a move on an
edge into a block the value is live in, a crash report's number. So two values that share a slot are never both
in it, and what each reads is what it last stored. A value with no life at all (written only in a block no path
reaches) takes the first slot, and asking for its slot anywhere a path reaches stops the compiler naming the
mistake. A function that waits (`resumable`) keeps one slot per value, since its frame is an object of its own.

It applies to every function. A function that inlined much keeps as many slots as it holds values at once, rather
than one per value it ever made: frames of hundreds of kilobytes become a few kilobytes, so deep recursion needs far
less stack.

What a moron can observe: nothing but time and stack. A program that recursed deep enough to run out of stack may
now finish.

## A value leaves a scratch register only around a call

A value the scratch registers cannot hold for its whole life, because a call in one of its
stretches would overwrite them, is split at the edges of the blocks where that happens: it lives in a scratch register
in every block where none of its stretches holds a call, and in its frame slot in the blocks where one does. Where a
path goes from a block that holds it in the register to one that holds it in the slot, the register is stored to the
slot; the other way, the slot is loaded into the register. The moves sit at the start of the block the path enters
when nothing else enters it, at the end of the block it leaves when that block goes nowhere else, and otherwise on a
small piece of code out of the way that the branch jumps to and that jumps on. All the stores of an edge come before
its loads, and a value split this way has only the one register, so the moves never overwrite each other.

Which values lie in their slot is a sorted list for each block, made once when all registers are given out. The moves of
a path are the values that stand in only one of the two lists, so a path costs as much as those lists are long, however
many values enter the block (`Answers.registers_moved_on`).

It applies when the seven kept registers are taken over the value's life, the value is not a decimal, and the uses
and writes the register saves weigh more than the moves (each weighed as 32 to the power of the loops that hold it,
at most 4, a move by the shallower of its two blocks). A loop whose rare path grows a buffer or a list then keeps its
counter and its bounds in registers on the path it takes every time, and stores them only on the way into the call:

```gdscript piece
func count_digits(text: String): Integer {
    var digits = Buffer()
    var index = 0
    var counted = 0
    while index < text.length {
        var code = text.byte_at(index)
        if code >= 48 and code <= 57 {
            digits.append(code)
            counted = counted + 1
        }
        index = index + 1
    }
    return counted
}
```

What a moron can observe: nothing but time. A crash report reads each number from where its value lives in the block
the check was in, and the stack a crash report walks is the same.

## A number turned into a decimal waits for nothing before it

Turning a whole number into a `Float` or a `Double` (`cvtsi2ss`, `cvtsi2sd`) writes only the low part of its
decimal register and keeps the rest, so the processor waits for whatever last wrote that register, often the
previous conversion, before it starts. The register is cleared first (`xorps`), which the processor does at once
and which ends that wait: a loop that turns its counter into decimals several times (`step % 4` into a `Float`)
no longer runs its conversions one after another across passes.

## A value spilled outside a loop lives in a register inside it

A value no register is free for over its whole life, so that it would live in its frame slot everywhere, is split
by loop depth instead: it takes a register (a kept one, or a scratch one when nothing in those stretches calls) in
the blocks of the deepest loop where it is read or written, and its slot everywhere shallower. Where a path enters
those blocks the slot is loaded into the register, and where it leaves them the register is stored back, with the
moves placed as for [a value that leaves a scratch register around a
call](#a-value-leaves-a-scratch-register-only-around-a-call). It applies when the uses and writes the register
saves in the loop weigh more than the moves on its edges (each weighed as 32 to the power of the loops that hold
it), and not to a decimal or to a value live across a vector loop. A counter of an outer loop read in an inner
loop full of other values then costs one load at the inner loop's entry instead of one per use in each pass.
When the deepest loop does not pay or has no register free, each shallower loop that holds a use is tried in turn,
from the deepest to the outermost, so a value read in an outer loop but not in its inner one still gets a register
in the outer loop. One walk over the value's blocks and the edges between them finds what it would save at every
depth, so nested loops cost no walk each (mortaro/spite#1370).

**When it does not apply:** a build that swaps code (`--hot-reload`, `--repl`, `--repl-port`) or holds its
functions (every development build), which splits no value: every value lives in its own slot, and neither this nor [a value
that leaves a scratch register around a call](#a-value-leaves-a-scratch-register-only-around-a-call) runs (D3746).
Such a build also runs no low pass at all ([architecture.md](architecture.md#the-low-passes-in-order)).

**What a program can observe:** only the time; a crash report reads each number from where it lives in the block
the check was in.

## A value takes a register only in the loops that use it

A total that one loop adds to often lives on through others, until it is printed. Asked for a register over all of them, it found none, since one of the
others was full or called a function, and then its loop loaded and stored it in every pass:

```gdscript piece
var total: Long = 0
var index = 0
while index < calls {
    total = total + shelf.read_at(index % item_count)
    index = index + 1
}
console.print("held {total}", some_text())
```

When the [loops of a depth](#a-value-spilled-outside-a-loop-lives-in-a-register-inside-it) together have no register free, the allocator asks for a register
over those alone that read or write the value, and then over the one that does so most. In every other loop the value stays in its slot.

- **When it applies:** to a value that no depth gave a register, where the loops that use it save more than the moves at their edges cost.
- **When it does not:** the same as for a split by depth: not for a decimal without a free register, not across a vector loop, and not in a build
  that swaps code or holds its functions.
- **What a program can observe:** only the time.

Lives in `generators/x64/used_loops.spite`. Checked by `test_a_total_keeps_its_register_in_the_loop_that_adds_to_it`.

## A value that barely uses a loop gives its register to one that does

A value that holds a kept register for its whole life, read once on the way into a hot loop and once after it,
keeps the register through the loop's body, where a value the loop reads every pass then lives in its frame slot.
When a spilled value is [split by loop depth](#a-value-spilled-outside-a-loop-lives-in-a-register-inside-it) and
no register is free over the blocks it would keep, one value alone in its way on a kept register is split instead:
it gives up the register in those blocks (stored on the way in, loaded on the way out) and the spilled value takes
it there, when what the spilled value's uses save, less its moves, weighs more than the holder's uses in those
blocks and its moves (each weighed as 32 to the power of the loops that hold it). Not for a parameter, a decimal, a
value already split, one that took its operand's register, or one live across a vector loop; on each edge the
stores come before the loads, so the two never overwrite each other.

**What a program can observe:** only the time.

## A stretch is looked up, not walked to

Whether a register is free for a value is asked of every value the register already holds: do their stretches of life
meet. A value that lives through a long function has as many stretches as it has gaps, and the value being placed
usually starts near the end of them. The allocator looks up the first stretch that reaches the new value by halving
(`generators/x64/intervals.spite`, `first_reaching`), since stretches are kept in order, and compares from there; it
used to walk to it from the start of the function each time (mortaro/spite#1160).

Most values never ask the others at all. Each register keeps one bit per position of the function, set once a value
that lives there is given the register (`generators/x64/held_positions.spite`). When no bit is set where the new value
lives, the register is free. When one is, the value that was in the way the last time is asked first, and only then
the others, the latest first, since a value starts where the ones just placed live. When a value gives its register
up, or keeps only a part of its stretches, the bits of that register are made again from the values it still holds. A
set bit alone never refuses a register, so the answer is the same as asking every value. In the same way the values a
register holds are only read through when one of them has ended. Checked by
`tests/compiling/a_large_function_takes_the_work_its_size_asks`.

## How deep a block lies is how many loops hold it

A use weighs 32 times as much in each loop around it, so the allocator counts for every block the loops that hold it: the blocks from which a loop's first
block is reached again, where every path into the loop passes that first block.

It used to count each jump to a block written earlier. But what rarely runs is written after the function and jumps back into it, so every block between counted
as one loop deeper. A long function that prints a few lines had straight code "30 loops deep", and there its real loops weighed no more than the code beside
them. So a running total lost its register to a value used once (mortaro/spite#144).

- **When it applies:** to every function with a loop or with code that is written apart.
- **What a program can observe:** only time.

Lives in `generators/x64/loop_depths.spite`. Checked by `test_a_total_keeps_its_register_in_the_loop_that_adds_to_it`.

## A set of blocks is a mark on each

To see what it would save to hold a value in a register in some blocks and in its slot in the others, the allocator asks for every block of the value which of the
two it is. Each block has a number (`generators/x64/marked_blocks.spite`), and a set is the blocks with the newest one: a new set is a new number, with nothing to
make and nothing to let go of. A list searched for every block took the square of the blocks, and a dictionary made for every question took a third of the time.

The blocks of a value stand in its list once each, in the order of the layout. Only a parameter's first block stands there twice, so the one comparison of
`is_the_first_again` is enough to count each once.

## A holder that would lose too much is left at once

A value without a register asks those that have one whether they [would give it up](#a-value-that-barely-uses-a-loop-gives-its-register-to-one-that-does) in
the blocks it wants. One agrees only when it loses less than the other gains. What it loses only grows with each block that is added, so the adding ends as soon as it
reaches the gain (`Splits.gave_way`). In a function of some thousand blocks nearly every holder is left after a few, where each was added up to its last block,
for every value, every loop depth and every register.

## A result takes the register of the operand it ends

A copy, a whole-number arithmetic other than a division, or a decimal arithmetic, that writes a register written
only there and reads, as its left operand, a value whose life ends at that instruction (nothing reads it after, on
any path), takes that operand's register when nothing else holding the register is live with it. The operation is
then made in place (`subss xmm6, xmm3` instead of `movaps xmm7, xmm6` and `subss xmm7, xmm3`, `add rbx, 1` instead
of a move first, a copy that is no instruction at all), and one register fewer is live at that point.

A register written in several places (a variable whose writes stayed one value) gets the same hint from one of its
writes: the first, in the layout, whose left operand's life ends there and does not go on into another block. The
allocator still gives the register one place for its whole life, so the hint holds only when that place is free
wherever the register lives and the operand is not live with it anywhere else; the representation is not changed,
so the passes that need a register written once still see each register as it was. It does not
apply to an operand that is a constant, an operand split between a register and its slot, a value and an operand of
different kinds (a decimal and a whole number), or a scratch register over a stretch that calls. A checked
arithmetic made in place that overflows takes its operand back before the crash report reads it, as it did when
the two were one value.

**What a program can observe:** only the time.

## Each write of a variable is a value of its own

In the cleaning, once copies are [read through](#a-copy-is-read-through-wherever-it-still-holds) and a
`Float`'s narrowing masks are gone, every register a function writes more than once is renamed: each write makes a register
of its own, and where paths that hold different ones meet, a join at the head of the block picks the one of the
path taken (the static single assignment form, joins placed on the dominance frontiers where the variable is
still read). A join then becomes copies at the end of each block that leads into it, before its jump or branch: a copy
there is dead on the branch's other side, which no read of the join's register is reached through. A block of
their own on the edge, where [the allocator's split moves](#a-value-leaves-a-scratch-register-only-around-a-call)
go, would be laid after the last block and jump back, which the passes after it read as a loop. Last, each copy whose two sides are never live at the same
point (in a block, a value read for the last time where another is written does not meet it) makes them one
register again, and the registers left are numbered from the parameters up.

A variable is then as many registers as it has separate lives: `var line = first` read in one place and
`line = second` read in another, with nothing reading the first after the second is written, are two values the
allocator places apart, so one can live in a register while the other is spilled, or each can take the register
free where it lives. A loop's counter, written before the loop and at its end and read in it, joins at the loop's
head and is one register again, as before.

It leaves out a function that waits (its values live in its frame), one with a vector loop, and a register some path
reads before anything writes it.

**What a program can observe:** only the time. Tested by `a_variable_changed_on_some_ways_is_moved_nowhere`.

## A join's copies go before the comparison its branch reads

A block that ends in a branch on a comparison made just before it (`index < limit`, then `if` on its answer) gets the
copies of the joins it leads into before that comparison, not between it and the branch, when no copy writes what
the comparison reads or reads what it writes. The comparison then stays beside its branch, so the two are one
compare and jump: a copy in between made the comparison's answer a register of its own, written with `setl` and
`movzx` on every pass of a loop and holding a register through it.

**What a program can observe:** only the time. Tested by `a_variable_changed_on_some_ways_is_moved_nowhere`. No program
is known whose copies have to stay after the comparison: the rule for them is a guard (mortaro/spite#1735).

## A copy's two sides share a register while they hold one value

Two registers a copy joins are made one even when both are live after the copy, as long as their lives only ever meet
from a copy of one to the other: from there on they hold one value until either is written again, so one register serves
both. A loop's sum (`sum = sum + index % 7`) is a new register at the addition, copied back to the loop's register
at the end of each pass and read once more after the loop; with the copy before the loop's branch both sides were
live after it, so the sum lived in two registers and was moved on every pass. Now the addition writes the loop's
register in place, as it did before every write became a value of its own.

A value that only a rare way reads again is the other case. A loop that appends to a list and notes some items in a
`Dictionary` holds the dictionary's parts (`_slots`, `_keys`, `_values`, `_shift`) in registers, and reads them again only where the
list had to grow. Each part was copied to a second register before the append and back after it, on every pass. The two copies are the only places
where the two registers meet, so they are one, and the way that runs nearly always moves nothing.

It runs once, after every other pass has shaped the function and just before the last liveness, so the proofs and
passes that need a register written once (the ranges that drop an overflow check, the placement of objects) still
see the registers apart. Two registers that are both live where a block begins stay two, because no copy stands there that says
they are equal, and so do two that meet at any other write.

**What a program can observe:** only the time. Tested by `a_growing_list_moves_nothing_that_only_its_growth_reads`.

## A read of the program's data is one instruction

A 64-bit load from the start of a piece of the program's data (a singleton's slot), whose address is made just
before it and read nowhere else, is one `mov` relative to the instruction (`mov rbx, [rip+...]`), or one `movsd`
into a decimal register, instead of a `lea` of the address into a register and a load through it.

**What a program can observe:** only the time.

## A value read from a singleton that never changes is read again rather than spilled

A value loaded from a singleton's slot that nothing changes once the singleton is made (a singleton [the entry class
makes](#a-singleton-the-entry-class-makes-is-never-tested-again) or one made before a loop, read after it is made) costs nothing to read again: reading it
from the data is one instruction, the same as reading a frame slot. When the allocator has to spill a value, such a
value weighs only its load, so it goes before any value whose reads would each become a load of its slot. A value
spilled this way is never stored: its load is not made where it is written, and each read reads the data again (on a
path into a block where it has a register, the register is loaded from the data rather than the slot).

**What a program can observe:** only the time; a crash report reads such a value from the data.

## A decimal leaves its register only where it must

A decimal no decimal register is free for over its whole life is split as a whole number is: it lives in a
decimal register in every block where none of its stretches calls and in its frame slot where one does ([around
its calls](#a-value-leaves-a-scratch-register-only-around-a-call)), or in a decimal register in its deepest loop and
its slot outside ([by loop depth](#a-value-spilled-outside-a-loop-lives-in-a-register-inside-it)), when what the
register saves outweighs the moves. A register `xmm6` to `xmm15`, which a call keeps, may hold it over stretches
that call; `xmm3` to `xmm5` only over stretches that do not. On an edge where its homes differ it moves through
`rax` (`movd`/`movq` and a store, or a load and `movd`/`movq`), the stores of the edge before its loads. Not for a
decimal live across a vector loop.

**What a program can observe:** only the time.

## A decimal constant gives up its register to a value

A decimal constant (`0.001`, a `Vector3`'s `1.0`) lives in a decimal register like any decimal. When a value needs a
decimal register and none is free, a constant whose register is held across that value's life gives it up: every
read of the constant then loads it from the executable's data into a scratch register (`movss`, `movsd`) right before
the instruction that reads it, which costs one instruction off the value's chain, where the value would otherwise
be moved out to a general register and back on every use.

## A decimal lives in a decimal register

A `Float` or `Double` value of a function that does not wait lives in one of the processor's decimal registers
(`xmm3` to `xmm15`) when every instruction that writes it and every one that reads it is decimal maths, a decimal
comparison or conversion, a copy, a constant, a load, a store, a call's argument or answer, or a return (a
parameter too: it is moved into its decimal register as the function starts). Decimal
maths then works on those registers directly (`addss xmm6, xmm7`), with no move through a whole-number register
on either side. `xmm3` to `xmm5` hold a value whose interval holds no call (nor anything that may call); `xmm6` to
`xmm15`, which the Windows x64 calling convention keeps across calls, are saved whole (16 bytes) in the frame by a
function that uses them and restored at each return. A value used anywhere else (a parameter, an operand of
whole-number maths or of an address, a branch's condition) keeps a whole-number register or its frame slot; a value
read where a whole number is needed (a store, an argument) is moved there at that point. A decimal left over when
the decimal registers run out keeps its frame slot, never a whole-number register that whole numbers would need:
decimal maths reads it straight from the slot (`movss xmm0, [rbp-40]`) and a `Double` is written straight back, one
instruction each way instead of two through `rax` (a `Float` is still written through `rax`, so the slot's high half
stays zero for whatever reads it whole).

A decimal constant read only by decimal maths is a value of its own in a decimal register rather than an immediate
moved in at each use, and [a loop](#what-a-loop-does-not-change-is-computed-before-it) makes it once, before it
starts. A decimal comparison read only by the branch after it is the branch: `ucomiss` and a jump on its flags. For
`<`, `<=`, `>` and `>=` that is one jump (a comparison with a NaN is false on either side, as unordered compares jump
neither `ja` nor `jae`); `==` and `!=` jump on the parity flag first, to the false side for `==` and to the true side
for `!=` (a NaN equals nothing, itself included), then on the zero flag, so they make no answer either.

```gdscript piece
func scaled_sum(values: List<Float>, shift: Float): Float {
    var total = 0.0
    var index = 0
    while index < values.count {
        total = total + (values[index] + shift) * 1.5 + 0.25
        index = index + 1
    }
    return total
}
```

`total` lives in a decimal register for the whole loop: each pass is two additions and a multiplication on decimal
registers, and the item is moved in once.

**What a program can observe:** nothing but time; a crash report reads a decimal from wherever it lives.

## A decimal operation on constants is its answer

A decimal arithmetic or comparison both of whose operands are constants (each register written once) is replaced by
its answer in the folding the cleaning runs, wherever it stands: a `Float` or `Double` worked out from known values
inside a loop, which the evaluation at the start does not reach, is one constant before the loop instead of an
operation on every pass. The answer is computed as the evaluation computes it, at the operation's width; an
operation whose answer would be `NaN`, a division by zero or the square root of a negative number is left for the
run.

**What a program can observe:** only the time.

## A decimal constant is read from the program's data

A decimal constant moved into a decimal register is one `movss` (or `movsd`) from a copy of its bits in the program's
data, read relative to the instruction, instead of a 64-bit immediate moved into `rax` and then into the register;
the program keeps one copy of each constant. Zero (`0.0`, all bits clear) is no read at all: `xorps` clears the
register, which the processor does without waiting on what the register held.

**What a program can observe:** only the time.

## A decimal is read and written straight from memory

A load whose value lives in a decimal register is one `movss` (or `movsd`) from memory into that register, and a
store of a value in a decimal register is one `movss` (or `movsd`) into memory, instead of a move through `rax` and
a `movd` on the way. It applies to a 32-bit load into a `Float`, a 64-bit load into either, a 32-bit store of
either (the low 32 bits) and a 64-bit store of a `Double`, which are exactly the bits the move through `rax` gave;
a byte-swapped load or store still passes through `rax`. In `particles` each attribute read and written in a pass
is one instruction instead of two, and the value never crosses between the two register files.

**What a program can observe:** only the time.

## A test a dominating test already made is not made again

A branch on a comparison of two registers each written once (or a parameter), whose writes come before an earlier
branch that compared the same two registers the same way or the opposite way, is decided while compiling when
every path to it went through one side of that earlier branch: the block that side enters has no other way in and
dominates the later branch. The later branch becomes a jump to the side the earlier answer gives (`<` true means
`>=` false), and the comparison is left unread and goes.

```gdscript piece
func read_twice(values: List<Integer>, at: Integer): Integer {
    crash values[at]
    return values[at] * 2
}
```

The read in the `return` tests `at` against the count again only if the count was read again in between; when it is
the same register (nothing wrote the list), the second test is the first one's answer and is not made.

A comparison made in another block than its branch, one that dominates the branch (its answer kept in a register
written once), decides the branch itself: the branch becomes a jump to the side the earlier answer gives, and the
comparison is left for its other readers. The comparisons that decide are the same.

A decimal comparison is answered by the same comparison of the same two decimals (the same width), on either side.
Only `==` and `!=` are each other's opposite for decimals: a `NaN` makes `<` and `>=` both false, so the false side
of `x < y` says nothing of a later `x >= y`.

A register written more than once, such as a loop's counter, counts too when the earlier comparison is made in the
block of its own branch and nothing writes the register on any way from there to the later comparison. So a function
copied into a loop does not repeat the loop's own test:

```gdscript piece
while index < limit {
    total = total + weight_below(index, limit)
    index = index + 1
}
```

where `weight_below` begins with `if index >= limit`. That test is made once a pass, and what stood behind it is gone
from the program. A loop that raises `index` before the call keeps both. The two tests often name the same registers
only after the last copies are merged, so the question is asked once more there.

It does not apply to a function of more than 2000 blocks.

**What a program can observe:** only the time; the crash the first test makes is the same.

The proof is [in proofs.md](proofs.md#a-test-a-dominating-test-already-made-is-answered).

## A bound a signed test already proved is not tested again

A read or write of a list's item tests its index against the count unsigned (`index < count` with both read as
unsigned, so a negative index fails too). When that test comes on the true side of a signed `index < count` of the
same two values (the loop's own test, `while index < values.count`), with nothing writing either value in between,
and the index is never negative, the test is always true and is left out: the read goes straight to the item. The
index is never negative when every write of it is a constant of zero or more, a copy of such a value, or the sum of
two such values that cannot wrap (checked, or proven not to overflow; the library's wrapping sums do not count). A
signed `index >= 0` or `index < 0` of such an index is decided too (a `List.set_at`'s own check). The same holds
after an unsigned test of the same two values that already passed: the true side of an unsigned `index < count`, or
the false side of an unsigned `index >= count` (the test a `crash values[pick]` makes before the read it proves),
whatever the sign of the index, so `crash values[pick]` then `values[pick]` tests the index once, also when the
branch reads that test's answer compared with zero. A read `values[at + k]` is proven the same way by a test of
`at + m` against the count, `k <= m`, with `at` never negative and not written in between: in
`while at + 2 < values.count`, `values[at]`, `values[at + 1]` and `values[at + 2]` are read with no test.

The tests are looked for twice in each round of cleaning: once early, and once more after the loop's invariant loads
have moved out of it and equal loads have been merged, since a loop's count read in its test and again in the read
(`bucket.count` and `bucket[at]`) are two loads until then.

```gdscript piece
func add_up(values: List<Float>): Float {
    var total = 0.0
    var index = 0
    while index < values.count {
        total = total + values[index] * 2.0
        index = index + 1
    }
    return total
}
```

`values[index]` compiles to the load alone: the loop's test already proved the index is inside the list.

**What a program can observe:** nothing but time; an index the tests cannot prove is still tested and still halts
with the same report.

## A second list in a counted loop is tested before the loop

```gdscript piece
func weighed(values: List<Integer>, weights: List<Integer>): Integer {
    var total = 0
    var index = 0
    while index < values.count {
        crash weights[index] != null
        total = total + values[index] * weights[index]
        index = index + 1
    }
    return total
}
```

The loop asks once, before it starts, which of the two lists is shorter, and runs to that count. Each pass then has one test, the loop's own, instead of
two. When the loop reaches the count of the shorter list, it asks its written condition. If `values` goes on, the pass begins with its
`crash`, which stops the program as before; if not, the loop is over ([the proof](proofs.md#one-limit-stands-for-the-counts-of-several-lists)).

It works for any number of lists, and for a `fallback` as well as a `crash`, when the tests stand at the beginning of the pass. A loop that
[runs in lanes](#a-counted-loop-over-numbers-runs-eight-at-a-time) already tested its lists before it started.

The limit takes a register for the whole loop: the one of a count that the loop now reads nowhere. When the loop needs both counts for something else, it
keeps its tests unless a register is free: eight values at the same time are as many as every system has, and five when the loop calls a function.

**What a program can observe:** nothing but time. The first missing item stops the program in the same pass, after the same work, with the same report.

## An attribute a loop only reads is read before it

[What a loop does not change](#what-a-loop-does-not-change-is-computed-before-it) moves a load without a region out
of a loop only when nothing in the loop writes memory. A load with a
[region](#an-attribute-a-loop-updates-lives-in-a-register-until-the-loop-ends) moves when every write in the loop is
a store with a region and none of them is to the load's own region: two regions never share memory, so a loop whose
only writes are items of numbers (`into[index] = from[index] * 1.5 + offset`) still reads its lists' counts and
storages once, before it starts.

A loop that calls functions follows the same rule: such a load moves when
[none of the calls may write it](proofs.md#a-loop-keeps-what-its-calls-cannot-write).

Such a load moves from any block that every pass runs through (one that dominates the jump back), not only the
loop's first block, when nothing in the loop tests the object it reads from: the object then holds the same value,
and is valid, on every path into the loop, so reading it a pass early cannot fail where the loop would not have. A
loop that tests the object (`if holder != null`, a `crash` on it) keeps the load where it is.

An item of a list leaves the loop only from its first block, the one that runs whenever the block before the loop
does. Anywhere else the loop's own condition may be what keeps the index in range:
`while at < cells.count and index < limit` never reads `cells[at]` when `at` is too large, so nothing may read it
before the loop either.

In a program with a foreign callback or with started work beside a helper thread, a region that such work may write
keeps its load in the loop, whatever the loop writes: a loop waiting for another thread (`while meter.counted() < 1000`)
must see each new value ([the proof](proofs.md#a-value-no-other-thread-writes-leaves-its-loop)). The threads the compiler
starts by itself write nothing another thread reads, so they keep no load in a loop.

**What a program can observe:** nothing but time.

## A load the settled bounds free leaves its loop

After the last copies are merged the bounds are settled once more
([a test a dominating test already made](#a-test-a-dominating-test-already-made-is-not-made-again)). A test that goes
there takes the branch behind it along, and with it often the only write or call of the loop. So what a loop does not
change is looked for once more right after it (`loop_invariants/settled_loads.spite`), by the same rules, for loads
only: a constant or a sum that left its loop this late would hold a register that is given out already. Only a function
that just lost a branch is looked at (`LowFunction.has_lost_a_branch`).

```gdscript piece
while index < cells.count {
    total = total + weight_of(index)
    index = index + 1
}
```

With a `weight_of` that begins with `fallback index >= 0 and index < cells.count`, the record of the fallback keeps the
count and the storage of `cells` inside until its branch is gone. After it both are read before the loop.

**What a program can observe:** nothing but time.

Measured (#146) building the compiler: 15 more loads leave their loops in 6 functions, beside the 51 703 that had left
before. Together with the other work on loops and shared tests (#139, #148, #401) its code is 0.7 MB smaller. The time of
one whole build says nothing about a change this small: the same compiler took 1 190 and then 1 300 s of processor time
for the same source. Twenty builds of a small program by each compiler, taken in turns, do: 3.8 s against 4.0 s in the
middle.

## Loops and functions start on a 16-byte boundary

The generator pads with no-operation instructions (of up to eight bytes each) so that every function starts at an
address that is a multiple of 16, and every block a later block jumps back to (a loop's head) at a multiple of 32,
the width the processor fetches each cycle: a loop's first 32 bytes are one fetch, whatever comes before it. A loop's body is then
fetched and decoded the same way whatever code comes before it, so a change elsewhere in a program no longer moves
a hot loop across a fetch boundary and changes its time. The padding before a loop head runs once each time the loop
is entered from above. **What a program can observe:** the time, and an executable a few bytes larger per loop.

## A loop tests its condition at the bottom

A loop's head that only works out its test (up to seven comparisons, loads, copies, constants and sums that cannot
halt, then the branch) is written a second time
at the end of each block that jumps back to it, so a pass ends with the test and a jump straight to the body instead
of a jump to the head and the test there: one taken jump per pass instead of two. The copy is made only where no
value changes its register on the way into the head or out of it, and the head itself is still there for the first
pass.

    var index = 0
    while index < count {
        total = total + index
        index = index + 1
    }

ends each pass with `cmp index, count` and a `jl` back to the sum. **When it does not apply:** a head with a call,
a division or a sum that may halt, whose own cost is far above one jump, or a head that moves a value between registers
on its edges still jumps back to the test at the top.
The block written right after such a head and entered from it (the body the copied test jumps back to) starts on a
16-byte boundary, as the head starts on a 32-byte one, so the jump that closes each pass lands at the start of a
fetch block; the padding runs once, on the way in from the head.
**What a program can observe:** the time, and an executable a few bytes larger per loop.

## A small hot loop begins on a cache line

A loop runs up to 18 % slower only because of where it lands in memory: the same bytes of `compared_set_keeps_its_index`'s
loop take 325 ms when they begin a 64-byte line and 378 ms when they begin in the middle of one, and any change to the
code in front of the loop can move it there. So in a release build the code that a small hot loop repeats begins on a
64-byte line: the head, or for [a loop that tests at the bottom](#a-loop-tests-its-condition-at-the-bottom) the block
after it, which the copied test jumps back to.

```gdscript piece
var total = 0
var value = 1
var round = 0
while round < rounds {
    value = value * 7 % 1013
    if value % 3 == 0 {
        total = total + value
    }
    round = round + 1
}
```

Such a loop is innermost (no other loop head lies between its head and its last jump back), its head is not
[rare](#what-rarely-runs-is-written-after-the-function), it calls nothing in the blocks that are not rare, and
those blocks hold at most 24 low instructions. A loop with a call spends its time in the call, and a large loop spans
several lines wherever it begins. The padding in front of the line is jumped over when it is longer than one no-op of
8 bytes, so the way into the loop runs a 2-byte jump instead of up to 63 bytes of no-ops
(`Encoder.place_on_a_line`, `BlockAnalysis.find_the_hot_loop_starts`). The places count from the start of the code,
which begins on a page in both executables, so Windows and Linux follow one rule.

**When it does not apply:** a development build (`Allocation.OwnSlots` asks for no alignment), every other loop, which
keeps its head on 32 bytes, a loop in a function [only a stop reaches](proofs.md#a-function-only-a-stop-reaches-is-written-small),
such as the crash report's and the parts of a function that only lead to a stop, which run at most once, and code outside
functions, such as the slow halves and what a reload writes. Leaving out what only a crash runs takes the cost from about
1.1 % of a small program's code to 0.3 %.
**What a program can observe:** the time, and a larger executable: at most 63 bytes for each such loop.
`tests/optimizing/a_small_hot_loop_begins_on_a_cache_line` and `a_loop_only_a_crash_runs_keeps_its_place` read their own machine code.

## A block that only stops the program is written after the function

The generator lays the blocks out along the likely path (see [Blocks are laid out along the likely
path](#blocks-are-laid-out-along-the-likely-path)), and a block that can only stop the program (the call to a
crash's cold report and the stop after it) is never on it: when one side of a branch is such a block, the other side
is written next, and every such block is written after all the others. The test that guards it is one branch that
is not taken while the program runs on.

    func round_total(values: List<Integer>, picks: List<Integer>, round: Integer): Long {
        var total: Long = 0
        var index = 0
        while index < picks.count {
            var pick = picks[index] + round
            crash values[pick]
            total = total + values[pick]
            index = index + 1
        }
        return total
    }

runs its loop as one straight run with the bound test of `values[pick]` jumping out to the report. **What a program
can observe:** nothing but time.

## What only a crash runs is written small

A crash report is a fixed part of every program. It runs at most once, just before the program ends, so its time doesn't count
and its size does. A function that [only a stop reaches](proofs.md#a-function-only-a-stop-reaches-is-written-small) is
built for size:

- a [short loop on a known count](#short-loops-on-known-counts-are-unrolled) stays a loop, so `append("stack-overflow")`
  doesn't become fourteen copies of the code that adds one letter;
- a call is only replaced by the function's code where that makes the program no longer, or where it's the only call.
- the overflow checks of the library's own code in such a function share one stop, which names the function. A check of
  the program's own code keeps its stop, with the numbers and the line, also in a function only a `crash` calls.

```gdscript piece
func open_the_door(key: Integer) {
    crash key == 7
}
```

The text that says what `key` was is put together by such functions. **What a program can observe:** nothing but the size of
its file. The report has the same words. **When it does not apply:** a function that the program also calls while it runs,
such as `List.append`, is built once, for speed. A development build runs no pass over the lowered program.

**Checked by:** tests/optimizing/the_code_of_a_crash_is_small.

## What rarely runs is written after the function

The processor's fastest memory for code is small and holds whole lines of 64 bytes. Code that almost never runs, in the
middle of code that always does, fills lines the program then has to fetch again. So a last pass over the lowered
program (`low_optimization_passes/rare_blocks`) marks the blocks that rarely run, and the generator writes them after
the function's other blocks. What runs again and again lies together, and the way from one block to the next is no jump.

The pass decides from the code alone. A block is rare when it can only be reached through one of these:

- **A stop.** Every block from which all ways lead to the end of the program, not only the one that ends it.
- **A list, a text or a buffer out of room.** The arm taken when the count passes `_capacity` or `reserved_bytes`, if it makes
  the room bigger.
- **The first use of something made late:** the call that makes a [singleton](#a-singleton-the-entry-class-makes-is-never-tested-again), or an attribute that is
  `null` and is filled in that arm.
- **A wait:** the arm that pauses because another thread holds a lock.
- **A missing value that ends the function.** `fallback parcel` answers at once when `parcel` is `null`. This counts only
  when the arm does nothing but answer and the function itself ends there: once the function is [inlined](#small-functions-are-inlined) and its `null` goes on in the caller, as in a
  loop that skips what it doesn't find, it's ordinary code and stays where it is. A block that has just set the value to
  `null` may jump to that arm without testing it again. Such a jump is one more way to the missing value, so the arm stays
  rare.

```gdscript piece
func add(number: Integer) {
    numbers.append(number)
    sum = sum + number
}
```

is a test of the room, the store, and the sum, one after the other. Making the list bigger comes after the function's
return, and jumps back to the store.

**What stays the same:** every value's register and the function's frame, which are given out before the order is chosen. A
function is still one stretch of code, so a crash report, the unwind tables, the `.functions` map and a debugger find every
address as before. A loop inside a rare arm still starts on its 32-byte boundary; a jump back from a rare arm to the
usual path doesn't make its target a loop's head, so no padding lands there.

**When it does not apply:** a block some other way also reaches stays in place, and so does everything in a function that always ends the program.
Development builds run no pass over the lowered program, so their code keeps its order. `--inspect=low-ir` shows `rarely runs` beside each such block.
**What a program can observe:** nothing but time.

**Why large functions are not cut further** (measured with a simulated 32 KB code cache, D5796): a small program's loop
never misses. The compiler misses 0.55 % of its instructions, spread over 94,600 lines it touches, and those lines are
already two thirds to four fifths full. Even the best order of whole functions, taken from the run itself, would touch 0.4 %
fewer lines; an order the compiler can find from its calls, 0.1 %. What is left is which arms of a large function a run
takes, and the code alone doesn't say that.

The cases where it should help most were written and measured too (D5821). A loop that calls 200 functions in turn, each
with a first setup of 40 lines (`if seen == null { ... }`) and a short usual path, runs 16 % fewer instructions, misses
the code cache 20 % less and reads and writes memory 36 % less when the setup is moved into a function of its own by
hand. Its time improves by only 3 to 4 %, within what the machine varies. The win comes from the frame, not the
layout: the setup's values need kept registers, so each call saves and restores four of them, and the function is too
big to be inlined. Spreading the same functions over 2.6 times as many pages changed no time. A hot loop with such a
setup inside it runs the same either way. An arm that is rare only because of the data, such as a `switch` case the
input seldom takes, was not measured, because the code alone can't show it.

## A jump to a place already written takes two bytes when it is near

x64 has two forms of a jump: a 2-byte one for a place up to 128 bytes back or 127 ahead, and one of 5 bytes (6 for a
conditional one) that reaches anywhere. When the place a jump goes to is already written, as the head of a loop is when its
body jumps back to it, its distance is known while the jump is written, so the encoder picks the short form whenever it
fits (`Encoder.jump_to`, `Encoder.jump_if_to`). Every such jump goes through these two: a block's jump to a block already
written, a loop's way back, the slow half of an allocation going back to the function, and the waiting loops of the
runtime routines, on every system.

```gdscript piece
func sum_to(last: Integer): Integer {
    var sum = 0
    var number = 1
    while number <= last {
        sum = sum + number
        number = number + 1
    }
    return sum
}
```

jumps back to the top of its loop in 2 bytes, where it took 5 or 6.

**What stays the same:** what every program does; development builds take the short form too, since nothing patches a
jump to a place already written. A jump ahead is [the next section](#a-jump-ahead-takes-two-bytes-when-it-lands-near).

## A jump ahead takes two bytes when it lands near

A jump ahead goes to a place that isn't written yet: past the arm of an `if`, to the next `else`, to the stop of a checked
sum. How far that is, nobody knows while the jump is written. So a release build writes a function twice. The first writing
takes the long form for every jump ahead and notes which of them landed at most 127 bytes away. When there is one, the
function's bytes are taken back, with everything noted about them (the calls to fill in, the lines, the call sites), and it
is written again, with the short form for those jumps.

```gdscript piece
func step(kind: Integer) {
    if kind == 0 {
        across = across + 1
    } else if kind == 1 {
        along = along + 1
    }
}
```

takes 2 bytes for each of its jumps, where a conditional one took 6 and a plain one 5.

A shorter jump only brings places closer, except where a loop starts on its 32-byte boundary: the room before it can grow. A
jump that no longer reaches is noted, and the function is written once more with that jump long. After four writings every
jump of the function is long, so the writing always ends. `NearJumps` (`generators/x64/near_jumps.spite`) holds the plan and
`WritingMarks` what is taken back.

The compiler built by itself held 596,000 jumps ahead that landed near in their long form; 5,000 are left, and its code is 1%
smaller (122.0 MB to 120.8 MB). It takes no longer to build itself. The starts of functions and loops, which stand at fixed
distances, take back about half of the bytes the jumps save.

**When it does not apply:** a jump to another function or to a routine of the runtime, the runtime routines themselves, and a
development build, whose code is written once.
**What a program can observe:** a smaller executable, and nothing else
(`tests/bytes/a_jump_ahead_takes_two_bytes_when_it_lands_near`).

## The slow half of an allocation is written after the function

An allocation of a known size and a free are [written in place](#small-blocks-come-from-the-compilers-own-free-lists): a few instructions when the class's list has a block, or
when the freed block is small and the thread's own. The other half, the call to the shared routine, is written after the
function and jumps back, so the usual half ends where the next instruction starts, with no jump over a call. Its
address names the line of the allocation it belongs to. Only the routine can come back without memory, so the test for it, and the
stop that says so, are written there too: a block taken from the class's list is there.

**When it does not apply:** development builds, and builds that count their memory, which call the routine every time.
**What a program can observe:** nothing but time.

## A checked 32-bit sum works in its target's register

A checked 32-bit `+`, `-` (signed or not) or signed `*` is made in 32 bits straight in its target's register, its
overflow (or carry) flag is the check, and a signed result is then sign-extended in place; an unsigned one is
already zero-extended by the 32-bit operation. No scratch register and no move are on the path. When the target's
register held the left operand, the report's path undoes the operation (and extends the operand again) first, so
the report prints the operands as they were.

    var total = 0
    var index = 0
    while index < count {
        total = total + values[index] - index
        index = index + 1
    }

is `add r, value`, `jo`, `movsxd r, r` per operation. Making it in 64 bits and testing the low half beside the
chain instead (an extension, a compare and a jump, off the chain) was measured: it halves the wait in a chain of
sums (`arithmetic_is_checked_in_every_build` 37.8 to 31.1 ms) but costs an instruction more per operation, which
made `a_proven_read_tests_only_its_bounds` 64.5 to 69.9 ms and `singletons_made_on_first_use_never_counted` 11.7 to
13.3, so it is not built. **When it does not apply:** a 32-bit unsigned `*` uses the general form; a product whose
target held its left operand, and a target with no register, are made in a scratch register and moved.
**What a program can observe:** nothing but time.

## A chain of checked sums extends its sign once

```gdscript piece
while index < numbers.count {
    total = total + numbers[index] * 3 - index % steps
    index = index + 1
}
```

A register holds an `Integer` with its sign extended to 64 bits, so a [checked 32-bit sum](#a-checked-32-bit-sum-works-in-its-targets-register) is followed
by a `movsxd`, and the next sum waits for it. Another checked 32-bit sum only reads the low half, though. Here the extension is left out after the
product, the addition and the subtraction, and `total` is extended once, behind the loop, where it is read whole again. A chain then waits one cycle for
each sum instead of two.

- **When it applies:** in a function, or in one loop of it, to a register whose every read there is by a checked signed 32-bit `+`, `-` or `*` or is a store of 32
  bits, and that holds nothing but numbers of 32 bits anywhere in the function. Behind the loop it is extended at the start of each block that still reads it.
- **When it does not:** a number that the loop also compares, uses as an index, widens to a `Long` or hands to a call; a parameter, since nothing here says
  that it is an `Integer`; a function of more than 400 blocks; a development build.

Lives in `low_optimization_passes/narrow_sums`, which marks the instructions, and the generator (`arithmetic.spite`). A sum that does not fit still stops at its own line with
the same two numbers: the path to the report extends what it shows (`cold_stops.spite`).
**What a program can observe:** only time. Checked by `tests/optimizing/a_chain_of_checked_sums_extends_once` and
`tests/optimizing/a_chain_of_checked_sums_stops_as_before`.

## Constants are immediates, and a compare is the branch

A register written once by a constant (and that is not a parameter) is never written: each use is the constant
itself, as an immediate operand (`add r, 7`, `cmp r, 300000000`, `mov dword [r + 4], 1`) or loaded into the
register that needs it. A comparison read only by the branch right after it is no value at all: the compare sets
the flags and the branch jumps on them; a branch on a comparison made just before it (with only plain copies in
between) also jumps on the flags. A comparison with zero is a `test`.

## An address sum is the addressing mode

A load or store whose address is a sum written only for it in the same block (`base + constant`,
`base + index`, or `base + index * 1, 2, 4 or 8` with the product written only for the sum) uses the x64
addressing mode instead: `movsxd r, dword [base + index*4 + 16]`, and the sum and the product are not computed.

## Dividing by a constant is a multiplication

A division or remainder by a constant that is neither 0 nor -1 drops the checks for both, which cannot fail. By a
power of two up to 2^30 it is a shift (signed: with the rounding toward zero that `/` has) or a mask; signed, by any
other divisor from 3 to 2^31 - 1, it is a multiplication by a magic number worked out while compiling, a shift and a
sign correction. A signed divisor from -2^31 + 1 to -2 divides by its size and negates the quotient (the remainder
is the same, since it takes the sign of what is divided). An unsigned number of 32 bits or fewer divided by any
other constant from 3 to 2^31 - 1 is multiplied by `2^63 / divisor + 1` worked out while compiling, keeping the top
of the 128-bit product: exact for every such number. An unsigned 64-bit number divided by a constant `d` from 3 to
2^63 - 1 that is not a power of two is multiplied by `m = 2^(64 + l) / d - 2^64 + 1`, where `2^l` is the power of two
just above `d` (worked out while compiling, by long division on two 32-bit halves so no step overflows): the top of the
product is `t`, and the quotient is `(t + (x - t) / 2) / 2^(l - 1)`, two shifts, an addition and a subtraction, exact
for every 64-bit `x` (the remainder is `x - quotient * d`); by a power of two above 2^30 it is a shift or a mask; by a
constant of 2^63 or more (written as a negative `Long`) the quotient is `x >= d`, one comparison, and the remainder
`x` less `d` when it is. A multiplication by a power of two that is not checked is a shift.

```gdscript piece
func Sums(): Long {
    var total: Long = 0
    var index: Long = 0
    while index < 1000 {
        total = total + index % 7
        index = index + 1
    }
    return total
}
```

`index % 7` is no `idiv`: a multiplication, two shifts, two additions and a subtraction.

## A number between 0 and a bound is asked once

`var byte: Byte? = number` asks whether the number lies between 0 and 255. Seen without its sign, every number below 0 is larger than any
bound, so `number <= 255` without the sign asks both at once: one comparison and one jump, where two comparisons, their answers and a test of both
stood. The lowering writes it so (`lowering/conversions.spite`, `fits_the_range`).

```gdscript piece
func byte_of(number: Integer): Byte {
    var byte: Byte? = number
    fallback byte != null
    return byte
}
```

It does not apply to a type that reaches below 0 (`Tiny`, `Short`), to a number without a sign, which is asked once anyway, or to a decimal. What a
program can observe: nothing but time. Tested by `a_number_between_0_and_a_bound_is_asked_once`.

## A number never negative divided by a power of two is a shift

A signed division by a power of two must round toward zero, so a shift alone is wrong for a negative number: the
generator writes four instructions where the sign is not known (and a real division for 2^31 and above). Where
[the range of a register](proofs.md#the-range-of-a-register) proves the number divided is never negative, the
pass `power_divisions` writes the division as one shift right and the remainder as one `and` with the power less
one, for every power from 2 to 2^62, with no check (neither can fail).

```gdscript piece
func half_of(value: Float): UnsignedShort {
    return value.to_half_precision()
}
```

`to_half_precision` takes the float's bits apart with `/` and `%` by powers of two: the bits of a `Float` are
never negative, and the parts are tested against their ranges before the later divisions, so each one is a shift
or a mask, and `pattern / 2147483648` is a shift instead of a 64-bit `idiv`.

When it does not apply: a number whose bounds are not known where it is divided (a parameter no test bounds, a
`Long` loaded from memory, a difference the bounds cannot keep above zero), or a power above 2^62. What a program can observe:
nothing but time (`tests/programs/divisions_by_powers` pins the answers, negative numbers' among them).

## A division and a remainder of the same two numbers are one division

The processor's `div` and `idiv` answer the quotient and the remainder together. A division followed at once by the
remainder of the same two numbers (or a remainder followed by the division), of the same width and sign, with a
divisor that is not a constant, is one division: the quotient is written from `rax` and the remainder from `rdx`. A
divisor that is checked is tested for zero once (and, signed, for -1 once: the quotient negated, halting when it does
not fit, and the remainder zero); the division that stops names the one written first, which is the one that would
have stopped first.

```gdscript piece
func digits(value: Integer, base: Integer): Integer {
    crash base > 1
    var rest = value
    var total = 0
    while rest > 0 {
        var digit = rest % base
        rest = rest / base
        total = total + digit
    }
    return total
}
```

`rest % base` and `rest / base` are one `idiv` on each pass. **What a program can observe:** nothing but time.

The two need not be written one after the other: a pass before the generator moves the second of the pair up beside
the first when both are in one block, nothing between them writes either number or the first's target, nothing
between them reads or writes the second's target, and the second cannot halt on its own (it is unchecked, or the
first is checked and halts on the same divisor first). `var digit = rest % base` then `total = total + digit` then
`rest = rest / base` is one division too (SpiteSpec `tests/programs/divisions_apart`). Measured on
`a_proven_divisor_is_not_checked` (`amount / parts + amount % parts`): 56.9 ms to 29.0 ms, against 29.9 ms for naive C.

### A pair in two blocks is one division too

When the first of the pair stands in a block that every way to the second passes through, and each of the two numbers is
written once in the function, both work on the same values (mortaro/spite#149):

```gdscript piece
func shown(seconds: Integer): String {
    var minutes = seconds / 60
    if minutes < 60 {
        var rest = seconds % 60
        return "{minutes}:{rest}"
    }
    return "long"
}
```

`rest` is `seconds - minutes * 60`: a multiplication and a subtraction instead of a second division. It works for
any divisor when the division comes first, since that division has halted already for a divisor that is 0. When the
remainder comes first, only for a constant one: it is worked out from its quotient anyway, which the block below then
reads. A constant power of two is left alone, since its remainder is one mask
(`low_optimization_passes/paired_divisions/blocks_apart.spite`, tests/optimizing/a_division_and_its_rest_in_two_blocks).

## A remainder by a constant after its division is a multiplication back

A division by a constant is a multiplication by its reciprocal and a shift, and so is a remainder, followed by a
multiplication and a subtraction. When a division and a remainder of the same number by the same constant (neither 0
nor -1, so neither can halt) are in one block, moved beside each other as in
[the pair above](#a-division-and-a-remainder-of-the-same-two-numbers-are-one-division), the remainder is computed from
the quotient: `value - quotient * divisor`, one multiplication and one subtraction, neither checked, since the
product is never larger than the value and the difference is the exact remainder.

```gdscript piece
func clock(seconds: Integer): Integer {
    var minutes = seconds / 60
    var rest = seconds % 60
    return minutes * 100 + rest
}
```

`seconds % 60` is `seconds - minutes * 60`. **What a program can observe:** nothing but time (SpiteSpec
`tests/programs/divisions_apart`).

## A proven divisor is not checked

A division or remainder whose divisor's [range](#arithmetic-a-range-proves-is-not-checked) holds neither 0 nor -1
(`crash parts > 0` before `amount / parts`) is lowered unchecked: the generator writes no zero test and no -1 path,
only the division. A division of 32-bit numbers divides in 32 bits (`cdq` and `idiv ecx`), which is faster than the
64-bit `idiv`, whether it is checked or not. A divisor that is an attribute (`self.count`, `config.parts`) tested
not zero is lowered unchecked too, until anything is called, any attribute assigned or a loop's next pass, which
could change it (`crash count > 0` then `total / count`).

What a moron can observe: only time; a divisor the range cannot prove is tested as before and halts with the same
report.

```gdscript piece
func shares(amounts: List<Integer>, parts: Integer): Long {
    crash parts > 0
    var total: Long = 0
    var index = 0
    while index < amounts.count {
        var amount = amounts[index]
        total = total + amount / parts + amount % parts
        index = index + 1
    }
    return total
}
```

## An unchecked 32-bit sum is one instruction

A 32-bit `+` or `-` the compiler has proven cannot overflow (`index = index + 1` under `while index < count`), and a
32-bit bit operation (`&`, `|`, `^`) of signed numbers, is computed in place in its target's register in 64 bits,
with no sign extension after it: a 32-bit number is held sign-extended (or zero-extended, unsigned), and the 64-bit
sum of two such numbers whose true sum fits in 32 bits is already that same extended number, as is any bit operation
of two sign-extended numbers. The library's wrapping sums (`_wrapping_sum`) are left alone, since they may wrap.

**What a program can observe:** nothing but time.

## An unchecked 32-bit operation is one instruction

Every other 32-bit operation without a check (the wrapping sums and products, `&`, `|` and `^` of unsigned numbers, a
shift by a constant below 32) works in 32 bits in its target's register. The processor clears the upper half of a
register it writes 32 bits of, which is how an unsigned number is held, so nothing follows it. A signed one is
sign-extended in place after it. Shifting a signed number right keeps the sign in 64 bits, and needs no extension.

```gdscript piece
func mixed(value: UnsignedInteger, other: UnsignedInteger): UnsignedInteger {
    var sum = value.wrapping_sum(other)
    return sum.bits_exclusive_or(value)
}
```

is one `add` and one `xor`. It took ten instructions while each result was worked out in 64 bits in `rax`, cut down in
`rdx` and moved home. A shift whose count is not a constant, or is 32 and more, is still written that way.

**What a program can observe:** nothing but time (`tests/unused/unsigned_operations_answer_alike_at_every_edge` pins the answers).

## Two shifts that meet are a rotation

`x` shifted right by `n`, joined by `|` or `^` with the same `x` shifted left by the rest of its width, is `x` rotated.
The processor rotates in one instruction, so the pass `rotations` writes the join as one operation, and the two shifts
are gone when nothing else reads them. It holds for unsigned numbers of 32 and 64 bits, when both counts are constants
greater than 0 that add up to the width and both shifts stand in the join's block, which they do once
[small functions are inlined](#small-functions-are-inlined).

```gdscript piece
func rotated(value: UnsignedInteger): UnsignedInteger {
    var right = value.shifted_right(7)
    var left = value.shifted_left(25)
    return right.bits_or(left)
}
```

is one `ror`. SHA-256 rotates nine times for every four bytes it reads.

**What a program can observe:** nothing but time.

## Arithmetic checks cost one jump on the hot path

Checked `+`, `-` and `*` jump on the overflow (or carry, unsigned) flag to the code that writes the report, which
is written after the function's blocks, out of the path that runs. A 64-bit operation works in its target's
register directly, undoing itself in the report's path when it overwrote an operand the report prints; a 32-bit one
works in 32 bits in its target's register and its overflow flag is the check (see [A checked 32-bit sum works
in its target's register](#a-checked-32-bit-sum-works-in-its-targets-register)). A division's zero check jumps out the same way.

## A dictionary hashes a key once, cheaply

The library's `Dictionary` keeps its keys and its values in two lists, in the order the keys were first set, and
over them a table of slots: a power of two of them, each the position of an entry and 32 bits of its key's hash,
never more than half full. Every `get_at`, `set_at`, `contains` and `remove_at` hashes the key once and walks the
slots from the one the hash names; a slot whose hash bits differ is passed without reading its key, so a key is
compared only where its bits already match. Growing the table moves each slot by the bits it keeps, so no key is
hashed again, and an empty dictionary has no table.

A `String` key is hashed by its bytes, eight at a time (one exclusive or and one multiply each, then the bytes
left over), and two keys are compared eight bytes at a time.

```gdscript piece
func count_words(words: List<String>): Dictionary<String, Integer> {
    var counts = Dictionary<String, Integer>()
    var index = 0
    while index < words.count {
        var word = words[index]
        var seen = counts[word]
        if seen != null {
            counts[word] = seen + 1
        } else {
            counts[word] = 1
        }
        index = index + 1
    }
    return counts
}
```

When it applies: every dictionary. When it does not: the work around it; a read written twice
(`if counts[word] { total = total + counts[word] }`) still looks the key up twice. What a moron can observe: the
time, one more allocation for a dictionary's table once it holds a key, and `remove_at`, which takes time in
proportion to the table, as the documentation says. `keys()`, `values()` and `console.debug` answer in insertion order
as before.

## A dictionary keyed by numbers hashes the numbers

A key that is not text (a whole number, a `Boolean`, an enum value, an object) is hashed from its bits by one
multiply by 6364136223846793005, with no `String` made for it: the library's `Dictionary._key_bits(key)` has no
body, and the compiler answers the key's own register, so an object is hashed by its identity. A `Float` or a
`Double` is hashed the same way once `0.0` and `-0.0` are one key and every not-a-number is one key, the first one
stored being the key `keys()` answers. The slot is the top bits of the product, so keys that differ only in their
high bits (addresses, `Long`s) still spread over the table.

```gdscript piece
func squares(): Dictionary<Integer, Integer> {
    var table = Dictionary<Integer, Integer>()
    var index = 0
    while index < 1000 {
        table[index * 7] = index * index
        index = index + 1
    }
    return table
}
```

When it applies: every dictionary whose key is not a `String`. What a moron can observe: nothing but the time.

## A number read from bytes is one load

`Buffer`'s big-endian reads and writes (`read_integer_big_endian_at`, `write_long_big_endian_at` and the rest, of
every width, whole or decimal) are one load or one store of that width with the bytes swapped in the register
(`bswap`, or a rotate by eight for two bytes), as a little-endian one is one load. The library declares
`_read_integer_big_endian_at(at)` and the rest with no body, and the compiler writes each one; nothing is copied to
read a number, where before each read made a `Buffer` of the bytes reversed.

```gdscript piece
func identity_of(record: Buffer, at: Integer): Integer? {
    return record.read_integer_big_endian_at(at)
}
```

When it applies: every big-endian read or write of two bytes or more. When it does not: the public read is still a
call that tests the bounds and answers `null` outside them. What a moron can observe: no allocation for a read,
under `--debug-memory`, and the time.

## A dictionary written out and only read by literal keys is folded

A local made from a dictionary literal whose keys are all text or all whole numbers written out, whose values are
all literals of one kind, and that its function only ever reads with a key written out (`points["gold"]`), is
never made: each read is the value written for that key. The read keeps its type, a `T?`, so
`crash points["gold"]` and `if` narrow it as they would; after the `crash`, the read is the value itself. The
dictionary is built first, as written, and the high pass `high_optimization_passes/folded_dictionaries` takes it
out, so what the program may say is the same with and without it. A test of whether a folded entry is there (the
`crash` above, and the report it would print) is decided there too, so only the branch it takes is left.

```gdscript piece
func points_for(golds: Integer, silvers: Integer): Integer {
    var points = {"gold": 50, "silver": 20}
    crash points["gold"]
    crash points["silver"]
    return golds * points["gold"] + silvers * points["silver"]
}
```

`points_for` makes no dictionary and hashes nothing. A read of a key the literal does not have is known to be
`null` (the proof `literal_dictionaries`), so a `crash` asking it is not `null` is a compile error, and the dictionary of such a read is
kept. When it does not apply: a key or a value that is not a literal (`-5` included), any other mention of the local
(a key in a variable, a write, `count()`, passing it), a dictionary held in an attribute, and the interactive builds (every development build), which keep the dictionary a reader can inspect. What a moron can
observe: no dictionary, no allocation and no hashing for the folded ones, and nothing else.

## A type crosses into C as its struct, in the frame

A `type` passed to a foreign function is laid out as the C struct of its attributes, in a room of the calling
function's frame (on the heap in a function that waits, freed after the call), with each attribute at its C
alignment; the call passes the room's address, and C's writes are copied back into the object's attributes when it
returns. A list of numbers passes the address of its own storage, so C reads and writes the elements in place. A
text answer (`_as_text`) is copied into a new `String`; a null pointer stops the program naming the function. What a
moron can observe: none of it allocates in an ordinary function, and the object C changed holds C's values after the
call.

## The scheduler is written only for a program that makes work

The scheduler, the handle's functions and the table of calls in a row are low functions the compiler writes,
only when the program has frame work or pool work; a program with neither carries none of them,
not even an import. The table of calls a frame started and has not seen finish holds no fixed number: it starts
empty, grows by doubling when a call is started and every slot holds an unfinished one, and each time a site is
reached the finished calls are let go and the rest moved down in one pass, so a frame that starts a one-second
fetch each frame at 60 frames a second keeps about 60 (#617). A program without such a site has no table.
A thread's loop is found by its id: the program's first thread compares one word, and only another thread takes
the lock that guards the list of loops.

    var first = slow_read()
    var second = slow_read()

writes `_scheduler_start` and `_scheduler_wait_for` for this program, and `Spite.Work_of_Integer._settled` for the
join; `--inspect=low-ir` shows them.

**Checked by:** tests/optimizing/plain_program_carries_no_scheduler (low IR: scheduler functions: 0).

## Pool work runs on a thread the program keeps

Pool work (and each band of a banded loop, which the compiler starts with the same work node) is handed to the program's thread pool, which the lowering writes as low functions
(`low_intermediary_representation/lowering/pool_writing.spite`): `_pool_submit` queues the work's block for a thread
of the pool that waits for work and wakes it, or, when no thread waits, starts a new one with the block;
`_pool_worker` is every pool thread's entry, which runs a block's work, marks it done, wakes the joiners, and then
takes the next queued block or waits for one; `_pool_join` waits until a block is done. The pool is one zeroed
block of the program's data (its lock, its two conditions, its five counts and the queue), so it is
made by nothing: it is empty until the first pool work, and a program without pool work (and with no helper
thread for a blocking call) carries none of it, imports no thread function and allocates nothing for one.

    var total = sum_of_squares()

hands `sum_of_squares` to a waiting pool thread (or starts the first one), and joins it where `total` is read. The
pool grows instead of being a fixed size, so work never waits for a thread to come free: pool work that joins
other work, or work that waits on a socket for good, cannot keep the rest from running. A pool thread keeps its
small-block lists between works, so the blocks one work frees serve the next. Queued work holds a waiting thread
for itself; a thread that finishes and finds it queued takes it and hands the hold back, so the waiting thread
still counts as waiting and the pool never grows past the work that runs at once (bands started over and over
once grew it past 1024 threads).

**What a program can observe:** the time. Pool work costs a lock, a queue entry and a wake when a pool thread is
waiting, and the start of a thread only when none is; the threads the pool started wait until the program ends.
A thread that cannot be started stops the program, with a message that says so (`started_a_thread=false`,
tests/other_languages/no_thread_for_a_call_beside_its_caller_stops_with_a_report).

## A thread looks for a moment before it sleeps

A thread of the pool that finished its work slept at once, and so did a caller that joined work still running. Putting a
thread to sleep and waking it costs the system several microseconds each time, more than many bands take, and a program
that runs one short loop after another paid it for every band.

A worker with nothing queued now looks at the head of the queue for a moment, and a caller at its block's done mark, before
either sleeps: 60,000 ticks of the processor's counter, about 15 to 20 microseconds, close to what a sleep and a wake cost.
What they look at is exactly what the sleep waits for. The looking is one instruction of the low representation,
`looked_at_briefly`, written once for every system: a compare, a `pause` and a reading of the counter, without the lock.

Wakes are sent only to threads that sleep. The pool counts, under its lock, the workers that are looking, the works in the
queue and the callers that sleep:

- `_pool_submit` wakes a sleeper only when more works are queued than workers are looking, after it gave the lock back. A
  worker that stops looking takes the lock and reads the queue once more before it sleeps, so every work in the
  queue has a worker that will still read it or a wake on its way.
- `_pool_worker` wakes the callers only when one sleeps.

The head of the queue lies 128 bytes away from the lock, so taking the lock does not take the line away from the workers
that look.

**When it does not apply:** a wait for a time, a file, a socket or a condition of the program, which sleeps at once.

**What a moron can observe:** the time. A program between two parallel loops keeps its pool's processors for those
microseconds longer. A thread looks once after each work it finished, never again until the next, so a program that only waits for input
or for its next frame looks at nothing.

## The number of processors is asked once

A loop that may run in bands asks how many processors run threads each time it starts. Windows takes about 2,750 ticks
of the processor for the answer, more than a small loop takes. So the program keeps it: `_processors_counted`, written
beside the pool, asks the first time (the `processor_count` primitive) and stores the answer in eight bytes of state
named `processors`. Later calls load it. Two threads that ask first at the same time store the same number, so
the word needs no lock. A processor added or taken away while the program runs isn't noticed; that changes how many
bands start, never an answer.

**What a program can observe:** the time. A list of 32 cheap items starts its loop without a call of the system
(`spite_spec` test `the_processors_are_counted_once`).

## The system primitives are instructions of their own

What runs at once, how work is split, the pool, the scheduler and their queues are decided once for every system
(D4431): the high passes choose what runs in parallel, and the shared lowering writes the pool and the scheduler.
What a system does differently is only the primitives they are made of, and each is an instruction of the low
representation (D4432), so `--inspect=low-ir` shows where a program goes parallel and what its threads wait on:

| instruction | `--inspect=low-ir` | Windows | Linux |
|---|---|---|---|
| `StartThread` | `r5 = a thread running _pool_worker(r3)` | `CreateThread` | `clone` on a stack of its own |
| `JoinThread` | `join the thread r5` | `WaitForSingleObject` | a futex wait on the thread's identity |
| `SystemPrimitive` `lock`, `unlock` | `lock r4`, `unlock r4` | an SRW lock | a futex word |
| `wait_on_condition` | `wait on the condition r6, giving back the lock r4 while it waits` | `SleepConditionVariableSRW` | a futex sequence |
| `wake_one_on_condition`, `wake_all_on_condition` | `wake one thread waiting on the condition r6` | `WakeConditionVariable`, `WakeAllConditionVariable` | a futex wake |
| `let_the_thread_go` | `let the thread r5 go` | `CloseHandle` | the thread's region is given back once it ended |
| `clock_ticks`, `clock_frequency` | `the clock's ticks into r7` | `QueryPerformanceCounter`, `QueryPerformanceFrequency` | `clock_gettime` |
| `processor_count` | `r8 = how many processors run threads` | `GetActiveProcessorCount` | `sched_getaffinity` |
| `pause` | `pause this thread for r9 milliseconds` | `Sleep` | `nanosleep`, or `sched_yield` for 0 |
| `stack_noted` | `note at r4 where this thread's stack stands` | the processor's own instructions, the same on both | |
| `counted_ticks` | `r4 = the ticks of the processor's counter` | the processor's own instruction, the same on both | |
| `own_free_blocks` | `r9 = the free blocks of this thread` | the allocator's own routine, the same on both | |
| `free_blocks_grouped` | `r9 = group the next free blocks for r7 bytes, after r8 objects made` | the allocator's own routine, the same on both | |
| `kept_memory_given_back` | `give the large blocks this thread keeps back to the system` | the allocator's own routine, the same on both | |
| `free_pages_left_alone` | `look for no more free pages: the program ends` | the allocator's own account, the same on both | |
| `looked_at_briefly` | `look at the word at r4 until it isn't 0, for r5 ticks at most` | the processor's own instructions, the same on both | |
| `heap_block`, `zeroed_heap_block` | `r4 = a heap block of r3 bytes` | `HeapAlloc` on the process heap | the lists of [the compiler's own heap](architecture.md#the-compilers-own-heap) |
| `heap_block_grown`, `zeroed_heap_block_grown` | `r6 = the heap block r4 grown to r5 bytes` | `HeapReAlloc` | the same lists |
| `heap_block_given_back` | `give the heap block r4 back` | `HeapFree` | the same lists |
| `pages` | `r4 = fresh pages of r3 bytes` | `VirtualAlloc` | a piece of a mapped region of 16 MiB, or `mmap` for any other size |
| `pages_emptied`, `pages_given_back` | `empty the pages at r4, r5 bytes` | `VirtualFree` | `madvise`; a piece given back is kept for the next `pages` |
| `memory_mapped`, `memory_unmapped` | `r4 = r3 bytes of memory the system maps` (only in the compiler's own heap) | `VirtualAlloc`, `VirtualFree` | `mmap`, `munmap` |
| `pages_usable_again` | `r5 = the emptied pages at r3 usable again, r4 bytes` (only there) | `VirtualAlloc` | nothing to do |
| `highest_bit`, `bytes_cleared` | `r4 = the place of the highest bit of r3`, `clear r4 bytes at r3` (only there) | the processor's own instructions, the same on both | |
| `standard_stream` | `r4 = the standard stream r3` | `GetStdHandle` | the file descriptor itself |
| `written` | `write r5 bytes at r4 to the stream r3` | `WriteFile` | `write` until every byte is written |
| `thread_slot`, `thread_slot_given_back` | `r4 = a fresh thread slot` | `TlsAlloc`, `TlsFree` | one counter; each thread's slots sit in its own region |
| `thread_slot_read`, `thread_slot_written` | `r5 = this thread's value in the slot r4` | the slot in the thread's block through `gs` ([more](#a-threads-slot-is-read-where-the-system-keeps-it)) | the slot in the thread's region through `gs` |
| `command_line` | `r4 = the command line` | `GetCommandLineW` | the starting stack's arguments joined with Windows' quoting, once |
| `library_opened`, `library_function`, `library_closed` | `r5 = the library r4 closed` (the other two are the `OpenLibrary` and `ForeignAddress` instructions) | `LoadLibraryA`, `GetProcAddress`, `FreeLibrary` | the carried functions, and a shared object mapped by the target's own loader |
| `last_fault_handler` | `the last fault handler = r4` | `SetUnhandledExceptionFilter` | kept for the signal handler to call |
| `rest` | `r5 = rest r4 milliseconds` | a high-resolution waitable timer, `Sleep` when there is none | `nanosleep`, again after an interruption |
| `prompt_event`, `prompt_woken` | `r4 = the prompt event`, `prompt the event r4` | `CreateEventA`, `SetEvent` | a futex word |
| `rested_or_prompted` | `r6 = rest r5 milliseconds or until the event r4 is prompted` | the timer and the event in `WaitForMultipleObjects` | a futex wait with a timeout |
| `thread_started` | (in `StartThread`) | `CreateThread` | `clone` on a region of its own |
| `program_ended` | (the `Exit` instruction, and a crash's end) | `ExitProcess` | `exit_group` |
| `thread_joined` | (in `JoinThread`) | `WaitForSingleObject`, waiting for ever | the futex wait of `JoinThread` |
| `own_image`, `image_holding`, `image_path` | `r4 = where the program's own image starts` | `GetModuleHandleA`, `GetModuleHandleExA`, `GetModuleFileNameA` | the fixed load address, and `/proc/self/exe` |
| `file_mapped` | `r5 = the file r3 mapped to be read, its size into r4` (a report reading the `.functions` file) | `CreateFileA`, `GetFileSize`, `CreateFileMappingA`, `MapViewOfFile`, the size and the file kept at `[rsp+38h]` and `[rsp+40h]` between the calls | `open`, `lseek`, `mmap` |
| `context_captured`, `unwind_entry`, `caller_unwound` | `this thread's registers into the context r4` (a crash report's walk of its callers) | `RtlCaptureContext`, `RtlLookupFunctionEntry`, `RtlVirtualUnwind` | the `rbp` chain, and the table of resumable frames |
| `first_fault_handler` | `every fault goes first to r4` | `AddVectoredExceptionHandler`, first in line | `sigaction` for `SIGSEGV`, `SIGBUS`, `SIGFPE` and `SIGILL` on a stack of their own |
| `report_stack_kept` | `this thread keeps r4 bytes of stack for a report` | `SetThreadStackGuarantee` | 1: the signal stack is the room |
| `unwind_finder` | `the function r6 finds the unwind entries between r4 and r4 + r5` (swapped code) | `RtlInstallFunctionTableCallback` | 1: the walk reads the `rbp` chain |

No system's function name appears in the low representation for them, nor in the machine code the shared generator
writes by hand (the small block allocator, the runtime routines): each names a primitive, and each generator writes
its own system's form (`generators/windows_x64/windows_emitting.spite` answers with Windows' imports and the steps
they need around them, the process heap and the flags; Linux answers with its system routines, named after the
primitives, and refuses a program that needs one it doesn't have, except for those marked "the same on both",
which the shared generator writes in place). A primitive takes its arguments in their natural order in `rcx`, `rdx`, `r8` and `r9` and answers in
`rax`. [What each system primitive answers](architecture.md#what-each-system-primitive-answers) lists them, with what
each answers when it fails, the same on every system: no block (0) when no memory is left, a grown block kept as it was
when it cannot grow, 0 from `written` when the stream takes no more, `no_thread_slot_left` from `thread_slot` when the
system has no slot left. The passes treat a primitive as a call of the
system: it reads its operands, may write memory and is never moved, folded or removed.

The `spite_spec` test `compiler_shared_code_names_no_system_function` reads every file of the compiler but
`generators/windows_x64` and fails on one that names a Windows function, so a new one is refused; none is left
(mortaro/spite#969). The proof that a call never ends is the one
exception: it knows a foreign library's ending functions (`ExitProcess`, `TerminateProcess`) by the names the library
gives them, on every system, and calls none.

Windows asks `GetProcessHeap` before each heap call, as before, keeping the primitive's arguments on the stack across
it (the process's environment block holds the heap too, but code reading `gs:[60h]` by hand looks like shellcode to
virus scanners).

    var total = sum_of_squares()

run on a thread shows, in `_pool_submit`, a `lock`, the queue's stores, a `wake one thread waiting on the condition` or a
`a thread running _pool_worker`, and an `unlock`; `_pool_worker` waits with `wait on the condition`.

**What a program can observe:** nothing; the same machine code is written as before (`spite_spec` test
`thread_primitives_are_named_in_the_low_ir` reads its own `--inspect=low-ir`).

## A thread's slot is read where the system keeps it

A program that reports faults notes each foreign call it makes: which one it is and in which library, in two slots of its
own thread, and what stood there before is put back after the call. On Windows that took four calls of `TlsSetValue`, two of
`TlsGetValue`, and because the latter clears the error `GetLastError` answers, one of `GetLastError` and one of `SetLastError`:
eight calls around each foreign call.

A thread's first 64 slots stand in its own block at `gs:[0x1480]`, 8 bytes each, and the others in a table whose address
is at `gs:[0x1780]`. [The allocator](#small-blocks-come-from-the-compilers-own-free-lists) reads its own slot there already. So the
generator writes one small routine that reads a slot and one that writes it
(`generators/windows_x64/thread_slots.spite`), once for each program that uses slots: five instructions, no call and no
last error touched, so nothing has to be saved around them. Only a write to one of the slots after the first 64 goes to
`TlsSetValue`, which makes the thread's table when it has none yet. On Linux a slot was read in its place already, and the two
steps that kept the last error did nothing; they are gone.

A build that swaps its code always holds both routines. A reload [writes only the changed functions](hot_reload.md#a-reload-writes-only-the-functions-whose-lowered-code-changed),
so whether one of those uses a slot says nothing about the running program, and the shared routines must be the same bytes.

**What a program can observe:** the time.

**Checked by:** tests/foreign/a_foreign_call_finds_its_threads_place_without_the_system.

## A rest and a prompt are system primitives

The scheduler's rest and the sleep a `--repl` or `--hot-reload` prompt wakes say what they want, and each system
writes how: `rest(milliseconds)` never returns before the time asked and as little after it as the system's
high-resolution clock allows, and `rested_or_prompted(event, milliseconds)` also returns when the prompt event is
prompted, a prompt sent before the wait being kept for it, never lost. Windows writes them in the calling function
with a high-resolution waitable timer made and closed per rest, as before (one handle, nothing allocated), its
state in the call's own outgoing room (the timer at `[rsp+40h]`, its due time at `[rsp+38h]`), and with `Sleep` when the
system makes no timer; Linux answers them with `nanosleep`, started again after a signal interrupts
it, and a futex word, so a prompt wakes a sleeping Linux program too. The sleep keeps its deadline on the clock
(`clock_ticks`), so a wait the system ends early or a prompt in the middle never shortens it, and the time left is
rounded up to the next millisecond. Every moment the scheduler keeps, the start of a sleep, its deadline and now, is
counted in microseconds (`_scheduler_ticks`): counted in whole milliseconds, a sleep begun late in one ended up to a
millisecond early whenever another function's sleep woke the scheduler first.

**What a program can observe:** on Linux a line typed at the prompt runs while the program sleeps, as on Windows,
instead of after the sleep; a sleep the prompt can wake and the scheduler's rest are never shorter than asked on
either system.

## A singleton is made on first use, by a function of its own

A read of a singleton is a load of its slot and a test that it is made; making it (the claim of the slot, the wait
for another thread making it, the constructor, the record for its `dispose_foreign_resources()` at exit) is a function of its own,
`_make_<Class>$<slot>`, written once for each singleton and called only when the slot is empty. A function that
reads a singleton is then small enough to be [inlined](#small-functions-are-inlined), and with the singleton's
attribute [read in place](#attributes-nothing-writes-are-rebuilt-where-read) an object that held it holds nothing
but its numbers, so it lives in registers.

```gdscript piece
var rules = Rules()
var number = 0

func weight(): Integer {
    return number % 7 + rules.base
}
```

A loop that makes a `Visit` and asks its `weight()` makes no object, counts nothing and calls nothing once `Rules`
is made (`singletons_made_on_first_use_never_counted` went from 0.53 s to 0.016 s on two threads).

**What a program can observe:** nothing but time. A singleton read through an attribute is made at its first read
instead of when the object holding it is made, which nothing tells apart, since making it does nothing a program
sees; `--debug-memory` counts the same allocations. A fault while making it reports as before.

**Checked by:** tests/optimizing/a_program_of_one_thread_takes_no_lock.

## An object that holds nothing is static

An object without a single slot is the same as every other object of its class. So it is written once into the
executable's data, its class number and a count that never reaches zero, and making one is the address of that object: no
allocation, no constructor to call, nothing let go. Its functions are called on it as on any other, and a test of its class
reads the class number as before.

Most such classes hold constants. [An attribute nothing changes has no slot](#untouched-attributes-have-no-slot), and
neither has [a list of constants](#a-list-of-constants-nothing-changes-is-made-once), so this class holds nothing:

```gdscript piece
var owner = "Spite"
var operators = ["sum", "subtract", "multiply", "divide"]

func is_called(name: String): Boolean {
    return operators.contains(name) or name == owner
}
```

A thousand objects with `var words = Words()` used to make a thousand `Words` too. Now their attribute holds one
address (`tests/optimizing/an_object_of_constants_is_made_once`). The compiler itself asks for such a class of names, `LanguageNames`,
in 239 places (mortaro/spite#1514).

A singleton goes the same way:

```gdscript piece
singleton

func doubled(value: Integer): Integer {
    return value * 2
}
```

`Doubler().doubled(21)` is the address of a constant object and a call (or, inlined, one addition): no slot to load, no
test that it is made, no making function.

The high pass `high_optimization_passes/static_objects` records the classes (`HighProgram.static_classes`), after the layouts are
known, and the lowering writes the object once per class in the data and its address wherever one is made.

**When it applies:** to a class with no slot, no `dispose_foreign_resources()`, no `back` references, and a constructor and defaults that take
nothing and do nothing (or none at all). If it's no singleton, nothing in the program may [ask which object it
is](proofs.md#which-classes-are-asked-for-their-identity), since two of them are now one.

**When it does not apply:** a singleton with an attribute (even one that has no slot), a constructor that takes arguments
or has any statement left, the entry class, and every development build, since the next save may give the class a slot.

**What a program can observe:** fewer allocations under `--debug-memory`. Nothing else: making it did nothing a program
sees, and it is never let go.

## An object made from constants alone is made once

```gdscript piece
var size = 0
var name: String

func Picture(starting_name: String, scale: Integer) {
    name = starting_name
    var index = 0
    while index < name.length {
        size = size + name.byte_at(index) * scale % 11
        index = index + 1
    }
}
```

`Picture("close button", 3)` in a function that draws each frame comes to the same object every time. If nothing changes a `Picture`
after its constructor, one is enough. So the compiler runs the constructor itself and writes the finished object into the executable's
data, with a count that never reaches zero. Making it is then the address of that object: no allocation, no loop over the name, nothing
let go (mortaro/spite#468). Each different list of arguments gets an object of its own, `Picture("window", 2)` is another one.

**When it applies**, in a release build, to `Class(...)` with a constructor whose arguments are whole numbers, `Boolean`s, enum values
and texts written out in the source, when

- the constructor [runs to its end on what it makes](proofs.md#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing): it reads
  and changes nothing outside the object, and uses no singleton;
- every attribute with a slot ends up with a whole number, a `Boolean`, an enum's value, `null` in place of an object, or a text that
  stands in the source and [lives in the data](#a-text-literal-is-made-once-in-the-programs-data);
- no function writes an attribute of this class except a constructor, to its own object. That includes writes through a `type`, a cast
  and a C function;
- nothing in the program [asks which object it is](proofs.md#which-classes-are-asked-for-their-identity), since many of them are now one;
- the class has no `dispose_foreign_resources()` and no `back` references, is no singleton, and no list or object carries it inside itself.

**When it does not apply** the object is made each time as it's written. The class may hold a list, a dictionary or a decimal, for
example, or a text the constructor put together.

**What a program can observe:** fewer allocations and the time. No object of such a class can differ from another one made alike.

**Where:** `high_optimization_passes/static_objects/constant_makings.spite` runs the constructors and notes the result at each making,
`lowering/constant_objects.spite` writes the object once. Each attribute [read from it](#a-constant-table-is-read-while-compiling) where
the compiler still sees which object it is becomes a constant.

- **Checked by**: tests/optimizing/an_object_made_from_constants_alone_is_made_once

## Thread safety for singletons, the cheapest safe form

In a program with pool work, every singleton that work can reach (following calls from
each function it starts) is made safe for threads in the first of these forms that holds for what its
functions do. A singleton no such work reaches gets none of them, and a program without pool work gets none at all.

Every form a singleton can take, for how the program uses it (mortaro/spite#441, D184):

| How it is used | What the compiler makes of it | Where | Shown by |
|---|---|---|---|
| Nothing that runs at once writes it | no lock | [proofs.md](proofs.md#a-singleton-no-band-writes-takes-no-lock) | `tests/optimizing/a_singleton_no_band_changes_takes_no_lock` |
| Only read after it is made | nothing: plain loads, inlined | form 1 below | `tests/singletons/singleton_forms` |
| A counter or a flag: each function touches one number or `Boolean` once | one load, one store, or one compare-exchange | form 2 below | `tests/singletons/singleton_forms` |
| Only changed by calls from bands (a taken `fallback` among them) | the calls are written down per band and replayed in order after the join | [a call that only changes a singleton waits for the join](#a-call-that-only-changes-a-singleton-waits-for-the-join) | `tests/optimizing/band_singleton_calls_replayed` |
| Only appended to by other threads: the fallback ring of `Spite.Asserts` | one trail per thread, joined in order by a crash report | [a taken fallback is noted on a trail of the thread](#a-taken-fallback-is-noted-on-a-trail-of-the-thread) | `tests/optimizing/a_taken_fallback_is_noted_without_a_lock`, `tests/failure/fallback_lines_keep_their_order_across_threads` |
| Mostly read: a long loop or function that writes nothing of it | its lock is shared by the readers, a writer waits for them | [a counted loop of reads](#a-counted-loop-of-reads-shares-its-singletons-lock), [a function that changes nothing](#a-function-that-changes-nothing-shares-its-singletons-lock) | `tests/optimizing/a_loop_that_only_reads_shares_its_lock`, `tests/optimizing/a_function_that_changes_nothing_shares_its_lock` |
| A short read of numbers | the lock held only for the loads | [a function that only reads its singleton](#a-function-that-only-reads-its-singleton-holds-the-lock-only-to-read) | `tests/foreign/a_singleton_read_from_c_callbacks_does_not_serialise_them` |
| Anything else | its own lock for each call | form 3 below | `tests/singletons/singleton_forms` |

Not built: a singleton of the program's own that other threads only append to (only `Spite.Asserts` has its trail), a
part of a singleton kept per thread, and a singleton split into one per group of attributes that its callers use apart.

1. **Nothing, when it never changes after it is made.** No function of its own but its constructor (and the
   attribute defaults run while it is made) assigns its attributes, no other class assigns them, no shape write
   can reach them, and every attribute is a number, a `Boolean`, an enum, a `String` nothing calls a function on,
   or another singleton. Its functions are compiled as in a program without threads, so a small one is inlined.
2. **Atomics, when what changes is whole numbers or `Boolean`s and each function touches that state once.** Every
   function but the constructor reads one attribute, or writes one, or updates one with `attribute = attribute + x`
   or `attribute = attribute - x` (`x` reading none of its attributes), outside any `while`, and does nothing else
   with `this`; no other class writes its attributes. A read is one load and a write one store, which are atomic
   for an aligned slot. An update is a loop around one compare-exchange: it loads the attribute, computes the new
   value with its overflow check, and stores it only if the slot still holds what it loaded, so an addition that
   does not fit halts before anything is written and no two threads lose an update. A singleton a counted loop in
   the work would [hold for the whole loop](#a-counted-loop-of-calls-to-one-singleton-takes-its-lock-once) takes
   the third form instead.
3. **Its own lock, otherwise.** Each function of the singleton that touches its changing state takes the
   singleton's lock for its whole call: one that reads only numbers, `Boolean`s and enums of its own that nothing
   assigns after the singleton is made, and calls nothing that touches more, runs unlocked. A whole number or
   `Boolean` attribute that each of the singleton's functions writes at most once, outside loops and not again
   through another of them, is never seen half changed, so another class reads it with no lock (its writes from
   another class still take the lock). Inside the singleton's own functions every attribute, atomic on its own or
   not, is a plain number: its reads, writes and `attribute = attribute + x` are plain loads, stores and additions,
   never a locked instruction, since the lock already keeps every other thread out and an aligned store of eight
   bytes or fewer is never seen half written by a reader past it. A read or write of a changing attribute from
   another class takes the lock around it (around the whole statement for a write), and a counted one is counted
   before the lock is let go. The lock is a word in the singleton's slot holding the thread that owns it, with a count of how
   deep that thread holds it: a call by the owning thread only adds one to the count, a free lock is claimed with
   one compare-exchange, and a held one is retried after giving the processor up. The thread is read from the
   thread's own block (`gs:[0x48]`), not asked of the system.

Before any of the three: a singleton that nothing running at once writes takes none of them, since a loop in bands is
joined before anything goes on ([proofs.md](proofs.md#a-singleton-no-band-writes-takes-no-lock)).

**What a program can observe:** only the time. A function that took the lock and one compiled in the first two
forms run as if alone: a reader sees a value from before or after a call, never one half-way through it, and
every update counts.

```gdscript piece
var counter = HitCounter()
var settings = Settings()

func run(): Integer {
    var index = 0
    while index < 1000000 {
        var step = settings.step_size()
        counter.record(step)
        index = index + 1
    }
    return index
}
```

With `Settings` only set in its constructor and `HitCounter.record` a single `hits = hits + amount`, `run` reads
the step in place and adds with one compare-exchange, where every call took two locks before. Measured on
`thread_safety_for_singletons_the_cheapest_safe_form` (`run` as pool work four times at once).

**Not built:** a call between two locked functions that change something going to the unlocked body, and the walk made again after tree shaking (form 1 decided over the
whole program as written out).

Which singletons keep a lock, and in which form, is decided by the high pass
`high_optimization_passes/singleton_locks`, which records it for the lowering.

## A singleton only function values of another shape reach takes no lock

Which singletons pool work reaches is found by following calls from each function it starts. A call
through a function value could call any function the program takes as a value, so it is followed into every such
function that can flow into the value called ([proofs.md](proofs.md#a-call-through-a-function-value-reaches-what-flows-into-it)),
so never into one of another shape: a function taken as a value only for another shape of call
(`amounts.filter(ledger.is_large)` takes a `func(Integer): Boolean`, while the work calls a `func(): Integer`) is
not reached through it, and a singleton nothing else in the work reaches takes no lock. The flow is worked out from
the whole program before any call is followed, so the order the functions are read in changes nothing; where it
cannot follow the value, the call is followed into every function taken as a value with its shape, and into every
function taken as a value when none is taken with it.

```gdscript piece
var ledger = Ledger()

func run(steps: List<Function<Integer>>): Integer {
    var total = 0
    var index = 0
    while index < steps.count {
        var step = steps[index]
        crash step
        total = total + step()
        index = index + 1
    }
    var amounts = [4, 12, 30, 7]
    var large = amounts.filter(ledger.is_large)
    return total + large.count
}
```

**What a program can observe:** only the time (SpiteSpec `tests/programs/unshared_ledger`). **Not built:** a call through a
value is still followed into every function of its shape taken anywhere in the program, not only those that can flow
to it.

**Checked by:** tests/optimizing/values_of_another_shape_leave_a_singleton_unlocked.

## While no task runs, a singleton's lock is claimed with a plain store

Every thread that pool work (or a helper for a blocking call) starts is counted in one word from just before it
starts until its work has returned and let go of what it held. A call that takes a singleton's lock and finds the
lock free and that count zero claims the lock with a plain store instead of a compare-exchange: with no task in
flight the program's own thread is the only one running program code, so nothing can claim the lock at the same
moment. A task started while the call holds the lock (by the call itself or anything it calls) finds the lock
owned and waits for it as usual, so it never sees the singleton half-way through a call, and starting a thread
publishes the plain store to it. This replaces the stack of skipped locks the language describes: the lock is
still taken, only without the atomic instruction, so nothing needs to be taken again when a task starts.

**When it does not apply:** to a singleton the function of a `ForeignCallback` can reach
([a callback counts only the classes it reaches](proofs.md#a-callback-counts-only-the-classes-it-reaches)), since C may
call it from a thread of its own that is not counted; there a free lock is claimed with a compare-exchange.

**What a program can observe:** only the time. Counting a task is one atomic addition when the thread starts and
one when its work ends, made only in a program where some singleton takes a lock.

```gdscript piece
var tally = Tally()

func add_many(count: Integer): Integer {
    var worker = Worker()
    var first = worker.run()
    var index = 0
    while index < count {
        index = tally.add(index)
    }
    return index + first
}
```

With `Worker.run` calling `tally.add` too, `Tally` takes a lock; once that pool work has been waited for, each `tally.add` claims and frees `Tally`'s lock with plain loads and
stores (`while_no_task_runs_a_singletons_lock_is_skipped`).

## A counted loop of calls to one singleton takes its lock once

A `while` outside a singleton whose condition is `counter < bound` or `counter <= bound`, whose last statement is
`counter = counter + n` with `n` a positive whole number written out and that assigns the counter nowhere else,
holds the lock of one locked singleton for the whole loop when every call in it is a call to that singleton's
functions answering a number, a `Boolean`, an enum or nothing, or to a helper of a class that is not a singleton
which answers one of those and calls nothing, makes nothing, has no loop and calls nothing in C (a `weight_of(index)`
that only computes: `singletons_a_parallel_reaches_take_a_lock` went from 18 ms to 5.9 ms), and nothing in it but
local `var`s and assignments
of plain values, `if`s, plain `crash`es and arithmetic. None of the singleton's functions it calls, nor anything

functions answering a number, a `Boolean`, an enum, nothing, or an object of a class that holds only such values
and has no `dispose_foreign_resources()`, and nothing in it but local `var`s and assignments of those values, reads of their number
attributes, `if`s, plain `crash`es and arithmetic. Letting go of such an object while the lock is held frees its
memory and runs nothing of the program, so `var transform = transforms.at(row)` followed by
`total = total + transform.across` holds `Transforms`' lock once for the loop, and the inlined `at$unguarded`
reads the item with no count (`a_singletons_reading_functions_do_not_exclude_each_other`, eight threads reading
one `Transforms`: 136 ms before, 6.7 ms after). None of the singleton's functions it calls, nor anything
they call, may wait, start work, call through a function value or take another singleton's lock. The lock is taken
before the loop's first test and let go after its last, and each call inside goes to the function's body compiled
without the lock (`<function>$unguarded`), which is small enough to be inlined where the locked one was not.

It cannot hang: the loop ends on its own (its counter only grows, and an addition that does not fit halts), it
takes no other lock while it holds this one, and it holds it across no wait.

**What a program can observe:** only the time. Other threads calling the singleton wait for the whole loop instead
of for each call, which is one of the orders they could already run in.

```gdscript piece
var tally = Tally()
var rounds = 0

func count_up(): Integer {
    var index = 0
    while index < rounds {
        tally.add(index % 3)
        index = index + 1
    }
    return rounds
}
```

Four threads running `count_up` each take `Tally`'s lock once
(`a_counted_loop_of_calls_to_one_singleton_takes_its_lock_once`).

A call in the loop to a singleton that takes no lock (one that never changes after it is made, or that no thread
reaches) does not count as a second singleton, so a loop may read settings from one singleton while it updates
another. And a singleton that would be made safe with [atomics](#thread-safety-for-singletons-the-cheapest-safe-form)
is given its lock instead when a counted loop in pool work would hold it: one lock taken per loop
costs less than one compare-exchange per call. In `thread_safety_for_singletons_the_cheapest_safe_form` each of the
four workers adds `settings.step_size()` into `counter.record()` a million times; `HitCounter` was updated with a
compare-exchange on every call, four threads fighting over one cache line (144 ms); now each worker takes its lock
once and adds with plain loads and stores (8.4 ms).

A loop that is not counted [asks once whether a task runs](#any-other-loop-of-calls-to-one-singleton-asks-once-whether-a-task-runs).

**Checked by:** tests/optimizing/a_loop_with_no_count_takes_its_singletons_lock_once (low IR).

## Any other loop of calls to one singleton asks once whether a task runs

A `while` that calls one locked singleton as [a counted loop does](#a-counted-loop-of-calls-to-one-singleton-takes-its-lock-once),
but counts to nothing the compiler can read, may never end, and holding the lock through it could keep another thread
waiting forever: `while not mailbox.has_mail() { }` waits for exactly that thread. So the loop is written twice, and the
[number of tasks in flight](#while-no-task-runs-a-singletons-lock-is-claimed-with-a-plain-store) is asked once before it
(mortaro/spite#128):

- none runs: the lock is taken once, and the calls go to the bodies compiled without it. No other thread runs program
  code, and nothing in the loop can start one, so nobody can wait for the lock.
- one runs: the loop as it is written, each call taking the lock for itself.

```gdscript piece
func add_many(count: Integer): Integer {
    var index = 0
    while index < count {
        index = tally.add(index)
    }
    return index
}
```

**When it does not apply:** to what rules out the counted loop, asked of the condition too: a second singleton, a call
that may wait or start work, another loop inside, an attribute written. To a singleton a `ForeignCallback` can reach,
whose callers are not counted. To a build that is reloaded or paused while it runs.

**What a program can observe:** only the time. Lives in `coarse_loops.spite` (`singleton_held_while_alone`) and
`lowering/statements.spite` (`lower_a_while_held_alone`).
Checked by: tests/optimizing/a_loop_with_no_count_takes_its_singletons_lock_once.

## A counted loop of reads shares its singleton's lock

A counted loop that [holds a singleton's lock](#a-counted-loop-of-calls-to-one-singleton-takes-its-lock-once) and
calls only functions of it that write none of its state (no attribute of the singleton, of a class it reaches
through its attributes or their type parameters, nor their items, followed through every call they make and every
`dispose_foreign_resources()`; a write on a path that ends the program, such as the report a failed `crash` builds, does not count) and
reach no other locked function holds the lock shared: it adds one to the singleton's count of readers, and
when no thread owns the lock it runs, or it takes the one back and retries after giving the processor up. The
readers of one singleton then run at once, each loop on its own thread. A function that takes the lock to change
the singleton claims it as before and then waits until no reader is left, so a reader never sees it half-way
through a change and a change never runs beside a reader. A thread that already owns the lock (a reading loop
inside one of its changing calls) takes it again as the owner. The count of readers is a word of the singleton's
slot, and only a singleton some such loop reads makes its changing functions wait for it.

```gdscript piece
func run(): Integer {
    var total = 0
    var row = 0
    while row < rows {
        var transform = transforms.at(row)
        total = total + transform.across
        row = row + 1
    }
    return total
}
```

Eight threads running `run` read `Transforms` together; `insert`, called between ticks, waits for them
(`a_loop_that_only_reads_shares_its_lock`).

A thread that shares the lock must not ask for it again: whoever takes the lock waits until no reader is left, and the
thread itself is one. So nothing the loop runs may take a lock while it shares one. That covers its condition, its
arguments, each function it calls and each object made on the way, also where they only read an attribute of the
singleton from another class. Such a read takes the lock unless one load of the attribute is whole and as good as a
locked one ([read-only and atomic singletons](proofs.md#read-only-and-atomic-singletons)), so `while row < transforms.rows`
shares when `rows` is written once. The condition is held to the same rule as the body: it changes nothing either. A loop
that breaks the rule takes the lock alone, and taking it again is then free. `LocksInsideAShare` asks, when the loop is lowered.

**What a program can observe:** only the time: readers run in an order they could already run in, and nothing they
read changes while they run. **When it does not apply:** a loop that calls a function writing anything, or one
reaching another lock, takes the lock alone; a single call outside such a loop takes it alone too. In a program with a `dispose_foreign_resources()`
that calls C, which every program that opens a `DynamicLibrary` has, no loop shares.

## A function that changes nothing shares its singleton's lock

In a program whose threads come from a C library, through a `ForeignCallback`, a function of a locked singleton that
writes nothing of what the singleton holds lets other readers in while it is in a long loop, and so do the functions of
the singleton that it calls: they run as copies that ask for no lock, under the share their caller has. So ten threads
that add up `ledger.balances` run at once. What it holds is found as for
[a counted loop of reads](#a-counted-loop-of-reads-shares-its-singletons-lock), and a class holding a `type` or a union
keeps the lock for one, as those name no class to look for.

The function starts with the lock for one. Before a loop `while place < end`, outside any other loop, it compares what is
left to `end`: from 64 rounds on (512 when the loop calls nothing and holds no loop) it counts itself as a reader and then
lets the lock go. It does so in this order, so no writer comes in between and what it read before the loop stays true. A
short call keeps the cost it had: under two short readers the shared count of readers costs more than waiting does. A
loop with a `return` in it, or whose end isn't a number, an attribute or a list's count, keeps the lock for one, and so
does a function that already ran inside the lock of its caller.

A share gains nothing where the readers then compete for something else. So a low pass (`worthwhile_shares`) looks at the
machine-near form of the loop and of every function it calls: when one of them counts an object that other threads can
have, or changes anything else in one step, the share is taken out again. Two threads that each count the same two texts
200 times would take three times as long with it. Most reads count nothing:
[an item that is only looked at](#a-name-holding-an-item-or-an-attribute-is-not-counted) isn't counted. What runs only on
the way to a crash isn't looked at: a block from which no `return` can be reached ends the program, whatever it counts.

A thread never asks for a share while it has one: a writer that waits in between would wait for the first share, and
the second for the writer. So a function that reaches the singleton again any other way than by calling it from its own
functions takes the lock alone: through a `type`, a function value, a foreign call, a helper of another class, a started
call, the constructor of something it makes, or a `dispose_foreign_resources()` [it can run](proofs.md#a-call-runs-only-the-drops-it-can-let-go-of). So does one that reaches any other lock.
What only a crash runs doesn't count: its report asks for the fallbacks the program took, which have a lock of their own, but the
program ends there.

A writer is not starved: it claims the lock first and then waits for the readers inside, and a reader that comes later
steps back until the writer is done.

**What a program can observe:** only the time (`tests/optimizing/a_function_that_changes_nothing_shares_its_lock`). Eight threads on
four cores that add up 200 balances by name, 20 000 times each with a payment every 50 times: 2.23 s before, 0.18 s after;
512 numbers, 400 000 times each: 1.50 s before, 1.16 s after. A program without such threads has no such lock at all, and
a development build shares nothing.

## A function that calls one function of its singleton takes no lock

A function of a locked singleton that reads none of its changing attributes and uses `this` only to call functions of
its own class takes the lock only when two of those calls (or one inside a `while`) reach the singleton's changing
state. With one such call, that call takes the lock for itself, so the function is as atomic as before and runs
unlocked around it. A function that does make two such calls, or reads a changing attribute as well, holds the lock
for its whole call as before, and so does any function that makes it.

**Checked by:** tests/optimizing/a_singleton_call_made_once_takes_the_lock_itself.

## A function that only reads its singleton holds the lock only to read

A function of a locked singleton that reads only whole numbers, `Boolean`s, decimals and enums of its own, never
hands `this` on, calls no function of its own that touches the singleton's changing state, and reaches nothing that
writes the singleton takes the singleton's lock at its start. It reads every such attribute it names and lets the lock
go before its first statement runs, and its body then uses what it read. Reaching includes the callbacks a foreign call
can make. So the lock is held for a few loads instead of the whole call, and callbacks a C library makes on many threads
run at once, even when the function itself calls back into the library and waits there.

```gdscript piece
singleton

var meeting: Long = 0
var threads = 0

func prepare(starting_meeting: Long, starting_threads: Integer) {
    meeting = starting_meeting
    threads = starting_threads
}

func compared(left: Long, right: Long): Integer {
    meet()
    return value_at(right) - value_at(left)
}

func meet() {
    var library = DynamicLibrary()
    var export = DynamicLibrary.Export("meet", meeting)
    library.declarations["meet"] = DynamicLibrary.FunctionDeclaration(
        export,
        [DynamicLibrary.Argument("threads", Integer)],
        Nothing,
    )
    var call = DynamicLibrary.Call(library.declarations["meet"])
    call.arguments["threads"] = threads
    call.call()
}
```

Eight C threads sorting with `compared` as their comparison callback are all inside the library at once
(`tests/foreign/a_singleton_read_from_c_callbacks_does_not_serialise_them`). `compared` makes one call that reaches the changing
state (`value_at` reads none), so it takes no lock, and `meet` reads `meeting` and `threads` under the lock and calls C
without it. Before this, `compared` held the lock across the foreign call, so the eight ran one after another.
An attribute nothing writes after its default has no slot: its constant stands in for it, so the function reads
nothing for it under the lock (`tests/singletons/a_singleton_reading_an_attribute_nothing_writes_reads_the_rest_first`).

**What a program can observe:** only the time. All the attributes are read together under the lock, so the function
sees the singleton as it was between two calls that change it, never half-way through one. A later call that changes
the singleton is no longer held off until this one returns, so the function works on what it read. That is what it
would see if it ran just before that change, which it could already do. **When it does not apply:** a function that
writes its singleton, hands `this` on, reads an attribute that is an object or a `String`, calls a function of its own
that reads changing state, or reaches a write of the singleton holds the lock for its whole call as before.

## A call that only changes a singleton waits for the join

A band never runs a call that only changes a singleton: it writes the call down, and the thread that started the
bands makes the calls after they all end, in the order of the list's positions, so the singleton sees exactly the
calls running in order makes (D2210, D2211). The first such call is every taken `fallback`: it calls
`Spite.Asserts.failed(site, streams)`, which keeps the ring of the last 32 fallback sites a crash report prints.
`Spite.Asserts` is written as a plain singleton; the compiler picks this form for it, and its source stays naive.

```gdscript piece
func settle() {
    var corner = corners.first
    fallback corner
    total = total + corner.weight
}
```

`shapes.each_settle()` runs in bands even though `settle` takes a fallback. Before, the ring was one singleton
written under its lock by every band (a third of a banded self-build's processor time spun on that lock, #435).

**Which calls.** A call whose receiver is a singleton (made with no arguments), whose function answers nothing and
is not a constructor, and whose arguments, at most eight, are each a text, a number, a `Boolean`, an enum or a
plain object [no pass changes afterwards](proofs.md#what-a-call-that-waits-for-the-join-is-handed-stays-as-it-was). The text and the
object may be missing (`String?`).
The band proof ([a call that only changes a singleton waits for the join](proofs.md#a-call-that-only-changes-a-singleton-waits-for-the-join))
accepts such a call where it refuses any other use of a singleton, so no band can read what the call changes.
A `fallback` is such a call as well, on the fallback ring. The functions are listed in `HighProgram.deferred_functions`.

**What the compiler writes.** Each band chunk opens a log (`_log_room$made` and `_log_open$made`: a 24-byte room in the band's
frame that the thread's slot points at while the chunk runs) and closes it into the chunk's place of a table kept
with the band's claims (`_log_close$made`); a band that runs its pass several times (a counted loop of one banded pass)
keeps a log per round, so the replay goes round by round as the loop as written does. The call inside the open
log goes to a band copy of the pass (`<key>$logged`): every function a band reaches that can reach such a call, read
from the lowered calls (a call through a function value counts as reaching every function taken as a value), is
lowered a second time with its calls to those functions renamed to their copies, and the call itself becomes
`<key>$logged`, which appends the call (its number, the singleton and its arguments, as many words as the program's
longest such call has, two at least) to the thread's log; a call equal
to the last one only adds one to its count. Code outside bands calls the functions as written, with no test added,
and band code records with no test (`lowering/band_copies.spite`). After the split returns, the driver replays the
table in chunk order (`_log_replay$made`), calling the real function, which takes the singleton's lock if anything else
needs it, and frees the logs. A chunk that makes no such call allocates nothing. Logs are blocks of 4096 bytes; the
routines are written by `lowering/deferred_writing.spite`. The log holds a count of each text and object it writes down and lets
go of it after the replayed call: a program that writes a text another place may hold makes its literals on each
evaluation, so the text would be gone before the join otherwise. A text in the program's data is not counted
(tests/generics/a_held_back_call_keeps_the_text_it_was_given).

**The fallback ring keeps few lines.** A crash report shows the last 32 places where a `fallback` was not met and how many
lines came before them, so a chunk keeps no more of them than that needs. They go to a list of blocks of their own in
the chunk's log (`_deferred_ring_record`), which has at most two: where both are full, the older one's lines are counted
and it is written again from its start. The chunk's first line and the count stand in the first two entries of the block
after it: the first line, because it is no new line where the chunk before ended with the same place. The replay hands
the count to `Spite.Asserts._left_out` before the lines that follow it, so the report says the same as when every line
was kept (tests/failure/band_fallbacks_taking_turns_in_nested_bands).
Before, two places taking turns in a loop's passes held 40 bytes for each time until the loop ended: 1,000 objects with
2,000 steps each held 170 MB (#1376, tests/failure/band_fallbacks_taking_turns). Every line is kept with `--trace-fallbacks`,
which prints them all, and where another call that waits may itself reach a `fallback`, whose place among the others
would be lost (`Lowering.note_the_ring`).

So that this stays rare, a call with a text made at run time, an object or more than two arguments is held back only
when its function reaches no `fallback`, and calls no function value and nothing through a `type`, which could
(`owned/fallback_reach.spite`). A loop with such a call runs in order. Otherwise one such call anywhere would make every loop
of the program keep all its unmet fallbacks: the compiler building itself then held 7.9 GB instead of 6.1
(tests/optimizing/a_held_back_call_with_a_fallback_leaves_the_log_short).

**Nested bands and the lock.** A replay made inside another band's chunk goes through the copy of the replay
(`_deferred_replay$logged`) and is itself written to that chunk's log, so the order still holds. Since a band never runs the function, the walk of [which singletons another thread
reaches](proofs.md#which-singletons-another-thread-reaches) stops at it from a band: a singleton only bands call
this way keeps no lock at all. **When it does not apply:** pool work that isn't a band runs its calls as
written, so a singleton they reach keeps its lock for every caller. The compiler's own build is such a case: its
overlapped work takes fallbacks, so `Spite.Asserts` keeps its lock there, taken only while another thread runs.

**What a program can observe:** the time. A `--trace-fallbacks` build prints each fallback site when the call is
replayed, so its lines come in the same order, all at once when the loop ends (D2211). A crash in a band reports
the ring as replayed so far: the fallbacks of the loop's positions before the crash may be missing from it (D1747
already lets a banded crash report a later position first).

## A taken fallback is noted on a trail of the thread

A taken `fallback` calls `Spite.Asserts.failed(site, streams)`, a plain singleton that keeps the last 32 places in two
lists (mortaro/spite#1445). In an optimized build the compiler writes the place into a small room of its own instead,
the trail, and the lists take the lines over only when somebody reads them, which is a crash report.

```gdscript piece
func weight_of(corner: Corner?): Integer {
    fallback corner
    return corner.weight
}
```

**What the compiler writes.** A trail is 1088 bytes: where its newest line is, how many lines were written, and room for
32 lines, each a place, how often it was taken in a row, an epoch and a moment. `_trail_note` compares the place with the newest
line's and adds one to its count, or writes the next line over the oldest. Nothing is counted, no lock is taken and no
list position is checked: a place is the address of a [text in the program's
data](#a-text-literal-is-made-once-in-the-programs-data). The first trail is a room in the program's data, and a
program without threads has no other. With threads each thread has its own, so no thread waits for another. A trail names
the thread that has it, and the program keeps which trail wrote last: when that one belongs to the thread and its newest
line is the same place, `_trail_note` adds one and is done, without asking for the thread's slot. It reads that newest
line only for a trail of its own, so it never reads what another thread is counting. Everything else is
`_trail_count$cold`, so the short part is copied into a loop.

**Threads.** A thread takes a trail with its first line and gives it back when its work ends, with its lines still in
it, so there are never more trails than threads that ran at once. A thread that waits and runs other work meanwhile
keeps the trail it had. A callback from C on a thread of its own does the same.

**When it does not apply:** a build that keeps every line (`--trace-fallbacks`), a program whose text literals are made
on each evaluation, and a development build call the library as written.

**What a program can observe:** the time. Inside bands a place goes to the [log of the
chunk](#a-call-that-only-changes-a-singleton-waits-for-the-join) as before, and the replay writes it on the trail of the
thread that started the bands.

## A thread counts on its own line until threads meet

Threads of a program meet only where one starts others and where it waits for them: a call that runs at once, a band,
a callback from C on a thread of its own. Each of these takes a trail or gives one back, and that raises the moment, a
number of the program in a room of its own. A line keeps the moment it was last written in. While the moment stays,
`_trail_count$cold` adds one to the thread's own newest line when it is the same place, whatever other threads wrote
meanwhile: they run at the same time, so no order between them was there to keep. It reads the moment and which trail
wrote last, which change only at a meeting or a new line, and writes only its own trail, so threads that take one
`fallback` in a loop no longer pass the same memory between processors.

When the moment has moved, it counts on the line only if no other trail wrote a line since, and else writes a new one.
So what a thread did before it started others and what it does after waiting for them are still lines of their own, in
the order of [the epoch](#a-crash-report-joins-the-trails).

Two threads that C started, each taking one `fallback` a hundred million times, took 4.8 to 6.4 s and take 0.5 s.

**What a program can observe:** the time, and a crash report: two threads that ran at the same time and took one place
in turns show one line each with its `repeated=`, instead of a line for each turn.

**Lives in:** `lowering/fallback_trails.spite`. **Checked by:** tests/failure/fallback_lines_of_threads_taking_turns,
tests/failure/fallback_lines_keep_their_order_across_threads.

## A band counts a taken fallback in its log without a call

Inside bands a taken `fallback` goes to the log of its chunk, so that the replay after the join writes the lines in the
order of the list. When the newest entry of the log is the same place, `_trail_note$logged` adds one to its count and
is done; only a new place calls `_deferred_ring_record$cold`. A `map` over four threads whose function takes one
`fallback` every time took 652 to 687 ms for 400 million calls and takes 399 to 587 ms; with an `if` it takes 90 ms.

**What a program can observe:** the time. The log holds the same entries as before.

**Lives in:** `lowering/deferred_writing.spite`. **Checked by:** tests/optimizing/a_loop_notes_its_taken_fallback_without_a_call.

## A program that notes no fallback reports no trail

A program with a `fallback` prints the lines of the fallbacks it took before a crash. When every `fallback` of the program was
decided while compiling (`fallback not build.development`) or left with the code around it, nothing writes such a line, so
the crash reports don't ask for them either, and `Spite.Asserts` with its lists isn't in the executable. It applies to
a build of the whole program that is optimised. What a moron can observe: a smaller executable.

**Lives in:** `high_optimization_passes/unwritten_trails`. **Checked by:** tests/optimizing/a_setting_object_nobody_reads_is_not_made.

## A crash report joins the trails

Before `Spite.Asserts.report` runs, `_trail_gather` hands the lines of every trail to the library: how many are gone
(`_left_out`), then each line, oldest first (`failed`), with its count at once (`_repeated`). The library then prints
what it would have printed if it had kept them itself.

**The order between threads.** The epoch is one number of the program, and a line keeps the one it was written in. It
rises when a trail writes a line and another trail wrote the line before it, and a place that is taken again after
another trail wrote, once threads have met, is a new line. So what a thread did before it called C comes before the lines of the threads C
started, and what it does after waiting for them comes after. A thread that alone takes fallbacks never raises it. Lines
of threads that ran at the same time come in the order each was first written in, and [a line counts on while they run](#a-thread-counts-on-its-own-line-until-threads-meet).

**Lives in:** `lowering/fallback_trails.spite`, `high_optimization_passes/trail_readers`. **Checked by:**
tests/failure/fallback_lines_keep_their_order_across_threads, tests/failure/fallback_ring_threads, tests/failure/fallback_ring_earlier,
tests/numbers/fallback_counts_past_the_integer_range, tests/failure/band_fallbacks_replayed,
tests/optimizing/a_taken_fallback_is_noted_without_a_lock, tests/optimizing/a_loop_notes_its_taken_fallback_without_a_call.

## A loop whose passes write only their own item runs in bands

`orbits.each_advance()` on a `List` of a class of the program runs on several threads at once, one band of the
list for each processor, when every pass writes only what its own element alone reaches. It is a loop over the list's
positions, and everything about it, the proof, the weight and the code that starts and joins the bands, is
[that loop's](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands). There is no
parallel form to write: the program writes `each_advance()`, and when the compiler cannot prove the passes, the call
stays as written.

```gdscript piece
var angle = 0.0
var turns = 0
var speed: Float

func Orbit(seed: Integer) {
    speed = seed % 17 + 1
}

func advance() {
    var step = 0
    while step < 1000 {
        angle = angle + speed * 0.001
        if angle > 6.28318 {
            angle = angle - 6.28318
            turns = turns + 1
        }
        step = step + 1
    }
}
```

`orbits.each_advance()` over 100 000 orbits cuts them into one band per processor; the program's own thread runs the
first band and waits for the others, so whatever comes after the loop (`orbits.sum_turns()`) runs after every pass,
as written.

A pass may make what it works with: every object and list it makes is its own, so it may write them, call any function
on them and keep them in any attribute of its element. It may read anything nothing in the pass writes (a shared table,
its element's other objects). `shapes.each_settle()`, where `settle` fills a fresh `List<Corner>` from a shared
`Weights`, adds up the corners and keeps the list and the sum in its shape, runs in bands. A pass may take `fallback`s,
and call any singleton function that only changes its singleton with numbers and texts written in the source: those
calls [wait for the join](#a-call-that-only-changes-a-singleton-waits-for-the-join).

**What the compiler writes.** One function on the list's class for each pass, however many places call it:
`_each_range_advance$bands(rounds)`, whose body is the loop over positions as a program would write it
(`high_optimization_passes/banded_loops/member_walks.spite`), handed to the position loops' banding. Every call of
`each_advance()` in the program becomes a call of it with one round. The bands, their chunks and the check that each
item is held once are the ones [below](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands).
When the banding refuses the loop, no function is made and every call stays as written.

**When it pays.** A band costs handing it to a thread of the [pool](#pool-work-runs-on-a-thread-the-program-keeps)
(the start of one the first time), so the compiler weighs the pass while compiling, on the high representation (`proofs/work_weights.spite`): each statement 1,
a loop's body times its bound (the literal it is counted to, or the number a named constant nothing writes holds,
`while round < _rounds`, or else 8), a call what its function weighs, through
every function it reaches, the library's included. A light pass that writes its own element alone gets [as many bands as its items pay for](#a-light-pass-runs-in-as-many-bands-as-its-items-pay-for). Any
other pass that weighs less than 256 runs in order, and for a heavier one the
compiler writes the smallest count at which the bands pay, the count times the weight reaching a million; the loop
compares the list's count with it when it starts and runs in order below it.

Two items are enough for bands when their work is known and heavy enough.

**Why some of it is at run time.** A list may hold one object twice, and two bands would then write it at once, so
each item's reference count is asked. How many processors there are (`GetActiveProcessorCount`, at most 64), how
many elements the list holds and who else holds them are known only when the loop runs; which functions qualify,
what they weigh and the count they need are decided while compiling. A program with no such loop carries none of
it.

**What a program can observe:** the time, and the same output. A pass whose checked arithmetic overflows still
halts the program with the same message, but the frames it reports are those of its band (the function the band
runs), and when several passes would overflow, the one reported may be another
than the first in the list's order. Not in development builds.

**Checked by:** tests/lists/own_walks_run_in_bands.

## A call through a type weighs what its heaviest class does

A call on a value whose type is a `type` runs the function of whichever class fills it there. The
[weight](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) of such a call is the heaviest of them
(`weight_of_a_shape_call` in `proofs/work_weights.spite`), so this walk runs in bands though the loop names no class:

```gdscript piece
type Settling {
    settled: Function<Integer, Integer>
}

func settled_by_all(seeds: List<Integer>): List<Integer> {
    return seeds.map(settled_by_one)
}

func settled_by_one(seed: Integer): Integer {
    return settling.settled(seed)
}
```

Which class it is stays unknown until the program runs, so the weight counts as a guess and
[the first item is measured](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item): with a class that does little the
walk stays on its own thread.

## A pass that mostly asks a cache runs in order

A singleton that remembers answers is asked [under its lock](proofs.md#a-singleton-that-remembers-answers-is-read-under-its-lock),
one pass at a time. What a pass does beside asking is all that bands can do at once, and handing the lock from one thread to the next costs more than
asking alone. So a loop whose passes weigh less than 512 without the cache's function runs in order.

```gdscript piece
func ask() {
    answer = answer + sizes.size_of(name)
}
```

Asking a full cache in 8 million such passes took 0.24 seconds on one thread and 0.79 on four. With 50 steps of
arithmetic in each pass, bands take two thirds of the time running in order takes, and with 200 steps less than half.

**When it does not apply:** a pass whose own weight is a guess, which is [measured](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item).

**What a program can observe:** the time.

**Checked by:** tests/optimizing/a_pass_that_mostly_asks_a_cache_runs_in_order (low IR).

## A pass whose weight is a guess is measured on its first item

The [weight of a pass](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) is a guess when a loop inside it ends at
something only the item knows, such as the length of its own list. Such a loop counts as 8 rounds. So this loop asked
for 106 fillers before it ran in bands, though each of them works for a tenth of a millisecond, and 64 of them ran on one
processor:

```gdscript piece
func fill_all(fillers: List<Filler>) {
    fillers.each(fill)
}
```

Below the count a guess asks for, the driver now runs the first item alone, where the loop stands, and reads the
processor's counter before and after (`counted_ticks`, `of_an_item` in
`high_optimization_passes/banded_loops/measured_starts.spite`). `_bands_that_pay` (`lowering/pool_writing.spite`) then answers how many bands
the rest is worth:

- one band for each 100,000 ticks, about 30 microseconds, of the work left: the first item's time times the items left;
- never more than there are free processors: the works the pool hasn't finished are taken off. So a loop inside a band finds
  no processor free and runs in order, instead of starting threads by the hundred;
- under two bands, the rest runs in order.

An item of less than 100,000 ticks may only have been slow because nothing was in the cache yet. Then a second item is measured, and
its answer counts.

A pass whose weight is known is not measured: the count decides, and two items are enough when they are heavy. A block
that ends the program, such as the report a failed `crash` builds, counts as 256 at most: it runs once if ever, however
much it writes.

**Why it is right.** The first item runs before all others, as written, and the bands run what is left, so nothing about the
proof changes. A first item that stops the program stops it before another one starts. The time only decides how many threads
share the work, never what comes out.

**What it costs.** Two readings of the counter, about 60 ticks, and a load of
[the number of processors](#the-number-of-processors-is-asked-once). A first item that is slow for a reason of its own (it
opens a file, or the machine is busy) makes the driver start bands that don't pay. That is the worst case, and costs one start
of the bands each time the loop runs.

**When it does not apply:** a pass that weighs less than 256, a pass that
[appends to a list by chunks](proofs.md#a-list-the-function-made-is-appended-to-by-chunks), and an `each_x()` that a
counted loop repeats, whose rounds would come out of order. A list whose first
two items are light and the others heavy still runs in order. A `--debug-memory` build measures nothing, so what it
counts is the same in every run.

**What a program can observe:** the time.

## A pass that may skip its heavy part is measured

A weight is the longest way through a pass. For a pass that starts with a way out, that says little about what it does:

```gdscript piece
func think() {
    fallback _is_awake
    var step = 0
    while step < _steps {
        plan(step)
        step = step + 1
    }
}
```

Eight sleeping thinkers would start their bands every frame for nothing. So a pass counts as a guess, and
[its first item is measured](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item), when it may skip 256 or more of
its weight: work that stands after a statement that may return, one branch of an `if` that is that heavy while the other
isn't, or the right side of an `and` or `or` (`note_a_choice` and `may_return` in `proofs/work_weights.spite`). A branch that
stops the program doesn't count as a way out. Until an item is measured, such a pass counts as 256, the lightest that is
worth bands: what it may skip is no reason to start them. A pass that always does its work keeps the plain count, so eight of them that are heavy
start at once and no item runs alone first.

**What a program can observe:** the time.

## A light pass runs in as many bands as its items pay for

`particles.each_advance()`, where `advance` is five additions and an `if`, is worth nothing to a second thread over a
hundred particles and a great deal over a million. So a pass that writes its own item alone is
never refused for being light. What the compiler works out is how many items make one band worth starting, 100,000
units of weight divided by what one pass weighs, and the driver cuts the list into that many bands when the loop
starts: the count divided by the items of a band, and never more than the processors. A list too short for two bands
runs in order, as written, after one comparison: the driver calls the band's function once, for the whole list, and
asks for no table and no log, so the call can be put back in place of the loop, where the count is known to bound it
(tests/optimizing/a_short_list_of_numbers_runs_its_loop_directly). In a counted loop of one such pass the rounds count
too, since each band runs them all.

```gdscript piece
var x = 0.0
var speed = 0.0

func advance() {
    speed = speed - 0.0098
    x = x + speed * 0.001
}
```

**Each item is asked as it is run.** Where a pass writes more than its item, the driver reads every element's reference count before the first band
starts. For a light pass that read costs as much as the pass, since both wait on the same memory, so here the band asks
up to 64 items and runs the loop as written over them right after, when they're in the cache anyway. A list that runs in
order asks nothing: it goes through the loop as written. An item held somewhere else too is left out,
and once every band has joined, the program's own thread runs the ones left out, in order (the same band function, told
which items to take). A pass that touches its own item only doesn't care when the others ran, and an item the list holds
twice gets its two passes one after the other.

A pass that takes a `fallback` keeps the rule of
[the section on passes that write only their own item](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands): its counts are read first. One that weighs 256 or
more by a guess gets a band for every processor above the count the guess asks for, and
[is measured on its first item](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item) below it.

**The rule asks** that the passes write nothing but their own item, or only the item's own slot in a list of numbers.
A loop over a list of numbers needn't read its item first: `speeds[index] = speeds[index] + pulls[index] * step` is such a
pass, as long as it reads [no other slot of the list it writes](proofs.md#a-pass-that-writes-its-own-number-reads-no-other-slot-of-its-list).
A loop over positions also needs a weight that is not a guess. A pass that also writes what its item points at, its own
object, a singleton or a list it appends to keeps the limit of 256. So does one that reads or writes a link to an item of the same
class (`body.leader.height`); a class that only has such a link, which the pass never reads, is no obstacle, and one that puts another object in the item's slot.

**The code that reports a stop is not work of the loop.** `crash x` compiles to a test and a report that runs at most
once. The weight leaves the report out, so three plain loops over 1,000 numbers no longer start threads for it.

**What a program can observe:** the time, as in any band.

## A light pass is measured on its first chunk

The [weight of a light pass](#a-light-pass-runs-in-as-many-bands-as-its-items-pay-for) is counted before the passes that make it
lighter, so it can only be too high. A loop of 10,000 additions that takes 9 microseconds in order was started in bands, and
starting them took longer than the work. In an outer loop that price was paid in each round.

So where the count says that bands pay, the driver runs one chunk of the list alone first and reads the processor's counter
before and after (`lower_to_what_a_chunk_shows` in `high_optimization_passes/banded_loops/measured_starts.spite`). The answer
of `_bands_that_pay` for that chunk and the chunks left can lower the number of bands, never raise it. A chunk is a sixteenth of
the items one band is worth, at most 256. As with
[a first item](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item), a chunk that was very short is measured
a second time, and the second answer counts.

**Checked by:** tests/optimizing/a_light_pass_is_measured_in_chunks.

### A light guess is measured in growing chunks

A weight that is [a guess](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item) started bands on every processor once
the list was as long as the guess asked for. `points.each(turn)`, which turns a point by an angle whose sine and cosine are
worked out while compiling, weighs as if it called both, and 10,000 points took 18 microseconds in bands
and 8 in order. So where a guess asks for 1,024 items or more, the driver runs 32 items alone, then 64, then 128, and asks after
each chunk whether bands pay for what is left (`lower_to_what_growing_chunks_show`). As soon as they do, the bands take the rest;
otherwise the chunks reach the end of the list. The chunks grow because the first items may be the light ones: in a pass
whose item number *n* works *n* steps, the bands start a little later instead of never. The answer of the first chunk only counts when it's long
enough to be sure, since nothing was in the cache yet. A guess that asks for fewer items is of a heavy pass, and
starts its bands at once.

**Why it is right.** A chunk runs before all others, in the order written, and the bands run what is left. The time only
decides how many threads share the work.

**What it costs.** Two or four readings of the counter each time the loop runs (two for each growing chunk), and only where it would have started bands.

**When it does not apply:** to a pass whose weight is known to be 256 or more, whose loop gets a band for every processor, and in a `--debug-memory`
build, which measures nothing, so what it counts is the same in every run.

**What a program can observe:** the time.

**Checked by:** tests/optimizing/a_light_pass_is_measured_in_chunks.

## A stop in a band reads as in order

A stop names the calls that led to it. In a loop that ran in bands, this list named the compiler's own functions
(`run$band1$band_split`, as often as the bands had been halved), and it ended where the band's thread began, so the
callers of the loop were missing. It differed from run to run. Now it's the list of a loop that runs in order:

```text
spite.frame	jobs/job.spite:48	Jobs.Job	run_or_stop
spite.frame	jobs/jobs.spite:38	Jobs	run_or_stop
spite.frame	jobs/jobs.spite:73	Jobs	run_all
spite.frame	jobs/jobs.spite:13	Jobs	Jobs
```

- **Names.** The band is part of the function the loop stands in, so it has that function's name and the line in the loop. The
  calls between the two, and the function that splits the bands, have no line (`goes_on_in` and `splits_a_loop` in
  `diagnostics/made_functions.spite`). `jobs.each_run()` calls the library's own walk in bands (`_each_range_run$bands`), and that call
  keeps the line the program wrote.
- **Callers.** Before a band is handed to the pool, the splitting function notes where its own stack stands
  (`stack_noted`: the stack pointer, the frame pointer and the place in the code), with the note of the band it runs in itself.
  The band's thread keeps that note in a thread slot (`starter.slot`) while the band runs. When the report reaches the end of
  the thread's stack, it goes on at the note (`go_on_at_the_starter` in `lowering/fault_report_writing.spite`,
  `lowering/starter_notes.spite`).

**Why it is right.** The splitting function joins each band it started before it returns, so the noted frame and everything above it
stand still while the band runs. The report only reads that stack: it takes no lock, sends the starter nothing and waits for
nobody, so it doesn't matter whether the starter works, sleeps in its join, or stopped too and sleeps at
[the gate](#the-first-crash-stops-every-thread). The walk has a fixed most of steps over all the stacks together, so it ends even
when the memory it reads is damaged.

**What it costs.** For each band four stores, two writes and one read of a thread slot, a few nanoseconds beside the
microseconds of handing the band over. A program without bands has no slot.

**When it does not apply:** a call that the compiler runs beside its caller. The caller may have moved on, so the
list still ends at the place where it started, marked `started`. Which item stops first when several would is
[open in bands](#the-first-crash-stops-every-thread).

**What a program can observe:** the `spite.frame` lines of a stop (`spite_spec` test
`a_stop_reads_the_same_in_order_and_in_bands`; `every_band_stopping_at_once_ends_with_one_report` stops every band at once, 20
times, with a time limit).

## A counted loop of one banded pass runs its count inside each band

```gdscript piece
func advance_ticks() {
    var tick = 0
    while tick < 10 {
        orbits.each_advance()
        tick = tick + 1
    }
}
```

A `while` whose body is only a walk that [runs in bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands)
and the step of its counter (a local `Integer` counted by one up to a literal) starts the bands once: each band runs all
ten passes of its own elements, one element after another, and the counter ends at the bound, as the loop would
leave it. It is built as an `if tick < 10` that runs the passes `10 - tick` times and then sets `tick = 10`
(`high_optimization_passes/banded_loops/pass.spite`, which passes `10 - tick` as the rounds of `_each_range_advance$bands`).
The walk may be written in any of the ways a walk [runs in bands](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands):
`orbits.each(advance)`, a list function of the program, or a `while` over the positions with its `var index = 0`
before it (mortaro/spite#1143). `CountedRounds` (`counted_rounds.spite`) reads the outer loop, and the bands are made as for
the walk alone, with `10 - tick` rounds. A written-out body can see more than a member call can, so its count goes into the
bands only when the body doesn't name the counter, writes no attribute of the object it stands in, appends to no list from outside, and
changes neither how long the walked list is nor which list is walked. Otherwise each round starts the bands on its own.
Each pass writes only its own element and reads nothing another pass writes, so an element's ten passes in a row
leave every element as ten rounds over the list would. Below the count at which bands pay, or when an element is
held elsewhere too, the rounds run over the whole list one after another, as written.

A counter that is an attribute starts the bands every round instead: a pass may reach the object that holds it and
read it (`world.tick`), and within one band every round would find it where it stood when the bands started
(mortaro/spite#1303, `tests/unused/a_pass_in_bands_reads_the_counter_of_its_rounds`). No pass can see a local of the
function that starts it.

**What a program can observe:** the time; a checked operation that overflows reports its band's frames, as in any
band.

## A loop over a list's positions whose passes write only what they alone reach runs in bands

```gdscript piece
func optimized(low: LoweredProgram) {
    var index = 0
    while index < low.lowered_functions.count {
        var function = low.lowered_functions[index]
        if low.is_selected(function.key) {
            var pass = Pass(function)
            low.lowered_functions[index] = pass.transformed()
        }
        index = index + 1
    }
}
```

A `while` that counts a name up by one from where it stands to a list's `count()`, takes the item at that
position first and steps the name last, runs in bands when every pass writes only what it alone reaches. This is
the form of each of the compiler's own per-function passes: nothing is written for it, the loop is the loop as
written (`high_optimization_passes/banded_loops/position_loops.spite`).

**What has to hold.** The list is a library `List` of a class of the program, read through names the loop never
assigns. The body, through every function it calls, is proven by
[passes that write only what they alone reach](proofs.md#passes-that-write-only-what-they-alone-reach) with the
item as the band's own: it writes the item, anything it reaches through the item's attributes and lists, and
whatever it makes (a fresh `Pass` and its scratch lists), and its only write to anything else is the item's own
slot (`list[index] = answer`). It reads anything nothing in the loop writes (`low.is_selected`), assigns no name
declared outside it but the counter, returns nothing, and takes no `fallback`: the fallback ring is one object
under a lock, and bands taking fallbacks by the million wait on it (a test pass that takes one per element used 35
times the processor time of running in order), so a pass that takes one runs in order until each thread keeps a
ring of its own. A pass may also write attributes of the object whose function holds the loop when
[it writes them first](proofs.md#a-pass-that-writes-its-own-object-first-gets-a-copy-per-band): a proof's
`ranges = Dictionary<...>()` at the start of each function it proves.

**What the compiler writes.** The loop's body moves, as it is, into `<function>$band<n>(start, end, ...)` on the
same class, one parameter for each name it reads from outside; `<function>$band<n>$band_split` halves the
bands as the [bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) do, starting the upper half
on the pool, and each band takes [chunks](#a-band-that-finishes-early-takes-the-next-chunk) of the positions; the loop is replaced by a driver that counts the list, caps the bands at the processors (at most 64)
and at the positions left, runs in order below the count at which the bands pay (the work per band reaching a
million, and never under 64 positions, since the weights of passes that call through lists are rough and a small
list called often would start bands by the thousand), and leaves the counter at the list's count, as the loop
would. When a pass writes its own object, the driver first makes `<function>$band<n>$own_copy()` of it, each band copies
that again and runs its passes on its copy, and the band whose chunk ends at the list's count calls
`<function>$band<n>$own_copy_back(copy)` on the object.

**Why some of it is at run time.** Whether two items share something one pass writes is known only when the loop
runs. The proof records which classes and attributes the passes write through the item; when there are any, the
loop is asked `<function>$band<n>$held_alone(start, end, ...)`, by each band for the chunk it claims ([below](#each-band-checks-the-objects-of-a-chunk-before-it-runs-it)). It walks every item, and everything
reachable from it along attributes and list items that can lead to what is written, and asks that each object is
held exactly once (`_item_held_once$made`, `_is_held_once$made`, one load each). An object held twice has its chunk run in
order, after the bands. Only what can lead to a write is walked: a pass that writes only its blocks never walks the instructions, and a
text is never walked into, since no pass writes inside one (its word tables lead back to texts without end).
Every class that walk would visit is read before any walk is built, so a loop whose walk would have to follow an
attribute it cannot walk (a union, a function value, or a back reference that holds no count) runs in order instead.
A pass that [reads what another pass writes](proofs.md#a-pass-that-reads-what-another-pass-writes-runs-in-order)
runs in order too.

### A check walks only the ways its passes go

The walk before the bands follows an attribute of the program's own classes only when a pass reads it from an object
the pass owns, or writes through it (`Owned.Writes.owned_ways`, D5630, mortaro/spite#1569). Every object a pass writes
is reached that way, so it is still walked and asked whether it is held once. An attribute no pass goes through is
left alone, even when its class leads to a written one: each item of `orders.each_work()` may hold the one `catalog`
all of them only read a name from, and the loop runs in bands. Should a written object also hang below such an
attribute, its count says that two hold it, and its chunk runs in order. Attributes of the library's classes
are walked as the class rule says, since their functions are not read for this. Only the check of a loop over a list's
positions goes by ways (`Walks.go_only_by`); any other walk, such as the one that asks whether an item is held once,
keeps the class rule, since its proof notes no ways. A pass that writes through a `type` has every class that
stands behind it in the program walked, so its loop runs in bands too, and a chunk whose object the shared catalog
also holds runs in order; a loop whose classes can't all be walked runs in order as a whole. Checked by
tests/optimizing/a_shared_object_the_passes_only_read_keeps_the_bands (and two orders that share a part, which the
catalog holds too, answer as in order) and tests/optimizing/a_write_through_a_shared_object_keeps_its_walk (passes that
write through the shared catalog walk it, and a part one order owns and the next only reads keeps the loop in order)
and tests/optimizing/a_write_through_a_type_the_catalog_also_holds_answers_as_in_order.

### Each band checks the objects of a chunk before it runs it

The check used to walk the whole list on the program's own thread before the first band started. Where the passes reach
deep, as the passes over all functions of a program reach every instruction, one thread read all of that memory from
far away while the others waited, and then the bands read it again. Now a band that claims a chunk calls
`$held_alone(chunk, chunk_end, ...)` itself and runs the passes of the chunk right after, while it is all still in the cache.

**Why that is safe.** An item for which the check says yes is the only way to everything it may write: each object on the
way is held once. So no other pass can reach any of it, whenever that pass runs, and no pass can hand it to another one. An item that shares something
written with another item, or with an object outside the loop, sees a count of two, and so does the other item. Neither
runs in a band.

**What happens to a chunk with such an item.** The band marks it in a small table (`_parts_room$made`, a word for each
chunk) and claims the next one. Once all bands have joined, the program's own thread runs the marked chunks in the order of the list
(`$marked`). Their passes see each other's writes in order, and everything the bands wrote belongs to other items. So one
object held twice costs its own chunk, a few of several hundred, and not the whole loop its threads.

A chunk is marked as a whole and not item by item, because the answer may change: a pass may put one object in two places
of its own item, and asking again afterwards would call that item shared. The mark says what was run.

Lists the passes append to, and calls of a singleton that wait for the join, are kept by chunk, so a marked chunk's part
stands at its place in the order.

**When it does not apply:** the whole list is still checked first when the passes write their own object (each band has a
copy of it) or may change how long the list is. In a [loop of several rounds](#a-counted-loop-of-one-banded-pass-runs-its-count-inside-each-band)
a band asks once and runs all rounds of its chunk, and the marked chunks run one round after the other.

**What a moron can observe:** the time.

**Checked by:** tests/optimizing/a_shared_object_costs_only_its_chunk.

### A list still empty is held by its owner alone

A list never given an item holds the one [shared empty `Buffer`](#an-empty-list-holds-no-room-of-its-own), whose count
says that everybody holds it. Nothing writes into it: the first item appended makes the list its own `Buffer` first.
So the check asks of a `Buffer` whether it is held once or is the shared one, and a loop that fills each item's
empty list runs in bands as it does when the lists already hold something (mortaro/spite#1332). A list two items
share is still held twice itself, and runs the loop in order. Checked by tests/optimizing/each_items_empty_list_is_filled_in_bands.

### A check asks what its own loop writes

A list may hold `null` between its objects (`List<Leaf?>`). The walk passes over those, and a list whose items may be numbers isn't walked: its
loop runs in order.

The walk of a class is a function on that class, `$held_alone<n>`, and loops share it only when their passes write
the same classes and attributes: `<n>` is the place of that set in `HighProgram.writes_walks_ask_about`. So the walk of
`pairs.each(touch)`, whose passes write the bodies two pairs share, is never the one made for `pairs.each(weigh)`,
whose passes write only each pair's own weight (mortaro/spite#1308). Which classes lead to a written one is
settled over all the classes an item reaches before any answer is kept, from the written ones back to those that hold
them, so a class in a ring (`Branch` holds a `Leaf`, which may hold a `Branch`) is walked whichever of them is asked
about first.

An item that may be of several classes (a union or a `type`) is asked as well, by the class it has. One object that stands in two places
was enough to run a whole loop on one thread, and nothing showed it but the time, until
[each band checked its own chunk](#each-band-checks-the-objects-of-a-chunk-before-it-runs-it). That happened to the compiler itself: a list
of six calls, read once after the lowering and kept until the end, held six instructions a second time, and 17 passes over all
functions ran on one thread (a self-build took half as long again). The list is used up as it is read now.

The same holds for a list two items share. Calls copied into their callers kept the list of frames of the first, and every
address of one C library the places of its file name, so placing objects, static single assignment and two more loops ran on one
thread, a quarter of a self-build. Each instruction has its own lists now (`CallFrames.joined`).

A list without items [holds the one shared empty `Buffer`](#an-empty-list-holds-no-room-of-its-own), whose count is
never 1. The walk takes it as held once, by its address, since nothing writes into it: the first item gives the list a
`Buffer` of its own. Without that, one item with an empty list anywhere below it kept its whole loop in order, which
was nearly every loop over a compiler's or a page's objects.

**What a program can observe:** the time, and the same output and bytes. A pass that crashes reports its band's
frames; when several would crash, the one reported may be another than the first in the list's order. Not in
development builds, and not in the standard library.

**When it does not band**, the loop runs in order, and `--inspect=low-ir` has no `_parallel_` function for it.

## A loop over objects of different classes runs in bands

```gdscript piece
type Voice {
    sing: Function<Nothing>
}

func sing_all(voices: List<Voice>) {
    var index = 0
    while index < voices.count {
        var voice = voices[index]
        voice.sing()
        index = index + 1
    }
}
```

The items of a list may be of several classes, when its element is a `type` or a union. Each of them still writes only what it alone
reaches, so the loop runs in bands like [any other over a list's positions](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands).
The compiler knows the whole program, so it knows every class an item can have (`banded_loops/item_classes.spite`). It asks its questions of
all of them:

- **The proof** studies the pass once for each class: what `Bass.sing` writes, and what `Tenor.sing` writes. An object of any of these
  classes that a pass reaches some other way could be another pass's item.
- **The check** before the bands asks that each item is held once. It then walks from the item to what the passes write, and takes the way
  of the item's own class.
- **The weight** is known when every class does enough for a band, whichever it is. Otherwise
  [the first item is measured](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item).

`voices.each_sing()`, `voices.each(sing_one)` and a `map` run in bands the same way, since each of them is such a loop
([a walk is known by its loop](#a-walk-is-known-by-its-loop)).

**When it does not apply:** an item that may be null or a number, or one class among them that is a singleton. The report says so
(`its items are not all objects that are there, nor all numbers that are there`). Nor does it for a light pass, one that weighs less than 256, however long the
list is. Most loops over such a list are light, so they are weighed before they are studied, which keeps the compiler quick.

**What a program can observe:** the time.

### A short list whose objects something else holds too is compared with itself

```gdscript piece
var bass = Bass()
voices.append(bass)
var tenor = Tenor()
voices.append(tenor)
```

Here the function still holds `bass` and `tenor` in names, so each object is held twice, and a band that only asks whether its item is held once
leaves all of them for later. But the count is only asked because one object could stand in the list twice. So when an item is held more
than once and the list has at most 64 items, the band compares it with every other item (`banded_loops/lone_items.spite`). An object that stands
in the list once runs in its band; one that stands there twice is left for the program's own thread, as before.

It is asked where [each item is asked as it is run](#a-light-pass-runs-in-as-many-bands-as-its-items-pay-for): the pass writes its item and nothing
behind it. A longer list doesn't compare, since each item would be read once for every other. Checked by
`tests/optimizing/a_short_list_is_compared_with_itself`.

## A walk given a named function runs in bands

`particles.each(settle)`, `particles.each_with_index(place)`, `var energies = particles.map(measured)`,
`map_with_index`, and the same four on a `Range` (`(0..count - 1).each(show)`) run in bands when the compiler can
prove the calls independent, by the proof a [loop over a list's positions](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands)
uses. There is no parallel form to write and nothing to declare: the program writes the walk, and when the proof
fails it runs in order, as written (D184, D1758; mortaro/spite#777, #778).

```gdscript piece
var energies = particles.map(measured)
particles.each(settle)
```

**What has to hold.** The function passed is named where the walk is written (`measured`, `simulator.measure`),
or stands in [a local that only ever holds one](#a-local-that-only-ever-holds-one-function-is-that-function), and it takes exactly the element (and the index, for the `_with_index`
forms) and answers exactly what the list collects. The walked list is a library `List` whose elements are a class
of the program or a number, or a `Range`. Each call of the function is then a pass of a loop over the positions,
and the whole position-loop rule applies to it: it writes only what it alone reaches, reads anything nothing in
the walk writes, takes no `fallback`, and weighs enough for bands.

**What the compiler writes** (`high_optimization_passes/banded_loops/passed_walks.spite`). The walk is written out
as that loop, in the high representation only: the list and the function's receiver are read once into names of
their own (`walk$list1`, `walk$receiver1`), as the call read them once, and each position reads its element
(`_read_value`, or for a range `_value_at$made`, `from + position * step`, a function the compiler writes on `Range`)
and calls the function directly. A `map` makes its answer list first and fills it to the walk's count, asked once
(`walk$total`), with the
first element's answer, computed in order; each later position then writes its answer into its own slot
(`set_at`), the only write outside the pass the proof allows besides the walked list's own slot. These names and the
loop stand in a block of their own, so the hold on the list ends with the walk: a list replaced later in the same
function is let go right there (`tests/templates/a_list_walked_on_threads_is_let_go_after_the_walk`), and only the answer of a
`map` lives on. That loop is
handed to the position-loop banding, and only when it bands does it replace the call; otherwise the call to the
library's `each` or the map member stays exactly as it was. An `each` and a `map` are known by
[the shape of their loop](#a-walk-is-known-by-its-loop), never by their names (mortaro/spite#953, #1143): the
member the compiler writes for `map` is that loop, and so is a member a reopening of `List` writes the same way
under a name of its own.

**When it pays.** As for any loop over positions: the function must weigh 256 or more, and the walk runs in bands
only from the count at which the work per band reaches a million, and at least two. Below it the driver
runs the positions in order, after measuring the first when the weight is a guess.

**What a program can observe:** the time, and the same output and the same list. A crash reports its band's frames,
and of two calls that would crash either may be the one reported. A walk in bands has a function
`_parallel_List_of_X._each_range_<function>$bands...` in `--inspect=low-ir`. A walk given a function value from any other local, a
parameter or an attribute runs in order, since nobody knows what the function weighs. Not in development builds, and not in the standard library.

**Checked by:** tests/lists/own_walks_run_in_bands, tests/lists/a_walk_given_a_function_runs_in_bands.

## A local that only ever holds one function is that function

`var step = tend` and then `seedlings.each(step)` is `seedlings.each(tend)`. The high pass
`high_optimization_passes/known_functions` writes the function in place of the local wherever a call is given it, so the
passes after it see a named function: [a walk in bands](#a-walk-given-a-named-function-runs-in-bands) and
[a copy of the program's own walk](#a-walk-of-the-programs-own-given-a-named-function-runs-in-bands) (mortaro/spite#1786).

**What has to hold.** The local is declared once in its function, with a function of the same object (`tend`, not
`gardener.tend`, whose object could be another one by the time it is read), and is never assigned again.

**When it does not apply:** a build that holds the program for a reload. **What a program can observe:** the time.

**Checked by:** tests/lists/a_walk_given_a_function_runs_in_bands.

## A walk of the program's own given a named function runs in bands

```gdscript title=spite/list.spite piece
func visit(step: Function<$element_type, Nothing>) {
    var place = 0
    while place < count {
        var visited = get_at(place)
        crash visited
        step(visited)
        place = place + 1
    }
}
```

`seedlings.visit(tend)` calls a function that the loop doesn't know, so nothing can be proven about its passes. Before the
[loops are looked at for bands](#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands),
the high pass `high_optimization_passes/given_functions` therefore writes a copy of `visit` for `tend`, `visit$given0`. In place of
the function it takes the object whose function it is, and its loop calls `tend` directly. From there on it's a loop like any
other, which runs in bands or in order (mortaro/spite#1786).

**What has to hold.** The function that is called is the program's own (a function it adds to `List` too), takes exactly one
function value, and calls it in a loop. It does nothing else with it: it neither assigns it, keeps it nor hands it on. The
function given is named where the call is written, and takes and answers exactly what the call hands over and wants.

**When it does not apply:** a build that holds the program for a reload, and the library's own functions, whose walks have
[a way of their own](#a-walk-given-a-named-function-runs-in-bands). A walk of the program that is [written like the library's
`each` or `map`](#a-walk-is-known-by-its-loop) goes that way too. A call that hands over a function value from an attribute, or from a local
that [may hold more than one](#a-local-that-only-ever-holds-one-function-is-that-function), calls the function as written, whatever the walk weighs, since
nobody knows what the function weighs. **What a program can observe:** the time.

**Checked by:** tests/lists/own_walks_run_in_bands.

## A walk is known by its loop

The passes and proofs that work on a walk over a list or a range know it by what its member does, read from the
high representation of the member, never by the member's name (`high_intermediary_representation/walk_shapes.spite`,
mortaro/spite#1143, #955). A member written by hand in a reopening of `List` or `Range` that walks the same way
is banded, studied and proven as the library's `each`, `each_with_index`, `map`, `map_with_index` and
`each_<member>` are.

- **An each:** the member takes one function. It starts at position 0 and walks while the position is below
  `_length`, reading the item with `_read_value`, calling the function with it (and the position, when the function
  takes two), and adding one. On a range it starts at `from`, walks while `_reaches` says so, calls the function
  with the value (and a count from 0), and adds `step`. The library's own range walk is read too: it keeps whether
  it is still walking and the number `_final` answers, and takes the next number from `_after` until it has called
  the function with that last one.
- **A map:** the same walk, with a new list made first, the function's answer appended to it at each step, and the
  list returned.
- **An each over a member:** a member template that takes nothing and walks the positions as above, calling the
  bound member on each item.

Readers: the [bands for a walk](#a-walk-given-a-named-function-runs-in-bands) and for a
[walk over a member](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands), the proof that
[a list its callee only walks is never made](proofs.md#a-list-its-callee-only-walks-is-never-made), and the
[fixed-point loop](#a-fixed-point-loop-revisits-only-the-passes-whose-inputs-changed).

The names the shapes still read are those no body can tell: `_length`, `_read_value` and `append` are the list's
own storage, and a range's `from`, `step`, `_reaches`, `_final` and `_after` are what say which values it walks (its
`count` agrees with them).

## A fixed-point loop revisits only the passes whose inputs changed

Built in production builds (mortaro/spite#421); a build that can be inspected (every development build) or traces fallbacks runs the loop as written, so a debugging build shows every pass. A loop that repeats one
pass over a list until no pass changes anything

```gdscript piece
changed = true
while changed {
    changed = false
    studied.each(read_item)
}
```

runs, after the first round, only the passes whose own entries, or the entries of a callee they listed, changed
since they last ran (D2270). The program writes the loop; the compiler proves from the code, on every compilation,
that a skipped pass would read the same values and write nothing new ([the five obligations](proofs.md#a-pass-whose-inputs-did-not-change-is-skipped-in-a-fixed-point-loop)).

**What the compiler writes** (`high_optimization_passes/fixpoint_worklists`, right after the proof): in place of
the loop, a list of stale items and a round that walks the list in order. The first round runs every pass. A pass
runs when its item is stale; before it runs, its item leaves the stale list and the flag is cleared; when the pass
sets the flag, its own item and every item whose entry of a relation the proof used (an attribute
`Dictionary<item, List<item>>` the passes list callees in) holds it become stale. An item later in the list runs in
the same round, an earlier one in the next, as it would have in the loop as written; the rounds end when nothing is
stale, and the flag ends cleared. Who lists whom is read from the relations when a pass changes, so a callee listed
during the loop is followed too.

**Why the output is unchanged.** Every pass that runs, runs in list order, after the same passes the written loop
ran before it, with the same values; a skipped pass is one whose item and listed callees set no flag since it last
ran, so by obligations (1) and (4) nothing it reads changed and by (3) nothing it leaves behind is read, and it would
have written only what is already there. The written loop ends after a round where no pass set the flag; the
worklist ends when no pass is stale, which is that round with its no-op passes left out.

**What a program can observe:** nothing but time, and one line of the fallback ring: a pass that may take a
`fallback` (5) writes the ring when it runs, so after a round that skipped a pass the worklist adds
`spite.skipped<TAB><file>:<line><TAB><function>`, which a crash report prints in place of the repeated fallbacks
of the passes it skipped. Not for the standard library.

## A band that finishes early takes the next chunk

The passes of a banded loop are rarely even: the compiler's per-function passes over a list of functions spend most of
their time on a few large functions, and a band cut as one fixed slice of the list would leave its threads waiting
for the one that drew them. So no band owns a slice. The loop cuts what is left of the list into chunks, eight for
each band, and every band takes the next chunk not yet taken, runs its passes, and takes another until none is left;
a band whose chunks were light simply takes more of them. For `functions.each_lower()` over 1,000 functions on 32
bands, each chunk is 3 or 4 functions, and a band that drew the one huge function runs it while the others share the
rest.

**What the compiler writes.** The driver (the `$bands` function of a walk, or the block that replaces a loop over
positions) reserves eight bytes of its own frame, sets them to 0 and hands their address to the split (the
intrinsic `_claim_room$made`, a `FrameRoom` and a `Store` in the lowering), with the chunk size: the positions left
divided by eight times the bands, and at least one. The split halves the bands as before, but each band, instead of
running a slice, adds one to the claim count (`_claim_next$made`, a locked `xadd`, the `AtomicAdd` the counts use) and
runs the chunk it names, from the first position plus the chunk size times the count before the add, up to the next
chunk or the end of the list, then claims again, and stops at the first claim past the end. Every position is run by
exactly one band, since each claim answers a different count. The driver's frame lives until every band is joined,
so the claim count does too. With one band (a short list, an item held twice) the split runs the whole list in
order, as before, and claims nothing. Nothing of it is a library class or written in Spite source: it is the IR the
pass writes (`high_optimization_passes/banded_loops/position_loops.spite`) and two
intrinsics the lowering writes (`low_intermediary_representation/lowering/intrinsics.spite`).

**Why the output cannot change.** The proof that lets a loop band (each pass writes only its own item and what it
alone reaches, [passes that write only what they alone reach](proofs.md#passes-that-write-only-what-they-alone-reach))
already allows the passes to run in any order and at once; which band runs a position, and when, was never part of
what a program sees. A counted loop of one banded pass runs all its rounds over each chunk, as a band ran them over
its slice.

**When it pays.** A claim is one locked add, about as dear as a count of a shared object, and a band makes one per
chunk; eight chunks for each band are 8 locked adds per thread against at least the million units of work the bands
already ask for, and they leave at worst one eighth of a band's share, or the heaviest single pass, as the tail
the other threads wait for.

**What a program can observe:** the time. As in any band, a crash reports its band's frames, and of two passes that
would crash, either may be the one reported. Not in development builds.

## Independent calls in a row run at once

Two or more declarations in a row, each `var name = receiver.function(arguments)`, where every call is proven quiet
work (the proof [calls that share nothing written](proofs.md#calls-that-share-nothing-written)) and no argument
reads a name an earlier one of them declares, run at once: every call but the last is started on the
[pool](#pool-work-runs-on-a-thread-the-program-keeps) with the IR's own work node (the `into_handle` conversion,
as the bands start theirs), the last runs on the calling thread, and each started one is joined (the `join`
conversion) right before the first statement that reads its name, or that holds a `return` or a `crash`, whichever
comes first; a call that may halt is joined right after the run, so nothing the program does after it shows before
its crash. Nothing is written in the program: the high pass `high_optimization_passes/overlapped_work` rewrites
`var left = mixer.blend(3)` into a handle local `left$running` and a `var left` that joins it.

```gdscript piece
func blend(seed: Integer): Double {
    var total: Double = 0.0
    var step: Double = seed
    var index = 0
    while index < 1_000_000 {
        total = total * 0.999999 + step
        index = index + 1
    }
    return total
}
```

`var left = mixer.blend(3)` then `var right = mixer.blend(5)` start `left` on a pool thread and run `right` on the
calling thread.

**Checked by:** tests/optimizing/calls_that_write_apart_run_at_once.

### Independent calls run at once wherever they stand

The calls needn't stand side by side (mortaro/spite#218):

```gdscript piece
var left = mixer.blend(3)
console.print("mixing")
var right = mixer.blend(5)
```

`left` is started, the line is printed, `right` runs on the calling thread, and `left` is joined where it's read. Nothing changes its place, so
nothing that the program shows does either. A statement may stand between two calls when it reads no name that one of them gives a value to, and

- it declares a number that it works out alone, without anything that could halt; or
- none of the calls before it may halt, and it isn't an assignment and holds no `return` and no `crash`. If one of them could halt, its report would now come after what the
  statement shows, so such calls stay in order.

A light call between two heavy ones is such a declaration as well, if it can't halt.

**When it pays.** Each call is weighed as the bands weigh a pass, on the high representation (`proofs/work_weights.spite`:
each statement 1, a loop's body times its bound, the literal it is counted to, the number a named constant nothing
writes holds, or 8, a call what its function weighs), and the run is overlapped only when every call weighs at least a million, the work the bands ask of each
band they start. Otherwise the run stays in order, as written, unless
[its size can be asked for while the program runs](#a-size-known-only-while-the-program-runs-is-asked-for-first).

**Why the output cannot change (mortaro/spite#222, D1747).** Quiet work shows nothing but its halt: it prints
nothing, touches no file, socket or process, records no fallback (a fallback writes the fallback ring and goes on),
reads only its arguments, its own locals and numbers that never change, writes only its own locals, and calls only
quiet work through `this`.
It may halt: a `crash`, whole-number arithmetic that keeps its overflow or divisor check, and a narrowing of one
number into another. Its answer is a number, so what the program reads after the join is the value running in
order gives, and nothing that runs meanwhile can be seen by it or change it. When overlapped work crashes, the first
crash that happens stops the program at once ([the first crash stops every thread](#the-first-crash-stops-every-thread)),
so of two pieces of work that would both crash, either one's report may be the one printed. Anything the proof
cannot show runs in order.

**What a program can observe:** the time, threads the pool starts, and which of two crashing pieces of work
reports. Not in development builds, and not in the standard library.

**Checked by:** tests/optimizing/overlapped_work_wherever_it_stands.

## Calls in a row that write apart run at once

```gdscript piece
var first = Worker(3)
var second = Worker(5)
first.work()
second.work()
```

`work` writes the object it's called on, and what that object holds. So two such calls can run at once when neither can see what the other
writes (mortaro/spite#109, mortaro/spite#218). All but the last are started on the pool, the last runs on the calling thread, and all are joined
right after it, before anything else happens. The pass is `high_optimization_passes/calls_apart`, and
[its proof](proofs.md#calls-in-a-row-that-write-apart) finds two reasons for calls to be apart:

- **By what they name.** `terrain.grow()` writes `Terrain.height` and `music.play()` writes `Music.beat`. Nothing one writes has the same class
  and the same attribute as anything the other reads or writes, so nothing is asked while the program runs. The same goes for two functions of one
  object that use different attributes of it: `grow()` and `play()` of one `Game`, in the entry class too. What both only read is never in the way.
- **By who holds it.** Two `Worker`s write the same attribute, but of two objects. There the program asks first: each of the two objects, and
  each object on the way to what they write, must be held once. Then neither can reach what the other writes. Otherwise the calls run as written. Two functions
  of one object that fill two lists of it are asked the same about the lists. A list used as [a set, a queue or a heap](#a-list-used-as-a-set-keeps-a-hash-index)
  keeps that form, since the pass runs after the ones that give it: building an index is then a write like any other. The question is
  the one [the bands ask of their items](proofs.md#passes-that-write-only-what-they-alone-reach).

A call takes part when it is a statement of its own or gives a number to a new name, is called on the function's own object, an attribute of it
or an object that the function made, is handed only what's already there, and weighs at least a million, as
[independent calls](#independent-calls-in-a-row-run-at-once) do. Between two of them only numbers may be worked out.

**When it does not apply:** the work prints, reads a file or calls a library; it uses a singleton; it takes a `fallback` whose place a crash report would show;
it may let go of an object whose end runs code (a `dispose_foreign_resources()`); it is handed what an earlier call writes or answers; or both calls
[keep one constant text](proofs.md#two-calls-that-keep-one-constant-text-stay-in-order) every few steps, which two threads do slower than one. The report names each pair of heavy calls that
stay in order, with the reason, under "Calls run one after the other", and each run that was split under "Calls run at once".

**What a program can observe:** the time, and which of two crashing calls reports
([the first crash stops every thread](#the-first-crash-stops-every-thread)). Not in `--hot-reload`, `--repl` or `--development` builds.
Checked by `tests/optimizing/calls_that_write_apart_run_at_once`, `tests/optimizing/calls_that_may_meet_run_in_order` and
`tests/optimizing/objects_shared_deep_down_are_written_in_order`, and `tests/optimizing/calls_at_once_keep_the_form_of_a_list` for the lists.

### A size known only while the program runs is asked for first

```gdscript piece
func walk_twice(rounds: Integer) {
    var left = walked(rounds)
    var right = walked(rounds)
    console.print(left, right)
}
```

How much `walked(rounds)` does depends on a number that the compiler doesn't know (mortaro/spite#221). It knows what one round weighs, though. So it works
out from how many rounds on a call weighs a million, and the program compares the number with that before the calls: with rounds of weight 12, `rounds` must be
at least 83,334. If so, the calls run at once; otherwise they run as written (`calls_apart/size_asked.spite`).

The number may be handed over, be an attribute of the object, or be the count of a list whose items weigh 256 or more each. The loop that counts to it may stand in the
called function or in one it calls, and inside a loop whose rounds are known. When several loops qualify, the one that needs the fewest rounds is asked about.

**What it costs:** one comparison, and the calls are in the program twice. **When it does not apply:** the loop stands behind an `if`, doesn't start at a written number, or counts to something
the called function works out itself. Nor does it for the loop of a `copy()` or a `deep_copy()`, since [a copy that nothing changes](#a-deep-copy-nothing-changes-is-the-original)
costs nothing as long as no thread reads its original. **What a program can observe:** the time.

## The first crash stops every thread

A program that runs threads (the pool, the bands, a foreign callback) halts once, with one report: the first thread
to crash claims a gate and every other thread that crashes after it sleeps until the program ends (D1747). The gate
is eight bytes of state named `crash.gate` and the compiler-written function `_crash_gate`
(`low_intermediary_representation/lowering/crash_gate_writing.spite`): it compares and exchanges the gate from zero
to the calling thread's identity, returns when it won or already holds it, and otherwise sleeps for good. Every way
a program halts enters it first: the shared stop routine, a stop with values, a library that cannot be opened, a
halt the compiler writes (`MachineWriting.halted`), and `Spite.Fault.crashed`, the first line of every crash report,
before any of the report is written, in every program threads can enter
([Whether threads can enter is asked before lowering](#whether-threads-can-enter-is-asked-before-lowering)). A
program with no thread writes no gate and pays nothing.

**Checked by:** tests/lists/every_band_stopping_at_once_ends_with_one_report.

## A singleton the entry class makes is never tested again

The entry class's attribute defaults run before any other code of the program: a singleton they make on every path
(`var counter = HitCounter()` in the entry file) is made before the entry function starts. Every function that
cannot run before those defaults end reads such a singleton's slot without testing that it is made, and the load of
the slot is known never to change, so it moves out of loops and is shared across calls and writes. When the
singleton never changes after it is made (no function but its constructor assigns its attributes), the loads of its
attributes are known never to change too; so is the load of any one attribute nothing assigns after its singleton is
made (a number, `Boolean`, enum or object, not a text), however its other attributes change, so `settings.limit` in
a loop that also calls `settings.add(...)` is read once before the loop.

The functions that may run before the defaults end are found by following calls and function addresses from what
the program's start calls up to and including the defaults, the fault handler and every singleton's destroy at
exit; any function one of them reaches keeps every test. A function value is called only through an address taken
by code that ran before, so following the addresses taken is enough.

```gdscript piece
var counter = HitCounter()
var settings = Settings()

func ThreadSafetyForSingletonsTheCheapestSafeForm() {
    var rounds = count_on_four(1000000)
    var name = settings.name()
    var total = counter.total()
    console.print(name, total, "after", rounds, "rounds")
}
```

`Worker.run`, which reads `settings` and `counter` a million times on each of four threads, tests neither: the
loop reads the step once before it starts and finds the counter's slot once.

**When it does not apply:** a singleton made only by some paths of the defaults, or not by the entry class at all
(then [made on first use](#a-singleton-is-made-on-first-use-by-a-function-of-its-own) as before), and every function
the defaults, the fault handler or a destroy can reach. **What a program can observe:** only the time.

A quiet singleton (its defaults and constructor only assign its own attributes from pure values, and no `dispose_foreign_resources()` of
the program can meet it) read in a loop is tested once before the loop instead: making it earlier cannot be seen, and once made
its slot never changes, so the loop reads the slot once. What a `dispose_foreign_resources()`
meets is followed by `untouched_attributes/drop_reach.spite` ([attributes nothing writes are rebuilt where
read](#attributes-nothing-writes-are-rebuilt-where-read)). Only such a `dispose_foreign_resources()` could see in which order the singletons
go at the end. This is not done in a `--debug-memory` build, where making
a singleton a loop that never runs would have made counts one more allocation (`singletons_made_on_first_use_never_counted`
went from 15.5 ms to 13.9 ms).

## A chain of loops over lists runs as one loop

`lamps.filter_is_lit().sum_brightness()` makes no list in between: the high pass
`high_optimization_passes/fused_chains` writes one function on the first list's class,
`_fused_filter_is_lit__then__sum_brightness`, and calls it on the first list. The function is the first step's body with
the next step's loop body standing where the first step appends, and so on down the chain. A program sees only the
order: each element's members run before the next element's.

The pass knows no function by its name and no shape of a body, such as a filter. It works on the high representation,
after names and types are resolved, and asks `Step` (`fused_chains/step.spite`) two questions about each function:

| Question | It holds when |
| --- | --- |
| Does it take each item once? | it answers something, its only loop at the top starts at 0, runs while the position is below the list's count and steps on by one last, and nothing else names the list, but for reading the item at the position and for the words of a crash. Before the loop it only starts locals, whatever the values do: they are [worked out first](proofs.md#what-a-later-step-is-given-is-worked-out-first) |
| Does it only gather a list? | it makes one new list, appends to it in one place in its loop, answers it at the end, and does nothing else with it. After the append, the rest of the pass only counts in locals, since the next step's body stands before it |

A step in the middle answers yes to both, the first step too, and the last one only to the first. The functions are
`List`'s own or those a program adds to `List`, with a member bound (`filter_is_lit`), a function passed (`filter(f)`)
or neither (`copy()`). How the parts are put together:

- **The item.** Where the step before appends a local, the next step reads that same local. Where it appends a value it
  works out, as a `map_` does, the value gets a local of its own, which lets go of it at the end of each pass.
- **A `return` in the loop**, as in `find`, ends the whole chain. Only the last step may have one.
- **The position.** A step that names its position elsewhere (`map_with_index`, `find_index_by_`) keeps a counter of its
  own, which counts the items that reach it.
- **A step with no loop** that only reads its list's count (`filter(f).count`) is a counter as well.
- **The words of a crash.** A report shows what the function can see, the list's `_length` among it. A later step has no
  list of its own any more, so its report shows the first list's (`tests/lists/a_merged_step_reports_its_list`).
- **`values()` and `keys()`** of a `Dictionary` answer a copy of a list the object holds. A library function that is one
  such answer is opened where it is called, so the copy is the chain's first step and the loop walks the held list. A
  program's own function of that form is not opened: a reload swaps it alone, and its callers would keep the old body.
- **Names.** The parameters and locals of the second step end in `$step1`, those of the third in `$step2`. The name of the
  merged function lists its steps with `__then__` between them, which no name a program writes can hold. So one name on
  one class is always the same functions in the same order, and a second chain of the same steps calls the same loop
  (`tests/memory/chains_with_the_same_words_are_their_own`).

Every one of these questions is asked of the function as it is built, never of the source's tree. The declaration is asked
for three things that are no question about a shape: whether there is a body to build at all, the file and line a crash
names, and whether the library wrote the function.

Four of `List`'s members are known by name, from `Symbols.LibraryMembers`: `_length` and `count`, which both say how many
items there are, `_read_value` (or `get_at`), which reads one, and `append`, which adds one. They are the words a loop
over a list is written in. A shape can't stand in for them: `_length` is a number like `_capacity`, `_read_value` has no
body, since each generator writes it, and `append` writes past the end, counts and tells who listens, three things the
merged loop leaves out as one because the function is `append`. No step is known by its name.

`Step` reads a body no other pass has changed: `FunctionBuilding.need_a_plain_body` builds the function a second time and
hands it to the pass alone, `BodyCopy` copies it, and the merged function goes the way of every new function (observers,
ranges). A crash in it shows the place and the function of the last step a program wrote, or of the last step when the library has
them all.

```gdscript piece
var total = lamps.filter_is_lit().sum_brightness()
console.print(total)
```

calls `is_lit` then `brightness` on the first lamp, then on the second (`tests/lists/list_chain_order`), and allocates no
list for the filtered lamps.

The steps the fused call replaced are not compiled when nothing else calls them
([below](#a-function-only-a-replaced-call-reached-is-not-compiled)).

The fused loop reads the first list in place when nothing its steps run or are given can change
that list ([a fused chain leaves its first list](proofs.md#a-fused-chain-leaves-its-first-list)). Where one may
append to it, remove from it or write its items, the receiver of the fused call is the library's `_copy_to_walk` of the first
list, which nothing else holds, so the order stays the language's
(`tests/lists/a_chain_over_a_list_its_member_appends_to`, `..._removes_from`, `..._writes_an_item_of`). The call is
marked (`Call.copies_for_a_chain`) so a reload can take it off again. A map that ends such a chain is not run in bands.

What a step writes never decides whether a chain is one loop (mortaro/spite#1714): a proof that can't be made costs a copy, and the
order is the same. Nor does what a step does before its loop: the values every step starts with are
[worked out before the first item](proofs.md#what-a-later-step-is-given-is-worked-out-first), also when that prints or waits.
`_copy_to_walk` is a function
of its own, so a program that replaces `List.copy` changes neither the order nor the items a chain visits
(`tests/lists/.programs/a_chain_walks_every_item_beside_an_own_copy`). The copy is made before the arguments, which change
nothing, since the compiler refuses a call or a getter that does something there; the proof reads by class, so it may still
ask for a copy no argument needs.

Every build fuses, a build that swaps code included (mortaro/spite#1177): the order is the language's rule, not a
speed-up (`tests/style/fused_order`, `tests/reloading/fused_order_hot_reload`, `tests/failure/fused_order_crash`). The loop holds no member's
body and no passed function's, only a call of it, so a reload swaps that one alone and the loop calls the new one, and in such a build the
loop never goes past the count the list had when it started
([hot_reload.md](hot_reload.md#a-reload-asks-again-which-chains-are-one-loop)).

`tests/proofs/every_step_of_a_chain_keeps_its_order` prints the order for every template and every loop of `List` behind a
`filter_`, for a program's own steps and for each kind of argument, so a step that stops joining shows there.

**Where a chain ends:**

- A walk that answers nothing, `each(f)`, `each_` or one of the program's own, runs on the list the steps before it made,
  so what it writes changes no answer of theirs, and it may run in bands
  (`tests/other_languages/a_walk_without_an_answer_waits_for_the_chain`).
- `sum()`, `sort_by`, `reverse` and a program's step that divides by the list's `count` at its end ask their list for
  more than each item.

**Not built:** a loop a program writes in a class of its own that fills a list and answers it. Its order is what the program
wrote, so it may join only when a changed order cannot be noticed, and there is no proof for that yet.

### A map by a member is such a walk too

`particles.map_energy()` asks every particle for its `energy`. When `energy` is worked out by a function (`func get_energy(): Integer`),
that is the same loop as `particles.map(energy_of)`, and it runs in bands by the same rule.

- `is_a_member_map` in `walk_shapes.spite` knows the loop, and `FirstAnswer.asked_with` asks the element itself where a named function gets the element.
- It holds for a list whose items are a class of the program that isn't null and isn't a singleton.
- An attribute without a function is only read. A band would cost more than the copy, so that map stays in order.

It can end a chain as well: `particles.filter_is_awake().map_energy()` is built in [both forms](#a-map-that-ends-a-chain-runs-in-bands-over-a-long-list).

### A map that ends a chain runs in bands over a long list

`numbers.filter(is_prime).map(mixed)` is one loop, and one loop runs on one thread. Alone, `kept.map(mixed)`
[runs in bands](#a-walk-given-a-named-function-runs-in-bands) when `kept` is long and `mixed` is heavy enough. So where the
map would run in bands, the program holds both and asks the length of the first list each time:

```gdscript piece
var answers = numbers.filter(is_prime).map(mixed)
console.print(answers.count)
```

is built as if this were written, with 134 worked out by the compiler:

```gdscript piece
if numbers.count > 134 {
    var kept = numbers.filter(is_prime)
    var answers = kept.map(mixed)
} else {
    var answers = numbers._fused_filter__then___map_to_Integer(is_prime, mixed)
}
```

**The rule is the bands' own.** Nothing is weighed or measured in a new way:

- `banded_loop` judges the map as it judges any, with the same proof and the same [weights](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands).
  Where it refuses, the chain stays one loop.
- The length is the count from which that map may start bands: the count they pay from, or 2 where
  [the first item is measured](#a-pass-whose-weight-is-a-guess-is-measured-on-its-first-item). No more items than the first list
  has can reach the map, so a shorter list never gains from a list in between.
- Over a longer list the steps before may keep only a few items. Then the map runs in order, and the list in between holds no
  more than those few.
- The list in between has a price, one `append` for each item kept. A map that weighs less than `append` does keeps the one
  loop at every length (`weight_of_a_kept_item` in `banded_loops/maps_by_length.spite`).

**Which maps.** The last step is a map by its loop, given a function named where the chain is written or [a member](#a-map-by-a-member-is-such-a-walk-too), and the chain is the
value of a `var` or is returned at once, as for any walk in bands. The steps before it have to be such that
[no program can see them run first](proofs.md#a-map-may-wait-for-the-steps-before-it). `fused_chains/maps_apart.spite` asks that
and keeps both forms in `HighProgram.merged_maps`, which `banded_loops` reads.

**Measured** on 4 processors, one chain in microseconds, `mixed` with 500 rounds, `mixed_a_little` with 20, `tripled` with
none:

| Chain | Items | One loop | Filter, then the map in bands |
| --- | --- | --- | --- |
| 98% kept, `tripled` | 1,000,000 | 7,400 | 11,400 |
| 98% kept, `mixed_a_little` | 1,000 | 80 | 80 |
| 98% kept, `mixed_a_little` | 1,000,000 | 82,000 | 37,000 |
| 98% kept, `mixed` | 1,000 | 2,570 | 940 |
| 2% kept, `mixed` | 1,000 | 55 | 55 |
| 2% kept, `mixed` | 1,000,000 | 55,900 | 21,800 |

**What it costs:** the code of both forms, and a comparison for each chain. A map whose weight is a guess makes the list in
between from three items on, also when its first item then turns out to be light.

**When it does not apply:** a step before the map that may be seen, such as a `filter` that prints; there the chain is one
loop. So is a chain that is handed straight to another call, and every chain of a
build that swaps code. **What a program can observe:** the time. Checked by
`tests/optimizing/a_map_that_ends_a_chain_runs_in_bands_over_a_long_list` and `tests/optimizing/a_map_waits_only_for_steps_nobody_sees`.

### A heavy filter runs in bands

`numbers.filter(is_rare)` and `plants.filter_is_tall()` read each item, ask it one question and append the ones to keep. When
that question is heavy, the answers can be worked out on every processor (mortaro/spite#220):

```gdscript piece
func rare_ones(numbers: List<Integer>): List<Integer> {
    return numbers.filter(is_rare)
}
```

is built as if this were written:

```gdscript piece
func rare_ones(numbers: List<Integer>): List<Integer> {
    var rare = List<Integer>()
    var index = 0
    while index < numbers.count {
        var number = numbers[index]
        if is_rare(number) {
            rare.append(number)
        }
        index = index + 1
    }
    return rare
}
```

and that loop [runs in bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) like any other, each band appending
[to a list of its own](proofs.md#a-list-the-function-made-is-appended-to-by-chunks). The lists are joined in the order of the
items, so the answer is the same list. The same proof and the same weights decide, so a light question stays in order.

**Which filters.** One known by its loop (`WalkShapes.is_a_filter`), given a function named where it is called or a member, whose
list is the value of a `var` or is returned at once. A walk that makes its list with a `map`, and a chain that ends in one, may be
returned at once too: the value gets a name first.

**When it does not apply:** a question that changes something another item's question may read, such as a counter, and a list
handed straight to another call. There the filter is called as it was. **What a program can observe:** the time. Checked by `tests/optimizing/a_heavy_filter_runs_in_bands`.

### A heavy chain stays in order

`particles.filter_is_awake().sum_energy()` is one loop that adds as it goes, so it runs in order however heavy `energy` is: only a chain that
ends in an `each` or a `map` runs in bands, and one that ends in a `map` only when its list is given to a `var` or returned and nobody can see
the steps before it run first (mortaro/spite#220). Its low representation has no band function for it (`tests/optimizing/a_heavy_chain_in_order_is_named`).

A chain that ends in an `each` isn't built as one loop: the steps before it make their list,
and the `each` [runs in bands over it](#a-walk-given-a-named-function-runs-in-bands).

## A function a program writes joins a chain

Two functions of a program that loop over a list are one loop too, when the first only gathers a list that the second
only walks (D5681). The example of mortaro/spite#1943:

```gdscript piece
func first_large_one_of(teams: List<Team>, wanted: Integer): Team? {
    var large = larger_than_one(teams)
    return first_of_size(large, wanted)
}
```

`larger_than_one` appends the teams larger than one to a new list and answers it, and `first_of_size` answers the first one
of the size asked. Built as written, the first loop makes a list of every large team and the second looks for one in it.
`fused_chains` makes one loop of them that makes no list and ends at the first team that fits.

It asks what the functions do, never who wrote them or what they are called:

- **A function that walks its first parameter** is a step like a function of `List`, when that parameter is a list it
  never assigns, and the body never names the object the function belongs to. `fused_chains/program_steps.spite` copies the
  body onto the list's class, with the parameter read as the list, and `Step` asks the two questions of the section above of
  that copy. The copy is never built: only its body stands in the merged loop, and a crash in it names the function as written.
- **A function that answers one call on its list**, as `first_of_size` does once the compiler has written
  `return all.find_by_size(wanted)` for its loop, is opened where it is called, when every other argument is a name, an
  attribute or a constant, so that nothing runs in another order. `fused_chains/opened_call.spite` gives the function's own
  names a mark first and puts the arguments in their place after it, since an argument may hold a name of the function's
  (`wanted.size`) or the caller's own object (`wanted_size`).
- **A local given once** to the call on the next line is handed on to it (`fused_chains/given_lists.spite`), when the
  local is read nowhere else and the chain that results is merged.

A chain a program writes this way runs in the order it is written, each function to its end before the next one starts, so
it is merged only where [nobody can notice](#loops-a-program-writes-stay-in-their-order-where-it-shows). A build that swaps
code keeps every function apart, since a reload swaps each alone.

## Two loops in one function are one loop too

The same holds for two loops that stand in one function, when the first fills a new list and the next line walks it:

```gdscript piece
var large = List<Team>()
var index = 0
while index < all.count {
    if all[index].size > 1 {
        large.append(all[index])
    }
    index = index + 1
}
return large.find_by_size(wanted)
```

`fused_chains/gathering_loops.spite` takes the three lines that make the list, start the position and walk a local list out into
a step of their own, which is the body of a function of the walked list: the other locals the loop reads are its parameters.
Then the list is [handed on](#a-function-a-program-writes-joins-a-chain) and merged as a chain. Where that is not done, the lines
stay as they were. The loop may not write a local that it does not declare, whether it reads it or not, and the position may not
be read after it. The step has no code of its own, so the lines also stay when the merged loop would leave it out, as for a
loop over every second item.

## Loops a program writes stay in their order where it shows

A chain of `List`'s own functions calls its steps interleaved, and that order is the rule (D3350). Functions a program writes
one after the other run in that order. So when such a chain holds a function a program wrote, or a local was handed on to it,
`fused_chains/in_order.spite` asks every step, with `fused_chains/quiet_step.spite`, whether running it interleaved could be
seen. A step can be seen when it

- calls a function other than reading a list of the library's, since that may print or write what another step reads. A `[]` or
  a `count` of a class of the program's own is such a call,
- makes an object other than a new list, whose defaults or constructor may do anything,
- writes an attribute or through a shape,
- waits,
- or may stop the program, by a `crash`, a number that may not fit, or a division by what may be 0: the merged loop may have
  left that item out, or have done another step's work first.

The same is asked of what the later steps are given, as `at_least(large, shrinker[0])`: the merged loop works it out before its
first round, and as written it comes after the whole first loop.

Then the functions run as written. `tests/optimizing/loops_a_program_writes_stay_in_order_where_it_shows` has a producer that
prints, one that writes, one that waits, one that may stop and one that is quiet, and reads in the optimised code which of them
became one loop. `tests/optimizing/loops_a_program_writes_answer_as_written` has the quieter ways to be seen.

## A parameter every call passes the same constant is that constant

A function every call of which hands a parameter the same constant runs as if the constant were written there,
and so does an attribute every write of which is one of a few constants: an `if` the constant decides runs only
its branch, and a function only the other branch called is not compiled (D4930, mortaro/spite#930).

```gdscript piece
func load_file(path: String): Boolean {
    _close_library(handle)
    handle = _open_library(path)
    return handle != 0
}

func _open_library(path: String): Long {
    if path == "kernel" {
        return _kernel_handle
    }
    var located = _located(path)
    return located
}
```

A Linux program opens only `"kernel"` (through `Linux.Kernel`, which every program reaches for its faults), so
`_open_library` is `return 1`, `handle` only ever holds 0 or 1, and `_close_library`'s `fallback library_handle != 0
and library_handle != _kernel_handle` always returns: none of the ELF loader, the system linker or their dictionaries
is compiled. Measured on tests/strings/short_text_allocations built for Linux: 1117 functions and 2 656 392 bytes before, 716
functions and 1 080 680 bytes after; the same program with the loader cut out of the library is 656 functions. The
builder's frame starts ask the same walk which functions can run, so a wait only the loader has does not hold a frame
(tests/attributes/state_machine_keeps_written_order on Linux).

How it works (`high_optimization_passes/passed_constants`, the first whole-program pass): a walk from the entry, the
functions the compiler calls by name and the functions it cannot follow (see
[proofs.md](proofs.md#a-parameter-every-call-passes-the-same-constant-is-that-constant)) follows only the branches
that can run, joining into each callee's parameters what each call hands it, into each attribute what each write
gives it, and into each function's answer what each `return` gives, at most 8 constants each, re-walking a function
when something it reads grows. Then each decided `if` is replaced by its branch (what follows a branch that
returns goes too), and the functions the walk never reached leave `HighProgram.built_functions`.

A condition may put its constants in order (`_listeners > 0`), and one side alone decides an `and` or an `or` whose
other side is not known. So a `ForeignCallback` made only behind such an `if` is not compiled, and the singleton it
would have reached from another thread takes no lock (mortaro/spite#198).

**When it does not apply:** a build that holds the program for a reload (every development
build), a parameter of a function taken as a value, called through a shape or by the compiler, and a condition
that calls something. **What a program can observe:** a smaller executable, the studies after it finding more, and
nothing else.

## A function only a replaced call reached is not compiled

A high pass that replaces a call ([fused chains](#a-chain-of-loops-over-lists-runs-as-one-loop),
[bands](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands),
[folded dictionaries](#a-dictionary-written-out-and-only-read-by-literal-keys-is-folded)) leaves the function that
call reached built. The high pass `high_optimization_passes/unreached_functions` drops each such function nothing
else reaches (no call, no object made with it, no function value, no question asked about it, no call through a
shape of its name, and no read through one that it answers as the getter), and then each function it called that is a
template's copy, of the same class, or the same step of a written function in another class (the copy of a list calls
the copy of its item), under the same test, so the executable carries only code the program can run. A function is asked
about again each time one that called it goes, since that one may have been its last caller. The pass runs a
second time after [shared copies](#a-deep-copy-nothing-changes-is-the-original), for the calls that pass replaced.

```gdscript piece
var lamps = List<Lamp>()

func total(): Integer {
    return lamps.filter_is_lit().sum_brightness()
}
```

compiles `_fused_filter_is_lit__then__sum_brightness` and not `filter_is_lit`, which nothing else calls.

**When it does not apply:** a constructor, `dispose_foreign_resources`, a value's text and the functions the lowering calls by
name (`_read_value`, `_settled`, `_attribute_defaults`) are kept, and so is a function another class's function
called that nothing else reaches. A class whose objects only a dropped function made keeps its layout. **What a
program can observe:** a smaller executable, and nothing else.

## A count or a list of names makes no function

`.functions` lists the `equals` a class is given ([reflection.md](../../documentation/reflection.md#a-class-and-an-instance-of-it)),
and making that `equals` writes a function: its body compares every attribute, and the compiler compiles it. A folded
`Folder.functions.count`, `count_name_starts_with("check")` or list of the functions' names only needs to know the
class is given one, so it counts it, or adds its name last, without making it. The function is made where a program
reaches it: a call, `==`, a lookup by the name `equals` (`Point.functions["equals"]`), a walk over `.functions`, a
pattern selection `equals` fits, and the tables a class keeps while running. A lookup by another name makes nothing.

**What a program can observe:** nothing but time and size. The compiler's own folder check counts the functions of
every class of the compiler; making their 580 given `equals` made the compiler's `--validate-unreached` 6 times slower
(mortaro/spite#674), mostly through [the set proof](#a-list-used-as-a-set-keeps-a-hash-index), which read their
list comparisons as writes.

## A class lists its functions in one order

A class's functions are listed in six places: the `.functions` an object and a class answer while running, a walk over
them, a lookup by a name or a pattern, a count, and a list known while compiling. All ask `ListedFunctions.of`, which
answers the functions the class writes, then each attribute's `get_` and `set_`, then what the class is given
(`equals`, `copy`, `deep_copy`): the order the class's own text has once the compiler has written its members into it.

A setter or getter that a template stands for (`set_<attribute: AttributeDeclaration>(...)`) has no text, and
its function is made when something names it. The listing makes it, in its attribute's place. Read from the made
functions alone, a listing named `set_level` only where a write to `level` had been built before it, so the class and
its object could list different functions (mortaro/spite#1208).

A class's listing is made once and kept in the build's `Context`. It is made again only when the class's functions or
attributes changed since (another count, another last one, or another list), and never kept for a class with a member
template, whose listing depends on the walk it is asked in (mortaro/spite#2017).

**What a program can observe:** every listing of a class names the same functions, called or not.

**Checked by:** tests/compiling/a_class_lists_its_functions_once, tests/reflection/every_listing_names_the_setters_of_a_template,
tests/templates/every_listing_names_the_getters_of_a_template, tests/templates/function_values.

## A listed equals is built when something calls it

Listing a class's functions where the program runs (`tested.functions.values()`, a `Spite.Class` class object, a walk
over `.functions`) lists the given `equals` with the others, so the listing names it and describes its one argument.
Its body is built only when something reaches the function itself: a call, `==` that calls it, a `need` of a fact about
it. A listing that only shows it, or a run-time call that stops because `equals` takes an argument, builds nothing.

The body compares every attribute, and comparing them makes the `equals` of each attribute's class, the list and
dictionary comparisons and their lookups. Built for every listed class, they were compiled though nothing called them,
and the reflection classes' own `equals` read every field of `Spite.FunctionDeclaration`, `Spite.Argument` and
`Spite.Class`, so [a reflection field nothing reads](#a-reflection-field-nothing-reads-has-no-slot) found every field
read and kept them all: render's `physics_check`, whose `Test` walks every test class's `.functions`, took 2.7 times
as long to build (mortaro/spite#674).

**What a program can observe:** nothing but time and size. The listing, the `equals` a lookup by name answers and the
answer of `==` are the same.

## A list of lists cleared and filled with new lists keeps their room

```gdscript piece
func group() {
    buckets.clear()
    var made = 0
    while made < 32768 {
        var bucket = List<Order>()
        buckets.append(bucket)
        made = made + 1
    }
}
```

A `clear()` of a list of lists followed by a counted loop (the counter an `Integer` counted by one up to a literal, a
local or an attribute) whose body only makes a new empty list of the item class and
appends it is one call, `List._renew_lists$made(wanted)` (the high pass `high_optimization_passes/renewed_lists`, which
writes the function itself, never the library, D1735): every item only this list holds is emptied in place and kept, its storage with
it, in the slot the loop would have filled with a new list; an item held anywhere else is replaced by a new list,
and the items past `wanted` are let go. The loop then appends nothing more than it would have, and its counter
ends at the bound. The next fill appends into lists that already have the room they grew to, so no list is made,
grown or freed again. It is built as `if made < 32768 { ... } else { buckets.clear() }`, so a loop that would not
run leaves the list cleared, as written.

**When it does not apply:** anything else between the `clear()` and the loop (but a `var` of a literal), a loop
that does more than make and append, a list made with arguments or of another class than the items, a list of a
union or a shape, and a list or items whose class something [subscribes
to](#an-observer-nothing-subscribes-to-is-never-told), since every change is told, and, when the list, the counter or the
bound is an attribute, items that may run a `dispose_foreign_resources()`, which could write it. The items may be `Dictionary`s too, unless what they hold may run a `dispose_foreign_resources()`. Not in development builds. **What a program can observe:** the time, and fewer allocations under `--debug-memory`. An item
is let go at the same moment as before (the items of each emptied list in order, then the items past `wanted`), so
every `dispose_foreign_resources()` runs in the same order; nothing else holds an item that is kept, so nothing can tell it from a new
one. Tested by `a_list_of_lists_filled_again_keeps_each_lists_room` and `a_list_of_lists_filled_again_tells_its_subscriber`.

## A new list put in a slot keeps the room of the old one

```gdscript piece
func group() {
    var index = 0
    while index < buckets.count {
        buckets[index] = List<Order>()
        index = index + 1
    }
}
```

A new empty `List` or `Dictionary` written into a slot of a list is one call, `List._renew_item$made(index)` (the high
pass `high_optimization_passes/renewed_lists/slots.spite`): when only the slot holds the old item, asked once from its count,
the old one is emptied in place and stays, with the room it grew to. An item held anywhere else is replaced by a new one, and
so is every item when the index is outside the list, which stops the program in `set_at` as written. A list that gets a name
first and is used after it was put in the slot (`var bucket = List<Order>()`, `buckets[index] = bucket`,
`bucket.append(order)`) takes the same way through `List._renewed_item$made(index)`, which answers the item that is now in the slot.
[A list of dictionaries that is cleared and filled again](#a-list-of-lists-cleared-and-filled-with-new-lists-keeps-their-room)
keeps its dictionaries too.

It runs after the loops are split into bands, so a loop whose passes each write their own slot is still a loop of bands.

**When it does not apply:** a list made with arguments or for a room of its own, anything between making the list and
writing it into the slot, a receiver or an index that calls something, items that may run a `dispose_foreign_resources()`, and a list or items whose class
something [subscribes to](#an-observer-nothing-subscribes-to-is-never-told). Not in development builds. **What a program can observe:** the time, and fewer allocations under `--debug-memory`. A list that was once large keeps its room, as it does after
`clear()`. Tested by `a_new_list_in_a_slot_keeps_the_old_lists_room`.

## An object let go before anything reads it is never made

```gdscript piece
func run(entity_count: Integer) {
    var entity = 0
    while entity < entity_count {
        var row = $row_type()
        fill_attribute(row, entity)
        system.update_each(row)
        entity = entity + 1
    }
}
```

A row made with `$row_type()` holds a new object for each attribute of a class (`Entity()`, `Position()`, ...) until
something assigns it; once `fill_attributes` is inlined and the row lives in registers, each of those objects is
made, put in the row's register, and let go when the fill replaces it, with nothing reading it in between. Such an
object is never made: its register holds null instead, and the release that would have freed it finds null and
does nothing (`low_optimization_passes/unread_objects/pass.spite`).

**When it applies:** to an object whose class frees nothing but its own memory (no `dispose_foreign_resources()`, no attribute it lets
go), when every register that may hold it, along every path from where it is made, is only copied, retained,
tested for null by a release, counted down and freed by that release, or passed to `_release`, and nothing but its
class, its count and its attributes is written into it. An attribute may be written only through the register the
object was made in, written once, with a value that is not the object itself: those writes are left out with it,
since nothing reads them (a default object whose constructor sets numbers is never made either). A read of any
attribute, a store of it anywhere, a comparison with anything but null, a call that is passed it, or an answer of it
keeps it made. **What a program can observe:** fewer
allocations under `--debug-memory`, and time.

## An object that outlives the function is not counted in it

```gdscript piece
func fill_position(row: $row_type, rows: List<Integer>) {
    var at = rows[1]
    row.position = Column<Position>().values[at]
}
```

A singleton the entry class makes is read from its slot with a load the compiler knows never changes (see [a
singleton the entry class makes is never tested
again](#a-singleton-the-entry-class-makes-is-never-tested-again)); so is an attribute of one that never changes.
What such a load answers is held by the slot or the singleton for the whole run, so a function that keeps it in a
local need not count it: every retain of the register (and of its copies) and every release of it are left out
together, and the release's test for null jumps straight past it (`low_optimization_passes/unread_objects/pass.spite`).
`Column<Position>()` read once per entity in a loop costs a load, not a count up and a count down.

**When it applies:** when every register holding the value is written only by that load or by copies of it, and
nothing but a retain, a release, a copy, a comparison, a read through it, a store through it (not of its count) or
a call that is passed it uses it. Storing it, answering it, freeing it or touching its count any other way keeps
every count. **What a program can observe:** only the time. The count of a singleton never reaches zero while the
program runs, with or without these, so its `dispose_foreign_resources()` runs at the same moment.

Checked by tests/optimizing/an_object_that_outlives_the_function_is_not_counted_in_it: a loop that only reads such an object takes no count up and none down beside a call that
may write, the same loop over an attribute that is replaced takes one, and so does a function that stores the object.

## A local that sometimes holds such an object counts only the others

```gdscript piece
while index < marks.count {
    var chosen = desk.usual
    if index % 3 == 0 {
        chosen = marks[index]
    }
    total = total + chosen.number
    index = index + 1
}
```

Here `desk` is a singleton the entry class makes, and nothing assigns `usual` afterwards, so its object [outlives the
function](#an-object-that-outlives-the-function-is-not-counted-in-it). `chosen` may also hold an item of `marks`, which does need its count. The
compiler gives `chosen` a second register that says what has to be counted: null while `chosen` holds `desk.usual`, and the object itself while it holds anything else. Every
retain and every release of `chosen` takes that second register. Both already do nothing for null, so the steady object costs one test for null where its count went up
and down in memory, and the other objects are counted as before. A retain that can only meet the steady object is left out.

An attribute of `this` that nothing assigns after its object is made counts as steady too: [the caller holds `this` for the whole
call](#a-function-does-not-count-its-own-parameters), and `this` holds the object. So `var chosen = usual` in a function of a plain `Desk` is the same case. An object that
such an attribute of a steady object holds is steady as well, which is how `desk.usual` is reached through `uses desk = Desk()`. Which
attributes those are is worked out by the proof `steady_singleton_attributes`, by the rule it has [for
singletons](proofs.md#a-singleton-attribute-that-never-changes-is-read-in-place).

A name that holds one of several steady objects, and never another, isn't counted at all.

**When it applies:** when a loop would count the steady object, and every register that may hold it is only used as
[above](#an-object-that-outlives-the-function-is-not-counted-in-it): copied, compared, read through, written through or passed to a call. **When it does
not:** when one of them is answered, stored or given away, since the count then goes with it; when it is a parameter; and in a function that waits. A local
that holds such an object and is counted outside every loop keeps its counts, since a second register would cost as much as it saves.

**What a program can observe:** only the time. It is done by the pass `low_optimization_passes/steady_or_other`, and checked by
tests/optimizing/a_steady_object_in_a_local_that_changes_is_not_counted, tests/optimizing/a_steady_object_of_this_in_a_local_that_changes_is_not_counted and
tests/optimizing/a_local_that_changes_keeps_the_objects_it_must_count.

## Who holds an object is decided while compiling

The compiler works out, for the whole program, who holds each object it counts, and lowers the counts from that
instead of counting every place that names it. It is one analysis over the high intermediate representation
(`high_intermediary_representation/ownership/`), used by the lowering:

- **Uses** counts the reads of a name in a value or a statement: every kind of value is walked, and a kind it
  cannot see into (a question about a function's parameters) counts as read many times, so it can only stop an
  optimisation, never allow one.
- **Taken parameters** is the summary of every function: which of its parameters it keeps. A parameter is *taken*
  when nothing assigns it and its last read in the function is a top-level statement that reads it once and keeps
  it: it is assigned to an attribute,
  written into a list's slot past its end (`_write_value(_length, value)`, which is how `append` keeps its value),
  returned, or handed to a parameter another function takes (followed to the end, and worked out again until
  nothing changes). Its class must free quietly: no `dispose_foreign_resources()` in it or in anything it holds (no union, shape,
  function value or handle among its attributes and type arguments), so that letting it go at another moment than
  before can never be seen. A function that waits, blocks, is taken as a value, is a shape's member, is answered for
  each kind of number, or belongs to a singleton, the entry class or `Spite` takes nothing. A
  [variadic parameter](high_representation.md#a-variadic-call-hands-a-list)
  is the list the call hands, taken like any other.
- **The lowering** then decides each count: see [an object handed to the place that keeps it is not
  counted](#an-object-handed-to-the-place-that-keeps-it-is-not-counted) and [an item written back to the slot it
  came from is not written](#an-item-written-back-to-the-slot-it-came-from-is-not-written).

**Nothing of it can fail silently.** After the whole program is lowered, every call of a function that takes a
parameter is counted against the calls that handed it its count; a call written another way (one the compiler
writes itself, outside the ordinary call) is a fault of the compiler, which crashes on
`hands_the_count_it_keeps`, and a constructor that stores into slots it expects empty, called on an
object made with its defaults, crashes it too. A pass after lowering that leaves out the counts of a steady value
keeps them for a value handed to a call that takes it.

**What a program can observe:** fewer counts, the same balance of allocations and frees under `--debug-memory`, and
time. Nothing of it runs at run time: it is all decided while compiling, and a program with no such function carries
nothing of it.

## An object handed to the place that keeps it is not counted

```gdscript piece
func one_round(round: Integer): Integer {
    var items = List<Item>()
    var index = 0
    while index < 50000 {
        var owner = Owner((index + round) % 90)
        var item = Item(index % 1000, owner)
        items.append(item)
        index = index + 1
    }
    return items.sum_price()
}
```

`Item(new_price, new_owner)` assigns `owner = new_owner` as the last thing it does with `new_owner`, and `append`
writes its value into the slot past the end, so both take their parameter (see [who holds an object is decided while
compiling](#who-holds-an-object-is-decided-while-compiling)). A call of a function that takes a parameter hands it a
count: an argument the caller made (a new object, an answer) is handed as it is and not let go after the call, any
other argument is counted once before it. The function holds what it is handed like a local: assigning it keeps
that count, so the attribute or the slot takes it without counting it again, and if it is not kept, the function
lets it go when it returns.

The same holds for a local: a name whose last read in its block is a place that keeps it (an attribute, a list's
slot, a name declared or assigned from it, the answer of the function, a parameter a call takes) hands its count to
that place and is not let go when its block ends. Above, `owner` is handed to `Item` and `item` to `append`, so the
loop counts neither: each object is made with its one count, the one its holder keeps.

An attribute that a constructor assigns first, and whose default the constructor's own defaults leave out
(see [defaults the constructor replaces are never made](#defaults-the-constructor-replaces-are-never-made)), holds
nothing yet: it is stored without reading what it held and letting that go. So does the slot past a `List`'s end
that `append` writes: a list lets go of every slot it shrinks past and grows with empty bytes, so that slot is empty,
and the write is a store, with no load of what it held, no comparison and no release. The defaults such a
constructor starts with make the objects they hold through those objects' own constructors, so a default replaced inside a
default (the texts of each `DynamicLibrary` a `File` holds) is never made either.

**When it applies:** to an object of a class that frees quietly, held by a local of its block (or a parameter, read
in the function's own block), read exactly once in a statement that runs its value once (a `var`, an assignment, an
attribute assignment, a call, a `return`) and nowhere after it in the block, when no uncounted name was read from
it, outside a function that waits. **When it does not:** a name read again later, read in a loop it was not
declared in, in a `while` condition or inside an `if`, a class with a `dispose_foreign_resources()` in what it holds, a back reference, a
union, a shape, a nullable value. Then the place counts what it keeps, as before.

A class frees quietly when it is no singleton, has no `dispose_foreign_resources()`, and every attribute and bound type it holds frees
quietly: a number, a `Boolean`, an enum, an object of a class that frees quietly, or a union whose every member
does (#716: a `Box` whose `parent: Holder?` is `union Holder { Box; Shelf }` frees as quietly as one whose parent is
`Shelf?`). A shape, a function value or a handle may hold anything, so a class holding one does not. Classes that hold
each other are asked as one question: what is answered while an outer class is still asked trusts that one to be quiet,
so it is forgotten when the outer one isn't (`tests/programs/a_guest_stays_until_its_block_ends`). Moving a `Box`
with `remove_at(0)` and `append` 2,000 times took 11.0 ms with the union attribute and 0.4 ms with `Shelf?`: the
union one counted the name, counted it again in `append`, and let it go through the cycle collector's due count.
Both now take 0.4 ms.

**What a program can observe:** the same balance of allocations and frees under `--debug-memory`, fewer
allocations where a default inside a default is no longer made, and time. An object is freed at the same moment or,
when its holder lets it go before the block of the name would have ended, earlier; nothing it holds has a `dispose_foreign_resources()`,
so that moment cannot be seen (`defaults_the_constructor_replaces_are_never_made`: 9.9 ms before, 9.1 ms after).

The parameters a function keeps are found by the high pass `high_optimization_passes/taken_parameters`, and the
slots a constructor fills with a fresh object by `high_optimization_passes/replaced_defaults`; both record them for
the lowering. A function taken as a value, and one the compiler writes, takes nothing, since a call through its
address hands it no count; so a call that compile-time evaluation or `direct_calls` turns direct from a known
address hands nothing over either, as the call through the address did
(`tests/memory/a_function_taken_as_a_value_takes_nothing`).

## An item written back to the slot it came from is not written

```gdscript piece
func step() {
    var index = 0
    while index < particles.count {
        var particle = particles[index]
        particle.left = particle.left + particle.speed
        particles[index] = particle
        index = index + 1
    }
}
```

`var particle = particles[index]` holds the item without counting it when nothing after it in its block can
replace the slot ([a name holding an item or an attribute is not
counted](#a-name-holding-an-item-or-an-attribute-is-not-counted)). A write `particles[index] = particle` of that
very name back into the very slot (the same list path, the same index, which nothing between assigns) is not such a
replacement: the slot holds that object already. So the name is not counted, and the write is left out with its
test of the index and its comparison of what the slot held, since the read proved the index and nothing between
changes the list's length or its items. The loop above reads two numbers, adds them and stores one
(`an_item_written_back_to_its_own_slot_is_not_written`: 99 ms before, 29 ms after).

**When it applies:** to `list[index] = name` (`set_at` of the library's `List`) after `var name = list[index]`
proven by a `crash`, in the same block or nested in an `if`, a `while` or a block after it (the index then never
assigned in the rest of the block), with the list read from a name not assigned again, `this` or attributes, the
index a name or a whole number, and nothing in the block after the read (but that write) that may write an item of
a list of that class, its length or an attribute on the list's path. **When it does not:** a write outside the
read's block, through another path or index, of another value, or after something that may write the list; then the write
is made, comparing what the slot holds as before.

**What a program can observe:** only the time.

## A number written back to the slot it came from is not written

The same for a number, a `Boolean` or an enum's value. It isn't counted, so nothing about counting is asked here:

```gdscript piece
while index < numbers.count {
    var number = numbers[index]
    total = total + number
    numbers[index] = number
    index = index + 1
}
```

`numbers[index] = number` writes what the slot holds already, so the line goes, with its test of the index.

- **When it applies:** `list[index] = name` after `var name = list[index]`, in its block or in one inside it, on the library's `List`, for an object too. The list and the index are
  read from names, attributes or constants, and nothing in between may change the name, the index, the list, its length or its items. What may change them is told
  by the same reading as for [a repeated call](proofs.md#two-equal-calls-with-nothing-between-them-answer-the-same).
- **When it does not:** a program that starts calls, a list whose changes the program subscribes to, since it would no longer be told, and every build that swaps
  code or is a development build.

Lives in `high_optimization_passes/written_back_items`. Checked by `tests/optimizing/a_number_written_back_is_not_written`.
**What a program can observe:** only the time.

## A counted loop over numbers runs eight at a time

A `while` loop that steps a counter by one up to a bound, and whose passes only read and write numbers at the
counter's place in lists of numbers (a `List<Float>`, a `List<Integer>`, a list of objects kept as one array per
attribute, any storage a pass reaches as `storage + counter * size`), runs most of its passes in the processor's
vector registers: eight 32-bit numbers (or four 64-bit ones) per instruction, with two or four such groups in flight
at once. The pass that finds them is `low_optimization_passes/vector_loops/pass.spite`; it puts a vector loop in front of the
loop, and the loop itself is left as it was to run whatever passes remain (fewer than one group, or all of them when
the vector loop cannot run). The generator writes the vector loop with AVX2 instructions
(`generators/x64/vector_kernels.spite`).

A `--hot-reload`, `--repl` or `--repl-port` build finds no vector loop, and skips the other passes of the last run
over every function (leaving out counted constants, releasing in place, paired divisions, the last shaping, live
values and copy coalescing): the vector search took 60 of the 141 seconds a hot-reload build of a 2D shooter took,
and the last live values 180 of a large interface mockup's 690; such a build is made to start fast, not to run fast (D3624).

**When it applies:** the loop's test is `counter < bound`, signed, with a bound the loop does not change; its body is
one straight run of blocks whose only branches are the tests that halt the program (a list's bounds check), each a
test `counter < limit` on a limit the loop does not change, or `counter >= 0`, which a write by index asks where the counter's start isn't known, as in
a [band](#a-loop-whose-passes-write-only-their-own-item-runs-in-bands); every value the body computes is a sum, difference,
product, quotient or square root of decimals, a sum, difference, product, `and`, `or`, `xor` or shift by a constant of
whole numbers that cannot overflow, a comparison, or a conversion of a whole number or a decimal to a decimal; it reads
and writes memory only at `counter * size` past a place the loop does not change, `size` being the width of what is
read; and no value it computes is read after the loop, except the counter and the sums of the next section.

A comparison or a picked value runs eight at a time only where both of its numbers fit in 32 bits. A `Long` that comes
from outside the loop, or a constant past an `Integer`, takes 64 bits, so that loop runs four at a time. An outside
number declared `Integer` (or anything narrower) always counts as 32 bits, a parameter and the answer of a call too: the
low representation keeps what was declared, and a sum handed to an `Integer` parameter counts as an `Integer` there,
since the check before the call stops one that passes it. A comparison written between two `Integer`s, and a pick that
the loop only stores in 32 bits or less or compares as an `Integer`, need only the low 32 bits of an outside number. A
`Long` counts as 32 bits where every value the program can give it is known to fit. A total declared `Long` is added in
64 bits, so a loop that keeps one runs four at a time, whatever it adds.

### A loop is tried before the whole program is studied

Whether a `Long` always fits in 32 bits is known only from a study of every function of the program: which values are written, stored and
handed on. That study costs a fifth of a small build, and most loops can't run in lanes for another reason: they write nothing, or they leave
early. So a loop is first translated with a guess for each such number, once as if none of them fitted and, when that fails, once as if all did.
Only when one of the two would run in lanes is the program studied, once for all its loops, and the loop is translated again with what is really known.
A loop whose numbers would have to be answered differently from each other is left as written.

**What runs at run time, and why:** a few tests each time the loop is entered, before any vector instruction. The
first takes the smallest of the bounds and halt tests, so the vector loop runs only passes that cannot halt, and goes
straight on to the loop as written when fewer than one group of passes is left (a list of six items costs four
instructions); the pass that would halt runs in the loop as written and halts there, naming what it names today. The
second reads one byte the program's start set from `cpuid`, whether the processor has AVX2 and the system saves its
registers; a processor without it runs the loop [four at a time](#a-processor-without-avx2-runs-four-at-a-time). The third, when the loop writes one list and reads
another, tests that the two do not overlap over the passes about to run, since only the run knows which lists the loop
was given: a loop that writes the list it reads at the same place needs no test, and one that does overlap runs as
written.

**What a program can observe:** only time. Every number is computed by the same operation in the same order as in the
loop as written, so it is the same to the last bit; a halt happens at the same pass with the same report. A program
that has no such loop carries nothing of this, not even the `cpuid` test.

```gdscript piece
func scale_list(from: List<Float>, into: List<Float>, offset: Float) {
    var index = 0
    while index < from.count {
        into[index] = from[index] * 1.5 + offset
        index = index + 1
    }
}
```

### Numbers of one and two bytes are written in lanes

```gdscript piece
func turn(input: Buffer, output: Buffer, key: Byte) {
    var index = 0
    while index < input.filled_bytes {
        output[index] = input[index].bits_exclusive_or(key)
        index = index + 1
    }
}
```

A `Byte`, `Tiny`, `Short` or `Boolean` is held in a lane of four bytes, as an `Integer` is. When the loop writes it, the eight lanes are cut to their low
bytes and packed next to each other, so one store writes eight items.

A `Buffer` asks `index > filled_bytes - 1` where a list asks `index >= count`. Both are the same limit, so the loop above runs its passes up to
`filled_bytes` in lanes, and a buffer that is too short stops the program at the same byte as before (`last_places.spite`).

**When it does not apply:** arithmetic that may not fit. `values[index] + 1` on a `Short` has a test in every pass, and the loop runs as written. `bits_and`,
`bits_or` and `bits_exclusive_or` always fit.

**What a program can observe:** nothing but time.

### A processor without AVX2 runs four at a time

Every x64 processor has SSE2, whose registers hold half as much. So each vector loop is written a second time, after the function, where only the jump of a
processor without AVX2 reaches it. Each pass does four items: a 32-bit number takes a quarter of one register, and 64-bit numbers take two registers.

```gdscript piece
func total_of(values: List<Integer>): Long {
    var total: Long = 0
    var index = 0
    while index < values.count {
        total = total + values[index]
        index = index + 1
    }
    return total
}
```

SSE2 lacks some of the instructions, so several others stand in for one: a product of two `Integer`s takes eight, the larger of two takes five.
The bounds, the overlap of the lists and the sums are tested as in the wide loop.

- **When it applies:** to every loop that runs in lanes with AVX2 and has as many passes left as the wide loop needs for one turn.
- **When it does not:** a loop that asks which of two `Long`s is larger. SSE2 has no such comparison, and what stands in for it costs as much as
  the loop as written. Nor does it where the registers don't suffice.
- **What a program can observe:** only the time, and an executable a few hundred bytes larger for each such loop.

Lives in `generators/x64/narrow_kernels.spite`. Checked by `tests/optimizing/.programs/a_processor_without_avx2_runs_four_at_a_time`, which runs a copy of
itself that answers the question for AVX2 with no.

### The largest or smallest number of a loop

A loop that keeps the largest or the smallest `Integer` it meets, with an `if` or with `maximum` and `minimum`, looks at eight numbers at once.

```gdscript piece
func largest(values: List<Integer>): Integer {
    var most = 0
    var index = 0
    while index < values.count {
        var value = values[index]
        if value > most {
            most = value
        }
        index = index + 1
    }
    return most
}
```

Every lane begins with the number the loop begins with and keeps the largest it meets. After the last group the largest of the lanes is what the loop as written goes on with.
The order doesn't matter: two equal numbers are the same number. For decimals that isn't so (`0.0` and `-0.0` are equal and print apart), so they stay out, and so
does a `Long`, for which AVX2 has no such instruction. The class `Extremes` (`vector_loops/extremes.spite`) finds the pick, and the steps `entering`, `largest` and `smallest` write it.

### The counter is a number too

A loop may calculate with its own counter: `places[index] = index`, `total = total + index * weights[index]`, `Float(index) * step`, or a comparison of an
item with it. The vector loop holds the counter of each lane in a register: the counter of the first pass, plus 0 to 7.

```gdscript piece
func number_them(places: List<Integer>) {
    var index = 0
    while index < places.count {
        places[index] = index
        index = index + 1
    }
}
```

The pass keeps `counter * scale + shift` as a place in memory for as long as it only leads to a read or a write. Where the value itself is asked for, `Counting`
(`vector_loops/counting.spite`) makes the lane: the step `count` of the vector loop, then a multiplication and an addition where the scale isn't 1 or the shift isn't
0. The generator sets out the places 0 to 7, 8 to 15 and so on once before the loop, and adds the counter to them in each pass.

- The counter has to fit an `Integer`, and so does a value of it that is compared or turned into a decimal. A value that is only written in 32 bits needs its low
  32 bits alone.
- A value of 64 bits is only multiplied by 2, 4, 8 and so on, since AVX2 has no multiplication for it.
- A step that tests its answer when the program runs, such as `index * 3` where the list may be long, stays out as before.

Checked by tests/optimizing/a_counter_used_as_a_number_runs_in_lanes.

### A comparison without a sign runs in lanes

```gdscript piece
func mark_the_large(values: List<UnsignedInteger>, least: UnsignedInteger, marks: List<Integer>) {
    var index = 0
    while index < values.count {
        var mark = 0
        if values[index] > least {
            mark = 1
        }
        marks[index] = mark
        index = index + 1
    }
}
```

An `UnsignedInteger`, an `UnsignedLong` and a `Byte` have no sign, so two of them are compared as numbers without one. The processor's vector
comparison knows only numbers with a sign. So both sides have their top bit turned first: the smallest number without a sign becomes the
smallest with one, and the order stays the same. That is
one `xor` for each side, with a number set out once before the loop. `==` and `!=` need nothing.

- **What a program can observe:** only time.

Checked by tests/optimizing/loops_of_every_kind_run_in_lanes.

### A division runs in lanes

```gdscript piece
func sevenths(numbers: List<Integer>, into: List<Integer>) {
    var index = 0
    while index < numbers.count {
        into[index] = numbers[index] / 7
        index = index + 1
    }
}
```

The processor divides no whole numbers in its vector registers, but it divides decimals. An `Integer` fits a `Double` exactly, and the quotient of two
of them, cut to a whole number, is the quotient of the `Integer`s: the `Double` misses the true quotient by less than the distance to the next whole
number. So both sides become `Double`s, are divided, and the quotient is cut. `%` takes that quotient times the divisor from the number.

- **When it applies:** to `/` and `%` of two `Integer`s where the loop as written tests nothing before it divides: by a number the compiler knows
  isn't 0.
- **When it does not:** a `Long`, whose quotient a `Double` can't always hold, and a division that tests its divisor in every pass.
- **What a program can observe:** only time. Since a `Double` takes 64 bits, the loop runs four at a time.

Checked by tests/optimizing/loops_of_every_kind_run_in_lanes.

### A read through the place an item holds stays in order

A sum over objects, and a read of objects kept inside their list, were tried in lanes with the gather instruction of AVX2 (mortaro/spite#154):
both counted fewer instructions and ran slower than the loop as written, and many Intel processors gather more slowly still since the repair of a
security fault in it. Measured with a small C program that does what each form does, the best of nine rounds, in nanoseconds an item:

| Loop | Ryzen 4800H, in order | in lanes | Ryzen 5950X, in order | in lanes |
|---|---|---|---|---|
| divide by 7 (4,000 numbers) | 0.80 | 0.29 | 1.07 | 0.30 |
| remainder by 7 | 1.01 | 0.29 | 1.42 | 0.35 |
| sum over objects | 0.43 | 0.59 | 0.68 | 0.95 |
| objects inside their list | 0.44 | 0.59 | 0.56 | 0.88 |
| sum over objects (1,000,000) | 2.45 | 2.83 | 2.31 | 2.84 |
| objects inside their list (1,000,000) | 2.12 | 2.66 | 1.69 | 2.03 |

## A call that writes back what the slot already holds is not made

```gdscript piece
func take(index: Integer) {
    at = index
    crash pages[at]
    open = pages[at]
}

func put_back() {
    pages[at] = open
}
```

A call of a function whose whole body writes one attribute back into a list's slot (`pages[at] = open`, all three
attributes of the receiver) is left out when the call before it, on the same receiver and in the same block, ended
with `open = pages[at]` proven by its `crash`: the slot already holds that very object (or number), the index is in
range, and nothing has changed since. `desk.take(index)`, then `desk.open.words = desk.open.words + 1`, then
`desk.put_back()` makes the first two and not the third. The compiler reads the bodies of both functions while
compiling and asks of everything between the two calls, followed through every call it can reach, whether it may
assign the list, the index, the held attribute or the receiver's path, write an item of a list of that class, or
change its length (by the rules of [an attribute a call cannot assign is passed without
counting](#an-attribute-a-call-cannot-assign-is-passed-without-counting)).

Arguments are followed too, and so are names and calls inside calls:

```gdscript piece
func put_both(index: Integer, page: Page, number: Integer) {
    pages[index] = page
    numbers[index] = number
}

func step(index: Integer) {
    crash shelf.pages[index]
    crash shelf.numbers[index] != null
    var page = shelf.pages[index]
    var number = shelf.numbers[index]
    page.words = page.words + number
    shelf.put_both(index, page, number)
}
```

**When it applies:** a call made as a statement, of a function that only stores items in lists, sets attributes and calls functions like that, at least one
store among them, when every single one of them is so already. What a place holds is known from a `var`, from an assignment, and from what the last statements
of a called function leave in the attributes, [followed through its body](proofs.md#a-value-followed-through-calls-is-the-slot-it-was-read-from). It is known
in the same block and in the blocks inside it. The pass `written_back_items` does it. In a program that starts calls or has a `dispose_foreign_resources()` of its own it stays out,
and the lowering (`written_back_calls.spite`) still leaves out a call with no arguments of a function that is only `list[index] = held`, right after
the call that set the three. **When it does not:** after something that may write any of them, in a later pass of a loop that changes one, for a list of items
that may be `null`, a function that tests, returns or makes something, or one value of several that differs; the call is then made whole.

**What a program can observe:** only time. The write it leaves out stores the object the slot holds, which counts
nothing and lets nothing go, and its test of the index could not fail.
Checked by `tests/optimizing/a_call_that_changes_nothing_is_not_made` and `tests/attributes/mirrored_write_backs`.

## An attribute that only holds an item of its holder's list is not counted

```gdscript piece
var pages = List<Page>()
var open = Page(0)

func take(index: Integer) {
    crash pages[index]
    open = pages[index]
}
```

An attribute that is only ever given an item of a list the same object holds (`open =
pages[index]`, proven by its `crash`) holds that item without counting it: the list holds it already, and nothing in
the program can make the list let it go while the attribute points at it. `take` then stores the item and
neither counts it nor lets go of what `open` held before, and the object doesn't let go of `open` when it ends.

Its default is then never made either. The compiler proves that the default can never be read: every read of
`open` in the program comes after a write of it, in its own function or in every caller of that function (a call
of a function that always writes it, as `take` does, counts as a write), worked out over the whole program to a
fixed point. A function that may run first (the entry function, a constructor, the defaults, a function taken as
a value or reached through a shape) counts as having no write before it. In an object that is no singleton the write has to be
[on the same object](proofs.md#an-attribute-that-only-holds-an-item-is-never-read-before-its-write). The default `Page(0)` must be quiet (see
[defaults the constructor replaces are never made](#defaults-the-constructor-replaces-are-never-made)), so that not
making it cannot be seen. Here nothing it reads is new: a default `Page(flag)` whose constructor calls `given.raise()`
on the flag it is handed is made, since a call is quiet only on an object the making itself made
([proofs.md](proofs.md#a-quiet-value-changes-nothing-handed-in-and-never-halts)).

**When it applies:** to a non-nullable object attribute of a class of the program (not generic, not the entry
class) whose class frees quietly (no `dispose_foreign_resources()` in it or in what it holds), when every write of it outside its
default is `attribute = list[index]` in a function of its class, on `this`, proven, all from the same list attribute of
the same object; that list attribute is assigned only by its default; no function the program compiles writes or
forgets an item of a list of that class except `append` and `set_at`, and every `set_at` on a list of that class is
`list[index] = attribute` on those two attributes, or else each call that may let an item go is [on a list that can never be this
one](proofs.md#another-lists-items-may-be-replaced) or is `list[index] = page` with [`attribute = list[index]` right after
it](proofs.md#an-item-replaced-right-before-the-attribute-is-given-one); a list whose slots are written this way begins as a new list in each object; no shape writes a member of either name; no code on another
thread can reach the object or a list of that class ([no other thread counts a
class](proofs.md#no-other-thread-counts-a-class)), so a loop in bands or a window elsewhere changes nothing; and no
reflection names either class. **When it does not:** the attribute is counted as before.

**What a program can observe:** one allocation fewer under `--debug-memory` (the default), and time. Every object
is freed at the same moment as before: the list held each item the attribute pointed at for as long as it pointed
at it.

It is decided by the high pass `high_optimization_passes/lent_attributes`, which records each such attribute in the
layout.

A list's growth may take a room of its own first (`_resize_the_shared_room`), which lets no item go. The specs count
it: `a_lent_attribute_holds_while_its_list_grows` makes one object less, `a_lent_attribute_a_band_reaches_is_counted`
keeps the count of the singleton a band reads, and `an_attribute_its_list_lets_go_of_is_counted` clears the list,
removes and replaces the item, or puts another list in its place, and each attribute still holds its object.
`a_desk_beside_a_list_that_shrinks_lends_its_page` removes, replaces and clears the items of one list beside another, and makes no default for the second;
`a_page_replaced_and_opened_at_once_is_not_counted` does both on one list. `a_list_that_shrinks_under_another_name_counts_its_open_page` and
`two_desks_that_share_a_list_keep_their_open_page` let go of an item under every other name the list may have.

## An object only its holder holds lives inside it

```gdscript piece
var price: Integer
var owner: Owner

func Item(new_price: Integer, new_owner: Owner) {
    price = new_price
    owner = new_owner
}
```

When an attribute's object can only ever be held by the one object that holds it, its bytes are laid inside the
holder: `Item` grows by the size of an `Owner` (its header and its numbers), `item.owner` is the address of that room
instead of a load, and writing it copies the numbers of the new `Owner` into the room and lets the new object go.
An `Owner` made only to be handed to `Item` is then made in registers (see [objects that never leave their function
live in registers or the frame](#objects-that-never-leave-their-function-live-in-registers-or-the-frame)), so making
an item is one allocation instead of two, and reading `item.owner.age` is one load from the item
(`defaults_the_constructor_replaces_are_never_made`: 9.1 ms before, 6.4 ms after, half the allocations;
`template_chains_run_as_one_loop`: 22.6 ms before, 18.2 ms after). The room's header holds the class and a count no
release brings to zero, so the code that reads an `Owner` is the code that reads any `Owner`.

An object made in the holder's first write of the attribute (`var owner = Owner(0)`, or a constructor's
`margin = Length(3)`) is made in the room itself: the room gets its header, and the constructor runs with the room's address.
Nothing is copied, and the defaults stay small enough to be inlined where the holder is made, so the holder can live in
registers. A later write copies, because its value may still read the old numbers. So does a default that stands after one which
reads or hands out the object being made: that one could have written the room already.

The decision is made for the whole program while compiling (the high pass
`high_optimization_passes/embedded_attributes`),
from the functions the program can reach (a function made from a template only when something calls it):

- the held class is the program's own, holds only plain numbers, or [texts and objects that can never lead back to
  it](#a-part-inside-its-holder-may-hold-texts-and-other-objects) (no nullable number, no type argument),
  has no `dispose_foreign_resources()`, fills no shape and is held by no link that keeps no count (a [link to a
  parent](proofs.md#a-held-child-keeps-its-parent) reads `null` once its object is gone, and a room is never let go on its
  own); the holder is the program's own, not a singleton, the entry class or generic, and fills no shape;
- the attribute is written with a new object of the class made in the write itself (`style.margin = Length(3)`), anywhere
  when no [other thread counts the holder](proofs.md#no-other-thread-counts-a-class) and in the holder's defaults and
  constructor always; or by a constructor, outside any `if` or loop, from a parameter it takes (see [an object handed to
  the place that keeps it is not counted](#an-object-handed-to-the-place-that-keeps-it-is-not-counted)) and reads nowhere
  else, when every call of that constructor hands it a new object: made in the call, or a local made in the same block and
  read only there;
- or the write is one that [copies the holder](#a-copied-holder-copies-the-parts-inside-it);
- the held class's constructor uses `this` only for its own attributes, so the new object is known nowhere else;
- no call made on the attribute, and no value written into a part of it, can write the attribute meanwhile;
- every read of the attribute is a part of it (`item.owner.age`, `item.owner.age = 3`, or a call of a function of
  the class that uses `this` only for its own attributes), [an argument of a function that only reads
  it](#a-part-may-be-handed-to-a-function-that-only-reads-it), or a name declared from it in a block that uses the name
  only that way and in which nothing can write the attribute, the list slot or any attribute on the path it was
  read through;
- no reflection names either class.

A `Style` whose thirty attributes are `Length`s is one allocation, where it was 31
(`tests/style/an_object_only_its_holder_holds_lives_inside_it`).

**When it does not apply:** anything else refuses the attribute, which stays a counted pointer as before: a read of
it kept anywhere (a list, another attribute, an answer), compared, passed to a function that keeps it, a
second holder for one object, a class that can lead back to itself.

**What a program can observe:** fewer allocations under `--debug-memory` (the object inside its holder is not one),
and time. Nothing can tell the room from a separate object: nothing else ever holds it, so nothing can see it outlive
its holder or be shared. If a write into the room is ever given an object that is not new, the compile stops with
"'...' holds its object inside it, but a value written into it is held elsewhere too: this is a fault of the
compiler".

The vector loop runs while `index` is below both `from.count` and `into.count` (the bound of the write's check),
sixteen items per pass; the loop as written finishes the last fifteen or fewer.

### A part inside its holder may hold texts and other objects

```gdscript piece
var customer: Customer

func Order(name: String, age: Integer) {
    customer = Customer(name, age)
}
```

A `Customer` with a `name` lies inside its `Order` like one with only an `age`. The room holds the count on the text that the separate
object held: freeing the `Order` lets go of the texts and objects in its rooms, and a later
`order.customer = Customer(name, age)` takes the new ones, then lets go of the old ones. So 1,000 orders are one allocation each beside their
names, where they were two.

It holds only for what [can never lead back to itself](proofs.md#a-class-that-can-never-lead-back-to-itself), because the search for
cycles doesn't look into a room. A class that lies in its holder holds its own objects by pointer: rooms are one deep, and the outermost one is taken.

Checked by: tests/style/a_held_object_with_texts_lives_inside_its_holder.

### A copied holder copies the parts inside it

`shape.copy()` gives the copy the same corner, and a room can't be shared. When no function writes an attribute of the
corner's class once it is made, two equal corners can't be told from one, so the copy gets a room of its own with the same
values. When something does write one, the corner stays a pointer, and both shapes see the change.
`shape.deep_copy()` makes a new corner anyway, so that one always lands in the room of the copy. A class that writes its own `deep_copy()` keeps its pointer.

Checked by: tests/style/a_copied_holder_has_its_parts_inside_it.

### A part may be handed to a function that only reads it

`distance(shape.corner)` hands over the address of the room. That is right as long as the function uses its parameter only for its
attributes, for calls of functions that keep nothing, or to hand it on to a function of the same kind, and as long as it can't
replace the corner meanwhile. A function that waits, or one started beside the program, is refused, since the shape may be gone before it reads.

Checked by: tests/style/a_part_handed_to_a_reader_stays_inside_its_holder.

### A part inside its holder is read at its place in the holder

The address of a part is the holder's address and a number. Code that keeps it in a register of its own (`this` of an inlined
constructor, `item.owner` written over) would look as if the holder's address had gone somewhere, and a holder that never leaves
its function would then be made on the heap. So before objects are placed, each load and store through a part's address goes
through the holder instead, and the address is left out where nothing else uses it
(`low_optimization_passes/parts_through_holders`). The holder then lives in registers or in the frame, and its parts with it.

This is done for an object the function itself makes, when both addresses are written once. The address stays where something
else takes it, such as a call that isn't inlined; that holder is made on the heap, in one allocation with its parts.

**Checked by:** tests/style/a_part_handed_to_a_reader_stays_inside_its_holder (allocations for a card: 0).

### What a placed object held is placed next

An object stored in another one seems to leave the function until the other one is placed itself. The cleaning after a placement
takes the store away, so the next placement finds the held object free to stand in the frame too. After the last placement
`low_optimization_passes/held_by_placed.spite` therefore picks the functions where an object was placed and something is still
made on the heap, and those alone are placed and cleaned once more.

**Checked by:** tests/optimizing/parts_of_a_placed_object_count_as_their_class (low IR).

### What a counted object waits for

An object in the frame stays there: no later pass moves it into registers, which are better. So an object that would
[keep its count in its room](#each-place-that-makes-an-object-has-its-own-room), or needs one room for each place, waits for
the last placement while registers are still possible: when no call or comparison takes it, or when
[the late inlining](#a-function-called-in-a-loop-is-inlined-into-it) may still remove the call that takes it. That is a call
in a loop, or any call in a function whose first inlining
[ran out of room](#a-program-is-copied-only-so-far) and left one out (`leaves_a_call_out`), since the late inlining starts
with new room. The function is marked (`waits_for_a_room`), and `low_optimization_passes/held_by_placed.spite` picks it for the last placement.
`drop_places_reported` shows an object that ends in registers this way, and `default_replaced_beside_a_kept_one_is_not_built`
one that waited for a call left out.

Every other such object gets its room at once. When all of them waited, 4,450 of the compiler's functions were placed and
cleaned once more instead of 80, and building it took 15% more processor time.

## A list of fixed size lies inside its object

```gdscript piece
var margins = List<Float>()

func Box(start: Integer) {
    margins.append(start)
    margins.append(start * 2)
    margins.append(3.0)
    margins.append(4.0)
}

func margin(side: Integer): Float? {
    return margins[side]
}
```

A list attribute that every constructor fills with the same number of numbers, and that nothing resizes afterwards, is
never made. Its items lie at the end of the object: `Box` grows by 32 bytes, its constructor writes four numbers into
them, and making a box is one allocation instead of three. `margins.count` is the number 4. `margins[2]` is one load at a
fixed place in the box, and `margins[side]` tests `side` against 4 and loads one number, with no list and no buffer to go
through. The 4 is known while compiling, so an index whose bounds prove it, such as `margins[index % 4]` for an `index` that
counts up from 0, is [not compared with it](#a-test-its-operands-bounds-decide-is-answered-while-compiling).

The decision is made for the whole program while compiling (the high pass `high_optimization_passes/inner_lists`, right
after `embedded_attributes`, which records it in the layout):

- the object's class is the program's own, is no singleton and not the entry class, has no parent and no child that refers
  back to it, and does not lie inside another object itself; no `type` reads the attribute;
- the items are numbers, booleans or values of an enum, none of them nullable, at most 4096 bytes of them, and nothing
  subscribes to such a list;
- the attribute is written only by its default, an empty list, and [every constructor fills it with the same
  number](proofs.md#a-constructor-fills-a-list-with-a-fixed-number-of-items);
- everything else the program does with it is reading it (`count`, `is_empty`, an index, `first`, `last`, `contains`,
  `index_of`), writing one of its items (`margins[side] = 3.0`), or handing it to a function that does only the first of
  these with it and does not wait;
- [the object is held while its list is read](proofs.md#an-inner-list-is-read-while-its-object-is-held).

The lowering of a read is `lowering/inner_lists`.

**When it does not apply:** the list stays an object of its own when anything appends to it later, takes an item off it,
answers it, assigns it, copies or compares it, keeps it in a local, walks it with a function value, or fills the object from
JSON or bytes; when two constructors, or two paths of one, fill it with different counts; and when it is filled in a loop.
It is also off in a build that swaps code while the program runs, since a class keeps its layout there. A list of objects
whose class holds such a list keeps a pointer to each of them ([a list's objects sit
inside its storage](#a-lists-objects-sit-inside-its-storage) leaves the class out).

**What a program can observe:** fewer allocations under `--debug-memory`, and time. An index outside the list still
answers `null`, and a write outside it still stops the program with the same report
(`a_list_filled_by_its_constructor_lies_inside_its_object`, `a_read_past_a_list_inside_its_object_stops`,
`a_write_past_a_list_inside_its_object_stops`).

### A reader is handed a list that points inside

`contains`, `first`, a write at an index only known while running, and a function that takes a `List<Float>` read a list
through its header. For those the lowering writes a `List` and a `Buffer` into the caller's frame, with the count and the
address of the items inside the object, and hands over the address of that `List`. Their counts are ones no release brings
to zero, so nothing frees them. The code of the reader is the code that reads any list. The header lasts as long as the
function that wrote it, which is why the list must not be kept anywhere.

**Checked by:** tests/memory/a_list_filled_by_its_constructor_lies_inside_its_object.

## A sum over a loop is kept in lanes

A loop of the last section that keeps a running total (`total = total + term`, or a chain of such additions and
subtractions into one variable read nowhere else in the loop) keeps one partial total per lane, starting at zero, and
adds the lanes and the total the loop started with once at its end. For whole numbers this is the same answer in any
order. A sum whose additions cannot overflow (the ranges of the first section prove it, such as a `Long` total of
`Integer` items) is added in lanes of its own width. A sum that keeps its overflow check is added in 64-bit lanes,
which cannot overflow, beside the sum of the terms' sizes; at the end, if the total it started with plus that sum of
sizes fits the total's type, no partial total along the way could have overflowed, and the sum is kept. Otherwise the
vector loop's work is thrown away and the loop as written runs every pass, halting where it would have halted. Such a
loop must not write memory, so throwing its work away loses nothing.

**What a program can observe:** only time.

## Two neighbouring numbers are computed at once

Outside a vector loop, two `Float`s that lie side by side in an object and get the same calculation are read, computed
and written with one instruction each:

```gdscript piece
func move(speed: Spot, time: Float) {
    across = across + speed.across * time
    along = along + speed.along * time
}
```

`across` and `along` are the first eight bytes of a `Spot`, so the ten instructions of the two lines are six: two reads
of eight bytes, `time` put in both halves of a register, one `mulps`, one `addps`, one write of eight bytes. The pass
(`low_optimization_passes/packed_pairs`) looks at the shape and at nothing else: no class or attribute name is in it.

It starts at two 32-bit writes to one address, the first at a multiple of eight and the second four bytes further, and
follows both values back at the same time. They may be two reads side by side, two constants, one number used for both,
or the same operation (`+`, `-`, `*`, `/`) on two such pairs. Anything else ends the search and the code stays as it was.
Left stays left and right stays right, so of two NaNs the same one is kept.

A pair is written only where all of this holds:

- **Nobody can tell the order.** Between the first write and the second nothing reads that number, may stop the program or
  calls anything. No write that may be the same place stands between a read and the place it moves to. A write or read of
  eight bytes counts as touching every attribute of its class.
- **No read leaves the object.** Both numbers are read in the program as written, so the eight bytes are the object's.
- **No other thread sees it.** A class started work reaches outside a band is left alone.
- **It pays.** At least two instructions go, after the ones that bring the numbers together. A number that something else
  still reads is computed for it as before and not counted.

A pair read right after its halves were written one by one waits about nine cycles, since the processor can't hand two
small writes to one larger read (16 cycles against 7, measured on a Ryzen 9 5950X; the other way round, a pair written
and one half read, costs nothing extra). So a pair is not read where the same straight run wrote a half alone, and a
second round over the program joins the remaining single writes of every two attributes that are read as a pair
somewhere. That round adds no instruction.

A pair needs SSE2 only, which every x64 processor has, so there is no test for the processor and both systems share it.
The low representation shows a pair as `r9 = r7 add r8, decimal, two at once` and a brought-together one as
`r7 = r3 beside r4`.

Measured alone, for the two neighbouring numbers and the third one together: moving a point by a speed 4.5 cycles to 3.2
to 4.1, a point through a turned and placed box 9.8 to 11.6 down to 7.4 to 7.6. A calculation whose every step waits for
the one before, such as a row of a contact solver, gains nothing: it is as slow as its longest chain.

**What a program can observe:** nothing but time (`tests/optimizing/neighbouring_numbers_are_computed_in_pairs`).

**Not built:** four numbers at once, `Double`s and a total of the products (`dot_product` adds in a fixed order). Pairs whose
result is not written to neighbours are the next section.

### Two neighbouring numbers stay side by side between blocks

The pairs above start at two writes and end within one straight run. In a solver the numbers of a step live in registers
and cross a test before they are written:

```gdscript piece
func push_apart(first: Spot, second: Spot, share: Float) {
    var across = second.across - first.across
    var along = second.along - first.along
    var reach = across * across + along * along
    fallback reach < share
    var push_across = across * share
    var push_along = along * share
    first.across = first.across - push_across
    first.along = first.along - push_along
    second.across = second.across + push_across
    second.along = second.along + push_along
}
```

A second pass (`low_optimization_passes/paired_values`) starts at the reads instead. It takes two reads of 32-bit numbers
side by side in one block as one read of eight bytes, then the same operation (`+`, `-`, `*`, `/`) on both halves of such a
pair, anywhere in the function, as one operation on the pair. A pair made in one block is used in every block that block
comes before on every path. The other side of an operation may be a pair, one number used for both halves, or two constants,
and left stays left. Where both halves are written side by side, the pair is written with one instruction. Where a half is
still needed alone, as `reach` needs `across * across`, it is read out of the pair: `r7 = lane 1 of r9`. The function above goes
from 27 instructions in its low representation to 20.

A group of pairs that hang together is written only where it saves at least two instructions, after every half read out
and every number put in both halves has been counted. `measure_apart`, which only compares `across` with `along`, keeps its
four reads: two reads and one subtraction saved cost two halves read out.

A pair is made in the place where its last operand is ready, never after a half of it is read, so no read moves past the
write it needed and no halt happens in another place. Two reads become one only when nothing between them may write the
later one, and two writes only when nothing between them reads or writes what the first one wrote. Reads and writes of another
thread's objects stay as they are. The same bits come out: each half is computed by the same instruction on the same two
numbers, one number at a time, and no sum of a pair's halves is taken in another order.

Counted in a small contact solver (`tests/counting/.programs/solver`, 40 rounds), the function that pushes touching bodies
apart goes from 112,780 to 104,012 instructions, and no other function changes. Its speeds and places are `Vector3`s, whose
`z` does not lie beside `y`, so only `x` and `y` form a pair.

**What a program can observe:** nothing but time (`tests/optimizing/values_of_a_solver_are_computed_in_pairs`).

## A decimal sum is split into lanes only where every partial sum is exact

Adding decimals in another order can change the answer, since each addition rounds. A decimal total is kept in lanes
only where the compiler proves, while compiling, that no addition rounds: every term is a multiple of one power of
two, `2^e`, no larger than a bound `B`, and the total the loop starts with is such a multiple too; then every partial
total, in any order, is a multiple of `2^e` no larger than the starting total plus `B` per pass, and while that is
below `2^24` multiples (`2^53` for a `Double`) every partial total is exact, so every order gives the same bits. The
bound becomes the most passes the vector loop may run; the loop as written runs the rest in order from the exact total
the vector loop reached, which is the total it would have reached itself.

The proof (`low_optimization_passes/vector_loops/exact_sums.spite`) follows every decimal through the whole program:
a literal is its own multiple and size; a whole number of a known range made a decimal is a multiple of one; a sum,
difference or product of two exact decimals is exact while it fits, with the multiple and size that follow; a
parameter holds what every call passes it, and is unknown from the start in a function some call passes another number of
arguments; and a decimal read from a list holds what every write to a list of that
type, anywhere in the program, stored (and zero). A list filled from bytes, or written through anything the proof
cannot follow, proves nothing, and neither does a decimal a call answers.

The facts are found by rounds over the program, each function spread until its own facts stop changing, until a
round changes nothing (#425). A round looks again only at the functions something they read changed for since their
last look: a parameter a call passed a wider fact, or a region (`fact_readers.spite`). A function whose facts are the
same as at its last look would join the same facts again, which changes nothing, so the answers are those of a round
over every function. They end: a fact only grows (from nothing, to a range, to
unknown), so a register that holds a 32-bit number is narrowed to that range only while its fact is empty or still
lies within it, never once it is unknown or wider, and a range that grows moves each end it widens out to the ladder `0, ±1, ±3, ±7, ..., ±(2^k - 1)`, or
lowers its exponent. An end moves out at most 61 times between two lowerings (a known range stays below `2^60`
multiples, so the magnitude of an end stays below `2^60`), the exponent lowers at most 60 times (each lowering at least doubles the largest multiple), and
there are finitely many registers, parameters and list types. A counter (`index = index + 1`) so reaches the whole
32-bit range in about 33 changes, and a register only 32-bit arithmetic writes holds that range at most.
A round limit stands behind that proof, since a compiler never hangs: past 200 rounds over the program, or 1000
rounds spreading one function until it settles, far beyond what the ladder lets a real program take, every fact
that still changes is forgotten (unknown proves nothing), and the next rounds end.

The facts are found when a loop first asks for one, so a program none of whose loops asks never pays for them. A loop
that asks whether a register holds a whole number of 32 bits is answered by the register's own writes when they
settle it (`own_integers.spite`): a 32-bit sum, a read of 32 bits or fewer, a constant, a comparison, a call that
answers an `Integer`, an `Integer` parameter, or a copy of such a register. Only when they don't, and for every
decimal total, are the facts of the whole program found. A loop already running in lanes is passed over by then: the
loop as written is still there and does the same work, and no fact depends on the order of the blocks, so every answer
is about the program as it was written.

**When it does not apply:** a term that may round (a division, a square root, a product too large to be exact, a
decimal read from a file), or a total the proof cannot follow. Then the loop
[tests its terms while it runs](#a-decimal-total-is-tested-while-it-runs-in-lanes), or keeps its order where that section says it can't. A starting total
that may be `-0.0` always keeps the loop's order.

**What a program can observe:** only time; the answer is the same to the last bit.

```gdscript piece
func scaled_sum(values: List<Float>, shift: Float): Float {
    var total = 0.0
    var index = 0
    while index < values.count {
        total = total + (values[index] + shift) * 1.5 + 0.25
        index = index + 1
    }
    return total
}
```

With `values` filled by `(index % 64) * 0.25` and `shift` a whole number below 8, every term is a multiple of `0.125`
no larger than `34.375`, so up to 61007 passes run in lanes and every partial total is exact.

**Checked by:** tests/optimizing/decimal_totals_over_bytes_run_in_lanes,
tests/functions/a_parameter_written_again_ends_the_exact_sums.

## A sum per key walks the list once

A loop that asks for the sum of one key after the other walks the whole list for each of them:

```gdscript piece
func best_profit(records: List<Sale>): Integer {
    var best = 0
    var customer = 0
    while customer < 64 {
        var profit = 0
        var index = 0
        while index < records.count {
            if records[index].customer == customer {
                profit = profit + records[index].profit
            }
            index = index + 1
        }
        best = best.maximum(profit)
        customer = customer + 1
    }
    return best
}
```

For 1,000 sales the inner loop looks at 64,000 of them. The compiler puts one walk over the list in front of the outer loop. It adds each profit to the sum of
its customer, in a table in the frame, and each pass reads its sum from there: 1,000 sales are looked at once.

**Every sum is the same, decimals too.** The walk meets the items of one key in the order the inner loop did, and begins with the same number. So each addition
has the same two operands as before, and a `Double` rounds as it did.

**When a sum doesn't fit its type,** the walk notes it, and the loops run as written. They stop where they always did, with the same report.

**When it applies:** the pass recognises the two loops by what they do.

- The outer counter goes up by one. It meets at least 16 numbers and at most 512, or 256 when the limit is known only while the program runs.
  The list has at least 16 items. Both are asked before the walk, and with fewer the loops run as written.
- The inner loop starts at a written number, and so does its sum. It only reads and computes, with at most one `if`: the one that compares a
  number worked out for the item with the outer counter. The sum changes only where they are equal. That `if` may be a jump or
  [no branch any more](#an-if-that-only-adds-or-picks-a-value-has-no-branch).
- That `if` may ask one more question about the item, before or after the key: `if sale.region == region and sale.quarter == 3`. The walk
  then adds an item only where the second answer holds. The second question doesn't read the outer counter or the sum, both ways past the
  two questions lead to the same place, and every attribute it, or the sum after it, reads belongs to an object the loop read before its
  first question, or lies in another column of the same list at the same place.
- Nothing in the outer loop may change what the inner one reads: no write to the same attributes, no call that may write them, no other thread.
  Working out a value, such as the best sum so far (`best = best.maximum(profit)`), changes nothing the inner loop reads.
  A `console.print` in the outer loop is enough to refuse: once it is built in, it writes its text to memory the pass can't name.
  What calls write is told by the proof [a loop keeps what its calls cannot write](proofs.md#a-loop-keeps-what-its-calls-cannot-write).
- Nothing leaves the outer loop early, and nothing stands in front of the inner one that calls, writes or may stop.

**When it does not:** everything above that isn't so, two sums in one inner loop, a third question, a second question that compares with the outer
counter or reads through another object (`sale.shop.quarter`), a `Long` sum that needs its overflow check, and a function that may
call itself, since the table takes up to 4 KB of its frame.

**What a program can observe:** only the time. Lives in `low_optimization_passes/keyed_sums`. Checked by
`tests/optimizing/a_sum_per_key_walks_the_list_once`, `a_sum_per_key_that_does_not_fit_stops_as_before`,
`a_sum_per_key_sees_what_a_started_call_changed` and `a_sum_per_key_passes_a_pick_and_a_second_test`.

## A decimal total is tested while it runs in lanes

```gdscript piece
func two_totals(values: List<Double>, weights: List<Double>): Double {
    var total: Double = 0.0
    var weighed: Double = 0.0
    var index = 0
    while index < values.count {
        crash weights[index] != null
        total = total + values[index]
        weighed = weighed + values[index] * weights[index]
        index = index + 1
    }
    return total / weighed
}
```

Whether a decimal from a list can be added in any order often shows only while the program runs: the list was filled from bytes, from a file or by another
function. So where [the proof](#a-decimal-sum-is-split-into-lanes-only-where-every-partial-sum-is-exact) can't tell, the loop tests its own terms. Every pass
computes its terms first, tests them, and adds them last. The sums of the pass are exact, in any order, when

- each term is a multiple of `2^-20` (of `2^-4` for a `Float`), which adding `1.5 * 2^32` and taking it away again shows: the term comes back unchanged
- the sizes of all terms so far add up to at most `2^27` in each lane (`2^14` for a `Float`), so a total never needs more bits than it has.

Halves, quarters, whole numbers and their products pass. At the first term that doesn't, such as `0.1`, the loop leaves the lanes before it adds anything of that
pass, and the loop as written goes on from there. Its totals are those it would have had, to the last bit.

A loop may keep several totals. Those that are proven need no test, and all the others share one.

**When it does not apply:** a loop that also writes, since what it wrote before it leaves would be written twice; a term that can be seen to round: a
division, a square root or a product with a number like `0.1`; or a total that doesn't start from a known number.

**What a program can observe:** only time. A loop that leaves in its first pass spends about 40 instructions on having tried.

Lives in `low_optimization_passes/vector_loops/tested_totals.spite`. Checked by `tests/optimizing/.programs/decimal_totals_over_bytes_run_in_lanes`.

## Build settings are constants

A read of a `Build` field (`build.serve`, `build.target_operating_system`) is the field's value written into the
program: the value given on the command line (`--serve`, `--workers=3`), or else the field's declared default. A
condition on it is decided while compiling, so only the branch that applies is built, and nothing is read when the
program runs.

**When it applies:** to a `Boolean`, number, `String` or enum field, read through a `Build` binding
(`uses build = Build()`), whose value is given on the command line or whose default is a literal or arithmetic on
literals (`-3`, `0.5`, `2 * 60`, D1406) or another field of the same type (`var attempts = retries`, the other
field's constant, D1664), in every build but a
development build, where the program reads the field while it runs, so that a reload can change it. The
standard library's own reads of a field its own `Build` declares (`build.hot_reload` in `Reload`) stay constants
in those builds too (`tests/reloading/hot_reload_keeps_library_options`), and so does every read of `target_operating_system`,
`operating_system` and `development`, which no reload can change: a part for the other system is in no build
(`tests/foreign/a_development_build_leaves_out_the_other_systems_library`), and a test can leave itself out of a development build
(`tests/testing/a_fallback_on_the_build_skips_a_test`). A default
written as arithmetic is the expression itself in place of the read, which the evaluation of constants folds.

**When it does not apply:** a field whose default reads anything else (a call, another field) is read from the
singleton as before, since evaluating it at each read could run it more than once. Writing a field is refused
("'build.serve' is a setting decided while compiling ..."), since a read would never see the write
(`tests/settings/build_constant_defaults`).

A field of a class (`var paint: Color = "#ffffff"`) is read from the singleton, which is made with the value the flag gave.

**What a program can observe:** only time and size: the branch not taken is not in the executable
(`tests/optimizing/build_folding`), of a `switch` as of an `if`
(`tests/compiling/a_build_setting_takes_every_type_a_text_becomes`).

```gdscript piece
uses console = Console()
uses build = Build()

func Serve() {
    if build.trace_fallbacks {
        console.print("a traced build")
    } else {
        console.print("an ordinary build")
    }
}
```

## A function nothing reaches any more is not written

A small function is written into the code that calls it, and once every call of it is gone the function itself is
left over. So once every other low pass has run, the compiler starts at the program's entry, follows every name the
written code still holds, and leaves out each function it never came to (mortaro/spite#1164). It follows the calls, the
functions whose address the code takes (a function value, a class's row in a table of calls, a callback handed to a
foreign library, work handed to a thread) and the start of every thread. It starts from the entry and from what the
runtime itself names: the handler of a native fault, the gate a crash goes through and the reload's own functions
(`LoweredProgram.keys_the_runtime_names`).

A function that [counts plainly in code one thread runs](proofs.md#a-function-only-one-thread-runs-counts-plainly) is
written twice, once for that code and once for the rest. When only code one thread runs still calls it, the copy that
counts atomically has no caller, and only the plain one is written, under the function's own name.

**When it applies:** to every function of an ordinary or a release build, the standard library's included.

**When it does not:** a function whose address is taken anywhere in code that is reached is kept, called or not, since
the compiler does not guess what a holder of the address does with it. A `--hot-reload` build, the REPL and a
development build keep every function they build, since a later line may call any of them.

**What a program can observe:** nothing it prints. A crash inside code written into its caller still names the function
it was written in, with its file and line
([failure.md](../../documentation/failure.md#what-a-crash-reports)). The
function is not in the `.functions` map either, nor in `--inspect=low-ir`. The
executable is smaller: what nothing reaches is half the code of a program that prints one line, a third of the test
runner's and an eighth of the compiler's.

```gdscript piece
uses console = Console()

func Doubling() {
    var twice = doubled(21)
    console.print(twice)
}

func doubled(number: Integer): Integer {
    return number * 2
}
```

`doubled` is written into `Doubling`, and the executable holds no function of its own for it
(`tests/conditions/a_function_inlined_everywhere_is_not_written`).

## A block is asked again only when one before it changed

Two searches of the proof that keeps an object in its function's frame go round over a function's blocks until nothing
changes: which registers hold the shared room of an empty list (`RoomHolders.find_where_it_is_held`), and which registers of
one object are still read later (`Flow.find_the_lives`). What a block answers depends only on the blocks it is reached from,
or for the second search on the blocks it leads to. So each block is asked once, and again only when one of those has a new
answer (`waits`). The last answer is the same as from asking every block in every round: both searches only ever move one way,
and end where nothing changes. The first search follows few registers: only one that a copy reads, and that is set to the shared
room in one place and to something else in another. A register that only ever gets the shared room always holds it, so nothing is
kept for it. Before that, every block kept a table of every list made above it, and a function that makes thousands of lists took
gigabytes (all tests of this repository as one program: 14 GB, on as many threads as the PC has). Whether an object is made while another of the same group is still in use is then only asked of
the blocks that make one.

## One block above each block answers every question of dominance

A block dominates another when every way to the other one goes through it. The passes ask that of loops: whether a jump back
goes to a block that dominates it, and whether an instruction runs in every pass of a loop. `Dominance`
(`low_optimization_passes/dominance.spite`) keeps one number for each block, the nearest block that dominates it, and
`dominates` walks up from there. Finding them takes a few walks over the edges, however many blocks a function has.

- **Before:** what a loop does not change (`loop_invariants`) kept a yes or no for every pair of blocks and narrowed all of
  them until none changed. A function of 400 blocks had 160,000 of them, and that was most of the pass's time.
- **What changes:** nothing in the program made. A block nothing reaches is still dominated only by itself.

## Identical functions are folded into one

Once every other low pass has run, the compiler compares the functions it is about to write, instruction by
instruction and field by field, and keeps one of each group that is the same: two instances of a generic class over
classes of the same layout (`Column<Position>` and `Column<Velocity>` when both hold the same attributes), two classes
with the same helper, two versions of one package. Every call, function value and thread start then goes to the one
kept, and the others are not written. A call compares by the group the function it reaches is in, so two functions
that each call themselves fold together, and [so do two that only call each other](#functions-that-only-call-each-other-are-folded-too),
and all their callers. An overflow check inlined from a function compares by the function it names once folded too, so two
typed copies that inlined two folded copies of `List.append` fold (`tests/classes/typed_copies_alike_are_one`), and an
overflow there is reported in the kept copy.

**What is not compared:** what never reaches the machine code. An attribute's place in memory is known to the passes by
the name of its class and attribute, and two copies of a function that read the same place of two classes differ in
that name alone. The comparison numbers those names in the order the function reads them, so it still sees which reads
meet the same place, and which place holds the room of a list (the marks on rare blocks ask that)
(`FunctionText.region_text`, mortaro/spite#506).

**What a round costs:** only a function with a twin in shape (as many parameters, registers, blocks and instructions
as another one) is compared at all (`Pass.shape_of`). The long functions, which would have the longest texts,
almost never have one. The texts the functions are compared by are written at once, on every thread (`Pass.text_of`, a
`map`), and a function that is alone in its group after a round isn't written again.

**When it applies:** to every function of an ordinary build. Where the executable reports places (a native fault's
report or a crash's call lines), each function's place and each block's place are compared too, so only functions of
one place (the instances of one generic function) fold.

**When it does not:** a function that differs in an instruction, a constant, an offset, the data it reads or a class
number is kept; so is a function that can be resumed, one a proof left facts on, and the entry. The copies the compile-time
evaluation makes of one function for each known closure it is passed (`count_where$known0` to `$known19` for a
`count(is_current)` in an unrolled loop) fold back into one (`tests/optimizing/a_counted_constant_list_makes_one_copy`,
mortaro/spite#82), and so do the free functions of classes that hold
nothing counted (`_free_Long`, `_free_Integer` and the rest). Two functions that only
call each other fold [as well](#functions-that-only-call-each-other-are-folded-too). A `--hot-reload` build and
the REPL fold nothing, since each function there must be replaceable on its own.

**What a moron can observe:** nothing a program prints. Two function values of folded functions compare equal, and a
debugger names the kept function. The `.functions` map still lists every folded function, with the kept one's span
and a fourth field `folded into <kept>`, and a native fault in shared code names every function sharing it
(`A or B (they share this code)`), so a report never points at only the kept one (mortaro/spite#783). The executable is smaller: the compiler's own by 134 KB.

```gdscript piece
uses console = Console()
var left = Left()
var right = Right()

func IdenticalFunctionsFold() {
    var doubled = left.doubled(21)
    var also_doubled = right.doubled(4)
    console.print(doubled, also_doubled)
}
```

with `Left` and `Right` each declaring the same `func doubled(number: Integer): Integer { return number * 2 }`: the
executable holds one `doubled`, and both calls reach it (`tests/functions/identical_functions_fold`).

### Functions that only call each other are folded too

Two copies of a pair that call each other are the same, though neither can be shown first:

```gdscript piece
func keep(named: Named, times: Integer) {
    if times > 0 {
        keep_too(named, times - 1)
        return
    }
    kept.append(named)
}

func keep_too(named: Named, times: Integer) {
    if times > 1 {
        keep(named, times - 2)
        return
    }
    total = total + 1
    keep(named, 0)
}
```

Called with a `Cat` and with a `Dog`, each function has two copies, and the first copy of `keep` calls the first copy of
`keep_too`. So the compiler starts from the other end: all functions of one shape are in one group, and a round splits each
group by what its functions do, where a call counts as the group it reaches. A function that is alone leaves. When a
round splits nothing, the functions of a group do the same, whichever of them they call, and one of each group is
written (`Pass.refine`, `tests/classes/typed_copies_that_call_each_other_are_one`).

A function's text is written again only when a function it calls left its group in the round before, so a chain of
functions that call each other, where one leaves in each round, writes each text a few times and not once a round. The
last line of `--inspect=low-ir` says how many texts were written (`tests/classes/a_long_chain_of_calls_is_compared_once_each`).

### Functions that differ in where equal data sits

A text written twice in a program lies in its data twice, each under a label of its own, so two copies of a function that
prints it would differ in that label. Data that never changes and holds no address is compared by its bytes instead
(`EqualData`, `tests/classes/typed_copies_with_equal_texts_are_one`). The kept function reads its own copy.

### Copies per type that are the same are joined first

A function taking a union or a `type` [is copied per argument type](proofs.md#a-function-taking-a-union-or-a-type-is-copied-per-argument-type),
and a copy that never asks for its class, or whose class takes the same way as another one, lowers to the same code.
Before any other low pass runs, the copies of a function (and the function as written) are compared with each other as
above, and one of each group stays (`IdenticalFunctions.TypedCopies`, mortaro/spite#506). Every later pass then works
on one body where it worked on several, and a caller that inlines it inlines the same one.

**What is compared:** more than at the end, since passes still read the code: the names of the places in memory, whether a read can fault, what is known of
a call's arguments, which class a release frees, and which class an address stands for. Two copies that read an attribute of two classes stay
apart here, and may be folded at the end.

**What a moron can observe:** nothing a program prints; the `.functions` map lists a joined copy as folded.
**Checked by** `tests/classes/typed_copies_alike_are_one` and `tests/unused/copies_that_read_alike_are_one`.

**What is left to gain is small.** Counted in the compiler itself, built with `--release`: 1 300 of the 2 157 copies share a body, and the 857 others take 3.6 MB of
104 MB of code. Only 170 of those are as long as another copy of the same function (0.56 MB), and no two of them differ in numbers alone: each calls
other functions, reads other places or is written in other instructions. So a body shared through one more parameter was not built.

## A foreign name is never copied

The name of each function a program calls in a foreign library is known while compiling, so the generated code hands
the system's lookup (the `library_function` primitive, `GetProcAddress` on Windows) a pointer to that name written into the executable, and keeps the address it
answers in a slot of its own, looked up once. The library's file name is the bytes of the `String` the program passed,
handed to `library_opened` (`LoadLibraryA` on Windows) as they are. Nothing is copied onto the heap to open a library or find a function in it, and
a missing function stops the program naming it from the same constant text.

**When it applies:** every foreign library a program opens, in every build. **What a moron can observe:** nothing
but the time (`tests/foreign/foreign_names`).

```gdscript piece
uses console = Console()

var kernel = DynamicLibrary()

func ForeignNames() {
    var opened = kernel.load_file("kernel32.dll")
    crash opened
    kernel.declarations["running"] = DynamicLibrary.FunctionDeclaration("GetCurrentProcessId", [], Integer)
    var asking = DynamicLibrary.Call(kernel.declarations["running"])
    var running = asking.call()
    console.print("asked", running > 0)
}
```

## The REPL, live reload and debug machinery are only in those builds

Everything that exists to look inside a running program is compiled only into the build that asks for it:

- `--repl` and `--repl-port`: everything `--hot-reload` carries but the watcher, the console
  `Spite.ReadEvaluatePrintLoop` and the session `Spite.Session`, with the allocation counts a line may read.
- `--hot-reload` (or `hot_reload = true` in `build.spite`): `Spite.HotReload` and `Spite.ReloadPoint`, eight bytes of
  room for a jump before each function, functions aligned to 32 bytes, the manifest's names of the data,
  and the check point at the end of each loop's pass.
- `--debug-memory`: the four counts of allocations, frees and live objects and bytes, and the report of what leaked.
  An ordinary build keeps the counts only when the program reads `live_allocations()` or `live_bytes()`.

**When it applies:** always: it is the inspecting itself, present only where it is asked for. **What a moron can
observe:** an ordinary build's executable holds none of it, and runs as if those flags did not exist.

```gdscript piece
uses console = Console()

func Plain() {
    console.print("no prompt, no reload slots, no allocation table")
}
```

## A setter that only stores is the plain write

Every attribute has a `set_x` and a `get_x` (D2656): the ones a class does not write are the compiler's own,
`attributes["x"].value = value` and `return attributes["x"].value`, and they are never made as functions where an
access runs them. A setter that only stores its parameter and a getter that only answers the storage, the compiler's
or one the class writes that way (a template's too), are compiled as the plain write and read of the field, and
`attributes["x"].value` with a name known while compiling is the plain field as well (no `Spite.Attribute` is made).
A compiler-written accessor is made as a small function only where a `Spite.Call` runs it, and inlined like any other.
A program none of whose files writes `.wrappers.append(` wraps nothing, so its accessors are inlined; one that does
keeps every accessor a call, so a wrapper appended to it runs.
A lookup by a name known while compiling (`Watched.functions["set_{name}"]` in a walk) held in a `var` that only an
`if` and a `Spite.Call` read is never made at run time: the `if` keeps one branch and the call is direct.

**When it applies:** every attribute access with no setter or getter doing more than store or answer. **What a moron
can observe:** nothing: the 86 benchmarks compile to executables of the same size as before the rule (mortaro/spite#635).

```gdscript piece
var level = 0

func raise() {
    level = level + 1
}
```

## A declaration only a call reads is never made

A wrapper writes each foreign function it calls into its library's `declarations`
(`_library.declarations["move_file"] = DynamicLibrary.FunctionDeclaration("MoveFileExW", ...)`), and the compiler
follows that declaration while compiling: a `DynamicLibrary.Call(_library.declarations["move_file"])` never reads the
dictionary when it runs. When the library is held in a private attribute (`_library`), the declaration names its C
function by a literal, and every read of `_library.declarations` in the class is either such a write or the entry handed
to `DynamicLibrary.Call`, nothing reads the entry while the program runs, so the write and the declaration it would
make are left out. The standard library's `Windows.*` and `Linux.C` singletons are this shape, so making one costs
its library's opening and no declarations.

The same holds for a library that a function makes for itself (`var system = DynamicLibrary()`). Such a declaration may also
name an `Export` that the function made (`var closing = DynamicLibrary.Export("dlclose", _closing)`): the call then goes
straight to the export's address. That is how the Linux part of the library gives memory back and closes a C library, so a
program that opens no library doesn't carry the reflection a declaration would bring.

**When it applies:** a private `DynamicLibrary` attribute, or a local variable the function makes once and never hands on,
whose `declarations` are only filled with literal-named declarations and handed to `DynamicLibrary.Call`. For a local
variable, an `Export` made once in the same function and read only there is as good as a literal name. A guarded read
(`var declared = _library.declarations["x"]`), any other declaration naming an `Export`, or any other read keeps every write. **What a moron can observe:** the allocation
counts of `--debug-memory`.

## A filled argument nothing changes is passed itself

A `Spite.Call` or a `DynamicLibrary.Call` takes each argument when it is filled (`call.arguments["text"] = text`),
so the value is kept in a field of the call until `call()` runs. When the filled value is a literal, a function of the class named
directly, or a local or parameter that no statement between the fill and `call()` in the same block assigns or declares again, the
compiler keeps no field: `call()` is handed the value itself. Nothing can change what the field would hold, so the
call gets the same value, and a text is not copied or counted a second time.

**When it applies:** a fill whose `call()` is in the same block, filled with a literal or a local or parameter
that the statements between leave alone. **What a moron can observe:** nothing but the allocation counts of
`--debug-memory` (`tests/memory/memory_debug_memory_fill`, 40 allocations).

```gdscript piece
func write(stream: Integer, text: String, length: Integer) {
    var call = DynamicLibrary.Call(library.declarations["write"])
    call.arguments["stream"] = stream
    call.arguments["text"] = text
    call.arguments["length"] = length
    call.call()
}
```

## A call built from what a walk hands over looks nothing up

In a copy of a walker, the function it was handed is known, and so is a setter found by a known name
(`Monster.functions["set_{attribute.name}"]`). A `Call` built from either becomes the plain call, with each argument a local.
The `var` holding the setter, and the one holding one of its arguments (`setter.arguments[0]`), get no place in the program
when every use of them is known while compiling. Those uses are: whether it is there, the argument's `name` and `class`, and the
`Call` itself. An `if` the copy decides leaves its statements where the `if` stood, so a value it filled lives until the call
after it.

**When it applies:** the class whose functions or attributes are walked is named in the code, and the `var` is never assigned
again. A walk over `.functions` still reads each function's object from the class's list to hand it over; a walk over
`.attributes` reads nothing. **What a moron can observe:** nothing (`tests/optimizing/a_setter_known_in_a_walk_is_not_looked_up`).

```gdscript piece
func raise(attribute: AttributeDeclaration) {
    var setter = Monster.functions["set_{attribute.name}"]
    crash setter
    var parameter = setter.arguments[0]
    crash parameter
    var call = Call(setter, troll)
    call.arguments[parameter.name] = 3
    call.call()
}
```
