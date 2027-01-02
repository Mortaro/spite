# Which technique helps which program

No optimisation helps every program, and none has to. Spite's compiler keeps a collection of techniques. It looks at
what your program does, finds the cases it knows, and applies to each the technique that was made for it. You write
plain code and choose nothing.

This page is for people who want to know what helps when. Each line is one case, with what it gained in the program
it was measured with. How a technique works, and when it doesn't apply, stands on the page it links to.

> The two times of a line come from the same program and the same machine, before and after. Newer lines count work instead, such as
> jumps or allocations, because a count is the same on every machine. The lines were measured on
> different days with different programs, so don't compare one line with another, and don't expect the same gain in
> your program. Newer lines count instructions instead, which come out the same on every machine.

## Where objects and lists lie

| What the program does | Technique | Measured |
|---|---|---|
| a list is filled with new objects and read back | [A list's objects sit inside its storage](optimizations.md#a-lists-objects-sit-inside-its-storage) | 64 ms to 39 ms |
| a list of lists of objects or of lists, each row made, filled and appended | [A list held only by another list lies in its slot](optimizations.md#a-list-held-only-by-another-list-lies-in-its-slot) | allocations for 1,000 rows of two objects: 4,000 to 2,000; of one list of numbers: 4,000 to 3,000 |
| objects of numbers in a list, each walk reads one or two of their attributes | [A list's objects sit in one array per attribute](optimizations.md#a-lists-objects-sit-in-one-array-per-attribute) | 6.6 ms to 4.4 ms |
| a list of objects, each walked with `attributes.each` | [An item handed to a function that only reads it](optimizations.md#an-item-handed-to-a-function-that-only-reads-it) | 1,000 objects: 1,011 allocations to 1 |
| a list whose length is known, used in one function | [A local list of known size lives in the frame](optimizations.md#a-local-list-of-known-size-lives-in-the-frame) | 695 ms to 98 ms |
| an object that never leaves the function that makes it | [Objects that never leave their function live in registers or the frame](optimizations.md#objects-that-never-leave-their-function-live-in-registers-or-the-frame) | 753 ms to 530 ms |
| many objects let go in any order, then a loop makes many new ones that are linked to each other | [Scattered free memory is grouped while a loop fills it with objects that stay](optimizations.md#scattered-free-memory-is-grouped-while-a-loop-fills-it-with-objects-that-stay) | each walk 80 ms to 5.5 ms, making them once 82 ms to 156 ms |
| the same object made from constants again and again | [An object made from constants alone is made once](optimizations.md#an-object-made-from-constants-alone-is-made-once) | 1,000 allocations to none |
| a constructor that replaces what the attributes start with | [Defaults the constructor replaces are never made](optimizations.md#defaults-the-constructor-replaces-are-never-made) | 3.1 s to 1.5 s |
| a tree of objects with two links or more to their own kind is let go | [A tree nobody sees freed is turned into a chain](optimizations.md#a-tree-nobody-sees-freed-is-turned-into-a-chain) | 491.7 to 244.1 million instructions |
| a part of a buffer or a text that is only read | [A part that is only read is read where it stands](optimizations.md#a-part-that-is-only-read-is-read-where-it-stands) | 400 parts: 453 allocations to none |
| a buffer or a text put together from pieces of one length | [A loop that adds pieces sets their room aside](optimizations.md#a-loop-that-adds-pieces-sets-their-room-aside) | 5000 joined pieces: 632 to 579 thousand instructions, and no room left over |

## Counting who holds an object

| What the program does | Technique | Measured |
|---|---|---|
| a loop that takes an item and only reads it | [A name holding an item or an attribute is not counted](optimizations.md#a-name-holding-an-item-or-an-attribute-is-not-counted) | 866 ms to 517 ms |
| an attribute handed to a function that can't change it | [An attribute a call cannot assign is passed without counting](optimizations.md#an-attribute-a-call-cannot-assign-is-passed-without-counting) | 0.35 s to 0.22 s |
| an item written back to the place it came from | [Storing an object into a list counts it only when it changes the slot](optimizations.md#storing-an-object-into-a-list-counts-it-only-when-it-changes-the-slot) | 0.36 s to 0.23 s |
| an attribute that is only ever given items of a list the same object holds | [An attribute that only holds an item of its holder's list is not counted](optimizations.md#an-attribute-that-only-holds-an-item-of-its-holders-list-is-not-counted) | not timed: no count and no first object, also when other lists let items go |
| a name in a loop that holds an object nothing replaces, or sometimes another one | [A local that sometimes holds such an object counts only the others](optimizations.md#a-local-that-sometimes-holds-such-an-object-counts-only-the-others) | not timed: one count up and one down fewer in each pass that holds the first |
| an object taken and let go with nothing in between | [A count taken and let go with nothing between is never taken](optimizations.md#a-count-taken-and-let-go-with-nothing-between-is-never-taken) | 0.77 s to 0.12 s |

## Lists used in a special way

| What the program does | Technique | Measured |
|---|---|---|
| a list whose smallest item is taken again and again | [A list used as a priority queue is kept as a heap](optimizations.md#a-list-used-as-a-priority-queue-is-kept-as-a-heap) | 648 ms to 71 ms |

## Loops and arithmetic

| What the program does | Technique | Measured |
|---|---|---|
| a pure function called in a loop with a few different whole numbers, `Boolean`s or enum values | [A pure function of few inputs becomes a table of its answers](optimizations.md#a-pure-function-of-few-inputs-becomes-a-table-of-its-answers) | 175 ms to 1 ms |
| a loop that asks the same yes or no question for each item | [A question the loop cannot change is asked before it](optimizations.md#a-question-the-loop-cannot-change-is-asked-before-it) | 2 jumps for each item to 1 |
| a loop that asks the same function with the same whole numbers, and writes what it reads now and then | [A function asked often keeps its answers](optimizations.md#a-function-asked-often-keeps-its-answers) | 1,000 asks over 20,000 items, a write every 100: 260.9 to 3.8 million instructions; the same loop that hands the list over as an argument is left alone, the same bytes |
| a loop of a few rounds around another one, which asks for the round | [A loop around another loop](optimizations.md#a-loop-around-another-loop) | no question for each item, in three loops |
| a function that looks up a fixed place of a table | [A constant table is read while compiling](optimizations.md#a-constant-table-is-read-while-compiling) | 4 loads and 1 test to a number |
| a table filled once with values known while compiling | [What a function knows is followed through all its paths](optimizations.md#what-a-function-knows-is-followed-through-all-its-paths) | 90 ms to 27 ms |
| a function handed to `each`, `map` and the like | [A call given a known closure gets its own copy of the callee](optimizations.md#a-call-given-a-known-closure-gets-its-own-copy-of-the-callee) | 60 ms to 21 ms |
| a division and a remainder of the same two numbers | [A division and a remainder of the same two numbers are one division](optimizations.md#a-division-and-a-remainder-of-the-same-two-numbers-are-one-division) | 56.9 ms to 29.0 ms |
| one of two functions called through a value | [A call through one of two functions tests which it is](optimizations.md#a-call-through-one-of-two-functions-tests-which-it-is) | 1.85 s to 1.18 s |
| a small loop that runs very often | [A small hot loop begins on a cache line](optimizations.md#a-small-hot-loop-begins-on-a-cache-line) | 378 ms to 325 ms |
| an `if`, an `else` or a checked sum whose code ahead is short | [A jump ahead takes two bytes when it lands near](optimizations.md#a-jump-ahead-takes-two-bytes-when-it-lands-near) | the compiler built by itself: 122.0 MB to 120.8 MB of code |
| a running total in a long function | [A value takes a register only in the loops that use it](optimizations.md#a-value-takes-a-register-only-in-the-loops-that-use-it), [how deep a block lies](optimizations.md#how-deep-a-block-lies-is-how-many-loops-hold-it) | 2.02 to 0.02 million writes to memory |
| two neighbouring decimals of an object computed the same way, with a test between | [Two neighbouring numbers stay side by side between blocks](optimizations.md#two-neighbouring-numbers-stay-side-by-side-between-blocks) | a contact solver: 112,780 to 104,012 instructions |
| a product of two or three lists read at the same place | [A second list in a counted loop is tested before the loop](optimizations.md#a-second-list-in-a-counted-loop-is-tested-before-the-loop) | 93.7 to 79.1 million instructions |
| two totals of decimals that came from a file or from bytes | [A decimal total is tested while it runs in lanes](optimizations.md#a-decimal-total-is-tested-while-it-runs-in-lanes) | 34.2 to 13.8 million instructions |
| a total of whole numbers on a processor without AVX2 | [A processor without AVX2 runs four at a time](optimizations.md#a-processor-without-avx2-runs-four-at-a-time) | 10.1 to 6.1 million instructions |
| bytes or short numbers turned, masked or compared, and written to another list | [Numbers of one and two bytes are written in lanes](optimizations.md#numbers-of-one-and-two-bytes-are-written-in-lanes) | 42.2 to 2.9 million instructions |
| a run of bytes repeated from earlier in the same buffer, one byte at a time | [Bytes written at a place one by one are copied in one block](optimizations.md#bytes-written-at-a-place-one-by-one-are-copied-in-one-block) | 34.1 to 2.2 million instructions |
| a text put together only to compare it | [An interpolation only compared is compared in place](optimizations.md#an-interpolation-only-compared-is-compared-in-place) | 0.69 s to 0.26 s |
| more calls and loops want a copy than a budget allows | [The hottest code gets the budgets first](optimizations.md#the-hottest-code-gets-the-budgets-first) | 1 call left in the innermost loop, now 0 |
| a sum that is checked, made again from the same numbers | [A sum that was checked is not checked again](optimizations.md#a-sum-that-was-checked-is-not-checked-again) | Base64 of 50 MB: 1171 to 970 million instructions |
| a number checked to fit a `Byte` or an `UnsignedShort` | [A number between 0 and a bound is asked once](optimizations.md#a-number-between-0-and-a-bound-is-asked-once) | 3 million `to_half_precision`: 218 to 188 million instructions |

## Many threads

| What the program does | Technique | Measured |
|---|---|---|
| many threads, each in a loop that calls one singleton | [A counted loop of calls to one singleton takes its lock once](optimizations.md#a-counted-loop-of-calls-to-one-singleton-takes-its-lock-once) | 136 ms to 6.7 ms |
| many threads that mostly read a singleton and rarely change it | [A function that changes nothing shares its singleton's lock](optimizations.md#a-function-that-changes-nothing-shares-its-singletons-lock) | 2.23 s to 0.18 s |
| a loop on several threads that asks a singleton again and again | [A singleton is made on first use, by a function of its own](optimizations.md#a-singleton-is-made-on-first-use-by-a-function-of-its-own) | 0.53 s to 0.016 s |
| two calls in a row that each change an object of their own | [Calls in a row that write apart run at once](optimizations.md#calls-in-a-row-that-write-apart-run-at-once) | 1.18 s to 0.70 s on 3 processors |
| two calls in a row whose work depends on a number known only while running | [A size known only while the program runs is asked for first](optimizations.md#a-size-known-only-while-the-program-runs-is-asked-for-first) | 1.21 s to 0.72 s on 3 processors |
| a loop over a list whose objects are of two classes | [A loop over objects of different classes runs in bands](optimizations.md#a-loop-over-objects-of-different-classes-runs-in-bands) | 1.05 s to 0.37 s on 3 processors |
| a `filter` whose question takes long | [A heavy filter runs in bands](optimizations.md#a-heavy-filter-runs-in-bands) | 1.06 s to 0.37 s on 3 processors |

## Good in one case, bad in another

These taught us the most. Each is a win where it fits and a loss elsewhere, which is why the compiler has to find the
case first.

| Technique | Where it wins | Where it loses |
|---|---|---|
| whole objects stored in the list instead of beside it | a list read many times: 64 ms to 39 ms | a list of large items, filled once and read once: 3.2 ms to 4.4 ms, because growing it moves more. So [only small items lie whole](optimizations.md#an-item-with-a-part-lies-whole-only-while-it-is-small) |
| freed memory sorted at every free, so that new objects lie together | a million objects made from scattered free memory, then walked: up to 35 times as long without it | the compiler itself: 8 % slower, because every object that is freed paid for the sorting |
| a kept last answer | a function asked again with the same input | two heavy calls in a row with different constants: keeping would write the entry object and stop [the calls from running at once](optimizations.md#independent-calls-in-a-row-run-at-once), so a function asked only with constants that all differ keeps nothing |

The second one was built for every program first, and taken out again. What it taught:

- **Pay where the gain is.** Now only a loop that makes many linked objects [asks for the
  sorting](optimizations.md#scattered-free-memory-is-grouped-while-a-loop-fills-it-with-objects-that-stay), once. Freeing costs what it
  always did.
- **The case alone is not enough.** Sorting 1.3 million free blocks for 90000 new objects took 140 ms and saved 6 ms a walk.
  So the loop has to use at least half of the free blocks.
- **Ask who pays it back.** A list of new objects needed five walks to earn the sorting, and a program that never walked its list got
  8 % slower. A chain earns it with its first walk. So only chains ask.

### Short text inside a 16-byte `String`, measured before it was built

Holding a text of up to 15 bytes inside the `String` value itself (mortaro/spite#394) saves the allocation of every short text
that is stored, answered or passed on. It costs a test of the form at every read of a text's length or bytes, and a second
word wherever a text is passed or kept. Measured on 2027-01-01 with the compiler of 2027-01-01-1313, `--validate-unreached`
of a hello program:

| What was counted | Number |
|---|---|
| time of the check | 0.58 s |
| texts freed from the heap | 957,815 |
| of them 15 bytes or shorter, which the form would not allocate | 602,265 (63 %) |
| what one such allocation costs: a short text kept in a list against one in the frame, ten million times | 0.153 s against 0.104 s, 5 ns each |
| what the form would save | 602,265 times 5 ns: 3 ms, 0.5 % of the check |
| reads of a text's bytes through `_byte_at`, `_long_at` and `_unsigned_long_at`, counted in a development build, which calls what a release build has inline | 55,957,438 |
| calls of `String.equals`, in the same build | 10,007,986 |

So a check at each read costs more than the form saves: even if the test of the form left every loop and took one cycle, the
20 to 30 million calls that read a text pay about 7 to 10 ms for 3 ms saved. The reads of `length`, the second word of every
text passed or stored, and a test that guesses wrong for a mix of short and long texts come on top. On the workbench's check
(3.0 s) half of the 3,021,720 texts freed from the heap were short (1,553,871), and 785,075 more lived in the frame already.

What it taught: an allocation is cheap here, and the compiler reads its texts far more often than it makes them. The form
pays only for texts that are made and kept many times and seldom read, so it would have to be found as such a case.

**The case: many objects that each keep a short text they were given.** A million objects in a list, each with a name
`"id{code}"` of 3 to 5 bytes, made ten times and read once each by a comparison, with the same compiler:

| How the name is kept | Time, middle of six | Live after making them | Allocations per round |
|---|---|---|---|
| as a text, as today | 0.83 s | 89.2 MB | 1,000,016 |
| its 16 bytes in the object, the text made in the frame first: what the form would do | 0.41 s | 33.6 MB | 14 |
| its 16 bytes in the object, no text made at all | 0.08 s | 32.0 MB | 14 |

Half the time and a third of the memory: a kept text costs 42 ns here, where one let go at once cost 5 ns, because a
million live blocks are freed one by one and read from all over memory. So it wins clearly for this case.

**Recognising it while compiling.** No length is known while compiling (a join tests its own at run time), so the room in
the object has to hold both forms, and its store tests the length once. Reads of such an attribute have to test the form
too; every other text stays as it is. The compiler can find the attribute, since it sees every store and read of it in the
program: an attribute of type `String` whose every read only reads, compares, looks up or hands the text to a call that keeps
nothing (the rule a text in the frame follows), in a program where no function keeps a text's `Buffer`. Such a read needs
no text of its own. One read that keeps the text (puts it into a list, answers it) would make a text at every read, so it
leaves the attribute alone. `tests/counting/.programs/kept_names` counts all three: the case, the attribute whose name is
handed on, and the case with names longer than 15 bytes.

## What a technique needs before it joins

1. **A case the compiler can recognise.** It goes by what the program does, never by the name of a class.
2. **No price for the others.** The search happens while compiling. A program without the case runs exactly as before.
3. **The same results.** Only time and memory may change.
4. **Two programs that prove it:** one where the technique is used and wins, one that looks similar and is left alone.

The complete collection, with every rule and exception, is in [Optimisations](optimizations.md). How the compiler lays
out a class is in [Secret shapes](secret_shapes.md).
