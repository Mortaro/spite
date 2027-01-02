# Work taken over from sessions that stopped

Each part below was begun by a session that can't go on. You take over **one** part, the one your start text names. Read `how_to_work.md` first.

For every part:

- Base your branch on `landing_54` (`git fetch origin landing_54`). Compiler: `spite-update` gets the newest release.
- Where an older pull request is named, fetch it (`git fetch origin pull/N/head`) and merge it into your branch first, so its commits and their authors stay. Settle the conflicts by what `landing_54` does now. Then open your own pull request and write "continues #N" in it. Don't push to the old branch.
- Read the old text and the last comment of the old pull request. Don't take its claims over: run its tests.
- **Finish the smallest part that is worth publishing, prove it, write `Ready:`, and end.** What is left goes under "Left", with what you learned. A half that is proven is worth more than a whole that isn't.
- From landing 53 on a pass has one list `runs_after(): List<Class>` with an entry for each run, and `no_other_turn(): String`. The text of pull request 2158 holds a script for older branches. A high proof has its class in `high_optimization_passes/proving/`.

## desugared_forms: mortaro/spite#1603, continues #2144

The test that counts what later stages ask about a form is done and small: bring it up to date first (the count may only go down). Then one form, `switch`: a class of its own in `desugaring/typed/`, its tests, and the questions of later stages about it gone. One form, no second.

## kept_answers: mortaro/spite#1609, continues #2082

Kept today: one answer of a function of the entry class, for whole numbers. The reviewer asked for more than fits in one pull request. Do this much: **one answer for each input, up to a fixed number of inputs, for functions of any singleton of the program**, still only with whole numbers, `Boolean`s and enum values. Nothing may be kept for a function whose work is cheaper than the lookup. Look at D5847 (a call with few inputs becomes a table): what it covers needs nothing here. Objects as input stay under "Left".

## kept_short_texts: mortaro/spite#2101, continues #2107

The proof and the 16 bytes in the pointer form are written. Missing is what makes it worth it: a store of at most 15 bytes writes the bytes, and a read compares or makes the text in the frame. Do those two, then measure. If a program gets slower or larger without gaining, narrow the proof to where it gains (D5797) before you give up.

## small_numbers: mortaro/spite#1118, continues #2111

Attributes are done. Bring it up to date, with landing 53's rows in their slot (#90, #92) in mind: a smaller attribute changes the width of a row, and rows now also hold decimals. Measure again, and write `Ready:`. Items of a list stay under "Left" unless the first part is ready.

## merged_changes: mortaro/spite#1340

Nothing is written yet. Much of it may exist: look first at what bands do today with lists filled, whole sums and flags (`compiler/documentation/optimizations.md`, the headings with "band", and landing 53's "items a loop writes in bands"). Write into the pull request which boxes are done already, with the test that shows each. Then take **one** open box, the smallest: "add it if it isn't there yet" merges without doubles, in the order of the list.

## whole_items: mortaro/spite#2076

Nothing is written yet. One proof (every list of the class gets its room before it is filled) and the limit that asks it. The issue's boxes are the plan. Landing 53 changed how rows hold objects and lists (D5854, D5855): read those first, the limit may stand in another place now.

## other_files_refuse_nothing: mortaro/spite#2187 and #2188

Two correct programs that are refused only because of what other, unrelated files of the same program hold. Both stand complete in the issues; `--inspect=high-ir` with the released compiler shows a lot before any build. Look for what makes a file's answer depend on the rest of the program, and repair that rather than the two examples. For #2187: reading `is_resumable` or `class.is_singleton` probably changes what is known about calls, or when it is asked. Landing 53 added "a call no name shows ends what a condition proved" (#2162): none of the 13 refusals of `a_call_no_name_shows_ends_what_a_condition_proved` may get through after your repair. For #2188: which classes the walk of `console.print` is built for. One commit for each.

## started_programs_end: mortaro/spite#2030

The reload tests on Linux leave programs and compile servers running. Your machine is a Linux machine, so you see it yourself: count the processes before and after `spite --test=Tests.Reloading`. Find first whether stopping a started program ends it or only the shell around it. Pull request 2125 (not joined yet) gives `Process` ways to stop a program: read it, don't wait for it. A server that nobody can use any more must end by itself. Stop programs only by their number, never by a name pattern.

## large_builds: mortaro/spite#1521, continues #2132

Little is written yet: read the old pull request's text. The program is one of the public repository mortaro/slop (`audio_check`). Measure first, with numbers in the pull request: the compiler's memory at each stage and the number of low functions and instructions before and after each pass that copies code. Then repair the one place that grows most, for programs of any kind (D5722: no memory handling by hand in the compiler's source, no setting). Landing 52's numbers for all tests as one program stand on #1709: 2.5 GB after the functions are built, 3.5 to 3.7 GB while the copies are written, 4.3 to 5.2 GB and rising while the reflection is filled in. They probably share the cause. Keep a limit on memory for every run.

## numbers_alike: mortaro/spite#2184, continues #2185

`3 == 3` is false when one number is an Integer, the other a Long, and both are typed `Number`. The code is written and has never been built. Build it, correct it, prove it. Look first at `lowering/number_worths.spite`: the choice between two addresses, the narrow loads, and a development build that is split into units. Equality must be exact (Long beside Double above 2^53 too), never stop the program, and cost nothing more where both numbers have the same class. The code for mixed classes stands once in a program and only in a program that can need it. The text says the rule now also covers any `type` or union that holds numbers: keep that only if a test shows that such values compared by worth before, or else leave those as they are. Merge `landing_54` (the decision row needs a free number there: write D-next). Topics: numbers, types, lists, dictionaries, optimizing, unions, in both modes.

## small_builds: mortaro/spite#2192 (#1135 has gone to `fast_starts` below)

Landings wait for this: nearly 5,000 tests build a program of a few lines each. Measure first (box 1) and put the table into the pull request. Then take what costs most, one cause in one pull request, and end when the first is proven: the next landing wants it. A build that finds nothing changed is the simplest win for people; work done for parts of the library that the program never reaches is probably the largest for the tests. Session "no work at all" (#2140 to #2142) works beside you on passes that find nothing: read its branch before you touch the same pass. #1135's open boxes ask for the second start of a large program; measure them once with your result and say what is left. Compiling must stay right with a cache that is empty, filled, older or half written.

## described_classes: mortaro/spite#1709, continues its last comments

(18:15 UTC-3: handed to `described_again` below. If you were started as `described_classes` and there is a branch of it on GitHub already, write `Stopped: taken over` and end.)

All tests as one release program need more than 6 GB. The last measurement stands on the issue: 2.5 GB after the functions are built, 3.5 to 3.7 GB while the copies are written (`BackReferences`), 4.3 to 5.2 GB and rising while the reflection is filled in (`fill_the_reflection`: facts, reach of function values). Take the reflection first: what is kept for each class or function that could be worked out when it is asked for, or kept once. Session "large builds" (#1521) works on passes that copy code: leave those. D5722: no memory handling by hand in the compiler's source and no setting; if plain code holds too much, the compiler has to get better at it. Every run under a memory limit.

## same_union: mortaro/spite#2201 (#2202 has gone to `singleton_type` below)

A small one. Read the issue, then `compiler/compiler/fixes/after_late_reading/repeated_declaration/fix.spite` and `compiler/compiler/symbols/repeated_declarations.spite` on `landing_54`: mortaro/spite#2196 changed both today. Two unions are the same when their members mean the same classes, also when one is written shorter, so compare what the names find and not their text. Near tests: `unions`, `types`, `enums`, and `programs` for `compiler_rules_are_validators` (a fix holds no question of its own).

Then mortaro/spite#2202, in a pull request of its own: a fix that decides by a name where it must decide by the class. The place being written is known after building (`fixes/after_building/singleton_use`), so ask there which class the written object is of. The last step is the compiler's own source: build it with your compiler and commit what it heals, in a commit of its own that holds nothing else.

## compiler_calls: mortaro/spite#1959, then #1698, continues pull request 2176

Its session stands still. Make your branch from `claude/...` of #2176 (`gh pr view 2176 --json headRefName`), merge `landing_54`, and go on from its text: only the command line reads the environment, and every other part is told by its call. Decisions: D5690, D5692, D5693, D5695 (one function for each flag, `run(hot_reload)`, hot reload on by default). Near tests: `settings` and `plan` tests in `compiling`, `programs`, `reloading`. #1698 only when #1959 is Ready, in a pull request of its own.

## both_systems: mortaro/spite#1579

Tests about something that Linux has too but that run on Windows only. Read the rule first ("A test about one system" in tests/README.md): a feature of one system keeps its `fallback` with its reason, general behaviour runs on both. Make the list of what is left today, sort it into the two groups in the pull request, and move the general ones, a topic at a time. A general test that then fails on Linux has found a fault: repair it if it is small, else leave the test in and name it under "Found" with its smallest program.

## two_refusals: mortaro/spite#2209

The compiler stops with its own crash report after the first refusal, when a second function holds another one. Base: `landing_54`. The issue has the program. Begin with the question which value is read by name and not found at `context.spite` (`class_of`): a refused expression should leave something that the rest of the building can ask for its class, as other refusals do (look how the builder goes on after `unknown_member`). Repair it there, not with a check at the one place that stops. Then try ten other pairs of refusals in two functions (an unknown function, a value that may be null, a wrong argument, a missing attribute, each after the other) and add those that stop it to the test. Near tests: conditions, unions, missing_values, classes.

## singleton_type: mortaro/spite#2202

A singleton held in a `var` becomes `uses` by its type, not by a search for writes to its name. D5864 is the rule: a singleton without constructor arguments is always `uses`, and assigning it is refused; one with arguments is `uses` unless this very attribute is assigned; `Score?` stays `var`. Write D5864's row (D5864, no other number). Today `Validators.TreeRules.SingletonUse.check_a_variable` asks `assigns_a_member(attribute.name)` of every file, so a write to any other class's member of that name keeps the `var`. The place being written is known after building (`fixes/after_building/singleton_use`; pull request 2182, in `landing_55`, moved its parts, so base your branch on `landing_55`). The last step is the compiler's own source: 24 files still say `var program = Program()`; build the compiler with your change and commit what it heals in a commit of its own that holds nothing else. Near tests: `singletons`, `classes`, `attributes`, and `programs` for `compiler_rules_are_validators`.

## described_again: mortaro/spite#1709

What stands under `described_classes` above is your part. Base: `landing_54`.

## fast_starts: mortaro/spite#1135

Three boxes are open, and all of them are measurements first: a second start with nothing changed, a start after one changed file, and that the writing beside the program costs it nothing. Use the compiler itself as the large program, and the public repository mortaro/slop if it builds. Put the table into the pull request. Then take the largest cause that it shows, one in one pull request. The session `small_builds` (#2192, pull request 2200) works on what a small program reads and builds: read its branch first and leave its causes to it. No compiler stays in memory after its program ends (D5239). Base: `landing_54`. Near tests: `caching` if there is such a topic, `reloading`, `settings`, `programs`.
