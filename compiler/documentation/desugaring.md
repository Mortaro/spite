# Forms that become plain Spite

A short form is a shorter way to write something Spite can already say. The compiler turns it into the longer code early, and no later
stage needs to know that the short form was there. So the first question about a new form is: can plain Spite say it? Then it is a class
in `compiler/compiler/desugaring/`.

This page shows how such a class looks, and then lists every form the compiler treats specially, with those that have no class yet.

## The folder

Each form is one class, and its file is named after it. `desugaring.spite` finds the classes by their folder, so a new one is
registered nowhere. The folder is handed to a function, because `Written.nested_classes` written out also walks every other folder of that
name (D704). Every class answers the same three questions:

```gdscript piece
func takes(met: Desugaring.MetForm): Boolean {
    return met.kind == 'fallback'
}

func runs_after(): List<Class> {
    return [FallbackParts]
}

func desugar(met: Desugaring.MetForm) {
    met.plain = plain_form_of(met.written)
}
```

`takes` says which form is the class's own, `desugar` writes the plain form, and `runs_after` names the last class that writes this
form, [one entry for each run](architecture.md#how-a-pass-gets-its-place).

### The written half

`written/` works on a whole file, before anything is known about types. Each class changes the file's tree. Nothing of it reaches the
file on disk.

A file passes through at two moments. When it is `'read'`, its tags become calls. Once the rules have looked at it, it is `'checked'`,
and the members nobody wrote are added.

### The typed half

`typed/` works while a function is built, since these plain forms depend on types. The builder is the walk: when it meets a short form,
it hands it to `Desugaring.desugar`, and builds the plain form that comes back.
[The typed desugar](high_representation.md#the-typed-desugar) shows each written form beside its plain one. A generic function is built once for each
type, and each time gets a plain form of its own.

A copy for a type is desugaring too ([D5836](../../decisions/DECISIONS.md)): plain Spite with the types filled in, so that no later step asks
whether it is in a copy. It is not a class yet. `high_intermediary_representation/building/typed_copies.spite` and the walks make the copies,
and the builder then answers questions differently inside one: `typed_copy`, `walk_copy_or_empty` and `bound_parameter` are asked on
more than a hundred lines of `building/`. A class for it would be handed the function and the types, and answer the copy in `made`, as
the classes for `Json` already answer a function for a type. [The words that were counted](#the-words-that-were-counted) keep what
is asked about copies after building from growing.

### The order

A class writes only plain Spite, or forms that a class after it takes. So it always ends. A `fallback` with several parts becomes
several with one part, and only then is each of them an `if`. The first class that takes a form gets it.

The order follows from `runs_after` ([running_order.spite](../compiler/running_order.spite)), and where that says nothing, from how the folder is read: files by name, then
folders by name. Classes that wait for each other stop the compiler, with their names.

A class may write its own form again for something smaller: a list of lists becomes `Json` by turning each inner list into `Json`.

### What a class is handed

`Desugaring.MetFile` holds a file's tree, and `Desugaring.MetForm` one form: what was written, the types it met, and room for the plain
form. The class itself keeps nothing, because one object of it serves the whole compile, and a form may stand inside another. A class that
collects lines while it writes makes a `Writer` for each form.

### Adding a class

1. Write the class in `written/` or `typed/`. A typed form also gets a word in the `Kind` of `met_form.spite`, and the builder hands it over.
2. Take away what built the form by hand, and what later stages ask about it.
3. Add the written and the plain form to `tests/compiling/`, and the class to the test of the order.
4. [Build the tests' programs with the old and the new compiler](workbench.md#compare-what-two-compilers-build). A program that differs needs a reason.

## See the plain forms

`--inspect=desugared-classes` writes each file of the written half as it is after its tags, its conversions and its members. For the typed half
it writes `plain_forms.txt` in the same folder, with each written form of the program beside its plain one:

```text
TextTemplates: Shop.shown, line 22
"{count} of {item.name}"
is written as
"".sum(Spite.String(count)).sum(" of ").sum(item.name)
```

Its first lines name the classes in their order. A function made for a type, as for `Json`, is shown whole, with the type that its `Converted` or `Answer` stands
for. Forms inside the library are left out.

The tests in `tests/compiling/` hold such a text for every class, and one for the order.

## What the lists below count

"After building" is every stage that reads the finished program: `proofs/`, `high_optimization_passes/`,
`low_intermediary_representation/`, `low_optimization_passes/`, `generators/` and `outputs/`. A number like 15 / 29 means that 29 lines in 15 files
there ask about the form. They were counted on 1 January 2027 with the words in the last table, so anyone can count again.
0 is the goal: a form that nothing after building knows.

## Forms with a class

What each class writes is plain Spite. Where a later stage still asks, the plain form exists and only the question is left to remove.

| Form | Its plain form | Written by | After building | Who still asks, and why |
|---|---|---|---|---|
| a tag | calls that make and place objects | `written/tags/` | 5 / 20 | passes that find an object by its tag name, and `--inspect=classes` |
| a getter, a setter, `equals`, `copy`, `deep_copy` nobody wrote | the function, written out | `written/members.spite` | 4 / 6 | proofs that let a made member do what a written one may not |
| an enum from a text or a number | a chain of `if` | `written/enum_conversions.spite` | 0 / 0 | |
| `"a {x}"` | `"a ".sum(String(x))` | `typed/text_templates.spite` | 15 / 29 | passes that make joins faster. They [read the shape](architecture.md#a-join-is-read-from-its-shape), so a hand-written sum gains the same |
| `var label = "a"` in a class | `attributes["label"].value = "a"`, a line [at the start of each constructor](high_representation.md#a-default-is-a-write-to-its-storage) | `typed/attribute_defaults.spite` | counted with the block below | passes that leave out a default the constructor replaces |
| `fallback` | an `if` that notes and returns | `typed/fallback_parts.spite`, `typed/fallbacks.spite` | 15 / 18 | most know the call to `Spite.Asserts.failed`; three files ask for marks that only a `fallback` gets |
| `shout("a", "b")` for `...words` | `shout(["a", "b"])` | `typed/variadic_calls.spite` | 0 / 0 | |
| a value that its place casts: an argument, a `var`, an assignment, a `return`, an item | `show(String(index))`, `return String(index)` | `typed/casts.spite` | 0 / 0 | |
| `map`, `map_with_index`, `sum_by`, `filter_file` | a member of the list, one for each answer | `typed/list_forms.spite` | 4 / 5 | two proofs know `sum_by` by name |
| an object cast to or from `Json` | a function on `Json` | `typed/json_writing/`, `typed/json_or_null.spite`, `typed/json_reading/` | 0 / 0 | |
| an object cast to or from `Buffer` | a function | `typed/bytes_writing/`, `typed/bytes_reading/` | 0 / 0 | |

## Forms without a class that plain Spite can say

These are still built by hand in `high_intermediary_representation/building/`. Each could be a class of its own.

| Form | Its plain form | Where | After building |
|---|---|---|---|
| `switch` | `if` and `else if` over a local that holds the value | `switches.spite` | 1 / 1, a proof whose fix rewrites the file |
| `[a, b]`, `{"k": a}` | `List<T>()` and an `append` for each item | `literals.spite`, `gathered_list` | 0 / 0 |
| `sort_by_name()` and other names with a member in them | a function that takes the member, or one written out for it | `templates.spite`, `walked_lists.spite` | 5 / 5 |
| a call with a wrapper around it | a function that calls the wrapper | `wrappers.spite`, `wrappings.spite` | 1 / 2, a proof that reads the wrapper's body too |
| a value shown through a `type` that several classes fit | an `if` for each class, when the program can name them all | `wider_parameters.spite`, `fitting.spite` | 108 / 298 |
| an object shown as text through a `type` | a member with `return String(this)` | `text_bridges.spite` | 0 / 0 |
| a class behind a `type` that can't be watched | an empty member | `watched_writes.spite` | 0 / 0 |
| a list's or buffer's room growing before a write | a function of `List`, `Buffer` and `String` that doubles the room, in the library | `room_forms.spite` | 10 / 16, all by the name of the function |

What a class for them must keep is the words of the errors: `switch` is judged for a missing case by the code that was written.
Each `if` that a `switch` builds keeps the case and the line it came from, and only for one error: the builder names the case when a
path of it ends without a `return`. After building, an `if` of a `switch` is an `if` like any other, with one exception:
`fitted_checks` leaves a local alone that a `switch` tests. Its fix takes the `?` off the declaration, and a `Null:` case can't
stand on a plain number, so the file it writes would not compile. That is a question about what was written, asked to write the
file, like an error.

## Forms that plain Spite can't say

| Form | Where | After building | The reason |
|---|---|---|---|
| `crash` | `crashes.spite`, `reports.spite` | 8 / 15 | nothing in Spite ends the program except `crash`. Its test could be an `if`, but the proofs take the condition as true from there on, and that needs a mark |
| `items[index]`, `items[index] = x`, `a + b` and `a == b` for objects | `collections.spite`, `assignments.spite`, `operators.spite`, `equality.spite` | 3 / 3, only to print a sum | the operator is the only way to write these calls: `items.get_at(index)` [is corrected to `items[index]`](../../documentation/functions_and_operators.md#every-operator-is-a-function) |
| `x == null`, `if x` | `null_tests.spite`, `maybe_comparisons.spite` | 67 / 109 | it is the smallest question about a `T?`; there is nothing simpler to write |
| `x.class == Dog` | `type_tests.spite` | 55 / 87 | the same, for the class of a value |
| a union cast to `Json` | `default_conversions.spite` | 0 / 0 | the function belongs to the library, and [a file of the library can't name the program's classes](high_representation.md#what-stays-built-by-hand) |
| `$answer()` in `make_X` | `making.spite` | 0 / 0 | it makes an object of a `type`, which has no constructor |
| the object inside `copy()` | `copying.spite` | 2 / 2 | it is made without its constructor |
| the table of a `deep_copy()` | `copying.spite` | counted above | a copy may meet the same object again, of any class; a table of any class has no type |
| `equals` of a class that can reach itself | `equality.spite` | 2 / 2 | the guard remembers the comparisons under way, by the address of both objects |
| the block of defaults a constructor starts with | `builder.spite`, `default_order.spite` | 40 / 109 | its lines are plain, but they run before the parameters are there: a parameter may have the name of an attribute that a default reads |
| a singleton and its `uses` | `used_singletons.spite` | 45 / 64 | "the one object of this class" has no longer form |
| `f == g` for two function values | `function_comparers.spite` | 1 / 1 | which function a value holds, and for which object, can't be read in Spite |
| values read and written by reflection, and those a reload fills in | `reflection.spite`, `writers.spite`, `fills.spite` | 10 / 13 | which attributes there are is known only when every class is built |
| a call to a C function | `call_declarations/`, `foreign_crossing.spite` | 67 / 121 | registers and raw addresses |
| a value kept as another type at a `var`, a `return` or an item | `fitting.spite` | 111 / 261 | putting a `T` where a `T?` or a `type` is wanted changes no value, [so there is no call to write](high_representation.md#what-the-builder-still-fits). Where a class declares a conversion, `typed/casts.spite` writes it |

`1..5` is not in the lists: the parser writes `Range(1, 5)` itself. Neither are `+=` and `++`, since those are fixes that
change your file.

## A question that belongs to no form

`is_written_by_the_compiler` is asked in 13 files after building, on 16 lines, 8 of the files in `proofs/`. It asks who wrote a function, so
a function you write by hand can be treated differently from the same one written by the compiler. Each of those lines needs a look when
its form gets its class.

## The words that were counted

They are extended regular expressions for `git grep -E`, asked in the six folders above. The last column is the count at most: the test
`test_nothing_after_building_asks_more_than_its_list` counts again and fails when a form is asked about more often. So the numbers
can only go down, and whoever takes a question away lowers its number here.

| Form | Words | At most, after building |
|---|---|---|
| tags | `TreeNames\(`, `places_what_was_passed`, `may_drop_what_was_passed`, `passes_to`, `is_proven_placed`, `placed_steps` | 5 / 21 |
| made members | `is_a_written_member` | 4 / 6 |
| text templates | `is_a_join`, `TextJoins\(`, `string_sum` | 15 / 29 |
| `fallback` | `asserts_failed`, `is_a_decided_fallback`, `tests_one_part`, `leaves_unless` | 17 / 20 |
| `crash` | `crashes_unless` | 10 / 17 |
| list forms | `sum_by`, `map_by` | 4 / 5 |
| `switch` | `case_written`, `switch_line` | 1 / 1 |
| index reads | `index_path`, `index_hint` | 0 / 0 |
| operators | `WrittenOperation` | 3 / 3 |
| wrappers | `\.wrapping\b` | 1 / 2 |
| walks | `type_walk_of`, `walk_copy`, `walked_lists` | 5 / 5 |
| function values compared | `function_comparer` | 1 / 1 |
| values through a `type` | `ShapeCall`, `ThroughShape` | 123 / 330 |
| null tests, class tests | `PresenceTest`, `Membership` | 82 / 221 |
| `copy` and its table | `_copy_of_this`, `_deep_copy` | 5 / 10 |
| the guard of `equals` | `_equals_unguarded` | 2 / 2 |
| defaults | `is_its_defaults`, `runs_only_its_defaults`, `rest_after_the_defaults`, `defaults_blocks_of`, `\.defaults\b` | 46 / 115 |
| singletons | `is_singleton` | 53 / 74 |
| rooms, fills | `_reserve"`, `_make_room_for`, `_fill_` | 23 / 34 |
| who wrote a function | `is_written_by_the_compiler` | 16 / 19 |
| a copy for a type | `typed_copy`, `is_a_walk_copy`, `is_a_member_template` | 10 / 13 |
| C calls, kept values | `ForeignCall`, `Values.Conversion\b` | 149 / 443 |

## Where to look

| What | In `compiler/compiler/desugaring/` |
|---|---|
| the types and the walk through the classes | `desugaring.spite` |
| what a class is handed | `met_file.spite`, `met_form.spite` |
| `plain_forms.txt` | `shown_forms.spite` |
| functions for `Json` and `Buffer`, parsed from text | `written_conversions.spite`, `byte_forms.spite` |

---

Next: [how the high representation is built](high_representation.md).
