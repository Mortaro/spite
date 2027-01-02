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
