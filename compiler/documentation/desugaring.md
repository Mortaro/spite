# Forms that become plain Spite

A short form is a shorter way to write something Spite can already say. The compiler turns it into the longer code early, and no later
stage needs to know that the short form was there. This page lists every form the compiler still treats specially, and says which of
them could become plain Spite too.

## What the lists count

"After building" is every stage that reads the finished program: `proofs/`, `high_optimization_passes/`,
`low_intermediary_representation/`, `low_optimization_passes/`, `generators/` and `outputs/`. A number like 15 / 29 means that 29 lines in 15 files
there ask about the form. They were counted on 31 December 2026 with the words in the last table, so anyone can count again.
0 is the goal: a form that nothing after building knows.

## Forms that are plain Spite already

These have a class that writes the plain form. Where a later stage still asks, the plain form exists and only the question is left to remove.

| Form | Its plain form | Written by | After building | Who still asks, and why |
|---|---|---|---|---|
| a tag | calls that make and place objects | `abstract_syntax_tree/markup/` | 5 / 20 | passes that find an object by its tag name, and `--final-classes` |
| a getter, a setter, `equals`, `copy`, `deep_copy` nobody wrote | the function, written out | `symbols/written/members.spite` | 4 / 6 | proofs that let a made member do what a written one may not |
| an enum from a text or a number | a chain of `if` | `symbols/written/enum_conversions.spite` | 0 / 0 | |
| `"a {x}"` | `"a ".sum(String(x))` | `text_templates.spite` | 15 / 29 | passes that make joins faster. They [read the shape](architecture.md#a-join-is-read-from-its-shape), so a hand-written sum gains the same |
| `fallback` | an `if` that notes and returns | `fallbacks.spite` | 15 / 18 | most know the call to `Spite.Asserts.failed`; three files ask for marks that only a `fallback` gets |
| `shout("a", "b")` for `...words` | `shout(["a", "b"])` | `variadic_calls.spite` | 0 / 0 | |
| an argument its parameter casts | `show(String(index))` | `argument_casts.spite` | 0 / 0 | |
| `map`, `map_with_index`, `sum_by`, `filter_file` | a member of the list, one for each answer | `list_forms.spite` | 4 / 5 | two proofs know `sum_by` by name |
| an object cast to or from `Json` | a function on `Json` | `json/` | 0 / 0 | |
| an object cast to or from `Buffer` | a function | `bytes_writing.spite`, `bytes_reading.spite` | 0 / 0 | |

## Forms that plain Spite can say

These are still built by hand in `high_intermediary_representation/building/`. Each could be a class of its own.

| Form | Its plain form | Where | After building |
|---|---|---|---|
| `switch` | `if` and `else if` over a local that holds the value | `switches.spite` | 3 / 5 |
| `items[index]`, `ages["Ana"]` | `items.get_at(index)`, `ages.get_at("Ana")` | `collections.spite` | 3 / 13 |
| `items[index] = x` | `items.set_at(index, x)` | `collections.spite`, `assignments.spite` | counted above |
| `a + b` for objects | `a.sum(b)` | `operators.spite` | 3 / 3, only to print it |
| `a == b` for objects | `a.equals(b)` | `operators.spite`, `equality.spite` | 0 / 0 |
| `[a, b]`, `{"k": a}` | `List<T>()` and an `append` for each item | `literals.spite`, `gathered_list` | 0 / 0 |
| `sort_by_name()` and other names with a member in them | a function that takes the member, or one written out for it | `templates.spite`, `walked_lists.spite` | 5 / 5 |
| a call with a wrapper around it | a function that calls the wrapper | `wrappers.spite`, `wrappings.spite` | 13 / 25 |
| a value shown through a `type` that several classes fit | an `if` for each class, when the program can name them all | `wider_parameters.spite`, `fitting.spite` | 107 / 297 |
| an object shown as text through a `type` | a member with `return String(this)` | `text_bridges.spite` | 0 / 0 |
| a class behind a `type` that can't be watched | an empty member | `watched_writes.spite` | 0 / 0 |
| a list's or buffer's room growing before a write | a function of `List`, `Buffer` and `String` that doubles the room, in the library | `room_forms.spite` | 10 / 16 |

What a class for them must keep is the words of the errors: `switch` is judged for a missing case, and an index for a missing
item, by the code that was written.

## Forms that plain Spite can't say

| Form | Where | After building | The reason |
|---|---|---|---|
| `crash` | `crashes.spite`, `reports.spite` | 8 / 15 | nothing in Spite ends the program except `crash`. Its test could be an `if`, but the proofs take the condition as true from there on, and that needs a mark |
| `x == null`, `if x` | `null_tests.spite`, `maybe_comparisons.spite` | 67 / 109 | it is the smallest question about a `T?`; there is nothing simpler to write |
| `x.class == Dog` | `type_tests.spite` | 55 / 87 | the same, for the class of a value |
| a union cast to `Json` | `default_conversions.spite` | 0 / 0 | the function belongs to the library, and [a file of the library can't name the program's classes](high_representation.md#what-stays-built-by-hand) |
| `$answer()` in `make_X` | `making.spite` | 0 / 0 | it makes an object of a `type`, which has no constructor |
| the object inside `copy()` | `copying.spite` | 2 / 2 | it is made without its constructor |
| the table of a `deep_copy()` | `copying.spite` | counted above | a copy may meet the same object again, of any class; a table of any class has no type |
| `equals` of a class that can reach itself | `equality.spite` | 2 / 2 | the guard remembers the comparisons under way, by the address of both objects |
| the defaults a constructor runs first | `declarations.spite`, `replaced_declarations.spite` | 39 / 108 | a block that runs before the parameters are there is no function anyone can call |
| a singleton and its `uses` | `used_singletons.spite` | 45 / 64 | "the one object of this class" has no longer form |
| `f == g` for two function values | `function_comparers.spite` | 1 / 1 | which function a value holds, and for which object, can't be read in Spite |
| values read and written by reflection, and those a reload fills in | `reflection.spite`, `writers.spite`, `fills.spite` | 10 / 13 | which attributes there are is known only when every class is built |
| a call to a C function | `call_declarations/`, `foreign_crossing.spite` | 67 / 121 | registers and raw addresses |
| a value kept as another type at a `var`, a `return` or an item | `fitting.spite` | 111 / 258 | putting a `T` where a `T?` or a `type` is wanted changes no value, [so there is no call to write](high_representation.md#what-the-builder-still-fits). Where a class declares a conversion, plain Spite can say it |

`1..5` is not in the lists: the parser writes `Range(1, 5)` itself. Neither are `+=` and `++`, since those are fixes that
change your file.

## A question that belongs to no form

`is_written_by_the_compiler` is asked in 13 files after building, on 15 lines, 8 of the files in `proofs/`. It asks who wrote a function, so
a function you write by hand can be treated differently from the same one written by the compiler. Each of those lines needs a look when
its form gets its class.

## The words that were counted

They are extended regular expressions for `git grep -E`, asked in the six folders above.

| Form | Words |
|---|---|
| tags | `TreeNames\(`, `places_what_was_passed`, `may_drop_what_was_passed`, `passes_to`, `is_proven_placed`, `placed_steps` |
| made members | `is_a_written_member` |
| text templates | `is_a_join`, `TextJoins\(`, `string_sum` |
| `fallback` | `asserts_failed`, `is_a_decided_fallback`, `tests_one_part`, `leaves_unless` |
| `crash` | `crashes_unless` |
| list forms | `sum_by`, `map_by` |
| `switch` | `case_written`, `switch_line` |
| index reads | `index_path`, `index_hint`, `missing_key` |
| operators | `WrittenOperation` |
| wrappers | `_declared_`, `_described_`, `_cannot_call`, `Wrappers` |
| walks | `type_walk_of`, `walk_copy`, `walked_lists` |
| function values compared | `function_comparer` |
| values through a `type` | `ShapeCall`, `ThroughShape` |
| null tests, class tests | `PresenceTest`, `Membership` |
| `copy` and its table | `_copy_of_this`, `_deep_copy` |
| the guard of `equals` | `_equals_unguarded` |
| defaults | `is_its_defaults`, `runs_only_its_defaults`, `rest_after_the_defaults`, `defaults_blocks_of`, `\.defaults\b` |
| singletons | `is_singleton` |
| rooms, fills | `_reserve"`, `_make_room_for`, `_fill_` |
| C calls, kept values | `ForeignCall`, `Values.Conversion\b` |

---

Next: [how the high representation is built](high_representation.md).
