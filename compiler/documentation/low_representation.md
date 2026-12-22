# The low representation

The high representation still talks about lists and objects. A processor knows neither: it has registers, memory and jumps.
The lowering writes every function again in those words, but for no processor in particular.

`spite --release --low-ir` writes it to `.spite/build/<name>.low_ir.txt`. This is the loop of `sum_price()` from
[the page before](high_representation.md), with the fields after each line left out. `rN` is a register, of which there
are as many as needed:

    block 1
      r4 = r2 less r3, signed true
      if r4 jump to block 2, else to block 3
    block 2
      r8 = r2 multiply r7, bits_64 signed true
      r9 = r6 add r8, bits_64 signed false
      r10 = bits_64 at r9 + 0, signed true
      r11 = bits_32 at r10 + 16, signed true, in Shop.Item.price
      r1 = r1 add r11, bits_32 signed true
      check that it fits, at line 500
      r2 = r2 add r12, bits_32 signed true
      jump to block 1

A block runs from its first line to its last, and only its last line leads to another block. The item's address is the start of the list
plus eight bytes for each item before it, and `price` sits 16 bytes into the item. The sum is followed by the check that it
fits; adding one to the index is not, since a proof showed that it always does. The three lines that set `r3`, `r6` and `r7`
are not in the loop at all: a pass moved them in front of it.

## The lowering decides nothing

Where an object lives, whether a count is needed, which function takes a lock: a proof or a pass decided all of that and
wrote it on the high program. The lowering reads it and writes instructions. A decision that would be the same on every
processor never waits for the generator.

An instruction does one job. An addition that must fit is two instructions, the `Arithmetic` and the `Check` right behind it,
with nothing in between ([a checked operation](architecture.md#a-checked-operation-is-two-instructions)).

The lowering also writes functions that no program contains: the letting go of an object of each class, the pool of
threads, the loop that runs waiting work, the handler of a fault.

## A function's lowering writes only its own unit

Lowering one function writes a `LoweredUnit` and never the program: its instructions, its data under labels of its own, and
the functions made only for it. Things the program needs once, such as a text or the maker of a singleton, are asked for by
name. `UnitJoin` then joins the units in the order the functions were built, gives the labels their final numbers, and
leaves out what an earlier unit brought already. The makers of singletons are lowered last, each once.

A unit names the classes it makes and tests rather than numbering them: an `Allocate` and a `Constant` holding a class id
carry the class's key, and so does each class word in the unit's data, with a 0 in place of the number. `UnitJoin` gives
each its number from the layout. A unit's code is then the same whichever classes the program numbered first, which a
unit kept for another program needs (#869).

So the result does not depend on the order in which functions were lowered.

## A value of two words

A few values are two registers wide: today a number or enum that may be null, which is the value and whether there is one.
It is always the same pair. A parameter takes two registers, a call answers in two, a `return` gives two, and in memory it is
16 bytes with the second word behind the first. Every pass treats the pair as two plain registers, so none has to know
what it is. `lowering/two_word_values.spite` is the only place that loads and stores one.

## The passes after it

The [low passes](architecture.md#the-low-passes-in-order) rewrite these instructions: they inline small functions, move work out
of loops, drop what is never read. When the last one is done, the compiler makes sure that no call names a function nobody
wrote, and stops if one does, since that is a fault of its own.

## Where to look

| What | In `compiler/compiler/low_intermediary_representation/` |
|---|---|
| the walk over the program | `lowering/lowering.spite` |
| one function: the big `switch` over values and statements | `lowering/function_lowering.spite` |
| one concern each: calls, counting, conversions, singletons | `lowering/` |
| the instructions, a file each | `instructions/`, `vector/` |
| a function, a block, the program | `low_function.spite`, `low_block.spite`, `lowered_program.spite` |
| a function's unit | `lowered_unit.spite`, `lowering/unit_join.spite` |

---

Next: [optimisations](optimizations.md), the passes over both representations.
