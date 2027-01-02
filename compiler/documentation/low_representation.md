# The low representation

The high representation still talks about lists and objects. A processor knows neither: it has registers, memory and jumps.
The lowering writes every function again in those words, but for no processor in particular.

`spite --release --inspect=low-ir` writes it to `.spite/build/<name>.low_ir.txt`. This is the loop of `sum_price()` from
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
each its number from the layout. In the data it writes only [the word's two bytes](optimizations.md#a-class-word-takes-two-bytes),
since the six after them may hold attributes, such as the length of a text. A unit's code is then the same whichever classes the program numbered first, which a
unit kept for another program needs (#869).

So the result does not depend on the order in which functions were lowered.

The functions are lowered and joined a thousand at a time (mortaro/spite#684). A unit holds its own copy of every text
until it is joined, so lowering all functions first kept millions of equal texts at the moment a build holds the most.

A function made only for another one, such as the entry that C calls or the start of parallel work, is named for its maker and
counted there: `_called_from_c_Shop.open$0`. A version lowered after the units, such as the one without the lock
(`Shop.open$unguarded`), has no unit and counts from its own start: `_called_from_c_Shop.open$unguarded$apart$0`. A number counted over
the whole program would change with every other function, and a reload would write such an entry again each time.

### What the program holds is looked up

Whether the program has a function already is asked for every function that is made once, and a large program holds sixty thousand. So each join first
notes the names of what the program holds (`LoweredProgram.note_the_lowered`), and the question looks there. It walks only the few functions added since.
The question itself writes nothing, because it is also asked while a function is lowered, and that may write only its own unit.

## Equal texts are one text

An instruction carries texts: the attribute a load reads (`Order.total`), the function a call names, the place a check
stands in. Each is composed where it is lowered, so a program holds the same few thousand texts millions of times.
`UnitJoin` hands every one of them through `SharedTexts`, which answers the first text of the same content, and the
copies are freed with the unit. Later passes copy the instruction, not its texts.

## A value of two words

A few values are two registers wide: a number or enum that may be null, which is the value and whether there is one,
and a union that holds a number (below), which is the value and its class. `FunctionLowering.travels_as_two_words` is
the only place that decides which types do, and `Meanings.second_word_of` says what the second word means. A parameter
takes two registers, a call answers in two, a `return` gives two, and in memory it is 16 bytes with the second word
behind the first. Every pass treats the pair as two plain registers, so none has to know what it is.
`lowering/two_word_values.spite` is the only place that loads and stores one.

## A number in a union is two words

A union with a number, `Boolean` or `Rune` member carries its class: word 0 is the number's bits or the object's
pointer, word 1 the number's class id, or 0 when word 0 is a pointer. Both 0 is null. A `String` in such a union is
always its pointer, so a short text kept inside its value is made a heap text there. A union with a walked name
among its members, and a `type`, stay one word.

- `Lowered.holds_a_class` marks such a value. `TwoWordValues.in_its_form` gives every value of such a type its two
  words as `lower_value` answers it: a value with a second word keeps it, a single word is a pointer read from a place.
- `TwoWordValues.pointer_test` is the only test of whether word 0 is counted. `Counting` asks it through
  `state.class_words`, the class word of each register holding word 0, so every retain and release of such a value is
  skipped for a number. A `Float` or `Double` goes in and out through a word of the frame, so its register stays a
  decimal one and word 0 an integer one.
- `TwoWordValues.class_of` answers word 1, or the class word of the object when word 1 is 0; `.class`, a class test, a
  `switch` and a call through the union read it there.
- `FunctionLowering.is_a_pointer` stops the compiler on such a type, so a place that would use word 0 as a pointer
  cannot be missed. A place in memory asks `may_point` instead. An attribute and a list item hold both words (below),
  and so does a dictionary value, which the library keeps in a list. Any other place, such as a value handed to a
  `type`, holds one word, so `TwoWordValues.for_a_place` makes the number its small object there, and a read from
  there is a pointer. A union that is null becomes the object that shows as `null` where the `type` takes no null, as any
  other missing value does.
- The object of a call through a `type` keeps both words: the call asks `class_of` for the filler, so comparing two
  numbers held in a union makes no object (`Conversions.lowered_receiver`).
- A development build stops a release whose object holds no count, which is what a number taken for a pointer would
  be ([development builds](development_builds.md#a-number-is-never-counted)).

Checked by `tests/numbers/a_number_in_a_union_allocates_nothing` and, for copies, reflection, Json, `switch` and calls into C, by
`tests/strings/a_number_in_a_union_answers_as_before_everywhere` and `tests/strings/a_number_in_a_union_goes_into_c`.

## An attribute of two words

An attribute of such a union has a second 8-byte place for the class word, beside its value: `Layout.class_word_offsets`,
which `Layout.class_word_offset_of` answers (-1 for an attribute of one word). Packed layouts take it after the
attributes, as they take a nullable number's presence; a movable layout keeps it as the `+` place of the attribute in
the manifest. Every read loads both words (`Values.load_attribute_in`), every store writes both
(`TwoWordValues.store_the_class_word`), and every place that lets go of the old value loads its class word first
(`note_the_old_class_word`), so the release, the free of the holder, a free left pending and the cycle walk skip a
number. Clearing a place clears both.

Two stores are not one, so a reader on another thread could see the new word 0 beside the old class word and follow a
number as an address. That cannot happen to an attribute: what runs at once never shares an object one of them changes,
and a singleton a `ForeignCallback` reaches takes its lock for such an attribute, because neither the steady nor the
atomic form accepts a union attribute (`SingletonForms.stays_the_same`, `is_a_plain_slot`). Nothing about it is
decided per program. A default made at its first read (`store_the_first`) claims its place with one compare-exchange,
so it is only ever an object, never such a union, and the lowering stops if that changes.

## A short text attribute of two words

A `String` attribute that [the proof `short_texts_in_their_object`](proofs.md#a-short-text-kept-in-an-attribute-lies-inside-its-object)
found takes 16 bytes: word 0 where its pointer is and, right behind it, a second word, `Layout.text_word_offsets`, which
`Layout.text_word_offset_of` answers (-1 for every other attribute). A declared layout puts it after the pointer, a
packed one places the two words together at a multiple of 16. `--inspect=high-ir` names each slot
(`short text slot: Class.name: 16+24`).

The two words hold one of two forms, told apart by the lowest bit of word 0, which a pointer never has:

- **the pointer form**: word 0 is the text's pointer and word 1 is 0. Every store the lowering doesn't know as a
  plain store, a constructor's first store, a default, a static object and a clear writes this form, and it is
  always right.
- **the short form**: the lowest byte of word 0 is the length times two plus one, and the 15 bytes after it,
  the rest of word 0 and all of word 1, hold the text's bytes. `Statements.store_an_attribute` writes it when the
  text given has at most 15 bytes (`store_a_short_text`): it copies the bytes, and lets go of the text if the
  store owned it. A longer text is stored in the pointer form, as before.

A read (`Values.load_attribute_in`) tests the bit, and for the short form makes the text in a room of the frame
(`TwoWordValues.open_a_short_text`, `TextJoins.framed_text_from`): the 120 bytes of [a text in the
frame](optimizations.md#a-short-text-that-never-leaves-its-function-lives-in-the-frame), marked 2, which nobody lets
go. That is right because the proof lets no read be kept. Every place that lets go of the old word (a store, a
clear, freeing the object) first makes a short form into the empty constant text, which is never freed
(`TwoWordValues.clean_a_short_text`). A copy reads and stores, so it writes the short form again. A movable layout,
which only a build that reloads has, gives no second word, and the proof finds nothing there anyway.

## A list item of two words

A list of such a union keeps 16 bytes an item, the class word at +8: `Meanings.item_size_in` answers it from
`UnionModel.carries_its_class`, for the library's `_item_size`, the lowering's item address, the free of the items,
the cycle walk and the compile-time run alike. A list of a union of objects only stays at 8. `read_value` and a
steady read load both words, `TwoWordValues.write_an_item` loads the old pair, retains the new value, writes both
words and lets go of the old one, and `forget_value` clears both. Freeing the items, leaving them on the pending list
and holding the last one load each class word first, so a number is never let go. Items are written by one thread at
a time for the same reason attributes are: a band that changes an item changes only its own, and a list another
thread reads is not changed meanwhile.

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
| what a stop in a band needs to name its callers | `lowering/starter_notes.spite` |
| a parent kept by a held child of it | `lowering/family_writing.spite`, what a store asks in `lowering/family_places.spite`, the look that starts nearby in `lowering/nearby_looks.spite` |
| the instructions, a file each | `instructions/`, `vector/` |
| a function, a block, the program | `low_function.spite`, `low_block.spite`, `lowered_program.spite` |
| a function's unit | `lowered_unit.spite`, `lowering/unit_join.spite` |

---

Next: [optimisations](optimizations.md), the passes over both representations.
