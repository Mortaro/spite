# Architecture

## Four kinds of folder

| Kind | Takes | Answers | Writes errors | Writes text |
|---|---|---|---|---|
| step | the representation before it | a new representation | no | no |
| pass | a representation | the same kind, transformed | no | no |
| validator | one representation | the problems in it | only it | no |
| printer | one representation | text | no | only it |
| fix | one representation | the same representation, changed, and a `fixed:` problem for each change | no | no |

A representation is data only: no function on it writes text or decides an error.

## The order

Every stage folder is a class, and its own file named for the folder (`proofs/proofs.spite`, the class `Proofs`) is its entry, whose
`run` does the stage. `compiler/compiler.spite` only makes each stage and calls its `run`, in this order:

    command_line                           the settings, the program they name, the last build removed
    pass_lists                             once the program's `Build` is read: the list that chooses the proofs
                                           below (no stage tests the mode)
    mapping                                the program's folders; then validators/mapping
    symbols                                the entry class and every class it names, a class at a time as names ask
                                           for it, each read through abstract_syntax_tree's `run` (lexed, parsed,
                                           fixed by fixes/abstract_syntax_tree (and while_reading, before_asking), written by `Fixes.Fixes` through
                                           printers/spite's Printer and read again, its tags desugared
                                           by desugaring/written/tags, and the members every class has
                                           written into it by desugaring/written: each attribute's getter
                                           and setter, equals, copy and deep_copy, as plain Spite a written member
                                           of the same name replaces); then
                                           validators/tree_rules; once every class is read,
                                           fixes/after_reading, then validators/mapping
    name_resolution                        the model; then validators/name_resolution, then a reopening that
                                           changes the type of a standard library attribute or the parameters or
                                           answer of a standard library function (validators/mapping/reopened_type,
                                           reopened_parameters and reopened_answer, comparing the resolved types),
                                           before the library's own code is built on it
    high_intermediary_representation       every reached function built (building only builds); a short form that
                                           depends on types is made plain by desugaring/typed on the way
    proofs                                 the proofs, in their order (below), the rules of
                                           validators/tree_rules that need the built program among them
    fixes                                  the fixes found while or after building written, and the compile
                                           restarted on the fixed files (`Fixes.Fixes`'s `run`, below)
    high_optimization_passes               the high passes, in their order (below)
    low_intermediary_representation        the lowering
    low_optimization_passes                the low passes, in their order (below); then
                                           low_intermediary_representation/written_functions, which crashes on
                                           a call of a function never written
    outputs                                the texts (high and low representations, generated classes, the
                                           crash map), then the target's `run` (generators/windows_x64 or linux_x64)
                                           and the executable with its function map

The outputs stage runs the generator after writing the texts, so a refusal while emitting still leaves the
representations to read. With `--validate-unreached` the low stages and the generator do not run, and the outputs stage writes
only what the high representation gives. No stage reaches back into an earlier one.

### What a stage built is let go once nothing reads it

`compiler/compiler.spite` runs the stages up to the high passes in `optimized` and the lowering in `lowered_from`, so
what only they read (the symbol table's trees, the resolver, the builder and its recorded sites, the proofs, the
lowering's state) is let go when each returns. After the lowering, a build that reads none of the high side again
lets go of the high program too, keeping only its crash sites (`HighProgram.with_only_its_crash_sites`), and the
outputs let go of the symbols and the model (`Outputs.let_go_of_the_sources`). The high side is read again only by
a reload (`--hot-reload` or a session's reload, which keep the whole program for the next one, D569), and by
`--inspect`, which keeps it as before. Measured on the compiler's own
build (mortaro/spite#684): the live heap when the low passes start goes from about 3.6 GB to 2.9 GB.
What is let go is freed there by its counts, so nothing of it may stand in a ring: the context forgets the two readers
it keeps and the guards noted for the proofs, which hold it (`Context.let_go_of_its_readers`), also before a program is
built once more, the high program forgets the studies it keeps that hold it (its assignments, its singleton writes and
the locks its waits found over bands), and a pass that keeps a walk made with itself (`Rewriting(this)`) forgets it when
the walk ends. One such pair is enough to keep the whole high program until the executable is written. With five of them
cut, and what the low side lets go of below, a release build of the compiler by itself on Linux with 4 processors peaks
at 3.3 GB instead of 5.0 GB (2026-12-31).
Freeing takes time: a program of 600 functions, whose build holds 180 MB, took 5 % longer. So a program of fewer than 4,096
built functions keeps the high side until the compiler ends (`HighProgram.is_worth_letting_go`).

The low side goes the same way: a pass is let go when it has run, with everything it noted, and a function that leaves the
program (`LoweredProgram.leave_out`) keeps its key and its place, which the function map and a crash report read, and
lets go of its body.

## A stage's passes

A stage with passes (proofs, high_optimization_passes, low_optimization_passes) has a `type` for them, with the
functions every pass has, in its entry class or, where other stages take it too, in the entry class holding them all, so a class that does not fit is a compile error where it is
registered:

| Stage | Type | The functions |
|---|---|---|
| proofs | `HighProof` | `prove(HighIntermediaryRepresentation.HighProgram)` |
| proofs (on the low representation) | `LowProof` | `prove(LowIntermediaryRepresentation.LoweredProgram)` |
| high_optimization_passes | `HighOptimizationPass` | `should_run(HighIntermediaryRepresentation.HighProgram): Boolean`, then `optimized(HighIntermediaryRepresentation.HighProgram)` |
| low_optimization_passes | `LowOptimizationPass` | `should_run(LowIntermediaryRepresentation.LoweredProgram): Boolean`, then `optimized(LowIntermediaryRepresentation.LoweredProgram)` |

The passes are found by their folder, and each says itself [which it follows](#how-a-pass-gets-its-place) and
[whether it runs](#a-pass-says-whether-it-runs). A list chooses the proofs (`pass_lists/proof_list.spite`, [settings_and_plan.md](settings_and_plan.md#no-stage-tests-the-mode)):
it registers, in its own setup, in
order, with the stage's `register(proof)`, the proofs the build runs, each made there and never changed; the stage's
`run` runs them in that order. That setup is the stage's list: there is no `every_pass.spite` or `every_proof.spite`
(D1924). A pass that one build runs and another does not asks `Environment` in `should_run` (D5655); a pass that a build runs
differently is a second class beside it, or reads what it does differently from `Environment` when it is made
([settings_and_plan.md](settings_and_plan.md#no-stage-tests-the-mode)). `register` crashes once `run` has started. A high pass's entry is its folder's `pass.spite`
(class `Pass`), and a folder may hold a second one; a low pass's entry class is named for the folder and is what the stage finds,
and a low pass whose work is per function keeps that work in its `pass.spite` (`Pass(function)`), its entry class running it over every selected function (`LoweredProgram.is_selected`: every
function, except between the late inlining and `EveryFunction`, where only the functions the late inlining changed).
A pass that needs more than the representation reads it from the representation: the high passes and proofs read
the builder's context through `HighProgram.context` (the model, the symbol table, the flags, the facts asked).

A proof whose facts exist only on the low representation (after inlining, say) is a `LowProof`, declared in
`compiler/compiler.spite` and kept in its own folder of `proofs/` like every proof. The pass that reads its facts asks it
([below](#a-pass-says-whether-it-runs)). It records its facts on the representation (`LowFunction.placed_objects`,
`LowFunction.proven_tests`, `LoweredProgram.made_at_start`), and the pass only acts on what was recorded,
clearing a function's facts once it has, so no fact outlives the round that proved it.

### A pass says whether it runs

The stage's `run` asks each pass `should_run` and calls `optimized` only after a yes (D5646). So does each turn of [the check of another turn](#another-turn-for-every-pass). `should_run` changes no statement and no instruction. It answers from what the
representation says (`high.is_optimized`, a list that is empty), and a pass that acts on the facts of a proof makes that proof there, lets it `prove`, and then answers:

| Pass | The proofs it asks |
|---|---|
| `fixpoint_worklists` | `fixpoint_loops`, whose marks later stages read too, so it is asked even when no loop is found |
| `overlapped_work` | `independent_work` |
| `class_object_reads` | `steady_class_objects`, only in a build that sees the whole program |
| `made_singletons` | `singletons_made_at_start` |
| `object_placement` | `objects_in_the_frame` |
| `proven_bounds` | `bounds_proven_by_signed_tests`, then `dominating_tests`; its `SettledBounds` asks only the first |
| `checked_ranges`, and its `SettledRanges` | `register_ranges` |

Checked by tests/failure/compiler_passes_are_asked_before_they_run.

### A proof in the order of the passes

A proof whose marks several passes or a later stage read is a step of its own: a class in
`high_optimization_passes/proving/` or `low_optimization_passes/proving/` with the functions of a pass, whose `optimized` makes the
proof and lets it prove.

### How a pass gets its place

`HighOptimizationPasses` and `LowOptimizationPasses` each walk their own folder with `nested_classes`: each folder's classes that have one of a pass's functions are passes, so a
pass nobody lists still runs. A new pass says its place itself:

```gdscript piece
func runs_after(): List<Class> {
    return [HighOptimizationPasses.LayoutsByUse.Pass]
}
```

**One entry is one run.** This pass runs once, right after `LayoutsByUse`. A pass with an empty list runs once too, at the start. A low pass is named without `Pass`:
`LowOptimizationPasses.LiveValues`.

Name the pass whose work yours reads. When it reads the work of several, name the one that runs last, since the others have run by then. When nothing says which of
them is last, give those two an order first: one names the other.

| Mistake | What the compiler says |
|---|---|
| a pass without this function | it names the class: `it has no function 'runs_after'`. So is a class in a pass's folder told that only helps it and is called `optimized` or `should_run` like a pass: give its function another name |
| a name that is no pass of the folder | both names |
| passes that wait for each other | the whole ring |
| an entry for a run that never comes | the pass, the class it waits for and how often that one runs |

[passes_in_order.spite](../compiler/passes_in_order.spite) finds them and
[running_order.spite](../compiler/running_order.spite) places them, as it places the fixes, the rules on the tree and the desugaring classes. They keep names, never classes, for the reason the
[fixes](#a-fix-on-the-tree) do. `SPITE_COMPILER_CHECKS=pass_order` prints the order, one `pass:` line for each run, whatever `should_run`
answers then. The test `the_passes_run_in_one_order` holds the whole order, so a new pass is added to it where it was meant to stand,
and `a_pass_gets_its_place` tries the messages.

### A pass that runs more than once

It has more entries, in the order of its runs:

```gdscript piece
func runs_after(): List<Class> {
    return [
        LowOptimizationPasses.FurtherRooms
        LowOptimizationPasses.Inlining.LateInlining
        LowOptimizationPasses.QuestionsBeforeLoops
    ]
}
```

After each run a pass waits for the class of its next entry to run, however often that class ran before. So a class that stands twice in a row means: after
its first run, and after its second. Everything that follows a run comes before the order goes on. When several follow the same run, the one that ran last goes first. Those that
haven't run yet come after them, in the order the folder is read: files by name, then folders by name.

It is the same object each time, so what it keeps starts again in `optimized`, and what it noted of the functions is let go at its end.

#### The cleaning gets another round

The [low passes](#the-low-passes-in-order) from `table_reads` to `live_values` form a chain: each follows the one before it. The chain runs three times, because
`TableReads`, where it begins, has the three entries above. Its followers have an entry for each round too:

| Pass | Its entries in one round |
|---|---|
| `KnownHeaders` | `TableReads` |
| `JumpThreading` | `ConstantFolding`, `ConstantFolding` |
| `DeadCode` | `CopyPropagation`, `LoopInvariants`, `CopyCoalescing`, `ProvenBounds.SettledBounds` |

So a fourth round is one more entry in `TableReads`, and in every pass of the chain its entries of one round once more, where the round comes. A pass you
forget doesn't run in that round, and neither does what follows it. Where a later pass still waits for such a run, the compiler stops and names it. Otherwise
only the test of the order shows it, so read its new line from the first to the last pass of the round.

A new pass of the cleaning names the same class once for each round. A place where the chain must not go on is a class of its own that runs the pass once more:
`object_placement/placed_again`, which no cleaning follows, and `jump_threading/settled_jumps`.

### A pass looks cheaply before it studies

A pass runs over every function of a program, and most functions have nothing for it. What it does before it knows that is paid many thousand
times. So it first looks for what it can't do without, with one walk that makes no object:

- `KeyedSums` begins with a block that only compares and branches and that some other block jumps to. Its study of a loop holds dozens of lists, and it was
  made for every block of the program.
- `SteadyOrOther` leaves a function that loads no steady object or holds on to none, before it counts what every instruction writes.
- `LimitedLoops` cleans the functions it changed by itself. Asking `DeadCode` and `LiveValues` to run again after it cleaned the whole program for a few loops.
- `OwnFreeBlocks` and `QuestionsBeforeLoops` leave a function without a loop (`LowFunction.may_loop`): every loop has an edge to its own block or an earlier one.
- `TableReads` writes only those blocks again that read through the address of a table.
- A copy of a function (`compile_time_evaluation/whole_copies.spite`) reads that function only. The passes that make copies need no study of the program for it.

To find such a place, compare two compilers on the same program with a sampling profiler. What grows is seldom the pass itself: it's the allocating and freeing of its
lists, which shows under the names of the lists.

### Another turn for every pass

With `SPITE_COMPILER_CHECKS=another_turn` a build runs the passes as always, and then gives each pass, in the order of its first run, one more
turn by itself on what the others finished: the high passes where the high stage ends, the low passes where the low stage ends, before the
generator gives out registers. It writes each function before and after, so a turn that only swaps one instruction for another is seen too,
and tells one line for each pass:

```text
another turn: Compiler.LowOptimizationPasses.DeadCode changes 3 of 120 functions, 1 of them keeping their size; instructions 4100 to 4088, functions 120 to 120; 2 of them changed by no turn before, instructions 310 to 302; first Shop.restock: 'r4 = r2' became 'r5 = r3'; a second turn changes 0
another turn: Compiler.LowOptimizationPasses.LiveValues changes nothing
another turn: Compiler.LowOptimizationPasses.StaticSingleAssignment takes none: its registers are joined again only by EdgeCopies and VersionCoalescing
```

Each line also counts the changed functions that no turn before changed, with their size before and after: what the pass finds on
the finished program, apart from what it finds in the work of the turns before it. A pass that changes something runs a second time right away, and "a second turn changes" says whether it still found something in its own fresh
result: then it either has a fault or should go on by itself until nothing changes. A pass whose turn at the end would break what the passes after it
settle says why with `no_other_turn(): String`, and gets none. Before each low turn every function's register count is
[settled](#a-pass-that-adds-a-register-counts-it), and a pass that named a register past it is told. The turns stay in the executable, so the program it builds must run and answer as the
one built without the check: where it doesn't, the pass keeps something it shouldn't. `diagnostics/another_turn.spite` compares;
a build that doesn't ask pays one test at the end of each stage.

#### What the turns found

Measured on 2027-01-01 over hello, two small programs, the workbench and the compiler (9,020,427 instructions after the low passes). The
numbers are instructions, in the functions no turn before had changed:

| Pass | Found | What came of it |
|---|---|---|
| `JumpThreading` | blocks `CheckedRanges.SettledRanges` leaves unreached, and jumps to a block that only jumps: -43 in a small program, -1,571 in the workbench, -32,898 in the compiler | the unreached blocks are [cleared where they are left](optimizations.md#a-branch-the-ranges-decide-leaves-no-block-behind), and the workbench went from 181,145 to 179,913; the jumps to a jump are open, -378 in the workbench after that |
| `UnreachedFunctions`, low | functions nothing calls once `IdenticalFunctions` and the turns before have run: -13 in a small program | too small to run again |
| `Inlining`, `CompileTimeEvaluation` | more to inline and answer: +250 in hello, +265,390 in the compiler | costs more than it gives |
| `StaticSingleAssignment`, `EdgeCopies`, `VersionCoalescing` | the same code renamed and joined again | nothing |
| the cleaning (`DeadCode`, `SharedCopies`, `SettledJumps`, `ShapedBlocks`) | only what the turns before them changed | nothing of its own |

A second turn right after the first still changes something in these passes, the functions of the compiler in brackets. In the small programs
and hello it is `FilledRooms`, `LoopInvariants`, `ObjectPlacement` with `PlacedAgain`, `VectorLoops`, `SettledJumps` and `Inlining`. In the compiler
they are `OwnFreeBlocks` (1,346), `FilledRooms` (909), `LoopInvariants` (626), `VectorLoops` (459), `SettledJumps` (327), `Inlining` (193),
`CompileTimeEvaluation` (137), `CheckedRanges` (111), `SpecializedCalls` (106), `SplitClasses` (84), `SharedCopies` (28), `GroupedBlocks` (22),
`LateInlining` (21), `SingletonLocks` (21), `ShapedBlocks` (12), `SettledRanges` (12), `AppendedRuns` (9), `BandedLoops`, `JumpThreading` (4 each),
`CallsApart` (3), `CopyPropagation` and `VersionCoalescing` (1 each). Which of them is a fault and which should go on by itself is open.

### The proofs, in order

0. `proven_present`: first the cast literals (`literal_conversions`, which evaluates each cast of a literal
   the builder recorded over the high representation, so it runs in every build and `--validate-unreached` agrees with a build),
   and the lookups every tag placing their class proves (`placed_lookups`);
   then the `T?` locals, attributes and answers every assignment or `return` of which is present
   (`present_assignments` and `present_answers`, run together until neither proves more), recorded as the builder
   context's `PresenceFacts`, which `present_values` and `proven_checks` read. A refusal the builder makes first
   proves them over the functions built so far.
1. `recorded_sites`: every site the builder recorded, in the order built, judged by the proof of its kind:
   - `present_values`: a value that may be null (an unnarrowed `T?`, an unproven `[]` read) is never used where a
     value is needed;
   - `proven_checks`: no check repeats what is already proven, no `fallback` or `crash` checks a plain value, and no
     copy is made only to narrow it;
   - `loop_narrowings`: an assignment inside a loop does not undo a narrowing the next pass reads;
   - `guard_asserts`: a guard `fallback` answers only "nothing", and a last `if` is not a hidden guard;
   - `lost_writes`: a write to an object only this function holds is read, and a name read from a list is not
     assigned as its last mention;
   - `literal_conversions`: a literal's cast did not answer `null`.
   A refusal the builder still makes asks this walk first, for all but `present_values`.
   Then, `conversions_that_only_answer`: which conversions the program writes only work out their answer, so that an
   unread name one of them makes can go; see `proofs.md`.
2. `rules_after_building`: the rules of `validators/tree_rules` that need the built program (the call
   inside a call, unused names, and the lone hole, which reads whether each hole the builder built is text and
   whether its value is surely there, and is written directly when it is), and the
   reopening of the program's or a package's class that changes an attribute's type or a function's or
   constructor's parameters or answer (`validators/mapping/reopened_type`, `reopened_parameters` and
   `reopened_answer`). The symbols stage merges every reopening, so an
   unused one is checked too.
3. `switch_cover`: every switch the builder recorded covers its cases, and a `_:` answers for something.
4. `compile_time_facts`: the answers to `function_waits`, `function_writes` and their kind, and the refusal of an
   answer that would decide itself.
5. `literal_dictionaries`: a local dictionary written out and only read by keys written out holds exactly its
   entries; it records each one and marks each read of a key it lacks (a speed proof, and what lets the next proof
   refuse a `crash` on such a read).
6. `folded_crashes`: a `crash` that folds false in reached code, or that a run over a preloaded file works out as false, is a compile error.
7. `every_attribute_is_read`: an attribute nothing reads is a compile error.
8. `every_preload_is_read`: a `preload` no `Volume` reads is a compile error.
9. `narrowings_kept_across_calls`: a narrowed attribute is not read past a call that may assign it.
10. `ranges`: the ranges of numbers that let arithmetic and divisions go unchecked (a speed proof: it records its
   facts on the operations). It first reads which attributes nothing writes (`AttributeUses`) and records those
   whose default is a number (`HighProgram.numbers_nothing_writes`), which it reads as that number.
   It also records each narrowing a program wrote (`HighProgram.narrowing_sites`) and whether its range fits.
11. `narrowings_fit`: a narrowing into a plain number fits by the ranges, and a decimal that loses its fraction or
   precision is written on its own line (`validators/high_intermediary_representation/narrowing_fit`).
12. `setup_lists`: a list its setup fills with objects it makes holds exactly those (a speed proof: it records each
   counted loop over such a list in `HighProgram.setup_list_walks`).
13. `lists_in_the_frame`: a local list of numbers, texts or objects filled at its own level and then only counted and
   read by index holds a known count of items (a speed proof: it records the count on the list's declaration,
   `Declare.frame_items`, which a high pass carries with the statement, and the lowering lays the list out in the
   frame). A build that holds the program for its names or swaps code takes only lists of numbers.
14. `reload_changed_classes`: in a reload compile (`--reload-at`), which of the program's files and classes changed
   since the running program's manifest; none answers `unchanged` before anything is lowered.
16. `pure_boolean_casts`: every `Boolean(from:)` the program writes only reads, since conditions run it (D5010);
   see `proofs.md`.
17. `calls_that_wait`: a call in an index or an argument that no fix made a getter moves to a line of its own;
   see `fixes.md`.
18. `calls_that_never_end`: a function whose every path calls itself again, directly or through others, is a compile
   error; see `proofs.md`.
19. `loops_that_never_end`: a loop whose condition nothing in it can change and nothing in it can leave is a compile
   error, through the calls it makes; see `proofs.md`.
The sites `recorded_sites` judges hold what the builder resolved where it recorded them (the names in scope with
their narrowed types, the block and the statement's place in it); `proofs.md` lists them.

### The low proofs, where they run

1. `singletons_made_at_start`: which singletons the entry class's defaults make on every path, and which functions
   may run before they end; once, before `made_singletons`.
2. `objects_in_the_frame`: which objects a function makes never leave it, and how each is placed; before each
   `object_placement`, so after inlining and compile-time evaluation, and again after the late inlining on the
   functions it changed.
3. `bounds_proven_by_signed_tests`: which unsigned bound tests a signed test of the same values already proved, and
   which sign tests a never negative value decides; before each `proven_bounds`, in every cleaning.
4. `limits_before_the_loop`: which counted loops begin their pass with a test of the counter against another count, so
   that the smaller count proves both; once, after the last bounds are settled
   and right before `limited_loops`.

### The high passes, in order

Before all of them, in every build, `hidden_holds`: a name the compiler made for a statement goes with that statement
([high_representation.md](high_representation.md#a-name-the-compiler-makes-lives-as-long-as-its-statement)), so every proof
after it sees the life the name has.

Then, in a build that does not hold the program for a reload, `preloaded_texts`: a text read whole from a preloaded
file is a constant ([optimizations.md](optimizations.md#a-text-read-from-a-preloaded-file-is-a-constant)). It runs while the library's loops over
bytes still stand as written. Then `fixpoint_worklists` asks the proof `fixpoint_loops`, which studies each
fixed-point loop
([proofs.md](proofs.md#a-pass-whose-inputs-did-not-change-is-skipped-in-a-fixed-point-loop)); it changes nothing.
The pass replaces each loop the proof accepted in a production build with a worklist
([optimizations.md](optimizations.md#a-fixed-point-loop-revisits-only-the-passes-whose-inputs-changed)).

First, `unsubscribed_observers`: each `Observer` class whose `subscribe` was not built is never told, so its
   `notify` and `unsubscribe` calls are left out, with the locals only they read, its attributes nothing else touches
   are absent, and the observer and change classes no kept code names leave `HighProgram.model.order`
   ([optimizations.md](optimizations.md#an-observer-nothing-subscribes-to-is-never-told)); before that it marks each
   function value handed to an observer to hold its owner back
   ([proofs.md](proofs.md#a-function-subscribed-to-an-observer-holds-its-owner-back)). A build that inspects the
   running program keeps every observer, so there `told_when_subscribed` only makes a change once its observer has
   a link, and tells it then
   ([optimizations.md](optimizations.md#a-change-is-made-only-for-an-observer-someone-subscribed-to)). `FunctionBuilding` runs the
   same leaving out over the functions a later pass builds, and it runs once more right before `untouched_attributes`, for the classes a pass made since (`indexed_lists` makes a `Dictionary` for its index).
   Then, in a release build, `renewed_lists`: a `clear()` of a list of lists right before a counted loop that only
   appends new empty lists empties the lists it holds in place instead
   ([optimizations.md](optimizations.md#a-list-of-lists-cleared-and-filled-with-new-lists-keeps-their-room)).
   Its second part, `renewed_lists/slots.spite`, runs after `banded_loops`, which splits a loop by the slots its passes write: a new empty list
   written into a slot empties the list that was there
   ([optimizations.md](optimizations.md#a-new-list-put-in-a-slot-keeps-the-room-of-the-old-one)).
   Then `folded_runs`: in a loop whose body is setter calls and locals, a setter that stores and then calls functions
   that only store what nothing in the loop reads stores in the loop, and those calls run once after it, when it
   wrote ([optimizations.md](optimizations.md#a-setters-calls-run-once-after-a-loop-of-writes)).
   Right after it, the proof `children_stay_with_their_owner`, a step of `HighOptimizationPasses.Proving`
   so it reads the program without the telling nobody hears: in a lowered build, a back attribute that cannot be null
   (`var parent: Parent`) whose children never outlive their owner holds no count
   (`BackReferences.hold_back_without_null`, read by `holds_no_count` from the layout on); see `proofs.md`.
   Then, in a build that does not hold the program for a reload, `passed_constants`: a parameter every call hands
   the same constants, an attribute every write gives a few constants and an answer every `return` gives them
   decide the `if`s they test, and the functions only the branches left out reached leave
   `HighProgram.built_functions` before any study reads them
   ([optimizations.md](optimizations.md#a-parameter-every-call-passes-the-same-constant-is-that-constant)).
0. `literal_answers`: a number or an enum value the proof `literal_conversions` worked out replaces its call.
   Right after it, `emptied_calls`: a call of a function that has nothing left to do is left out
   ([optimizations.md](optimizations.md#a-call-that-does-nothing-is-left-out)). Then `folded_lookups`: a `tree_node.find_first_parent(Kind)` the placement proof found at one distance is that many
   parent reads ([optimizations.md](optimizations.md#a-lookup-at-one-distance-reads-its-parents)). Then `walked_lists`: a list of a few plain items made only to be handed to a function whose body only
   walks it (`proofs/walked_lists`, asked per call) is a call of the function's copy taking the items
   ([optimizations.md](optimizations.md#a-list-made-only-to-be-walked-is-never-made)).
1. `setup_list_calls`: each recorded loop over a setup's list is one direct call per item, to the function of the
   item's class. This is what makes a stage's `run` direct calls in order.
   Right after the first pass over the observers, `constant_tables` takes tables of constants nothing changes out of the
   defaults, so that every later pass has them no more to read: a list becomes one list in the data
   ([optimizations.md](optimizations.md#a-list-of-constants-nothing-changes-is-made-once)). Its `object_entries.spite` first turns a read through
   a constant list of objects into its constant ([optimizations.md](optimizations.md#a-read-through-a-constant-list-of-objects-is-its-constant)).
2. `fused_chains`: a `List` function called on the list another one gathers is one call to
   a function that holds both loops as one ([optimizations.md](optimizations.md#a-chain-of-loops-over-lists-runs-as-one-loop)).
   Then `given_functions`, in a build that does not hold the program for a reload: a function of the program that calls in a loop
   the function it is given gets a copy for each function named at a call
   ([optimizations.md](optimizations.md#a-walk-of-the-programs-own-given-a-named-function-runs-in-bands)).
3. `banded_loops`: a loop over a list's positions, an `each_` over a `List` (written out as such a loop once for each
   pass by `member_walks.spite`; a counted loop of one such call runs its count inside each band), and an `each`, `map` or `_with_index` walk given a named function (written out as such a loop by
   `passed_walks.spite`), runs in bands when its passes write only what they alone reach,
   or a list or a dictionary that the chunks can fill apart (`parted_lists.spite`, `keyed_writes.spite`).
   Right after it, the pass `overlapped_work` asks the proof `independent_work`, which marks each
   declaration whose call is quiet work and each that stands apart from the run before it. The pass
   starts every heavy marked call of a run but the last on the pool and joins each where its name
   is first read.
4. `folded_dictionaries`: a local dictionary written out and only read by keys written out is its entries.
   Right after it, the pass `class_object_reads` asks the proof `steady_class_objects`, which records
   what each class object's fill hands the reflection attributes only their constructor writes
   (`HighProgram.steady_class_object_values`), and turns a call that only answers one
   of them, on a known class object, into that constant, leaving out a local holding a class object nothing reads
   any more ([optimizations.md](optimizations.md#a-read-of-what-a-class-object-holds-is-its-answer)).
   Right before the next, `unread_fields`, which asks [the proof of what nothing reads](proofs.md#a-field-of-a-reflection-class-that-nothing-reads): a field of a reflection class nothing reads has no slot, no write and no
   constructor argument. Then `unread_fills` hands each fill whose class object no function and no reached fill
   reads any more to the next ([optimizations.md](optimizations.md#a-class-object-nothing-reads-is-never-filled)),
   after leaving out of each fill the collections nothing reads (`unread_parts.spite`). Then `static_class_objects`
   records each class object kept (`HighProgram.static_class_objects`): the lowering
   writes it in the executable's data, whole when its fill only gives it constants and class objects, and otherwise
   runs its fill once before the entry ([optimizations.md](optimizations.md#a-class-object-is-static-data)).
5. `unreached_functions`: a function only the calls those passes replaced reached is dropped.
   Right after it, `constant_texts` proves that the program writes a text only while one local holds it; where it
   does, it marks each literal nothing writes into to live in the executable's data (`TextConstant.lives_in_data`)
   and turns a split only searched into a call of `String._holds_piece`, which it writes
   ([optimizations.md](optimizations.md#a-text-literal-is-made-once-in-the-programs-data)); an interpolation only
   compared becomes a call of a comparison it writes on `String` that matches the pieces in place
   ([optimizations.md](optimizations.md#an-interpolation-only-compared-is-compared-in-place)).
   After it, the proof `set_lists`, a step of `HighOptimizationPasses.Proving`, marks each `contains`,
   `index_of` and `append` of a list used only as a set, and each loop searching one (`Call.is_on_a_set`,
   `While.searches_a_set`), and the pass `indexed_lists` calls the functions it writes for them (`contains$set`,
   `index_of$set`, `append$set`), which keep a hash index in the list. When the proof found that the sets never meet another list of their class,
   its `parted_classes.spite` first gives them a class of their own ([optimizations.md](optimizations.md#only-the-lists-used-as-a-set-hold-the-index)).
   `constant_texts` goes first: a split only searched is found by its `List.contains`, which `indexed_lists` would
   have replaced, and what `set_lists` proves covers the functions `constant_texts` wrote.
   Right after it, in every build, `appended_texts`: a text local given itself joined with more is appended to where it
   is ([optimizations.md](optimizations.md#text-appended-to-itself-grows-in-place)). `finished_texts` lets such a text take the last
   piece joined to it ([optimizations.md](optimizations.md#a-text-nobody-needs-afterwards-takes-its-last-piece-itself)).
   The same walk marks each `count`, `is_empty`, `remove_first`, `first`, `get_at` and `clear` of a list used only
   as a queue (`Call.is_on_a_queue`), and the pass `queued_lists`, right after `indexed_lists`, calls the functions
   it writes for them (`remove_first$queue` and the rest), which keep where the list starts in a slot of their own
   ([optimizations.md](optimizations.md#a-list-used-as-a-queue-keeps-where-it-starts)).
   It also marks each take of the smallest item of a list used only as a priority queue (`While.takes_the_smallest`)
   and each `append`, `clear` and taking `remove_at` of it (`Call.smallest_by`), and the pass `smallest_lists`,
   right after `queued_lists`, turns the take's loop into `chosen = 0` (or, for a decimal key, a call of
   `_take_place$smallest_by_<key>`) and calls the functions it writes for them (`append$smallest_by_<key>` and the
   rest), which keep the list as a heap
   ([optimizations.md](optimizations.md#a-list-used-as-a-priority-queue-is-kept-as-a-heap)). A dictionary used only
   as a priority queue is marked the same way (`Smallest.EntryTake`, and its `get_at`, `set_at`, `remove_at` and
   `clear`), and the same pass reads `_keys` where the take copied `keys()`, turns the loop into a call of
   `_take_key$smallest_by_<order>` and keeps the dictionary's entries as a heap
   ([optimizations.md](optimizations.md#a-dictionary-used-as-a-priority-queue-is-kept-as-a-heap)); the moves of an
   entry and the walk of its slots are written by `entry_holes.spite`, the slot kept for each place by
   `entry_slots.spite`.
6. `untouched_attributes`: attributes nothing reads have no slot, and attributes nothing writes are rebuilt where
   they are read, from the walk `AttributeUses` that `ranges` ran too, run again over what passes built since. It hands each attribute of a class it shrinks, with whether it left it out, to
   `validators/high_intermediary_representation/recursive_default`, which decides whether a kept attribute of
   `String` makes texts. A `--validate-unreached` and an inspectable build lay out no class, so there it shrinks only `String`,
   whose refusal it judges, and asks no facts of the receivers' calls (D4270).
7. `layouts_by_use`: every class's layout (offsets, sizes, packing, the shared blocks of union members, the room of
   a short text), recorded as `HighProgram.layout`.
   Right after it, `split_classes` marks each call whose receiver or argument holds one known value in an attribute
   only its constructor sets (`Call.known_arguments`), which the specialised calls read to split the class.
8. `static_objects`: the classes whose objects hold nothing and make nothing, singletons or not, each one object in the
   executable's data (`HighProgram.static_classes`).
   After it, in every build that optimises, `made_at_first_use` makes a list's or dictionary's observer only when
   something first subscribes
   ([optimizations.md](optimizations.md#a-list-makes-its-observer-at-its-first-subscription)).
9. `call_assignments`: what each call may assign (`HighProgram.assignments`).
10. `singleton_locks`: which functions wait or can be resumed, which singletons keep a lock and which loops share
   it (`HighProgram.waits`).
   Right after it, the proof `no_thread_counts`, a step of `HighOptimizationPasses.Proving` since it reads
   that walk, records the classes another thread may count (`HighProgram.thread_counted_classes`); every other
   class is counted plainly. Then the proof `copies_nothing_changes`, a step there too since it reads what
   each call may assign and the waits, marks each copy that nothing changes while it lives, and the pass
   `shared_copies` declares each marked copy from its original, and right after it `parts_in_place` turns a part that is only read into three numbers. The proof `classes_nothing_changes` and the pass `kept_copies` do the
   same for a copy that is kept, when nothing ever changes its class. Between `singleton_locks` and `no_thread_counts`,
   the proof `lone_atomic_attributes` records the attributes of a locked singleton that are atomic on their own
   (`HighProgram.lone_atomic_attributes`), which another class reads with no lock.
11. `replaced_defaults`: the defaults a constructor replaces and those only left-out defaults read, trimmed for that
   constructor, and the slots it hands a fresh object (`HighProgram.trimmed_defaults`, `trimmed_keys`,
   `fresh_by_constructor`); also those a function assigns on a local right after making it, before reading it,
   trimmed for that making (`MakeObject.trimmed_defaults_key`), and the quiet ones of the object a cast constructor or a
   preset constructor that names no `this` is called on. Right after it, `buffer_rooms` marks the `Buffer` makings that keep the
   room inside them (`MakeObject.keeps_its_room`: a local a later line appends to, an attribute's default every
   constructor appends to on its own lines); every other `Buffer(0)`, and every `Buffer(n)` with `n` over 47, is made
   without it ([optimizations.md](optimizations.md#a-buffer-carries-room-inside-only-when-it-is-made-for-a-few-bytes)).
12. `taken_parameters`: the parameters a function keeps, which its callers hand over without counting
   (`HighProgram.taken_parameters`).
13. `embedded_attributes`: an object only its holder holds lives inside it (into `HighProgram.layout`).
14. `inner_lists`: a list every constructor fills with the same number of numbers lies inside its object (into the
   layout), only in a build of the whole program that swaps nothing.
15. `inline_items`: a list's objects sit inside its storage, or in one array per attribute (into the layout).
16. `lent_attributes`: an attribute that only holds an item of its holder's list is not counted (into the layout).
   Right after it, in a reload compile, the proof `reload_reaches_moved_objects`, a step of
   `HighOptimizationPasses.Proving` since it reads the final layout, refuses a reload whose layout of a class the
   running program holds, or whose numbers of an enum's values, differ from the manifest's.
   Then the proof `steady_singleton_attributes` records the singleton attributes nothing assigns after their
   singleton is made (`HighProgram.steady_singleton_attributes`), whose loads `made_singletons` marks invariant.
   Then the proof `alone_counts` walks what may run at once (`run_at_once.spite`, the walk `set_lists` reads too)
   on the final representation and marks each function that runs alone (`HighFunction.runs_alone`), which the
   lowering counts plainly. After it, `lists_in_the_frame` runs a second time and takes the local lists handed to functions
   that only read them, as each of those functions now stands. `rows_that_lend` then marks the rows that only borrow what they are
   filled with, and `items_held_apart` the items a name holds while another list is written. Then the proof `constant_text_holders` follows every text from where it is made to
   where it is compared and marks each `String.equals` whose two sides only ever hold literals living in the data
   (`Call.compares_constant_texts`); the lowering compares their addresses
   ([optimizations.md](optimizations.md#a-text-that-only-ever-holds-constant-texts-is-compared-by-its-address)).
   It runs on the final representation because identity, unlike equality, is not kept by the passes: a read
   `untouched_attributes` rebuilds, for one, makes its text again.
   After it, in a release build, the pass `working_memory` marks on each function the attributes a call from outside
   only works with (`HighFunction.empties_at_its_end`), which the lowering empties at each of its returns
   ([optimizations.md](optimizations.md#what-a-call-only-works-with-goes-at-its-end)). It reads the finished
   calls, so it comes last.

Passes 2 to 15 run only when the program is lowered (not with `--validate-unreached`). Passes 7 to 15 make the decisions the
lowering reads, so the lowering only lowers; they read nothing a later high pass changes. The layout and the studies of calls
they share (`Layout`, `Assignments`, `Waits`, `SingletonForms`, `CoarseLoops`, `QuietValues`, `ListGets`) are
classes of `high_intermediary_representation/`, beside the representation they describe.

### A high pass that rewrites and builds functions

The builder builds what the program says, plain: a chain of templates builds each template, a dictionary literal
makes its dictionary. A high pass that replaces such a call with a cheaper one uses three kits at the top of
`high_optimization_passes/`:

- `Rewriting(rule)` walks every statement and value of a body and hands each value to the rule's
  `rewritten(value)`, before its parts, putting back what the rule answers; a rule that only reads answers the value.
- `FunctionBuilding(high)` builds the functions a pass asks for (`need`): the builder goes on from where it
  stopped (`Builder.continue_from`, `build_the_needed`), building them and whatever they newly reach, after every
  function built before, and the proof `ranges` records its facts on each new body, so its arithmetic is unchecked
  where a range proves it as in any other function. The new functions are then placed right after the first
  function whose call the pass replaced, where the builder would have built them, so the order of the others stays
  as it was. `replaced` records the function a call reached before a pass
  replaced it, for `unreached_functions`. In a build that keeps every observer (`Environment`'s
  `leaves_out_unheard_observers` is false) the new functions tell theirs too.
  A pass that leaves built functions out makes the context forget them (`keep_queued_only`), so a function a later
  pass asks for again is built again: a heap's functions asking for a `Buffer` function an earlier pass left out as
  unreached find it built, whatever else the program's system library happens to reach.
  A function whose body a pass writes itself through a building form goes to the context's `synthetic_functions`, like
  one the builder writes. `synthetics_in_the_program` counts those the program has, so `build_the_needed` adds each
  one since then exactly once, whether it was made before that call or during it.
  In a build that holds the program for a reload, it leaves no observer out of what it builds: the whole-program
  pass that leaves out the observers nothing subscribes to does not run there either, so the attributes of a class
  stay the same in the running program and in every line or reload built for it, whatever the pass happened to build.
  `need_a_plain_body` builds a function the program has a second time, as no pass has changed it, and keeps that body in
  `plain_bodies` for the pass alone: it is never one of the program's functions.
- `BodyCopy(rule)` copies statements and every value in them, and asks the rule what each value, local name, line and
  statement becomes in the copy.

A pass that builds functions runs after the proofs that decide what a program may say, so what a program may say
never depends on these passes: the sites and narrowed reads the building records for the new functions are dropped,
so the checks a compile server runs after a swap never judge code no one wrote. Moving a function to the end of the order changes the executable, so such a pass is
proven by the same outputs on every test and the same or better times on the benchmarks it affects, not by
identical bytes.

### A function that takes a class is checked as it is written

A function whose parameter is a `Class`, a `type`, a function or a declaration is compiled once for each one it is called with, so
when nothing calls it there is nothing to compile it for. `--validate-unreached` builds it as it is written and leaves out the
statements the parameter decides (mortaro/spite#1546). `building/open_statements.spite` finds them:

- a statement that names the parameter, or a variable or attribute that such a statement writes;
- everything inside an `if`, `while` or `switch` whose condition names one;
- a statement that names a variable such a condition asks about, since the condition may narrow it.

A `Class` itself decides nothing where the function only makes an object of it or narrows it: `given()`,
`given.satisfies_type(Sounding)`, `given == Cat` and `given != Cat` are built as they run for a class known only while running
([reflection.md](../../documentation/reflection.md#a-class-handed-over-is-narrowed-first)), so what `given()` makes is judged, before the
check and behind it. Anything else asked of the class (`given.has_function("rest")`, `given.attributes`) leaves its statement out, as above.

`Statements` skips them, and forgets what the program's own functions they call may write. Every other statement is judged as in any
function. Whether the function returns on every way isn't judged once a statement was left out. What the parameter decides is checked
when a call or a walk hands one over.

### A generic class nobody makes is checked with a stand-in

A generic class is compiled once for each type it is given, so one that nobody makes has no copy to check. `--validate-unreached`
makes one (mortaro/spite#1546): `building/stand_ins.spite` gives each `generic` the first type that satisfies what it asks for, a
number, a text or a `Boolean` before a class of the program, and an `Integer` where it asks for nothing. The copy goes when the check
puts everything back.

What the type decides is left out, as it is for [a class handed over](#a-function-that-takes-a-class-is-checked-as-it-is-written):
`OpenStatements` also begins with the `generic` names, the attributes and answers whose type names one, and the class's own name. So no
mistake is told that only the stand-in has. A message names the class as it is written, without a type.

A default that names one of these isn't built either, nor is a call that fills a template of the class.
The unused-attribute rule doesn't count the copy's reads: it reads a generic class as it is written.

A class stays unchecked when no type in the program satisfies one of its `generic` lines, or when a type in it is asked of the generic
itself, as `Column<$system_type.argument_class("update_each", 0)>` is.

### Checking the functions nobody calls

Every function of the program's own classes, a generic class's too, is built in a build that checks everything
(`--validate-unreached`), called or not, so a mistake in it is refused the way one in a reached function is. Every other build
refuses only in what the program reaches (D4540, mortaro/spite#872): the stage hands the builder its
`UnreachedChecking` (`HighIntermediaryRepresentation.unreached_checking()`), `EveryFunctionChecked` for `--validate-unreached`, else
`ReachedFunctionsChecked`, which builds none of them. `--validate-unreached` in
[a build that is not run](settings_and_plan.md#a-build-that-is-not-run) asks for both: every
function is checked and the program is still lowered and built, which is how the spec runner compiles conformance and
docs tests ([architecture.md](architecture.md#checking-the-functions-nobody-calls)). One that takes a member a walk hands it (as
`check_the_unreached` says) is built per member walked, never on its own, and so is a wrapper, whose answer is its
wrapped function's (`: wrapped.returns`): it is built per function it wraps. The written values met while building them
are [worked out](proofs.md#a-cast-literal-is-a-t) before they are put back, so one that can't become the type it is
given to is refused with the words of a build (mortaro/spite#1615). A build that checks them, inspectable or not
(D3740), does so once the reached program is built (`Builder.check_the_unreached`), in the same
context, and then puts back everything the check made: `building/checkpoint.spite` remembers the context (the lists
the builder only appends to are cut back to their length, a dictionary or a value is set back to a copy) and the
built functions, and `building/model_checkpoint.spite` the program model (its classes and shapes, the fillers, members
and assigned members of a shape, the functions, attributes, enums, unions and shapes of each class, and the foreign
names each attribute's library looks up). So what the proofs, the high passes,
the lowering and the outputs read is what the reached functions made, and the executable does not change.

What no build reaches (a branch every copy rules out, a line that depends on a class or a type nobody has handed
over) is still read for one mistake: after `check_the_unreached`, `building/unbuilt_class_tests.spite`
walks every function of the program's own files and hands each `.class` or codegen value compared with `==`/`!=`
that no copy built (`Context.built_comparisons`, noted by the fix and by `binary_value`) to the class-test
validator, which the type-test fix rewrites or refuses as in built code.

The validators the builder calls refuse in every function. The proofs that run after building
(`proven_present`, `every_attribute_is_read`, the rules after building) read the reached functions only, since
they prove facts the executable relies on; `every_attribute_is_read` also counts the reads of the checked ones,
which the check keeps aside in `HighProgram.checked_functions`. A context field or a model collection that the builder writes and a
later stage reads is put back here; one that is not would let an uncalled function change the executable.
The list of the program's classes (`Context.program_classes`) goes with the models: a walk over `Class.instances` reads it
(`tests/classes/a_held_class_is_made_after_a_late_question`,
`tests/constructors/a_held_class_is_made_in_a_check_of_every_function`, `tests/templates/a_class_is_made_from_its_value_beside_a_wrapping_singleton`,
`tests/templates/a_wrapping_singleton_makes_a_copy_no_one_else_makes`).

### A held class is one the program describes

`var made = kind()` compares the class it holds with one class after the other and runs that one's constructor (`Making.making_body`). A `Class` value only comes
from a class the program names, lists or asks an object for, and each of these goes through `ClassObjects.make_a_class_object`, which notes it in
`Context.reflected`. So those are the only classes compared. When something built later describes another one, the function is made again
(`Making.remake_the_making`). It used to have every class of the program, and one such call in a suite of 6,000 tests compiled the constructors of all of them.
Checked by tests/reflection/a_held_class_makes_only_what_the_program_names.

### A read through a union or a type asks each class

A read or a call through a union or a `type` is a `ShapeCall` on a member of the shape. Whether a class answers it from
its storage is asked in one place, `building/reads_by_class.spite` (`ReadsByClass.answering`), never by a pass. While
every class that fills the shape answers from its storage, the member is an attribute and the lowering loads it at each
class's own offset. The first class with a getter of its own, an enum whose numbers differ or a `T?` where the others hold a
`T` turns the shape's shared reading (`ShapeModel.readings`) into a function, `_<member>_held_as_<shape>`, and every
class gets one of that name that calls its getter or reads its attribute and then answers the common type, an `If` per enum
value whose number differs. The reading is one `FunctionModel` every `ShapeCall` of the member shares, so a class
that fills the shape later changes the reads already built, and every pass meets an ordinary call through a shape: frames,
waits, bands, proofs and drops follow it with nothing of their own to ask. `FunctionModel.name_as_asked` is the member's
own name, for a pass or a message that names the attribute.

The type a union's member is read as is chosen in `building/united_members.spite` and refused by the validator
`union_member_type`. In a typed copy the value is the class's own (`read_as_declared` translates it where the declared
member's enum is wanted).

### A write through a union or a type asks each class

`one.lives = 2` through a union or a `type` is built as an `Assign.ThroughShape`, a store at each class's own offset.
`building/writes_by_class.spite` (`WritesByClass.writing_of`) keeps one shared writing per member of the shape
(`ShapeModel.writings`). The first class with a setter of its own, or one that stores the value in another form (an
enum whose numbers differ, a number of another type, a `T?`), turns the writing into a function,
`_set_<member>_held_as_<shape>(value)`, and every class gets one that calls its setter or assigns its attribute.
Before the frame calls are started, and again when the building ends, `call_the_writes` replaces each such store
with a call through the shape, so every pass meets an ordinary call. While every class stores the value plainly nothing
is replaced and no function is made. The builder logs the call beside the store at once, so a proof after the write is
judged by what the setters may change, even when the class with the setter fills the shape later. A write of
`one.attributes[declaration].value` is the storage itself (`ThroughShape.asks_each_class` is false) and always stores.

### A call copies a function taking a union or a type

A call of a function of the program's own classes whose parameter is a `union`, a `type` or a generic holding one
(`List<Shape>`) keeps each argument whose type is a class that fits as it is (`Arguments.fitted_or_kept`), and
calls the copy of the function for those types (`building/typed_copies.spite`), named `<name>_typed_<types>` and kept
in `Context.known_function_copies`. The copy has the original's declaration with those parameters retyped, so the
builder builds and checks it like hand-written code: a member read is direct, and a mistake that only that copy
makes is told with the copy's types and the call (`EveryRule.text_in_its_copy`). The original is needed before its
first copy, so it is built and checked as written first and a mistake both make keeps the original's words; it is
listed in `HighProgram.replaced_functions` (`Context.copied_originals`), so `unreached_functions` drops it when no
call reaches it. Crash texts and sites name the function as written (`FunctionModel.written_name`).
Copies whose lowered code is the same are folded by `low_optimization_passes/identical_functions`, which compares
the code itself. A library function, a generic class's function, a constructor and a variadic parameter are not
copied, nor is a function already copied on the way to this copy for types of a smaller size (a type counts one, plus
the size of each type it is bound to), so a recursion that wraps its argument calls it as written (#601), and a parameter the body assigns or copies into a local with no written
type keeps its declared type (`TypedCopies.keeps_its_type`), since that local may later hold any value of it.

### A copy says which parameters it is made for

Its name has a piece for each parameter that is a union or a type, in their order: the class it is made for, or `as_declared` for one that keeps its
type. `add(old, new)` called with a union and a `Round` is `add_typed_as_declared_and_Round`, and with a `Round` and a union
`add_typed_Round_and_as_declared`. With one name for both, the second call would run the first one's copy and read a class as another.

### Two types with the same members

Two classes may declare a union or a type with the same members, each its own. They count as one, so a generic class or a
function is written once for both (`name_resolution/same_members.spite`). The members are compared by what their names mean in
the class that wrote them, never as text: a class and an enum by their key, a union or a type inside by its own members. Two
types that name each other are compared once, and count as the same as long as nothing in them differs. So `Tone` in two
classes with an enum `Tone` each is two enums, and the types that hold them are two types. A type read as a value, and the answer a function declares, keep the name that is
written there (`Model.Type.declared_name`).

### A type is filled by the classes that reach it

Every place names what it holds (D2635, D2637), so no type is filled with every class. A `type` is
filled by the classes that reach it, and a value moved from one `type` into another links them
(`Fitting.refill_a_shape`, remembered in `Context.shape_links`), so `follow_the_shape_links` repeats until no link
adds a class. A value narrowed to a `type` it may fit (`held.class.satisfies_type(Keyed)`) links its `type` to that one for
the classes that fit it (`Fitting.fill_with_the_fitting`, a link ending `>fitting`), so a class that reaches the value
later, as inside a copy per argument type built after the test, is tested and read as well (#712).
A value's text is a function the compiler writes on every class with a cast to `String` (`TextBridges`), named
`value_text$made` (`Model.LanguageNames.value_text`), a name no program can write, so `to_string` and `to_debug` are
ordinary names. A collection has a text only when what it holds has one, so `TextBridges.bridge` gives the held classes
theirs first: which of the two the program makes first changes nothing. The function is listed at once and its body is
built when something asks for it (`Context.unbuilt_texts`), so only the program's own context may list one: `Builder.build`
and a quick reload call `bridge_every_class`, and a `Builder` a high pass makes to continue from the program does not.
A hole or a `String` place on a value held as a `type` whose members do not ask for that text, and on
every `T?`, passes the value into the compiler's own `type Printable`, keyed `Printable` (`Literals.shown_or_null`),
which only a class with that function fills, so null shows `null` and nothing stands in for a missing one. The
library's `Console.Printable` is written with no members, and `Reading.ask_for_a_text` gives it the one no source can
spell; the messages say `String(from: X)` where it is missing (`EveryRule.missing_text`).

The reflection classes say what they hold with types a program can write. A `Spite.Attribute<Value>` is minted per
value type (`Writing.attribute_type_of`, `Instances.generic_instance_of`; its key starts `Spite.Attribute_of_`,
`Type.is_a_bound_attribute`): an instance's attribute named in the code or by a declaration answers one of its own
class (`Reads.named_attribute_object`), and a walk calls its function only on the attributes whose class fits that
function's `Value` (`WalkedLists.takes_the_attribute`), reading `.value` fitted into it. Its writer is a function of the
owner's class (`Writers.writer_of`) made only when `Value` is the attribute's own type. An instance's attributes listed as a
value are refused (`InstanceAttributeNamed`), since which attribute each item is would be known only while running.
An object made from a class known only at run time is a `Console.Shown` (`Making.made_anew_type`), and a
`Spite.Call` of a declaration known only at run time takes no arguments: its wrapper (`Wrappers.calling_on_wrapper`,
`_called_on`) tests the instance's class and calls the function, and stops for one that takes arguments. The REPL keeps each `var` in a singleton the compiler writes for its name
and class (`Reload.KeptValues`, `.spite/build/spite/kept_<name>_as_<Class>.spite`): `_loop.keep` and `_loop.kept` in the
session's code are the compiler's own calls, never library functions.

`==` on a value typed by a `type` or a union passes both sides into the compiler's own shape
`held_equals|<type>` (`Equality.held_equal`), whose one member `equals` every class that reaches the value fills with
its own `equals`, written or given (`Equality.need_the_held_equals`, through the same links as any shape). The lowering
dispatches on the left side's class and answers `false` when the right side's class differs
(`Conversions.compare_a_held_class`); a number, an enum or a name is unboxed first, an enum and a singleton compare as
they are.

### The low passes, in order

`low_optimization_passes/low_optimization_passes.spite` finds them and answers for all: a build that doesn't optimise the program
runs none. They [place themselves](#how-a-pass-gets-its-place), with the low proofs before the passes that
read them: the joining of [copies per type that are the same](optimizations.md#copies-per-type-that-are-the-same-are-joined-first), the cold reports, the singletons made at the start, a first folding and threading, compile-time evaluation, [the tables of answers](optimizations.md#a-pure-function-of-few-inputs-becomes-a-table-of-its-answers), inlining, compile-time evaluation again and the
specialised calls; then [which functions get further rooms](proofs.md#a-function-that-may-call-itself-gets-no-further-rooms), the placement ([reads of constant tables](optimizations.md#a-constant-table-is-read-while-compiling), known headers, [parts read through their holder](optimizations.md#a-part-inside-its-holder-is-read-at-its-place-in-the-holder),
object placement) and the cleaning (thirty-six function
passes from settling the singletons to the last live values, the registers written more than once renamed into
one per write and joined again once copies are read through); then direct calls and the late inlining, the placement
and the cleaning again on the functions it changed, and
[once more where a placed object held another](optimizations.md#what-a-placed-object-held-is-placed-next), where
[a caller makes the object a function answers](optimizations.md#an-object-a-function-answers-is-made-in-its-callers-frame) or where
[a question now stands before its loop](optimizations.md#a-question-the-loop-cannot-change-is-asked-before-it); then, on every function again, lending rooms to the short texts
functions answer, leaving out the counts of data constants, releasing in place, taking out
[the shares of a lock that gain nothing](optimizations.md#a-function-that-changes-nothing-shares-its-singletons-lock),
vector loops,
and the last shaping of blocks, [the shifts that make a rotation](optimizations.md#two-shifts-that-meet-are-a-rotation), live values, copy coalescing and
[the pairs of neighbouring numbers](optimizations.md#two-neighbouring-numbers-are-computed-at-once), with the live values
once more after them. Last come two passes over the whole program, the one
that leaves out the functions nothing reaches any more and the folding of identical functions, and then the marks on the
[blocks that rarely run](optimizations.md#what-rarely-runs-is-written-after-the-function). A build that swaps code (`--hot-reload`, `--repl`,
`--repl-port`), and a held development build (`--hot-reload=false`, mortaro/spite#946), runs none of
them (`LowOptimizationPasses.run`, D3746, extending D3624): the lowered code goes straight
to the generator, so it starts fast and a reload can tell a function unchanged from its lowered code
([hot_reload.md](hot_reload.md#a-reload-writes-only-the-functions-whose-lowered-code-changed)).

### A pass that adds a register counts it

`LowFunction.register_count` is one more than the highest register its instructions name, or higher. It is settled for
every function on every thread before the first low pass, since lowering writes some functions with registers numbered
by hand. From then on a pass that adds a register raises the count, and every pass and proof reads it instead of
reading all the instructions again to find the highest (mortaro/spite#963). The count may be higher than the highest
register left, so two kinds still read the instructions: the generator, and a pass that numbers new registers from the
highest one used, so that the frame stays as small (`lent_text_rooms` and `lent_object_rooms`, and only in a function that gives a room). Checked by
tests/failure/low_passes_read_the_register_count.

### An object in the pass list keeps nothing between runs

The object of a low pass is made once, runs each time its turn comes, and stays until its last turn. So it declares no
attribute: what one run needs to remember belongs to an object made for that run (`Pass`, `Study`, `Placement`), which
goes when the run ends. An attribute that still held a table of the functions would be a second owner of every one of
them, and each later pass, which [asks that its functions are held once](optimizations.md#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands),
would do its whole work on one thread. Checked by
tests/failure/compiler_passes_keep_nothing_between_runs.

### A lowered function leads to nothing it shares

A low pass runs in bands only when each function, and all it leads to that the pass may write, is
[held once](optimizations.md#a-loop-over-a-lists-positions-whose-passes-write-only-what-they-alone-reach-runs-in-bands).
The model of the program is shared by nature: every function of a class names the same types. So an attribute of
`LowFunction`, of its blocks or of what the proofs hang on it is a number, a text, or an object of that function alone,
never a class of `Model`, `AbstractSyntaxTree` or `HighIntermediaryRepresentation`. What a later stage needs from
there is read while lowering and kept as a text, as `call_form` is. One such attribute keeps every pass that writes
lists on one thread, and the whole model in memory until the executable is written. Checked by
tests/unused/a_lowered_function_leads_to_nothing_shared.

## The folders

One layout for each kind of folder, so opening one says where its entry is. `folder_layout/` walks the compiler's own
folder classes with `crash`es decided while compiling, so a stage without its entry, a pass or proof folder without its
class, a low pass without the entry named for its folder (D1923), a rule folder without `Validator` or holding anything
else, a fix layer without `EveryFix` (only `tokens` has one, the fixes of the others are [found by their folder](#a-fix-on-the-tree)) or a printer without `Printer` refuses the build, under `--validate-unreached` too (D1885,
`spite_spec`'s `compiler_folder_layout_broken`). A `Validator` holds a `check*`, the entry that is handed content and
finds the mistakes in it (D1975, which replaces D1886). The test `compiler_pages_are_true` holds that every stage has its entry, and that the pages of this folder with a section
"Where to look" name only files and folders that exist. The size of every file is held by `validators/reading/file_content_budget`
(D1854, D1925).

| Folder kind | What it holds today |
|---|---|
| stage (`name_resolution/`, `outputs/`, ...) | `<stage>.spite` (the folder's own file, the class `Stage`) |
| high pass | `high_optimization_passes/<pass>/pass.spite` (class `Pass`) and its helpers |
| low pass | `low_optimization_passes/<pass>/<pass>.spite` (the entry the stage finds, named for the folder) and `pass.spite` (class `Pass`, the per-function work), with its helpers; some folders hold several entries (D1923) |
| proof | `proofs/<proof>/proof.spite` (class `Proof`) and its helpers |
| [short form](desugaring.md) | `desugaring/written/` or `desugaring/typed/`, one class for one form, in a folder of its own when it needs helpers. Helpers of several forms stand in `desugaring/` |
| validator rule | `validators/<layer>/<rule>/validator.spite` (class `Validator` with a `check*` or a `refuse*`) and nothing else; `every_rule.spite` in the layer, or the [folder's own class](#a-rule-on-the-tree) |
| fix rule | `fixes/<layer>/<rule>/fix.spite` (class `Fix`), and `every_fix.spite` in the layer (`tree_fixes.spite` for the syntax tree, `fixes/after_reading/after_reading.spite` for the names, `fixes/after_building/after_building.spite` for the types); `fixes/fixes.spite` writes |
| printer | `printers/<printer>/printer.spite` (class `Printer`) |
| emitter | `generators/<target>/instructions/<instruction>.spite` per instruction kind |
| builder (`high_intermediary_representation/building`, `low_intermediary_representation/lowering`) | flat folders of one file per concern; a hub holding the exhaustive `switch`, and a `<hub>_state.spite` where the concerns share one state object: `lowering/function_lowering.spite` (`FunctionLoweringState`), `building/statements.spite` (`StatementsState`), `building/reflection.spite` (`ReflectionState`); `building/values.spite` has no state file, since its concerns take the `Values`. `low_optimization_passes/vector_loops` (`VectorLoopState`) is a pass split the same way |
| helper | next to what uses it: beside the one pass or proof that reads it; in the stage folder when several passes read it (`high_optimization_passes/references.spite`, `low_optimization_passes/machine.spite`); on the representation when proofs share it (`high_intermediary_representation/writes.spite`); in the tree's folder when rules and fixes share it (`abstract_syntax_tree/unused_names`). A pass may run another pass's `Pass` (`known_headers`, `partial_evaluation`), which is no helper (D1925) |
| other | `diagnostics`, `model`, `folder_layout`, `generators/<target>`, `development` (what a development start leaves to the first call), what the stages share: no stage of their own, so no layout beyond the emitter's; `cache`, the store that sits at stage boundaries, which no stage knows it reads from ([cache.md](cache.md)) |

A pass is [found by its folder](#how-a-pass-gets-its-place). The proofs are registered in the constructor of their list (`pass_lists/proof_list.spite`), in order;
that constructor takes the place of an `every_proof.spite`, and is the list a proof folder is
added to (D1924).

## The lowering of a function

`low_intermediary_representation/lowering/function_lowering.spite` is the entry of the lowering of one function. It holds
the exhaustive `switch`es over the values and statements (`lower_value`, `lower_a_statement`), the block and register
primitives (`emit`, `new_register`, `new_block`, `switch_to`), the small questions every concern asks (`is_a_pointer`,
`width_of`) and the setup of a function (`lowered`). Its fields live in one object, `FunctionLoweringState`, which every concern
takes (never the `FunctionLowering`, which would be a reference cycle). The concerns call each other both ways, since a
statement lowers a value and a value lowers a call, so none holds another as an attribute: a function that needs the
primitives, a switch or another concern makes one over the same state as a local (`var lowering = FunctionLowering(state)`).

`frame_lists` lays out the lists a frame holds and the appends of a slot, `counting` owns, retains and releases a value,
`statements` lowers a block and each statement, `values` the plain values, the operations and the objects made,
`calls` the calls, their arguments, function values and foreign calls, `singletons` the making, locking and sharing of
a singleton, and `conversions` the conversions, boxing, shape calls and the checks of decimals and ranges. The
collaborators that write one kind of function (`working`, `settling`, `callbacks`, `list_reads` and the rest) take the
`FunctionLowering` they write into and reach its fields through `lowering.state`.

### The lowering is given its settings

Where a build that swaps code lowers a program differently, the lowering reads a setting it is given, never the
mode: `LowIntermediaryRepresentation.settings_of_the_build()` fills a `LowIntermediaryRepresentation.LoweringSettings`, which the lowering keeps
on the program (`program.settings`; D4531, mortaro/spite#863). Each is what a build that swaps code needs, since a reload
replaces code and state the build cannot see:

What a build that swaps code needs is one setting, `swaps_code`, asked where it is needed:

| read by | a build that swaps code |
|---|---|
| `values.spite`, `statements.spite`, `intrinsics.spite`, `calls.spite`, `freeing.spite` ([an empty list holds no room of its own](optimizations.md#an-empty-list-holds-no-room-of-its-own)) | each list makes its own |
| `lowering.spite`, for `unreached_holders.spite` ([a store into an object no object holds closes no cycle](optimizations.md#a-store-into-an-object-no-object-holds-closes-no-cycle)) | parameters are not followed: a reload makes calls this build does not see |
| `lowering.spite`, `closing_stores.spite` | every closing store marks its suspect, and every cycle is freed at the end |
| `lowering.spite` (the fault handler), `statements.spite` ([an item that may be missing](optimizations.md#a-name-holding-an-item-or-an-attribute-is-not-counted)) | the item is counted: a reload can add the first foreign call, and the program's own code is also what was swapped in |
| `lowered_program.spite` (`name_state`, [the manifest](hot_reload.md#the-manifest)) | the state is named |
| `intrinsics.spite` (the call of `_reload_settle`) | it settles after a reload |
| `freeing.spite` | counted pointers are checked |
| `function_lowering.spite` | the call forms are kept, since a reload compares how a function is called, and [a place that can only hold singletons](optimizations.md#a-place-that-can-only-hold-singletons-is-not-counted) is counted: a reload can put another object there |

`struct_passing` is not the mode but the target: its calling convention, which says as which words a struct passed by value
goes on ([a foreign call follows the convention](#a-foreign-call-follows-the-convention)).

`checks_the_memory` is not the mode but the `--debug-memory` option: the lowering counts and checks every allocation and
reports the memory at the end.

### A test build watches every count

A count without a lock is a proof: [no other thread counts the class](proofs.md#no-other-thread-counts-a-class), or
[no other work runs](proofs.md#a-function-only-one-thread-runs-counts-plainly). When such a proof is wrong the program
loses a count now and then and reads freed memory long after, so no expected output shows it reliably. A build made with
`SPITE_WATCHES_THE_COUNTS=true` in the environment checks both proofs while the program runs
(`lowering/count_watching.spite`). It is a setting of the tests alone: no flag, no `Build` attribute, and not in the
pages for programs.

Before every count, with or without a lock, the build calls a watcher. An object keeps the first thread that counted it
in the free upper half of the class number in front of it (the counted header, 64 bits for a number under 65,536), and
two marks in the two lowest bits: another thread counted it, and it was counted without a lock because of its class. An
object that gets both marks stops the program, naming the class, whether or not the two counts met. A function proven to
run alone asks, where it starts, whether other work is running, and stops the program if so.

What counts is told apart by the work, not by the thread alone (`_counting_now`). A helper thread counts for its caller,
which waits until the helper has let go of everything: it carries its caller's number (`_count_for`), so an object only
the two of them count needs no lock ([proofs.md](proofs.md#a-helper-thread-counts-beside-started-work-only)). Started
work has a number of its own, also on the program's thread, because a helper can run beside it: a count without a lock
of an object started work counted stops the program even in a run where no helper was counting
(tests/compiling/a_watched_helper_counts_for_its_caller). The thread's number is multiplied by eight first, which leaves the two
marks and the one for started work free: a system may number two threads one after the other.

So in this build the class number is the lower half alone, and whatever asks for it (a release that finds the free
function by class, the walks for cycles, the leak report) reads those 32 bits (`CountedHeader`). Reading the whole word
would find no class: a watched program would free nothing and run no `dispose_foreign_resources()`
(tests/compiling/a_watched_program_frees_and_drops).

What is not watched: a constant, whose count decides nothing; a buffer inside its text's own block, which has no header;
the counts of a function that runs alone, which are covered by the question where it starts, not one by one. The passes
that place an object inside its holder (`embedded_attributes`, `inline_items`) stay off in this build, so every other
object has its header. A build that swaps code counts everything with a lock, so nothing is watched there.

Any other value names a class the build counts without a lock on purpose
(`SPITE_WATCHES_THE_COUNTS=Reshaped.Shape`), which is how the check itself is checked
(tests/compiling/a_wrong_lock_proof_stops_a_watched_program).

### The lowering is given what a development build adds

What only a build that swaps code lowers is a `LowIntermediaryRepresentation.LoweringAdditions` handed to the
lowering (`Development.lowering_additions()`, D4531, mortaro/spite#864). `development/reload_additions.spite` counts
every allocation in a very large program, and otherwise lays out the blocks a reload walks
([optimizations.md](optimizations.md#a-hot-reload-build-finds-its-objects-in-the-allocators-chunks)) and, in a build
with a session or one whose code reads its live allocations, counts in each thread's allocator state
([optimizations.md](optimizations.md#a-session-counts-its-memory-in-each-threads-state)). A release build counts
every allocation when its code reads its live allocations. It lays out the
reload point (the prompt's flag and objects, the check point, the crash rescue rooms, the stop of every thread); in
`_start` it starts the reloader and its alarm thread before the entry, serves the prompt after it in a build with a
session, stops the check points before the entry object is let go, and ends the pieces through `_ends`, which a
reload can swap; and after the fault handler it writes the stack guard and the settling a reload runs, with the fills, texts and defaults it
reads again ([hot_reload.md](hot_reload.md#a-reload-moves-objects-to-new-attributes)).
`low_intermediary_representation/no_additions.spite` adds nothing. The lowering does not ask which one it was given.

## A checked operation is two instructions

An instruction does one job (D1939). A run-time halt the program must carry is an instruction of its own, never fields
on the operation it guards: `Instructions.Arithmetic` holds only the operation (target, operator, operands, width,
`is_signed`, `wraps`), and a `Check` right after it is the halt when the result does not fit or the divisor is zero,
holding only what its message needs (line, shown text, type, path, owner). The low `Stop` is the halt that always
fires; the high `Statements.Stop` and the `Branch` and `Stop` that `conversions` writes for a null read or an item
outside its list are the other halts. A compile-time refusal is never carried by a pass's data: it is a validator's.

Nothing ever stands between an arithmetic and its check, and the check reads no register: it belongs to the
instruction before it by place alone, as a compare belongs to the branch the emitter fuses it with.
`LowIntermediaryRepresentation.Checks` answers the questions a pass asks of the pair (`check_after`, `is_checked_at`,
`end_of`), and `operation_count` counts a pair as one, so no size limit moves. A pass that moves or copies an
arithmetic moves or copies its check with it (inlining, unrolling, the pairing of a division and its remainder); one
that removes an arithmetic as dead or hoists it as invariant leaves a checked one where it is; one that proves the
result fits removes the check (`checked_ranges`, `power_divisions`, `remainder_tests`, `common_subexpressions`, a fold into a constant). The
emitter writes the check with its arithmetic, as a jump to a cold stop, and writes nothing for the check itself.

## A join is read from its shape

A text template, `"a {x} b"`, reaches the builder as the plain calls it means, `"a ".sum(String(x)).sum(" b")` (D5050),
written by [the typed desugar](high_representation.md#a-text-template-is-its-joins), and the builder builds them as it
builds any call and writes no mark on them. A call is a join (`Values.Call.is_a_join`, a getter) when it is the library's
`String.sum` with one argument and its receiver is a fresh text, a text constant or another join, so the lowering may
grow the receiver in place (`low_intermediary_representation/lowering/text_joins.spite`) and the passes that read joins
(`constant_texts`, ownership, the loop and work proofs) see the same calls whether the program wrote the template or
the sums. A template that opens with a hole starts from an empty text, `"".sum(...)`, so its first sum has a fresh
receiver too. A pass that proves a text may grow where it stands, though nothing fresh shows it, marks the sum
itself (`Values.Call.grows_in_place`, read by the getter too): a pass may mark a call, the builder never does.

## What a constructor takes

A model, instruction or value class takes in its constructor every field a construction decides, so a field added
later is a compile error wherever the class is built (D1932, D2000). Three kinds of field are not parameters:

- A fact a pass or a later step of the stage fills keeps its default, even where one construction already knows it:
  the ranges and folds on a `MachineOperation`, `Load.is_invariant` and `cannot_fault`, the `line` and `frames` a low
  call gets as it is emitted and inlined, `Call.is_guarded` and `hands_over`, the known arguments `split_classes` marks
  on a high call and its lowering carries, the case
  a `switch` names on its `Block` once the body is built, a `VectorLoop`'s steps and lanes, and a `Join`'s sources.
- A list starts empty and the constructions that have items fill it (`Block.statements`, `Stop.labels` and `numbers`,
  `CallAt.decimal_sizes`); it is a parameter only when every construction hands one over (`Call.arguments`), since a
  constructor is never an argument and a list parameter would cost every other construction a line.
- A field the constructor works out from a parameter (`value_type` of a `Values.Call`, an `AttributeRead` or a
  `NumberRoom`, `Class.Object.reflection_kind`).

State holders are not constructions: they start empty and fill as a stage runs, so no construction can forget a field.
They are the builders' shared states (`FunctionLoweringState`, `StatementsState`, `ReflectionState`, `SourceState`,
`VectorLoopState`, the compile-time evaluation's `State`, `EmitterState`, `AllocationState`, `ResolutionState`), the
building `Context` and its checkpoints, and the containers a stage fills past what their constructors take
(`ProgramModel`, `ClassModel`, `HighProgram`, `HighFunction`, `LoweredProgram`, `LowFunction`, `LowBlock`).
Three classes hold a part only some constructions build as one nullable value, which takes every field it holds
(D2001, D2060): a `MachineOperation` the source wrote holds its words as a `Values.WrittenOperation` (`null` on one the
compiler builds; `shown()` answers the whole text or nothing), a function or handle `Model.Type` its parameters, answer
and variadic mark as a `Model.Signature` (`signature_or_empty()` answers no parameters and no answer for any other
type), and a `FunctionModel` three. A `Model.Type` keeps its two-field
constructor, since 158 of its 166 constructions name no signature. A `FunctionModel` holds three such parts (D2001,
D2060, D2075): what a written declaration says (`Model.DeclaredFunction`: constructor, cast constructor, preset constructor, a template's
own index and the reflected answer, built once by `Reading.read_function`), what a specialisation binds
(`Model.TemplateBinding`, with a walked function pattern as a `Model.BoundPattern` and a compared enum value as a
`Model.ComparedValue`; each kind of specialisation builds it whole and hands it to `Reading.specialized`), what a walk
or known-argument copy knows (`Model.WalkCopy`, whose presence makes the function a walk copy).
Readers take `binding_or_empty()`, `pattern_or_empty()` and `walk_copy_or_empty()`, or ask the function
(`is_a_constructor`, `template_index`, `bound_parameter`, `is_a_walk_copy()`). `FunctionModel` takes every field
a construction decides in its constructor, placeholders included: name, owner, answer, declaration, the three parts and
its four flags (`is_synthetic`, `is_written_by_the_compiler`, `is_an_attribute`, `is_a_function_member`), so none is
forgotten (Mortaro, D2075); a construction names a flag it sets with a local. Its `parameters` and
`known_parameter_functions` are filled by the constructions that have them, and `placed_at_line`, `inferred_owner` and
`narrowed_names` by a later step.

## Mentioned classes are read from a stack

`SymbolTable.read_class` reads a class and then each class its tokens name. A class naming another, which names
another, would nest one call per class (#611), so a reading waits instead: `read_one_class` parses a file and adds
a `MentionReading` (its tokens, the next token, the files the current mention found) to `readings`, and
`read_class` takes steps on the reading on top until the readings it added are done. A step reads the next file
a mention found, merges those files once all are read, moves to the next token, or removes a finished reading, so
classes are read and merged in the order nested calls took. A class whose files
are all merged already, and haven't changed since, isn't merged again at its next mention (`symbols/merged_classes.spite`). Every step moves an index forward or empties the found
files, and a reading is added only for a file not yet read, so the steps end without a cap.

### Every source is read one way

A source is the program's folder, a folder it loads, a package or the standard library: a root of the map. `symbols/sources.spite`
is the one place that answers which files a source holds and which of them are read (D5414, mortaro/spite#872), so what
makes one of them faster makes all of them faster.

- `follow` applies the loads of every file a root holds, its folders included, once per root: when it's loaded, and for the
  program when its files are read. A `load` in a file nothing names counts as it does when every file is read (#705, D3342).
  A file whose code never writes the word `load` isn't even lexed: `LoadWord` looks for it outside comments and longer names
  (`payload`, `loaded`), which leaves 5 of the library's 212 files. Only one that writes the keyword is parsed.
- `read_the` hands every unread file of one kind of source to the build's `ProgramReading.read_or_note`. Only what a reading
  names is read (#694), unless `--validate-unreached` asks for everything (#702): a file is read when the reading is
  `EveryFile` (that flag, or a session without hot reload) or when it reopens a class declared outside its root. Any other one
  is left unread, and when the entry's loads are judged its tokens are lexed for the mentions alone, so the judgement stays
  the one a reading would give.
- The standard library differs in one thing: a program doesn't fix or judge its files, so nobody asks for its unread ones
  (`read_the_whole_library` does when the library itself is what's checked). Its roots are followed before the entry is
  read, so `common/` is a root by then and every class of the library is known to the entry's fixes.

A standard library file
parsed by `tree_to_ask_about` is not parsed again when it is read (`parsed_once`). A reflection walk reads its classes late, through
`Instances.read_later_classes`, which also merges a class of several files; `Folded.NarrowedReads` answers a name, a
position, `first()` and `is_empty()` over `nested_classes` or `Spite.Class.instances` from as few files as settle it,
and `CopiesWritten` reads the whole program for written copies only when the walked file is a generic class.
A late read checks the unions of a generic class it brings in once the resolver's own pass has run, and runs what
`symbols` runs over the program files it brings in (`SymbolTable.check_the_late_reads`): the doubled paths, the
repeated unions and types (`late_repeats` picks the repeats a late file is in, `Fixes.AfterReading.fixed_late`
moves them) and the mapping
rules that read files (`Validators.Mapping.EveryRule.check_the_late`). A session
without hot reload (`--repl --hot-reload=false`) still reads every program file, since its lines are compiled against
the files as the program loaded them; a hot-reload build, a session included, reads as a release build does, and a
save or a typed line that names an unread class reads it then (D4855, #926). `Types.check_a_class_member` reads them all, packages' too, before it
names who declares an unknown name.

### Many classes are read in one go

After a late read, every file read so far is asked again which trees it places and what its tags watch (`Watches.watch_the_paths`), and the
classes that grew are resolved again. For 4,000 classes read one at a time that is 4,000 walks over a growing list, 45 seconds in the tests of
this repository. Whoever knows several classes to read gives `Instances.read_classes_named` all of them: it reads the files first and asks once.

### A class finds its copies by their key

A walk or a template gives its class a copy of a function for each thing it reaches. Before it makes one, it asks whether the class has it already, and which name is
still free. A class that walks every class of a large program gets thousands of copies, so `Model.FunctionIndex` holds them by name and by key. It reads
only the functions added since the last question, and starts anew when the list became shorter or ends with another function, which is what
a checkpoint or a removed function leaves.

### A tree's type is read with the class that names it

A loaded folder's files are read as far as they are named, and a plain `Component` in `TreeNode<Component>` names no file: the class around that declares the type
may not be read yet. Which tree a tag stands in is judged before the types are resolved, so `TreeDeclarers` first reads the classes around, from the inside out,
until one declares it.

## Each file is read once

Before a file is parsed as a class, three questions may be asked about it: whether it opens with `singleton`, whether it may write a `load`, and which
classes it mentions. All of them and the parse take the bytes from `SymbolTable.source_texts` (`symbols/source_texts.spite`), so the disk is asked once
for each file. The bytes are let go when the file's class is read. Those of files that were only asked about go when
the program and its library are read, before any fix or check runs, and what the packages ask for after that goes when `Symbols.run` ends.

Whether a class is a singleton is settled by the first word of its file that isn't in a comment (`symbols/singleton_files.spite`). Nothing after that word is
looked at, so the answer costs the same for a long file. Only a file that does open with it is parsed to answer the question.

## A name is looked up once in each folder

A class is named after its file and its folders, so a name written in a folder means the same class wherever it's written there. `SymbolTable.class_files_of` keeps each answer under
that folder and that name (`symbols/found_files.spite`), the empty ones too, and an answer that is kept is found without making a text.

The first time, the name is looked for in the folder, then in each folder around it, then in the library, then in the other roots.

A file that's added, removed or moved to another name can change any of these answers. `Mapping.FolderMap` counts its changes (`note_a_change`), and
`FoundFiles` starts over when the count has moved. The folders are mapped before most names are asked for, so that happens a few times in a build.
A save that brings, removes or moves a file maps the folders again, so it begins with a new map and no answers.
So a class that's removed while the program runs uncovers the library's class of the same name, also when no other file changed (`tests/reloading/hot_reload_a_removed_class_uncovers_the_librarys`).

### A class's members are found by walking its list

`ClassModel.function_named` and `attribute_named` walk the class's list. A table for each class was measured and left out (mortaro/spite#1356): in a check of the
compiler itself the walks take 1.2% of the time, and finding class files 0.2%. About 90 places add a function to a class while it's built, and a build that is put back takes some away again. A table would
have to follow all of them. A table filled at the first question would write to the class while passes read it on several threads.

## A cast constructor waits for the class it takes

`String` has a cast constructor for each class of the library that shows as text, so reading every mention in `string.spite`
would read the vectors, matrices, dates and certificates for a program that prints one word (mortaro/spite#872). No
value of a class exists in a program that reads no file of it, so that cast constructor could never be called: it waits until
something else reads a file of the class it takes. The rule is the same for a file of the library, of a package and of
the program itself (D5414).

`Symbols.WaitingConversions` marks such a function in its file's declarations as the file is read
(`FunctionDeclaration.waits_for_its_class`) and keeps its tokens, whose names count for judging a `load` but aren't
read. The name resolution passes over a marked function. The declaration never leaves its file, so what prints a file
again, merges a class's files or compares a saved file with the kept one sees it whole. When a file of the class is
read, the mark goes and the tokens are read for mentions. A class read late, while functions are built, gives it to the
models already made (`Instances.read_the_released`), and a trial build that is put back reads them again. What exists
without a file never waits: numbers, enums, unions, null, functions, types and classes themselves. Neither does
anything in a generic class, in a typed line, or in a build that reads every file.

**What a program can observe:** the time. A program whose code, or the library code it reaches, asks for a class's
`functions`, `instances`, `nested_classes`, `call_declarations` or a function by name, or that reopens `Class`, waits
for nothing, so those lists stay the same. `class.spite` itself names them too, and doesn't count: its functions run
only when other code asks. A file every program reads, such as `buffer.spite`, must not name those lists: what needs them stands in a class of its own that is read
when something asks for it (`Spite.Json.ClassReader`).

## A class of the library keeps its key

Every class of the standard library is in a `spite/` folder of the library (`common/spite/string.spite`), so each is
`Spite.<Name>` (mortaro/spite#706). Inside the compiler a class is known by its key, and every class kept the key it
had before the move: `Mapping.StandardLibrary.key_of` drops the implied `Spite.` from a library class's key unless the
class is one the compiler builds itself (`keyed_in_the_namespace`: `Spite.Class`, `Spite.Function` and the other
reflection and machinery classes), so `String` is still `"String"` and `Spite.Class` still `"Spite.Class"`. No
program sees a key: a name is looked up from the nearest class outwards and reaches the library last
(`SymbolTable.find_files`, then `FolderMap.library_class_files_of`, which takes `X` and `Spite.X` alike), a library
class answers `Spite.<Name>` as its dotted name (`DescribedNames.dotted_name_of`), and a check that reads a name as
written asks `FolderMap.key_reached` for the key the name reaches. A class's nested classes are the ones its key holds (`FolderMap.nested_classes_of`), so `Spite.nested_classes` lists the reflection classes and a walk over it never reads the whole library.

## A key names its owner before its last dot

The key of a function, an attribute, a union or an enum is its owner's key, a dot and its own name.
`Model.KeyNames.owner_of(key)` cuts it at the last dot and answers `""` for a key with none. Splitting the key and joining
all but the last piece makes a text for every piece, and the studies ask this for every function they walk.

`Model.KeyNames.last_piece_of(text, separator)` answers what stands after the last separator, or the whole text where there
is none. It allocates one text, while `split(separator).last` allocates a list and a text for every piece.

## A root named like a class of the library has its own key

A program's folder, or a loaded one, may be named like a class of the library (`json/json.spite`, whose class is `Json`),
and its key must not be the library's, or the two files would be read as one class (mortaro/spite#1273). Every root's key
is made in one place, `FolderMap.add_a_commit_root`, which asks `Mapping.RootKeys.key_of`: a name the library has gets the
key `Own_Json.Json`, and so do the types and unions the `Spite` class declares, which have no class file (`Nothing`, `Number`),
and the classes the compiler writes for a test run (`TestRun`, `TestNotes`, `TestedRooms`); any other keeps its name. No folder can make a class named `Own_Json`, since a class name holds no
underscore, and only that root is under it, so the ordinary lookup outwards finds the root's class before the library's, and
nothing outside the root finds it by accident. `Json.Note` written elsewhere reaches a class inside the root last
(`FolderMap.reached_last`), after the library's own.

No author sees the key: a class's shown name leaves the outer part out (`FolderMap.written_name_of`), and so do the
diagnostics printer, the texts a program halts with, the `.functions` map a crash report reads its
names from, the lines a reload answers and the compile server's log (`RootKeys.shown`). A text an author wrote is never
changed. Code that asks for the class around a root asks `SymbolTable.outer_class_of` or `DescribedNames.namespace_of`,
which answer none. The code a session writes stands among the library's classes, where `Json` is the library's, so it names a
root's class by its key (`Context.written_in_the_library`).

## The library's members are named by reflection

The compiler names a library member it builds on (`List`'s `append`, `Buffer`'s `filled_bytes`) once, in
`symbols/library_members.spite`, and everywhere else reads it from there (`library_members.list_append`). Each name
there is reflection on the class that has it (`List<Integer>.functions["append"].name`), so a library rename breaks
the compiler's own build instead of its output (mortaro/spite#970), and the name is known while compiling, so reading
it costs nothing (mortaro/spite#1226). A generic class is asked through any copy: `List<Integer>` and `List<String>`
list the same members, as the copies are made from one declaration, so the table names one copy and nothing else does.
A function is asked with a `crash` first, since its lookup answers a `FunctionDeclaration?`.

What reflection cannot reach stays a plain text in the same file, each with the reason beside it: the fields of a
class that stores its values itself (`List`, `String`, `Dictionary` describe no attributes, mortaro/spite#1224), the
members of a class internal to the library (`Spite.Fault`, `Spite.Asserts`, `Spite.Settings`, `Spite.CopyTable`, which
no code outside the library may name), a private member (`List`'s `_read_value`, `Buffer`'s `_is_foreign`), which
reflection names only inside its own class, `Spite.Function`'s fields, and walk members, which a class does not list. A
name every class may answer (`dispose_foreign_resources`, `equals`, `get_at`, `set_at`, `deep_copy`, `contains`) belongs to the language,
not to one class, and is a constant of `Model.LanguageNames`. A member the compiler writes itself
(`_deep_copy_in`, `_function_list`) is named where it is written. Each text of the table, an internal intrinsic of
`Spite.Fault` or `Spite.Settings` too, also stands in `Symbols.LibraryNames.relied_on`, so a library without it is
refused at every compile.

Only names that are no library member stay texts elsewhere: class names, command-line flags, the system's own
routines, operator names (`multiply`, `less_than`), a vector's `x`/`y`/`z`/`w`, the markup's `parent` and `children`,
and the members the language gives a function value, a walk or a stored attribute rather than a library class
(`instance`, `value`, `declaration`, `map_name`).

### What a pass may know a member by

An optimisation that goes by a member's name helps only the library's form of it, so a pass or proof knows a form a
program could write itself by what the member does, and a name stays only where it tells what no body can
(mortaro/spite#1143):

- **A walk** (`each`, `each_with_index`, `map`, `map_with_index`, `each_<member>`, on a `List` or a `Range`) is known
  by [its loop](optimizations.md#a-walk-is-known-by-its-loop), so a member a reopening writes the same way is banded
  and proven as the library's is.
- **A list's storage** is named: `_length`, `_read_value`, `_write_value`, `append`, `get_at`, `set_at` and the
  members that move or take items. Every walk calls these, the library's and one written by hand, and what they do
  to the storage is not in any body a pass could read.
- **A layout that changes a list's storage** ([a set's index](optimizations.md#a-list-used-as-a-set-keeps-a-hash-index),
  a queue's ring, a heap) names each member it writes again for that layout. A call of any other member on such a
  list, a reopening's own included, refuses the layout, so a member written by hand is always right, only not
  faster.
- **[A list's objects inside its storage](optimizations.md#a-lists-objects-sit-inside-its-storage)** names the five
  members whose handling of items no body can say.
- **[A chain of loops over lists](optimizations.md#a-chain-of-loops-over-lists-runs-as-one-loop)** names the three members a
  step's loop is made of: the count, the item read and the append. Each step is known by its loop, not its name.

### The slots the lowering writes are known by their declaration

Some attributes of the library are written by the lowering as well as by Spite code: the storage and length of a
`String` or a `List`, a `Buffer`'s `filled_bytes`, a `DynamicLibrary`'s `handle`, a `ForeignCallback`'s parts. A
stage that must not take such an attribute for one nothing writes, or must not move it, asks the attribute
(`is_a_slot_of_the_lowering`), never its name (D5833). Name resolution sets the mark once, where it reads the
declaration (`NameResolution.LoweringSlots`): the class has to be the library's, and the attribute one the lowering
fills in that class. A program that reopens `List` and gives `_length` its default again still declares that slot. An
attribute of a program's own class named `_length` or `handle` is an attribute like all others, and so is a `handle`
that a program adds to `String`. A generic copy (`List<Integer>`), a build from the cache and a reload get the mark the
same way, since each reads the declaration again. The test `compiler_stages_know_the_slots_by_their_declaration` lists the
places after name resolution that still compare a name with such a slot, or keep a list of their names, and don't ask the
mark: the list only gets shorter.

### A getter with a wrapper is called

A getter that only answers its attribute is read in place, so whether it has a wrapper is decided before any reader is
built. When a program's own singleton adds wrappers (`SymbolTable.wrapping_classes`, the classes whose text holds
`.wrappers.append(`), `Builder.find_the_wrapped_functions` first builds those singletons' constructors and what they
reach, walks over functions included, notes each function a wrapper was added to (`FunctionModel.has_a_wrapper`), and
puts back everything else it built, as the check of the functions nobody calls does. The classes whose files it read
join the program again (`Resolver.join_what_was_read`), since a file is read once. A getter with a wrapper is then a
call wherever it is read (`Accessors.reads_its_storage`); every other getter is read in place, exactly as in a program
that wraps nothing. A setter is the same: only one with a wrapper is called where its attribute is written
(`Accessors.writes_its_storage`).

A wrapper that first pass did not see (one added from a function that waits for late answers, say) is never skipped:
when `Wrappings.add` meets an accessor without `has_a_wrapper`, it marks it and the build stops, puts the program model
back as it was before the build (`Building.ModelCheckpoint`), joins the classes whose files the stopped build read
late (`Resolver.join_what_was_read`), and builds again with a fresh context, at most `most_wrapping_rounds` times;
each round marks at least one more accessor. In the last round, and in a build that
continues another (a reload, a pass that builds more functions), such a wrapper is the error `compiler fault: the
wrapper added here to '<function>' was found after code that may read or write its attribute in place was built`. A
build that continues another asks this of every accessor, in a program that wrapped nothing before too, so a save that
adds a wrapper ends the quick reload with that error, the reload answers `full`, and the whole program is built again
with the wrapper.

### A function the program only asks about

`is_stateful`, `is_mutated`, `reads`, `calls` and a list of functions need the bodies of functions the program may never call (`Context.need_to_describe`).
A function of a generic class, or one made from a template, can have a body that fits only some types:

```gdscript piece
func write(value: $value_type): String {
    if $value_type == List {
        return write_list(value)
    }
    return "{value}"
}
```

`write_list` is never built for an Integer, and asking about it must not refuse the program. So such a function is only tried (`AskedFunctions.is_only_tried`). When its body doesn't
fit, what it told is taken back, and the build starts again as it does for a late wrapper, this time without that body: `Declarations.can_be_built` answers false, a class that has it is
judged by its other functions, it reads, writes, changes and calls nothing, and calling it through its declaration stops the program and says so. When a body does call it, it isn't only asked about, and its mistake is told.

A function of an ordinary class has one form, so a mistake in it is always told.

### Which classes stand in a tree

A type that lists `tree_node` is met only by a class the program places in a tree (D5425). The classes the syntax tells are known before anything is built:
those a tag names, those that hold tags and those that declare the variable (`TreeMembers`, `SourceFile.is_placed`). The others are found while building, each at
its placement: a call that puts an object under a place (`TreePlaces.judge_a_placement`) or a value handed over where such a type is asked for
(`TreePlaces.note_a_fit`). Both go to `ProgramModel.standing`.

A question (`satisfies_type`, `x.class == Piece`, a typed copy) is answered while compiling, so it may come before the placement. `TreeStanding` remembers
which classes it told apart. If one of them is placed later, the build starts again with what it learned, as it does for
[a late wrapper](#a-getter-with-a-wrapper-is-called). What stands in a tree only grows, so this ends, and a program that asks nothing never starts again. A quick
reload can't start again: its save goes `full`. Placements in functions nobody calls count only for those functions, so `--validate-unreached` changes no answer.

A class nobody declared a place for gets one when something asks for it (`TreePlaces.grow`), in its file and in its model. `TreeStanding.grown` lists those files, so a
checkpoint can take the place out again, with the comparison written before it and the defaults built before it (`Context.left_out`). `DefaultOrder` judges
only the defaults built for the attributes the class has at the end.

A class read while the build runs may tag one that is filled already, and that one's file grows (`Live.Watches.grown`). The files stay as they were read when a
checkpoint is put back, so what they grew by is filled into the models again (`TreeStanding.grown_by_reading`, `Instances.fill_the_growth_again`).

### A tree read is judged by every test

`crate.tree_node` is an error when nothing in the program places a `Crate` in a tree (`Builder.judge_the_tree_reads`). In a test run the placement may stand in
another test than the read. So a run of some tests (`--test=name`) judges no such read, as it judges
[no attribute](proofs.md#a-test-run-builds-only-what-its-tests-call). When a large run [is compiled in parts](settings_and_plan.md#a-large-test-run-is-compiled-in-parts), each part writes
down the classes it placed and the reads it couldn't judge. A class no part placed is judged by the part with the read, which is compiled once more by itself
and tells the error. Checked by tests/testing/a_test_run_in_parts_answers_as_one (`placing` and `unplaced`).

### A note is told once a build

A note is printed when it is found, so what a first pass built and put back (the wrapped functions, the late questions,
a build that starts again) has printed its notes already, and the build after it finds them again. `Diagnostics.Notes`
asks `Gathering.is_told_first` for each note and prints only those the build has not printed. `Gathering.start` and
each quick reload begin with none told.

### A getter's written name

A program writes `list.count` for the library's `get_count`, so a name matched on the written program, before the
call is resolved, is the getter's written name: `library_members.written(library_members.list_count)` answers `count`,
through `Model.AccessorNames.read_by`, the rule the language reads getters with. A name that is no getter is written
as it is declared, so `library_members.list_each` is compared as it is.

## The library's names are made once

`Symbols.LibraryNames` holds about a hundred made texts that never change while a compiler runs, and the study of a frame
loop asks for them at every statement it looks at (`Frame.Accesses`, `Frame.Mentions`). So the class is a `singleton`: made for
each of them, those texts were most of the time a program with a large frame loop took to build. Nothing may write to its lists;
who needs another list copies one.

## The resolver and the reflection builder

A class too large for one file keeps its fields in one state object, and each concern is a class beside it that takes
that object (never the entry, which would be a reference cycle), as the emitter does. The more basic class never
names the one above it.

The resolver (`name_resolution/resolver.spite`) only holds the state and the concerns and starts the resolution.
`ResolutionState` holds the fields; `same_members` finds a union or type already written under another name,
`instances` (the `monomorphiser`) is the worklist of classes to fill and the generic instances minted for it, `types`
resolves a written type, `owners` works out the owner and class of the names of a template, `reading` reads a class
file's declarations into the model, and `declared_names` reads the enums, unions and types a class declares. A class
waiting in the worklist is filled by a `Reading` that `instances` makes when it drains the list, since `types` asks for
a drain and `reading` asks `types` for a type.

### A class is filled once, in its turn

Name resolution never nests one class's filling inside another's, so its stack does not grow with the program (#609).
A class's enums, unions and types are read when it joins the program (`Instances.join`), before any class is filled:
`Owner.Kind` needs only those names, so a type naming one never waits for its owner. Then one loop drains the worklist
in the order classes joined, each class filled once. A drain asked for while that loop runs (a type resolved inside a
fill, a class read late) returns at once and leaves what it added to the loop. The one type that reads another class's
functions, `$value_type.argument_class("name", 0)`, is written in a template, and the class bound to `$value_type` joined
before the instance that binds it, so it has had its turn.

The reflection builder (`high_intermediary_representation/building/reflection.spite`) is split the same way, over
`ReflectionState`: `described_names` (names and paths), `features` (which reflection functions the program asks for),
`writing` (constants, locals and calls a fill writes), `class_objects` (the objects of classes, enums,
unions and types), `declarations` (the objects describing one declaration), `wrappers` (the wrappers of a described
function), `member_lists` (a class's attribute and function lists), `fills` (the fill of each reflection object) and
`making` (the constructor of every reflected class). Beside them, `fill_reads` keeps what one fill read and
`repeated_fills` answers which fills would read something else by now
([A fill is made again only when what it read changed](#a-fill-is-made-again-only-when-what-it-read-changed)). A caller names the concern: `reflection.class_objects.class_object`,
`resolver.types.type_in`.

The statements builder (`high_intermediary_representation/building/statements.spite`) keeps its fields in
`StatementsState` (`statements_state.spite`) and builds a block and each statement. Like the lowering, its concerns call
each other both ways, since an `if` builds a block and a block builds a loop, so none holds another as an attribute: a
function that needs another concern makes one over the same state as a local (`var statements = Statements(state)`).
`statements` holds the block and body orchestration, the exhaustive `switch` over the written statements (`build`), the
variable, the evaluation, the return, an `if` up to its else branch and the `fallback`, the facts an `if` proves and what the builder
records for the proofs; `ifs` builds the chain of an `if`'s `else if`s, its else branch and the `if` whose condition
is decided; `assignments` writes a name, an attribute, a bound member, a shape and an index and forgets
what a write undoes; `loops` builds the `while` and the checks a loop asks of a count
or a bound; `switches` builds the `switch`, checks its cover and its case kinds and reads a case's condition; `class_test_copies` builds the `then` of an `if`
on an `or` of class tests of one path once per class, each copy narrowed to its class, and while it does the context
knows those classes, so a member that several of them lack is told once with all of them; `several_classes` does the
same for what follows a `fallback` or `crash` on such an `or`, and only when the rest reads a member that not every class
of the union has: otherwise the rest is built once, and the `or` proves only that the value is there; `crashes`
builds the `crash`, the guard's failure, and the site and identity a crash is recorded under; `reports` writes the
program that prints a crash's report and the parts of the failed condition it shows. A caller outside names the entry:
`statements.function_body_of`.

### A fill is made again only when what it read changed

Reflection's objects are filled once no function waits (`Builder.fill_the_reflection`), and a fill may ask for functions
nothing else reached. Building those can change what an earlier fill said: a new function reads `source_line`, so every
fill that writes lines needs them now, or it makes a `Medal`, so `Medal.call_declarations` has one more.

When such a change comes, `Builder.describe_again` asks `RepeatedFills.is_out_of_date` of each fill and makes only those
again. Hot reload and the REPL still make every fill again.

- **What a fill read** is kept beside it (`building/fill_reads.spite`): each setting of `building/features.spite` it
  asked and the answer it got, how many written calls of its class it listed, how many classes the program had if it
  listed the copies of a template, and which classes its attributes hold.
- **What would be made again**: `building/repeated_fills.spite` compares that record with the program of now, and only a
  fill that would read another answer needs making again. A fill that asked for calls or for wrappers is made again when
  any of those changed. One that asked for reads and writes is not: it calls functions whose bodies are written on the
  finished program ([proofs.md](proofs.md#lists-that-share-their-parts)). A fill whose class gained a function is made
  again as well.
- **What may read more**: a question a fill asks about something that can still change goes into its record. A record
  that forgets one keeps an old answer in the program.
- **How to see it**: `--inspect=high-ir` ends with one line per fill and how many times it was made
  (`filled Spite.Class:Medal: 2`).

In a profile of Slop's physics check (133 s) from before this, the first round of fills took 31 s and the second 34 s.

### A declaration names a class only when it is asked

A class that is described gets a fill of its own, and that fill describes its functions, which are built for it. So every
class a description names costs as much as one the program asks about. `some_function.reads.count` used to name the class
and the owner of every attribute on the list, and a program of 400 small classes built 400 descriptions to count them.

Four fields of a declaration, and the outer class of a class, hold another class. A fill writes the real one only when
something can read it, and `Nothing` otherwise (`ClassObjects.class_in_a_declaration`):

| Field | Setting |
| --- | --- |
| `owner_class` of an attribute or a function | `h` |
| `class` of an attribute | `v` |
| `class` of an argument | `i` |
| `returns` of a function | `q` |
| `outer_class` of a class | `u` |

`Features.reads_a_field` asks whether a function that is built reads the field: each read of an attribute of a class of
`Spite` is noted where it is written (`Context.note_a_read_field`), in its getter, in a function of a reopened class and
in a walk over the attributes of a declaration, which lists private attributes too. `equals` of a declaration reads
them all. Each answer is a setting like the others, so a function that is built late makes the fills again.
A declaration made in the middle of a function of the program has no fill to make again and always names its classes.

### A walk over functions learns of the late ones

`part.functions.each(wrap)` with a walker that needs each function's name is written out: one step for each function the
class lists, in the order of the list (`building/known_walks.spite`). The list itself is a fill, and a fill is made again when
the class got one more function. That happens late: a question like `getter.reads` describes functions nobody calls, and
building one of them makes a getter.

So `Context.function_walks` keeps each written walk, with the block its steps stand in. Each time the reflection is
filled, `Builder.tell_the_walks_of_late_functions` compares the number of functions of the walked class with the number
the walk knows, and writes the missing steps into that block at their place in the list. Nothing else is written again.

### Checking the fills

Once the build settles, the `reflection_fills` [check](settings_and_plan.md#checks-for-whoever-works-on-the-compiler) makes
every fill anew from a `Checkpoint`, compares its printed high representation with the one the program holds, and puts the
build back. A fill that differs is named, `a fill says what is no longer so: Spite.Class:Medal`, with the first line
that differs. It ends with `reflection fills: 210, made again 12, 3 of them for nothing, 0 stale`.

With `first_fills` it compares the first fill of each class instead of the last one, so a program whose fills had to
be made again names them. The test `a_fill_is_made_again_only_when_it_would_differ` runs both, on a class that is made in
a function only its own description asks for.

### The waiting functions are built in the order they were asked for

`Context.need` appends a function to `context.waiting` once; `Builder.build_the_waiting_functions` takes them from
its front, building each in the order it was asked for (what it asks for goes on the end and is reached in the same
walk). `Building.WaitingFunctions` holds them: it counts how many were taken and moves none, and lets the list go once
the last one is taken. A plain `List` would move every function still waiting, once per function built: on a program of
7,200 files that was 69% of a 20-minute check (mortaro/spite#812). [A list used as a
queue](optimizations.md#a-list-used-as-a-queue-keeps-where-it-starts) isn't found here, because the builder is reached
from code run at once and also cuts the list back (`truncate`).

### An else-if chain is built in a loop

An `else if` is an else branch holding one `if`, so built by nested calls each link would deepen the stack by
`build`, `build_if`, `other_branch_of`, `block_of` and `build_all` (#612). `ifs.build_if` builds the chain in a loop
instead: `statements.built_up_to_its_else_if` builds an `if` up to its else branch and, when that branch is an
`else if`, does what those calls do before they build the inner `if` (enters the other branch, opens the block and
its statements, notes the statement), keeps what they would hold as an `ElseIfLink` and answers the inner `if`.
Once an `if` with no `else if` is built whole, the links are closed from the last, doing what the calls do after,
so every state change happens in the order of the nested calls. Each turn takes the next `if` written in the chain,
so the loop ends with the chain and needs no cap.

### An else-if chain is walked in a loop

The high representation keeps an `else if` as an else branch holding one `if` (`If.else_if` answers that `if`; the
syntax tree's `IfStatement.else_if` does the same), and a `switch` is built into the same chain, one link per case
(`Switches.switch_chain` builds the cases in order and links them from the last). A walker that went down it by nested
calls would deepen the stack by its block, statement and `if` functions for every link (#626), so every walker after
the parser takes the links in a loop: the passes, the proofs, the analyses of the high representation, the lowering,
the printers, the syntax-tree walk (`AbstractSyntaxTree.Walk`), the markup desugarer, the validators that go into
branches and the fixes that look for a chain's last line (`FixableSite.last_line_of`). A walker does what it does for an `if`, walks the `then` branch, and moves to the next link instead of
calling itself on the else branch. What it would do on entering the link's block (a scope, a saved flag, a counted
depth, a found statement) it does there, and what it would do on leaving (a fact joined after both branches, a flag
put back, a list replaced) it keeps per link and does from the last link back, so everything happens in the order
the nested calls took and no executable changes bytes. The lowering keeps what `lower_block` and `lower_statement`
would hold for each link in an `ElseIfLink` (`low_intermediary_representation/lowering/ifs.spite`). Each turn takes
the next link of the chain, so the loop ends with the chain and needs no cap. Freeing a chain is the free functions'
work ([Freeing a chain takes no stack per link](optimizations.md#freeing-a-chain-takes-no-stack-per-link)).
Sampled on a 597-link chain and the 1201-case `switch` of `tests/packages/file_content_budget`, no stage after the parser goes
deeper than it does for a 20-link chain; the deepest stack of a build is the formatter's (#608).

### An operator chain is walked in a loop

`a + b + c` is read left to right into a left-leaning tree, `(a + b) + c`, so a long sum is as deep as it is long
(#627). The parser already reads it in a loop; every walker after it takes such a chain in a loop too: it goes down
the left side while each left operand is another operation, handles the leftmost operand, then each link's right
operand and what it does for the link, from the lowest link up, in the order the nested calls took. The builder
(`Operators.chained_binary_value`) does so while each link is an ordinary arithmetic operation that reads its left
side first (no `and` or `or`, no decimal constant, no test of a class or a maybe), the lowering
(`Values.lower_operation`) while each link is an unfolded operation other than `and` and `or`, and the syntax-tree walk,
the formatter (`ExpressionPrinter.binary_text`, which stops going down at an operand a fix replaces, so the replacement
is printed), the rewriting of the passes, the ranges proof, the value walkers of
the passes, proofs and printers (`<walker>_in_a_chain`) and the syntax-tree checks of the builder, the validators and
the model (`InnerCalls.either_side_holds_a_call`, `ConstructorPaths.mentions_in_a_binary`) for every operation. A check
that only reads the tree (`Operators.is_a_decimal_constant`) walks its left side in a loop as well. A walker that answers a value for an
operation from its two sides starts from the answer of the leftmost operand and folds each link's right side into it
from the lowest link up (`operated` of the literal conversions, the printer's `operation_text`); one that stops early
stops the fold where the nested calls would have stopped (`is_a_quiet_operation`); what a walker did for a link
before going down (a step counted, a type counted, a compared side noted) it does for each link on the way down. So
no walker costs a frame per term of a sum. Walkers that follow only `and` and `or` (the narrowing of conditions, the
default guard's flip, the build conditions) still call themselves on the left.

The values builder (`high_intermediary_representation/building/values.spite`) builds the value of every expression.
Its concerns take the `Context` and the `Values` and do not hold their parent, as `declared_walks.spite` does, so
`Values(context)` and every caller that holds a `Values` stay as they are; the fields they share (`temporary_count`,
`spread_into`) stay on the `Values`. A concern that needs another makes one as a local
(`var fitting = Fitting(context, values)`). The order of the fits, of the calls and of the operators is written as plain
functions in each file, never as a list of rules, since the order is the meaning. `values` keeps `value_of` (the
exhaustive `switch` over the written expressions), `known_constants` and the helpers more than one concern uses;
`operators` builds the binary and unary values, logic, comparisons and class tests; `literals` the literal, default,
text, enum and `this` values; `fitting` the fit of a value to a type (`fitted`), its conversions, unions, shapes and
signatures; `collections` the list, dictionary and object literals, the index and the foreign call; `reads` the
names, members, getters, attributes and what a build setting reads; `walked_lists` the walks over the classes, values
and attributes a class declares; `arguments` the arguments of a call, their spreading and the refusals of a value passed;
`calls` the calls, constructions, member calls, preset constructors and function values; `templates` the specialising of a member
template, pattern matching and the template match; `questions` the value calls,
the reflection questions, the waits and writes questions and the folded counts. A caller outside names the concern:
`operators.condition_of`, `fitting.fitted`.

A link never works over the links below it again, so a chain costs time in proportion to its length (#649). The
builder answers `is_a_decimal_constant` for every written link once, from the lowest up
(`Operators.decimal_links_of`), before it walks the chain (`chain_link_at`), and hands each link the constant fold of
the links below (`finished_with_the_folded_left`), which `operated_value` uses only while its left side is still the
one it was handed (no swap, no comparison of equals, no maybe made present). The ranges proof carries the range of
the links below up the chain (`prove_after_both` is handed both sides' ranges) instead of asking `range_of` of the
left side, which would fold the whole chain below each link.

A chain of calls is as deep as it is long too, so a rule asked at every call writes its receiver as text only when it
refuses the call (`OperatorCall.Validator`, #1354). A chain of calls that answer texts still takes long: the room for
each text in the frame is worked out over the whole function. `and` still costs the square of its length: each link reads again
what the whole left side proves, asks again whether it is known while compiling and whether it is quiet.

### An operation is written out only when asked

A `MachineOperation` keeps how it was written for the texts that name it: the constant overflow error, the overflow
check's message in the executable and `--inspect=high-ir`. Its `WrittenOperation` holds the
expression it was built from (`expression`, `shows_its_sides` when its sides are the operation's left and right,
`before` for the `0 - ` of a negation), and `Printers.Spite.WrittenOperationPrinter` writes the text (`text`,
`left_text`, `right_text`) only when one of those asks. An operation the compiler made itself (`total + measure(item)`,
a banded loop's count) has no expression and keeps its text in `whole`, `left` and `right`. Writing the text of every
link of a chain while building would cost text as long as the chain for each link (#649). The tree an operation
points to is the one it was built from; a fix that rewrites the tree restarts the compile, so the text never shows a
later tree.

## The systems

The compiler knows its systems in one place, `generators/systems.spite`: an enum with a value for each, and beside it what every other place asks. `target_of`
answers the target, or nothing when the compiler writes no program for that system. `executable_ending_of` says how a program's file name ends, and `namespace_of`
what its C libraries are called in Spite. `calls_that_come_back` and `calls_that_end` gather what each target says of its system's functions: which answer at once, and which
end the program. The proofs about endless loops and calls read both from `SystemCalls`, which gathers them once. The library's folder of a system is named like the system. The target and the namespace are a `switch` over the enum, so a
system without them refuses the build of the compiler. A name that is no system, or a system without a target, is an error for whoever asks for it, and never
another system (mortaro/spite#1678). The test `the_compiler_asks_for_the_system_in_one_place` finds a file of the compiler or the workbench that names a system anywhere else.

A new system brings this, and nothing else:

1. Its value in that enum, the cases the compiler then asks for, and what ends a program's file name there, if anything does.
2. A folder in `generators/` with what differs there ([what a target's folder holds](#what-a-targets-folder-holds)): the `X64.Target`, its `SystemEmitting`, the
   writer of its executables, and which of its calls come back at once or end the program. If it passes values to C in a way of its own, a table in
   `generators/x64/conventions/` too.
3. A folder in `standard_library/` that loads `common` and has a body for [each function shared code asks for](systems.md#the-list).
4. A folder in `compiler/systems/`, once the compiler itself has to run there, and the branch of `Compiler()` that loads it. Where the compiler runs is
   `build.target_operating_system`: `git grep "build.target_operating_system" -- compiler` lists the other places that ask.

## The targets

A target is a folder of `generators/` (`windows_x64`, `linux_x64`), chosen once by which one `compiler/compiler.spite`
asks `Generators.GeneratorOfTheBuild` for (`target()`, from `--target-operating-system`). There is one generator, `x64/generator.spite`'s
`X64.Generator` (the outputs stage takes it as an `Outputs.Generator`); that class hands it the target, an `X64.Target`
(`windows_x64/windows_x64.spite`, `linux_x64/linux_x64.spite`) that names the system's convention, what it refuses,
its `SystemEmitting` and its executable writer. No other code asks which system it builds for (D1709). Every piece of logic is written once, in the low IR or in
`generators/x64`, and a target's folder holds only what truly differs per system (D5058): its calling convention
(a class), its system calls, its executable format and how it is loaded, and its unwinding and crash handling.
`generators/x64` holds the instruction encoding (`Encoder`, `Fixup`, the divisions by a constant `Magic` and
`UnsignedMagic`), the vector kernels, the register allocation, and the whole emitter: `Emitter`, its state, every
instruction, the crash rescues, the first-call stub, the function spans, the unwind tables and the allocator of small
blocks, which reaches the system's memory through the same imports on both systems. What differs per system reaches
the shared emitter through one contract, `X64.SystemEmitting` (`x64/x64.spite`), which each target fills
(`windows_x64/windows_emitting.spite`, `linux_x64/linux_emitting.spite`) and hands the emitter once
(`Emitter.take_the_system`): the start routine and the system routines a Linux build writes, the step a function
called from C takes first, the entry, a thread primitive's and a C runtime routine's system name, a system library's
import, what runs right before a foreign call (its arguments follow the convention,
[below](#a-foreign-call-follows-the-convention)), and the bytes a crash rescue runs
first (Linux unblocks the fault signals), and for a reload library which library a system function it adds comes
from, where the running program keeps that function's address (`running_import`, `keep_an_import`: on Linux imports
and library functions share one table), and the unwinding of its code (`write_the_unwinding`,
[below](#the-unwind-data-of-swapped-code)). The system also decides how a foreign function is found (`find_a_foreign_function`): it picks one of the ways
`instructions/foreign_address.spite` offers, or writes an import of its own. No function of the contract answers a Boolean: a flag
that is true on one system and false on the other is an `if` for a system under another name (mortaro/spite#1682, and the test
`shared_code_asks_no_flag_of_a_system`). The emitter holds
the system, never its state, so nothing closes a reference cycle. The program's data is laid out once too (`x64/data_layout.spite`, `DataLayout`):
its labels (a text the crash reports share written once), the foreign slots and their names, the read-only labels
from a page on, the pointers and slots filled, and the code's references to them patched. An executable format
writes only what is its own around it, through the same `DataLayout`'s bytes (`word`, `dword`, `qword`, `write_padded`): its headers, its import tables (Windows' import descriptors, Linux's table of
routine addresses) and Windows' unwind tables. A hot-reload build's manifest and reload library are shared too
(`x64/reload_host_writing.spite`, `x64/reload_library.spite`): they read the writer through `X64.ExecutableLayout`,
its `DataLayout` and `add_the_imports`, which lists its import cells in the manifest. What a target still owns
stays in its folder: its executable format, its fault handling, and the names of its system's functions and
libraries (`windows_x64/system_names.spite`: the kernel's and the C runtime's, D4810;
`linux_x64/system_routines.spite`).

The emitter (`x64/emitter.spite`) holds the exhaustive `switch` over the low instructions and the walk over
functions and blocks. Its fields live in one object, `x64/emitter_state.spite`'s `EmitterState`, which every helper class takes (never the
`Emitter`, which would be a reference cycle): `x64/instructions/<instruction>.spite` writes one kind of instruction
(`instructions/decimal/` the decimal ones), and `x64`'s `fixups`, `frames`, `edge_moves`, `block_analysis`, `places`,
`runtime_routines`, `decimals`, `cold_stops` and `division` hold what several of them share. A constant two classes
use lives in `opcodes.spite`. A jump is written in the emitter, since a rotated loop emits the test of its head again.
Before the first function, `low_intermediary_representation/asking_counts.spite` finds the functions that both code run at
once and code run alone call. Their counts
[ask before they lock](optimizations.md#a-function-both-kinds-of-code-call-asks-before-it-locks). Which functions those are is
decided once for every target, as every decision about parallelism is (D4431):
a target's folder holds only the primitives of threads (starting one, its block, its waits and wakes).

The allocator never names a register a convention decides. It asks the target's `X64.CallingConvention`, a class
the target names (`x64/conventions/microsoft_x64.spite` for Windows, `x64/conventions/system_v.spite` for Linux). Its
lists and numbers are the registers that carry the first arguments, the registers a call keeps (in the order values take
them), the scratch registers a value may hold where nothing it lives through calls, the first decimal register a call
keeps (16 when none is kept) and the room a caller leaves above its arguments (the shadow space). Everything a
convention decides is a function of its class.

#### A foreign call follows the convention

A convention describes a call, not a system, so both classes live in `x64/conventions/` and a target only names the
one it uses. `places_of` answers where each argument goes, an `X64.ArgumentPlaces` with a register, a decimal register or a
place on the stack for each. `x64/frames.spite` only moves the values there, for a call to C (`pass_foreign_arguments`),
for a call between Spite functions (`pass_arguments`) and for what a function that C calls is given (`take_the_parameters`):

- **Microsoft x64:** every argument takes its position's whole-number register or the stack above the shadow space. A
  decimal among the first four also goes into its position's `xmm` register, copied from the whole-number register, as
  Windows wants for a variadic function.
- **System V:** the whole numbers take the next whole-number register, the decimals the next of eight `xmm` registers, and
  the rest go on the stack in order.

`places_of_an_answer` answers the same for what comes back, a word or two: with Microsoft x64 in `rax`, or `xmm0` for a decimal, and the second in `rdx`; with System V the
whole words in `rax` and `rdx` and the decimals in `xmm0` and `xmm1`, each kind counted apart. `frames.spite` brings them to `rax` and `rdx`, where the rest of the emitter
reads them (`take_an_answer`), and puts a decimal that a function gives back to C where the convention wants it (`give_a_decimal_answer`).

`make_a_foreign_call_ready` writes what the convention needs right before a call: with System V `al` holds the count of
decimal registers, for a variadic function, and Microsoft x64 needs nothing.

A struct passed by value (`DynamicLibrary.CValue<Point>`) is laid out in a room first (`ForeignStructs.laid_out`), and the
convention says how it goes on: `words_of_an_argument` and `words_of_an_answer` answer the words it is split into, or null
when the address of the room goes instead. The lowering asks them of one of its settings (`struct_passing`), which is
the target's convention, so no stage asks which system it builds for:

- **Microsoft x64:** a struct of 1, 2, 4 or 8 bytes is one whole-number argument, any other is the address of the room.
  An answer comes back the same way: in `rax`, or through a room whose address goes first.
- **System V:** the struct goes as its words of eight bytes, each an argument of its own. A word that holds only decimals
  is a decimal (`decimal_sizes`), any other a whole number. `CallAt.struct_words` says how many words belong together, and
  `SystemV.places_of` keeps them together: all in registers, or all on the stack when there are more than two or when a
  register for one of them is missing. What follows may still take the registers left. An answer of up to two words comes back
  in registers, and `CallAt.answer_decimal_size` and `second_answer_decimal_size` say which of them are decimals. A larger
  one goes through a room whose address is the first whole-number argument.

In a function that waits the room comes from the heap and is freed after the call, since its frame's stack doesn't outlive a wait.
A function C calls takes and answers numbers only: a struct by value is refused there (`Foreign.Validator.check_a_callback`).

`x64/allocation/allocation.spite` is the allocator's entry: its lists live in one object, `AllocationState` (`allocation_state.spite`), and
`allocate` calls the phases by name, each a class of its own that reads and fills those lists through the state it is given:
`lay_out_the_blocks` and `find_the_flow` (`block_flow.spite`: block layout, positions, edges, reachability, loop depths),
`read_the_operands` (`operand_readings.spite`: counts, constants, decimals), `fold_the_addresses` (`address_folds.spite`: fused
compares, folded addresses, rematerialised loads), `find_the_lives` (`lives.spite`: liveness, weights, live sets),
`build_the_intervals` (`intervals.spite`: segments and joined copies) and `place_the_values` (`placement.spite`, which asks
`occupancy.spite` what a physical register may hold where and `splits.spite` for the split and spill choice). `answers.spite` holds
what the emitter asks once the registers are placed (`home_of`, `moves_on_the_edge`, ...) and the small readers of the tables the phases share.
A phase has no state of its own until its constructor is given one, so making a phase builds no lists and the allocations of
two functions share nothing: registers are given out on every thread. Each phase reads what the ones before it filled. The layout runs first because the emitter reads it for a function
the rest skips, and liveness runs after the flow because it walks the blocks in layout order.

### What the compiler asks of its own system

What the compiler itself asks of the system it runs on, and can't ask through the standard library, is in `compiler/systems/windows`
and `compiler/systems/linux`, one class of the same name and functions in each (`SystemLinks`, `SystemPlaces`, and `CompileMemory`, the memory a compile may take). `Compiler()` loads the
folder of the target, so a build never holds a call of the other system. They are beside the compiler's own folder, since
`--validate-unreached` reads every file inside it, and `Linux.Kernel` is only there in a build for Linux.

`SystemPlaces` answers what differs about paths, and the type `Compiler.PlaceQuestions` lists its questions. A system that leaves one
without an answer refuses the build:

| Question | Windows | Linux |
|---|---|---|
| `as_compared(place)` | without capitals, which name the same file | as it is |
| `with_slashes(written)` | each `\` is a `/` | as it is, since a name may hold a `\` |
| `absolute(folder, written)` | knows drives; `null` for `C:name`, which depends on the drive's own folder | |
| `as_opened(written, without_steps_back)` | takes out each `..` before it follows a link | follows the links first |
| `leads_to_another_computer(place)` | what begins with two slashes | never |
| `keep_private(path)` | nothing to do: the user's folder is private | only the owner reads the file |

Nothing else in the compiler's shared code asks which system it is, apart from the `load` of that folder. A system without a folder there refuses the build. Which target a program is built for is answered by
[the one list of systems](#the-systems). The test `the_compiler_asks_for_the_system_in_one_place` holds that (D5659).

### Checking the split gains

A value without a register may take one inside a loop only, and what that saves is asked for every loop depth it is used at. `depth_gains.spite` answers all depths
with [one walk over the value's blocks](optimizations.md#a-value-spilled-outside-a-loop-lives-in-a-register-inside-it). The `split_gains`
[check](settings_and_plan.md#checks-for-whoever-works-on-the-compiler) also walks the blocks again for each depth, the plain way, and compares the two. It ends with
`split gains: 5120 values, 5120 walks, 8210 depths, 0 differ`. As many walks as values means that no value was walked again for a further
depth. When 0 differ, the registers are given out as the plain way gives them, so the machine code is the same.
The test `one_walk_finds_what_a_split_saves_at_every_depth` runs it.

### Counting the walks

How long a build takes says little in a test, since another computer or another program beside it changes it. So the `walks`
[check](settings_and_plan.md#checks-for-whoever-works-on-the-compiler) counts how often a study asked its question, and a test compares the numbers:

```text
holders: 84 values followed, 0 of them again, 16 parameters followed, 0 of them again
```

A question walked again means that the time grows faster than the program
([a question that runs in circles](optimizations.md#a-question-that-runs-in-circles-is-walked-once)).

### Counting what each pass adds

A large program takes the compiler's memory where it has grown, and that is seldom where it shows. With `SPITE_COMPILER_CHECKS=program_growth` a build prints
a line after every pass that changed the number of functions or their size:

```text
program growth: 5120 functions, 36937 instructions, 512 in Shop.restock, after Compiler.LowOptimizationPasses.Inlining
```

The high passes count statements and the low ones instructions, without the checks beside them
([why](#a-checked-operation-is-two-instructions)). The function with the most of them is named, since giving out registers takes memory by the largest functions
and not by the whole program. `diagnostics/program_growth.spite` counts. The test `a_program_grows_in_a_line_with_its_functions` holds a limit with it.

### Counting the searches

The `searches` check counts two searches that once walked a whole list for every question (mortaro/spite#2017):

```text
listed functions: 12 made for 340 asked
placed lookups: 96 steps for 64 reached
```

The first line counts how often [a class's functions were listed](optimizations.md#a-class-lists-its-functions-in-one-order)
and how often they were asked for. The second counts the steps of the search for the functions a making reaches while a
[placement is proven](../../documentation/markup.md#placement-is-proven-while-compiling): each function or target it looks
at is one step, and what it reached is looked up, not walked to. So the steps grow with the calls, not with their square.

**Checked by:** tests/compiling/a_class_lists_its_functions_once, tests/compiling/what_a_making_reaches_is_looked_up.

### Counting the readings of the waits question

The study of what a frame loop may start asks for each function it reaches whether it waits (`Frame.Mentions.waits_by_key`).
`Facts` answers from what it has read, and reads a body again only inside a cycle of calls
([whether a function waits](proofs.md#whether-a-function-waits)), so one study reads each body a few times, however many questions it is asked.
The `waits_readings` [check](settings_and_plan.md#checks-for-whoever-works-on-the-compiler) counts the readings of every study
`Frame.Starts` makes and ends with `waits readings: 1338 for 405 bodies in 1 studies`. The test `the_waits_question_reads_each_body_a_few_times`
builds a chain of 10 calls and one of 40 that end in a sleep, each called from a frame loop: both read each body at most four times, and
each further call adds at most four readings (it adds three). Had every question walked the call graph from scratch, the readings would
grow with the square of the calls (mortaro/spite#963): 371,403 and 1,695,513 readings for the two chains. On the compiler's own source
one study reads 641,525 times for 49,316 bodies, thirteen readings each, nearly all of them the rounds inside its cycles of calls.

### A file beside the executable

A build names its files after its executable: `program.functions`, `program.reload_facts`. What ends an executable's name on
a system (`.exe` on Windows, nothing on Linux) is said by its target (`X64.Target.executable_ending`), and
`command_line/executable_name.spite` gives the name of a file beside an executable (#841).

### A Windows program takes the system's libraries from the system's folder

Windows looks for a library in the program's own folder first. It protects a few, such as `kernel32.dll`, but not `bcrypt.dll`, so a file of that name beside
a program would run inside it. Three things prevent that, in every build:

- **What the executable imports.** Its load configuration sets `DependentLoadFlags` to `0x800`: only the system's folder is searched. Windows reads the flag
  since version 10 (1607), and only from a load configuration of at least 148 bytes; ours has 320.
- **What redirects a name.** A folder `shop.exe.local` or a file `shop.exe.manifest` beside the program is stronger than that flag. Windows ignores both when the
  executable holds a manifest of its own, so each one holds an empty one. `TrustedLoading` writes it and the load configuration.
- **What is opened by name.** `load_file` asks `_is_a_system_library`, in the library's `windows` folder. A name in that list becomes a call of `LoadLibraryExA` with the
  same flag. Every other name, and every path, goes to `LoadLibraryA`, which finds the library that a program brings beside it. A reload finds the system functions
  that new code needs in the same way.

A library of the system that programs often bring themselves, such as `d3dcompiler_47.dll` or `vulkan-1.dll`, is not in the list, since nothing tells a brought one from a
planted one. `d3d9.dll`, `d3d11.dll`, `dxgi.dll`, `dinput8.dll` and `opengl32.dll` are in it, although some game tools put their own beside a game: a program that wants
such a copy names its path. The list holds only names that every Windows 10 and 11 has. It is written down, not read from the system's folder: that one also holds
what installers put there, such as the C++ runtime, so the same program would load another file on another machine. When the standard library opens another one, its name goes into the list, and the test `a_planted_system_library_is_never_loaded` fails until
it does.

### What a target's folder holds

Each file a target keeps, and the system detail that keeps it there (D5058, mortaro/spite#969):

| File | System detail |
|---|---|
| `windows_x64/windows_x64.spite`, `linux_x64/linux_x64.spite` | the system as an `X64.Target`: the convention it uses (Microsoft x64 or System V, both in `x64/conventions/`), what it refuses before writing (Linux: `refusals.spite`), its `SystemEmitting` and its executable writer. `x64/generator.spite` is the one generator: `Generators.GeneratorOfTheBuild` gives it the target, and it makes the emitter, hands it the system, writes the executable and, for a build that swaps code, the reload host or the reload library |
| `windows_x64/windows_emitting.spite` | Windows' `SystemEmitting`: the entry, kernel32's and the C runtime's names, and an import of a system library by name |
| `linux_x64/linux_emitting.spite` | Linux's `SystemEmitting`: `_start` and the system routines, the C library's thread adoption before a foreign call and for a function called from C, and the fault signals a crash rescue unblocks |
| `windows_x64/system_names.spite` | the names of kernel32's and the C runtime's functions and libraries (D4810) |
| `linux_x64/system_routines.spite` | the routines a Windows build imports from kernel32, written with Linux system calls (`clone` threads, futex locks and waits, `mmap`, signals and their stacks) |
| `linux_x64/refusals.spite` | what a Linux system does not have: a foreign function of a Windows library, a system routine Linux does not carry, code swapped in a running program |
| `windows_x64/portable_executable.spite` | the PE headers and sections, the import descriptors and their hint tables, the unwind tables' directory |
| `windows_x64/unwind_information.spite` | the unwind entries and information Windows' unwinder reads (`RUNTIME_FUNCTION`, `UNWIND_INFO`) |
| `windows_x64/thread_slots.spite` | the routines that [read and write a thread's slot where Windows keeps it](optimizations.md#a-threads-slot-is-read-where-the-system-keeps-it), in the thread's block through `gs`, with `TlsSetValue` for the slots past the first 64 |
| `windows_x64/swapped_unwinding.spite` | [the unwind record a reload library hands Windows' unwinder](#the-unwind-data-of-swapped-code) for the functions it copies; a Linux system walks frames by their frame pointers and needs none |
| `windows_x64/trusted_loading.spite` | [the load configuration and the manifest](#a-windows-program-takes-the-systems-libraries-from-the-systems-folder) that keep Windows from loading a planted library |
| `linux_x64/executable_and_linkable_format.spite` | the ELF headers, segments and sections, and the table of routine addresses |

Everything else, the low IR's translation to x64, the generator, the emitter, the instructions, the frames, the crash
rescues, the first-call stub, the data layout and the executable's bytes, the spans and prologues the unwind data
describes, the hot-reload manifest and reload library, lives in `generators/x64` and is written once.

The test `code_is_written_once_for_every_system` keeps it that way. It fails when a file of `windows_x64` and one of
`linux_x64` are the same or nearly so, or when the two folders write more lines the same (in runs of four or more) than the
number it keeps, and it names every shared run by file and line. It checks the standard library's `windows/` and `linux/` the
same way. When a change makes a number lower, the test says to lower the one it keeps, so it only goes down. The commit hook
(`compiler/scripts/hooks/pre-commit`) runs it before a commit that changes one of these folders.

### What each system primitive answers

Everything a system does differently, named after what it does and not after any system. A primitive takes its arguments in their natural order (`rcx`, `rdx`, `r8`, `r9` on x64) and answers one number in `rax`. Each target answers every primitive here: Windows by its imports (`generators/windows_x64`), Linux by its routines (`generators/linux_x64/system_routines.spite`); `looked_at_briefly`, `counted_ticks`, `stack_noted`, `kept_memory_given_back`, `free_pages_left_alone`, `highest_bit` and `bytes_cleared` are the shared generator's, the same for both. What a primitive answers when it fails is written below and is the same on every system.

What each takes and answers:

- `heap_block(size)`: a block of at least size bytes; 0 when there is no memory left.
- `zeroed_heap_block(size)`: the same, with every byte zero; 0 when there is no memory left.
- `heap_block_grown(block, size)`: the block, moved or not, holding size bytes and what it held; 0 when there is no memory left, and the block is then kept as it was.
- `zeroed_heap_block_grown(block, size)`: the same, with the new bytes zero; 0 and the block kept when there is no memory left.
- `heap_block_given_back(block)`: the block goes back to the heap; never fails.
- `memory_mapped(size)`: size bytes of memory fresh from the system, zero, readable and writable, starting on a page; 0 when the system has none left. Only [the compiler's own heap](#the-compilers-own-heap) asks, as for the next two.
- `memory_unmapped(at, size)`: exactly what one memory_mapped gave goes back to the system; never fails.
- `pages_usable_again(at, size)`: pages pages_emptied emptied are zero, readable and writable again; 0 when the system has no memory for them.
- `highest_bit(value)`: the place of the highest bit that is 1, from 0. The value is not 0.
- `bytes_cleared(at, size)`: the size bytes at `at` become zero.
- `pages(size)`: size bytes of fresh zeroed pages, readable and writable, 65,536 of them starting on a 64 KiB boundary; 0 when the system has no room for them.
- `pages_emptied(at, size)`: the pages' memory goes back to the system while their addresses stay reserved; the program does not touch them again before it gives them back. Answers 1, or 0 when the system refused and the pages hold what they held.
- `pages_given_back(at, size)`: the pages pages(size) made go back to the system; never fails.
- `standard_stream(number)`: the system's handle of the program's output (1) or its errors (2).
- `written(stream, bytes, length)`: writes the length bytes at bytes to the stream; answers 1, or 0 when the stream takes no more (a closed pipe, a full disk). A failed write never stops the program.
- `thread_slot()`: a slot number for a value each thread holds apart, every thread's starting at 0; no_thread_slot_left when the system has none left.
- `thread_slot_read(slot)`: the calling thread's value in the slot. Never fails, and leaves the system's last error as it is.
- `thread_slot_written(slot, value)`: the calling thread's value in the slot becomes value. Never fails, and leaves the system's last error as it is.
- `thread_slot_given_back(slot)`: the slot goes back to the system. Never fails.
- `command_line()`: the program's command line as one UTF-16 text ending in a 0, the way it was started.
- `program_ended(code)`: ends the program with the code; never answers.
- `library_opened(name)`: a handle of the library whose file name is the text ending in a 0 at name; 0 when it cannot be opened.
- `library_function(library, name)`: the address of the function named by the text ending in a 0 at name in the library; 0 when the library has none.
- `library_closed(library)`: closes a library library_opened opened; 0 when the system could not close it.
- `last_fault_handler(function)`: the function a fault no other handler took is handed to.
- `rest(milliseconds)`: the calling thread waits, never less than milliseconds and as little more as the system's high-resolution clock allows; answers 1, or 0 when the system could not wait.
- `prompt_event()`: the program's one prompt event, nobody prompting yet; 0 when the system has none.
- `prompt_woken(event)`: prompts the event: the one rested_or_prompted on it waking now, or the next one to call it if none waits, since a prompt sent before the wait is never lost. Never fails.
- `rested_or_prompted(event, milliseconds)`: waits like rest until the time has passed or the event is prompted; answers 1 for a prompt, taking it, and 0 otherwise, which may come early, so the caller checks its own clock; any other answer means the system could not wait.
- `thread_started(entry, value)`: a thread running entry(value); 0 when the system could not start one.
- `thread_joined(thread)`: waits until the thread a StartThread made has ended. Never fails.
- `own_image()`: where the program's own image starts in memory. Never fails.
- `image_holding(address, at)`: writes at `at` where the image (the program or a library) holding the address starts; answers 1, or 0 when no image holds it.
- `image_path(image, path, size)`: writes the file path of the image at path, at most size bytes ending in a 0; answers its length, 0 when the system tells none.
- `file_mapped(path, size_at)`: the file whose path is the text ending in a 0 at path, mapped to be read, with its size written at size_at; 0 when it cannot be opened or mapped.
- `context_captured(room)`: the calling thread's registers written into room, a context as `unwind_entry` and `caller_unwound` read it (the instruction at 248, the stack at 152, the frame at 160). Answers 0.
- `unwind_entry(instruction, base_at)`: the unwind entry of the function holding the instruction, with where its image starts written at base_at; 0 when no function the program's unwind tables describe holds it.
- `caller_unwound(context, entry, base)`: the context, stopped in the function the entry describes in the image starting at base, moves out to the function that called it. Never fails.
- `first_fault_handler(function)`: every fault of every thread goes to the function first, before any handler a library set. Answers what the system answers, never read.
- `report_stack_kept(size)`: the calling thread keeps size bytes of its stack for a report written after the stack ran out; answers 1, or 0 when the system could not keep them.
- `unwind_finder(start, length, finder)`: the function finder answers the unwind entry of any code placed between start and start + length, code a reload swapped in; answers 1, or 0 when the system took no finder.
- `lock(lock)`, `unlock(lock)`, `wait_on_condition(condition, lock)`, `wake_one_on_condition(condition)`, `wake_all_on_condition(condition)`, `let_the_thread_go(thread)`, `clock_ticks(at)`, `clock_frequency(at)`, `processor_count()`, `pause(milliseconds)`, `looked_at_briefly(at, ticks)`, `counted_ticks()`, `stack_noted(at)`, `kept_memory_given_back()`, `free_blocks_grouped(size, count)`, `own_free_blocks()`: the thread primitives, as [the list](optimizations.md#the-system-primitives-are-instructions-of-their-own) gives them.

### A call shape and a value allocation are chosen by the build

Two things a build that swaps code writes differently are implementations of one contract each, declared in
`generators/x64/x64.spite`, and `Generators.GeneratorOfTheBuild` hands the target the one it chose (`call_shape()` and
`value_allocation()`, D4531, mortaro/spite#863); no emitter, executable writer or allocator asks the mode:

- **`CallShape`**: how a function starts and how a call of a shared routine is noted. `x64/direct/` starts a function
  aligned to 16 bytes, notes nothing and keeps the constants and both tables read only. `x64/patched/` starts
  each function on 32 bytes with eight bytes of room before it, and has the encoder write the frame's `push rbp` in two bytes, so that a
  change can [write a jump over the start](hot_reload.md#a-function-gets-its-jump-when-it-changes); it notes each call of a routine so a reload can find it, and keeps
  writable [what a reload may write](hot_reload.md#what-a-reload-never-writes-is-read-only). A target writes a reload host when the shape
  writes jumps into functions.
- **`ValueAllocation`**: `x64/allocation/registers.spite` allocates registers (`Allocation.allocate`);
  `x64/allocation/own_slots.spite` gives each value its own frame slot and stops there
  (`Allocation.give_each_value_its_slot`, [hot_reload.md](hot_reload.md#a-development-build-keeps-each-value-in-its-own-frame-slot)),
  as `allocate` does for a resumable function.

A build that swaps code gets `Patched` and `OwnSlots`, a held development build `Direct` and `OwnSlots` (it is
the same plain translation, mortaro/spite#946), and every other build `Direct` and `Registers`, which write the bytes
a release build wrote before.

### A thread reserves the stack its frames need

A `ValueAllocation` also says how much stack a thread reserves (`reserved_stack`, D4530, mortaro/spite#1179): 64 MiB
where values live in registers, and 1 GiB where each has its own slot, whose frames were measured up to a hundred
times as big (17 KB for a function of 300 values, which reached 3,800 calls deep in 64 MiB). Reserved stack is address
space: a page takes memory once the thread touches it.

A Windows executable names the number in its header (`SizeOfStackReserve`), which the first thread and every thread
started with no size of its own get, a foreign library's too. A Linux build maps it for each thread it starts
([below](#the-linux-target)). The first thread's stack is the kernel's, which keeps only 128 MiB free under it, so a
build that reserves more maps the first thread a region like the others' and moves to it before the entry runs; where
the system refuses the region the thread stays on the kernel's stack. A thread the C library makes gets the same size through the
[stack limit](#the-linux-target).

### The allocator keeps its blocks plainly or walkably

The small-block allocator each target writes (`small_blocks.spite`) keeps its chunks and large blocks through a
`Generators.X64.BlockKeeping` (`generators/x64/x64.spite`) is picked from the lowered program
(`GeneratorOfTheBuild.block_keeping(low)`, D4531, mortaro/spite#864). `x64/plain_blocks.spite` lays out the allocator's state
itself and lists nothing. `x64/walked_blocks.spite`, for a lowering that laid out blocks to walk, takes the state the
lowering made, keeps each block's class tag, and links every chunk and large block into lists a reload walks to find
the running program's objects ([optimizations.md](optimizations.md#a-hot-reload-build-finds-its-objects-in-the-allocators-chunks)).
A plain keeping also says whether each allocation is counted (`counts_each_allocation`, for a lowering that counts the memory: the tracked routines, no inlined blocks, the class id in the header). Both write their code through `x64/routine_code.spite`. The allocator itself never asks which it was given.

### Markup is given its live hooks by the build

The markup desugarer writes plain code, and what a build that reloads adds to it hangs on one setting it is handed, `adds_live_hooks`, never the
mode (D4531, mortaro/spite#864): tags are named by their place so a reload finds them again, every brace is kept as a piece a reload runs
again, every setter is kept, the writes are dispatched through `_live_written`, an assembling constructor runs again when the tags change,
and the class gets the `_live_reload` pings and their listeners ([hot_reload.md](hot_reload.md#a-reload-that-changes-the-tags)). A
`--hot-reload` or `--repl` build turns it on; every other build does not, and writes the code a release build wrote before. The desugared
entry of the cache is kept under it.

### The build chooses which files are read

Which of the program's files the symbols stage reads is a `Symbols.ProgramReading` that `Environment` decides
(`SymbolTable.program_reading()`, D4531, mortaro/spite#864). `symbols/reached_files.spite` reads a file only once something names it or it reopens a class from outside; the
rest is only noted for its mentions. `symbols/every_file.spite`, for `--validate-unreached` and for a session without hot reload
(`--repl --hot-reload=false`, whose lines are compiled against the files as the program loaded them), reads every file
of the program; a hot-reload build, a session included, reads as a release build does (D4855, #926).

### The build chooses what is written

Once the generator has run, `outputs/outputs.spite` hands the program to an `Outputs.ProgramWriting` it chose
(`Outputs.program_writing()`, D4531, mortaro/spite#864). `outputs/executable_writing.spite` writes the crash map,
the executable and its class names and runs the program when asked. `outputs/hosted_executable_writing.spite`, for a
build that swaps code on Windows, also writes the reload host and keeps the build for the compile server
([hot_reload.md](hot_reload.md#the-manifest)). `outputs/reload_writing.spite`, for a reload, writes the reload
library and tells what it changed ([hot_reload.md](hot_reload.md#the-parts)). Whether the sources are kept after
lowering is the writing's answer too (`reads_the_sources`): the two that write a host or a reload read them.

### A session is wired in by the build

A build that swaps code adds the reloader (`Spite.ReloadPoint`) to the program once the builder is quiet, through the
`Development.Reloading` that `Development` picks (`reloading()`: `development/added_reloader.spite`, or
`development/no_reloader.spite`, which adds nothing; `development/running_classes.spite` gives each `type` the classes
back that the [running program gave it](hot_reload.md#a-type-keeps-every-class-the-running-program-gave-it)); the builder does not ask whether the build swaps. Whether the
program also takes lines at a console or a port is a `Development.SessionWiring` (`development/development.spite`)
the builder is handed (`Development.session()`, D4531, mortaro/spite#864). `development/session.spite` writes the
typed session and its typed lines, holds the program in `start`, starts the loop on the console or on a port (the one
asked, or one it chooses and leaves in `<program>.repl_port`), and makes `serve` the program's prompt;
`development/no_session.spite` writes a `start` with no program and nothing else. The builder and the reload point's
source writer (`building/reload/source.spite`) never ask whether there is a session.

### A class layout is packed or movable

Where a class's attributes sit is decided by `high_intermediary_representation/layout/layout.spite` (`Layout`, made
by the `layouts_by_use` pass) through a `Layout.ClassPlacing` the pass picks (`class_layout()`, D4531,
mortaro/spite#863). `layout/packed.spite` lays out every class in place and seeds no class id. `layout/movable.spite`,
for a build that swaps code, seeds the class ids from the running program and lays out each of the program's own
classes to move ([hot_reload.md](hot_reload.md#a-reload-moves-objects-to-new-attributes)): an attribute keeps the
place the running program gave it, a new one takes a hole or the end, and the size leaves room to grow. The running
layouts it reads are those of the running program's host (`ProgramModel.running`, an empty host when nothing runs
yet, [hot_reload.md](hot_reload.md#a-reload-reaches-only-what-the-running-program-has)). No other line of
the layout asks the mode.

### A foreign function that is missing

A function is looked up at its first call, and a program whose library lacks it stops there, naming the function, the library's file and the line
of the call. A file written in place in `load_file` is part of the text in the executable. A file held in a variable is known only while the
program runs, so the `ForeignAddress` instruction also holds the `DynamicLibrary` object (`holder`), and the stop writes its `file_name`
(mortaro/spite#1661). Nothing is read before the lookup fails.

### The Linux target

`linux_x64` holds what Linux does differently (D5058). `executable_and_linkable_format.spite`
writes a static ELF64 executable at a fixed address (headers and code read and run, data read and write, data nothing
writes read only, a stack that never runs, and section headers for the tools). Its functions take System V arguments
(`x64/conventions/system_v.spite`, which `x64/frames.spite` asks: the whole numbers and decimals counted apart, the stacked ones
above the return address; a resumable function's frame comes in `rdi`, the first argument register), and a foreign
function's arguments go the same way, with `al` the count of decimal registers
([A foreign call follows the convention](#a-foreign-call-follows-the-convention)). What the lowering and the shared machine code ask of the system is a system primitive (`heap_block`, `written`,
`pause` ..., [the list](optimizations.md#the-system-primitives-are-instructions-of-their-own)); none names a Windows function, and the stack guard by what it is (`stack rearm_the_guard`; the maths are Spite code, D4813;
no shared code names a system library or a C function, D4802): in a Linux build each is a routine of the target (`system_routines.spite`),
written with system calls, called the way the runtime routines call them (`rcx`, `rdx`, `r8`, `r9`) and keeping
every register but `rax`, reached through the same table of addresses a Windows build reads its imports from, so the
emitter's shared files and the small block allocator serve both systems, `gs` and all: a thread's block is in `gs`
on Linux too, and `fs` is left to the C library (D4849). The start routine
(`_start`, the entry) keeps the kernel's stack for the command line, gives the first thread its block (`gs`, set with
`arch_prctl(ARCH_SET_GS)`: its identity at `0x48`, the thread slots from `0x1480`, where Windows keeps them) and
leaves with what the entry answers.
Before that it raises its own stack limit (`RLIMIT_STACK`, read with `getrlimit` and written with `setrlimit`) to the
64 MiB a release build [reserves for every thread](#a-thread-reserves-the-stack-its-frames-need), never above the
hard limit and never lowering a higher one: the first thread's stack grows to the limit as it is used, so a deep
expression needs the same room on both systems, not the 8 MiB a shell usually gives (#918). A development build raises it to its
1 GiB. The C library reads the limit when it is opened and gives every thread it makes that much stack, so a function called back on
such a thread gets as deep as on one of Spite's own (mortaro/spite#1656). Programs that this one starts inherit the limit.
A static build carries, on the library loaded as `"kernel"` (handle 1), `write`, `isatty`, `strlen`, `exit` and
`_exit`, `sigaction` (which takes the kernel's `struct sigaction` of handler, flags, restorer and mask, adds `SA_RESTORER` and a
restorer of its own that calls `rt_sigreturn`, so a program can hear a signal without a C library), `c_thread_makers` (below),
and every C library function the standard library's `linux` folder names that is one system call
(`system_call_numbers`: `read`, `open`, `statx`, `getdents64`, `socket`, `poll`, `fork`, `execve`, `inotify_add_watch`,
`getrandom` ...): `rcx` moved to `r10`, the call's number in `eax`, `syscall`, so it answers what the kernel answers,
a negative error number where the C library answers -1, and the library tests for below zero, which both mean.
`prlimit64` is carried too, though no file of the library names it: a program that reopens `Linux.Kernel` holds its own memory with it, as
`the_kernel_holds_a_limit_of_memory` does. The compiler will use it so once the compiler that builds it knows the call (mortaro/spite#1521).
Any other library is a shared object the `linux` folder's `DynamicLibrary._open_library` loads in Spite (its segments
mapped, its relocations applied); its handle is the address of the table it leaves, a count at 0, the image's
address and size at 8 and 16, the table's size at 24, then a name address and a symbol address per entry from 32.
`library_function`'s routine searches the carried functions for handle 1 and that table for any other handle, so a
foreign call's first run finds a shared object's function as it finds a system call.
The system linker keeps one table per file, known by its device and file number (`statx`, so a link or another path finds it). Its users are bytes
waiting in a pipe of the file's own, since a `dispose_foreign_resources()` may call C and may not change the linker: it reads one byte, and the next opening forgets every
table whose pipe is empty, unmapping an image the loader mapped itself. A library the system's linker opened is closed by that `dispose_foreign_resources()`, one `dlopen`
for each user. A dependency the loader opened for another library stays open.

A library that needs `libc.so.6` is opened through the system's dynamic linker (`DynamicLibrary.SystemLinker`), and
the C library keeps each thread's state in `fs`. A thread's block keeps that state's address at `0x1F10`, zero until the
thread has one, and every foreign call (`CallAt` with `waits_outside`) tests it right before the call: when it is zero
and the library has handed over its maker (`c_thread_maker`, a cell `c_thread_makers` fills with the maker and the
releaser the library writes once the C library is open), it calls `adopt_for_the_c_library`, which keeps every
register, takes the thread's `fs` when it has one (the thread that started the dynamic linker) and otherwise calls the
maker, which makes the thread its own state with the dynamic linker's `_dl_allocate_tls` and puts it in `fs`. So the
calls run at once, with no lock and nothing switched per call, and a program that never opens the C library pays one
test of a zero cell. A thread `thread_started` started hands its state to the releaser when its entry returns. A
callback's trampoline (`_called_from_c_...`) starts, once the maker is there, with `adopt_for_spite`: a thread inherits
`gs` from the thread that made it, so a thread C made starts with its maker's block. When the block's C state is this
thread's `fs` the thread is the block's own; otherwise `gettid` against the identity at `0x48` says, and a thread
that is not the owner gets a block of its own (its identity, its `fs` at `0x1F10`) before any Spite code runs on it, mapped together
with a 256 KiB signal stack right below it, so an overflow on it is reported too (mortaro/spite#1656). Each
such block is kept on a list (`c_thread.adopted`, linked through `0x1F18`): a thread that needs one first walks the list
for a block whose thread has ended (`tgkill` with signal 0 answers that no such thread is left) and takes it with a
compare-exchange of the identity at `0x48`, with what that thread left in it, and maps a new one only when none has
ended (mortaro/spite#913).
That block stays when the thread ends, since C ends its threads without telling Spite.
A thread C made that never called Spite would read its maker's places in a fault, and name a C call it did not make. So
the fault handler compares `gettid` with the identity at `0x48` too, and a thread that is not the owner of its block is
given an empty one, mapped above the first signal stack. Its report names no C call, as on Windows, where such a thread's
places start empty. A call to C pays nothing for it.

#### A Wayland window that goes marks its record

A `dispose_foreign_resources()` only gives things back to C (D5619), and there is one place where that isn't enough. Windows sends a window a last
message (`WM_NCDESTROY`), and `WindowMessages.handle_message` clears the window's queue then. Wayland sends none, since
the program itself asks for the end. So the `dispose_foreign_resources()` of a window on Linux sends the destroy requests and then sets a mark
in the room of its record (`WaylandWindow.ended`) by C's `memset`; `WaylandWindows.forget_the_ended` takes marked records
out before it reads events or makes a window. **That mark is the counter in a `dispose_foreign_resources()` the rule forbids, only written in
C.** The other way is a pipe the event loop reads, which is more of the system for the same effect.

What a Linux build cannot do is refused while compiling, never left to the run. Before emitting, `refusals.spite`
walks the low program and hands each finding to `validators/command_line/linux_build`: a foreign function from a
Windows library (a file name ending in `.dll`) or from `"kernel"` that is not one of those carried, and a system
routine the target has no answer for (`SystemRoutines.answers`).
`validators/command_line/known_flag`'s `check_the_target` refuses `--hot-reload`, `--repl` and a run when the target
is not the system the compiler itself was built for. Every decision about parallelism (what runs at once, the pool,
the scheduler, their queues and the copies for code run alone) is the shared lowering's (D4431), and the thread
primitives it is made of are low instructions (D4432): `StartThread`, `JoinThread`, `ThreadIdentity` and
`SystemPrimitive` (`lock`, `unlock`, `wait_on_condition`, `wake_one_on_condition`, `wake_all_on_condition`,
`let_the_thread_go`, `clock_ticks`, `clock_frequency`, `processor_count` and `pause`). Each target gives them its
system's form (Windows' `windows_x64/system_names.spite` names its kernel32 functions). On Linux they are system routines: `thread_started` (the `StartThread` instruction) maps one region per thread (a guard
page, the stack [each build reserves](#a-thread-reserves-the-stack-its-frames-need), a 256 KiB signal stack and the thread's 8 KiB block, its record at
`0x1F00`) and starts it with `clone` (`CLONE_VM|CLONE_FS|CLONE_FILES|CLONE_SIGHAND|CLONE_THREAD|CLONE_SYSVSEM|
CLONE_SETTLS|CLONE_PARENT_SETTID|CLONE_CHILD_CLEARTID`): the new thread's `fs` is zero, for the C library's state
to come, and it puts its block in `gs` itself, keeps its identity at `0x48`, sets its signal stack, calls the entry
with the parameter in `rdi`, hands the C library's state it was given, if any, to the releaser and ends with `exit`. The kernel clears the
record's thread identity when the thread ends and wakes its futex, which `WaitForSingleObject` waits on;
`let_the_thread_go` gives the region back once the thread ended. A lock is a futex word (0 free, 1 held, 2 held with sleepers), a
condition variable a futex sequence a wake steps (a sleeper may wake early, as on Windows), `Sleep(0)` is
`sched_yield`, and `processor_count` counts the processors `sched_getaffinity` allows.
A hot-reload build writes the Windows parts (hot_reload.md) with the same shared `function_spans`, `reference`,
`reload_host_writing` and `reload_library`, which read the ELF writer's addresses (`import_address` is a cell of the table of
routine addresses). The routines code reaches by offset (the stop routine, `_start`, the small blocks, the crash
rescues and the first-call stub) end at `routines_end` and make the routines' digest; the system routines after the
functions are reached only through the table, so a reload neither copies nor digests them. Such a build carries
every routine the target answers (`SystemRoutines.every_routine`), each listed in the manifest as an `import` (one
the lowering calls as a library function as a `library`), so changed code calling a routine the running program
never called finds its cell; a name the running program lacks gets a cell in the reload library, which the
library's `_imports_answered` refuses by name. The shared `crash_rescues.spite` and `first_calls.spite` pass their
arguments in the convention's first two argument registers (`rdi` and `rsi` here: the function value's receiver, the
check point's reloader, `ReloadPoint.first_call`'s receiver and start), take the first-call lock by the thread's
identity at `gs:0x48`, and call the `pause` primitive by its system's name (`Sleep` on Windows). A native fault comes to
`_crash_rescue` from the signal handler, on the signal stack with the signal blocked, so the rescue first runs the
target's `fault_unblocking` bytes, which unblock `SIGSEGV`, `SIGBUS`, `SIGFPE` and `SIGILL` (`rt_sigprocmask`), before
it goes on at the armed record's stack; the
stack guard needs no rearming (`rearm_the_guard` answers 1: a thread's guard page stays). What a Linux build cannot
do yet is refused by the target in `refusals.spite`: a foreign function it cannot open, or a system routine it does
not carry.
A crash report walks its callers through the frame pointers: `context_captured`, `unwind_entry` and
`caller_unwound` are routines that read the `rbp` chain (every code address has an entry, a frame pointer of zero
ends the walk), so no unwind table is written. A resumable function points `rbp` at its frame on the heap, so the
walk reads the table `unwind.resumable_frames` (each resumable function's start, end and outgoing room, written once
every function is placed): there the caller's `rbp` and return address are on the stack above the outgoing room.
The shared routines, such as those of the small blocks, the stop and the crash rescues, keep no frame pointer either: each takes a fixed room
below its return address, the one its Windows unwind entry names. The walk reads them from a table of their own (`routine_table` of `system_routines.spite`: start, end
and room, from `UnwindTables.add_a_routine`) before the resumable functions, and there the return address lies right above the room and `rbp` stays the
caller's, so a fault inside the allocator names the function that asked for memory (mortaro/spite#2010).
A thread starts with `rbp` 0 (`clone` hands it its maker's, which would lead the walk into the maker's stack), and a frame
whose saved `rbp` is 0 is the thread's outermost: its return address lies in the routine that started the thread, which is
no caller, so the walk ends there and a band's report goes on at its starter's note.
`pages` and `pages_given_back` are [below](#the-pages-of-the-compilers-own-heap); `pages_emptied` is `madvise` with
`MADV_DONTNEED`. `written` writes until every byte is written and answers 0 at the first refusal. `thread_slot` counts
the slots of the thread's block from `0x1480` and answers `no_thread_slot_left` past the 336th, where the block's
record begins. `_start` ignores `SIGPIPE`, so a write into a closed pipe is refused (`EPIPE`) and the line is lost,
as on Windows, instead of ending the program; a program it starts inherits that. `command_line` rebuilds the command line from the kernel's arguments with Windows'
quoting (a `"` escaped, backslashes before a quote or the end doubled), so the settings read it as on Windows.
`first_fault_handler` keeps the program's `_fault_handler`, gives the thread a signal stack (`sigaltstack`)
and listens for `SIGSEGV`, `SIGBUS`, `SIGFPE` and `SIGILL` with `SA_SIGINFO|SA_ONSTACK|SA_RESTORER`. The signal handler
makes the Windows shapes the lowering reads on its signal stack: an exception record (the code the signal stands for,
`0xc00000fd` when a `SIGSEGV`'s address is within 64 KiB below to 1 MiB above the stack pointer; the faulting
instruction; read, write or execute from the page fault's error code; the address) and a context with the
ucontext's `rsp` ([unless the stack has ended there](#a-fault-where-the-stack-has-ended)), `rbp` and `rip`, then calls `_fault_handler`. When that answers, the handler hands the same shapes
to the filter `last_fault_handler` kept (`_unhandled_fault`), as Windows does when no handler of the library
took the fault, so a fault inside a foreign call is reported with the foreign function and its library. When that
answers too (a code it does not watch), the signal's default comes back and the instruction faults again, so the
kernel ends the program as it would have.

#### A report goes on past C

A C library needn't keep frame pointers, and the `rbp` chain leads nowhere once it is in C: the walk meets a return address that no
function of the program has (mortaro/spite#2019). What it needs instead, the frame of the foreign call under way, is in a slot of the
thread already: `prepare_a_foreign_call` writes it there, packed as the stack pointer at the call and the distance to `rbp`, and
`finish_a_foreign_call` clears it. A function that C calls (`ForeignNotes.keep`, in `call_through` of `callbacks.spite`) keeps that frame on
its own stack, with the note it found in a second slot, and makes itself that slot's note; when it returns, it puts both slots back. The
note of the running call stays right after a callback that called C itself, and the notes lie inside each other as the calls do.

So when the walk meets an address outside the program (`went_on_at_a_foreign_call` in `fault_report_writing.spite`), it goes on at the
return address the foreign call left: at the fault itself (a fault inside the library) with the running call's frame, and on the way up (out of a
function C called) with the innermost kept note, then the one outside it. A note is taken only when it lies below the walk's stack pointer and near it,
and a frame only when it lies above, so a note that a stop left behind ends the walk instead of leading it astray. On a thread that C made, no
call of the program is under way and the walk ends there, as before. Windows keeps no such frame (the slot stays 0), because its unwind
tables describe the C functions too, and its walk never takes a note.

#### A fault where the stack has ended

A C function takes its whole frame at once, so when the stack runs out in it, `rsp` can lie far below the last page there is.
The walk of the callers takes a function without an unwind entry for a leaf and reads the return address at `rsp`. That read
faulted inside the signal handler, and the kernel ended the program with nothing written (mortaro/spite#1656).

So for a fault outside of the program's own code, the handler first asks the kernel whether `rsp` can be read: `rt_sigprocmask`
with a `how` that doesn't exist answers `EFAULT` for an address it can't read and `EINVAL` for any other, and changes nothing. When it
can't be read, the context gets `rbp` instead, which code swapped in by a reload walks from, or a zero of the exception record if
`rbp` can't be read either, which ends the walk. The callers of a C function come from [the frame its call noted](../../documentation/failure.md#who-called-the-c-function)
in any case. An `rsp` that can't be read also says how far the frame goes: an address up to 1 GiB above it is a stack
overflow then, not only up to 1 MiB.

Nothing of this runs before there is a fault.

### The compiler's own heap

On Linux no library keeps a heap for the program, so the compiler brings one (mortaro/spite#845). It is written once, in the
low form, with no name of a system in it (mortaro/spite#1679):

| File | What it holds |
| --- | --- |
| `lowering/own/heap_writing.spite` | the heap: `heap_block`, `heap_block_given_back`, `heap_block_grown` and their zeroed forms |
| `lowering/own/pages_writing.spite` | the chunks: `pages` and `pages_given_back` |
| `lowering/own/memory_kit.spite` | the lock and the small steps both use |
| `generators/x64/own_heap.spite` | writes those functions behind the program's code and calls them |

`OwnHeap` lowers them into a program of their own, which shares the data of the real one, and gives them to an emitter of their
own. So they are always written with registers, also in a development build, and no pass, printer or reload sees a function
nobody wrote. Only what a program calls is written: a program that never allocates holds none of it.

The system only hands over memory and takes it back. Four primitives do that: `memory_mapped`, `memory_unmapped`,
`pages_emptied` and `pages_usable_again`. Nothing is asked that only one system can do: a mapping goes back whole, as it came,
and a chunk may start anywhere.

A Linux build always uses it. A Windows build takes its blocks from the system's heap. With
`SPITE_COMPILER_CHECKS=own_heap` it uses this one too, which is how the heap is tried on Windows. Hot reload leaves the word out.
Checked by: tests/compiling/a_windows_program_can_bring_the_compilers_own_heap.

The small block allocator takes its large blocks from the heap (over 1016 bytes), as the lowering does for its own tables (the pending frees, the trial
deletion's sets, the singletons kept to the end). A block keeps 16 bytes before it: its size class, the bytes
asked and how far into its chunk it starts. A block of at most 256 KiB, header included, comes in one of 45 sizes, four for each doubling from 128 bytes, so a
quarter of it at most is room nobody asked for. It comes from a free list of its class (`heap.blocks`, one lock for the lists) or is cut from
a 4 MiB chunk; a freed block goes back on its list and is used again, so a program
maps a chunk now and then instead of a page for every block (a release build of a small program made 828,000 `mmap` and
`munmap` pairs before). A larger block is mapped alone and unmapped when freed.

Every block is zero when it is taken. Memory fresh from the system is already, so only a block that is used again is cleared, and
only the bytes its caller doesn't write itself: all of them for a zeroed one, none for a plain one, and the new ones for one that
moved to grow. A block grown in its place clears what it gains. A block resized within its class, or within its pages when it is
mapped alone, stays where it is.

**What was let go returns to the system** (mortaro/spite#1364), as the pages of
[the small chunks](optimizations.md#a-chunk-whose-blocks-are-all-free-goes-back-to-the-system) do, and by the same rule:
the free that brings the bytes let go since the last sweep, less those taken again, to 16 MiB and to an eighth of the
chunks mapped, sweeps the lists. The first two pages of a chunk count, for each of its pages, the bytes of it that are
free. A block on a page that is free whole leaves its list for good, that page goes back, its other pages
follow when their other blocks go, and a chunk with nothing left in it is unmapped. So a sweep costs in proportion to
what was let go, and a program that keeps taking and letting go of the same sizes never sweeps. Before, nothing of a
chunk ever went back: the compiler building itself held 2.1 GB of such blocks in its low passes.
A program that makes and drops the same every round would give its chunks back and fetch them again each time, so the heap
keeps the same account as the small chunks: no sweep runs while sixteen times what was fetched again is more than all
that was let go. Checked by: tests/lists/lists_let_go_give_their_memory_back,
tests/programs/what_a_program_rebuilds_every_round_stays_on_linux,
tests/programs/threads_share_one_heap.

#### The lock of the compiler's own heap

One lock serves the lists of the heap, another the chunks. A program in which no other thread can enter has neither. Taking a
free one is one exchange. A thread that finds it held looks at it again after about 200 ticks of the processor, and after 32 looks
it lets another thread run each time, so a thread that was stopped while it held the lock is not waited for by spinning.

#### The pages of the compiler's own heap

The small block allocator asks for its chunks one at a time, 64 KiB each, and finds a block's chunk by masking the
block's address, so each starts at a multiple of 64 KiB. Linux counts every mapping of a program, and most
systems allow 65,530 (`vm.max_map_count`). A chunk that is a mapping of its own ends a program at 4 GB with memory
left (mortaro/spite#1380), so `pages(65536)` cuts the chunks from regions of 16 MiB, each one mapping and one call to
the system for 256 chunks. When the system has no 16 MiB left in one piece, a region holds 128 KiB, and so one chunk at least.

`pages_given_back` empties such a chunk, so its memory goes back at once, and notes its
address for the next `pages(65536)`, which finds it zeroed. Unmapping it would cut a hole into its region, and every
hole makes one more mapping. A chunk the system refuses to empty is cleared and noted all the same. The addresses given back stand in a room of 8 MiB, mapped when the first comes back and
filled only as far as it is used: 1,048,576 chunks, 64 GB. Past that a chunk's memory goes back and its address is never used again. One lock serves the regions and the noted addresses
(`pages.pieces`). It is never held while the system empties a chunk. Any other size is a mapping of its own. Checked by:
tests/classes/many_objects_take_few_mappings_on_linux.

### An executable that grows too large

A place in an executable is a number of 31 bits on both systems, and a jump or a read reaches 2 GB. The emitter counts the
data once and looks at the code after each function (`Emitter.check_the_size`). Past 2,000,000,000 bytes together, the rule
`validators/command_line/executable_size` ends the build and says what helps. The rest up to 2 GB is room for the tables
and the filling between the sections. `SPITE_COMPILER_CHECKS=small_executables` lowers the limit to 100,000 bytes, so
`tests/compiling/an_executable_that_grows_too_large_is_refused` meets it with a small program.

## What the compiler writes itself

A program never writes that a call runs beside another: the compiler starts such work itself. **Pool work** runs on a thread
of the pool, and **frame work** takes turns with a frame loop on the program's own thread. In the source their handles have
the kinds `Parallel` and `Concurrent`. Neither they nor their scheduler are Spite classes: the lowering writes them as low functions
(`low_intermediary_representation/lowering/machine_writing.spite` is the kit). `scheduling.spite` writes the
scheduler (`_scheduler_*`: the frames each thread steps, joins, sleeps and the circle of waits),
`work_writing.spite` the functions of each handle and the table of calls in a row, and `cycle_guard_writing.spite`
the guard that cuts a cycle of generated `equals` calls. A handle is a block the compiler lays out (`Spite.Work_of_<T>`: the frame
it waits for, its answer and its presence); the resolver makes its class model with no source, and its functions
have no body (`is_written_by_the_compiler`), so a call to one is an ordinary call. Only
the stand-in for a null in a shape (`Spite.Absent`) has high functions the builder writes.

A member a program can see (call, wrap, look up, reflect, reload) is never made here: desugaring/written/members.spite writes
it into the class's tree right after reading (D5019), and from then on nothing knows it was written for the program.
What plain Spite cannot say stays the builder's, reached from those members as helpers no program sees: the object a
`copy()` makes without its constructor and the copy table of a `deep_copy()` (`_copy_of_this` and
`_deep_copy_of_this`, `building/copying.spite`), and the guard that answers `true` for a comparison already under way
between the same two objects, which the builder puts around any `equals` of a class that can reach itself, moving
its body into `_equals_unguarded` (`building/equality.spite`). A program that makes no
handle writes none of it, and a program that never starts calls in a row has no table.

Every function made here or for a program's markup has an answer in `Diagnostics.MadeFunctions`: what a report and an
error call it (its constructor, the attribute's setter, `copy`), or that it is left out. A new made function is entered
there, or the test `compiler_made_functions_stand_for_what_is_written` fails; one of the markup without an answer also
stops the compiler where it is added. A made function's place ends in a tab: `Spite.Fault` doesn't print it, and joins
the frame with a neighbour of the same text without counting it in `repeated=`.

The rest is Spite code. What does not vary with the program is library code: the fault and crash reports
`Spite.Fault`, the program's settings check `Spite.Settings`, the fallback ring `Spite.Asserts` and the deep copy
table `Spite.CopyTable` (`standard_library/common/spite/`), read like any library class the first time a program needs one, so a program that never needs one reads none of it. These four and `Spite.Tree` are `Symbols.MachineryNames`: a program that names one, reopens one from a `spite/` folder of
its own, or names any `Spite.Internal` name is refused. Making one without `Spite.` in front (`Fault()`) is refused too, where the name finds the library's class (a program's own class of that name wins); a type written with such a name may be an `enum` or `type` of the program's, so it is left alone. `Spite.Tree.Placed`, the type of a tree of anything, is refused the same way, and so is `Tree.Placed` where `Tree` finds the library's class, since a tree names what it holds. A crash inside one names no values, and the `Spite`
class's reflected `nested_classes` leave them out. The reloader
`Spite.HotReload` and the REPL's console `Spite.ReadEvaluatePrintLoop` are library code too (hot_reload.md), and so
are the classes markup needs: `Spite.Tree` (the type `Placed` of a program's tree), `Spite.Taking` and `Spite.Taken<T>`
(a tag a running piece takes back) and `TreeNode.remove_children` (how a live block takes its last run's tags out). What
the compiler writes as text is only what varies with the program (D4445): as a generated class under the program's
`.spite/build/spite/` with the library's rights, `Spite.ReloadPoint` (the build's values for the reloader,
`high_intermediary_representation/building/reload/source.spite`, with its value slots `kept_values.spite`) and, in a
REPL build, `Spite.Session` (`building/reload/session.spite`: the entry's members and the session's `var`s; the typed
`func`s and line go to `typed_lines.spite` beside it, which is checked as the program's own code); and, inside a
component's own class, the members markup desugaring adds, named and typed after its pieces. Even there a body that
is the same for every component calls the library instead of being written out (a watched object's
`jsx_watch_writes` only subscribes to its `Observer<String>`). A generated attribute holding a singleton (`_taking`,
`_live_reload`) is marked by the same rule as a written one (`Symbols.SingletonAttributes`, run again after
desugaring) and placed among the variables holding singletons, so `--inspect=classes` prints it where and as the
formatter writes it.

Beside every executable the compiler writes `<name>.functions`: one line per function of the code, its start and
end as offsets from the start of the code section and its key (`# spite functions 1`, then `start\tend\tkey` in
hexadecimal). A function [folded into an identical one](optimizations.md#identical-functions-are-folded-into-one)
has a line after them with the kept function's span and a fourth field, `folded into <kept key>`, so the map names
every function the program has. A function whose key [isn't what a report calls it](../../documentation/failure.md#a-report-names-what-is-written)
has a fifth field with that name, or `-` when a report leaves it out, and a sixth, `made`, when it stands beside a function
somebody wrote, so that its calls aren't counted. The fourth field is then empty unless the function was folded. The names come from the same table
as those of a crash (`diagnostics/made_functions.spite`), through the place each function carries. Only the digest of the file is in the
executable. When a native fault halts the program, the fault report reads that
file and adds `spite.function\t<name>` for the function that faulted and one `spite.caller\t<name>` for each frame it
walks up through the frame pointers; without the file it prints only the fault line. The file's second line is `# build <digest>`, and
[the executable holds the same digest](cache.md#an-executable-says-its-own-source): where they differ, the file is another build's, and the
report prints a `spite.map` line saying so instead of names.

## The unwind tables

A Windows executable carries the system's unwind data: the shared emitter notes each function's and routine's
span, prologue and room (`generators/x64/unwind_tables.spite`), and the Windows target writes them in the system's
format (`windows_x64/unwind_information.spite`): one entry per
function, pointed to by the exception directory and written at the end of the data section, saying how to step out
of it (`push rbp`, `mov rbp, rsp`; a resumable function pushes `rbp` and lowers the stack by its outgoing room), with
`_frame_handler` as its handler, and one entry for each part of a runtime routine (`runtime_routines.spite`,
`small_blocks.spite`) that lowers the stack, saying by how much (`sub rsp, n` at its start); the parts that do not are
leaves, and a call that never returns ends with `int3`, so its return address stays inside its routine; so does a function
whose last instruction is a call (`encoder.keep_a_last_call_inside`), which never returns. A free function whose last
step frees another object leaves its frame (`mov rsp, rbp`, `pop rbp`) and jumps to that free, an epilogue the unwinder
reads like one ending in `ret`
([Freeing a chain takes no stack per link](optimizations.md#freeing-a-chain-takes-no-stack-per-link)). The
lowering writes three handlers (`lowering.spite`): `_fault_handler`, the vectored one, reports at once unless this
thread is in a foreign call and the fault is outside the program's own code, and then leaves it to the library's
own handlers; the current foreign-call site and library are kept in two thread slots (`thread_slot` at the start), so
the decision and the report's `foreign=` are the faulting thread's own, and a foreign call puts back the site it found
when it returns, so after a foreign call made from a callback the outer call's site holds again; a third slot is the Linux emitter's (`prepare_a_foreign_call`
writes the frame and the stack at the call in it, `finish_a_foreign_call` clears it), from which a fault inside a library walks
to the callers, since a library keeps no frame pointer to walk by; `_frame_handler` reports a watched fault that
reaches a Spite frame and any unwinding through one; `_unhandled_fault`, the unhandled-exception filter, reports one
that reaches the bottom of a thread with no Spite frame on the way. All three call `_report_the_fault`
(`fault_report_writing.spite`), which steps a copy of the faulting context out frame by frame with the same tables
(the primitives `unwind_entry` and `caller_unwound`, Windows' `RtlLookupFunctionEntry` and `RtlVirtualUnwind`) and hands the report a chain of the return addresses that land in a
Spite function (an entry of the program's own image that names `_frame_handler`), since `rbp` in a resumable
function is its heap frame. On Linux code a reload swapped in has no entries: an address inside a reload's place record
(hot_reload.md, "Crash reports inside reloaded code") is a caller too, and the walk steps out of it through `rbp`
when `rbp` points into the stack within 16 MiB (a resumable function swapped in ends the walk), so every build walks
the same frames (mortaro/spite#874). A stop's
`spite.frame` lines walk the same way: `_callers`, which `Spite.Fault.frames` reads, captures the current context
(`context_captured`) and steps it out into a chain of up to 257 callers in the report's room, so a walk deeper than the
256 the library reads still says `more`. That room is taken from the system before the first line of the program runs
(`set_the_report_room_aside`): `Spite.Fault` writes a report into it byte by byte and hands it to the error stream, and
maps the `.functions` file to read it in place, so no report allocates
([failure.md](../../documentation/failure.md#a-report-needs-no-memory)). The texts of the foreign calls are read in place
too: `_foreign_sites` answers one table in the program's data (each call's number, the length of its text and the
text), which `Spite.Fault` searches, so the report uses the same stack in a program of ten foreign calls and of
thousands. What it asks of the system are intrinsics of
`fault_report_writing.spite`, one for every target. An
unwinding by Microsoft's C++ runtime carries the thrown exception's record inside its own, and the report names
that one.

### The unwind data of swapped code

Windows ends a program without a word when a fault, left to a foreign library, meets a frame it knows nothing of, so
the code of a reload brings the same data as the executable's; Linux walks frames by their frame pointers and needs
none, so its `write_the_unwinding` is empty. Windows' (`windows_x64/swapped_unwinding.spite`) writes an
unwind record into the reload library for the functions it copies: the address of the record before it, where its code starts and ends, how
many entries it holds, the executable's base, then the entries and what they point to, all counted from that base (the
reload room lies less than 4 GiB above it). The last write of the library's data puts the record at the head of the list, the state
`table.unwind`. At its start the program names `_swapped_function_entry` to the system
(the primitive `unwind_finder`, Windows' `RtlInstallFunctionTableCallback`, `swapped_functions_writing.spite`) for the range from its base to the end of the
room; the system asks it for an address no loaded file holds, and it walks the records and answers the entry, or
nothing. A foreign fault then finds `_frame_handler` at a swapped function's frame as at any other
(mortaro/spite#1178), and the walk of a report steps out of a swapped resumable function too.

## How the compiler is built

The compiler (`compiler/`) and the [standard library](../../standard_library/README.md) (`standard_library/`) sit side
by side in one repository. The source is written to the language this compiler checks: it reads the standard library it
preloads (carried in the executable as `spite_standard_library://`, or `--standard-library-path=<folder>`), and every
rule the [tests](../../tests/README.md) check holds in it.
Nothing else is needed: no link, no copied file, no chain of older compilers. Two compilers matter, the installed
one and the one it builds, which becomes the installed one (D1887: "we just need the installed, and the new one we
generate which becomes the installed, if you need history go to git"). [The workbench](workbench.md#build-the-compiler-with-itself) does it:

1. **The installed compiler** is `.spite/spite.exe` with its `.functions` file: the latest release's, in a fresh
   clone.
2. **It builds the source**, about ten minutes. The program's folder is `compiler/`, one level down, with the
   `spite/` folder it loads (`load "../spite"`, its settings) beside it, since the standard library is reopened from a
   `spite` folder beside the program (mortaro/spite#718); the paths written into the compiler are the same in every
   checkout.
3. **The compiler builds itself** until two builds write the same bytes. That fixed point becomes the installed
   `.spite/spite.exe`, and the one before it is kept as `spite.exe.replaced<N>`. An installed compiler built from
   this same source is already the fixed point: its first build writes its own bytes and nothing is replaced.

Day to day nobody runs the chain: in `compiler/`, `../.spite/spite.exe --release
--executable-path=../.spite/spite_next.exe` builds the next compiler from the current source, and the
next one is kept when it rebuilds itself to the same bytes. The latest compiler builds the next one: a fresh clone
building from an old seed is not a goal, so there are no stepping stones and nothing proves a chain; the history is
git's (D1887). A change the current compiler cannot build is built through a compiler that accepts both forms. No
agent publishes a release; only Mortaro does (D1761).

## A failure stops its own check

A step holds no error text. When it finds something to judge (a folder name, a token it cannot read, a parsed
file), it hands it to the validator of that rule at once. The validator answers fine or a mistake, and the step
or entry that called it tells a mistake through `Diagnostics.Failure` right after the call. A mistake with one fix is fixed before it is told: the layer's fix rule changes the tree
first (below). The fixed files are written when the check ends, and a check that goes on building writes them only
then, never from inside the build, so a restart for the fixes holds nothing the build made.
A constructor starts with the defaults of its class, and those are a check of their own: a mistake in a default leaves the
constructor's own lines to be judged in the same run.

Reading a file judges nothing (D1975). The lexer reads every mark as a token of its own and keeps what starts no token
(a character with no token, a text, symbol or hole that never closes, a `$` with no name) as an
`AbstractSyntaxTree.Tokens.Unreadable`, then reads on after it. `spelling` walks those tokens and pieces and finds the
mistakes: a piece, two marks written together that Spite does not read (`->`, `++`, `//`, `/*` ...), a number whose
`_` or exponent is wrong, and, through `borrowed_word`, a word from another language. The parser reads the grammar;
where the token at hand does not continue it, it keeps an `AbstractSyntaxTree.Shapes.Unfit` (what it was reading and
the token's index) and reads on at the next safe point: the next statement of the same block, or the next
declaration of the file, past the braces the broken one opened (a `}` closing the block ends the skip). `syntax` is
handed the tokens and those pieces and finds every mistake: what each piece is (a keyword or reserved word where a
name goes, a `<<`, an `else` with no `if` ...) and the forms the grammar reads that Spite is not
(`this.`, `load(`, a reserved word after a dot). It reports one mistake for each piece's region (the first,
form or piece), one on each line, none after a `func` met where a value goes (an unclosed brace swallowed the rest),
one for a run of statements standing in the file, one for every stray `}` there, and none where a keyword it told as
a name is used again, so a broken brace or name never floods the list. `spelling` likewise skips from a text that
never closes to the quote that was meant to close it, and tells a word from another language where it is first written. Holes in texts are read
by a lexer and parser of their own, and their tokens and pieces are judged the same way.

`validators/reading/reading.spite` runs `spelling` once the file is lexed (before `fixes/tokens`: a
file whose spelling is wrong stops there, since its tokens are not what was meant) and `syntax` once it is parsed,
gathers what they find in line order and hands it all to `Diagnostics.Failure.stop_every`, so one compile tells every
reading mistake of a file.

A refusal stops the check it happened in, and the compile goes on to the other checks. `Diagnostics.Gathering`
(a singleton) holds what was found, and what happens next depends on the check:

| The check | What a refusal does | Why |
|---|---|---|
| a rule of `validators/tree_rules` on a read file, a proof | `Failure` keeps the problem and returns, and the walk goes on (`gathering.goes_on`); a rule gathers every mistake it finds into its one answer | they only read a whole tree or program; the compile server's rebuild of changed functions goes on the same way, and a read the building cannot make stands in as `Values.unbuilt()`, a null of type `nothing`, and the class asked of such a value (a call on it, a hole showing it) as the class being built (`Context.class_of`), since the answer is the gathered refusal and that build is thrown away (mortaro/spite#805) |
| a rule that asks for another shape of a statement the builder builds the same either way (a `while` that is a template walk, an `if` chain that is a switch, a rest case, a returned local, a call on the same instance) when its fix cannot be written (a file holding markup) | `Context.tell_and_go_on` gathers it like a proof and the building goes on (mortaro/spite#812) | the statement builds the same, so nothing is left half way; a round each cost a whole compile, which on a program of 7,000 files was 5 to 20 minutes per such line |
| building a function or a class's defaults | the check is marked failed (`Failure.stop_every`, `Gathering.a_failed_check`); the rest of that function's statements are not built (`Gathering.stops_the_running_check`), what it asked to have built is asked for again only by others (`Builder.leave_what_a_failed_check_asked_for`), every later problem of the failed check is dropped, and the building goes on to the next function in the same compile | a round each was a whole compile: a check with 15 such errors cost 16 compiles, and a large program's 64 rounds took 40 minutes (mortaro/spite#977). A read the build cannot make stands in as `Values.unbuilt()`, as in the compile server (#805), and the compile ends before the proofs, so the half-built function is never used |
| reading a file (its lexer and parser) | the same: the check `reading <path>` is marked failed, the rest of that file's mistakes are dropped (a syntax mistake after a spelling one), and `SymbolTable.read_one_class` leaves the file's tree out, as if the file were not there; the other files are still read | the lexer and parser always read a file to its end (an `Unreadable` token, an `Unfit` piece), so a read is never left half way; leaving the tree out is what a fresh compile that skipped the file did |
| anything else (the command line, the mapping, name resolution, the steps after the proofs) | everything found so far is told and the compile ends | nothing can go on without it |
| the computer's memory is nearly gone, whichever check runs | everything found so far is told and the compile ends (`Awaited.tell_of_the_memory`, `Gathering.let_no_check_go_on`) | the other checks would take the memory that is left |

Since the caller goes on after a mistake it told, it never crashes on the value the mistake was about: it answers
`Values.unbuilt()`, or `null` where its own callers take one, or returns after `Values.go_on_past_a_mistake()`. So a
call with too many arguments builds none of them, and a template whose class is not known has no owner. A crash there
would end the compile with the errors of the other functions untold.

So the mistakes that need only the files are told together, before anything is built: a syntax mistake in one file and
a name one file declares twice in another come from one compile that built no function
(`tests/compiling/errors_of_the_files_are_told_together`).

A check runs in one process from the first file read to the last error told: there are no rounds and no child
compiles. A function's check is where it is written (its file and line, `FunctionModel.written_place`), so a failure
skips every copy of it later in the compile (each class filling a generic one, each template or walk copy): those
copies would fail on the same line (#591). A fix restarts the compile from nothing, since the lines it found may have
moved.

### A check shows each mistake as it is found

`Gathering.add` prints each problem it keeps at once (`show`), unless the compile server, a walk that gathers (`goes_on`, whose problems a speculative build may take back) or a question asked of the
compiler gathers them (`streams`), and notes its printed line in `.spite/shown_lines.txt` (`Diagnostics.ShownLines`).
The first process of a compile empties that file; the compile a fix restarts reads it and prints no line twice. A mistake whose words were printed already is printed as one short line (`line_to_print`: the
place and the words before the advice). `Fixes.tell` prints its `fixed:` and `note:` lines through
`print_once` too, so neither repeats. `tell` prints what is left unprinted, then `void: <places>` for the printed
errors the last compile no longer found (an error a fix resolved), then the count, `N errors`. The order is the order
found (D5233, D5236). An error on a line a fix waits for is not printed: a line is
read more than once (an attribute's default while its type is found and while it is made, a tag in the piece the
compiler wrote for it), and the second reading repeats what the fix rewrites. A fix that gives a local another class (a
list of bytes becomes a `Buffer`) holds back the printing for the rest of its function too, since the lines after it are written for the
new class (`print_the_rest_of_this_check_later`). Nor is an error in a piece the compiler wrote for a tag (`_live_1` of a hot reload
start): that piece is a copy of a written line, and it may be checked before the line itself is, whose fix answers it. Such an error stays gathered, so it is told if it is still there.

A stage does not run on a broken input. Once every file is read, any refusal so far ends the compile before name
resolution (`tell_if_reading_broke`); once every reached function is built, any refusal ends it before the proofs
(`Builder.build`), since a proof reads the whole build and would call a proven line unproven. The proofs all run,
and any refusal ends the compile after them. A refusal the builder makes first asks the proofs about what is recorded
so far, since a check of a plain value is a fix or a proof's error before it is a type error; only what does not need
the whole build answers then, so `present_values` waits, and the builder's own refusal is dropped when that found an
error in its function, as it may be an echo of it. So an entry file that does not parse, or one error
in a stage's input, hides what later stages would say; that is a missing error, never a false one, and `Gathering.add`
keeps only the first error of a line for the same reason. The compile server gathers instead of printing, and then
tells every error it gathered.

## Fixes

What has exactly one fix is fixed in a program's own file instead of refused (D800, D1767). `fixes/<layer>/` holds
one rule per folder (`fixes/<layer>/<rule>/fix.spite`, a class `Fix()`), and each layer reaches its rules through
one entry, called the way a pass is, just before that layer's validators, so a validator only ever sees what stays an
error. The syntax tree's entry is [`TreeFixes`](#a-fix-on-the-tree) the one of the fixes that need names is `Fixes.AfterReading` and the
one of those that need types is [`Fixes.AfterBuilding`](#a-fix-after-building). All three find their fixes by their folder; only `Fixes.Tokens.EveryFix` lists its own:

| Layer | Entry, called from | Rules |
|---|---|---|
| tokens | `fixes/tokens/every_fix.spite`'s `fixed`, per file between the lexer and the spelling rules, so they see only what stays an error (`AbstractSyntaxTree.run`) | `misspelt_keyword`, `borrowed_word` (`import "folder"` or `require "folder"` alone on a line inside a function becomes `load "folder"`; `nil`, `let`, `const`, `fn`, `def`, `elif`), `written_number` (an exponent or a misplaced `_`), `borrowed_mark` (`&&`, `\|\|`, `!`, a line-ending `;`, `&Type`, from the lexer's unread marks), `generic_line` (`generic $a, $b`, one `generic` line each) and `left_over` (code after a `}` on its line), which move the tokens after them one line down so the parser reads them on a line of their own |
| syntax tree | `tree_fixes.spite`'s `fixed_with_the_answers` and `fixed_with_the_tags`, per file as it is read (`SymbolTable.read_class`) | first of all, as the file is parsed, `bit_operator` (`fix_while_reading`, below [bits written with the signs of another language](fixes.md#bits-written-with-the-signs-of-another-language)), then `compound_assignment` (`+=` and the rest, `++`, `--`, which the parser reads into an ordinary assignment marked with how it was written, [a change written with the signs of another language](fixes.md#a-change-written-with-the-signs-of-another-language)), then `ternary` (`a ? b : c`, which the parser reads into a call marked as a choice, [a choice between two values is an `if`](fixes.md#a-choice-between-two-values-is-an-if)) and `missing_colon` (a case or a written key without its `:`, which the parser reads on and notes in the tree), and `byte_order_mark` (one at the very start of a file, which the lexer steps over) and `line_break`, which ask the file's text, since the lexer accepts both and the printer writes neither, and `written_declaration` (`enum X = {`, entry commas, unquoted values, a missing answer `:`, which the parser reads past), `borrowed_form` (`load(...)`, `new X(`, `this.`/`self.`); `misplaced_comment`, `declaration_order` (the printer prints declarations in the enforced order: attributes holding singletons, public, then private ones, each group apart by one blank line, and public functions before private ones; whether an attribute holds a singleton is marked on its declaration by `Symbols.SingletonAttributes` (from `fixed_with_the_answers` and `Desugaring.run`, looking a class not mapped yet up in the folders the file's own loads name) before the fixes and the rules read the file; the order rule accepts a singleton attribute in its own visibility group too, so a file it never rewrites is not refused over what the reading program happened to load first), `after_return`, `walked_index` (`value[attribute]` in a template over attributes, on a value whose class declares neither `get_at` nor `set_at`), `local_names`, `null_class_test` (`value.class == Null` in a condition becomes `not value`), `default_guard`, `else_after_leaving` (what follows a body that always leaves needs no `else`; the whole chain is taken apart in one step), `null_on_the_left` (`null != value`), `own_storage` (a bare attribute name inside its own setter or getter becomes `attributes["x"].value`, rebuilt as new nodes so no proof about a written node is undone); before them, right after the first parse, `doubled_path` (`Framework.Framework.Component` becomes `Framework.Component`, a folder being its own class) and then `own_namespace` (`Sidebar.Picker` inside `sidebar/` becomes `Picker`, in code and in tags): each takes the symbol table to look the mapped classes up and answers the text with the path cut where the tokens spell it, and `SymbolTable.read_class` reads the file again, `empty_constructor`, `load_path` (a `load` of an absolute path becomes relative to its file; of two loads in one block, one inside the other, the inner goes), `repeated_entry` (an enum value, a union member or a dictionary entry written twice alike loses the second), `comparison_chain` (`left < 0 == right < 0` gets its brackets, and `a < b < c` becomes `a < b and b < c`), `joined_text` (`"a " + name`), `constructor_argument` (a constructor passed as an argument is made first as a local named for its class), `lone_hole` (`"{x}"` becomes `x` where the place converts it), `switch_cases` (a case written twice alike goes; a switch asking one case becomes `return`, one case and `_:` an `if` returning early; a `_:` after two named cases or more is left to `rest_case` after building, which knows the members), `single_round` (a `while` whose first round is surely its last becomes an `if`), `nested_if` (an `if` holding only an `if`), `loop_constant` ([what doesn't change in a loop](fixes.md#what-doesnt-change-in-a-loop-is-written-before-it) is written before it); with the symbol table, asked through `Symbols.FileQuestions` so a file they leave alone is kept as the fixed entry (`fixed_with_the_answers`, [cache contract](cache.md#the-fixed-entry)), `singleton_binding` (a singleton bound as a local or made inline is bound once beside the attributes); after them, every time, the tag fixes (`fixed_with_the_tags`: `same_tag_branches`, `default_prop`), which read the tag's class |
| names | `fixes/after_reading/after_reading.spite`'s `fixed`, once, when every class is read (`Symbols.run`), and it writes and restarts right there | `misnamed_path` (a file or folder of the program the mapping noted as having one right spelling is renamed, with the last segment of every `load` naming it, unless a `load` it cannot rewrite reaches it; what stays is refused by `validators/mapping/misnamed_path`), `moved_paths` (last, and only when a fix of this pass moves something: it names the files and markdown pages that may follow, and `Fixes.FollowedMoves` rewrites their paths in the text about to be saved, after every tree is printed and read back and before the first file is written, so one step serves printed files, files holding tags and pages; `validators/mapping/moved_paths` works each path out from all of `Fixes.later_moves`, and refuses, as a fault of the compiler, a text that changed more than a path), `library_load` (a `load` of the standard library in use goes: every program has it), `unneeded_load`, `repeated_declaration` (a `union` or `type` two classes of a root declare with one name and content moves to the class of the lowest folder holding every copy, where every class inside names it plainly), `text_setting` ([a text setting that is compared](fixes.md#a-text-setting-that-is-compared-becomes-an-enum) becomes an enum); `fixed_while_reading` runs first, before a reading error is told: `misnamed_member` (an attribute, function or enum value the `names` rule held for its one snake_case spelling, renamed in every program file) |
| after building | `fixes/after_building/after_building.spite`, handed [a place and its kind](#a-fix-after-building): from the builder while it builds (`Statements` before a statement, `Loops` before a `while`, `Ifs` before an `if`, `Switches` at a switch's cover, `Operators` at a comparison, `Crashes` at a `fallback`), from name resolution at a type it doesn't know, and from the proofs before each refusal (`proven_checks`, `guard_asserts`, `every_attribute_is_read`); `fixed_a_walk` before the rules after building and `with_its_calls_moved` right after it | `proven_check` (a `crash` or `fallback` line that proves nothing), `inner_call` ([a call moves to a line of its own](fixes.md#a-call-moves-to-a-line-of-its-own), decided by the rule `call_argument`), `decided_condition` (an `if`, a `while` or a `fallback` decided while compiling), `known_if` (an `if` on what is already narrowed, proven or a decided class test), `terminal_if` (the last `if` of a function that answers nothing, and one with only the empty answer after it), `if_chain` (`if`s in a row that can't both be true), `presence_test` (`value != null` for every longer way to ask it, and `value == null` for a `not value` whose value can never be false: `Operators.condition_of` leaves the asked type in `Context.asked_type`, and a `not` the builder made itself says so in `is_made_while_building`), `singleton_use` (a `var` or a local that only holds a singleton becomes `uses`), `pseudo_literal` (`Color("#fff")`, `Color(1.0, ...)` and `Path("a")` as their text), `path_text` (a text only used as a path is declared a `Path`), `copy_to_narrow`, `ignored_parameter` (an unread parameter of a function that replaces another by reopening becomes `_name`), `unread_plain_local`, `unread_attribute`, `swapped_comparison` (`count < total` with a wider `total` becomes `total > count`: the tree's sides swap in place, since the build already read them), `enum_arithmetic` (`mood + 1` and `mood * 2` become `1 + mood` and `2 * mood` where the whole expression must be a number: `Operators.binary_value_expecting` keeps the asked type for the expression it was handed, and the number side is built again for that type, so only a literal or a name is swapped), `negated_order` (`fallback not (count < 0 or count > limit)` becomes `fallback count >= 0 and count <= limit` when every order it turns compares whole numbers: the syntax-tree `default_guard` cannot see types and keeps the `not`, and building notes each order's types in `Context.orders`), `type_test` (`value.class == AnyCustom` against a `type` or a union, in an `if`, `while`, `fallback`, `return` or local's value, through `and`, `or` and `not`, becomes `value.class.satisfies_type(AnyCustom)`, and `!=` its `not`: the call replaces the binary in its parent before the statement is built); while building and resolving names: `respelled_member`, `suggested_type`, `generic_arguments`, `symbol_for_text`, `operator_call` (through a `type` or a union too, and `set_at` on a line of its own as `[] =`), `accessor_call` (with `get_attribute('x')`, `set_attribute('x', value)` and `get_this()`), `conversion_by_name`, `class_test_on_a_value`, `returned_local`; `template_walk` (a `while` a template says becomes that template's line, the counter, the result's empty start and a returned answer after it going: the rule writes the line and the fixer parses it), `switch_chain` (three `if`s or more comparing one enum value with its values and returning become one `switch`, when they name every value, a trailing `return` or `crash` going, or when one statement after them, or their `else`, becomes the case of the values they leave out), `rest_case` (a `_:` after cases naming every member or value goes; any other `_:` in a program's file is the error), `switch_exception` (from `Switches.check_the_cover`, which knows the values: a switch whose cases name every value or member and all do the same but one becomes an `if` on that one with the shared case in its `else`; a switch over an enum that leaves values out stays, since a value left out goes on after it), `suggested_type` names a class in a call too (`Server.Component.Eye()` becomes `Component.Eye()`: `Types.called_path_at` finds the written path on the line in the file's tree, and the fix registers its replacement; a loaded folder's file, never rewritten, keeps the error), `generic_arguments` removes `<...>` after a codegen value inside a generic class too, since it means nothing in every instance alike, and `accessor_call` writes `count.set_this(4)` as `count = 4`. An expression these replace is registered with `Printers.Spite.Replacements` and printed in place of the one written, since the build is still reading the tree (a slot assigned while building made the proofs distrust every read across it); in a function that holds tags, where the file is printed from the tree as written, `FixableSite.tree_of_a_value` finds the value's twin in that tree by its line, column and text (`Fixes.twin_of`) and `reach_the_value` registers it (`Replacements.add_a_twin`), so the replacement, a swap or a respelling reaches that place alone and the tags stay as written; the symbols fix `decimal_point` writes its point on the twin too (`Symbols.FixesAsWritten.twin_of`) |

### A fix on the tree

The fixes on the syntax tree share one type, `TreeFix`, declared by
[tree_fixes.spite](../compiler/tree_fixes.spite) (D5651, D5653, D5654).
It walks three folders with `nested_classes`, so a fix nobody lists still runs, and a class there that doesn't fit
its folder's type is an error that names it. A new fix is one folder with a `fix.spite`, class `Fix`, with four functions:

| Function | Answers or does |
|---|---|
| `at_a_moment(): List<Fixes.FileBeingFixed.Moment>` | the moments it runs at: `parsed`, `paths`, `declarations`, `checked`, `tagged`, `regrouped` or `built` |
| `runs_after(): List<Class>` | the fix it follows, [one entry for each run](#how-a-pass-gets-its-place). The `fixed:` lines are told in this order, so a fix names the one before it. A ring stops the compiler and is named |
| `should_run(being_fixed): Boolean` | asks its validator whether the file holds a place it answers fixable, and changes nothing |
| `rewrite(being_fixed)` | asks its validator at each place, changes what it answers fixable and adds a problem for each change to `being_fixed.found` |

`tree_fixes.spite` holds the fixes by their moments, so no `should_run` compares the moment, and a fix with nothing to do at a moment costs one look.
Most fixes look the way they rewrite: `should_run` walks the file as `rewrite` does with `is_looking` set, and where `rewrite` would change
the tree it notes `has_a_place` and goes on. A fix whose search changes nothing keeps what it found for `rewrite` instead, as
`declaration_order` does. `compiler_rules_are_validators` refuses a fix without `at_a_moment` and one whose `should_run` only answers its moment.

A fix stands in the folder of the time it runs at:

| Folder | Type | When it runs | Its fourth function |
|---|---|---|---|
| `fixes/while_reading/` | `ReadingFix` | inside the parser, as soon as the tree is read (`parsed`) | `runs_while_reading` |
| `fixes/before_asking/` | `AskedFix` | before another file asks about the tree (`declarations`), and with the rest when the file is checked | `runs_before_asking` |
| `fixes/abstract_syntax_tree/` | `TreeFix` | every later moment | none |

A fix of the first two folders names its moments in `at_a_moment` too, since the run over all of them holds it.

The types differ by one function so that the proofs keep them apart. A call through a type may run any class that fits it,
so a parse that ran its fixes through `TreeFix` would be taken to run every fix, and every narrowing kept across a parse
would be lost. A fix of the first two folders fits `TreeFix` too, so the run over all of them holds every fix.
[running_order.spite](../compiler/running_order.spite) places each list. It leaves out an entry for a fix that the list doesn't
hold, so a fix without another entry starts it. The lists keep names, never classes: a `List<Class>` that lasts makes the compiler
describe every class a program names, which made this compiler a tenth larger.

The fixes that need names have the same three functions, and [fixes/after_reading/after_reading.spite](../compiler/fixes/after_reading/after_reading.spite)
finds them in its own folder and in `fixes/after_late_reading/`. That second folder holds the two that also run when a class is read while
the program is built. Their subject is the whole program and not one file, so each gets a
[`Fixes.ProgramBeingFixed`](../compiler/fixes/program_being_fixed.spite): the symbol table, the moment as its `kind`, and the paths and
repeats a late read found. They are called the way the [fixes after building](#a-fix-after-building) are: a fourth function names the
moments a fix is for, [placed_fixes.spite](../compiler/fixes/placed_fixes.spite) holds the fixes by their moment, and `should_run`
asks the fix's validator whether the program holds anything for it, keeping what it answers fixable for `rewrite`. So no `should_run`
compares the moment, and a fix nobody lists still runs at its moments.

| Fourth function | Type | Moments |
|---|---|---|
| `at_a_moment` | `ProgramFix` | `read` (before a reading error is told), `packaged`, `named` (every class is read) |
| `after_a_late_read` | `LateFix` | `late` (a class was read while the program is built) |

The two of the second folder have both functions. The types are apart for the reason above: a file that is read again would
otherwise be taken to run every fix of the whole program, and a late read every fix of `named`. Each names the one before it in
`runs_after`, since the order of the `fixed:` lines and what one leaves for the next depend on it. They are made anew for each
moment. A class that only helps a fix stands in `fixes/`, outside the folders that are searched, such as `Fixes.FoundLoad`, a
`load` that a validator answered fixable. `fix_the_doubled_paths` shortens the paths of each file before the moment `named`, since what
it writes is read again at once: it asks `Fixes.DoubledPaths`, the class that the fix `doubled_path` asks too.

No fix of the tree is made by name outside its folder, and `compiler_rules_are_validators` refuses one that is. What another part
of the compiler shares with a fix stands outside the folders that are searched: how a name is spelled out in
`abstract_syntax_tree/names/spelled_names.spite`, the paths a file may shorten in `fixes/doubled_paths.spite` and
`fixes/own_namespace_paths.spite`, a `switch` written as an `if` in `fixes/switch_as_if.spite`. A fix that also runs after building
is reached through the folder's class: `TreeFixes.fixed_after_building` hands `lone_hole` the moment `built`, with the holes the
builder found.

### A fix after building

The fixes that need types have `runs_after`, `should_run` and `rewrite` too, and
[fixes/after_building/after_building.spite](../compiler/fixes/after_building/after_building.spite) finds them in its folder. They don't wait for a moment: the
builder, name resolution or a proof stands at one place of the program and hands it over, as a
[`Fixes.PlaceBeingFixed`](../compiler/fixes/place_being_fixed.spite) with its kind (`comparison`, `check`, `local_type`) and what is known there. Whoever hands
over a place names no fix, and a new fix for a kind that is there already is one folder.

A fix's fourth function answers the kinds of place it is for, and its name says when those are met:

| Fourth function | Type | Met | Handed over with |
|---|---|---|---|
| `at_a_name` | `NamedFix` | while a written type or an attribute is resolved | `run_at_a_name` |
| `at_a_value` | `ValueFix` | while a value is built | `run_at_a_value` |
| `at_a_statement` | `StatementFix` | before or while a statement is built | `run_at_a_statement` |
| `at_a_recorded_site` | `RecordedFix` | at a place the builder recorded for the proofs, judged after the walk and before an error is told | `run_at_a_recorded_site` |
| `over_the_built_program` | `FinishedFix` | when the whole program is built: over each file, or at a declaration every use of is known | `run_over_the_built_program` |
| `after_the_fixes` | `RewrittenFix` | over a file that the other fixes rewrote, before it is written | `run_after_the_fixes` |

A fix for places of two times has both functions (`pseudo_literal`). The six are apart for the reason above: a call
through a type may run any class that fits it, so with one type for all, resolving a name or telling an error would be taken to run
`inner_call`, which writes to every call, and nothing the builder proved about a call would outlast it. A type test is a fix of its own time for the same
reason: it builds values itself. The sixth is apart for the same reason again: the writer runs it after every other fix, and a call
through `FinishedFix` there would be taken to run `inner_call` too, so nothing the writer proved before it would outlast it. For
that reason `worked_out_local` is a fix apart from `unread_plain_local`: a call of a fix runs its whole `rewrite`. [placed_fixes.spite](../compiler/fixes/placed_fixes.spite) holds the fixes of one time by their kind.

When no fix rewrote the place, `being_fixed.tell_what_stays()` tells `being_fixed.answer` as the error it is, and
`tell_what_stays_and_go_on()` tells it and still checks the rest of the function. Two fixes stand at one kind where one
follows the other: `proven_check` after `known_if` at a `check`, and `unread_plain_local` after `ignored_parameter` at the
`functions` of a file. A place whose fix rests on a narrowing (`rests_on_a_narrowing`) is noted as such where the fixes are run,
never by the fix. A fix that writes the place anew leaves it in the same object (`written`, `read`, `walk`), where the caller reads it,
and one that finds errors for the caller to tell leaves them in `found`: `worked_out_local` at the `worked_out_locals` of a file
that other fixes rewrote. What two fixes share is a class beside the folder, such as
[turned_singleton.spite](../compiler/fixes/turned_singleton.spite) and [removed_locals.spite](../compiler/fixes/removed_locals.spite), so no file outside the folder names a fix of it.
`compiler_rules_are_validators` refuses one that does. The one left is
[literal_items.spite](../compiler/fixes/literal_items.spite), which only `pseudo_literal` calls, and which asks that fix for each item's literal.

#### A read a fix took out counts for nothing

`unread_plain_local` runs over the built program before the proofs, and notes each line it takes out
(`Fixes.note_a_removed_line`). `every_attribute_is_read` then passes over a read on such a line, in the built function and
in the file, when the attribute is declared in the same file: an attribute whose only read was such a local is removed in
the same start instead of the next one (`tests/compiling/an_attribute_read_only_by_a_removed_local_goes_in_the_same_start`).
The same file, since a reload leaves out the fixes of a file the running program holds, and then both stay. In a session
(a hot reload, the compile server) the proof keeps what it read for the next reload, so there every read counts as before.

### What a fix on the tree gets

[`Fixes.FileBeingFixed`](../compiler/fixes/file_being_fixed.spite) is what a fix on the tree gets: the tree, the class's name, the
questions or symbols of the moment, and the walk they share. A fix that needs a walk over the tree as it now stands takes
`fresh_walk()`, and one that changed what a walk holds calls `forget_the_walk()`. One object of each fix lasts for the
whole compile, so a fix starts everything it keeps again in `rewrite`.

The moments are `parsed` (the tree was just read with the signs of another language in it), `paths` (the file's text is being read again with shorter paths), `declarations` (a file another file asks
about), `checked` (a file of the program being read), `tagged` (after it, with the symbol table) and `regrouped` (a file of
the program's repository that only its order is fixed in).

A fix rule changes the tree it is given (a statement replaced in or removed from the block that holds it, a
declaration moved between files) and answers a `Diagnostics.Problem` with `is_fix` for each change. Whether a fix
can be done is its validator's to decide (D2005): the fixer asks the rule, acts on `answer.is_fixable`, assumes the
problem is there and only rewrites. Every fix works this way: its rule answers each candidate with a `check...` that
returns a `Validators.Answer` (fine when the line was fixed already), and what the fixer needs to rewrite (the keyword
meant, the name without its underscore, the statement at a site, the writes to remove) it asks the rule, never decides
(D2055). The after-building rules are `proven_check` (for `proven_check`, `known_if`, `decided_condition` and
`copy_to_narrow`), `guard_assert` (`terminal_if`), `read_attribute` (`unread_attribute`) and the syntax
tree's `unused_names` (`unread_plain_local`, which also takes the locals only another fix's removed code read, `ignored_parameter`, handed the replacing functions the symbol table noted); what they share about a site (its tree, whether its line was fixed, whether
replacing an `if` moves a name onto another) is `HighIntermediaryRepresentation.Building.FixableSite`. The symbols rules
are `validators/mapping/` `misnamed_path`, `library_load` (handed a `Mapping.LoadedLibrary`, the load's folder and
whether another library holds it, which `read_one_load` finds with the load's own IO), `unneeded_load` and
`repeated_declaration`. A proof or step asks the rule, calls the fix when the answer is fixable, and
tells the answer otherwise. A fix never writes. A rule called while the proofs still read the blocks hands its change to the owner instead (`replaced_later`, `cut_later`, `renamed_with_the_last_fix`), which makes it right before writing. A rename changes only the name a declaration or an identifier holds, so nothing proven about a value's slot is assigned again. A library file, a pinned
package's file, a generated class, a generic class and a walk are never fixed: their
mistakes stay errors.

One owner writes, `fixes/fixes.spite` (`Fixes.Fixes`, a singleton): no step, validator or proof writes a file or
restarts.

- `rewritten` prints a file read with `printers/spite`'s `Printer`, and when the text differs from the file
  checks that it reads back to the same text with every comment and every text's value (`validators/abstract_syntax_tree/formatting`),
  writes it, and prints the `fixed:` lines, or `formatted <path>` when no rule changed it; the symbol table then
  reads the written text again.
- `found_later` keeps a tree a fix changed, a file not yet on disk included. `run`, called once the proofs end, by
  the symbols layer and by
  `Diagnostics.Failure` before it tells an error, prints every such tree and reads each back, writes them only when
  all of them read back, then makes every move `moved_later` kept (a file or folder renamed, the last noted first, so
  what a folder holds moves before the folder), prints the `fixed:` lines and
  runs the compiler again with the same flags, folder and environment, answering what that run answers (D1833,
  [below](#one-compiler-runs-the-restarts)). The number of restarts so far travels in `SPITE_FIX_RESTARTS`; past 8, the
  compiler names the fix that keeps coming back and crashes.

A `fixed:` line names the line the mistake was on in the file that run read.

### Fixes that meet in one place

A fix never changes what another one already rewrote in the same pass (`AbstractSyntaxTree.Walk.Rewrites`). It waits, and the
fixes run again on the tree that was read back, at most `most_fix_passes` times. If some still wait then, the compile starts over.

Before the text is written, `check_it_keeps_the_code` compares it with what the file held before its fixes: as many conditions of each
kind (equality, order, other), and as many different functions called. A condition and its opposite count as one kind, so
turning a test around passes. A fix that removes code on purpose says so (`Diagnostics.Problem.removes_code`). This catches a lost test, but
not one whose values were exchanged, so each new fix still needs its own tests.

### Every fix says which words it changes

A fix must not lose a word of the program by mistake. So before a fixed file is saved, `check_the_words` (in `fixes.spite`) counts how often each word stands in the
text that was read and in the text about to be written. A word is a name, a number, a symbol or a piece of text between holes. The closing name of a tag isn't counted.
Every fix says which code it replaced and which code it wrote (`Diagnostics.Rewriting`), and of these only the words that differ count. The rule `KeptWords` refuses every
other difference.

**A fix that says nothing may change no word.** So a new fix that forgets to say what it does is refused the first time it runs. How it says it depends on how it changes the code:

| The fix | Says it |
|---|---|
| replaces an expression with `Replacements.add` | by itself |
| changes a statement with `replaced_later`, `removed_later`, `cut_later` or `removed_with_the_last_fix` | by itself (`LaterChange`) |
| renames with `Renaming` | by itself |
| changes a node or a token in place | on its problem, before `found_later` takes it: `problem.rewrites(before, after)`, `problem.removes(before)` or `problem.adds(after)`, with the code as it is written (`Printers.Spite.WrittenCode` prints a node) |
| changes files that its problem isn't told in | adds to `later_rewritings` |

Two settings are for tests. `SPITE_BREAK_THE_WORDS` names a file whose text takes the place of the printed one, like a fix that loses a word. `SPITE_REPORT_THE_WORDS` names a
file to which each such mistake is added while the compile goes on, to try the check on many programs. What the moron sees is in
[style.md](../../documentation/self_healing.md#a-fix-changes-only-the-words-it-says).

### A file is never written without what it held

Before any file is written, by a fix or by the formatter alone, the text it held is read once more and printed without a
fix (`Fixes.tokens_written_again`), and every token that was read must stand in what is printed. So a fault of the reader can never
delete an author's code. A file read before the build stays as it is written and a note says so (`check_a_format`), since the
program still builds. A fix after the build is an error then (`check_nothing_was_dropped`). Not compared are what the formatter
leaves out itself: commas, parentheses, braces, an empty `else`, a closing tag, the `false` of `crash false` and the `: Nothing` of
a function that answers nothing. A file already in the one style prints as it was, and nothing is compared; a file nobody writes
costs nothing. `SPITE_DROP_WHILE_READING` names a word the reader is taken to have dropped, for
`tests/compiling/a_file_is_never_written_without_what_it_held`.

### A fix that breaks the program is taken back

A fix is read back before it is written, but only as text. When the proofs ended without an error and the compile
starts over only for its fixes, the compiler had accepted the whole program, so an error the next compile finds in a
file it fixed is the fix's doing. `Fixes.TextsBeforeTheFixes` therefore keeps what each such file held, what the fixes
wrote and what they said, in `.spite/before_the_fixes`. A next compile that refuses one of those files writes every one
of them back and says so once per file, naming the fix, as an error of the compiler (`FixThatBreaksTheProgram`), and
the command ends there: a fix taken back is not tried again.

- A file that no longer holds what the compiler wrote was changed by its author, so it is left as it is.
- A later round of fixes of an accepted program replaces what was kept: the program before it was accepted too.
- An error that leaves the program right as written (`Problem.runs_as_written`, a function that only answers a member:
  `tests/templates/template_walk`; a local, a parameter or an attribute nothing reads any more:
  `tests/conditions/a_decided_if_leaves_a_local_that_runs`) refuses no fix: the fix stays, and the author removes the rest.
- Fixes written while a file is read, or beside an error, are not taken back: the program was not accepted yet, so an error
  after them may be the author's. Neither are fixes that move a file. What a fix beside an error replaced is still kept, for
  [the next section](#a-test-a-fix-made-needless-is-taken-out); the part `accepted` is there only when the program was accepted. The texts
  of an accepted program stay while a later round fixes something beside an error, so its fixes can still be taken back.

Checked by tests/compiling/a_fix_the_compiler_refuses_is_taken_back.

### A test a fix made needless is taken out

`var small: Tiny? = value % 100` always fits, so [a proof](proofs.md#a-check-of-a-number-that-always-fits-is-taken-out) writes it without its `?`.
The next compile then meets `crash small != null` on a value that is never null, which is an error in code its author wrote so. Here the
compiler made it needless itself. So before it refuses, it looks into what the last fixes replaced
(`Fixes.TextsBeforeTheFixes.has_taken_out`): if they took the `?` from this very declaration, there is no error, and the test goes like
any other that is decided while compiling.

That holds beside a mistake of the author's elsewhere in the program too.

Checked by tests/numbers/a_null_check_of_a_number_that_always_fits and tests/constructors/a_null_check_a_fix_made_needless_beside_a_mistake.

### A compile nobody waits for ends

The compiler you start may be ended alone: by its process id, or because its terminal closes. What it started ends too,
the same way on every system (`Diagnostics.Awaited`). No process has to look after another for it:

- **The first compiler listens at a port of this machine**, one the system chooses, while a compile runs, and gives the compile its number in
  `SPITE_WAITING_COMPILER`. Nobody ever connects there. A compile that can listen at that port itself knows that the first
  one is gone, since the system lets go of a port with its program, and since a started program gets no socket of its starter.
- **A compile server looks for its stop file**, which [the watcher](hot_reload.md#a-compile-server-ends-with-its-program)
  writes, and so does the compile it runs for a full answer, which finds its path in `SPITE_STOP_FILE`. A server that builds a
  start looks at the port too until the start is written: before that no program runs yet.

Both look between two files read, two functions built, two proofs, two passes and two stretches of machine code, twice a
second at most. A step that never ends is not found out this way.

### One compiler runs the restarts

A fix written once a file is read is read back and fixed again in the same compile (`Fixes.fixed_again`): the next pass
works on the tree that was read back to check the written file, so nothing is parsed twice, and no later step has read
the file yet. Every other fix starts the compile over, as a new process with nothing half built.

`Fixes.Restarts` keeps that to one compiler with a program in memory, however many restarts there are:

- **The compiler that was started compiles nothing itself.** Once it knows the command is a compile, it runs the
  compile as its child (`Restarts.compiles_in_a_child`) and every restart after it, one after another, so its exit
  code, its terminal and Ctrl+C stay the caller's, and what it holds while it waits is only its command line, the same
  on every system: nothing in the language unwinds a step, so a compiler that had compiled could not give that memory
  back (mortaro/spite#684). Starting the child costs a small program's compile about a process start. A compiler it
  runs finds a file's path in `SPITE_RESTART_REQUEST` and how many compiles came before it in `SPITE_FIX_RESTARTS`.
  When that compiler needs another start it writes `again` in the file and ends; the first one removes the file and
  runs the next. The file and not an exit code says so, since the program a compile runs may end with any number. A
  compiler that finds no path, or cannot write the file, runs the others itself.
- **What needs no compile is answered before the child starts**: a line that only
  calls a function, an answer of the compile server, a kept build. The child doesn't look again, so why a kept build was
  not taken stays as it was told.
- **It says when a compiler it ran was ended from outside.** A compiler it runs that ends with a code of its own
  (`Restarts.end_with`) writes `ended` in the same file. One that answers anything but 0 without either word was ended
  before it finished (a kill, running out of memory, a crash), so the first one says that in one line and fails, the
  same on every system (#1343).
- **A compile knows how much memory it may take** ([what the user sees](../../documentation/compiler.md#a-compile-leaves-the-computer-its-memory)).
  On Windows the first compiler puts itself in a job, which every program below it joins, and gives the compile the job's
  number in `SPITE_COMPILE_MEMORY`. Where the compile looks whether anyone waits for it, it asks what the system can still promise
  in all, page file included, and moves the job's limit there (`CompileMemory.runs_out`), so between two looks the system holds the
  limit and thirty-two threads that ask at once can't pass it. A compile that ends at the job's limit can't say anything
  itself, so the first one names the most it took, which the job knows. The started program leaves the job. On Linux the
  looks read `/proc/meminfo`, and a compile is the first program the system ends. `MemoryGroups` lowers what was read there to
  the limits of the compile's own control group and of every group above it (`memory.max`, `memory.swap.max`), which is
  how a container is held. Files a group keeps in memory count as free, since the system gives them back. A limit
  that isn't there or can't be read changes nothing.
- **The program is run by the first one.** A compiler it runs that is to start the program writes `run` and the id of the
  compile server in the file and ends (`Restarts.hands_over_the_run`). So nothing a compile built is held while the program
  runs, and the program is the child of the compiler you started.
- **A large test run has several children at once** ([parts](settings_and_plan.md#a-large-test-run-is-compiled-in-parts)). The first child tells `parts`, and each compile after it has a
  request file of its own. Such a compile can also tell `alone`, when it has something to heal, or `crowded`, when the memory ran out.
- **A compile server lets go of what it built first.** A server restarts itself, since it was handed an empty path. A
  fix told after reading the program (`Symbols.starts_over`), after building with mistakes found, or after the proofs
  (`Gathering.starts_over_after_the_fixes`) comes back to `Compiler` as no program, so everything on the way is freed
  before the next compiler starts (#994).

Two places start over from inside a step: a class read for the first time while building, and a file someone edited
during the compile. A compiler run by the first one just ends there; a compile server holds what it built until its
restarts end.

The program a compile runs is handed neither variable (`Restarts.leave_out_of`), and a compile server is handed
an empty path, so a compiler it starts runs its own restarts.

`symbols/repeated_declarations.spite` (`Symbols.RepeatedDeclarations`) finds what repeats and decides where each lands
and whether it can: it needs every file of a root, so the fix runs after `read_the_program`, the first moment every class
the compile will use is read, and before name resolution, which would otherwise read each class's copy. The syntax-tree
layer sees one file at a time, and the after-building layer comes after name resolution has already minted a type for
every copy. What cannot move stays in `SymbolTable.repeated_declarations` for `validators/mapping/repeated_declaration`.

### A file edited during the compile is kept

`Fixes` remembers the text the compile first read of each file it may write, and reads the file again right before writing.
When the text differs, someone edited it meanwhile: the file is left as it is, its `fixed:` lines are not told, and the
compile starts again to read it. The compile server leaves the new text to the next reload instead. When no fix would
change anything in any file, the compile stops and tells each fix as a mistake, so it never restarts into the same fixes.

### A fix rests on no narrowing a proof took back

A fix of a check (`proven_check`, `decided_condition`, `known_if`) rests on what building narrowed, and a later proof
may still take that narrowing back: `narrowings_kept_across_calls` (a call or a write between the check and a read,
a loop's next pass) or a loop's narrowing (`loop_narrowing`, `refuse_undone_loop_proof`). So `fixed_a_check` marks
each such fix, with the renamings and replacements it made (`rests_on_a_narrowing`), and a refusal of those proofs drops every marked fix before it stops
(`a_narrowing_was_taken_back`): the compile fails with those lines as they were, and prints no `fixed:` line for
them. Every other fix is still written by a failing compile, so an error in code a decided test removes goes with it.
`copy_to_narrow` is not marked: it rests on nothing changing the source between the copy and its reads, which is
what those proofs check themselves. A refusal that stops building before the proofs run cannot know, so a fix
marked before it is still written.

Fixes stop at the root's boundary (#719): `FolderMap.is_past_the_root` tells a file outside the namespace the compile
uses as root (the standard library, a loaded package or folder, anything outside the program's folder but the `spite/`
beside it), and `SymbolTable.is_never_rewritten` holds for it, so nothing is fixed, formatted or renamed there and what
has one fix stays the validator's error, as in the library. A file other programs may load too (`FolderMap.is_shared`,
the `spite/` beside the program included) is also never judged by this program's reach (#711):
`KeptCopies.may_change_under` counts every call between the narrowing and the read, and a read through a getter, since
what a call reaches (the classes a `type` hands it, a function value, a drop) depends on the program loading the file
(#809), and `proves_a_check_of_a_proven_value` asks no presence fact (they are this program's), so the copy and the
check stay with no error and a shared file is judged the same whoever loads it.

A `load` nothing names is removed (`validators/mapping/unneeded_load`) by the mentions in `SymbolTable.mentioned_from`;
`Symbols.LoadedMentions` scans every file of every loaded folder nothing read yet before the fix runs, so a name in a
file the program never reaches keeps the load `--validate-unreached` needs for it (#808).

A bare name resolves in the file's own namespace, then `Spite`, then the other roots (#720, `SymbolTable.files_named`);
the program's root is reached only from its own files (`may_reach_into`), so a package's `Function` is never the
program's.

## A refusal names what the program wrote

A crash report holds each call's answer in a hidden local (`reported 1`, `reports.spite`: `held_answer_of`), so
the condition it builds names that local. `Context.reported_texts` keeps what each one holds as the program wrote it,
and a refusal that prints a part of that condition prints it with `Context.written_text_of`, which shows the call
instead of the local (`crash thing.pop().class == Thing`: "'thing.pop()' is a Thing here, ..."). Paths and keys
still print the hidden name, since a second `thing.pop()` is another call. Each function numbers its own hidden locals from 1, and
`Builder.start` empties `reported_texts`, so a body's names never depend on which functions were built before it
([high_representation.md](high_representation.md#a-function-is-built-the-same-whatever-was-built-before-it)).

## Validators

`validators/<level>/<rule>/validator.spite` holds a class `Validator()` whose `check(...)` takes the data the rule
needs. The folder is named after the rule, and the validator holds every word of its error.

Anything that can go wrong hands its state to a validator, which answers fine, fixable or a mistake (D2005,
mortaro/spite#407). The answer is one class for every rule, `validators/answer.spite` (`Validators.Answer`): `fix`
names the fix when one can be done, `mistakes` holds the problems with the rule's words in the order it found them,
and `tell()` stops with each
(D2006). A validator never applies a fix and never does IO: a step that writes, removes, moves, connects or runs git
records what the system answered as a fact (`CommandLine.Attempt`, `Mapping.GitRun`) and hands that, and a file is
read elsewhere and its content handed in: the symbol table reads the markdown each comment links and whether each
linked `.spite` file exists into a `Symbols.LinkedFiles` before a file's rules run, and `ForeignConstants` reads what a C
header declares a function to answer into a `HeaderAnswer` (D2055). A rule that needs what a step can answer (whether two signatures are the same, a
literal, a member kept inline, whether a walk drops an answer) is handed that step (`Values`, `Operators`, `Fitting`,
`Constraints`, `DroppingWalks`, a proof, a pass) or the site it recorded, and asks it itself (D2055).
Every rule answers through `Validators.Answer`, those a fixer asks and those it does not: its `check...` returns the
answer and never stops in place, and the step or entry that called it tells it right after the call (`answer.tell()`),
so the first error told and the list are what they were when a rule stopped where it found the mistake. A rule that
walks while the gathering goes on gathers every mistake into the one answer, in the order it finds them; a rule that
asks another takes its answer (`take`) or returns it. The high entry's `mistake` and `mistake_at` build an answer
with the site's place (`problem_at`), and its `tell` judges what the proofs recorded first, then tells; a building
step or proof tells through `Context.tell(answer)`, which asks the entry.
`validators/mapping/misnamed_path` is an example: its fixer asks it and renames only what it answers fixable
(`symbols/load_reach.spite` is what both read about the loads), and the mapping's entry tells what it answers wrong.

- A rule lives at the earliest level that has the facts it needs, and runs as soon as those facts exist: a file's
  rules run right after the file is parsed, before the next file is read.
- A validator never changes what it is given.
- Each layer reaches its rules through one entry, `validators/<layer>/every_rule.spite`, called the way a pass is
  (D1750): the syntax tree's [`TreeRules`](#a-rule-on-the-tree) per file, name resolution's `check` once the model is resolved, the high
  representation's `check_an_evaluation` and the like as the builder meets each statement, the command line's
  `check` once the program's `Build` settles
  the settings (`take_the_build`), and the mapping's `check` once every mapped class is read (the end of
  `Symbols.run`). The high entry also holds `mistake`, which a rule answers with its own words, and `tell`, which
  judges the sites the proofs have not judged yet before it ends the compile, so the earliest error is the one told;
  the wording helpers the rules share (`article_of`, `is_a_number`, `plain_class_name`,
  `shown_function_name`) sit beside it. A check still
  written inside a step moves behind its layer's entry (mortaro/spite#243).
- A rule is a `check` or `check_...` that receives the data it is about (what the resolver found, the built value,
  the site a proof recorded) and decides: a step never tests the condition and then asks a validator to word it.
  Name resolution hands its rules a `NameResolution.Place`, which finds the function a message names only when one
  is told.
- A proof decides what it proves and hands what breaks it to a validator of its own
  (`validators/high_intermediary_representation/<rule>`), never to a shared one.
- A check no program can reach, a fault of the compiler itself, is a `crash` on a condition named for the fault
  (`expects_its_slots_fresh`, `hands_the_count_it_keeps` and `writes_what_nothing_else_holds` in the lowering,
  `low_intermediary_representation/written_functions`), not a rule with a message.
- `diagnostics/failure.spite` (`Diagnostics.Failure`) ends the compile; only `Validators.Answer.tell`, an entry or a
  proof builds one. A
  command-line rule that stops a run with no compile to tell it in (`--eval`, a compiler not handed its flags)
  prints its `error:` line itself and exits with 1.
- A validator finds the mistake itself (AGENTS.md): it is handed content and decides from it. No caller decides a
  mistake and hands it the kind, the words or a flag to print (D1975).
- The test `tests/programs/compiler_rules_are_validators` of spite_spec reads this source: every
  `validators/**/validator.spite` defines a `check`; no file outside `validators/` and `proofs/` defines a
  `refuse...` or builds a `Diagnostics.Failure`; no file outside `validators/` calls a `.refuse...(`, hands its own
  words to a `.stop(...)` or to a rule's `check...` (a text written in the call), hands a rule's `check...` a symbol
  (the kind of a mistake it named), or (outside `diagnostics/`) prints a `console.error` and exits; inside
  `validators/` no `check...` refuses before it tests anything, none is handed the kind of its mistake (an
  `enum Mistake`, a `Mistake` or `mistake:` parameter) or a `Boolean`, none does IO (`Directory(`, `File(`,
  `Process(`, reading or writing a file, the working directory), none rewrites (`is_fix`, a writer's `..._later(`),
  none stops in place (outside the entries and `answer.spite`, no `Diagnostics.Failure(`, `.stop...(` or `.tell(`:
  it answers, and its caller tells), and no rule words a fault of the compiler; and under `fixes/<layer>/` no function answers a `Boolean` and every
  `fix.spite` acts on a rule's `answer.is_fixable`. It keeps no waiting list: whatever breaks one of these is
  refused. It judges samples
  written for it (a printer, a validator handed a Boolean that does IO and rewrites, a caller handing words, a
  fixer that decides, a rule that stops in place), to show each is refused.
- A file over its file content budget ([the rule](https://github.com/mortaro/spite/blob/master/documentation/style.md#the-file-content-budget))
  is told alone, by `validators/reading/file_content_budget` as soon as the file is parsed: the file is
  then read no further, so no fix or walk meets a tree of any length (D2594). No list or flag excuses a file.
- A file's rules read one `AbstractSyntaxTree.Walk.Walk`: every block, statement and expression of the file with
  its line and function, made once. A message quotes code through `printers/spite`.
- A rule that needs the whole program runs once the program is complete; a rule about one class runs per class,
  and a reload runs only those.
- The message says what the old compiler's message says (the old compiler's diagnostic programs), in this compiler's
  words, and a [test](../../tests/README.md) pins it.

### A rule on the tree

The rules that read a whole file share one type, `TreeRule`, declared by
[tree_rules.spite](../compiler/validators/tree_rules/tree_rules.spite) (D5653, D5654). It finds them in its own folder with
`nested_classes`, so a rule nobody lists still runs, and a class there that doesn't fit the type is an error that names it. A new rule is
one folder with a `validator.spite`, class `Validator`, with three functions:

| Function | Answers |
|---|---|
| `runs_after(): List<Class>` | the rule it follows, [one entry for each run](#how-a-pass-gets-its-place) |
| `should_run(moment): Boolean` | whether this is its moment. It gets nothing else, so which rules a moment has is worked out once |
| `check(being_checked): Validators.Answer` | what is wrong with the file |

The moments are `read` (the file was just read and its fixes are done), `kept` (the cache knows that the file is clean, so only
the rule that reads other files, `comments`, is asked again), `holes` (after building, when the types in a text are known) and `built`
(after that, when the calls in arguments and the names nothing reads are told).

[`Validators.FileBeingChecked`](../compiler/validators/file_being_checked.spite) is what each gets: the walk over the file, the class's
name, the questions the cache records, and what only one moment has, such as the pages that comments link to. `is_clean` turns false when a rule finds something or
hands it on to a later fix (`Validators.Answer.waits`), and then the cache doesn't keep the file as clean.

The errors of a file are told in the order of its rules, and each rule tells its own from top to bottom. Of two errors on one line only the
first is told, so the order also decides which one somebody reads. That's why each rule names the one before it, and a changed
`runs_after` is a change of what the compiler says.

The rules are made anew for each file and let go after it. A rule keeps the walk and the questions it was given, and through them the
symbol table, which has to go when the building is done.

The other rules about a file's text stand elsewhere, since they don't read a whole file's tree:

| Folder | What it holds |
|---|---|
| `validators/reading/` | `spelling`, `syntax`, `markup` and `file_content_budget`, which say whether a file can be read at all. [reading.spite](../compiler/validators/reading/reading.spite) calls each by its name, inside the parser |
| `validators/abstract_syntax_tree/` | rules that a fix or a step asks about one place: a token, a statement, a tag. Two of them, `esoteric_numbers` and `decimal_point`, are asked about all files at once |

### Code the compiler writes is marked

The compiler writes statements and calls of its own: an argument's cast to text, an enum's cast constructors, the lines a
tag, a live block or a brace needs, the accessors of an attribute, the casts to and from `Json` and bytes
([written as Spite text](high_representation.md#a-cast-to-json-or-bytes-is-an-ordinary-function)). Each is marked where it's made
(`is_written_by_the_compiler`, `abstract_syntax_tree/made_code.spite`; a call a desugaring makes has
`is_desugared`), and a copy of the program's own lines inside such code isn't. While a statement or call is built,
`Context.is_in_made_code` is its mark, and a site judged later keeps the mark it was recorded with.

A rule about how a program is written (a loop a template says shorter, a chain of `if`s that is a `switch`, a cast its
place already does, a check that is already proven, an accessor or an operator called by its name, an answer nobody
reads) answers through `EveryRule.mistake_in_the_writing`, or `fix_in_the_writing` when it only fixes, the one place that
asks for the mark, and says nothing about marked code: nobody can change it. A rule about types, access or safety, and
one about a line that does nothing at all, answers through `mistake` and judges marked code like any other.

### A text of one value is taken out where the place wants a text

`"{count}"` is the same as `count` only where a text is wanted. Before anything is built, `AbstractSyntaxTree.SurelyText` lets the fixer take the quotes off a value
that is a text itself, by the way it's declared. All others wait for the builder: `Literals.known_of_a_lone_hole` notes each one with the type
its place wants (`expected`):

- `wanted`: the place takes a `String` or anything printable, so the quotes go.
- `convertible`: the value has a text, but the place takes another class or any class, such as a `Path`, a union or a generic `$held_type`. The
  text stays there. In a `var` without a type, or behind a known text and `+`, the quotes go, since the fix itself makes it a text.
- `kept`: the value may be null, or no `String(from:)` answers a plain `String` for it.

A function built in several copies keeps the strictest answer (mortaro/spite#1412).

### A piece reads nothing before its tag stands

The setter of an attribute that a tag reads writes the value and then calls the pieces that show it (`_live_1()`). A piece
starts by asking whether its tag stands, or whether its block ever ran, and returns if not. So a write that the constructor
does before its tag runs no piece, and the tag itself is a read that `ConstructorPaths` sees in the constructor, in order.
`ConstructorPaths` therefore passes over the functions a tag made while it follows a setter, and follows everything the
author wrote. An attribute without a default can be given by the constructor and shown by a tag further down
(mortaro/spite#1387).

## Printers

`printers/<what>/printer.spite` holds a class `Printer(input)` answering `text(): String`. A printer never writes
a file and never changes its input.

- `printers/spite` prints a tree as Spite: a statement or an expression to quote code in a message, and a whole
  file (`Printer`, with `LineBreaking` for lines over 120 columns) as the one way a file is printed: the
  same tree always prints the same text, with the comments the tree holds (a function's, the class's heading).
  `Fixes.Fixes` writes what it prints ([Fixes](#fixes)); `--inspect=classes` writes its merged classes as
  `printers/final_class` prints them.
- `printers/diagnostics`, `printers/high_intermediary_representation`, `printers/low_intermediary_representation`,
  `printers/machine_code`. `--inspect` with `high-ir`, `low-ir` and `machine-code` writes the two
  representations and the machine code next to the executable, as `<program>.high_ir.txt`, `<program>.low_ir.txt` and
  `<program>.machine_code.txt`.

A text that is an identity (a type's key, an instance's name) is not printing: it belongs to the step that owns it.

### The reports are written piece by piece

`high-ir`, `low-ir` and `machine-code` never hold what they write as one text: `outputs/written_in_pieces.spite` empties the
file, gathers the functions' texts until about 16 MiB wait, appends them joined by line breaks, and appends the rest
at the end. A large program's low representation passes 2 GiB, which no text or Buffer holds, so it is written as it
is printed. The file is the same text the join of every function would be.

### A text is put in order once

The crash map and the digest of the compiler's own sources keep their lines in the order they were added, and are sorted
once before they are written: their files by name, then each file's lines by number, lines on the same number in the order
they came (`text_order.spite`). So a hundred thousand lines cost one sort, not a search and a sorted insert for every line.

## Passes

`<stage>/<name>/pass.spite` is the pass of the folder (a proof's is `proof.spite`); a high pass's and every proof's fits the stage's type, and a low pass's entry class is `<name>.spite`. What several low passes
and low proofs read the same way is a reader at the top of `low_optimization_passes/` (`Operands`, `Flow`,
`BlockEdges`, `Dominance`, `RegisterLives`, `SingletonTests`), not part of any one pass. A unit pass reads one
function or class at a time; a program pass needs the whole program (tree shaking, inlining across classes,
placement of objects that leave their function). Each optimisation and each proof is a pass of its own (D1086,
D1087), and nothing that builds a representation also optimises it.

A pass or a proof is let go of as soon as it has run, with everything it gathered: what a later one needs is on the
program.

### A copy carries every field

A pass that copies a statement, a value or an instruction calls its `copy()`, which carries every field, so a field added
later is copied without anyone writing it. The two then share each list field, so a list the pass writes into gets a
`copy()` of its own (`copied.frames = copied.frames.copy()`). Beside the copy stands only what the copy changes: the
registers inlining moves, the blocks a clone maps, the function a call is redirected to.

### What a copy leaves out

A field a copy must not carry is reset by name right after the copy. Today there is one such place: `replaced_defaults`
evaluates a copy of each first use of a quiet write, only so the defaults run where they used to. That copy must run them
(`skips_the_defaults` is `false`) and hands nothing to foreign code (`foreign_place` is empty), since it is a new object made
for its defaults and not the one that was handed over.

## Proofs

`proofs/<what_it_proves>/proof.spite` proves one fact over the whole built high representation and hands
what breaks it to its validator (D1072). A proof that decides whether code is accepted runs here, after every
function is built and before any optimisation, so what a program may say never depends on how well it is optimised;
a proof that only makes code cheaper records its facts for the passes after it, where those facts exist: on the
high representation as a `Proof`, or on the low representation as a `LowProof` run among the low passes. `proofs.md` lists every proof, the
pass that makes it, and the ones still made inside a step or a pass, with why.

`proofs/proofs.spite` holds the one list and says who runs what of it, so the checks after a swap keep no list of their own:

| Run | What it checks |
|---|---|
| `run` | every proof, in a build |
| `run_after_a_swap` | every proof one at a time (`PausedRun`), so the compile server can stop between two when a file is saved |
| `run_for_a_typed_line` | the proofs registered with `register_for_a_typed_line_too` |

## The program's classes are one listing

`ProgramModel.order` holds every class of a build, the library's among them. A rule that means the program's own classes asks
`Model.ProgramClasses` (`model/program_classes.spite`) and never sorts the library out by itself. Forgetting that was a mistake
made three times: a name the library uses then counted as the program's (mortaro/spite#838).

| Question | Answer |
|---|---|
| `of(program)` | the classes whose file is the program's |
| `attributes_of(model)` | the attributes the program wrote in a class, by the file each is declared in, so those it adds to a class of the library are among them |
| `holds(model)`, `wrote(path)` | whether one class or one file is the program's |
| `path_of(model, attribute)` | the file an attribute is declared in: a class several files write, as `Build` with a program's `spite/build.spite`, has more than one, and a fix or a message about an attribute goes to its own |

A package counts as the program's here. A rule about what the program's author may change asks the folder map too.

## A walk stops where it passed before

A walk that follows names, functions or registers keeps what it passed and stops where it would pass one again,
never after a set number of steps (#581): a set limit drops answers silently. So it ends, since a program holds
finitely many of each. In name resolution, a template's parameter handed on through helpers stops at a helper it is
already in, and the class of a local read from another local stops at a name it read; building, the walkers a known
walk hands its list to stop at a walker they asked already, and a C type renamed by `typedef` in a header stops at a
name it passed (a header renaming in a ring). Before, they stopped after 8, 8, 4 and 16 steps. The copies the
builder makes stop the same way (#601): whether a known list stays as it was follows the helpers it is handed to and
stops at a helper's parameter it is already in, which answers that the list may change; whether a walk drops its
answer stops at a template it is already in; a copy for a constant argument is made once per function and constant
at any depth, and ends because a constant is only read from the program (a name, a number, a list of its classes or
declarations, their counts and lengths, the pieces of a known text), never built from another, so there are
finitely many; a per-type copy calls a function already on its way as written when its types grew since (above).
They stopped after 8 copies or 8 calls before.

Stopping where it is *in* isn't enough: a walk that forgets what it leaves takes every way through a program whose
classes or helpers share the next ones, and the time multiplies with each (mortaro/spite#1354). So a walk remembers its
answers too, once each. Whether a singleton is quiet to make (`untouched_attributes`), whether a constructor only keeps
what it is handed (`replaced_defaults`), whether a known list stays as it was in a helper, whether a walk drops its
answer, and the class a template's parameter gets from a helper are kept until the question they belong to is answered.
A walk whose first "no" ends it keeps the "yes" alone. `singletons_that_hold_the_next_ones_are_each_studied_once`,
`constructors_that_make_the_next_ones_are_each_studied_once` and `a_list_every_helper_hands_on_is_studied_once` never
finished before. One walk still takes every way:
`setup_lists` follows each call of a function that only fills a list, since it writes down what every call adds, in
order; the program would take the same way when it runs.

Measured (#581) building the compiler and the 3 027 spec programs: none of these walks went as far as its old
limit.

Measured (#601) building the compiler and the 3 143 spec programs: copies for a constant go 2 calls deep in the
compiler and 10 in the spec programs, past 8 only in `walk_helper_chain_nine_deep`, whose false `crash` in the ninth
helper is now decided and refused (it ran until then); per-type copies go 6 deep in the compiler and 2 in the spec
programs, and met a function already on their way once in the compiler (`Operators.operator_call`, with types of the
same size, so copied as before) and only in `typed_copies_end_at_a_recursion` in the spec programs; a known list was
handed to a helper 1 998 times in the compiler and 22 in the spec programs, never on to a second helper; the dropped
answer walk followed one template, never a second.

## Memory

- An object lives on the heap and is freed by reference counting (D658); where the proof `objects_in_the_frame`
  records that an object never leaves its function, the pass `object_placement` places it in registers or the frame
  instead. The lowering writes every count:
  - a value is owned (a new object, a call's answer, a text constant, a box) or borrowed (a read of a local, an
    attribute, a list slot, `this`, a singleton);
  - a place that keeps a value (a local, an attribute, a list slot, a function value's receiver, an answer) retains
    a borrowed one and releases what it held before;
  - an owned value nobody keeps (an argument, a receiver, a tested or discarded value) is released after its use;
  - a caller holds what it passes for the whole call, so a function counts only the parameters it assigns again
    (and every parameter of a step of frame work); the caller counts an argument or a receiver read from
    a place the call may assign, and lets it go after the call (`high_intermediary_representation/assignments.spite`,
    recorded by the high pass `call_assignments`, answers what a call may assign, following every call to the end);
  - every block releases its locals when it ends or returns; a local declared from an attribute or a list slot
    that nothing after it in its block can write holds it uncounted;
  - `_release` frees an object whose count reaches zero through its class's `_free_<class>`: `dispose_foreign_resources()` first, then
    a list's items, the attributes that hold objects, and a buffer's bytes. A class whose links can hold a structure
    as deep as itself (`lowering/deep_links.spite`) is freed onto a pending list, its `_free_<class>` calling
    `_free_onto_<class>` and `_free_the_pending` (`lowering/pending_frees.spite`).
    A class linked only to its own kind, whose freeing nobody sees, is freed by `_free_the_tree_<class>` instead (`lowering/turned_trees.spite`)
    ([Freeing a deep structure takes no stack per level](optimizations.md#freeing-a-deep-structure-takes-no-stack-per-level)).
  - a cycle no proven form frees is freed by a count that knows it: the holder of a store that can close a cycle
    is a suspect, and trial deletion from the suspects runs at drop points and at the end
    ([A cycle is freed by a count that knows it](optimizations.md#a-cycle-is-freed-by-a-count-that-knows-it)).
- A `Buffer`'s room is sized by the compiler (D659): a buffer proven never to grow keeps its bytes inside the
  value that holds it, exactly `size` of them; every other buffer keeps a heap block that grows.
- A class whose only memory is a room of at most 8 bytes, and nothing else, is a number: its value travels in a
  register (`Integer`, `Boolean`, ...), and its room is materialised in the frame when its bytes are read.

### A drop carries its place

Every `_release`, retain and `free` the lowering writes carries a `LowIntermediaryRepresentation.DropSite`
(mortaro/spite#692): the line of the statement it is written for, the name it drops (a local, a parameter, an
attribute, or `a made <class>` for a temporary) and why it happens there: the end of its scope, the function
returning, an overwrite, a hidden name, the last use, or a proof (D2595's cleared closing slot, D755's back reference,
D2690's held-back owner, a cycle suspect or drop point). `Counting` makes them (`drop_site`) and `emit` gives any left
without one a plain one; `Freeing` names the attribute its holder lets go, at the attribute's line. A pass that turns a
drop into others hands the site on (`released_in_place` to `_free_by_class` and `_cycle_let_go`), and one that proves a
drop away records it on the function's `proven_drops` (`object_placement` for the frame and registers, the lowering for
an unreached holder and a value handed uncounted to its keeper). A function `unreached_functions` leaves out or
`identical_functions` folds into another keeps its own sites on the program's `left_out_functions`, so a constructor
inlined everywhere, or a class whose free function another class's replaced, still lists its drops at their lines. `--inspect=low-ir` prints each as `| site: ...` and each proven
one as `proven, no drop written: ...`. The sites are read only by that printer: no pass decides anything from them, so the program built is the
same with or without them. So a build that does not write the low representation leaves them out (`LoweringSettings.keeps_the_drop_places`):
the compiler's own build held a million of them with their texts (mortaro/spite#684).

### The list let go at exit

A singleton and a reflection object each have a slot of state (`singleton.<class>`, `singleton.<kind>:<name>`): the
object, the next slot on the list, whether it is made, its `dispose_foreign_resources()` or let-go function and the thread making it.
The thread that wins the claim on a slot (a compare-exchange of its state) makes the object and pushes the slot on
the list the program lets go of at exit, newest first. Two threads can each be making a different one at the same
moment, so the push is a compare-exchange on the list's head that reads the head again and retries when another
push came between, instead of a plain store that would lose one of them.

The program's own singletons go first (`_let_go_the_programs`, one walk over the list from its newest slot), then the
rest of the list: a development build makes singletons of the library that a release build has no use for, and their
turns must not move the program's (mortaro/spite#1217). Both walks go newest first, but a singleton goes before every
singleton it uses on its way out (`exit_order.spite`): the ones it holds, and the singletons the `dispose_foreign_resources()` of the singleton itself or of any class it
holds reaches, through attribute types, generic arguments and union members, and through every function those
`dispose_foreign_resources()` calls call (`Waits.singletons_reached_from`). A singleton that holds no class with a `dispose_foreign_resources()` runs nothing as it
goes, so it uses none. A function value may be any function that flows into its place, so what is only reached through one
is a guess: it gives way when the other singleton uses this one by name (`ExitOrder.reads_of`). What only a crash's report
calls counts for nothing, since the program stops there. Without the three every program for Linux stood in a circle:
every list may tell a function, closing a library changes a dictionary, and a dictionary may crash. At its turn a slot is marked as going (state 4), and
`_let_go_before_<slot>` (`exit_turns.spite`) first walks the list from its newest slot and lets go of each made slot
that uses it, the same way and before its own users, so their order is the order they were made in and never the order
the compiler met them in. After that walk it frees the objects in circles that the users held (`_cycle_collect_at_exit`), since
their `dispose_foreign_resources()` calls may still need the singleton that goes next (mortaro/spite#1614); a walk starts again at the newest slot when a `dispose_foreign_resources()` made one; a slot already let go keeps a null object, and the loop passes over it when it reaches it. A slot that
is going is not let go again, so singletons that use each other stop there: the newest goes last, and the other's
fetch of it halts with the circle named (`Singletons.used_after_its_turn`). A singleton holds the others it uses in
attributes, so the use is mostly a call, not a fetch: each function of a singleton in such a circle, other than its
constructor and `dispose_foreign_resources()`, starts by reading its slot's turn (`Singletons.halt_once_let_go`), and a call after its
turn halts the same way, before reading an attribute already let go. Which singletons stand in a circle is asked only
for the classes whose functions are being lowered, so a save or a typed line asks for one class, not for the whole
program (`Lowering.note_the_exit_circles`).

### Work a condition needs runs where the condition reaches it

Building a value can need statements before it (a temporary that holds a call's answer once, an object literal's
fields): the builder keeps them pending and writes them before the statement that reads the value. The right side
of `and` and `or` is reached only when the left does not decide, so its work cannot be written before the whole
condition: that would run a call the program skips (`shown and maybe_true()` asks `maybe_true` when `shown` is
false) and read a temporary on a path where it was never set. When the right side needs work, the builder holds
the answer in a `Boolean` local set to the left side and writes the right side's work, then the assignment of its
answer, in an `if` that runs only when the left side did not decide. A `while` whose condition has work holds its
answer the same way: a `Boolean` local starts true, and each round of the loop does the work, sets the local to the
condition and runs the body in an `if` on it. The work is written once, so its temporaries live and die within a round
and a fact a proof records on a value holds for every round that value is reached by.

### The left side runs first

What a value needs before it is written in front of the whole statement, so a call left inside the expression runs after
it: `told("one") == asked("two")` asked `two` first when `asked` may answer null (mortaro/spite#2155). The builder holds
the side on the left in a local in front of that work, whatever the operator is. It is decided in one place
(`building/locals_in_front.spite`), which asks `building/what_runs.spite` what each value does:

- **Work written while the right side is built or fitted** (`held_before_the_work`): an `and` with work of its own, a
  comparison or a sum inside it, a number that becomes an enum. The side on the left is held when it calls something, or
  when it reads an attribute or an item and the work calls something that may write it.
- **A comparison where a side may be null** (`held_beside`, `held_when_it_runs`): the answer is an `and` of what is there
  and what is equal, so a call in it would be skipped beside a null. Each side that calls something is held, the left
  one first.

A number or a text written in the code, a local, `this`, and an attribute beside a side that calls nothing stay where they
are, so an ordinary comparison gets no local. The holes of a text and the value a function is called on ask the same
place: an earlier hole is held when a later one has work, and `stepped().shown(number)` holds the answer of `stepped()`
when `number` has to become an enum first. A step of a chain is never held: in `lamps.filter_active().among_size([5, 7])`
the list is made before the first item, and each item goes through both steps before the next one starts.

### A fold keeps the calls it was asked of

A read worked out while compiling (`thing.pop().class` is `Thing`, `count().attributes` is empty) answers without
the value it was asked of. When that value calls (`reads_without_a_call` is false), the builder keeps it as pending
work (`Operators.run_what_a_fold_drops`), so the call runs once, where the condition reaches it, and the answer is
still the folded one. A value that only reads folds with nothing kept.

## Singletons that make each other

mortaro/spite#1791. A singleton that reaches itself while it is being made stops the program, and the message names the
way back to it ("singleton 'A' binds 'B', which binds 'A'"). The compiler looks for that way once for every singleton,
at the code that would stop (`Waits.circle_of`). Which singletons one singleton makes is worked out once and kept
(`singletons_made_once`). Working it out again at every step took more than ten minutes for a program with some
thousand classes.
