# Proofs

A **proof** is a fact the compiler establishes while compiling: that a `T?` holds a value here, that an index is in
range, that an object never leaves its function, that no other thread reaches a singleton. With the fact in hand
the compiler **accepts** code it would otherwise refuse, **drops** a check it would otherwise emit, **chooses
cheaper code**, or **refuses** code that would go wrong (D276). A proof emits nothing of its own: what it costs is
the check it leaves in place when it does not hold, and a proof that does not hold never fails silently (D244):
the code is refused, saying what to write, or the run-time check stays.

The rules are the language's, taught in `../spite_documentation` and held by the programs of `../spite_spec`; this page says, for each proof, what this compiler does
with it. Each section has the same parts:

- **Status**: built, partly built (what is missing is its issue labelled `proof`), or
  missing.
- **Rule**: what is proven and how, with a link to the documentation page that teaches it.
- **Buys**: the code accepted or refused, the check dropped, the cost saved.
- **Falls back**: when it does not apply, what the compiler does and what the moron writes.
- **Lives in**: the pass or the file that makes it. A proof is a pass of its own (D1086), in `proofs/<name>/`; a
  proof still made inside a step or another pass says "embedded", and moving it out is an issue.
- **Checked by**: the [tests](../../tests/README.md) that pin it.

Two kinds of proof run at two places (D1086, D1072). A proof that decides whether code is **accepted** runs on the
high representation once it is built and before any optimisation pass, so what a program may say never depends on
how well it is optimised. A proof that only makes code **cheaper** runs where its facts exist (after inlining, for
placing objects in the frame) and records its fact; the optimisation pass that acts on it asks the proof in its
`should_run` rather than proving anything itself ([architecture.md](architecture.md#a-pass-says-whether-it-runs)). A proof on the high representation is a `HighProof`
and one on the low representation a `LowProof`, each in its own folder of `proofs/`. `architecture.md` lists the
order.

Of the 92 proofs the old compiler made, 41 are built, 31 are partly built and 20 are missing (audit of
2026-10-24, with what was built since). Where a proof is partly built and what is missing could let a wrong program through, the section says
**fails silently**: that is a D244 bug and its issue is labelled `urgency: silent` and comes first.

## Every build proves before the program starts

Every build runs every proof, in their order (`Proofs.run`), before anything is lowered: `--validate-unreached`, a release build,
a `--hot-reload`, `--repl` or `--repl-port` start (in the run or in the compile server that writes the start) and
every compile a reload runs. The proofs that only judge (`rules_after_building`, `switch_cover`,
`every_attribute_is_read`, `every_preload_is_read`, `narrowings_fit`) once ran after a development program had
started (D4439); they cost about 0.14 s on Slop, and a refusal after the start was a result that differed from the
release build's (D4530), so they run before the start like the rest (D4671). One of them, `every_attribute_is_read`,
judges a reload's compile and the checks after a swap in a session: it removes nothing there and tells a public
attribute without stopping the reload; a start with typed lines (`--repl`, `--repl-port`) leaves it out
([hot_reload.md](hot_reload.md#an-unread-attribute-is-told-while-a-session-runs), D5287, D5301).

## What the builder records for the proofs

The builder decides what each piece of code is (the type of every read, which branch of a decided condition is
compiled), so the facts that decide a type stay in it: narrowing, the bounds and counts that make a `[]` read a `T`,
and the conditions it folds. What it no longer does is refuse: where a proof needs what the builder resolved, the
builder records the site, with that data, in its context (`HighProgram.context`), and builds on as if the code were
right; the proof judges every recorded site after the build, in the order they were built, with the same validator and
the same text. A refused program never reaches the lowering, so what the builder made past a recorded site is never
used.

| Site | Recorded by | What it holds | Judged by |
|---|---|---|---|
| `StatementSite` | `statements.spite` (`note_a_statement`), every assignment in the program's own code, before it is built, since no proof asks about any other statement (a site is kept until the end, and its view holds every name in scope) | the statement list and index, the blocks around it, the line, and a `ScopeView`: every name in scope with its internal name, its narrowed type and its declared type | `proofs/lost_writes` |
| `PresenceSite` | `values.spite` (`note_a_maybe_null`, `note_a_maybe_null_type`), `statements.spite` (`note_a_maybe_boolean`) | a value that may be null where a value is needed: its type, the value (for the list read it came from), what was wanted, the member or operator | `proofs/present_values` |
| `CheckSite` | `statements.spite` (`note_a_proven_check`, `note_a_proven_read_check`, `note_a_check_of_a_plain_value`, `note_a_narrowed_copy`) | the check written and what the scope says already proved it, the checked type, the copy and its source | `proofs/proven_checks` |
| `CheckSite` | `assignments.spite` (`note_an_undone_loop_check`, `note_an_undone_path`) | a path assigned a value that may be null inside a loop: whether it was narrowed before the loop and read in it, or whether the end of the body left it narrowed | `proofs/loop_narrowings` |
| `GuardSite` | `desugaring/typed/fallbacks.spite` (`plain_return`), `statements.spite` (`note_a_terminal_if`) | a guard `fallback` with no "nothing" to answer, or an `if` that may be the last statement | `proofs/guard_asserts` |
| `SwitchSite` | `switches.spite` | a switch's cases and members | `proofs/switch_cover` |

`building/function_entry.spite` puts a proof back inside the function of a site (its class, its function, its line,
and the member a member template binds), so a validator names the same place it named while building.

The builder also lists every site in the order it recorded them (`context.recorded_sites`), and the proof
`proofs/recorded_sites` walks that list, handing each site to the proof of its kind (a statement to `lost_writes`), so the first error is the one in the earliest code, whichever proof finds it. A refusal
the builder still makes itself first asks the same walk to judge what was recorded before it
(`Context.judge_what_is_recorded`, from `EveryRule.tell`; the proofs stage hands its walk to the high
representation stage before the build), leaving out `present_values`, since "every assignment is present" is only known once
every function is built ([A failure stops its own check](architecture.md#a-failure-stops-its-own-check)). The rules of
the syntax tree that need the built program run as the proof `proofs/rules_after_building`, right after the walk.

## What no way reaches in a copy

- **Proves**: in a copy made for the types a call hands on, the statements after an `if` never run when both of its
  ways leave. In `fetched(animal: Animal, checks_first: Boolean)`, the copy for `Cat` stops at `crash animal.class ==
  Dog` on one way and returns on the other, so its `animal.fetch()` isn't built, though `Cat` has no `fetch`.
- **Buys**: a proof that holds on every way of the function as written also serves in each copy.
- **Falls back**: only a copy folds; in the function as written, code nobody reaches stays an error.
- **Lives in**: `high_intermediary_representation/building/ifs.spite` (`fold_what_no_way_reaches`).
- **Tested by**: `tests/constructors/a_proof_made_on_every_way_holds_after_the_if`.

## Presence and control flow

### Narrowing a `T?`

- **Status**: built.
- **Rule**: only a call-free name or path narrows, for every fact a condition proves (presence, a class, a count, a bound): a path holding a call anywhere (`thing.pop().held`, `items[next()]`) narrows nothing, since writing it again calls again, except the list of a `[]` read (`crash Store<$item>().values[index]`), whose proven read still tests what it finds; `if` narrows its block, and its `else` by the opposite of the condition ([An `else` starts with the opposite of its condition](#an-else-starts-with-the-opposite-of-its-condition)); `fallback` and `crash`
  narrow the rest of the block; `while` narrows its body; a `switch` `T:` case narrows its case; one check narrows
  every link of the path before it, wherever it stands in a condition ([A condition proves the links before what it asks](#a-condition-proves-the-links-before-what-it-asks)). It tests presence, never the value
  ([failure.md](../../documentation/failure.md#nothing-fails-silently),
  [control_flow.md](../../documentation/control_flow.md)).
- **Buys**: reads, calls and stores through a `T?` are accepted, and the narrowed read has no test.
- **Falls back**: refused, "this value may be null (it is a ...), so '...' cannot be read from it yet: narrow it
  first with 'if value.class == T { }', 'fallback value.class == T' or 'crash value.class == T'". Put a call's result in a `var` and narrow that.
  A path through a getter narrows like an attribute while the getter only reads ([A getter narrows while it only reads](#a-getter-narrows-while-it-only-reads)).
- **Lives in**: the narrowing itself is building, since it decides the type of every read:
  `high_intermediary_representation/building/statements.spite` (`read_facts`, `read_a_fact`, `narrowed_block_of`),
  `scope.spite` (`narrow`), `reads.spite` (`narrowed`), `condition_links.spite` (`with_its_links`). The refusal of a value that may be null
  where a value is needed is the proof `proofs/present_values`, which judges every `PresenceSite` the builder
  recorded (`values.spite`: `note_a_maybe_null`), a `Boolean?` condition among them: it proves what is present and
  hands the site to `validators/high_intermediary_representation/present_value`, which decides by its kind.
- **Checked by**: tests/paths/path_narrowing, tests/testing/a_class_test_proves_its_links, tests/programs/present_zero, tests/missing_values/nullable_narrowing, tests/paths/narrowed_path_kept,
  tests/missing_values/narrowed_read_local, tests/loops/while_narrows, tests/enums/nullable_switch_null_case; tests/missing_values/store_through_nullable,
  tests/paths/path_narrow_else, tests/paths/sibling_path_unnarrowed, tests/missing_values/maybe_boolean_conditions,
  conformance/null_comparison, tests/paths/call_path_after_if_does_not_narrow,
  tests/paths/call_path_after_while_does_not_narrow, tests/paths/call_path_after_crash_does_not_narrow,
  tests/paths/call_path_after_fallback_does_not_narrow.

### A condition proves the links before what it asks

- **Status**: built (mortaro/spite#1227, D5317).
- **Rule**: a path (`a.b.c`) and a test that says its value is there (`a.b.c.class == T`, `a.b.c != null`) are
  true only when every link before the value is there too. The builder writes the links out in front of it, `a and a.b
  and a.b.c`, wherever it stands in the condition of an `if`, an `else if`, a `while`, a `fallback` or a `crash`: alone, under
  `not`, or on either side of an `and` or an `or`. Everything that reads the condition after that sees the written-out
  form, so what is proven follows from the rules for `and`, `or` and `not` alone, for both forms alike:

  | the condition | where it holds | where it does not |
  |---|---|---|
  | `a.b.c`, `a.b.c.class == T`, `a.b.c != null` | `a`, `a.b` and `a.b.c` | nothing: any link may be the missing one |
  | `not X` | no link | what `X` proves where it holds |
  | `X and Y` | both, and `Y` is read with `X` proven | nothing: either side may be the false one |
  | `X or Y` | nothing: either side may be the true one | both denied, and `Y` is read with `X` denied |
  | `a.b.c.class != T`, `a.b.c == null` | refused until `a` and `a.b` are proven | the same |

  An `else`, what follows an `if` that leaves and what follows a `while` take the right column. A `while` body starts with
  the left one, tested again by every pass, until something in the body may change it.
- **Buys**: `if is_open and node.next.next { }` and `if rig.skeleton.heights[0] == null { } else { }` need no check of
  their own for each link.
- **Falls back**: a read that needs a link nothing proves is refused. So `if not shelf.items.is_empty { shelf.items[0] }` is
  refused while `shelf` may be null: the condition holds when `shelf` is missing. A path with a call in it gets no links.
- **Lives in**: `condition_links.spite`: `with_its_links` is the one place that writes links out, `proves_its_links` the one that says
  which class tests have them. Each build of a statement starts again from what was written (`written_form`),
  and a file is saved from it (`Replacements.saved_form_of`). A `crash`'s
  report shows a part behind a link as the first link that is missing (`reports.spite`, `show_a_part`).
- **Checked by**: tests/packages/a_condition_proves_its_links_in_every_place, tests/testing/a_class_test_proves_its_links,
  tests/packages/a_crash_names_a_missing_link_once;
  tests/packages/links_in_an_or_prove_nothing, tests/packages/links_behind_a_not_prove_nothing,
  tests/packages/links_in_a_denied_condition_prove_nothing, tests/packages/links_in_a_denied_and_prove_nothing,
  tests/packages/links_in_a_fallback_or_prove_nothing, tests/packages/links_in_a_crash_or_prove_nothing,
  tests/packages/links_of_a_while_end_with_a_write, tests/packages/links_of_a_while_prove_nothing_after_the_loop,
  tests/packages/a_denied_is_empty_behind_a_link_proves_no_item, tests/other_languages/a_link_before_a_test_for_null_is_still_asked.

### A `not` in front of brackets is its plain form

- **Status**: built (mortaro/spite#1399).
- **Rule**: before anything is proven, a `not` in front of an `and` or an `or` goes into the brackets: `not (A or B)` is read
  as `not A and not B`, `not (A and B)` as `not A or not B`, at every depth, and a side that is `not A` becomes `A`. A side that
  compares keeps its `not`, since a decimal that is NaN fails both `a < b` and `a >= b`. What a `not` in front of a single
  question proves is what the question [proves where it is false](#an-else-starts-with-the-opposite-of-its-condition).
- **Buys**: `if not (not first or not second) { }` proves what `if first and second { }` does, in an `if`, an `else if`, a
  `while`, a `fallback` and a `crash`.
- **Falls back**: `not (A and B)` proves nothing where it holds, since either side may be the false one, and a read of it is
  refused.
- **Lives in**: `condition_links.spite` (`plain_with_its_links`, before the links are written out; the file and every message keep
  what was written), `statements.spite` (`read_what_a_not_proves`).
- **Checked by**: tests/conditions/a_not_in_front_of_brackets_is_the_plain_form; tests/conditions/a_not_in_front_of_an_and_proves_nothing.

### Every side of an `and` narrows

- **Status**: built, wider than the old rule.
- **Rule**: each side of an `and` holds where the whole holds, and later sides see the earlier ones narrowed; the
  right side of an `or` sees the left side's opposite. This holds in every condition, `while` and a plain
  expression included, and in what a `crash` reports, and a `while` body starts with every side of its `and` narrowed, a class test of a
  union or a `type` included (`while tree.class == Branch and tree.inner`), until the body assigns the name. No side of an `or` narrows
  where the whole holds ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: one line proves several reads (`if node and node.ready`).
- **Falls back**: the sides are tested in order, so a later side is never read unproven.
- **Lives in**: embedded. `statements.spite` answers what a condition proves, once for every keyword: `read_facts`
  where it holds (the block of an `if`, the body of a `while`, after a `fallback` or a `crash`), `read_what_is_denied`
  where it doesn't (an `else`, after an `if` that leaves), and `read_what_the_left_proves` for the right side of an
  `and` or an `or` (`operators.spite`, `right_condition_of`; `reports.spite`, `held_after_the_left`).
- **Checked by**: tests/missing_values/and_narrowing, tests/missing_values/and_return_narrowing, tests/loops/while_and_narrows,
  tests/packages/a_crash_asks_a_class_behind_a_link, tests/templates/while_walks_down_a_union;
  tests/loops/while_or_proves_nothing, tests/loops/while_and_or_proves_nothing,
  tests/loops/while_and_inner_or_proves_nothing, tests/loops/while_and_not_proves_nothing,
  tests/loops/while_and_proves_nothing_after_the_loop, tests/loops/while_and_attribute_written_in_the_body,
  tests/loops/while_and_local_written_in_the_body, tests/loops/while_and_written_in_a_branch,
  tests/loops/while_and_written_around_an_inner_loop, tests/packages/while_and_earlier_link_written,
  tests/loops/while_and_item_written_in_the_body, tests/loops/while_and_call_in_the_body,
  tests/loops/while_and_write_through_another_object.

### A side that tests no class reads no narrowing

Before a function is built, each comparison written in it is asked whether it tests a class the value can't have
(`fixes/after_building/type_test`), and the right side of `and` and `or` is asked with what the left side settled. Only
a class test reads what is settled, so a right side with none is asked without reading the left side first:
`index >= 0 and index < count` opens no scope for it. An `or` whose left side is an `or` reads it all the same, so a
long chain still reads each left side once, as below. The building itself reads every side as before.

### A chain of `or` reads each left side once

- **Status**: built (batch bq1, mortaro/spite#850), for [Every side of an `and` narrows](#every-side-of-an-and-narrows).
- **Rule**: the right side of each link of `a or b or c ...` sees the opposite of everything to its left, and those
  facts are the facts of the link below plus the opposite of that link's own right side. The builder remembers the
  facts it read for the last left side (`Context.negated_reading`) and a link whose left side is that one takes them
  instead of reading the whole chain again, so a chain of n links is read in n steps, not n squared: the 32768-link
  `or` of tests/functions/a_function_of_more_than_32768_blocks_is_built read its left sides again at every link.
- **Falls back**: read again from the source when anything could differ: the facts were read into a state that
  already held some, the scope's innermost narrowings changed, or a path was rechecked since.
- **Lives in**: `building/negated_reading.spite`, `statements.spite` (`read_the_negated_left`,
  `remember_a_negated_reading`), `operators.spite` (`right_condition_of`),
  `fixes/after_building/type_test/fix.spite` (`narrow_by_the_left`, which walks the same chains before they are built).
- **Checked by**: tests/functions/a_function_of_more_than_32768_blocks_is_built (its time), tests/missing_values/leaving_or_narrows,
  tests/loops/while_or_proves_nothing.

### A chain is asked about each side once

- **Status**: built (mortaro/spite#1160), beside [A chain of `or` reads each left side once](#a-chain-of-or-reads-each-left-side-once).
- **Rule**: each link of `a or b or c ...` (and of `and`) asks two things about everything to its left: is it quiet
  (does reading it again change nothing), and is its answer known while compiling. A link's left side is the link below
  plus one more side, so the builder keeps the answer it gave for the link below and asks only about the side that was
  added. Whether a side runs a call is asked of that side alone, when it is built
  ([Each side of a condition is logged where it runs](#each-side-of-a-condition-is-logged-where-it-runs)). A chain of n
  links is asked in n steps, not n squared.
- **Falls back**: the whole left side is asked when the last answer was about another expression: what was found unknown
  is kept only until the next expression that is not the next link down is built.
- **Lives in**: `building/chain_answers.spite` (`Context.chain_answers`), `quiet_conditions.spite` (`is_a_quiet_left`),
  `folded/constants.spite` (`is_a_link_found_unknown`), `operators.spite` (`logic_value`), `logged_sides.spite` (`log_a_side`).
- **Checked by**: tests/compiling/a_large_function_takes_the_work_its_size_asks, tests/functions/a_function_of_more_than_32768_blocks_is_built.

### Each side of a condition is logged where it runs

- **Status**: built (mortaro/spite#2162), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: what a side of an `and` or an `or` proves stands from the end of that side on, and every later side that lets
  something run may undo it, in the condition itself and after it. Whether a side does is asked of what was built
  (`WhatRuns.lets_something_run`), not of what is written, so a call in the value of a text, an `equals` or another
  operator the program wrote, the constructor of a cast, an item of a list and the wait for a started call count like a
  plain call. Each side is logged once, in order, after it is built, and the tree of the `and` or `or` keeps where its
  right side starts in that log (`BinaryExpression.right_starts_at`). What a side proved is stamped with that place, so
  `"{turns()}" == "x" and kept.class == Cat and kept.name == "cat"` keeps the class: `turns` ran before it was asked. A
  path proven twice stands from the last time.
- **Buys**: no class or presence check holds on after a call that no name shows, and a call that can't change the value,
  or ran before the check, still ends nothing.
- **Falls back**: a side that lets nothing run is not logged. The log of the whole condition that an `if`, a `while`, a
  `fallback` or a `crash` writes for its other readers would repeat the sides, so reads after it skip it
  (`leave_the_second_log_behind`). After a `while` the sides are logged again, since the condition ran once more
  (`log_the_sides_again`, `StatementsState.log_shift`), and a `crash` that holds values for its report takes the places
  from the condition it built (`take_the_places`).
- **Lives in**: `building/logged_sides.spite`, `operators.spite` (`logic_value`, `right_condition_of`), `statements.spite`
  (`note_where_the_left_ends`, `stamp_the_facts`), `scope.spite` (`stamp_each_fact`), `what_runs.spite` (`lets_something_run`).
- **Checked by**: tests/conditions/a_call_no_name_shows_ends_what_a_condition_proved,
  tests/conditions/a_call_that_changes_nothing_ends_nothing.

### An `if` that leaves proves the rest

- **Status**: built.
- **Rule**: after an `if` with no `else` whose block always leaves (a `return`, a bare `crash`, a `switch` whose
  every case leaves, an `if`/`else` that both leave), the opposite of its condition holds: each `or`
  side written `not path` or `path == null` narrows that path, each side read with the sides before it narrowed (`if holder == null or
  holder.weapon == null { return }` proves both), and other sides turned around prove `[]` reads and divisors
  ([failure.md](../../documentation/failure.md#nothing-fails-silently),
  [control_flow.md](../../documentation/control_flow.md#switch-over-values)).
- **Buys**: guards read as answers: `if monster == null { return }` and the rest reads `monster`, and `if not found or
  found.count == 0 { return }` proves `found[0]`.
- **Falls back**: the rest stays unproven, and a read of it is refused.
- **Lives in**: embedded, `statements.spite` (`build_if`, `read_a_negated_fact`, `read_a_negated_binary`,
  `go_on_with_the_opposite`), `endings.spite` (`always_leaves`), `ranges.spite` (`prove_an_if`).
- **Checked by**: tests/conditions/leaving_if, tests/missing_values/returning_branch_proof, tests/enums/control_switch_leaving_narrows,
  tests/missing_values/leaving_or_narrows, tests/conditions/leaving_count_side; tests/conditions/leaving_if_proves_nothing.

### An `else` starts with the opposite of its condition

- **Status**: built (mortaro/spite#1213, D5316).
- **Rule**: an `else`, an `else if`'s condition included, starts with what is so when the condition is false, read as
  after an [`if` that leaves](#an-if-that-leaves-proves-the-rest): each `or` side written `not path` narrows that path
  with the sides before it narrowed, `path == null` narrows `path`, and other sides turned around prove `[]`
  reads. A denied `and` proves nothing, since either side may be the false one. What the `then` calls or writes
  never reaches the `else`; a call later in the condition, and a write or a call in the `else`, undo a proof as anywhere.
- **Buys**: `if one == null or one.animal == null { ... } else { one.animal.name }` needs no second check.
- **Falls back**: the `else` stays unproven, and a read of it is refused. A check of what the `else` starts with is a
  repeat, told or removed like any other.
- **Lives in**: embedded, `ifs.spite` (`open_the_other_branch`, `narrow_by_the_denied_condition`), `statements.spite`
  (`read_what_is_denied`).
- **Checked by**: tests/conditions/an_else_starts_with_the_opposite, tests/loops/a_condition_proves_presence_for_what_follows;
  tests/conditions/an_else_after_an_and_proves_nothing, tests/missing_values/a_write_in_an_else_undoes_what_it_starts_with,
  tests/paths/path_narrow_else.

### An `else` knows the one class that is left

- **Status**: built (mortaro/spite#2116, D5819).
- **Rule**: a denied class test of a union, `path.class == T` or `path.class.satisfies_type(T)`, narrows the path to the one
  member that is left, when exactly one is. It is read where every other denied fact is, so it holds in an `else`, after an
  `if` that leaves and after a `while`. The members ruled out are those of the denied test, of the earlier sides of an `or`
  and of the earlier links of an `else if` chain, for the same path. A union that may be null leaves its null too, and is not
  narrowed. A link whose condition runs a call ends what the chain rules out, and a side that runs one ends what the sides
  of its `or` rule out. Where an earlier test was needed, the proof stands from that test on, so a call that no name shows
  (an `equals`, a call inside a text) undoes it, as a call or a write in the `else` does. A value that may be null and was
  proven present before the test is read as proven there, also when a call stood in between: the test asks again, and the
  proof of the class that is left begins where the value was proven present, so a call in between that may change it undoes both.
  What the earlier sides and links rule out is gathered only at a class test, and only when enough of them stand before it to leave one class,
  so a long `or` without one costs nothing.
- **Buys**: `if held.class == Lamp { ... } else { held.meow() }` needs no second test.
- **Falls back**: two or more members left narrow nothing, and a read of what only some have is refused as before.
- **Lives in**: embedded, `the_class_left.spite` (`read_a_denied_comparison`, `read_a_denied_fit`, `gather_what_is_denied`, `type_proven_before`),
  called from `loops.spite` (`read_a_negated_class_test`) and `statements.spite` (`read_a_negated_fact`, `read_a_negated_binary`,
  `built_up_to_its_else_if`).
- **Checked by**: tests/conditions/an_else_knows_the_one_class_left, tests/conditions/a_class_ruled_out_before_a_call_is_asked_again.

### What follows a `while` starts with the opposite of its condition

- **Status**: built (mortaro/spite#1267).
- **Rule**: a loop has no `break`, so the line after it is reached only when its condition was false, tested last of all.
  What a denied condition proves after an [`if` that leaves](#an-if-that-leaves-proves-the-rest) is proven there too:
  `not path` narrows the path, `path.class != T` narrows it to `T`, both sides of an `or` are denied, `is_empty` and a
  count prove `[]` reads. A denied `and` proves nothing, since either side may be the false one. What the body
  wrote or called doesn't undo it, since the condition ran after; a call later in the condition, and a write or a
  call after the loop, undo it as anywhere.
- **Buys**: `while value == null { value = next_value() }` and then `value.name`, with no check between.
- **Falls back**: the rest stays unproven, and a read of it is refused. A check of what ended the loop is a repeat, told
  or removed like any other: "'value' was already narrowed by the end of 'while value == null' on line 6; removed this
  check".
- **Lives in**: embedded, `loops.spite` (`build_while`, which logs the condition's calls once more after the body's),
  `statements.spite` (`go_on_with_the_opposite`, the one an `if` that leaves asks).
- **Checked by**: tests/loops/after_a_while_the_opposite_holds; tests/loops/after_a_while_joined_by_and_nothing_is_proven,
  tests/loops/a_write_after_a_while_undoes_what_it_proved, tests/loops/a_check_after_a_while_of_what_ended_it_goes.

### Assigning undoes a proof

- **Status**: built.
- **Rule**: assigning a narrowed path, or anything it reads through (an index name included), undoes every proof
  beneath it: an attribute assigned by its bare name undoes the paths written from it (`target.weapon` after
  `target = Monster()`), a store through a setter undoes its path, and `list[i] = value` undoes what was proven
  below the items, and every item's narrowing when the value may be null; assigning it a value that cannot be null
  keeps its own narrowing. An attribute that was asked for `null` on this way (`if kept == null`) is there once such a
  value is assigned to it (`Scope.note_what_is_null`, `was_asked_for_null`), so after `if kept == null { kept = ... }`
  it is there on both ways. Inside a `while`, assigning a value that may be null, or an object of another class, to a path
  narrowed before the loop and read in it is an error: for an attribute at once, for a local or a parameter when the end of the body leaves
  it unnarrowed (a check later in the same pass keeps it). An assignment in a block that always leaves undoes nothing
  after that block, and no next pass reads it, when the block sits inside the loop that holds the assignment; every
  other path keeps it undone: a block that falls through, an `else` that falls through, a loop inside the leaving
  block that goes around. An `else` starts from what was proven before its `then`, and after the `if` a path is
  narrowed where every way that falls through proved it with the same type: a branch hands what it proved of names
  declared outside it to the block around it before its own frame goes (`Scope.lift_the_branch`, from
  `Statements.closed_branch` and `narrowed_branch_of`), the way that skips an `if` with no `else` starts from the
  opposite of its condition (`Ifs.join_the_skipped_way`), and the ways are joined (`Scope.start_the_other_branch`,
  `join_the_branches`, `keep_only_what_both_kept`, two check texts joined with "and"). Each way has its own proofs,
  checks and stamps; a proof it lifts over an older one of another type leaves that one in `Scope.standing`, since an
  assignment would have taken it out of every frame, and where the ways differ the older proof that stands on both is
  kept. A loop's body hands nothing
  on ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: nothing stale is read: a narrowed read has no run-time test.
- **Falls back**: refused, "assigning to '...' inside this loop undoes a narrowing made before the loop, and the
  next pass would read it unproven: narrow it inside the loop instead"; after the assignment, a read is refused
  until it is proven again.
- **Lives in**: forgetting is building, `assignments.spite` (`assign_a_name`,
  `assign_an_attribute`), `statements.spite` (`forget_the_stored_items`, `finish_a_stretch`), `context.spite` (`note_the_loop_writes_left_behind`), `scope.spite` (`forget`, `forget_below`, `forget_below_the_items`, `keep_present`, `hold_the_narrowings`, `let_go_of_the_narrowings`); the
  refusals in a loop are the proof `proofs/loop_narrowings`, judging what `note_an_undone_loop_check` and
  `note_an_undone_path` recorded.
- **Checked by**: tests/constructors/an_attribute_filled_where_it_was_null_is_there, tests/constructors/a_proof_made_on_every_way_holds_after_the_if, tests/packages/a_link_proven_on_both_ways_holds_after_the_if,
  tests/missing_values/what_was_proven_before_an_if_holds_after_it, tests/missing_values/a_write_in_a_branch_undoes_what_was_proven_before_it,
  tests/missing_values/a_way_that_ends_unproven_leaves_a_maybe,
  tests/templates/a_loop_body_hands_no_proof_on, tests/unions/two_members_proven_on_two_ways_stay_a_union,
  tests/missing_values/narrowed_value_assignment, tests/loops/proof_again_in_loop, tests/missing_values/narrowing_snapshot_copy,
  tests/loops/loop_narrows_its_local_again, tests/paths/narrowed_past_a_same_path_write_that_returns;
  tests/paths/same_path_write_falls_through, tests/paths/same_path_write_in_an_else,
  tests/paths/same_path_write_in_both_branches, tests/paths/same_path_write_in_a_then_that_stays,
  tests/paths/same_path_write_in_a_branch_that_may_stay, tests/paths/same_path_write_before_a_loop_that_may_stay,
  tests/paths/same_path_read_after_the_write, tests/enums/same_path_write_in_a_switch_case_that_stays,
  tests/paths/same_path_write_around_a_loop, tests/paths/same_path_write_around_a_loop_in_a_leaving_block,
  tests/loops/alias_write_around_a_loop_in_a_leaving_block,
  tests/paths/same_path_write_around_a_loop_that_may_stay, tests/loops/same_local_write_around_a_loop_that_may_stay,
  tests/attributes/same_item_write_falls_through; tests/missing_values/narrowed_name_reassigned, tests/paths/path_narrow_assignment,
  tests/paths/path_narrow_loop, tests/paths/narrowed_path_undone_below, tests/loops/narrowed_local_undone_in_loop,
  tests/missing_values/assigned_start_undoes_narrowing, tests/lists/index_store_undoes_narrowing.

### An error names the way that leaves a value unproven

- **Status**: built.
- **Rule**: where an `if` ends and a path is proven on one way through it and not on the other, the scope remembers a
  way that leaves it unproven: the line that assigned the path on that way, or else the `if` and whether its condition
  was true or false there. A "may be null" error about that path says it beside the type, "it is a String?, which line 12
  leaves unproven" or "it is a String?, which the 'if' on line 9 leaves unproven when it is false". The words of one place
  don't make it another mistake (`Problem.says_of_this_place`), so the next error is still
  [one short line](../../documentation/compiler.md#the-same-mistake-elsewhere-is-one-short-line). A way that always leaves is never named, and a new
  proof, an assignment after the `if` or a call that undoes the path forgets what was remembered.
- **Buys**: the reader is told which way to repair, and gets no second error.
- **Falls back**: with nothing remembered, the error is worded as without it: for a value no way proved, and for one a
  loop, a `switch` or a call left unproven.
- **Lives in**: `unproven_ways.spite` finds the ways when `Ifs.close_the_other_branch` joins the branches, `scope.spite`
  keeps them for each frame (`note_an_unproven_way`, `lift_the_ways`, `drop_the_ways_between`), a read hands its way to
  the `PresenceSite` (`Context.note_an_unproven_read`, `way_left_unproven`), and the validator `present_value` words it.
- **Checked by**: tests/names/an_error_names_the_way_that_leaves_a_value_unproven,
  tests/unused/a_way_that_leaves_is_never_the_unproven_one, tests/missing_values/a_way_that_ends_unproven_leaves_a_maybe,
  tests/missing_values/a_write_in_a_branch_undoes_what_was_proven_before_it.

### A test in a loop that writes its name is asked again

- **Status**: built (mortaro/spite#1425).
- **Rule**: what was proven before a `while` answers a test in that loop, its condition included, only when nothing in the loop takes the
  proof back. When the body writes the name, the test reads the value with its declared type and runs: `name != null`
  stays a test after `crash name != null` when the body ends with `name = names.first`. What the test proves then holds inside the loop, so the
  write in the body isn't [refused](#assigning-undoes-a-proof).
- **Buys**: a loop that reads its name again at its end needs no check of its own before it.
- **How**: `loops.spite` opens each loop with the names its body writes (`LoopTests.open`). `LoopTests.is_asked_in_a_loop` finds the first loop that was
  opened after the proof. A name written there is read as declared (`Reads.name_value`, `Operators.class_test_value`). An
  attribute is always read as declared there, since a function the body calls may change it. The
  redundant check is recorded all the same, with its path and its proven type, and each write until the loop ends asks whether
  it takes that proof back (`Assignments.take_back_the_loop_tests_of`). Reading only to see which test is written
  (`fixes/after_building/type_test`) counts as no read of the loop. The report of a failed `crash` reads what was asked again as declared too
  (`LoopTests.is_reported_as_declared`), since the value may be what is missing.
- **Falls back**: when no write takes it back (`name = "bob"`), the check is refused or removed as
  [proven already](#proving-what-is-proven-is-an-error).
- **Lives in**: `high_intermediary_representation/building/loop_tests.spite`, judged by `proofs/proven_checks`.
- **Checked by**: tests/attributes/a_loop_that_writes_its_name_asks_again, tests/loops/a_check_in_a_loop_that_loses_its_proof_stays,
  tests/loops/a_crash_in_a_loop_names_the_attribute_it_lost;
  tests/loops/a_loop_condition_nothing_undoes_is_told, tests/loops/a_name_read_after_the_loop_that_wrote_it.

### A call handed what holds a path may change it

- **Status**: built (D2703 to D2706, to confirm; mortaro/spite#666).
- **Rule**: when a rule decides a written proof is needless (a copy made to narrow, a check after a call), a call handed an object on the path, as an argument or the receiver, counts as one that may change the path, whatever it reaches: after `var lid = crate.lid`, `clean(crate)` and `crate.clean()` keep the copy, and so does a function value bound to `crate`. `this` is never such a holder (D2706): after `var lid = this.lid`, an own call such as `clean()` is followed by what it can write, like any call. A call handed only the copy (`clean(lid)`), or nothing on the path, is followed as [a call keeps a proof](#a-call-keeps-a-proof-it-cannot-change) follows it. The refusal of a narrowed read past a call is unchanged: it still follows the call.
- **Buys**: a file loaded by several programs settles. What a call reaches depends on the program (shape fillers, function values, a generic bound by reflection), so the same `unmount` was a needless copy in one program and a kept one in another, and the fix one wrote the other refused.
- **How**: `NarrowedRead.path_value` holds the read's path (the copied value for a copy); `KeptCopies.is_handed_what_holds_it` collects the objects along it and compares them with what each call between the copy and the read is handed (`Writes.is_the_same_place`).
- **Falls back**: `this` handed to a call, and a holder that reaches the call without being handed (through `this`, a singleton, an alias such as `var other = crate`, or an object it is stored in) is left to the program's own reach. That is never unsafe: the rule only ever keeps a copy or a check the program's reach would drop, and a fix it still makes is re-checked by every program that loads the file.
- **Lives in**: `proofs/proven_checks/kept_copies.spite`, shared by the copy fixer (`keeps_a_value`) and the repeated-check refusal (`is_a_new_proof`).
- **Checked by**: tests/functions/copy_kept_across_a_call_handed_its_holder, tests/missing_values/copy_to_narrow_across_a_call_handed_only_the_copy, tests/missing_values/copy_to_narrow_across_an_own_call, tests/functions/copy_kept_across_a_call_that_may_assign_it.

### Functions that reach each other share one reach

- **Status**: built.
- **Rule**: what a call may write is read from every function it reaches. When the walk from one function meets another
  whose reach is known, that reach is added as it stands. If it holds the function the walk started at, both reach
  each other and therefore the same functions, so the known list is the answer for both (`Assignments.reach_from`).
- **Buys**: most of the compiler's own functions reach each other. One walk and one list serve them all, instead of a
  walk and a list as long as the program for each function asked about.
  A reach is one bit for each function (`Reached`): as a list of `Boolean` the reaches filled 0.9 GB of the compiler's
  own build.
- **Falls back**: a reach written while functions are still being read knows fewer of them and isn't shared.

### A call in both branches stays when the condition changes what it reads

- **Status**: built.
- **Rule**: a call written in every branch of an `if` chain is told to be computed before the `if`, unless a condition of the chain calls
  something that may assign an attribute, or write an item of a list, that the call reads, or both the condition and the call reach a C
  function (a line read from the console twice is two lines). It is asked of the built program (`proofs/repeated_branch_calls`), where
  every call is resolved and [what each may assign and read](#a-call-keeps-a-proof-it-cannot-change) is known, and only for the chains the
  [written rule](../../documentation/style.md#the-compiler-fixes-what-has-one-fix) found.
- **Falls back**: a chain in a function nothing built is told only when its conditions call nothing.
- **Checked by**: tests/conditions, a_call_after_a_condition_that_changes_something and
  a_call_in_both_branches_is_told_when_the_condition_moves_nothing_it_reads.

### A call keeps a proof it cannot change

- **Status**: built, for every narrowing a read relies on without a test and for the `[]` and count proofs, which keep a test.
- **Rule**: a narrowed attribute read is refused when a call built between the check and the read may assign that
  attribute, followed through everything the call reaches, or when a write through another object that could break what was proven sits between them: a value that may be null,
  or one of another class than the narrowed one (not one to the same path, which the builder already follows, nor one to an object made in the same function and not handed on yet).
  A call or a write that may assign an earlier attribute of the path counts whatever it writes, since it changes which object is read.
  One in a block that always leaves does not reach a read after that block, nor a read before it in that block when the block sits inside the read's own loop (`NarrowedRead.is_left_behind`); a block that falls through, and a loop that goes around after it, still count.
  A read that asks whether the value is gone relies on no proof, so `crash grass.placements == null` and `fallback grass.placements == null` are allowed after such a call (`Crashes.note_a_question_for_absence`).
  So is a class test (`holder.figure.class == Circle`): it reads the value as declared and proves it again.
  The cast of a literal that was [worked out while compiling](#a-cast-literal-is-a-t) runs nothing, so it changes nothing: `Quad()` with
  `var color: Color = "#ffffff"` keeps every proof, though reading a color from a text fills a list
  (`Call.is_worked_out_while_compiling`, tests/constructors/a_literal_cast_keeps_what_was_proven).
  A call in a condition counts: `fallback` and `crash` log theirs (a `fallback`'s own failing branch is a block that always leaves, and so is what a `crash` reports while the program ends: `reports.spite`, `report_of`), and a fact of an `and` (or of the `or` of a guard that leaves) is proven before any call on a later side, while a fact on a later side is proven after it ([Each side of a condition is logged where it runs](#each-side-of-a-condition-is-logged-where-it-runs)).
  A write of a value of the narrowed type leaves the proof true, whichever object it reached. What a call may assign is decided by the attribute's
  class and name: a constructor's writes to its own object and writes to an object made in the same function, before
  it is stored, copied, passed, called on, taken with a function or returned (for a local made before a loop, before
  the loop if the body hands it on), are not writes to anything a proof reads (`Assignments.hand_on`, which marks the write `is_to_a_fresh_object`);
  nor, for what a call reaches, is a constructor's write through an attribute of its own object that nothing but its
  default ever gives a value, and that default a new object (`var workshop = Workshop()`, then `workshop.hero = this`):
  that object is made by the same construction, after any proof the caller holds (`MadeOnce`, `Assignments.writes_through_what_it_made`; mortaro/spite#848).
  The same holds for such an attribute of an object made in the same function and not handed on yet: in
  `var system = DynamicLibrary()`, `system.declarations["unmap"] = ...` fills a dictionary made there, so the library's
  own `dispose_foreign_resources()` on Linux undoes no proof of another list (mortaro/spite#1272). A call on the object leaves it unhanded
  when the callee only reads and writes its attributes (`system._open_the_kernel()`, `KeptLists.keeps_its_receiver`; an
  answer that leaned on a function still being walked, as in two that call each other, is forgotten when that one
  turns out to hand its object on). A call the constructor makes on that object, a setter's included (`workshop.hero = this` through `set_hero`), reaches what the callee calls, but its writes to its own object are writes to the new object (`Assignments.key_on_what_it_made`, read again as `<function>@made`); a wait writes nothing in a program without frame work or
  pool work, and in one that has some it reaches the work the compiler started (every call it starts, through what
  that call reaches), which may run while it waits, so what that work writes counts and nothing else does
  (`Assignments.note_a_wait`, `note_the_started`, shown as "work the compiler started"; the wait the compiler puts before a call or a line that needs
  a started call done counts the same way, `Conversion.waits_for_a_started_call`; a started call on an
  object its starter made counts all it writes, since it runs after that object was made, so it is never read as a call on what was made); a call through a function value reaches only the functions that can
  flow into what it calls ([A call through a function value reaches what flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it), `Assignments.call_a_value`; a call inside an `Observer` whose `subscribe` is never built reaches nothing, since nothing was ever stored for it to call: `HighProgram.observers_nothing_subscribes_to`), and a function that only calls its parameters reaches the functions each caller passes it; a
  foreign call reaches the functions handed to a `ForeignCallback` (`Assignments.note_a_callback`), which C may call
  back, and through them what they call and take as values, never every function value; a
  `dispose_foreign_resources()` that may run is followed too. Inside a loop, a call anywhere in the body undoes a narrowing made before
  the loop for the next pass ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
  "Before the loop" is told by the scope the narrowing lives in (`NarrowedRead.proven_in_frame` against the loop's
  base, `statements.spite`: `extend_the_reads_over_the_loop`), not by the calls logged since, so a check right
  before the `while`, with nothing logged between, counts too; a copy made right before it the same way. A check
  of the same path still in force at the end of the body proves it for the next pass, so only what comes after that
  check counts there (`NarrowedRead.next_pass_start`, `statements.spite`: `note_what_the_next_pass_starts_proven`):
  `while target.name != "dragon" { forget_target() crash target }` stands. A class test is such a check:
  `fallback items[0] != null` reads `items[0]` again rather than through the earlier proof
  (`TypeTests.reads_a_class_again`), as a bare `fallback items[0]` did before presence was asked with the class.
- **Buys**: no re-check after a harmless call; a call that may null what was proven is never read past.
  A read proven by a `[]` or count proof (`NarrowedRead.watched_lists`) is refused past a call that may shrink its list, whatever the call's answer is used for: `Assignments.note_a_moved_item` writes a key for each shrinking call in the program's own code, by the list's class, and by the attribute when one holds the list, which only names the call in the error. An attribute's list counts like any other: `shown = names` makes one list of two attributes, so `shown.remove_at(0)` takes back the proof of `names[index]` (mortaro/spite#1773). Where the class alone would take the proof back, [the two lists are told apart](#two-lists-that-never-meet-are-told-apart). A `fallback`, `crash` or `if` on the same read after a call tests the list again and proves it anew. A local made in the function and not handed on is not counted, and neither is what the library does inside its own functions, since a call of a library function that shrinks is itself the shrinking call.
  A local that may hold a list held elsewhere (a parameter, a local given anything but a list made there or answered new by the library (a `copy()`, a `split`, not an item), and a made list once it is stored, passed or given to another local: `HandedLists`, `Context.shared_lists`) is watched by every read of a list of its type, judged against every such local of the whole function, and a local list nothing else can hold is watched only through its own name, so `var alias = items`, `alias.clear()` and `given.clear()` on a parameter that is the attribute are refused before `items[0]`. A call or a write that may assign the attribute holding the list, or an attribute on the way to it, counts as a shrink (`shelf.renew()` assigning `items`; `Writes.renews_a_list`). A count kept in a `var` proves from the line it was counted (`Context.counted_starts`, `Statements.stamp_the_kept_counts`), so a shrink between the count and the read, or anywhere in a loop around the read, is refused.
  A call counts from where it runs in its statement: every call, a getter's included, is logged as it is built (`Context.log_a_call_as_it_is_built`, from `Values.value_of`), so `cleared(alias) + rack.item.number`, a comparison, a text hole, a list item, an index after the list, or an argument of a call on an earlier call's answer is refused like a read on the next line, while a read before the call in the same statement keeps its proof. A getter on a later side of a condition counts like a call.
  A call or a write in a `then` does not reach a read in its `else` (`NarrowedRead.is_on_another_branch`), unless the read was proven before a loop around both.
- **Falls back**: refused, "'keeper.target' was proven before line 12, where 'forget(...)' may assign 'target'
  again, so this read would use what the call left there, unproven: prove 'keeper.target' again after that line"
  (a list: "'items[0]' was proven before line 9, where 'trim(...)' may shrink what it reads, so this read may fall outside it: prove 'items[0]' again after that line");
  in a loop, at the call, "'forget(...)' inside this loop may change 'target', which undoes what was proven about
  'keeper.target' before the loop, and the next pass would read it unproven: prove it inside the loop instead". The
  message names the function that writes when it is not the one called; a shrink reached through other functions
  names the shortest chain of them (`Assignments.chain_to_a_writer`, a breadth-first walk of the call graph to a
  writer of the watched key, leaving out the standard library's own functions): "'item_outer_height(...)', through 'Game.counted' and 'Game.trim', inside this loop may
  shrink what it reads, ...". A step reached through a function value an attribute holds names that attribute and where
  the program set it, when an assignment or a setter call in the built program set it to that function
  (`WhereFunctionValuesAreSet.place_set`): "'pause(...)', through 'on_pause' (set to 'Program.close_stream' at
  program/program.spite:6) and 'Streams.close', may assign '_stream' again, ...". A function the compiler writes for
  markup is never named, since nobody can look it up: the chain says "a live piece of 'Shelf'" once for all of them.
- **Lives in**: the pass `proofs/narrowings_kept_across_calls` (its own folder), run on the high representation
  once every function is built. The builder records each narrowed read
  (`high_intermediary_representation/narrowed_read.spite`, `reads.spite`: `note_a_narrowed_read`) with the calls
  built since its check (`logged_writes.spite`: `log_the_calls_of`); what a call may assign is
  `high_intermediary_representation/assignments.spite` read for narrowings (`read_for_narrowings`).
- **Checked by**: tests/testing/a_class_test_after_undoing_asks_again, tests/missing_values/what_a_crash_reports_undoes_no_proof, tests/constructors/a_constructors_own_made_attribute_keeps_a_proof, tests/constructors/a_constructors_call_on_what_it_made_keeps_a_proof, tests/generics/a_constructors_attribute_given_elsewhere_breaks_a_proof, tests/functions/receiver_call_effects, tests/functions/same_name_call_effects, tests/foreign/foreign_callback_keeps_proofs,
  tests/functions/value_call_reaches_functions_taken_later,
  tests/missing_values/narrowing_kept_across_harmless_call, tests/loops/copy_right_before_a_loop_is_kept;
  tests/loops/call_in_loop_right_after_the_check_undoes_narrowing,
  tests/loops/own_call_in_loop_right_after_the_check_undoes_narrowing,
  tests/loops/getter_read_in_a_loop_right_after_the_check; tests/conditions/condition_call_after_the_if_fact,
  tests/loops/condition_call_after_the_while_fact, tests/conditions/condition_call_before_a_later_side,
  tests/loops/condition_call_before_a_later_while_side, tests/conditions/condition_call_in_a_leaving_or,
  tests/conditions/condition_call_before_the_right_of_an_or, tests/conditions/condition_call_in_a_plain_value,
  tests/loops/condition_call_in_a_while_inside_the_fact, tests/conditions/condition_call_before_its_else,
  tests/missing_values/fallback_call_undoes_proof, tests/missing_values/crash_call_undoes_proof, tests/missing_values/fallback_and_call_undoes_proof,
  tests/missing_values/crash_and_call_undoes_proof; tests/missing_values/call_undoes_proof, tests/missing_values/branch_undoes_proof,
  tests/missing_values/receiver_call_undoes_proof, tests/lists/count_undoes_proof, tests/proofs/bound_proofs_undone,
  tests/lists/structural_index_undone, tests/missing_values/call_on_other_undoes_narrowing,
  tests/loops/call_in_loop_undoes_narrowing, conformance/shrink_undoes_proof_*, tests/foreign/foreign_callback_shrink_undoes_proof, tests/missing_values/shrink_keeps_the_proofs_it_cannot_reach,
  tests/packages/a_shrink_in_a_package_names_its_call_chain, tests/packages/a_shrink_in_a_package_clears_without_the_code_its_chain_names,
  tests/missing_values/narrowed_past_a_write_to_an_earlier_attribute,
  tests/missing_values/narrowed_past_a_write_to_an_object_handed_on, tests/failure/narrowed_past_filling_a_new_object.

### A list only this function holds

- **Status**: built (mortaro/spite#1272).
- **Rule**: a check of a member of a list the function made (`crash steps.last`) is not taken back by a call that may
  write a list of the same class, when the list is not among the shared ones (`context.shared_lists`: a parameter, a name
  given from another value, a list handed to a call, stored in an attribute or written through a shape) and the logged
  value doesn't name it (`CallReach.mentions`, which answers that it does for a function value or a foreign call). A
  path of another form (`holder.items.last`, `steps[0].name`) is asked as before.
- **Buys**: `fill(others)` leaves `steps.last` proven.
- **Falls back**: the proof is taken back.
- **Lives in**: `high_intermediary_representation/building/kept_reads.spite` (`note_the_list_it_reads`),
  `high_intermediary_representation/narrowed_read.spite` (`is_out_of_reach_of`), asked by
  `Path.Changes.may_assign_there`.
- **Checked by**: tests/lists/a_call_filling_a_handed_over_list_keeps_a_proof,
  tests/lists/a_call_that_gets_at_the_proven_list_takes_the_proof_back.

### A function the program adds to a list may hand that list on

- **Status**: built (mortaro/spite#1904), for [A list only this function holds](#a-list-only-this-function-holds).
- **Rule**: a list or a dictionary a function made counts as shared from the call on when the function called on it was
  added by the program (its declaration isn't in the library's files) and its body may hand on the object it is called on:
  `this` is given to a call, kept, answered or compared, one of the list's own functions is named without being called, or
  it calls another added function, getter or setter that may. Reading a member or an item of `this` hands nothing on. A
  value answered by such a function isn't a new list either, since it may be the list itself.
- **Falls back**: the list counts as shared, so a call that may shrink a list of its class takes the proof back.
- **Lives in**: `high_intermediary_representation/building/added_functions.spite`, asked by `building/handed_lists.spite`.
- **Checked by**: tests/lists/an_added_function_hands_its_list_on (to a call, into an attribute, as its answer, through
  another added function, and a dictionary), tests/lists/an_added_function_that_only_reads_its_list_keeps_a_proof.

### A call changes only what it can reach

- **Status**: built for a call that may assign an attribute a proof reads (`Path.Changes.may_assign_there`).
- **Rule**: a call may take a proof back only when it can reach an object of the class that owns the attribute it
  may assign. What the call is handed decides it: the types of every value in the call (its receiver, its arguments
  and what they are read from) and the singletons that the functions it reaches make, or that an object they make holds
  (`CallReach.holders_through_singletons`): a fresh object is never the proven one, but a singleton it holds may hold it. A type reaches the class when it
  is that class or holds it through its attributes or the types it is bound to, singletons included, followed until
  nothing new is found (`CallReach.holders_of_class`, kept per class). The cheap answer comes first: when nothing
  the call holds is or holds that class, it can't change the object, whatever it writes elsewhere. A list of another
  type, a fresh list made inside the call, and a text are never the proven list. A type the compiler can't follow
  (a function value, a shape, a handle, a union with no members, a class it doesn't know), a foreign call, a call
  through a function value, a callee it doesn't know, a reached function that may write anything, and the work a wait
  reaches all count as reaching it. In what the called functions touch, a type like that counts only while some
  singleton holds the class: with none, nothing they come by was the proven object. A list's own observer holds
  function values too, and they don't count there: when somebody listens, the functions told are read themselves.
- **Buys**: a proof on a list stays across a call that only works with other values (`sum`, a text built from parts),
  where before any call that wrote a list of that type anywhere took it back.
- **Falls back**: the proof is taken back, as before.
- **Lives in**: `high_intermediary_representation/call_reach.spite`, asked by `Path.Changes.may_assign_there`.
- **Checked by**: tests/lists/a_call_that_cannot_reach_a_list_keeps_its_proof,
  tests/singletons/a_call_filling_its_own_list_keeps_a_proof_beside_a_singleton,
  tests/lists/a_call_handed_an_alias_of_a_list_undoes_its_proof,
  tests/lists/a_call_that_fills_a_heard_list_undoes_a_proof_its_listener_changes,
  tests/singletons/a_call_reaching_a_singleton_that_holds_the_list_undoes_its_proof,
  tests/singletons/a_call_making_an_object_whose_singleton_holds_the_list_undoes_its_proof,
  tests/lists/a_listener_a_call_notifies_undoes_a_proof_on_its_list (an `Observer` some reached code subscribes to holds function values, which reach
  anything), tests/templates/a_getter_wrapper_that_changes_a_list_undoes_its_proof (a wrapped getter makes its wrapper's
  singleton).

### An item that may have moved is proven again

- **Status**: built (mortaro/spite#1203, D5361).
- **Rule**: a narrowed path that goes through `list[index]` or `dictionary[key]` rests on the same item standing there,
  which is less than the place being there. Each item read on the way of a `NarrowedRead` (`ItemPlaces.gather`: an
  attribute's object, a getter's or a type member's receiver, a copy's `path_value`) watches its list by the keys a
  `[]` proof watches, marked `[~]` instead of `[-]`. `Assignments.note_a_moved_item` writes the `[~]` keys for every
  function that may put another item in a place (`ShrunkLists.moving`: `insert`, `prepend`, `reverse`, `set_at`, and all
  of `shrinking`), and the `[-]` keys only for those that shrink, so `items[0]` stays proven after an `insert` and
  `append` writes neither. A list function reached as a value (`var turn = items.reverse`) or through a member of a
  `type` names no list, so it writes the keys of any list of its class, for both marks (`note_a_list_function`); a
  local whose function was taken counts as handed on (`HandedLists`).
  The proof of `items[0]` itself asks the `[~]` keys only where the list's items may be `null` (`NarrowedRead.maybe_item`):
  there the check proved the item and not only the place. An item's place read through another item (`rows[0][1]`)
  asks for the items before it (`ItemPlaces.gather`). Where the read of the item is already refused for a shrink on
  that line, what is below it is not told again (`is_told_of_a_step`). Not asked in the library's own files, nor in a file the
  compiler wrote, like the `[]` proofs.
  A getter that reads an item reads the pseudo attribute `$items` of the list's class (`ShrunkLists.items`), which every
  `_write_value` that is not an append and every `_forget_value` writes: `squad.leader.life`, where `get_leader()`
  answers `members[0]`, is refused after `squad.members.reverse()`. This is per class of list, as `_length` is.
- **Buys**: `items[index].life` checked and read with only an `append` between, in a loop too, needs no second check.
- **Falls back**: refused, "'friends[0].life' was proven before line 9, where 'reverse(...)' may put another item in
  'friends[0]', so this read would use an item nobody checked: prove 'friends[0].life' again after that line"; in a
  loop, at the call, "... inside this loop may put another item in 'friends[0]', which undoes what was proven about ...".
  A copy of what stands below an item stays where the item may move (`Path.Changes.moved_item`), and a
  second check after the move is no repeat.
- **Lives in**: `high_intermediary_representation/item_places.spite`, `assignments.spite`, `building/shrunk_lists.spite`,
  the pass `proofs/narrowings_kept_across_calls` (asking `Path.Changes.moved_item`), `proofs/proven_checks/kept_copies.spite`.
- **Checked by**: tests/missing_values/a_moved_item_is_proven_again,
  tests/getters/a_getter_reading_an_item_is_asked_again_after_a_move,
  tests/lists/an_item_whose_list_may_hold_null_is_proven_again,
  tests/lists/a_list_emptied_through_a_function_value_undoes_its_proof, tests/lists/what_leaves_an_item_in_its_place_keeps_its_proof.

### Everything a path is read through may undo its proof

- **Status**: built (mortaro/spite#1204, D5362).
- **Rule**: a narrowed path is as good as every value it is read through. `Path.Parts.of` answers the values one value is
  read through, for each kind of value there is (its `switch` names all of them, so a new kind does not compile until it
  says so): an attribute's object, a call's receiver and its arguments, the two sides of an operation. Everything that
  follows a path goes through it: the writes (`Writes.writes_the_way_there`), the attributes a call may assign
  (`Writes.attributes_of`), the getters (`Path.Getters.gather`) and the items (`ItemPlaces.gather`). So the `cursor` and
  the `index` of `friends[cursor.index].life` count as `hero` and `friend` do in `hero.friend.life`, and what stands
  before a getter counts beside what the getter reads.
  A write to the path's own place is seen while building (`Scope.forget`, which takes the paths whose index names what was
  written too), but a loop reads the path again on its next pass: a path proven before the loop
  (`NarrowedRead.next_pass_end`) is undone by any write of it in the loop, a local's included (`LoggedWrites` logs
  those), unless the body proves it again behind the write. The path's last step given a value of another class
  than the proven one is told by the builder, as a `null` is (`takes_the_proof_back`).
  A class's own `get_at`, and one behind a `type`, is a getter (`Path.Getters.is_an_item_reader`,
  `NarrowedRead.item_read`), whose own effect refuses the second read too. Of a library class's (`Json`, `Vector3`) only
  its own attributes and the items it reads count, and its own effect doesn't. `String` and `Buffer` are left out: the
  one never changes, and an item of the other halts with words where it is read. `grid[0] = friend` stores what
  `grid[0]` answers, so it keeps that proof.
  One class answers whether what a call or a write there does may change what the path answers: `Path.Changes.change_at`,
  which asks the list, the items on the way, the getters, the written steps and the called assignments in that order
  and answers a `Path.Change` saying which it was. The refusal and the copy fixer both ask it, so neither has a rule of
  its own for a kind of step. A path is not told of what a step of it was told on that line (`is_told_of_a_step`), and
  a second check of a path that ends in a getter is judged like one that ends in an attribute.
- **Buys**: no proof rests on where a cursor stood, and a write of anything else undoes nothing.
- **Falls back**: refused, "'friends[cursor.index]' was proven before line 9, where 'advance(...)' may assign 'index'
  again, ...", once per step and not again for what is below it; in a loop, at the write, "this write
  inside this loop may change 'index', which undoes what was proven about 'friends[index]' before the loop, ...".
- **Lives in**: `high_intermediary_representation/path/parts.spite`, `path/changes.spite`, `writes.spite`,
  `path/getters.spite`, `item_places.spite`, `building/scope.spite` (`reads_in_an_index`), the pass `proofs/narrowings_kept_across_calls`,
  `proofs/proven_checks/kept_copies.spite`.
- **Checked by**: tests/lists/what_an_index_is_read_from_undoes_a_proof,
  tests/lists/started_work_that_moves_an_index_undoes_a_proof, tests/getters/an_own_item_reader_is_asked_like_a_getter,
  tests/unused/an_item_reader_that_changes_its_answer_proves_nothing,
  tests/getters/an_object_before_a_getter_undoes_its_proof, tests/loops/a_loop_that_replaces_what_was_proven_before_it,
  tests/other_languages/what_a_path_is_not_read_through_keeps_its_proof.

### A key that runs something is asked again

- **Status**: built (mortaro/spite#2163).
- **Rule**: a narrowed item read (`table["a{next()}"]`, `lamps[cursor + 0]`, and a longer path behind one) runs its key
  again, and what is called in the key, or to answer what the item is read from, is asked: a function that writes its own
  object (unless that was made for the call), a parameter or a singleton, reaches the system or waits
  ([Whether a function is pure](#whether-a-function-is-pure)) may answer something else, and one that only reads keeps
  the proof until a call or a write between the check and the read may assign what it reads. A check repeated over such
  a key proves something new, so it stays.
- **Buys**: a proof never stands for another entry than the one that was checked.
- **Falls back**: refused, "'...' runs '...' in its key again here, and '...' may answer something else, so the check
  before proves nothing about this read: keep the key in a local first, and check and read with that local".
- **Lives in**: `high_intermediary_representation/path/key_calls.spite`, asked by `path/changes.spite`
  (`gather_the_keys`).
- **Checked by**: tests/conditions/a_key_that_may_answer_something_else_is_asked_again,
  tests/conditions/a_key_that_answers_the_same_keeps_what_was_proven.

### A getter narrows while it only reads

- **Status**: built (mortaro/spite#370).
- **Rule**: a path read through a getter (`thing.reading` running `get_reading()`, or `reading` alone in its own
  class) is narrowed by a check like an attribute, and each read runs the getter again. A getter that reaches a write of any attribute, or a foreign call,
  may change what it answers, so a read of it after the check is refused. One that only reads keeps the proof
  until a call or a write between the check and the read may assign an attribute it reads, followed as in
  [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change). `if`, `while`, `crash`, `fallback`
  and `switch` agree, since all narrow the same path. Every getter on the path is asked, wherever it stands
  (`hero.best.life`, where `get_best()` may answer another friend the second time), once: a step the path narrowed by
  itself (`hero.best` answering a `T?`) is judged at its own read. A copy of such a path asks the same getters, so the
  fixer leaves it alone where the build would refuse the path read twice (mortaro/spite#1202, D5360). The read that asks the getter again
  is no change to its own proof, wherever it stands in a line (`words.is_the_call`): in a development build the report of a `crash` reads its values once more. A name a getter
  template answers counts as a call wherever its copy is not made yet, since the template's body may write.
  A getter with an effect that the program writes is a function before this is asked (mortaro/spite#944): its reads
  become calls, and a call's answer is never narrowed. What is left for this rule is a getter written for a name taken
  from its class (`get_<name>`). A getter whose call with `()` was written as a read in the same build is judged by
  the next one, which knows that read (`Context.note_a_rewritten_call`).
- **Buys**: a getter that only reads needs no copy to be read twice; one with an effect is never trusted on its
  second answer.
- **Falls back**: refused, "'thing.reading' calls 'get_reading' again here, and 'get_reading' may change what it
  answers, so the check before proves nothing about this read: hold it once with 'var held = thing.reading' and
  narrow 'held'"; past a change, "'thing.plain' was proven before line 8, where 'clear(...)' may assign 'store',
  which 'get_plain' reads, so this read would call it again unproven: prove 'thing.plain' again after that line"
  (a write: "this write"; in a loop, at the change, "... inside this loop may assign 'store', which 'get_plain'
  reads, ..."). A read the proof could not see change still tests what the getter answers, and halts, "'thing.plain'
  was proven present, but reading it again answered nothing, since what it reads changed after the check".
- **Lives in**: `reads.spite` (`note_a_getter_read`, `note_a_narrowed_read`), `path/getters.spite`, the pass
  `proofs/narrowings_kept_across_calls` (asking `Path.Changes.changed_getter`),
  `proofs/proven_checks/kept_copies.spite`, `assignments.spite` (`may_have_an_effect`, `attributes_read_by`), and
  `low_intermediary_representation/lowering/conversions.spite` (`missing_words_of`).
- **Checked by**: tests/getters/getter_that_only_reads_keeps_narrowing, tests/getters/copy_of_a_getter_with_an_effect_is_kept,
  tests/getters/a_getter_that_only_reads_in_the_middle_of_a_path, tests/paths/a_copy_of_a_path_with_a_changing_getter_is_kept;
  tests/paths/a_getter_with_an_effect_in_the_middle_of_a_path,
  tests/getters/a_getter_with_an_effect_before_one_that_only_reads,
  tests/enums/a_getter_with_an_effect_in_the_middle_of_a_switch,
  tests/testing/a_getter_with_an_effect_in_the_middle_of_a_class_test,
  tests/paths/a_path_that_begins_with_a_getter_with_an_effect,
  tests/getters/getter_with_an_effect_after_if, tests/loops/getter_with_an_effect_after_while,
  tests/getters/getter_with_an_effect_after_crash, tests/getters/getter_with_an_effect_after_fallback,
  tests/enums/getter_with_an_effect_after_switch, tests/getters/getter_read_after_a_call_that_changes_it,
  tests/getters/getter_read_after_a_write_that_changes_it, tests/getters/a_getter_of_its_own_class_with_an_effect,
  tests/getters/a_getter_of_its_own_class_after_a_write.

### A member read through a `type` narrows where every class stores it

- **Status**: built (mortaro/spite#1201, D5329).
- **Rule**: `fighter.life`, with `fighter` held as a `type` or a union, narrows as it does on a class: under `if`,
  `while`, `crash`, `fallback`, `switch` and a class test, until a call or a write between the check and the read may
  assign `life` in any class given to the `type`. A class that answers the member with a getter is asked what
  [A getter narrows while it only reads](#a-getter-narrows-while-it-only-reads) asks, so a getter that may change its
  answer refuses the second read. A copy (`var life = fighter.life`) is one made to narrow only where every class
  stores the member: where one answers it with a getter, two reads may differ, so the copy keeps a value and stays. The
  classes a call hands to a function's own copy per class count too, though the `type` itself never holds them.
- **How**: the classes are known only once the program is built, so the builder narrows the path and records a
  `NarrowedRead` with its `member_read`, and both proofs ask `Writes.getters_on_the_path`: the one that refuses a read
  and the one that lets the fixer rename a copy. So no fix writes a narrowing the build refuses.
- **Buys**: a `T?` behind a `type` is read with no second name, like any other.
- **Falls back**: refused, "'fighter.life' calls 'Ghost.get_life' again here, and 'Ghost.get_life' may change what it
  answers, so the check before proves nothing about this read: hold it once with 'var held = fighter.life' and narrow
  'held'". The read still tests what it finds, and halts where a setter of the class stored something else than the
  value assigned.
- **Lives in**: `building/shape_reads.spite` (`read_of`, `note_a_copy_read`), `path/getters.spite`, `writes.spite`
  (`getters_on_the_path`, `attributes_of`), `proofs/narrowings_kept_across_calls`
  (asking `Path.Changes.changed_getter`) and `proofs/proven_checks/kept_copies.spite`
  (`may_answer_through_a_type`).
- **Checked by**: tests/templates/a_member_behind_a_type_is_narrowed, tests/templates/a_member_behind_a_type_is_asked_its_class,
  tests/getters/a_copy_of_what_a_getter_answers_behind_a_type_is_kept; tests/templates/a_copy_of_a_member_behind_a_type,
  tests/getters/a_getter_with_an_effect_behind_a_type, tests/missing_values/a_write_undoes_what_was_proven_behind_a_type,
  tests/templates/a_loop_that_empties_a_member_behind_a_type.

### A call through a function value reaches what flows into it

- **Status**: built (mortaro/spite#640), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: one flow over the whole built program answers which functions a call through a function value may run.
  Every function taken as a value (`clearer.clear`) flows from where it is taken into the places it is written:
  a local or a parameter of one function, an attribute of a class (every object of the class shares it), what a
  function answers, and the items of a list class (`_write_value` in, `_read_value` out), so a generic class holding a
  `List<Spite.Function<V, Nothing>>` or an attribute of a function type is followed for each class it is made for.
  A call passes its arguments to the parameters of the function it calls, a call through a `type` to each filler's
  member, and a call through a function value to the parameters of each function that reaches it, and takes what they
  answer, until nothing new flows. The call then reaches what flowed into the value it calls, and nothing when nothing
  did. No count caps it: every place gets each function once. A function value handed to a function that only calls
  its parameters counts as called where it is handed, whatever holds it (`apply(listener)`; before, only a function
  taken right there or a parameter did, and a value read from an attribute was dropped).
- **Falls back**: where the flow cannot follow a value (one cast from a union, answered by a foreign
  call or a function with no body, a `Function.Fact`, a parameter of a function nobody calls in the program or of one
  handed to C, a local of a value logged outside its function), the call reaches every function taken as a value with
  its signature, and every function taken as a value when none is taken with it, as before (#543).
- **Lives in**: `high_intermediary_representation/function_value_reach.spite` (`FunctionValueReach.reached_by`), asked
  by `assignments.spite` (`call_a_value`, `pass_a_function_value`) for the narrowings, by `waits.spite` for the
  singleton locks and by `proofs/no_thread_counts/thread_reach.spite` for what another thread runs.
- **Checked by**: tests/functions/function_value_reach, tests/functions/function_value_reach_through_a_watcher,
  tests/functions/function_value_reach_flows_there, tests/functions/function_value_handed_to_a_function_that_calls_it,
  tests/functions/value_call_reaches_functions_taken_later.

### A call runs only the drops it can let go of

- **Status**: built (mortaro/spite#1212), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a class's `dispose_foreign_resources()` runs where one of its objects is let go, so a call counts a `dispose_foreign_resources()` only when
  something it reaches can let go of an object of that class. A function can let go only of what it owns: every value it
  makes or is answered (a made object, a call's answer, a conversion, a function value), what an attribute it
  overwrites held, and the items its class keeps (its type parameters, which a `List`'s `clear` lets go of). A
  function that writes nothing and calls no function of a list without a body, other than the one that reads an item,
  lets go of no item: `count`, `last` and `shelves[index]` run no `dispose_foreign_resources()` of what the list holds. The item such a read
  answers isn't let go at the read either: the list still holds it, and where the list itself goes at that line, the
  list counts. A conversion that only says whether a value is there, or puts it into a union, holds nothing of its own.
  An object that is just being made held nothing yet, so a default, and a constructor's first write to an attribute
  without one, overwrite nothing. What a function stores in an attribute or returns lives on there: whoever lets go of
  that object, or is answered it, counts it, also where it is stored or returned as a `T?` or a union. What it
  only reads (a local, a parameter, `this`, an attribute) is borrowed: such an object goes only when its holder lets
  go of it, and that is one of the above, wherever it runs. At the read's own line, the value that a declaration or an
  assignment keeps goes on living, so `var made = Marker("one")` lets go of nothing: what it overwrites and the end of
  its block count [by themselves](#an-assignment-lets-go-of-what-it-overwrites). Each of those has a type, and a type may hold an object of the class when it is the class, a
  class that holds such a type in an attribute or as a type parameter (a `List<Resource>`, a `Bag` with a
  `Resource` in it), or a type that cannot be followed: a function value (it may hold its receiver), a `type`, a
  shape, a union of such members, or a class the compiler does not know. Numbers, enums, texts, handles and
  singletons hold none, and neither does the library's `Observer`: it only keeps the way to who subscribed, never the
  object alive, so a list holds what its items hold and nothing more, and what a function of the `Observer` works with, a function value or the value it tells, lets go of nothing. The drops a call may run are those of every function it reaches, and of every `dispose_foreign_resources()` that
  reaches in turn; at the read's own line, the values worked out there count too. Where nothing can be followed
  (`$unknown`), every `dispose_foreign_resources()` counts.
- **Buys**: adding a class whose `dispose_foreign_resources()` appends to a list no longer undoes every proof of every list in the
  program: `segments.first` holds across `ends_with` beside a `Resource` that lists itself when it goes.
- **Falls back**: a call that reaches anything holding such a type counts the `dispose_foreign_resources()` as before, the refusal of
  [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change) naming the call.
- **How**: for every `dispose_foreign_resources()` the functions that may run it are listed once; a call's reach is then asked for each
  `dispose_foreign_resources()` until one of its runners is found, not walked function by function.
- **Lives in**: `high_intermediary_representation/held_drops.spite` (`HeldDrops`: the types each function holds, `note`,
  and which drops they may run, `drops_run_in`), asked by `assignments.spite` (`drops_reached_by`, `may_assign`,
  `may_write_items`, `note_the_drops_reached`).
- **Checked by**: tests/lists/reading_a_list_lets_go_of_none_of_its_items,
  tests/missing_values/an_item_taken_out_or_written_over_undoes_a_proof.

### A block that answers before its crash is studied

- **Status**: built.
- **Rule**: a proof may leave out a block that only ends the program, such as a `crash` and the report it builds: no
  pass and no caller goes on after it. A block that ends in a `crash` but holds a `return` further up is no such block,
  since the program goes on from that `return`, so everything it writes and calls counts as in any other block. The
  body of a function whose last line is a bare `crash` is the usual case. A crash that goes on, in a build that swaps
  code, is no end either.
- **Lives in**: `high_intermediary_representation/statements/block.spite` (`Block.only_ends_the_program`), asked by the
  band proof, the quiet work, the thread counts, what a started call touches, what a call may write, and the weights
  of passes.
- **Checked by**: tests/lists/bands_count_what_is_written_before_an_answer.

### A crash's report changes no proof

- **Status**: built (mortaro/spite#1212), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: the report a failed `crash` builds runs only on the way out of the program: it prints and stops, so no
  read after the call that reached it ever runs. What that report calls and writes (`Spite.Fault`'s own state, the
  lists its frames walk appends to) is left out of what a call may assign, for drops and ordinary calls alike, in
  every build, so a program proves the same for Windows and Linux, plain and swapping builds. The `crash`'s
  condition and the values its report shows are worked out before the test and return, so they still count.
  The REPL goes on after a crashed line, but it reaches the line through a function value whose `Spite.Session`
  line writes anything; a reload that goes on after a crash right after the swap goes on with code whose proofs
  never counted the new code at all.
  The report of a `fallback` (`Spite.Asserts.failed`) goes on, but it writes only the lists of `Spite.Asserts`, which
  no program reads, and prints: what it calls and writes is left out too.
- **Buys**: a getter that answers `null` through a `fallback` narrows like any other, and a class's own `get_at` too.
  A call to a function that holds a `crash` no longer undoes every proof of every list through what its
  report appends: `segments.first` holds across `check_the_count(segments.count)`. A pass of a loop that may `crash`
  (`name.replace("x", "-")` does, on an empty first text) still only reads the singleton that holds it, so the loop
  [runs in bands under that lock](#a-band-never-waits-for-a-lock-held-while-it-runs). The locks and waits a report
  reaches still count there: a band never waits for one its starter holds, not even to report.
- **Falls back**: the branch counts as any other when it is not the compiler's report: an `if` that holds no
  `crash` text, or one that does not end in a stop.
- **Lives in**: `high_intermediary_representation/statements/if.spite` (`If.only_reports_a_crash`), asked by
  `assignments.spite` (`read_an_if`) and by `proofs/calls_that_never_end/call_walk.spite` (`walk_an_if`, while it
  gathers who calls whom, for [A function that always calls itself is an error](#a-function-that-always-calls-itself-is-an-error)),
  by `waits.spite` (`read_a_then_branch`, for what may write a singleton),
  and by `proofs/fixpoint_loops/state_uses.spite` (`walk_branches`): a report that shows the loop's state reads it once,
  on the way out, and a skipped pass changed none of it.
- **Checked by**: tests/missing_values/a_proof_holds_across_a_call_that_may_crash, tests/optimizing/band_runs_under_the_lock_its_function_holds,
  tests/optimizing/fixpoint_worklists (`Checked`), tests/getters/a_getter_with_a_fallback_narrows,
  tests/lists/a_crash_condition_that_empties_a_list_undoes_its_proof.

### A drop whose objects stay where they are made runs only there

- **Status**: built (mortaro/spite#908), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a class's `dispose_foreign_resources()` runs where its objects are let go. When every object of the class is made into a local
  or a parameter of a function and never leaves it, the drop runs only inside that function, so it counts only in that
  function's calls (and in what its callers reach through them), not as a `dispose_foreign_resources()` that may run at every call. An
  object leaves when it is read as a value: stored, passed, returned, given to another local, tested, converted, taken
  with a function, or called on, since a method is passed the object as `this` and none is proven not to keep it.
  An object made anywhere but straight into a local leaves too, and a class's own code that reads `this` as a value
  lets every object of it go. Reading and writing its attributes keeps it. A class stays program-wide when it is a
  singleton or holds anything but numbers, enums, texts and singletons, since freeing it would let go of objects
  made elsewhere, whose drops run there; when its drop reaches a function that makes its objects (a cycle through
  drops); and when a function that makes them may run on another thread or in the middle of a call, reached from
  started work (a started call, pool work, a filler's member started) or from a function handed to a
  `ForeignCallback`, which C may call back from anywhere. A function value alone does not count: what it calls runs
  on the caller's thread, where it is called, and the call reaches the functions that flow into it, their drops
  included (the `--repl` session's `answer_a_line`, which `loop.start` takes, reaches every entry function this way). A proof inside a function
  that makes such objects counts their drop at every call, as before.
- **Buys**: a `--repl` build, which builds every function, proves what a plain build proves: a function nobody calls
  that lets go of an object whose drop shrinks a list no longer undoes every proof of that list.
- **Falls back**: the drop counts as one that may run at every call that can let go of one of its objects
  ([A call runs only the drops it can let go of](#a-call-runs-only-the-drops-it-can-let-go-of)), the refusal of
  [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change) naming "a call here, through
  '<Class>.dispose_foreign_resources'". After a save, a class that no longer stays local builds the program again
  ([hot_reload.md](hot_reload.md#a-drop-kept-local-is-asked-again-after-a-save)).
- **Lives in**: `high_intermediary_representation/local_drops.spite` (`LocalDrops`), asked by `assignments.spite`
  (`read_a_function`, `keep_the_local_drops_apart`, `note_the_drops_that_may_run`).
- **Checked by**: tests/reloading/a_repl_build_builds_what_a_plain_build_builds.

### A drop of an object a singleton keeps never runs

- **Status**: built, for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a singleton lives as long as the program, so an object made straight into one of its attributes by the
  attribute's default (`var watcher = FileSystemWatcher()` in a `singleton`) is never let go while the program runs
  when nothing writes that attribute again, by its name or through a shape. When every object of a class is made
  that way, the class's `dispose_foreign_resources()` never runs at a call, and no call counts it.
- **Buys**: a development build proves what a release build proves. Its hot reload keeps a `FileSystemWatcher` in
  the `HotReload` singleton, whose drop reaches a write of a list's length; counted at every call, it took back every
  proof of a list read through a getter (`fallback names.first != null`, `return names.first`), in development builds
  only (D4530).
- **Falls back**: a class made any other way, or kept in an attribute something writes again, keeps its drop as
  [A drop whose objects stay where they are made runs only there](#a-drop-whose-objects-stay-where-they-are-made-runs-only-there)
  decides it.
- **Lives in**: `high_intermediary_representation/local_drops.spite` (`is_kept_for_the_run`, `kept_making`), asked by
  `assignments.spite` (`read_a_function`).
- **Checked by**: tests/singletons/a_drop_a_singleton_keeps_keeps_a_proof.

### An assignment lets go of what it overwrites

- **Status**: built (mortaro/spite#924; a block's end, mortaro/spite#1185), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: an assignment over a value that may hold an object (`x = null`, `x = other`, `this.x = ...`,
  `holder.x = ...`, a write through a type) lets go of the object it overwrites, and when that was the last
  reference, its `dispose_foreign_resources()` runs right there. So the assignment counts like a call that runs nothing but the drops that
  may run in its function: a `dispose_foreign_resources()` that may run anywhere ("$drop") and the drops of the objects that function
  makes and keeps ([A drop whose objects stay where they are made runs only there](#a-drop-whose-objects-stay-where-they-are-made-runs-only-there)),
  each only when the overwritten value's declared type may hold an object of its class
  ([A call runs only the drops it can let go of](#a-call-runs-only-the-drops-it-can-let-go-of)).
  A proof the drop may undo, a `[]` or count proof whose list it may shrink or a narrowing of an attribute it may
  assign, is refused after the assignment as after a call, the refusal naming "the assignment, letting go of what it
  overwrites, runs '<Class>.dispose_foreign_resources', which ...". The assignment is marked on the value it logs
  (`Context.let_go_points`, `NarrowedRead.lets_go_at`), so it counts where the value is assigned, after that value
  is worked out. An assignment of a number, an enum or a text lets go of nothing,
  nor does one of a list of those. The list that `console.print(label, count)` is handed counts by the values the
  call was given (`LoggedWrites.was_only_given_plain_values`), since what it may hold, `Console.Printable`, is any object.
  A block's end lets go of its locals too. A branch of an `if` (its else-if links and class-test copies included)
  hands its proofs on past the `if` ([A proof made on every way holds after the `if`](../../documentation/proofs.md#a-proof-made-on-every-way-holds-after-the-if)),
  so before it does, its end is logged like an assignment when one of its locals may hold an object (the same
  `may_hold_an_object` test), marked with where the block started (`Context.block_end_let_gos`,
  `NarrowedRead.ends_a_block_at`). The mark counts only for a read whose proof was made inside that block: a proof
  made before the block opened reaches every local's object being given and every let-go of an older holder inside
  the block, a call or an assignment, which already count, so the block's end adds nothing for it and the ordinary
  case keeps its proof. The refusal names "the block's end, letting go of its locals, runs '<Class>.dispose_foreign_resources', which ...".
  A loop body hands no proof on, so a pass's end needs no mark. The end of a statement is logged the same way when it made
  something [under a name of the compiler](high_representation.md#a-name-the-compiler-makes-lives-as-long-as-its-statement),
  which goes there (mortaro/spite#1537).
- **Buys**: `shrinker = null` between `if registry.names.count > 0` and `registry.names[0]`, where the
  `Shrinker`'s drop clears the list, is refused at build time instead of halting at run time.
- **Falls back**: a write through a `type` and a block's end count every drop that may run in their function, since
  what they let go of is not followed.
- **Lives in**: `high_intermediary_representation/building/logged_writes.spite` (`LoggedWrites`: `log_an_assignment`,
  `log_an_attribute_write`, `log_a_shape_write`, `log_a_blocks_end`, `log_the_hidden_ends`), asked by `building/statements.spite`
  (`log_the_calls_of`, `closed_branch`, `narrowed_body_of`); the proofs ask
  `Assignments.let_go_may_shrink` and `let_go_may_assign` in `proofs/narrowings_kept_across_calls/proof.spite` and
  `proofs/proven_checks/kept_copies.spite`.
- **Checked by**: tests/other_languages/a_blocks_end_lets_go_of_a_borrowed_local,
  tests/other_languages/a_loop_pass_end_lets_go_of_a_borrowed_local,
  tests/missing_values/a_branchs_end_lets_go_before_its_proof_is_handed_on.

### An accessor is called where its attribute is written and read

- **Status**: built (batch hf1, mortaro/spite#769, D4185, for the ones the compiler writes; batch bq1,
  mortaro/spite#851, D4640, for the ones the class writes), for [A call through a function value reaches what flows
  into it](#a-call-through-a-function-value-reaches-what-flows-into-it).
- **Rule**: an attribute's `set_x` and `get_x`, the ones the compiler writes and the ones the class writes alike, run
  at every write and read of `x`, which every flow already follows as the write and the read themselves, and nothing
  else calls them with what it was not handed: a call by name is an ordinary call, and a run-time `call()` on a
  function that takes arguments stops. So one the program never calls by name is not a function nobody calls. A
  class's `.functions` lists them, which builds them; before, each one built that way counted as called from nowhere,
  its function-typed parameter took every function value, and that poisoned the attribute it writes: in Slop,
  `Button.on_drag_start` then reached every function taking a `Vector2<Float>`, and `Routing.follow_drag` was refused
  past `tell_drag_start`. A setter the class writes that only stores is compiled as the plain write, so it too was
  never called and poisoned its attribute the same way (#851).
- **Falls back**: one handed to C, a template's stand-in (`set_attribute`) and every other function nobody calls keep
  the rules above.
- **Lives in**: `model/program_model.spite` (`is_an_accessor_its_attribute_calls`), asked by
  `function_value_reach.spite` (`note_unseen_callers`), `kept_lists.spite` (`escape_the_unseen`) and
  `proofs/constant_text_holders` (`taint_an_unseen_entry`).
- **Checked by**: tests/unused/listed_accessors_keep_a_narrowing, tests/attributes/listed_written_setter_keeps_a_narrowing, Slop's
  checks/physics_check.

### A function value handed to a call is called only where the call calls it

- **Status**: built (batch nr1, D4170), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a function value handed to a call counts as called there only when the function it is handed to may call
  that parameter: it calls it through a value call, or hands it on as a parameter to a function that may, followed over
  the whole program (`FunctionValueReach.called_parameters`, spread back from each parameter called). A function that
  only compares, hashes, stores or answers what it is handed calls nothing there: what it stores or answers is
  followed by the flow above, so whoever calls it later reaches it. Before, every function value handed to any call
  counted as called, so the `==` of two function values (an observer's `unsubscribe` looking for its subscriber,
  then the owners' `equals`, then a class's `equals` comparing a function value it holds) reached every function
  it could hold, and a call that tells a node's watchers (a tag's `append`, whose watcher unsubscribes one function to
  subscribe another) was taken to write any attribute a tag sets, so a second tag inside `if label` was refused past
  the first one's `append`.
- **Falls back**: a call with no built body, an argument past the parameters, a construction
  without a constructor and a call through a function value count what they are handed as called, as before.
- **Lives in**: `high_intermediary_representation/function_value_reach.spite` (`hand_the_parameters`,
  `call_a_parameter`, `spread_the_called_parameters`, `may_call_what_it_is_handed`), asked by `assignments.spite`
  (`pass_the_values_to`).
- **Checked by**: tests/markup/a_tag_after_a_placed_tag_keeps_the_narrowing (a second tag read past the first one's
  `append`, refused before by every compiler), tests/loops/a_tag_inside_a_narrowing_if_keeps_the_narrowing,
  tests/functions/function_value_handed_to_a_function_that_calls_it.

### A class tells its writes only to who hears that class

- **Status**: built (mortaro/spite#1212), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a class whose attributes a brace reads tells each write through an observer the compiler gives it
  ([markup.md](../../documentation/markup.md#another-objects-attribute)). All those observers are of one class
  (`Observer<String>`), but who hears a class subscribes on that class (`jsx_watch_writes`), or through a `type`, on
  every class that fills it. So a function subscribed only that way is reached by the writes of those classes, not by
  every write of a class some brace reads.
- **Buys**: in a program with markup, a `dispose_foreign_resources()` that writes an attribute one component shows no longer reaches every
  other component's markup and what it calls, so the lists those change stay proven across it.
- **Falls back**: a function taken as a value anywhere else too is reached by the observers of its signature as before
  ([A call through a function value reaches what flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it)).
- **Lives in**: `high_intermediary_representation/kept_lists.spite` (`KeptLists`: `note_who_hears`,
  `hear_the_writes_of`), asked by `assignments.spite` (`hear_a_kept_list`).
- **Checked by**: tests/attributes/a_write_one_piece_hears_keeps_the_proofs_of_others.

### A followed list tells only its own changes

- **Status**: built (mortaro/spite#710, D3491; widened by mortaro/spite#713, D3520), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: every `List` or `Dictionary` of the program's functions is followed through the places that hold it:
  attributes (read or written by any class, through its getter and setter or not), locals, the parameters of program
  functions and constructors, and the answers of program functions. Places a list flows between are one group
  (a union-find). A group is lost when one of its lists goes where the flow cannot follow: an item or argument a
  collection function stores (anything but the receiver of a function that never hands it on, or an argument it only
  reads, as `equals` does), a `type`, a conversion that is not a presence test (a class test such as
  `x.class == List<String>` only reads the class, so it keeps the list), a value call's, shape call's or
  foreign call's answer, the parameters and answer of a function taken as a value, filling a `type`'s member or never
  called in the program; only a fresh list (`List<String>()`, `copy()`), `null` or a list of the group is written into
  it. The `equals`, `copy` and `deep_copy` the compiler writes into every class, and the helpers they call
  (`_copy_of_this`, `_deep_copy_of_this`, `_deep_copy_in`, `_settle_back_in`, `_equals_unguarded`), only read the lists,
  share them into a copy of the same attribute, or make fresh ones, so they are not walked. A function subscribed only to lists of groups not lost (a live piece's `_live_heard_<n>_<k>`, mortaro/spite#675)
  is then reached by each call of a collection function that changes a list and tells its subscribers whose receiver
  or argument is a place of its group, not by every `notify` of the list's observer: an `append` on another
  `List<String>` anywhere else in the program reaches no live piece ([markup.md](../../documentation/markup.md#a-list-a-brace-reads)).
- **Buys**: a narrowing across an `append` on an unrelated list of the same type is kept, also when the live piece
  reads a public list attribute that another class writes through its setter or changes in place (`shelf.names =
  ["pot", "pan"]`, `shelf.names.append("cup")`); before #713 the list had to be private and only its class's functions
  could touch it, and before #710 one live piece over a `List<String>` made every `List<String>.append` of the program
  reach it and what it calls.
- **Falls back**: who hears a lost group is reached by [every list of that class that isn't followed](#a-list-nobody-follows-tells-its-own-class).
- **Lives in**: `high_intermediary_representation/kept_lists.spite` (`KeptLists`), asked by `assignments.spite`
  (`hear_a_kept_list`, `reached_outside_kept_lists`) for the narrowings only.
- **Checked by**: tests/lists/a_live_piece_hears_only_its_own_list, tests/lists/a_live_piece_hears_a_public_list_written_from_outside,
  tests/templates/a_live_piece_over_a_list_it_hands_out_hears_every_change,
  tests/lists/a_live_piece_over_a_public_list_kept_in_another_list_hears_every_change.

### A list nobody follows tells its own class

- **Status**: built (mortaro/spite#1212), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: a list of a [followed group](#a-followed-list-tells-only-its-own-changes) that isn't lost is only ever in the places of its group. So it can't be a list
  of a lost group, and who hears one of those doesn't hear it. A function subscribed to a list of a lost group is reached by each call
  that changes a list of the same class and tells it, when that list isn't followed: its group is lost, it stands in a class of the library, or the
  call is made through a function value (`names.each(found.append)`). The lists inside a `Dictionary` are followed like a program's.
- **Buys**: `kept.append(position)` on a local list keeps the proofs around it in a program where some component shows a list of that class that is
  also kept in another list, given through a `type`, or handed to a function value.
- **Falls back**: a function that is also taken as a value elsewhere is reached by every observer of its signature
  ([A call through a function value reaches what flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it)).
- **Lives in**: `high_intermediary_representation/kept_lists.spite` (`KeptLists.is_followed`, `hear_a_list_nobody_follows`).
- **Checked by**: tests/lists/a_list_that_stays_in_sight_is_not_the_one_kept_out_of_it,
  tests/lists/a_live_piece_over_a_public_list_kept_in_another_list_hears_every_change.

### Two lists that never meet are told apart

- **Status**: built (mortaro/spite#1760), for the lists a [`[]` or count proof](#a-call-keeps-a-proof-it-cannot-change) and
  [an item on the way](#an-item-that-may-have-moved-is-proven-again) rest on.
- **Rule**: a call that shrinks some `List<String>` first counts against every `List<String>` that an attribute, a parameter or another local holds. When that
  would take a proof back, the compiler asks whether the two can be one list. It puts the places that a list flows between into one group, as
  [a followed list](#a-followed-list-tells-only-its-own-changes) does: a parameter with what every caller hands in, an attribute with all that is
  written into it. A list of a group that isn't lost is only ever in the places of its group, so a shrink through a place of another group leaves it
  alone. `inside(["arm", "leg"], 1, shelf)` as the only call proves that `names` is never `manifest.known`. One caller that hands `manifest.known` in
  puts both into one group, and the proof goes, also through a further function, an attribute, or an answer.
- **How**: this question follows more than the one of who hears a list, since a mistake here keeps a wrong proof (`KeptLists.follows_everything`).
  It walks the library's functions too, and a group is also lost when one of its lists is an argument of a library function or constructor, a parameter of a list's own
  function, the `this` of a list, what a list function of the program made and may have kept, what a library function answers, a parameter of a function an
  observer calls, or the answer of a getter that is read through a `type`.
  It costs a second walk over the program, so it is made only when a proof would be refused otherwise.
  `ListsApart.note_which_list` keeps where the program's code changes a list, and from then on each of those calls also writes a key of its group. The proof watches that key
  instead of the one of the class (`ListsApart.watch_only_its_own`).
- **Buys**: a bounds proof on a parameter stays past a write that markup or a setter far away hears, however many lists of that type the program has.
- **Falls back**: a list of a lost group (an item of another list, one given through a `type`, a union or a function value) may be any other list of a lost
  group of its class, but never one of a group that isn't lost (`KeptLists.is_out_of_sight`). So does a public list attribute of any class once the library may describe an object whose class was read from bytes
  (`var read: Class? = bytes`, `Console.Description().of(read())`), since every class of the program may be that one. A proof on a parameter or a local
  also counts every other name of the same function that may hold a shared list of its type, whether they
  meet or not.
- **Lives in**: `high_intermediary_representation/kept_lists.spite` (`KeptLists.group_in_sight`), `high_intermediary_representation/lists_apart.spite`,
  `high_intermediary_representation/changed_list.spite`, asked by `Path.Changes.call_shrinks` and `let_go_may_shrink`.
- **Checked by**: tests/lists/a_list_handed_in_is_not_the_one_that_shrinks, tests/lists/a_list_an_attribute_keeps_is_not_the_one_a_call_shrinks,
  tests/lists/a_list_that_shrinks_under_another_name, tests/lists/a_list_nothing_shrinks_under_another_name,
  tests/lists/a_list_handed_in_may_be_the_one_that_shrinks, tests/lists/a_list_out_of_sight_may_be_the_one_that_shrinks, tests/attributes/a_write_one_piece_hears_keeps_the_proofs_of_others.

### A function the program adds to a list changes the list it is called on

- **Status**: built (mortaro/spite#1773), for [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Rule**: `func take_the_front() { remove_at(0) }` in the program's `spite/list.spite` stands in a class of the library, but it is the program's code. A call
  of it shrinks the list it is called on when the function, or anything it reaches, shrinks its own list. A function that only moves items counts for
  [an item on the way](#an-item-that-may-have-moved-is-proven-again), and one that does neither leaves every proof alone.
- **How**: a shrink of `this` writes a key of its own, `this:` and the list's class. `ListsApart.changes_its_own_list` asks whether the called function reaches a
  writer of that key, once the whole program has been read, and the call then writes the key of the list it is called on.
- **Falls back**: a function that calls such a function on another list than its own counts as one that shrinks its own.
- **Lives in**: `high_intermediary_representation/lists_apart.spite` (`ListsApart.note_an_added_function`), `Assignments.is_added_by_the_program`.
- **Checked by**: tests/lists/a_list_that_shrinks_inside_an_added_function, tests/lists/a_list_nothing_shrinks_under_another_name.

### A brace that finds its list through a local

- **Status**: built (mortaro/spite#1212, mortaro/spite#1209), for [A followed list tells only its own changes](#a-followed-list-tells-only-its-own-changes).
- **Rule**: a piece that finds its list through a local or another object subscribes to the list, then keeps the list's observer, to
  leave it and join it again without holding the list. Leaving calls nothing. Joining an `Observer<ListChange<Integer>>` again joins the same
  list, unless the program makes an observer of that class itself: then the function is reached by every observer of its signature.
- **Buys**: `_names.remove_at(slot)` on a dictionary with number keys keeps the proofs around it in a program where a brace shows
  `shape.corners`, a list of numbers.
- **Falls back**: an observer the program makes, or a function never subscribed to a list itself, counts as taken as a value.
- **Lives in**: `high_intermediary_representation/kept_lists.spite` (`KeptLists.walk_an_observer_call`,
  `take_who_joins_an_observer_of_the_program`).
- **Checked by**: tests/classes/a_list_a_brace_finds_through_a_local_is_heard_alone,
  tests/lists/a_change_of_a_list_found_through_a_local_undoes_a_proof,
  tests/constructors/an_observer_the_program_makes_reaches_who_joins_it.

### A setter's calls in a loop of writes are seen only after it

- **Status**: built (mortaro/spite#483, D3572).
- **Rule**: `folded_runs` (`high_optimization_passes/folded_runs/effects.spite`) proves a function silent when its body
  is only stores into attributes, calls of setters that store their one parameter into an attribute of their object
  and then call silent functions of it with no arguments, locals that keep what they read, and
  `if not this.x is present { return }` (or the same asked of such a local); every value it reads is a constant, a local, `this`, an attribute read, a conversion that never halts or a `present` read of an
  attribute it tested, a negation, a presence test, a comparison, or arithmetic proven to fit (a division with its
  divisor proven). It records what it writes and reads as `Class.attribute`, a setter's stored attribute being the
  value it was handed for the calls it runs. A loop's write runs only after the loop when its setter's calls are
  silent, the loop's other statements are declarations and assignments of locals whose values read and call nothing
  those calls write (and call nothing at all), its condition likewise, the written object is `this` or a local the
  loop never gives, and what the calls write is neither read by them, by the loop, nor stored by a setter of the loop.
  A silent call run again on what it reads writes the same values, so the runs a loop skips leave nothing the program
  can see, and the run after the loop writes what the last write's run would have.
- **Buys**: [A setter's calls run once after a loop of writes](optimizations.md#a-setters-calls-run-once-after-a-loop-of-writes).
- **Falls back**: the setter runs on every write.
- **Checked by**: tests/optimizing/live_writes_in_a_loop_run_the_piece_once, tests/optimizing/live_writes_read_between_keep_every_run,
  tests/optimizing/live_writes_to_a_printing_piece_keep_every_run.

### An address keeps its owner alive

- **Status**: built, by construction.
- **Rule**: an address read out of an object counts as a use of that object, so the object is let go only after the
  address's last use ([memory.md](../../documentation/memory.md)).
- **Buys**: no address outlives its object.
- **Falls back**: nothing to fall back to: the library has no `Memory.Address`, and every object is let go at the
  end of its block or statement, never earlier. The rule comes back with addresses or with a release at last use.
- **Lives in**: `low_intermediary_representation/lowering/statements.spite` (`lower_block`) and `counting.spite`
  (`release_the_pending`, `is_the_last_use`).
- **Checked by**: none.

### Proving what is proven is an error

- **Status**: built (D1445 to D1447).
- **Rule**: a check of a `T?` already narrowed (by a `fallback`, a `crash`, the `if`, `while` or `switch` around
  it), a `[]` read already proven (by a bound, a count or an earlier check), a divisor already proven (`name != 0`
  after `name != 0` or `name > 0`, `name > 0` after `name > 0`), a class test the type already answers, the same
  call-free condition on the very next statement of the same block, a `fallback`/`crash` that folds true, and a check
  of a value that cannot be null are refused, naming where it was proven
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
  Where the check is a line of its own or an `if`, in a program's own file, `fixes/after_building` rewrites it before the refusal.
  A class test the type answers that stands anywhere else is replaced by its answer (`Building.AnsweredTest`): the answer goes up through
  every `not`, `and` and `or` it decides, and a join it does not decide leaves its other side. A left side is dropped only
  when `QuietConditions` proves that it runs nothing (`Operators.note_a_quiet_join`), so a call before the test still
  runs, and a test whose own read may run something (a getter) stays an error that says so. A read an earlier check narrowed
  (`next.part` after `fallback next`) runs nothing either, and neither does a read through a union whose classes all store the
  attribute (`plant.weight`). It isn't so through a `type`, which a class with a getter can still fill after the test was built.
  `value == Class` whose answer is known is written so at once, with no `.class` in between.
  Where the whole is wanted as a value (`return`, `var`, an argument) and not as a condition, a side that stays has to be a Boolean too. The check site notes what each
  side answers (`Operators.note_what_a_kept_side_answers`), and the repair writes that question: `next != null`, or `count != 0` for a number, as the conversion to a Boolean
  does. A text, a `Boolean?` and a number that may be `null` have no such short form, so the line is refused and the error names the side that decides (mortaro/spite#1949).
  A check after a write or a call that undoes the proof is a new proof, not a repeat: the builder reads the attribute itself for it
  (`Values.note_a_rechecked_read`) and narrows again, and only the whole build answers which it is, by what `a call keeps a proof` answers (`KeptCopies.may_change_under`).
  A class test the type answers, after such a write, is left to that rule's refusal, and proving the value first (`fallback holder.figure`) forgets the class.
- **Buys**: no dead checks in the source.
- **How**: inside a `while`, only a proof made inside that loop makes a check redundant (the frame of the scope the
  path was narrowed in is compared with the loop's), since an assignment later in the loop would leave the next
  pass unproven. A narrowed local tested again is the presence test its attribute would be
  (`ConditionTests.narrowed_local_check_of`), never an object standing where a `Boolean` belongs: the check is fixed when it
  is redundant and runs when it is not. A narrowed `Boolean` is not refused when tested again, since an `if` on it tests its value, and
  neither is any value of a class `Boolean` converts from (a number, a `String`, a list, a `Buffer`: `Context.can_count_as_false`),
  in an `if`, a `while`, a `fallback`, a `crash` or one side of `and`, `or` and `not`: knowing its class says that it is there,
  not that it isn't `0` or empty (mortaro/spite#1500). A folded
  `fallback` is one that asks a compile-time question (a call such as `has_function`); a presence
  check that folds is judged as a plain value or a proven read instead; any other folded condition that is not a
  bare name is refused too (D1746). The
  class test and the folded `fallback` are refused only outside a generic class and a walk, where they fold per
  instance, and outside the library and the compiler's generated files. A local is plain when its value cannot be
  null, whatever made it (D1447: a call's answer, a copy of an attribute or another local, a proven `[]` read);
  in a generic class or a walk only a written type or a construction makes it plain, since its type may differ per
  instance. The plain-value refusal judges a local by the type it is declared with (written, or the type of its first
  value), so a local declared `T?` and narrowed since is refused as narrowed instead. A value whose class `Boolean`
  converts from (`String`, a list, a number, a `Sized` value: D5010) is never a plain value: its check asks the cast,
  emptiness or zero, not presence, so it stays.
- **Falls back**: the redundant check is refused; a check the compiler cannot prove redundant (two equal checks
  with a statement between, a condition with a call, a stronger check after a weaker one) stays.
- **Kept**: a `fallback` or `crash` whose answer read a `Build` setting while it was built (the target system, the kind of
  build, a setting the program declares), also through `not`, `and`, `or`, a local or a function, stays as written: it holds
  only in this build, and another build answers it otherwise. The builder counts each setting it folds
  (`Context.reads_the_build_since`), the same count that keeps an `if` on a setting (mortaro/spite#1496,
  `tests/packages/a_check_on_a_build_setting_stays_in_the_file`, `tests/settings/a_check_on_a_build_setting_stays_in_development`).
- **Lives in**: the proof `proofs/proven_checks`, judging what `statements.spite` recorded
  (`note_a_proven_check`, `note_a_proven_condition`, `note_a_proven_read_check`, `note_a_check_of_a_plain_value`,
  `note_a_repeated_check`, `note_a_proven_divisor`, `note_a_check_that_always_holds`, `note_the_checks`,
  `note_one_check`) and `operators.spite` (`note_an_answered_class_test`). The proof proves the check redundant,
  tries its fix, and hands the site it could not fix to `validators/high_intermediary_representation/proven_check`,
  which words it by its kind.
- **Checked by**: tests/proofs/check_proves_nothing, tests/proofs/a_kept_side_where_a_boolean_is_needed, tests/proofs/a_kept_number_is_compared_with_zero,
  tests/proofs/a_kept_side_without_a_short_answer_is_refused, tests/proofs/a_side_beside_one_that_is_always_there_stays_a_boolean, tests/proofs/known_fact_checked, tests/lists/proven_element,
  tests/lists/proven_index_check, tests/failure/fallback_on_plain_value, tests/failure/crash_then_if_on_plain_value,
  tests/conditions/leaving_if_proves_nothing, tests/missing_values/narrowed_locals_checked_again,
  tests/loops/a_narrowed_local_is_checked_in_a_loop,
  tests/failure/crash_on_plain_local, tests/conditions/known_fact_inside_its_if, tests/proofs/known_fact_divisor,
  tests/proofs/known_fact_next_line, tests/unused/known_fact_class_never, tests/testing/class_test_never_true, tests/proofs/known_fact_class_again,
  tests/lists/proven_element_by_count, tests/lists/proven_element_by_earlier_check,
  tests/proofs/check_always_holds, tests/functions/check_of_a_returned_local, tests/proofs/check_of_a_copied_local,
  tests/testing/a_class_test_reads_its_attribute, tests/testing/a_class_test_behind_links_and_a_union,
  tests/testing/a_class_test_a_getter_of_a_union_answers.

### A check another build needs stays

- **Status**: built (mortaro/spite#1496).
- **Rule**: a check is taken out of a file, or refused, only when every build of that file proves it. A branch on a `Build`
  setting that doesn't run in this build isn't built, so what it gives away isn't seen: after `if build.development { found = null }`
  a release build still knows `found`, and a development build doesn't.
- **How**: a function with such a branch is left open (`Context.open_functions`). A check in it that rests on an earlier check, a
  class or a divisor stays. A check of a value proven present asks a second set of facts (`Proofs.ProvenPresent.facts_of_every_build`). In
  those, nothing a left-open function gives a local, an attribute or its caller counts as present, and neither does an attribute that is
  given something in a function this build never made (`Proofs.LeftOutCode`).
- **Buys**: a file that one build has fixed is still right in the next.
- **Costs**: the second facts are worked out only when a check would be taken out, so a program whose files are right pays nothing.
  The machine code uses the facts of this build alone, as before.
- **Falls back**: a check that a left-open function really doesn't need stays too, and nobody is told.
- **Checked by**: tests/packages/a_check_another_build_needs_stays_in_the_file.

### A correction another system needs otherwise is not written

- **Status**: built (mortaro/spite#1801).
- **Rule**: a correction of the source that rests on what this build left out isn't written. After `if build.target_operating_system == 'windows' { named = temporary }`
  a build for Linux sees `var named: Path? = "/tmp"` only ever hold a `Path`, but the `?` stays, since Windows gives it a value that may be missing. A
  function that only answers what is there on one system and calls something on the other keeps its name without `get_`.
- **How**: both ask the functions [left open](#a-check-another-build-needs-stays). The `?` stays when an open function gives something to the local or
  the attribute (`Proofs.LeftOutCode.may_give`, `gives`). A function doesn't become a getter when it is, or calls, an open one whose text holds a call or writes to
  something that is no local (`LeftOutCode.may_act`, `Facts.reaches_one_of`).
- **An attribute only the other system needs**: a build for Windows doesn't build `ask_linux`, which hands a whole `Noon()` to C, so no line reads `Noon.hour`.
  The attribute stays, and isn't refused either. `EveryAttributeIsRead.LeftOutReaders` reads the functions this build didn't build, or built without a branch
  (`Context.functions_with_left_out_code`). A class counts as needed when such a function uses one of its objects as a whole: hands it on, compares it, stores it,
  turns it into Json, or calls something on it that the program doesn't declare. `noon.hour` alone doesn't count, since that reads one attribute. What such an
  object holds counts too. A build that leaves no code of the program out asks nothing.
- **Falls back**: a correction that would have been right on every system stays unwritten in such a function, and nobody is told. One that has nothing to do
  with the left-out code is written as before. A getter that does something on this system still becomes a function, since that is right on both.
  An unread attribute of a class both systems leave code out for is told by neither build.
- **Checked by**: tests/settings/what_one_system_leaves_out_corrects_nothing, what_one_system_hands_on_whole_keeps_its_attributes,
  a_correction_beside_another_systems_code_is_written; tests/strings/a_linux_struct_stays_as_it_is_in_a_build_for_windows.

### A value that is always there is taken out of a condition

- **Status**: built (mortaro/spite#1413).
- **Rule**: a side of an `and` that only asks whether an object, a union or a value of a `type` is there, when it can't be null, says
  nothing. So does a side that an earlier line or an earlier side of the same condition already proved. The fixer leaves the
  other side: `fallback is_on and lamp` becomes `fallback is_on`. In an `or`, or as the whole of an `if` or a `while`, the condition is
  always true and is judged as [a condition known while compiling](#a-condition-known-while-compiling-is-an-error).
- **How**: `ConditionTests.plain_value_that_is_there` answers `true` for such a value and records a `CheckSite` that holds the
  expression. `Building.AnsweredTest` finds what is left of the condition, as for a class test the type answers.
- **Falls back**: a value read through a getter stays and is an error, since the getter may do something. In a generic class, a walk and the
  library nothing is recorded, since the type may differ per copy.
- **Checked by**: tests/proofs/a_side_that_is_always_there_goes, tests/conditions/a_condition_that_is_always_there.

### A place that is proven is asked once

- **Status**: built (mortaro/spite#1519).
- **Rule**: what a `crash`, a `fallback` or an `if` proved of a place holds for the next question about the same place: an attribute, a getter
  such as `crates.first`, or an item such as `crates[0]` and `crates[place]`. An `if` that asks again is taken out, and so is one side of an `and`. Where
  something in between may have changed the list, the item or the index, the question stays and runs.
- **How**: `Statements.note_a_proven_condition` records the question, `ItemQuestions.note` the one about an item. The item's read is
  followed by a `NarrowedRead` with its `maybe_item`, so another item put in that place counts too (`Collections.note_a_rechecked_item`), and
  `KeptCopies.may_change_under` answers whether anything may have changed. Every call is logged as it is built, the question's own getter
  included. Asking a getter or a list for the same place again changes nothing (`KeptCopies.only_asks_the_path`).
- **Buys**: no question whose answer is known.
- **Falls back**: the question stays in the condition of a `while`, for a value that can count as false, in a generic class, a walk and the library, and in
  a file that several programs load when a call stands in between. So it does when a call in between is
  [handed the list](#a-call-handed-what-holds-a-path-may-change-it).
- **Lives in**: `building/statements.spite`, `building/item_questions.spite`, `building/collections.spite`, `proofs/proven_checks`.
- **Checked by**: tests/lists/a_place_in_a_list_is_asked_once, tests/lists/a_place_is_asked_again_after_its_list_changed.

### A copy made to narrow is an error

- **Status**: built (D1447).
- **Rule**: a `var` holding a bare name or path of a `T?`, never assigned again and whose source is not assigned in
  the function, then narrowed (by `fallback`, `crash`, `if`, `while`, `switch`, `not` of it or an `and` side), is
  refused: narrow the source itself. `if copy == null { }` tests it whether or not its block leaves. A `var` with its
  type written in a generic class or in a walk's copy (`var read: attribute.class? = given`) is a cast in the other
  copies, so it is never a copy. A snapshot taken
  before its source changes is allowed
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
  A local holding a function that a getter answered (`acts.first`, `bell.chosen`) keeps a value when the function calls it, by its own name or through
  a copy of it: `acts.first()` would call a function named `first` (`building/called_copy.spite`). One read from an attribute is a copy like any
  other, since `bell.on_ring()` calls what the attribute holds.
  A path holding a written call is never a copy's source, since writing it again calls again; a copy through a getter keeps a value when the getter may have an effect, or when a call or a write before the read may assign what it reads (`Path.Changes.changed_getter`), and one through a getter that only reads is a copy like any other. A getter that may make an object of the class it answers answers a new one each time it is asked, so its copy keeps the one it was given (`assignments.spite`: `makes_its_answer`). The same holds for a getter further up the path that makes its answer or assigns what the path reads (`shelf.boxes.last`, where `shelf.boxes` makes a list at every read): reading the path itself would run it again between the check and the read, which the proof refuses, so the copy stays (`kept_copies.spite`: `is_read_through_a_made_answer`).
  A local whose source (an attribute, or one along its path) a call or a write through any object may change between the copy and a read of the local keeps a value, so it is not a copy: the builder records those reads as `NarrowedRead`s with their `copy_line`, and `proven_checks` asks the question `narrowings_kept_across_calls` asks, plus one of its own: a call handed an object on the path keeps the copy in every program ([A call handed what holds a path may change it](#a-call-handed-what-holds-a-path-may-change-it)). In a file other programs load too (a package's, a loaded folder's, the library's), any call between the copy and a read (a getter read there included) keeps it, while a copy with no call before its read, through a getter or not, stays the error (`tests/foreign/files_of_the_library`), since what a call reaches and assigns depends on the program loading the file (#711, #809). The record a `fallback` leaves in `Spite.Asserts`, and the making of that object, are no such call (mortaro/spite#996). A read counts for a copy of its own file only.
  The fix renames every use of the copy, and a copy of a copy names the first source: each `Fixes.Renaming` also renames a path an earlier one wrote that starts at its name, and rewrites the source of a later one in the same function that does (`fixes.spite`: `rename_every_use`). A later local of the same name in the same block is another value: only the reads from the copy up to it are renamed (`Fixes.Renaming.reaches_only`), and two locals of one name in different blocks are each judged on their own (`proven_check`: `every_other_one_is_beside_it`).
  A generic class is built once for each type it is given, and the fix changes the one text they all share, so it is made there only when every built copy of the function noted the same copy (`kept_copies.spite`: `is_noted_in_every_copy`; `FixableSite.tree_of_a_copy`): in a copy where the local cannot be `null` nothing was asked about what may change between.
- **Buys**: one name per value.
- **Falls back**: refused, "'watcher' only copies 'tracker' so it can be narrowed: narrow 'tracker' itself ('fallback
  tracker') and use it directly".
- **Lives in**: the proof `proofs/proven_checks`, judging each copy `statements.spite` recorded when the copy is
  narrowed (`note_a_copy`, `note_a_narrowed_copy`, `note_a_loop_copy`, `note_a_tested_copy`, `build_switch`), and
  refused by `validators/high_intermediary_representation/proven_check`.
- **Checked by**: tests/missing_values/copy_to_narrow, tests/foreign/files_of_the_library, tests/missing_values/copy_to_narrow_conditions,
  tests/missing_values/copy_to_narrow_not_leaving, tests/missing_values/copy_to_narrow_of_a_copy, tests/missing_values/copy_to_narrow_of_a_kept_copy, tests/generics/copy_to_narrow_in_a_generic_class, tests/missing_values/copy_to_narrow_of_a_called_copy; tests/bytes/a_function_taken_from_a_list_is_called, tests/compiling/a_called_copy_stays_at_the_second_start, tests/missing_values/narrowing_snapshot_copy, tests/getters/copy_of_a_getter_with_an_effect_is_kept, tests/constructors/copy_of_a_getter_that_makes_its_answer_is_kept, tests/lists/copy_read_through_a_getter_that_makes_a_list_is_kept,
  tests/strings/copy_of_a_path_holding_a_call_is_kept, tests/getters/copy_of_a_getter_before_a_change_is_kept, tests/packages/namespace_nullable,
  tests/packages/a_copy_is_judged_in_its_own_file,
  tests/compiling/a_loaded_file_is_judged_the_same_whoever_loads_it.

### A cast literal is a `T`

- **Status**: built (D1874, D1888).
- **Rule**: a cast constructor that answers `T?` is worked out while compiling when the value it reads is written at that
  very place: literal text with no hole, or a literal number with its sign. A cast that answers a value is a
  present `T`; one that answers `null` is a compile error naming the literal and the cast constructor. An enum read by the
  compiler's own cast constructor is decided where it is written, with no evaluation.
- **Buys**: `var paint: Color = "#ff8000"` and `client.connect("127.0.0.1", 8080)` need no narrowing, and a mistyped
  literal cannot reach a run.
- **Falls back**: the evaluator (`proofs/literal_conversions/evaluator.spite`) walks the high representation over its
  own model of objects, and reads a decimal itself where the library reads one (`Double._decimal_of`, `Float._decimal_of`,
  which each system's folder implements, D4802), so it never asks a system library. An `equals` the builder guards
  against a cycle (D5031) runs as its `_equals_unguarded`, since no comparison is under way while it folds a literal.
  `===` between two objects it made is worked out; one that may be a singleton stays for the run.
  Where it stops, the "may be null" error of the line adds what stopped it and in which class and line of the program (never of the library, where it names the call): a kind of value
  (a call, a foreign call, a function value, reflection, an attribute, an object being made), a loop that never ends or the step budget.
  What a singleton holds is unknown while compiling. A cast may count in one on its way, as a program's own `List` may:
  the evaluator goes on with a number it doesn't know, the value is a present `T`, and the cast still runs, since its count
  has to happen (mortaro/spite#1800).
  A literal of the library itself, in a program that reopens a function of the library, is never refused where the evaluator
  stops: it was right with the library's own classes, so the cast runs.
  It stops, and the value stays the run-time `T?` it is declared, at anything only a run can do:
  a foreign call, a decision by a number it doesn't know, anything but a number read from a singleton, an object stored in one, a write through a `this` it did not
  make, a function value, a reflected class, a `stop`, an arithmetic that would halt or overflow, a read past a
  buffer, a loop that comes back to values it had before, or more than 1 000 000 steps for one literal: a cast constructor is ordinary code, so its loop may never end.
  A loop comes back when everything its function can reach at the start of a pass (locals, `this`, and every object behind them) is
  what it was at the start of an earlier pass. The code then does the same again, for ever, so no program that ends is refused for it
  (mortaro/spite#1707). `LoopMemory` keeps what it sees at pass 1,000, 2,000, 4,000 and so on, and compares each later pass with that, so a circle of
  any length is found and a short loop pays nothing. The step budget is still needed for a loop that has new values in every pass, such as a count that
  walks away from its end.
  Each literal is counted alone, so how many others a program has never decides whether one is proven (mortaro/spite#1704). A literal the compiler
  makes up (a reflected class's `source_files` and `source_directories` paths) counts no steps at all, in any class:
  its text is where the program's folder sits, so no budget may depend on it (mortaro/spite#801).
  A literal is remembered by its cast constructor, its text and whether its steps are counted. A local holding a literal is not
  a literal, an interpolated text is not one, and neither is text joined with `+`. A check of one such value is the
  "already narrowed" error of the next section.
- **Lives in**: `proofs/literal_conversions` (what an intrinsic means is read from
  `low_intermediary_representation/lowering/meanings.spite` and `low_intermediary_representation/numbers.spite`, as everywhere;
  run first of all by `proven_present`, so its facts feed the rest;
  its refusals are judged in `recorded_sites` in the order built, in `validators/high_intermediary_representation/literal_conversion`),
  and the builder's `note_a_literal_conversion`, `text_literal_read_into_an_enum` and `number_literal_read_into_an_enum`.
  It runs in every build, `--validate-unreached` and development builds too.
- **Checked by**: tests/literal_conversion_*; conformance/literal_conversion_*.

### A value proven present is a `T`

- **Status**: built (D1719): locals, attributes and answers, and the cast literals the proof above decides.
- **Rule**: a `T?` the compiler proves present is a `T` where it is read, with nothing written: a local every
  assignment of which in its function is present, an attribute of a program class whose default and every
  assignment anywhere in the built program are present, and a function of the program every `return` of which is
  present, at every call of it. A value is present when its type is not a `T?`, when it is a read of a proven local
  or attribute or a call of a proven function, or a `T` made a `T?` to fit; a read of the name itself (a copy
  assigning an attribute from the same attribute) and an `else` taken only when the name tested is null keep the
  proof. The proofs are run together until neither proves more, so a local holding a proven answer, or an answer
  returning a proven attribute, is proven too
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: `var shown: Monster? = Monster()`, never assigned null, reads `shown.name` with no narrowing; an
  `fallback`, `crash` or `if` on such a name is the "already narrowed" error: "'shown' is already narrowed by the
  proof that every value it can hold is present: remove this check".
- **Falls back**: not proven, and read as the `T?` it is declared, when any assignment may be null, a `T?`
  parameter is read, an attribute has no default or belongs to the library or to a `Spite.` class, an attribute of
  that name is assigned a `T?` through a `type`, or the function belongs to the library (whose answers are the
  contract every target keeps, D1721). A check in a file other programs load too (a package's) is neither refused
  nor removed, since another program may store `null` where this one never does (#711). The refusal of a check is made outside a generic class and a walk only,
  where a name's type may differ per instance; a check of a call (`crash find()`) is never refused, since a dropped
  answer must be used. A proven `Boolean?` is a condition, and a proven `Spite.Class` or function value held in
  an attribute or a local is called, with nothing written (D1746). A `while` on a proven name is refused like an
  `if`.
- **Lives in**: `proofs/proven_present`, which runs `proofs/present_assignments` and `proofs/present_answers` until
  neither proves more, before `recorded_sites`, recording `PresenceFacts` on the builder's context
  (`high_intermediary_representation/presence_facts.spite`); `proofs/present_values` accepts a use of a proven
  value, and `proofs/proven_checks` refuses a check of one (`statements.spite`: `note_a_check_of_a_proven_value`).
  When the builder refuses something before the proofs run, the proofs are made over the functions built so far,
  so that the earliest error is told.
- **Checked by**: tests/missing_values/proven_present_local, tests/missing_values/proven_present_attribute, tests/missing_values/proven_present_answer,
  tests/missing_values/proven_present_uses; tests/missing_values/proven_present_checked, tests/missing_values/proven_present_attribute_checked,
  tests/loops/proven_present_while_checked.

### A lookup every placement proves is present

- **Status**: built (#707 part 4, D3466; through a wrapper's brace, part 7, D3516).
- **Rule**: `tree_node.find_first_parent(Kind)`, on a node of class `C`, is present when every tag that places `C` has `Kind` above
  it, step by step up to the top: each holder is a `Kind`, or is itself placed only by tags that prove it. What a tag passes
  (`Call.passes_to`: a list the writer hands to the `children` of one class) is placed under the tag holding each brace of
  that class's `{children}` (and on through a brace inside another wrapper's tag). A list of children the
  program reads by itself proves nothing; one the compiler hands back to a brace that runs again (`_live_in_`) doesn't count
  as read. A tag
  whose holder is a root (placed by no tag, or made by code) can never have `Kind` above, and is the compile error
  `'C' is placed here with no Kind above it, and C.f reads tree_node.find_first_parent(Kind)`.
- **Buys**: `var camera = tree_node.find_first_parent(Camera)` then `camera.zoom` with no check, and a `crash camera` refused as
  already proven; a placement that cannot work is found while compiling.
- **Falls back**: the `Kind?` it is declared, when `C` or a class above it is made by code, placed by hand (an
  `append_child` or `insert_child` the program writes, one handed a value typed by a `type` or a union, or one on the `tree_node` of
  such a value, D3541), taken out by hand
  (`remove_from_parent()`), a class that writes its own `children`, or placed by a live block; when the lookup is read in a function the object's constructor or defaults
  reach (before its tag places it), or that the making of a class it is placed under, below `Kind`, reaches: through
  any call, another object's function, a function value of that many parameters, a member of a `type` by its name
  or a constructor (D3544, mortaro/spite#715); and when the class is placed by no tag. Where a proven lookup is not
  folded, its answer is still tested where it is read, so a proof that is wrong halts with
  `spite: 'tree_node.find_first_parent(Camera)' was proven present by where its class is placed, but it found nothing there: the
  object was read before its tag placed it, at ...` (D3545).
- **Lives in**: `proofs/placed_lookups`, run by `proven_present` right after the cast literals; it marks the
  call (`Values.Call.is_proven_placed`, read by `PresenceFacts.is_present`) and hands each root placement to
  `validators/high_intermediary_representation/placed_lookup`. The desugarer marks what tags wrote
  (`CallExpression.is_written_by_the_compiler`, carried to `Values.Call` and `Values.MakeObject`), and what a brace of
  passed children places (`places_what_was_passed`, `may_drop_what_was_passed`). For a proven lookup it also counts
  how many parents up the nearest `Kind` is from each placement (`steps_of`): one distance is kept on the call
  (`placed_steps`), which `folded_lookups` turns into that many parent reads
  ([optimizations.md](optimizations.md#a-lookup-at-one-distance-reads-its-parents)); otherwise the call
  walks.
- **Checked by**: tests/classes/a_tag_places_its_object_through_node, tests/constructors/a_passed_child_is_made_where_the_brace_is,
  tests/templates/passed_children_go_through_another_wrapper; tests/programs/a_placement_with_nothing_wanted_above_it,
  tests/missing_values/a_proven_lookup_is_not_checked_again, tests/programs/a_passed_child_placed_with_nothing_wanted_above_it,
  tests/loops/a_lookup_read_through_another_object_while_made_stays_nullable,
  tests/missing_values/a_lookup_read_through_another_object_after_placing_is_proven.

### An object of an unknown class is one its type can hold

- **Status**: built (mortaro/spite#1922).
- **Rule**: `append_child(coat)` places an object that is a `Coat` and may be any class that fills it, so each of those classes is
  placed by code and [its lookups](#a-lookup-every-placement-proves-is-present) aren't proven. Every other class keeps its proof.
  A union names its classes. A `type` has the classes [the whole program fills it with](#a-shape-is-a-call-to-each-class-that-fills-it),
  which are all known when this proof runs, after the last function is built.
- **Buys**: a tree of `Coat`s that a program fills by hand takes nothing from the tags of another tree.
- **Falls back**: no lookup is proven when the type can hold something that isn't a class of the program.
- **Lives in**: `proofs/placed_lookups` (`place_by_hand`, `classes_it_can_be`).
- **Checked by**: tests/proofs/a_piece_of_another_tree_keeps_where_tags_stand,
  tests/proofs/a_piece_of_an_unknown_class_takes_what_it_can_be.

### A tree changed through a kept node counts too

`gun.tree_node.remove_from_parent()` takes the proof from `Gun`. So does this, where the node is in a local first:

```gdscript piece
var node = gun.tree_node
node.remove_from_parent()
```

The proof remembers whose node a local was given, every time it's given one. A node that comes as an argument, from an attribute or as an answer can
belong to any class its `TreeNode<Piece>` can hold, and each of them loses the proof. Placing through such a node takes it from the class of what is
placed. A function of the node that is kept as a value (`var leave = gun.tree_node.remove_from_parent`) can be called anywhere, so no lookup stays proven.

Only changes count. A node that is kept to read through it takes no proof.

### A deep copy reaches only what the copied tree can hold

- **Status**: built (mortaro/spite#1922).
- **Rule**: a copied object stands alone or in the copy of its tree, so a class that a deep copy can reach is made by code, and
  [its lookups](#a-lookup-every-placement-proves-is-present) aren't proven. Every other class keeps its proof. The copy of a tree
  names all of them: a place holds its owner by the type `Placed`, so `_deep_copy_in` is written for each class that can stand
  in a tree. Most of these never run, and the proof puts them aside. It starts from the copies the program asks for and reads the
  `_deep_copy_in` of the class, of what its attributes and lists hold (for a `type` or a union, each class that fills it), and of
  what stands below it: what a tag, a brace or `append_child` places there, and what is placed under an object whose class isn't known.
- **Buys**: `crate.deep_copy()` leaves `find_first_parent(Camera)` of a `Gun` proven when no `Crate` can hold a `Gun`.
- **Falls back**: no lookup is proven when what a copied object can hold isn't known: something of an unknown class is placed
  below it, or it holds another object's `tree_node`, whose copy brings that object along.
- **Lives in**: `proofs/placed_lookups` (`read_the_copies`).
- **Checked by**: tests/proofs/a_copy_of_another_tree_keeps_where_tags_stand, tests/proofs/a_copy_that_can_hold_a_tag_takes_its_proof,
  tests/proofs/a_copy_that_holds_another_place_takes_every_proof.

### A reload keeps only what the running program proved

- **Status**: built (D3620, replacing D1746's "a live build proves no attribute").
- **Rule**: a development build proves what a plain build proves,
  over the code the program runs, so it accepts every program a plain build accepts. A proof about an attribute
  ([present](#a-value-proven-present-is-a-t), or [a number nothing writes](#an-attribute-nothing-writes-is-read-as-its-default))
  also rests on what the running objects hold, so the manifest beside the executable lists them (`present` and
  `number` lines), and the compile of a reload or of a REPL line keeps such a proof only when the running program
  had it too, the same number included. Every other proof is made again over the whole new program, and a reload or
  line that breaks one is refused with the error it causes, while the program keeps running.
- **Buys**: the same program builds in every build kind; a null or a number an older version of the program left in
  a running object is never read under a proof it does not meet.
- **Falls back**: an attribute the running program did not prove keeps its narrowing in the reload: a check of it is
  written and is not the "already narrowed" error.
- **Lives in**: `proofs/present_assignments` (`was_present_running`) and `high_intermediary_representation/attribute_uses.spite`
  (`was_proven_running`); `outputs/reload_facts.spite` writes the manifest lines.
- **Checked by**: tests/reloading/proven_present_hot_reload, tests/reloading/proven_present_repl, tests/reloading/hot_reload_proves_ranges.

### A class test narrows its block

- **Status**: built, wider than the old rule.
- **Rule**: `if value == Monster { }` narrows the block to `Monster`, on a name, a member path, or a side of an
  `and`; a null tests false; in a generic class a test that cannot hold folds to false; `!=`, the `else` and a
  leaving `if` narrow nothing ([values_and_types.md](../../documentation/values_and_types.md#unions)).
  A value that is itself a class (a `Class`, a declaration's `.class`) or a declared answer (`.returns`) narrows to nothing but
  present: the test says which class it is, not that it is an object of it
  ([reflection.md](../../documentation/reflection.md#a-class-held-is-no-object-of-it)). So `attribute.class == X` proves nothing of
  `attribute.value`, since a fact holds only for the path it names; `attribute.value` is an `X` there because each copy of the
  walk knows its attribute's type and folds the test.
- **Buys**: a member's attributes and functions are read inside the block.
- **Falls back**: a member read without the test is refused; use a `switch`.
- **Lives in**: embedded, `statements.spite` (`read_a_binary_fact`, `is_a_class_itself`), `operators.spite` (`class_test_value`, `same_class`).
- **Checked by**: tests/testing/class_test, tests/generics/generic_class_test, tests/generics/codegen_class_test, tests/testing/null_class_test_false,
  tests/attributes/tested_classes, tests/generics/a_class_held_is_compared_and_stays_a_class, tests/templates/a_class_tested_in_a_walk_proves_the_value;
  tests/templates/class_test_not_member, tests/classes/a_class_held_has_nothing_of_its_objects.

### Every way through a test reaches a crash

A test that ends without a [`crash`](../../documentation/testing.md#every-way-through-a-test-reaches-a-crash) has checked nothing, so a test run refuses it.
`tests_reach_a_crash` walks each test the builder built, before any pass changes it, and keeps two answers for the way it is on: whether it still
goes on, and whether it has reached a `crash`.

- A `crash` is an `If` that says what it crashes unless, or a `Stop`.
- An `If` has reached one when every side that goes on has. A `while` has when its condition calls something that does, and never by its body, which may
  run zero times.
- A call has when the called function reaches one on every way itself. Functions of the library don't count: a read past the end that halts is not
  what the test wrote down. A function that calls itself is taken as reaching one
  until another way says it doesn't: a chain of calls that ends does so on one of the other ways. When a function turns out not to, every yes found
  since the first function still being followed is worked out again, since it may rest on that one. Once that first one is answered, its yeses are final.
- A `return` before that is the way out, and its line is the one in the error. Without one the error is at the test itself.
- `Program.exit` is a way out like a `return`, in the test and in a function that should reach the `crash` for it. A call to a function that ends the
  program somewhere inside isn't followed: much of what a program tests may do that when something is wrong.

A `fallback` that was false already while compiling is a block marked `is_a_decided_fallback`. When the test always comes to it before its first `crash`, the test
is skipped. One that was true already leaves an `If` whose condition never holds, so its branch is no way out: the test goes on as if the line weren't there.
The names and places of all skipped tests are written into the text that `Spite.TestRun` hands to `Test._take_the_notes`. Only a build with `--test` registers this proof.

### Every path ends in a `return`

- **Status**: built.
- **Rule**: a path ends at a `return`, a bare `crash`, an `if`/`else` whose branches both end, a `switch` whose every
  case ends, or a folded condition whose taken branch ends; a function that answers something and
  has a path that reaches its end is refused ([failure.md](../../documentation/failure.md#fallback-is-a-guard)).
- **Buys**: no caller gets a value nobody wrote.
- **Falls back**: refused, "'...' answers ..., but ... it reaches its end without a 'return' ...: end that path with
  'return <value>', or with 'crash' if it cannot happen".
- **Lives in**: `validators/high_intermediary_representation/missing_return`, run by the builder on each function
  body, asking `high_intermediary_representation/building/endings.spite` (`always_leaves`) whether a path leaves.
- **Checked by**: tests/programs/falling_end; tests/paths/every_path_returns, tests/loops/control_while_running.

### A fallback answers what its answer type builds with no arguments

- **Status**: built.
- **Rule**: a `fallback` whose condition fails returns what the function's answer type builds with no arguments
  (D1765): nothing, `null` for a `T?`, `0` for a number, `false`, `""`, an empty collection, or the object of a class
  with no constructor or a constructor without parameters. It is refused where the answer type has no such value (an
  enum, a class whose constructor takes arguments, a singleton) and in a constructor; an `if` that only returns that
  value, or a last `if` with no `else` or one with only that value after it, is refused naming the `fallback`
  ([failure.md](../../documentation/failure.md#fallback-is-a-guard)).
- **Buys**: a guard written once, whose answer the answer type states.
- **Falls back**: refused, "'fallback' returns what the answer type builds with no arguments, and a ... has none ...".
- **Lives in**: `desugaring/typed/fallbacks.spite` (`plain_return`, `is_built_with_no_arguments`), the proof `proofs/guard_asserts`,
  judging every `fallback` whose answer type has no such value and every `if` the builder recorded
  (`note_a_terminal_if`), and `validators/tree_rules/default_guard`.
- **Checked by**: tests/failure/fallback_answers, tests/enums/default_answer_enum,
  tests/failure/fallback_built_with_arguments, tests/constructors/default_guard, tests/proofs/returning_guard,
  tests/proofs/empty_collection_guard, tests/conditions/terminal_if, tests/foreign/files_of_the_library, tests/constructors/fallback_in_constructor,
  tests/constructors/constructor_guard, tests/other_languages/guard_de_morgan, tests/loops/guard_inside_loop.

### Ifs that can't both be true are one chain

- **Status**: built.
- **Rule**: `if`s in a row whose conditions can't both be true are written `if`/`else if`, and the last one, when it asks the exact
  opposite of an earlier one, `else`. Two conditions exclude each other when one path is compared with two different constants,
  enum values or classes, or one is the exact opposite of the other; in an `and` one side is enough, in an `or` every side must
  exclude. Decimals are never compared. Nothing a body or a call in it writes may change what a later condition reads, so the
  run is judged when the whole build is known.
- **Falls back**: the `if`s stay as they are: when every body leaves the function, when a body holds an `if` with an `else`, when
  the branches would share a call under a final `else`, or when a write can't be ruled out.
- **Lives in**: `proofs/guard_asserts/if_runs.spite`, `building/exclusive_conditions.spite`, `fixes/after_building/if_chain`.
- **Checked by**: tests/conditions/ifs_never_both_true_are_one_chain, tests/proofs/a_chain_asks_nothing_twice,
  tests/proofs/a_chain_inside_a_choice_stays_apart, tests/conditions/a_body_that_leaves_needs_no_else, tests/paths/ifs_that_stay_apart.

### A text only used as a path is a `Path`

- **Status**: built.
- **Rule**: a text is a path when what it is given to becomes a `Path`, followed through locals, attributes, parameters and
  answers, never by its name. A declaration is rewritten only when all it is given is a literal or already a `Path`; elsewhere the
  text is refused where it becomes one. A path cut by hand (`"{path}".split("/").last`, `name.ends_with(".png")`, `name.split(".").first`,
  `"{folder}/{name}"`) is written as the question that `Path` answers when both give the same for every text the path is made from, each of
  which is a literal that was tried both ways, or when the ending was asked before. `split` and `ends_with` on a text like that don't keep
  it a text.
- **Falls back**: where a literal would answer something else (`.gitignore` asked by its text ends with `.gitignore`, and its `extension` is
  empty) or a value from outside can arrive, the cut by hand is refused with the question to write, and the milder ones stay as they are.
  A function kept as a value, a member of a `type`, a generic class, the library's own files and the texts of a `Build`
  are left alone. A release writes [the value of a `Build` setting](optimizations.md#build-settings-are-constants) in its place, so there
  nothing can follow it, and both kinds of build answer the same.
- **Lives in**: `proofs/path_texts` (`flow.spite` follows what is handed on, `hand_cut.spite` tries a cut both ways, `held_names.spite` finds
  the names that hold its parts), `validators/high_intermediary_representation/path_text`,
  `fixes/after_building/path_text`.
- **Checked by**: tests/strings/a_text_only_used_as_a_path_is_fixed, tests/paths/a_path_from_outside_is_asked, tests/settings/a_path_setting_stays_a_text_in_development,
  tests/strings/a_text_that_is_no_path_stays, tests/strings/a_name_handed_on_until_it_is_a_path_stays_a_text,
  tests/paths/a_path_cut_by_hand_asks_the_path, tests/paths/a_text_cut_by_hand_becomes_a_path, tests/paths/a_known_name_is_joined;
  tests/paths/a_name_that_may_be_rooted_is_not_joined, tests/paths/the_ending_of_a_hidden_file_is_asked,
  tests/paths/a_path_cut_by_hand_another_way_stays, tests/paths/a_text_for_a_path_is_left_alone.

### A switch covers every case

- **Status**: built.
- **Rule**: a switch over a union covers every member; over a `T?` of a class or a union it covers the class (or
  every member) and `Null`; over an enum or a `Boolean` every value. There is no `_:`, and a switch over a whole
  number or a text is refused; a repeated case is an error
  ([control_flow.md](../../documentation/control_flow.md#switch-over-values),
  [values_and_types.md](../../documentation/values_and_types.md#unions)).
- **Buys**: a member, a value or a null added later cannot be forgotten.
- **Falls back**: refused, "this switch over '...' has no case for ...: add the cases"; over a `T?`, "this switch
  over 'target' has no case for Null: 'target' is a Monster?, and a switch over a 'T?' covers its value and null, so
  a null cannot be forgotten; add the cases".
- **Lives in**: the proof `proofs/switch_cover`, which judges every switch the builder recorded before writing it as
  `if`s (`context.switch_sites`, from `switches.spite`: `check_the_cover`, `check_the_nullable_cover`) with the
  validator `validators/high_intermediary_representation/switch_cover`; a case of the wrong kind is still refused
  while building the case, and `validators/tree_rules/switch_cases` checks the written cases.
  A switch is built as a chain of `if`s, so its cover is judged while it is built.
- **Checked by**: tests/enums/missing_switch_case, tests/enums/control_switch_enum_missing,
  tests/enums/control_switch_number_no_rest,
  tests/enums/control_switch_text_no_rest, tests/enums/switch_rest_case, tests/enums/switch_rest_refused, tests/enums/switch_on_text, tests/enums/switch_one_exception,
  tests/enums/switch_rest_not_last, tests/enums/switch_same_as_rest, tests/enums/value_switch,
  tests/enums/control_switch_value_on_nullable, tests/enums/nullable_switch_without_null; tests/enums/rest_case,
  tests/enums/value_switch, tests/enums/nullable_switch_null_case.

## Indices and numbers

### A proven count or bound proves a read

- **Status**: built.
- **Rule**: `index < list.count` (also `- k`, `count() > index`, a count kept in a `var`), with any call-free
  index (`code - 32 < glyphs.count` proves `glyphs[code - 32]`), `base + k < list.count` for k from 1 to 63, and
  the count facts `== k`, `>= k`, `> k`, `!= 0` and `not is_empty()` (at most 64 indices) prove `list[...]`, in
  `fallback`, `crash`, `if`, `while`, the right of an `and`, and after an `if` that leaves
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: a proven read answers `T`, not `T?`.
- **Bounds written with `<=`**: `crash p + k <= list.count` (in a `fallback`, a `crash` or an `if`), and the `if
  p + k > list.count` that leaves, prove `list[p]` to `list[p + k - 1]`, as `p + (k - 1) < list.count` would.
- **In a `while`** (D1448): a `<=` bound and the count facts prove the reads of its body as they do after a `crash`:
  `while at + 3 <= values.count` proves `values[at]` to `values[at + 2]`, `while queue.count > 1` proves
  `queue[0]` and `queue[1]`, and `while not queue.is_empty` proves `queue[0]`, until the body takes an item.
- **A count kept in a `var`** proves only until a call that may shrink its list: past one, the read is refused as in [A call keeps a proof it cannot change](#a-call-keeps-a-proof-it-cannot-change).
- **Falls back**: an unproven read is a `T?`; where a `T` is needed it is refused, "'...' may be missing, since every
  '[ ]' answers a 'T?' ...: ..., or prove the count first, 'crash list.count > 2'".
- **Lives in**: the proving is building, since it decides whether a read is a `T`: `loops.spite`
  (`read_a_binary_bound`, `read_a_counted_list`, `whole_index_of`), `statements.spite` (`read_a_counted_member`,
  `read_a_turned_bound`, `note_a_counted_list`, `forget_after_a_shrinking_call`), `collections.spite` (`index_value`, `proven_by_its_path`); the
  refusal of an unproven read where a `T` is needed is the proof `proofs/present_values`.
- **Checked by**: tests/lists/count_bound_proofs, tests/proofs/bound_proofs, tests/lists/count_in_name_proves, tests/lists/structural_index,
  tests/loops/proof_again_in_loop, tests/lists/compared_count_proves_read, tests/loops/while_bound_facts,
  tests/loops/while_not_empty_proves_the_first; tests/lists/index_reads, tests/loops/a_while_forgets_the_first_its_body_takes,
  tests/proofs/bound_proofs_undone, tests/dictionaries/count_proves_no_key, tests/lists/count_undoes_proof,
  tests/lists/structural_index_undone, tests/lists/proven_index_check, tests/lists/call_in_index,
  tests/proofs/indexable_unproven.

### An index that is never negative

- **Status**: built for local counters (mortaro/spite#1429).
- **Rule**: a local counter is a local that is no parameter, whose every `var` starts at a whole number, another
  counter, or a sum or product of them, and whose every assignment is one of those or itself plus one of those
  (`index = index + 1`). It is never below the smallest of its starts. The whole function is read once for it.
- **Buys**: what [a counter that starts above 0](#a-counter-that-starts-above-0-proves-the-places-below-it) proves.
- **Falls back**: a local with any other start or assignment, a parameter, and an attribute have no known bottom.
- **Lives in**: `high_intermediary_representation/building/never_negative.spite` (`counted_lowest_of`, `lowest_start_in`).
- **Checked by**: tests/lists/a_counter_from_one_reads_the_place_before_it.

### A counter that starts above 0 proves the places below it

- **Status**: built (mortaro/spite#1429).
- **Rule**: a bound `place < list.count` (also with a count kept in a `var`) on a counter whose every start is at
  least k proves `list[place - 1]` to `list[place - k]` as well, for k up to 64, until `place` is assigned.
- **Buys**: `names[place - 1]` in a loop that starts at 1 is a `T`, not a `T?`.
- **Falls back**: a counter that may start at 0 proves only `list[place]`, and `list[place - 1]` stays a `T?`.
- **Lives in**: `high_intermediary_representation/building/loops.spite` (`note_the_places_below`), beside the bound
  readers `read_a_counted_list` and `read_a_counted_local`.
- **Checked by**: tests/lists/a_counter_from_one_reads_the_place_before_it,
  tests/lists/.programs/a_counter_from_zero_does_not_read_the_place_before_it.

### A proven read halts outside its list

- **Status**: built.
- **Rule**: a read proven by a bound or a count keeps one never-taken test against the list's length, which halts
  naming the read: a bound proves only the top of an index, and the list may have changed
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: a wrong or stale proof halts, never reads out of bounds.
- **Falls back**: "spite: '...' is outside its list: a bound proves only the top of an index, and this one is below 0
  or the list changed, at ...".
- **Lives in**: `low_intermediary_representation/lowering/list_reads.spite` (`read_the_item`), and the low proof
  `proofs/bounds_proven_by_signed_tests`, whose facts let the pass `low_optimization_passes/proven_bounds` drop the
  test where a signed test of the same values and a never negative index already prove it.
- **Checked by**: tests/missing_values/proven_read_outside.

### A proven count or bound proves a read of a width

- **Status**: built.
- **Rule**: `buffer.read_<number>_at(p)` of width w (1 for `tiny` and `byte`, 2 for `short`, 4 for `integer` and
  `float`, 8 for `long` and `double`) answers the number, not a `T?`, where `buffer[p + w - 1]` is proven: by a
  bound (`while p + 3 < bytes.count`), a count, or a `<=` bound (`crash body + 10 <= header.count` proves the
  reads at `body`, `body + 4` and `body + 8` up to a short). The position is a name, a name plus a literal, or a
  literal ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: a header or a record is read with one bound, and each read is a number.
- **Falls back**: the read is a `T?` the program narrows. A proven read still answers null below 0 or past a
  changed buffer, and then halts: "spite: 'header.read_integer_little_endian_at(body)' is outside its list: a
  bound proves only the top of an index, and this one is below 0 or the list changed, at ...".
- **Lives in**: `high_intermediary_representation/building/width_reads.spite`, which reads the facts the bound
  recorded (`loops.spite`, `read_a_bound_at_most`).
- **Checked by**: tests/bytes/list_byte_numbers; tests/bytes/byte_reads (the refusals).

### An index built from loop counters is proven by one guard

- **Status**: built (D1449, mortaro/spite#161).
- **Rule**: the guard `rows * stride <= list.count` (a `fallback`, a `crash`, or the `if rows * stride >
  list.count` that leaves) proves two shapes of reads:
  - with `while row < rows` and inside it `while column < stride`, `list[row * stride + column]` in the inner loop:
    `row * stride + column` is below `rows * stride`. The four are names.
  - with a `stride` written as a number and `while row < rows` alone, `list[row * 16 + 4]`, and
    `buffer.read_<number>_at(row * 16 + 4)` when the number read ends inside the 16. The offset is a written number, or
    left out.

  Assigning `rows` or `stride`, or a call that shrinks the list, forgets the guard; assigning `row` or `column` forgets
  the read ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: the cells of an area and the records of a buffer are read with one guard, each a `T`, and the loop tests
  nothing: neither that the product fits, nor that the sum does, nor that the read is inside.
- **Falls back**: the read is a `T?` and is narrowed, or refused where a `T` is needed. The guard proves only the top:
  a negative counter halts at the read, as every proven read does ("... is outside its list ..."). A stride that is an
  attribute's name (`row * _record_bytes + 4`) is not read: the read is a `T?`.
- **Lives in**: `high_intermediary_representation/building/windows.spite` (`note_an_area`, `read_the_areas`,
  `read_an_area_cell`, `area_holding`), beside the window it extends: the outer loop's condition marks its counter in the
  scope of its body, and the inner loop's condition proves the cell where that mark still holds. The tests go in
  `proofs/register_ranges/areas.spite`, after the ranges are known: a compare or a sum is settled where the guard's way in
  dominates it, the row was tested below the rows since its last write and is never negative, and the offset or the
  column ends inside the stride. It reads registers and not names, so a program that narrows the read itself gains the
  same. `low_optimization_passes/checked_ranges` then takes the tests out.
- **Checked by**: tests/missing_values/area_guard_proven, tests/proofs/area_guard_cells, tests/optimizing/a_read_at_a_record_is_proven_by_one_guard,
  tests/conditions/a_read_a_guard_does_not_cover_is_still_missing;
  tests/proofs/area_record_too_wide, tests/proofs/area_record_of_another_step,
  tests/proofs/area_record_undone_by_its_counter.

### An index offset by a base is proven by one guard

- **Status**: built.
- **Rule**: the guard `base + width <= list.count` (a `fallback` or a `crash`), or the `if base + width >
  list.count` that leaves, with `while counter < width`, proves `list[base + counter]` inside the loop, base and
  width and counter being names. Assigning `base` or `width`, or a call that shrinks the list, forgets the guard
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: a slice of a list is read with one guard.
- **Falls back**: the read is a `T?` and is narrowed. The guard proves only the top: a negative base or counter
  halts at the read, as every proven read does ("... is outside its list ...").
- **Lives in**: `high_intermediary_representation/building/windows.spite`, called by `statements.spite` (the leaving
  `if`, the `fallback`), `crashes.spite` (the `crash`) and `loops.spite` (the loop condition).
- **Checked by**: tests/lists/list_base_counter.

### A counted loop reads its items unchecked

- **Status**: partly built (done differently).
- **Rule**: inside `while index < values.count` with the counter stepped last, the count is read once and the
  items with no test; a second list indexed by the counter is [tested before the loop](#one-limit-stands-for-the-counts-of-several-lists)
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)). A window read
  `values[at + k]` is proven by a test of `at + m` against the same count on the one way into it, `k <= m`, with
  `at` never negative and not written in between, so `while at + 2 < values.count` proves `values[at]`,
  `values[at + 1]` and `values[at + 2]`; and a test of a compare's answer against zero (what `crash values[pick]`
  writes) proves as the compare does, its sides turned around.
- **Buys**: a tight loop over numbers costs a load per item.
- **Missing**: a second list that is tested after something else of the pass was decided, in an `if` for example, keeps its test.
- **Falls back**: each read keeps its unsigned test.
- **Lives in**: the low proof `proofs/bounds_proven_by_signed_tests`, run on the low representation before the
  pass `low_optimization_passes/proven_bounds` twice in each cleaning (once early, and once after the loop's
  invariant loads have moved out and equal loads are merged, when the count read by the loop's test and by the read
  have become one register), which records on each function the unsigned bound
  tests a signed test, or an unsigned test of the same values that passed, already proved and the sign tests a
  never negative value decides; the pass only writes what
  it recorded. With `lowering/list_reads.spite`, `low_optimization_passes/loop_invariants` and
  `low_optimization_passes/vector_loops`.
- **Checked by**: tests/loops/counted_loops, tests/paths/strided_counted_loops, tests/programs/decided_comparisons, tests/testing/window_reads_one_test.

### A test further up proves a bound too

- **Status**: built (mortaro/spite#162).
- **Rule**: the test that proves a read needn't be the last one before it. The search goes from the read upwards, past every test about something
  else, to one of the same index and count. Where two ways meet, as after an `if`, it goes on from the block that both came through. It gives up
  as soon as a block on any of these ways writes the index or the count, so a loop that steps the index ends the search.
- **Buys**: with `crash weights[index] != null` between `while index < values.count` and `values[index]`, the second read is still not tested. Before,
  the search ended at the first test it met.
- **Falls back**: the read keeps its test.
- **Lives in**: `proofs/bounds_proven_by_signed_tests/study.spite` (`proven_by_a_signed_test`, `block_above`).
- **Checked by**: tests/optimizing/a_second_list_is_tested_before_the_loop.

### One limit stands for the counts of several lists

- **Status**: built (mortaro/spite#162).
- **Rule**: in `while index < values.count` whose pass begins with a test of the same index against another count (`crash weights[index] != null`), the
  smaller of the two counts proves both. A pass below it needs neither test. The first pass at or above it asks what the source asks: the
  loop's own test, and then the pass from its beginning with every test in it. When all of them but the last hold, the last one can't, so it isn't
  asked, and no way leads from there back into the loop: inside it no register is spent on the counts.
- **Needs**: an index that is never negative and isn't written before the test, two counts that are made before the loop, and a loop without another
  loop in it. Up to 16 instructions may stand between the loop's test and the last test of a count, since they are written twice.
  And a register for the limit. One of the counts leaves it its own when the loop reads that count in nothing but its tests, since those are gone: the
  count then waits in the frame. Otherwise at most seven of the whole numbers and addresses the loop uses are held at the same time, four when it calls something.
- **Buys**: [a second list is tested before the loop](optimizations.md#a-second-list-in-a-counted-loop-is-tested-before-the-loop), and a third one with it.
- **Falls back**: the pass keeps its tests. In a loop that fills its registers they cost less than a total that has to wait in the frame.
- **Lives in**: the low proof `proofs/limits_before_the_loop`, which notes the loops for the pass `low_optimization_passes/limited_loops`.
- **Checked by**: tests/optimizing/a_second_list_is_tested_before_the_loop.

### An index below a count is at most one less

- **Status**: built.
- **Rule**: `index < count` on the one way into a block proves `index <= count - 1` there, the test a `Buffer`'s
  reads and writes make (`_inside`), when neither is written in between and the subtraction halts instead of
  wrapping. Only a signed test proves it, since a count below zero would be above every index of an unsigned one. The
  subtraction then fits by itself (its count is at least 1), so it goes with its overflow check.
- **Buys**: `while index < buffer.filled_bytes { total = total + buffer[index] ... }` costs a load per byte.
- **Missing**: a width of more than one byte (`index <= count - 4`); and where the subtraction is made in another block than the test, its
  overflow check stays, once a round.
- **Falls back**: the read keeps its test.
- **Lives in**: the low proof `proofs/bounds_proven_by_signed_tests` (`decide_the_lowered_bound`), beside [a counted
  loop's](#a-counted-loop-reads-its-items-unchecked). The loop's count and the read's count become one register only
  after the last copies are merged, so the bounds are settled once more there (`ProvenBounds` runs again after `PackedPairs`).
  A loop that writes the buffer is proven the same way, since [a byte written is no attribute's
  memory](optimizations.md#the-bytes-of-a-buffer-are-no-attributes-memory).
- **Checked by**: tests/optimizing/a_buffer_read_in_a_counted_loop_tests_nothing,
  tests/optimizing/a_buffer_written_in_a_counted_loop_tests_nothing, tests/optimizing/a_number_changed_on_the_way_is_still_never_negative.

### A test a dominating test already made is answered

- **Status**: built.
- **Rule**: a comparison made in its branch's own block or in a block that dominates it, of two registers each written once (or parameters) whose
  writes dominate an earlier branch on the same comparison of the same registers (or its opposite: `<` against
  `>=`, `==` against `!=`), is answered while compiling when the block one side of that earlier branch enters has no
  other way in and dominates the later branch. The answer is that side's: the comparison is answered when it is
  made in the branch's block, and the branch itself is decided when it is made in another. A decimal comparison is
  answered by the same comparison of the same decimals; only `==` and `!=` count as opposites (a `NaN` makes `<`
  and `>=` both false).
- **A register written more than once** (a loop's counter) is compared again with the same answer when the earlier comparison
  stands in its branch's own block, the later one too, and no block on a way from the entered block to the later comparison
  writes the register, nor what follows the one or comes before the other in its block (`still_holds`). Every such way starts
  at the entered block, since it dominates the later one, and coming round the loop makes the earlier test again.
  The ways are only walked for an earlier test of the same registers with the same answer.
- **Buys**: a second bound test of an index already tested (`crash values[at]` then `values[at]`) and any repeated
  test of the same values are not made; the branch becomes a jump.
- **Missing**: a function of more than 2000 blocks; an index beside the tested one. `weight_of(index - 1)`, copied into
  `while index < cells.count`, tests `index - 1` against the count again, and so does `weight_of(index + 1)` below
  `cells.count - 1`.
- **Falls back**: the test is made again.
- **Lives in**: the low proof `proofs/dominating_tests`, run in each cleaning and when the bounds are settled
  (`ProvenBounds` runs again after `PackedPairs`), after the signed-test proof, which
  adds its answers to the same record on each function; the pass `low_optimization_passes/proven_bounds` writes
  them (the comparison becomes its constant answer) and the folding and jump threading after it take the branch.
- **Checked by**: tests/testing/dominated_tests,
  tests/optimizing/a_test_made_before_a_copied_function_is_not_made_again,
  tests/compiling/many_tests_of_counters_take_the_work_they_ask.

### A proven divisor is not checked

- **Status**: built (by ranges, wider than the old rule).
- **Rule**: a divisor that is a non-zero constant, or whose range leaves out 0 (and -1 when the dividend may be the
  smallest value), is divided with no test ([values_and_types.md](../../documentation/values_and_types.md#numeric-types-and-the-casting-rule)).
  A local tested `!= 0` (`crash parts != 0`, `if parts == 0 { return }`, the block of `if parts != 0 { }`) is not zero
  until it is assigned, which a range cannot say, so the ranges keep it as a fact beside the range (D1450); it is
  divided with no test when its range also leaves out -1 or the dividend's range leaves out the smallest value.
  An attribute path through locals and `this` (`parts`, `config.parts`) tested `!= 0`, `> 0` or `< 0` is not zero
  in the same way until any attribute is assigned, a local it starts at is assigned, anything is called or made,
  a wait, or a loop's next pass; a call on the right of an `and` undoes what its left side proved (D1514).
- **Buys**: no zero test on a division.
- **Missing**: nothing.
- **Falls back**: the test stays, "spite: '...' divided by zero, at ...".
- **Lives in**: the proof `proofs/ranges` (`prove_the_divisor`, `prove_a_divisor_not_zero`), a speed proof run after
  the acceptance proofs, whose fact the lowering reads (`is_divisor_proven`).
- **Checked by**: tests/numbers/division_by_zero, tests/programs/divisions, tests/programs/smallest_divided, tests/lists/divisor_not_zero,
  tests/missing_values/divisor_attribute_proven.

### A divisor written as zero is an error

- **Status**: built.
- **Rule**: a whole-number `/` or `%` whose divisor is a constant expression equal to zero is refused
  ([values_and_types.md](../../documentation/values_and_types.md#numeric-types-and-the-casting-rule)).
- **Buys**: a division that always halts never compiles.
- **Falls back**: refused, "'...' divides by zero, which always halts the program ...".
- **Lives in**: `validators/high_intermediary_representation/division_by_zero`, handed the folded divisor by
  `operators.spite` (`binary_value`, `judge_a_division`).
- **Checked by**: tests/numbers/division_by_constant_zero, tests/programs/remainder_by_folded_zero.

### Arithmetic that does not fit halts

- **Status**: built.
- **Rule**: every whole-number `+`, `-`, `*`, unary `-` and the smallest value divided by -1 halt if
  it does not fit (a narrowing is judged while compiling, [below](#a-number-that-may-not-fit-is-narrowed)); the step of a counter under its bound carries no check, nor does constant arithmetic; a `Long` below another `Long` nothing is known about has room for one more, and one above another has room for one less, so `counter + 1` under `counter < limit` has no check whatever `limit` is; constant
  arithmetic that does not fit is a compile error
  ([values_and_types.md](../../documentation/values_and_types.md#numeric-types-and-the-casting-rule)).
- **Buys**: no wrapped number is ever read.
- **Missing**: nothing known. Interactive builds prove ranges like
  every build: a range is about a function's own locals, which nothing typed at the REPL and no reload writes. The constant overflow error is made for `Integer` arithmetic only, as the old compiler made it: other
  widths are folded in their own type and checked where they are narrowed.
- **Falls back**: the check stays, "spite: '...' does not fit in an Integer (...), at ...".
- **Lives in**: the lowering (`conversions.spite`: `check_the_range`), the generator
  (`emit_a_cold_stop`), and the counter proof in `proofs/ranges` (`room_beside.spite` for a `Long` beside an unknown one).
- **Checked by**: tests/programs/counter_room,
  tests/optimizing/a_long_counter_under_its_bound_is_not_checked, tests/numbers/integer_overflow, tests/numbers/unsigned_overflow,
  tests/numbers/negate_overflow, tests/programs/smallest_divided, tests/programs/smallest_absolute; tests/numbers/constant_overflow,
  tests/conditions/literal_does_not_fit, tests/bytes/byte_minimum_literal_does_not_fit.

### A number that may not fit is narrowed

- **Status**: built.
- **Rule**: a number put into a narrower one goes through that class's cast, which answers `null` when the value
  does not fit (D1895). Into a `T?` it is that `null`; into a plain number it is refused unless the ranges prove it
  fits, so the failure moves from run time to compile time. A decimal into a whole number, and a `Double` into a
  `Float`, are written on their own line, a declaration or an assignment, never as an argument, a `return` or an
  operand (D1896, D1899) ([values_and_types.md](../../documentation/values_and_types.md#a-number-that-may-not-fit-is-narrowed)).
- **Buys**: no narrowing halts at run time; a narrowing the ranges prove has no check at all, into a `T?` too, where
  it is present with no test, and a `crash`, `fallback` or `if` on a local only such narrowings assign is answered by
  the high pass `answered_facts` and left out with its cold path
  ([optimizations.md](optimizations.md#a-check-of-a-narrowing-the-ranges-prove-is-not-made), #596).
- **Falls back**: refused, "this value is an Integer, which may not fit in a Tiny: write 'var converted: Tiny? =
  value' on its own line ..., or bound the value first with a condition ('if value >= smallest and value <= largest
  { }')", the condition naming only the side the value can pass (`value <= largest` for an `UnsignedInteger` into an
  `Integer`, `value >= smallest` for an `Integer` into an `UnsignedInteger`, both for a decimal, which
  [a range bounds](#a-range-proves-a-decimal-fits) only from a comparison that holds), or "this value is a Float, which loses its fraction in an Integer: write 'var
  converted: Integer? = value' on the line above, and narrow that".
- **Lives in**: `proofs/ranges` (`prove_a_conversion`, which records each narrowing as a
  `HighIntermediaryRepresentation.NarrowingSite` and whether its range fits), `proofs/narrowings_fit`, which hands
  each to `validators/high_intermediary_representation/narrowing_fit`; the lowering (`conversions.spite`:
  `fits_the_range`, `fits_the_decimal_range`, `fits_the_float_range`) answers the presence of a `T?`.
- **Checked by**: tests/missing_values/narrowing_into_a_nullable, tests/constructors/fitted_narrowing_check_is_not_made, tests/numbers/narrowing_overflow, tests/lists/cast_reads_the_range,
  tests/numbers/decimal_narrowing, tests/other_languages/double_too_large_for_float, tests/programs/signedness_change,
  tests/numbers/infinity_into_an_integer_is_null, tests/numbers/not_a_number_into_an_integer_is_null;
  tests/missing_values/narrowing_may_not_fit, tests/bytes/byte_minimum_does_not_fit,
  tests/numbers/decimal_argument_loses_its_fraction, tests/numbers/decimal_returned_loses_its_fraction,
  tests/reflection/decimal_declared_may_not_fit.

### A check of a number that always fits is taken out

- **Status**: built (D5498, #596).
- **Rule**: a check of a `T?` whose number the ranges prove always fits tells a reader nothing, so the compiler writes
  the declaration without its `?` and says so in a `fixed:` line. The next compile then takes out the check, which is
  now a check of a plain number. Only the declaration of a local is written, and only when all of this holds:
  - the local is declared once and never assigned again;
  - each test of it is the whole condition of an `if`, `crash` or `fallback`, and every other read of it stands behind
    such a test. A `while`, a `switch`, a test beside an `and` and a read that hands the `T?` on leave it alone;
  - the branch that never runs holds nothing but a `return` of a written value, so no code of the program is lost (the
    report of a `crash` and the note of a `fallback` are the compiler's own, so they don't count);
  - the range holds in every copy of the function that was built;
  - the range rests on nothing another build of the same file answers differently: not on a setting of the build, and not
    on an attribute that only this program never writes.
- **Buys**: a check that can't fail isn't written down as if it could. The executable stays the same: `answered_facts`
  already left the check out ([optimizations.md](optimizations.md#a-check-of-a-narrowing-the-ranges-prove-is-not-made)).
- **Falls back**: the source stays as it is and the check is left out silently, as it was.
- **Measured**: of the compiler's own source it took out 13 checks, each behind a mask, a remainder or a bound written
  just above it.
- **Lives in**: `proofs/fitted_checks`, which reads the `NarrowingSite`s that `proofs/ranges` recorded,
  `validators/high_intermediary_representation/fitted_check` and `fixes/after_building/fitted_check`. A function whose
  ranges or folded code rest on this build alone is marked by `HighFunction.rests_on_one_build`.
- **Checked by**: tests/numbers/check_of_a_number_that_always_fits.

### A range proves arithmetic fits

- **Status**: partly built (D768).
- **Rule**: every whole-number local and parameter has a range from literals, assignments and the conditions in
  force (every side of an `and` that holds, every side of an `or` that does not, as after `if amount > 100 or
  amount < 0 { return 1 }`); `count()`, `length()`, `%`, `minimum`, `maximum` and `clamp` bound their answers, and `shifted_right` (or
  `_shifted_right`, whose count must be below the width) by a count with a range bounds a receiver that is never negative
  by its range, and any unsigned receiver by the bits it keeps (from 0 to 2^(width - count) - 1, so
  `hashed._shifted_right(32)` of an `UnsignedLong` fits an `UnsignedInteger`, #594); loops widen counters and
  count passes; a total holds at most `passes` terms, also when it adds in a branch of an `if`, as long as no way
  through one pass adds to it twice. A local that adds a constant, as in `found = found + 1`, is a counter and a total: it keeps what both ways leave,
  so counting the items of a list needs no check (#116)
  ([proofs.md](../../documentation/proofs.md#a-range-proves-arithmetic-fits)). A range is kept only
  within 2^62 either way, so the proof's own arithmetic on bounds never overflows; an 8-byte local a condition bounds
  on one side only keeps that side apart (`name|floor`, `name|ceiling`), read by a step of the local and by the next condition on it, which
  makes a range once both sides are within the limit (#594). A local declared `T?` gets the range its present value
  has: a condition read through its narrowing (`fallback held and held <= top`, `if not held or held > top { return 0 }`,
  or a comparison after `crash held`) bounds it, and a read narrowed later keeps that bound until it is assigned (#622).
  Past an `if` with no `else` whose block reaches its end,
  each local holds the join of what the block left and what the entry narrowed by the opposite of the condition
  leaves; a range joined with a kept side keeps the wider side. An assignment reads the value's range before it forgets
  the name, so `remainder = 0 - remainder` keeps a range.
- **Why it settles**: the proof is one walk over the function in order; an `if` joins its two ends once, a `while`
  proves its body once from ranges the counter argument gives (no iteration), and a kept side is read only by a
  condition, so nothing is revisited.
- **Buys**: an operation the ranges prove carries no overflow check.
- **Missing**: loop locals other than counters; an 8-byte counter has a ceiling only from its own loop's bound.
  `absolute` bounds its answer by its receiver's range, and a counter only stepped down by constants under `>` or
  `>=` keeps a floor and counts its passes like one stepped up (D1515). A call of any other function, a getter
  too, has its type's range: the proof never reads the function's body.
- **Falls back**: the check stays, a line `check that it fits` in `--inspect=low-ir`.
- **Names it asks for**: the library functions that bound their answer (`get_absolute`, `minimum`, `maximum`, `clamp`,
  `bits_and`, `shifted_right`, `get_count`, `get_length`) are known by the name of their function, a getter's with its
  `get_`. The proof reads them from `Symbols.LibraryMembers`, which names each by reflection on the library the
  compiler is built with, so a rename there fails the compiler's own build instead of turning the proof off unseen
  (mortaro/spite#1231, mortaro/spite#970).
- **Lives in**: the proof `proofs/ranges`, a speed proof run after the acceptance proofs, over every function built from
  the source; it records its fact on each operation (`proves_no_ranges`, the unchecked arithmetic) for the lowering.
  An operation is lowered once wherever the tree holds it, so one the proof visits again (a value two places share)
  keeps only what every visit proves: it fits, its divisor is safe or it folds (to the same number) only when each
  visit says so (`prove_a_visit_again`).
  No builder shares an operation today (#314 removed the last), so no program reaches a second visit and no test
  can; the rule stands so that a builder sharing one later cannot fold it wrongly.
- **Checked by**: tests/lists/proven_ranges, tests/optimizing/what_a_build_could_not_optimise_stays_in_its_code, tests/programs/counter_room, tests/optimizing/down_counter_ranges,
  tests/optimizing/leaving_or_proves_ranges, tests/optimizing/named_bounds_prove_ranges, tests/proofs/long_comparisons_bound,
  tests/conditions/clamping_if_keeps_its_bound, tests/missing_values/shifted_right_bounds_a_narrowing, tests/missing_values/nullable_read_keeps_its_bound,
  tests/optimizing/library_functions_bound_their_answers, tests/optimizing/a_total_that_adds_in_a_branch_is_not_checked;
  tests/conditions/signed_shift_may_not_fit.

### A range proves a decimal fits

- **Status**: built (#614).
- **Rule**: a `Float` or `Double` local gets a range only from a comparison that holds as written: a side of an `if`
  or `while` condition, a side of an `and` that holds, a `fallback` or `crash` condition (which holds past it), and
  the `else` of a negated test (`if not (scaled > top) { } else { }`). The range bounds the value's floor: from
  `scaled <= bound` the floor is at most the bound's floor, from `scaled >= bound` at least it, `<` and `>` count as
  `<=` and `>=`, and `==` both. A bound is a written decimal (a negative one too, which the builder writes as
  `-0.0 - 1000.0`), a named decimal nothing writes, another decimal local with a range, or a whole number with a range within 2^53 (exact in a `Double`); a range is kept within 2^62 either
  way like a whole number's, one side at a time until both are known (`name|floor`, `name|ceiling`). A decimal into a whole
  number is proven when that floor range fits the whole type, since the cast fits exactly when the value is
  above the type's smallest minus one and below its largest plus one (its whole part fits, D1892); a `Double` into a `Float` when the local has any range,
  since every value within 2^62 fits a `Float`. Rounding is not the proof's: the cast still drops the fraction toward
  zero and is still written on its own line (D2563).
- **Why NaN and the infinities cannot slip through**: every comparison with NaN is false, and `!=` is true. So a
  comparison that holds proves the value is not NaN, and a bound on both sides proves it finite. A comparison that
  does not hold proves nothing: past `if scaled > top or scaled < bottom { return 0 }` NaN reaches the next line, so
  the turned-around sides a whole number would get (`scaled <= top`, `scaled >= bottom`) are never recorded for a
  decimal, nor anything from `!=`. An infinity fails `<=` against a finite bound on its side, so a range from both
  sides holds only finite values; one side alone keeps no range.
- **Buys**: `if scaled <= top and scaled >= bottom { var whole: Integer = scaled }` is accepted with no run-time
  test, and into a `T?` the narrowing is present with no test, as a proven whole-number narrowing is.
- **Falls back**: refused as an unproven narrowing ("... or bound the value first with a condition ('if value >=
  smallest and value <= largest { }')"); arithmetic on decimals keeps no range, so `var half = scaled / 2.0` has
  none.
- **Lives in**: `proofs/ranges` (`narrow_a_decimal`, `decimal_range_of`, `decimal_constant_of`,
  `is_a_decimal_that_fits`); named decimals come from `high_intermediary_representation/attribute_uses.spite`
  (`is_a_written_decimal`); the lowering (`conversions.spite`) leaves out the
  test of a proven `to_whole` or `narrow_decimal`.
- **Checked by**: tests/numbers/bounded_decimal_narrowing; tests/numbers/decimal_leaving_if_proves_nothing,
  tests/reflection/decimal_declared_may_not_fit.

### An attribute nothing writes is read as its default

- **Status**: built (#395, mortaro/spite#1302).
- **Rule**: an attribute no built function writes outside its default, whose default comes to one number while
  compiling, holds that number wherever it is read, so the proof `ranges` reads it as that number's range (a decimal's
  as the bound of [a decimal range](#a-range-proves-a-decimal-fits)): after
  `var _hundred = 100`, `floor.minimum(_hundred)` runs to at most 100, and `fallback amount < _thousand` bounds
  `amount` as `amount < 1000` does ([values_and_types.md](../../documentation/values_and_types.md#named-numbers)).
  What writes an attribute is what [untouched attributes](optimizations.md#untouched-attributes-have-no-slot)
  counts: an assignment outside its default, a write through a shape its class fills, a struct handed to a foreign
  function; the slots the lowering writes (`_length`, `_buffer`, ... of `String`, `Buffer`, `List`, `DynamicLibrary` and
  `ForeignCallback`, [known by their declaration](architecture.md#the-slots-the-lowering-writes-are-known-by-their-declaration))
  and the classes of a fixed layout (`Buffer`, the scalars, `Spite.*`) count as written. An attribute of the same name
  in any other class is an attribute like all others.
  A default comes to a number when it is made of number literals, `+`, `-`, `*`, `/`, `%`, and reads of attributes
  that hold a number by this same rule: `var _bound = _hundred * 2` is 200. The attribute may be of the same class,
  declared before it, or of an object an attribute holds, a singleton too (`limits.most * 4`), in whatever order the
  classes come. The arithmetic is that of `proofs/literal_conversions/numbers.spite`, in the numbers' own types.
  A class the program never makes has no built defaults, so its numbers are read from what it declares: its functions
  are proven all the same (mortaro/spite#1369). Taking the same attribute from another object of the class, as every
  copy of an object does, gives it no other number, so it isn't a write of one (mortaro/spite#1373).
- **Buys**: a named bound proves arithmetic as its literal does, so the overflow check goes, and an optimized build
  reads the number itself.
- **Missing**: a default that calls a function, makes the object it reads from (`Limits().most * 4`) or comes to a
  negative decimal or an `UnsignedLong` keeps its type's range and is worked out when the object is made. So does one
  whose arithmetic doesn't fit, which stops there as before.
- **Falls back**: in a reload, an attribute the running program did not prove with the same number keeps its type's
  range ([A reload keeps only what the running program proved](#a-reload-keeps-only-what-the-running-program-proved)).
- **Lives in**: `high_intermediary_representation/attribute_uses.spite`, the one walk that decides which attributes
  nothing writes, and `default_numbers.spite` beside it, which works out what a default comes to. The proof `ranges`
  runs the walk before it proves and records the numbers (`HighProgram.numbers_nothing_writes`); the pass `untouched_attributes` runs it again over what the high passes
  built since, and crashes if any of those attributes is written there.
- **Checked by**: tests/optimizing/named_bounds_prove_ranges, tests/optimizing/a_default_counts_as_the_number_it_comes_to,
  tests/constructors/a_default_that_does_not_fit_stops_where_it_is_made, tests/other_languages/a_class_never_made_keeps_its_named_numbers,
  tests/numbers/a_copied_class_keeps_its_named_numbers, tests/optimizing/an_attribute_named_like_a_lists_is_its_number.

### A list of constants nothing changes

- **Status**: built (mortaro/spite#1277, mortaro/spite#468).
- **Rule**: an attribute whose default makes an empty list or dictionary, fills it with constants only and stores it, which nothing
  writes outside that default, and whose every read is the receiver of a call that neither writes the receiver nor
  answers it, holds a list no code can tell from another object's: its items never change, and its identity never
  reaches a comparison, an attribute or a local that is assigned again. One list may stand for all. The same holds
  when each read is a plain read of the list or hands it to a parameter for which that holds in turn, never assigned or
  declared again: a parameter is refused when one of its reads is anything else, until nothing changes.
- **Buys**: [the list is written once into the data](optimizations.md#a-list-of-constants-nothing-changes-is-made-once),
  with no slot and no code.
- **Missing**: decimals, and a list whose items are lists or objects.
- **Falls back**: the attribute keeps its slot, or is [rebuilt where
  read](optimizations.md#attributes-nothing-writes-are-rebuilt-where-read). Development and reloading builds never ask,
  since a save may bring the write.
- **Lives in**: `high_optimization_passes/constant_tables` (`handed_lists.spite` follows the parameters); the uses come
  from `high_intermediary_representation/attribute_uses.spite`.
- **Checked by**: tests/lists/a_list_of_constants_is_made_once, tests/lists/a_constant_list_attribute_is_one_list_in_the_data,
  tests/lists/a_list_of_constants_answers_the_same,
  tests/reloading/hot_reload_starts_changing_a_constant_list.

### The range of a register

- **Status**: built.
- **Rule**: on the low representation, after inlining, every register gets the bounds its writes prove, the union
  over all its writes when it has several: a constant its value; a comparison 0 to 1; a load of 8, 16 or 32 bits
  the range of that width; a `Float` operation or a conversion to `Float` 0 to 2^32 - 1 (its bits, with nothing
  above them); a copy and a pick (`select`) their sources' bounds; a sum, difference, product, quotient, shift,
  `bits_and`, `bits_or` or `bits_xor` of bounded operands the bounds of the result, when it fits its width; a
  remainder at most the divisor's size less one, with the dividend's sign; and a checked operation at most its
  width's range, since it halts otherwise. A register written from itself (a loop's counter, a running total)
  gets none, only a floor of 0 when every write keeps it from being negative (a write with bounds of its own from 0 on, a sum or a pick of two such
  numbers, the remainder of such a number, or such a number divided by one above 0). Bounds that reach below 0 are raised to 0 in the
  same way. A pick that may keep what the register holds (`if value > most { value = most }`) adds only the other side's bounds. The floor alone still bounds from below
  what is tested above it, so inside `while index < size` the size is at least 1 and `size - 1` needs no check. At the start of a block, a register written once (or a parameter never written) is bounded too by
  every test on the one way into it: the branches of the blocks before it, as long as each has one predecessor
  (stopping at a block it passed, [below](#every-loop-in-a-proof-settles-with-no-round-limit)), each test of the
  register against another register's bounds (signed: `<`, `<=`, `>`, `>=`,
  `==`; unsigned `<` and `<=` against a count never negative, from 0), and through a test of such an answer
  against zero (`crash` and `fallback` write that). A write of the register inside those blocks drops what the test
  proved. A write's bounds are worked out with what holds in the block it is in, so a number tested to be between
  0 and 65 535 and then taken apart gives parts that are never negative.
- **Buys**: arithmetic left unchecked ([optimizations.md](optimizations.md#arithmetic-whose-operands-bounds-prove-it-fits-is-not-checked)),
  tests answered while compiling, and divisions by powers of two that are shifts
  ([optimizations.md](optimizations.md#a-number-never-negative-divided-by-a-power-of-two-is-a-shift)).
- **Falls back**: a register with no bounds keeps every check and every test, and its divisions round toward zero
  with the sign correction.
- **Lives in**: the low proof `proofs/register_ranges`, recorded on each function (`LowFunction.register_ranges`)
  right before the passes `checked_ranges` and `power_divisions` in each cleaning; `power_divisions` clears it, and `settled_ranges` does after the last copies
  are merged, since a function with facts left on it is never folded.
- **Checked by**: tests/lists/proven_ranges, tests/times/half_precision, tests/programs/divisions, tests/programs/divisions_by_powers,
  tests/optimizing/a_buffer_written_in_a_counted_loop_tests_nothing.

### A round looks only where something was learned

- **Status**: built (mortaro/spite#1160), for [The range of a register](#the-range-of-a-register).
- **Rule**: a round asks every register that has no bounds yet for the bounds its writes prove, in a fixed order, and
  a round that learned something is followed by another. Bounds that travel along a chain of copies against that order
  move one register a round, so a function of n such registers took n rounds of n. After four rounds the proof keeps
  the registers to ask in a heap, ordered by the round and the place in it: learning a register's bounds adds only the
  registers whose writes read it, or are bounded by a test against it, to this round when their place is still ahead
  and to the next when it has passed. A register none of whose sources changed would answer what it answered before,
  so every register is given the same bounds in the same order as by whole rounds.
- **Falls back**: four rounds over everything come first, since nearly every function settles in them and needs no
  list of readers.
- **Lives in**: `proofs/register_ranges` (`Study.learn_where_something_was_learned`, `WaitingPlaces`, `Readers`).
- **Checked by**: tests/compiling/a_large_function_takes_the_work_its_size_asks, tests/lists/proven_ranges.

### A wider operand is written first

- **Status**: built.
- **Rule**: in arithmetic and bitwise functions, a right side with more bits (or a decimal beside a whole number)
  is refused, naming the turned-around form, unless it is a literal within the left type
  ([values_and_types.md](../../documentation/values_and_types.md#numeric-types-and-the-casting-rule)). A
  comparison is a call on its left side instead: its right side is fitted like an argument and refused with the
  assignment's words, or the sides are swapped with a `fixed:` line when the swapped form fits
  (`validators/high_intermediary_representation/swapped_comparison`,
  [functions_and_operators.md](../../documentation/functions_and_operators.md#a-comparison-is-a-call-on-its-left-side)).
- **Buys**: nothing is cut to fit.
- **Falls back**: refused, "'...' is added in Integer, since arithmetic takes the left side's type, and the right
  side is a Long, which would be cut to fit: write the Long first ...". A literal out of the left type's range gets
  the literal-fit error instead; inside a template's number copy the cut halts at run time.
- **Lives in**: `validators/high_intermediary_representation/cut_operand`, handed the fitted right side by
  `operators.spite` (`binary_value`, `judge_a_cut`); `calls.spite` hands the built call to
  `validators/high_intermediary_representation/wider_bitwise_operand`.
- **Checked by**: tests/programs/wider_right_operand, tests/other_languages/wider_bitwise_operand,
  tests/foreign/files_of_the_library,
  tests/numbers/wider_decimal_right, tests/style/wider_multiplication_order, tests/programs/wider_subtraction;
  tests/conditions/signedness_not_wider, tests/conditions/comparison_is_a_call_on_its_left_side, tests/conditions/comparison_swapped_to_fit,
  tests/conditions/comparison_that_cannot_swap, tests/numbers/comparison_of_unsigned_long.

### Maths on constants is worked out while compiling

- **Status**: built (wider than the old rule).
- **Rule**: a maths member whose receiver and arguments are known is answered by the compiler, a not-a-number answer
  excepted ([numbers.md](../../standard_library/documentation/numbers.md#float-double)).
- **Buys**: no call at run time.
- **Falls back**: the call of the library's Spite function (D4813), or one instruction.
- **Lives in**: the passes `low_optimization_passes/compile_time_evaluation` and `constant_folding`; see
  `optimizations.md`.
- **Checked by**: tests/programs/maths_folding; tests/attributes/maths_constant_assigned, tests/functions/maths_constant_called,
  tests/programs/maths_constant_on_value.

### A dictionary only read by literal keys is never made

- **Status**: built.
- **Rule**: a local made from a dictionary literal of literal keys and values, every later mention of which is
  `name[literal]` and never assigned, holds exactly those entries. A read of a key it holds is its value, still a
  `T?`; a read of a key it does not hold is known to be `null`, so `crash points["platinum"] != null` is the compile error a
  `crash` that folds false is, with the reason `the dictionary written out as 'points' holds no key 'platinum'`, in
  every build, `--repl` included.
- **Buys**: no dictionary, no hashing, when every read asks a key it holds.
- **Falls back**: the dictionary is made and read as written.
- **Lives in**: the proof `proofs/literal_dictionaries`, before `folded_crashes`, which records each such dictionary
  (`HighProgram.literal_dictionaries`) and marks each read of a key it lacks (`Call.missing_key`); the high pass
  `high_optimization_passes/folded_dictionaries` folds the ones with no such read.
- **Checked by**: tests/dictionaries/dictionary_folding; tests/dictionaries/dictionary_literal_missing_key.

### A question about a key a written dictionary lacks is refused

- **Status**: built.
- **Rule**: a dictionary that
  [A dictionary only read by literal keys is never made](#a-dictionary-only-read-by-literal-keys-is-never-made)
  records answers `null` for a key it lacks. A `crash` that needs that key is the compile error a `crash` that folds
  false is. An `if` it decides and a `fallback` it always leaves by are refused like
  [a condition known while compiling](#a-condition-known-while-compiling-is-an-error), whether they ask
  `points["platinum"]` or compare it with `null`. The reason names the key and the first eight there are: `the
  dictionary written out as 'points' holds no key 'platinum', only 'gold', 'silver'`.
- **Kept**: a read that asks nothing (`console.print(points["platinum"])`), and a name that holds the read
  (`var found = points["platinum"]`, then `if found`). So is a truth test on the right of an `and` or an `or` in an `if`
  (`if count > 2 and points["platinum"]`), whose read runs only when the left lets it; with `!= null` it is told. A dictionary that gains or loses a key, or that is passed on,
  isn't recorded, so nothing is said of it.
- **Lives in**: `proofs/folded_crashes`. A truth test on a number or a text holds the read in a local of the
  compiler's (`compared_2`) before the `if`; `held_reads` keeps those of the line it is on. `If.leaves_unless` is the
  condition of a `fallback` as written.
- **Checked by**: tests/dictionaries/dictionary_literal_missing_key, dictionary_literal_missing_key_asked,
  dictionary_literal_that_may_change.

### A loop that waits for something nothing changes is an error

- **Status**: built (mortaro/spite#1919, D5678).
- **Rule**: a loop whose condition reads only locals and attributes, that waits (a sleep, a read, a connection) and has no other way out, is refused when
  no line of the whole program changes what the condition asks: `nothing ever sets 'running' to false`.
- **What counts as a change**: a write of the attribute in any function (the walk of a class's attributes, `Json` and bytes included, since those are
  written by functions the compiler makes), except the value it starts with, the copy of an object, and writing the value that keeps the loop going
  (`running = true` in `while running`). A local is changed only by the loop itself.
- **What counts as a way out**: a `return`, a `crash`, ending the program, a call into C of the program's own, and work on another thread that may do
  one of these. A program that hands one of its own functions to C is not judged. A function of the standard library that C calls back, such as
  the one that hears that the program is [asked to close](../../documentation/programs.md#asked-to-close), doesn't count: its writes are read like
  any other's.
- **Hot reload and the REPL**: an attribute may be set from the prompt or by a saved line while the loop runs, so there a loop over an attribute is
  allowed, as the loop that never waits is. A loop over a local is refused everywhere, since the running loop keeps its local.
- **Cost**: the functions of the program are read once more, only when a loop waits and has no way out.
- **Lives in**: `proofs/loops_that_never_end` (`writes_anywhere`, and `library_functions` for the callbacks) and `ways_out`.
- **Checked by**: tests/loops/.programs/a_loop_that_waits_for_nothing, loops_that_wait_for_what_changes and a_loop_that_a_callback_from_c_ends.

### A name a preloaded folder doesn't have is refused

- **Status**: built (mortaro/spite#1917, D5677).
- **Rule**: a call of `file` or `directory` on a `Volume`, in a function of the program that is reached, whose name the
  compiler can work out, names something the volume holds. So does a path written as a literal that begins with a
  volume. The error names the nearest name there is.
- **How**: the names are the ones embedded in the executable (`Symbols.VolumeTable`).
- **Cost**: the folders of the volumes are listed once, and only the calls of `Volume` are worked out.
- **Lives in**: the proof `proofs/names_no_preload_holds`, `validators/high_intermediary_representation/preloaded_name`
  and, for a literal path, `literal_conversion`.
- **Checked by**: tests/compiling/.programs/a_name_no_preload_holds, a_name_a_preload_holds, a_name_no_preload_of_a_volume_brings and several_preloads_of_one_volume.

### A key written in the same scope needs no check

- **Status**: built (mortaro/spite#1916, D5676).
- **Rule**: a local dictionary made by a literal or by `Dictionary<K, V>()` whose values cannot be `null` is kept to
  itself while every mention of it is an entry (`points["gold"]`, read or written) or a member that takes no key out
  (`count`, `is_empty`, `contains`, `keys()`, `values()`, `copy()`, `deep_copy()`, `each`, `filter`, `sum_by`). While it
  is, a key written as a literal, in the dictionary literal or by a later `points["bronze"] = 1`, is narrowed like after
  a `crash`, without one. The first following statement of its block that mentions it any other way ends this, a loop or
  a branch from its first line.
- **Why it says the same in every build**: it is decided by the builder from the text of one function, never by a late
  pass or by what a call does.
- **A `crash` it makes useless** is removed only when the value can't count as false and the dictionary stays kept to
  itself in the whole block. Otherwise the `crash` is kept and proves the key on its own.
- **A key that is surely not there** (all keys written are literals, and this one is none of them) is refused where the
  value is used, naming the first eight keys.
- **Cost**: one walk of the statements after each such declaration, only in the program's own files.
- **Lives in**: `high_intermediary_representation/building/remembered_keys.spite` and `kept_dictionary.spite`.
- **Checked by**: tests/dictionaries/a_written_key_needs_no_check, and the programs a_key_that_may_be_taken_out,
  a_check_on_a_written_key and a_key_that_was_never_written.

## Compile-time questions

### Conditions decided while compiling

- **Status**: built.
- **Rule**: an `if` on a Build field, a codegen value, a type test, a walk's `attribute.class` or name test, a class
  test the value's type answers, or a compile-time question (and `not`, `and`, `or`, `==`, `!=` over them) keeps
  only its taken branch; only what survives is compiled
  ([metaprogramming.md](../../documentation/metaprogramming.md)).
- **Buys**: generic code compiles only the branch its class takes.
- **Missing**: nothing known. A number the compiler works out folds against another whatever either side is written as. `function_waits`,
  `function_writes_parameter` and `is_stateful` keep one branch since D4875 (see
  [An if on a late answer builds only the branch it keeps](#an-if-on-a-late-answer-builds-only-the-branch-it-keeps)). `x and $flag` and `x or $flag` fold whatever `x` is (in
  plain code a condition that folds is refused, D1746): one
  that only reads names, attributes and tests is left out (D1143), and one that calls something is run on its own,
  once, before the statement, and its answer dropped (D1513).
- **Falls back**: a run-time test of a constant, removed later by constant folding; both branches must compile.
- **Lives in**: the builder, `statements.spite` (`build_a_decided_if`), `operators.spite` (`condition_of`, `folded_logic`, `decided_comparison`), `questions.spite` (`reflection_question`): deciding a condition is choosing what to build, and
  the branch not taken is never built, so nothing is left for a proof to judge (D1110).
- **Checked by**: tests/templates/codegen_member_fold, tests/templates/walked_class_fold, tests/reflection/private_walk, tests/generics/codegen_short_circuit,
  tests/generics/codegen_kind_tests, tests/testing/a_worked_out_number_decides_its_branch, tests/generics/codegen_class_test, tests/reloading/build_settings, tests/programs/folded_helpers,
  tests/functions/folded_functions, tests/lists/folded_argument_count, tests/conditions/decided_and_false, tests/conditions/decided_and_false_after_a_call,
  tests/testing/a_class_test_on_a_number and its `_local`, `_attribute`, `_parameter` and `_switch` siblings (a number,
  held in place with no header, answers a class test from its type: `type_tests.spite`, `class_test_in_place`).

### A split class behaves as the class

- **Status**: partly built (D1846, mortaro/spite#309).
- **Rule**: an attribute its constructor sets from a parameter before anything else, and that nothing else
  writes, holds for the whole life of an object the value the constructor was given, so every object made with a
  literal there holds that literal. A call whose receiver or argument can only be such objects, on every path the
  high pass `split_classes` follows (locals, parameters of functions whose every caller it sees, `this`, answers),
  may run a copy of the callee in which each read of the attribute through that parameter is the literal. A
  parameter written in the callee, or a function reached where the pass did not look (a function address, a call
  from code the compiler wrote), keeps the call as it is.
- **Buys**: a test of an attribute every object reaching a call holds at the same value, given to the
  constructor, costs nothing in the copy, which is what a `Boolean` codegen value bought.
- **Missing**: an object read back from a list, an attribute or a function value is not known, so its calls keep
  the test; the attribute keeps its slot.
- **Falls back**: the run-time test, the same answer, and so does a call past the evaluation's size budgets (64
  split copies in a program, a callee of at most 4 000 instructions), which are budgets, not round limits
  ([optimizations.md](optimizations.md#what-the-evaluation-while-compiling-stops-at)).
- **Lives in**: the high pass `high_optimization_passes/split_classes` (which values reach which calls) and
  `low_optimization_passes/compile_time_evaluation/partial_evaluation.spite` (`trusts_the_split`, the copies),
  embedded in an optimisation, since the facts are only worth proving for the copies it makes.
- **Checked by**: tests/conditions/decided_and_false, tests/conditions/decided_and_false_after_a_call, tests/programs/split_by_a_constant
  (output only).

### A copy made for a number is only given that number

- **Status**: built (mortaro/spite#81).
- **Rule**: a register of the caller written once, by a constant, holds that constant wherever it is read. A call
  that hands it on may run a copy of the callee whose first instructions write the constant into the parameter,
  because the callee never writes that parameter itself. Only such calls are turned to the copy, and inside the copy
  only a call of the original that hands on the same untouched parameter, or a register that holds the same
  constant. For a copy of [a split class](#a-split-class-behaves-as-the-class) the untouched parameter is the same
  object, so what held for it on entry holds in the call.
- **Buys**: a test of the parameter inside a loop or a recursion costs nothing in the copy.
- **Falls back**: the call as written, the same answer. So does a call past the budgets (64 copies in a program, a
  callee of at most 400 instructions).
- **Lives in**: `low_optimization_passes/compile_time_evaluation/known_numbers.spite` (which registers hold a
  number, which parameters are worth a copy) and `partial_evaluation.spite` beside it (the copies), embedded in an
  optimisation, since the facts are only worth proving for the copies it makes.
- **Checked by**: tests/optimizing/a_copy_for_a_number_calls_itself.

### A parameter every call passes the same constant is that constant

- **Status**: built (D4930, mortaro/spite#930).
- **Rule**: a value that only ever holds a few constants (at most 8: numbers, `Boolean`s, texts, `null`) holds one
  of them. A parameter holds what every call the program can run hands it, an attribute what every write the
  program can run gives it (its default included), and an answer what every `return` the function can run gives.
  The high pass `passed_constants` follows these sets and which code can run together, to a fixed point: a call is
  followed only from code that can run, and an `if` whose condition (an equality, an order such as `<`, `and`, `or`,
  `not`, `is present` or a text compared, over parameters, `this`'s attributes and constants) holds the same answer
  for every combination of what its inputs hold runs only that branch. An input that holds anything leaves the other
  side of an `and` or an `or` to decide: nothing is true `and` a false side. An order is worked out on `Integer`s and
  `Long`s, never on an `UnsignedLong`. A function nothing that can run reaches is not compiled. A condition that calls
  something keeps both branches, so the call still runs.
- **Where it cannot see every write**: a parameter of a function taken as a value, called through a shape (a getter or
  setter too, when a shape reads or writes its attribute), a constructor, or one the compiler calls by
  its name (`dispose_foreign_resources`, a value's text, `equals`, the functions of `String`, `Buffer`, `Program`, `Path`, the numbers and
  `Spite.` classes) holds anything; so does an attribute of those classes, one the lowering writes (`_buffer`,
  `_length`, `item_count` and the rest), one a write through a shape names, and every attribute of a class handed to C
  or made without a constructor. Those functions, the entry, and every function the builder's side lists hold (fills,
  describers, comparers) are where the walk starts, but for constructors, which start where an object is made (every
  making is seen), and the functions the compiler calls by their name on an object (`dispose_foreign_resources`, a value's text, the
  defaults), which start once an object of their class is (the entry's class is made at the start, with or without a
  constructor), and the functions of `String`, `Buffer` and `Path` the compiler never calls by their name (it calls
  `sum`, `equals`, `_append_text`, the byte reads and writes and the preloaded files), which start where a call is
  seen. A condition none of whose inputs has been given anything yet runs neither branch, nor what follows it, while
  the walk goes on; a function left with one at the end is walked again with both, so nothing is decided on an input
  nothing gave.
- **Buys**: code only another constant would run is not compiled: a Linux program that only opens `"kernel"`
  carries none of the loader `DynamicLibrary._open_library` holds for other files, and none of what that code
  would have cost the whole-program studies after it (class object reads, the room of a short text, the frame).
- **Missing**: arithmetic and locals assigned more than once are not followed, and an attribute compared with a bound
  is not known to be past it; a value that may hold more than 8 constants holds anything.
- **Falls back**: both branches, as written. A build that holds the program for a reload (every
  development build) does not run the pass, so a saved change that hands a function a new constant runs
  the branch it asks for (tests/reloading/hot_reload_a_new_constant_runs_its_branch).
- **Lives in**: `high_optimization_passes/passed_constants`, the first of the whole-program passes; the builder's
  frame starts (`building/frame/starts.spite`) ask it, in every build, which functions can run at all.
- **Checked by**: tests/conditions/a_constant_every_call_passes_decides_its_branch,
  tests/testing/an_attribute_of_a_few_constants_decides_its_tests, tests/unused/a_linux_program_carries_no_loader_it_never_opens,
  tests/optimizing/a_singleton_whose_callback_is_never_made_takes_no_lock.

### Whether a function waits

- **Status**: built (D1134, D1253).
- **Rule**: waiting spreads from `sleep`, console, file and socket reads and joins, through calls, function values
  (to every function taken as a value with the same signature) and `type` dispatch, to a fixed point; letting go of
  frame work waits; where it cannot tell, the answer is true
  ([metaprogramming.md](../../documentation/metaprogramming.md#walking-a-programs-structure),
  [concurrency.md](../../documentation/concurrency.md)).
  A call or a read through a `type` reaches what each class fills the member with: its function, its getter, or the
  function that turns its answer into the member's type (`ProgramModel.functions_filling`); a write through a `type`
  reaches each class's setter. A read that isn't followed into a getter that waits would hold up the whole program.
- **Buys**: `function_waits` and `is_resumable` fold.
- **How**: a function that assigns a local again, assigns an attribute or clears a list, where what it replaces may
  hold frame work (the handle itself, an object or a list holding one), lets one go, so it waits (D1134; the
  test of what holds one is `high_intermediary_representation/held_work.spite`, which the lowering's own study reads
  for every handle). A call through a function value the study
  cannot name reaches every function taken as a value anywhere in the program with as many parameters as the call
  passes: the first such call reads every body once.
  A local whose value may hold frame work waits when it is let go at the end of its scope, unless the function
  hands it on: passes it as an argument, stores it in an attribute, names it again or returns it (D1253).
  The fixed point is reached from the callees up (mortaro/spite#737, mortaro/spite#831): a question about functions with
  no body to read (or left out) adds no fact and runs no pass; the newly asked bodies are read in the order of
  `CallCycles.callees_first`, the functions of one cycle of calls until nothing in it grows before the next cycle is
  read, and one last pass over all of them confirms nothing grows. A function that is alone and doesn't call itself is
  read once: its callees are finished, so a second reading would find the same, and the last pass would see it if it
  didn't. Both are one loop, `read_until_nothing_grows`: it
  keeps no list of what changed. On the compiler's own source (28,084 functions) it takes 21.3 s, where the list of
  the callers of what grew, kept by hand before, took 40.4 s, and one loop over every function in the program's order
  takes 75.2 s: that is what the compiler would have to make up by itself (mortaro/spite#421). A body
  studied for an earlier question
  is not read again: every function it calls was studied with it, so nothing it reads can have grown since
  (mortaro/spite#421). Frame starts gather each body's writes
  and calls once. Before, one `program.sleep` loop in a function reaching the whole program (the compiler's own
  compile server) made every pass read every body again as waiting spread one call level a pass: `--validate-unreached` of the
  compiler took 628 s instead of about 60 s.
  Whether a function waits, and whether it calls the system, is known for every function read so far: a function that waits
  marks everyone who calls it, and a call noted later marks its caller when the callee is marked (`building/reaching.spite`).
  A question is one lookup.
- **Falls back**: refused when the answer would decide itself, "whether '...' can wait was answered ... before the
  functions that ask 'function_waits' were compiled ...".
- **Lives in**: the proof `proofs/compile_time_facts`, which answers every question asked while building and
  refuses an answer that would decide itself; the study it reads is `high_intermediary_representation/building/facts.spite`
  (`waits`, `note_a_waited_call`), which the builder also reads for the frame starts; a second study in `high_intermediary_representation/waits.spite`
  (embedded: the lowering's own, for what each call suspends).
- **Checked by**: tests/functions/entry_function_waits, tests/lists/the_first_class_lists_its_functions,
  tests/other_languages/function_waits_asked_again, tests/reflection/reflection_objects; tests/functions/function_waits_paradox,
  tests/templates/a_waiting_function_behind_a_type_gives_way and its twin in development.

### How many arguments a function takes

- **Status**: built (D1442).
- **Rule**: `$T.argument_count("<pattern>")` and a walk's `phase.argument_count()` fold to a whole number; every
  function a pattern matches must take the same number, and a pattern matching none is an error
  ([metaprogramming.md](../../documentation/metaprogramming.md#walking-a-programs-structure)).
- **Buys**: generic code chooses its call by the count.
- **Falls back**: refused, "'...' has no function named '...', so 'argument_count' has nothing to count ...", or
  "... has no one answer: the functions of 'Painter' that fit it take different numbers of arguments ('update_each'
  1, 'render_each' 2), so ask 'phase.argument_count()' in a template over them, where each is walked on its own";
  asked of a walk that is not over functions, "'argument.argument_count()' is how many arguments the function a walk
  over functions stands for takes, so it is asked with no name in a template over functions, such as
  'run_<phase: Spite.FunctionDeclaration>_each()'".
- **Lives in**: embedded, `questions.spite` (`counted_arguments`, `pattern_argument_count`), judged by
  `validators/high_intermediary_representation/function_question` and `walked_argument_count`.
- **Checked by**: tests/lists/folded_argument_count, tests/settings/system_phases, tests/proofs/streamed_rows; tests/lists/argument_count,
  tests/lists/argument_count_missing, tests/lists/passed_argument_count, tests/lists/argument_count_disagrees,
  tests/templates/argument_count_outside_walk.

### Who calls a function that only hands on

- **Asks**: can every call of a function that only answers what a member answers be written as that member?
- **Lives in**: `proofs/handed_on_functions/`, from the calls and the needs that `building/context.spite` notes for the functions the rule about them found.
- **Used by**: [the fix that takes such a function out](fixes.md#a-function-that-only-hands-on).

While a program is built, each function it reaches is asked for once for every place that uses it. A place that is written as a plain call or read notes itself too. So
when as many calls were noted as the function was needed, the calls are all there are. A `type`, a union, a member template or a function passed as a value needs the
function without such a call, and then the numbers differ and the function stays.

Before the calls are counted, the proof asks whether a `type` that the class is given to declares the function, or the attribute its getter or setter stands for.
Such a function stays, with no error.

A function that hands on what another such function hands on goes first. The other one follows in the next round, when its callers are written anew.

### Whether an answer is already there

A getter gives a plain value or an object that is already there
([functions_and_operators.md](../../documentation/functions_and_operators.md#a-value-worked-out-from-the-object-is-a-getter)). The compiler
settles that once per function for the whole program, as what its answer comes from: nothing it needs, its object, or
some of its parameters. An attribute comes from the object it is read from, an item from its list, a local from every
value it is given, a call from what its function's answer comes from, and `null`, a plain value and a singleton from
nothing. An object made on any path, the answer of a function value, and a function that reaches itself in a circle
are new. A getter read through a type is trusted, since every class that fills the type keeps the rule itself. The
same fact, with what the function writes, decides both rewrites, so no function is ever sent back and forth.
A branch decided while compiling is read like any other, so a program is judged the same for every system
(tests/other_languages/a_getter_is_judged_alike_for_every_system).

What a function writes is known only once everything it reaches is studied. So a function that makes a new object, or whose
own lines change its object or a singleton, is left out before that study: it stays a function whatever it calls.

A function that is used as a value stays a function: one that is handed on, that a wrapper wraps, that a walk calls
through its declaration (`door.route()`), that is looked up by its name (`troll.functions["alive"]`), or that a question
names (`part.has_function("render")`). A rename there would change what the program finds and prints, and a lookup by a name
that is gone answers `null` in silence. A test (`test`, `test_<name>`) is found by its name and stays a function too.

Only the functions a program reaches are judged. Under `--validate-unreached`, a function that nothing calls is judged for one
mistake as well: it gives what is already there while the getter of its name stands beside it, `level` beside `get_level`.
Nothing is rewritten for it.

A function that another file of its class replaces has one name in all of them, so they are renamed together. When one of
them stands in a file that the compiler doesn't write, the name stays in all.

A program with `--repl` or `--repl-port` is judged by its whole builds alone, since a rewrite in the middle of a typed line
would change a file that the program runs, and the line would be refused. The class `Spite.Session`, which passes each function of the
program on under its own name, is never judged.

### A call inside a copy changes with every class it reaches

- **Status**: built.
- **Rule**: a line in a generic class, or in a function compiled once for each class of a union or a type, is one text
  that calls a function of several classes: `bird.sound()` is `Duck.sound` in one copy and `Goose.sound` in the next.
  When all the functions that such a line reaches become getters, the line is written as a read together with them.
  When one of them stays a function, because it does something, makes a new object or stands in a file that the
  compiler doesn't write, all of them stay functions, and so does every function that shares another such line with
  one of them. The other way round, a getter that has to become a function while the same line reads a getter of
  another class is an error that names the line, since no text of it would be right for both.
- **Buys**: a rename never leaves a line behind that only some of its copies can read.
- **Falls back**: the functions stay functions.
- **Lives in**: `proofs/getters_give_what_is_there/copied_calls.spite`, from the calls that `building/context.spite`
  notes (`note_a_call_with_no_arguments`); the error in `validators/high_intermediary_representation/getter_answer`.
- **Checked by**: tests/getters/a_getter_called_in_a_copy_is_read_there, tests/unions/union_named_outside,
  tests/getters/a_getter_read_in_a_copy_beside_another_getter.

### Whether a function writes a parameter

- **Status**: built.
- **Rule**: `function_writes_parameter(...)` and `.is_mutated` fold: a write is an attribute or item set, a call that
  writes, or passing it to a written parameter; storing it is not (Mortaro left it to performance, 2026-11-26: "you
  tell me whats best performance"): `_write_value` writes only `this`, what a `Buffer` does without a body writes its
  bytes and nothing it holds, since bytes hold no object, and `Dictionary._key_bits`, which has no body either, writes
  nothing, so a lookup only reads for every kind of key (mortaro/spite#2096), a function keeps the slots it stores into
  `this` or a parameter (`stored`), a caller adds them to what the holding locals hold (`contents`, locals joined when
  one is named from or read out of another), and a write to something read out of a holder marks what it holds (`h:`
  slots, which count as the parameter); a value call in an observer nothing subscribes to never runs, so it writes
  nothing; reassigning, copying plain values out and writing a singleton are not; a call through a function-value
  parameter writes what it hands on only where the function a caller hands in writes that parameter
  (`written_through_values`, resolved at each call that hands a known function, and counted as written when asked
  without a call); a function taken from an object (`from.each(into.append)`, `var add = into.append`) stands for
  that object when it changes it, so calling it, or handing it to a function that calls it, writes `into`; where it
  cannot tell, true
  ([metaprogramming.md](../../documentation/metaprogramming.md#walking-a-programs-structure)).
- **Buys**: generic code skips a copy a callee never writes.
- **Falls back**: true for an unknown function value, a member template or a function with a `Spite.*` parameter.
- **Lives in**: the proof `proofs/compile_time_facts`, reading `building/facts.spite` (`writes`, `callee_writes`).
- **Checked by**: tests/functions/parameter_writes, tests/functions/parameter_write_rows, tests/types/run_time_kinds,
  tests/functions/an_argument_changed_through_a_function_value_is_mutated,
  tests/lists/a_getter_that_fills_a_list_of_its_own_changes_nothing, tests/getters/a_getter_that_looks_a_key_up_only_reads,
  tests/getters/a_getter_that_writes_an_entry_does_something; tests/functions/parameter_write_question,
  tests/functions/snapshot_argument_writes, tests/templates/a_cast_to_boolean_that_hands_on_a_change.

### Whether a class keeps state

- **Status**: partly built.
- **Rule**: `$T.is_stateful` folds to "some function other than the constructor and `dispose_foreign_resources()` writes its own object
  or a singleton, or a singleton it binds keeps state"; where it cannot tell (a function it cannot build, such as a
  member template or one taking a `Spite.*` parameter), true
  ([metaprogramming.md](../../documentation/metaprogramming.md#walking-a-programs-structure)).
- **Buys**: generic code shares an object nothing changes.
- **How**: the study (`building/facts.spite`) gives every singleton a slot of its own (`s:<class>`), reached by
  naming the singleton, by an attribute or a local holding it, and through every call that writes one; a program
  class whose writers can all be built asks the proof whether one of them writes its object or any singleton
  (the fact `keeps_state`), with or without attributes of its own (D1135). The getters and setters the compiler
  writes for every attribute are not asked (`is_a_writer`): a setter writes the object only when the program calls
  it, and that write is the caller's, as an attribute written from outside always was.
- **Missing**: it is a filled reflection value, not a folded constant, so an `if` on it builds both branches.
- **Falls back**: true when a bound singleton has attributes, when a function of a program class cannot be built,
  and for a library class with attributes.
- **Lives in**: the proof `proofs/compile_time_facts` answers the fact; `fills.spite` (`fill_the_state`,
  `every_writer_can_be_built`, `writes_its_object`) asks it.
- **Checked by**: tests/templates/class_walk, tests/types/run_time_kinds, tests/reflection/reflection_objects, tests/singletons/stateful_singleton_writes.

### Two equal calls with nothing between them answer the same

- **Status**: built (mortaro/spite#1608).
- **Rule**: a function that changes nothing anyone else can see, prints nothing, calls no C function and doesn't wait
  ([whether a function is pure](#whether-a-function-is-pure)) answers from its arguments and from the attributes it reads. A second call with the same
  arguments answers the same when nothing between the two writes one of those attributes or gives one of the names in its arguments another value.
- **Between the calls**: every statement is read, with everything it calls (`repeated_calls/reaches.spite`). What can't be followed forgets every answer: a call through a
  function value, wherever it stands in what is called (`Reaches.does_hidden_work`), a C function, a call that waits, a function without a body. The library's own
  primitives have none; those that write an item (`List._write_value`) count as writing everything their class holds, and one of `Buffer`'s as writing what each class
  holds whose buffer the caller reads. A block that ends in a `crash` isn't followed: nothing comes after it.
- **Other threads**: a program that starts calls, or that C may call back, shares nothing.
- **When an object goes**: a program with a `dispose_foreign_resources()` of its own shares nothing, since such a function runs without a call and may call C. A function that reads an attribute
  that points back shares nothing either, since a back reference holds no count.
- **A `crash` is no obstacle**: if the first call didn't stop the program, the second wouldn't either.
- **Lives in**: `high_optimization_passes/repeated_calls` (`reaches.spite`, `effects.spite`).

### A kept answer is marked old after every write to what it read

- **Status**: built (mortaro/spite#1609).
- **Rule**: a function of the entry class, or of a singleton the entry class binds, that [keeps its answers](optimizations.md#a-function-asked-often-keeps-its-answers)
  reads the attributes and the items that `Reaches.everything_read_by` finds. Every statement of a function of its own class, and for a
  singleton of the entry class, whose effects, with everything it calls, may write one of them is followed by the mark. Every other write
  happens inside such a statement, since the program runs from the entry's constructor and nothing else starts work. A mark in the entry
  class writes the singleton's count through its `uses` name; the entry's defaults made the singleton, so the mark never makes it early. A
  singleton the entry class doesn't bind keeps nothing: a mark in the class that binds it could make it earlier than the program would.
- **In one statement**: a statement that asks the function and may also write what it reads through a function of another class, a
  function value or C is refused, and the function keeps nothing: the order of the two inside the statement is not followed. A write
  through a function of the entry class, or of the singleton, is no obstacle, since that function is marked inside. A condition of an `if` or a `while` that
  writes is refused too.
- **Who asks**: a function asks the kept one when a chain of calls leads there. The chains are found once for the whole program
  (`askers.spite`), from every value of every function, defaults and other classes too; a function value or a call through a type
  doesn't end the walk. A function that asks and is taken as a function value anywhere, or has the name of a function of a type, may
  be asked where no call shows it, so the function keeps nothing: `Bell.watch(main)` keeping `main.told` is enough. A call to C asks
  nothing, since a program that C calls back keeps nothing at all.
- **A loop** that writes and whose condition and body never reach the function is marked once, before it: nothing asks between the mark and
  the end of the loop. A `return` that writes keeps its answer in a name, is marked and then answers the name.
- **The defaults** of the entry class run before anything can ask, and other passes count on their shape, so nothing is added to them:
  the count starts at 0 because an object is made with every byte 0.
- **One object**: the count is an attribute of the entry object or of the singleton, so a program that makes its entry class again keeps
  nothing for the entry; a singleton is made once.
- **Other threads**: a program that starts calls, that C may call back, or with a `drop()` of its own keeps nothing. Loops are split over
  threads after this pass, and a kept function writes its object, so no split loop asks it.
- **Lives in**: `high_optimization_passes/kept_answers` (`marks.spite`, `askers.spite`).

### Whether a function is pure

- **Status**: built.
- **Rule**: a function is pure when it does not wait, writes neither its own object (nor anything it holds) nor a
  singleton, and reaches no call of the system (a foreign function, a file, the clock); writing an object it makes
  itself is not a write a caller sees.
- **Buys**: a program's `Boolean(from:)` is proven to only read ([below](#a-cast-to-boolean-only-reads)).
- **How**: `building/purity.spite` asks the study (`building/facts.spite`): `waits`, `writes(function, "this")`,
  `writes_a_singleton`, and `calls_the_system`, which follows the callees to a function holding a foreign call. A
  function handed on as a value counts as called where it is taken, so `numbers.each(show)` asks of the system what
  `show` asks, and waits when `show` waits; `each` itself is not asked what every function of the program would do. It does not follow into `Spite.Fault`, the report a stop writes: a call that stops never answers its caller, so what
  the report asks of the system, the singletons it writes and what it waits for are no effect a caller sees: `number.maximum(3)` makes a
  buffer whose size a `crash` tests, and is pure. Who listens to a list is left out as well: a list the function makes
  has no listeners, and appending to one it doesn't make is a write by itself. What a live piece holds is left out too: the compiler writes `_live_hold_` calls
  into a getter that a brace reads, so that the piece hears the object it read through (tests/getters/a_getter_that_a_brace_follows_stays_a_getter). Nor does it follow into `Spite.Asserts`, where a `fallback` that
  stops is noted: the note is the compiler's own, so a getter may hold a `fallback`. `notes_a_fallback` tells it to
  the question whether a function keeps state, since two threads may not note at once.

### A cast to Boolean only reads

A condition runs `Boolean(from: x)` ([control_flow.md](../../documentation/control_flow.md#a-condition-is-the-cast-to-boolean)),
so a program's own cast must not change what it tests. Every `Boolean(from:)` the program writes (the library's are
read by hand) is studied as [a pure function](#whether-a-function-is-pure): one that waits, changes its object, a
singleton or anything it holds, or reaches the system is refused at its line. The proof studies only the casts and
what they call, so it runs in every build.

### A conversion that only works out its answer

A name nobody reads is removed with its value when making the value does nothing. `var far: Meters? = "north"` runs
`Meters(from: String)`, so `conversions_that_only_answer` studies each conversion the program writes. It only works
out its answer when it is [a pure function](#whether-a-function-is-pure) and nothing it reaches does more: no
`crash`, no whole number that may not fit, no conversion that may halt, and no object of a class with a `dispose_foreign_resources()`. A
taken `fallback`'s record (`Spite.Asserts.failed` with no stream) is no output, so it is passed over, as in
[a making that runs to its end](#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing). The symbol table
keeps the declarations it proved (`quiet_conversions`), and with each of the others what it does (`loud_conversions`): the
rules for unread names keep such a line and refuse it with these words.

### A function that always calls itself is an error

`calls_that_never_end` finds the calls a function makes on every path before it can leave: the calls of its
statements in order, a branch's only when every branch that goes on makes them, a loop's body only when its condition
is always true, and never the right side of an `and` or an `or`. A `return`, a `crash` written in the function, and a
call that may reach the system's end of the program are ways out, so what follows them is not certain; a call through
a function value is one when a function that [flows into that value](#a-call-through-a-function-value-reaches-what-flows-into-it)
may end the program, so `names.each(stop)` hides no cycle that never calls `stop` (mortaro/spite#1471). The values are followed only
when a cycle would be told without them, so most builds never pay for it. And a call through a `type` is one when a class that
fills the type answers it with such a call (`console.print(count)` converts through `Printable`, which only `Integer`
fills here, so a cycle through it stays certain). The report of a failed `crash` in a function
it calls is no such way: it ends the program only as a failure, never as the way back, so `console.print` before the
call that closes the cycle leaves it certain ([A crash's report changes no proof](#a-crashs-report-changes-no-proof)).
Functions whose certain calls lead back to
themselves can only overflow the stack, and are refused at the line of the call. Only cycles of the whole call graph
are walked, and only the program's own functions are told of. Which functions are on a cycle of certain calls is found
in one walk of them all (`CallCycles`), and the way back is looked for only from those. It runs in every build.

### A call gives every argument

The same walk compares every call and construction with the function it runs: the ones the compiler writes itself (a
setter, an operator's function, a walk's copy) never went through the count a written call is judged by. One that
gives fewer arguments than its function takes would read what a register happens to hold, so the build stops with an
error that names the function, both counts and the line, and says that the compiler made the mistake. It runs in
every build.

### What a function reads and writes

- **Status**: built (mortaro/spite#470).
- **Rule**: `.reads` and `.writes` of a function hold every attribute of a class of the program or its packages
  that its code reads or writes, on any object (`this`, a parameter, an attribute's object, a local, an answer),
  and the same of every function it reaches: calls on any object, a function value whose function is known at the
  call, a function it hands to a call as an argument (`items.each(describe)` reaches `describe`), constructors, and
  through a `type` every class that fills it (its getter or setter, or the attribute itself). A call that changes the object it is called on writes the attribute it was called on
  (`outfit.items.append(x)` writes `Outfit.items`), and so does handing that function to a call
  (`steps.each(trail.append)` writes `trail`). A function value kept in an attribute, a list or a local reaches every
  function that [flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it) where it is called, and
  where it is handed to a function that
  [may call it](#a-function-value-handed-to-a-call-is-called-only-where-the-call-calls-it); it writes the attributes
  it was taken from when that function changes its object. Calling it is no write of the attribute that holds it, and
  an attribute handed to it is written only when one of those functions changes that parameter. The standard library's own attributes are left out
  ([reflection.md](../../documentation/reflection.md#what-a-function-reads-and-writes)).
- **Buys**: a render's read set names what it reads of other objects (`character.health` through
  `character.describe()`), with nothing written in the program.
- **How**: the study (`building/facts.spite`, with `follows_attributes`) notes each attribute read or written as a
  slot `o:<class>.<attribute>` per function, and an answer is the union over every function the study saw it call,
  however deep. At each quiet point of the build the builder studies every function whose declaration carries
  `.reads` (`Wrappers.settle_the_reaches`, one study for all of them) and writes one function for each attribute
  found there, which puts the attribute's declaration on a list (`_reach_of_<slot>`). A comparer of function values whose
  body was made again counts as something new to study, as a new function does. A class's fill calls a function
  for each of the two lists of a function, at first one that adds nothing (`_reach_nothing`). The proof
  hands each call the function that fills its list on the finished program (`Context.reach_calls`), and halts the compiler
  if it finds an attribute the builder had no function for. What many functions reach is written once ([below](#lists-that-share-their-parts)).
  A stored function value is followed by the one flow over what is built so far (`building/stored_functions.spite`
  keeps it, made at the first stored value a study meets, so a program without one pays nothing); the functions that
  took such a value on an attribute's object are studied too, since only there is it known which attribute that was.
- **Missing**: a function value taken from two attributes (`trail.append` and `names.append`, both kept somewhere)
  writes both wherever either is called. A function that calls its own parameter doesn't list what that does: the
  caller that hands it over does.
- **Falls back**: where the flow can't follow a value, every function taken as a value with its signature counts
  (D5303): the lists may then hold too much, never too little. The facts answer on the finished program; a function the study cannot build reaches nothing.
- **Lives in**: `building/facts.spite` (`program_slots`), `building/followed_functions.spite`
  (`follow_a_stored_function`), `building/stored_functions.spite`, `building/wrappers.spite`
  (`add_the_reach`, `settle_the_reaches`), `building/reach_lists.spite`, the proof `proofs/compile_time_facts`
  (`write_the_reaches`).
- **Checked by**: tests/functions/function_accesses, tests/types/run_time_accesses, tests/unions/reads_through_other_classes,
  tests/functions/a_functions_reads_and_writes_follow_stored_functions, tests/functions/what_functions_read_keeps_its_order.

### Lists that share their parts

- **Status**: built (mortaro/spite#1741).
- **Rule**: what a function reaches is a set of attributes, and a set is written once, however many functions reach it.
  Functions that call each other in a circle reach the same set. A function that calls another reaches the other's set
  and its own attributes, so most of its list is the other's.
- **Buys**: a chain of 400 functions that each call the next one has lists of 80,000 entries together. They were written
  out one by one, and every later pass walked them.
- **How**: the attributes stand in the order the lists have, classes by name and then as declared. Eight neighbours make a
  part, eight neighbouring parts make a bigger one, and so on to the whole (`building/slot_sets.spite`). A part with
  the same content has the same number, so two sets are joined by looking only at the parts in which they differ.
  The sets are worked out along the calls, callees first, one for each circle
  (`building/attribute_reaches.spite`). A part that a list needs becomes one function (`_reach_part_<number>`) that calls
  the functions of its parts. A list starts with its own class's attributes, so it is two parts: those, and the others.
  Functions that reach the same lists call the same function for them (`_reach_list_<own part>_<others>`).
- **Costs**: for each function the parts on the way from its own attributes to the whole, one for every factor of eight. Sets
  that have nothing to do with each other share nothing.
- **Lives in**: `building/slot_sets.spite`, `building/attribute_reaches.spite`, `building/reach_lists.spite`.
- **Checked by**: tests/functions/what_functions_read_keeps_its_order,
  tests/functions/what_many_functions_read_takes_little_room.

### Who calls whom

- **Status**: built (mortaro/spite#443).
- **Rule**: `.calls` of a function holds every function of the program or its packages that its own code calls
  directly, and `.called_by` every such function whose own code calls it: calls on any object, constructors, a
  function value whose function is known at the call, every function that flows into a stored one, a function handed
  to a call as an argument, and through a `type` each class that fills it. A typed copy counts as the function as written, and the standard library's
  functions and those the compiler writes are left out
  ([reflection.md](../../documentation/reflection.md#who-calls-whom)).
- **How**: the study (`building/facts.spite`, with `follows_attributes`) lists each function's direct callees; a
  declaration's callees are those of the function and of its typed copies, and its callers every studied function
  listing it, each mapped to the written function (`WrittenCalls.slot_of`). The callers of every function are listed
  together, once per study. At each quiet point the builder settles
  them (`Wrappers.settle_the_calls`) and fills each list from those found, each guarded by a fact, by a function of
  its own on the list (`_calls_calls_<function>`, `_calls_called_by_<function>`); the proof answers every fact on the
  finished program and halts the compiler if a callee or caller it finds was not among those built.
- **Falls back**: a listed declaration carries no lists of its own and halts when asked them.
- **Lives in**: `building/facts.spite` (`written_callees`, `written_callers`), `building/written_calls.spite`, `building/wrappers.spite`
  (`add_the_calls`, `settle_the_calls`), `proofs/compile_time_facts`.
- **Checked by**: tests/functions/function_calls_and_callers.

### A quiet value changes nothing handed in and never halts

- **Status**: built.
- **Rule**: `HighIntermediaryRepresentation.QuietValues` answers whether a value can be left out without the program
  seeing it. A call is quiet only on an object proven new: one made in the value being asked (a making, `this` inside
  a constructor or the defaults it runs, a parameter handed a new object, a local declared from one); a call on
  anything handed in (`names.append(name)` on a parameter, a call on an attribute's object) is never quiet, since
  the caller sees what it changes. For the defaults the constructor replaces, an attribute of the new object counts
  as new too, since that pass keeps every default that reads one that stays. A conversion is quiet only when it
  cannot halt (`Conversion.never_halts`): a `proven` conversion of a value that may be missing halts when it is, a
  `present` read of an attribute halts when its back reference is gone, and a narrowing halts outside its range;
  `unread_fields` asks the same of the arguments it drops
  ([optimizations.md](../../documentation/optimizations.md#an-attribute-that-only-holds-an-item-of-its-holders-list-is-not-counted)).
- **Buys**: a default left out, an unread attribute's default never made, or an argument dropped never takes away
  a change to an object the program still holds, nor a halt.
- **Falls back**: not quiet; the default is made, the argument is passed.
- **Lives in**: `high_intermediary_representation/quiet_values.spite` (embedded), asked by `replaced_defaults` and
  `lent_attributes`; `unread_fields` asks `Conversion.never_halts` (`values/conversion.spite`) of its arguments.
- **Checked by**: tests/constructors/lent_default_keeps_a_call_on_what_it_is_handed, tests/constructors/default_kept_chain_calls_what_it_kept,
  tests/constructors/default_kept_writes_through_an_argument.

### A making that runs to its end on what it makes changes nothing

- **Status**: built.
- **Rule**: `HighIntermediaryRepresentation.Closed.Makings` runs a making while compiling, statement by statement,
  over what the making makes itself. A number, `null`, a text constant and each object it makes are known (an
  object's attributes as its defaults and functions write them; a text constant as the `String` and `Buffer` the
  lowering writes, its length and bytes, marked never to be written); a decimal and anything read through an object
  it did not make are not. It follows `if`s and loops by their conditions and calls into a function of an object it
  made or a text constant, the library's included; a call through a `type` on such an object runs the function of
  the class it holds (mortaro/spite#864). A compiler intrinsic (a library function with no body) is
  answered by `closed/intrinsics.spite` from what the lowering makes of it, `LowIntermediaryRepresentation.Lowering.Meanings`
  (the one `Arithmetic` a number intrinsic is, the `Load` or `Store` a buffer access is, a list's item size, the
  bounds a narrowing checks, the numbers a text constant holds), which the lowering itself emits from, worked out by
  `LowIntermediaryRepresentation.Numbers`, which the compile-time machine (`low_optimization_passes/machine.spite`)
  works its own instructions out with. So the run cannot disagree with the lowering or the machine: there is one
  statement of each meaning. A buffer's storage is a map of cells (`closed/bytes.spite`): a write replaces the cells it
  overlaps, a read answers a cell written at that place and size or the bytes of numbers written whole, anything else
  is unknown; `_resize_room` drops what lies past the new room, as a resize keeps the rest. A list's items sit at
  their index times `Meanings.item_size_of`, the size before the layout places objects inside the storage: the
  library's list code only scales its byte counts by that size (its capacity grows to the larger of twice itself and
  what is wanted, both counted in that size), so every positive size takes the same path. A taken `fallback`'s record
  (`Spite.Asserts.failed` with no stream) is no output, so it is passed over, and the trail a crash report prints loses
  that making's lines. Whether two names hold the same object is known when the run made one of the two objects; two constants
  may be one literal, so that stays unknown. **A condition it does not know** (`closed/places.spite`): the run follows each branch, one after the other, over the
  same state. A write inside a branch to a local or an object from outside it keeps the value only when both agree, and
  leaves it unknown otherwise, also an attribute the run didn't follow before, so the state afterwards holds for whichever branch the program takes; an object made in
  the branch is written as usual, since nothing outside it exists on the other ways. After a branch that may have
  returned, the same holds for every object until the function ends (its own locals are read only by the way that goes
  on), and the function answers a value only when every `return` gives the same. The right side of an `and` or an `or`
  whose left side is unknown is a branch as well. **A loop with a condition it does not know** must end by itself
  (`closed/counted_loops.spite`): one side of the condition is a whole-number local, or it plus a constant, every
  assignment to that local in the loop adds a constant towards the bound, one of them in the body's own block so each
  turn makes it, and the bound reads no local the loop assigns and nothing on an object, or in a buffer, that the
  loop writes. A counter past its type's room halts the program, and gives the run up unless its sum is proven to
  fit. Its body is followed again until no value changes, which ends since a value only ever goes from known to
  unknown. **A function called on what the run did not make** is followed with an unknown `this`: a read answers
  unknown and changes nothing, a write gives up. The run gives up at a write on anything it did not make, a
  write into a text constant, a `crash` or stop it may reach, any other loop with an unknown condition, a singleton
  first used in only some branches, a conversion that may halt, arithmetic outside the `Integer`
  and `Long` room it works in (a division only of known non-negative numbers), an intrinsic `Meanings` does not state
  (foreign calls, waits, the system, a function value's bits), a function value called, a class with a `dispose_foreign_resources()`, a
  singleton made with arguments, 100000 steps or 48 calls deep. A run that reaches its end wrote only objects it made,
  called nothing outside, and stopped, so leaving the making out changes nothing but its own work; the singletons it
  used first are handed back, in order, as the quiet rules hand them.
- **Buys**: a default the constructor replaces or nothing reads is left out even when its making loops, writes a
  dictionary or holds a `crash` it never reaches ([optimizations.md](optimizations.md#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet)).
- **Falls back**: not quiet; the default is made.
- **Lives in**: `high_intermediary_representation/closed` (`makings.spite`, `intrinsics.spite`, `bytes.spite`, with
  `value.spite`, `object.spite` and `cell.spite`), reading `low_intermediary_representation/lowering/meanings.spite`
  and `low_intermediary_representation/numbers.spite`; asked by `quiet_values.spite` for the defaults `replaced_defaults` drops, when a making is not
  quiet by [the rules above](#a-quiet-value-changes-nothing-handed-in-and-never-halts).
- **Checked by**: tests/memory/default_replaced_runs_on_what_it_makes, tests/memory/default_replaced_runs_through_a_shape_call, tests/memory/default_replaced_runs_through_its_own_buffer,
  tests/constructors/default_kept_runs_into_a_crash, tests/settings/a_default_reading_settings_is_never_made,
  tests/settings/a_default_reading_settings_is_never_made_development, tests/settings/default_kept_decides_by_a_setting.

### A loop in bands is followed in order

- **Status**: built.
- **Rule**: the [run of a making](#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing) meets loops that
  earlier passes cut into bands, and calls they start at once. Both answer the same whatever number of threads runs them,
  so the run takes the one way it can follow: one processor, each started call finished where it starts, each join
  answering what the call answered. What a band asks the compiler for (`_processor_count`, `_same_object`, the rooms for
  claims and parts) is answered by `closed/intrinsics.spite`. Work that needs more, such as a call to C, ends the run as it
  does anywhere else.
- **Buys**: [a making that runs to its end](optimizations.md#a-making-that-runs-to-its-end-on-what-it-makes-is-quiet) stays
  quiet when a function it calls gets bands. Without it `ProgramClasses.of`, a `filter` that got bands, made the
  compiler's `Layout` a default it had to build for every `FunctionLowering`, and a small program took 3.2 s to compile
  instead of 1.25 s.
- **Falls back**: the default is made and then replaced.
- **Lives in**: `high_intermediary_representation/closed/intrinsics.spite` and `closed/makings.spite`, embedded.
- **Checked by**: tests/memory/a_default_whose_making_filters_in_bands_is_left_out (counts with `--debug-memory`).

### The one class a `type` admits

- **Status**: built (wider than the old rule).
- **Rule**: with the whole program known, an attribute read through a `type` is read at the offset every class that
  fills it shares, with no class test; off in interactive builds
  ([values_and_types.md](../../documentation/values_and_types.md#inline-types-and-duck-typing)).
- **Buys**: no class test on a read through a `type`.
- **Falls back**: a test of the class id, for a member some filler answers with a function, a shape call with
  arguments, or an offset another union takes.
- **Lives in**: embedded, the high pass `high_optimization_passes/untouched_attributes` (`optimized`), and the lowering (`lower_shape_call`).
- **Checked by**: none aimed at it (tests/unions/class_through_shape and tests/unions read through a `type`).

### A condition known while compiling is an error

- **Status**: built (D1746).
- **Rule**: outside a generic class, a walk and a copy made for what a call hands (a `Class` or `type` argument, a
  known function; mortaro/spite#849), an `if` or `while` whose condition the builder decides while compiling, and a `fallback` that folds false, are refused: the condition is always true or always false, so writing
  it tells a reader nothing. A condition that reads a `Build` field is kept, since the field is set from the command
  line and choosing the branch is its purpose; the literal `while true` is refused like any other (a loop states
  the condition it runs under). A
  bare name is judged by the narrowing errors instead ("already narrowed", a plain value). A `fallback` or `crash`
  that folds true is "Proving what is proven is an error"; a `crash` that folds false is the next section
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)).
- **Buys**: no dead branch in the source.
- **Says why**: when the condition asks `Fish.satisfies_type(Sounding)` and the class doesn't fit, the error ends with the first member the class lacks or holds with another type, in the words of [the rule for what fits a type](../../documentation/values_and_types.md#what-fits-a-type), for `if`, `while`, `fallback` and `crash` (also in a copy made for a class). `lacking_members.spite` finds it.
- **Kept**: a condition whose other side does something (`launch() or true`) isn't rewritten, since the call would go with it. The error says to move the
  call to a line of its own.
- **Falls back**: refused, "'if 2 > 1' is decided while compiling and is always true here, so it tells a reader
  nothing: remove the 'if' and keep the code it runs".
- **Lives in**: `decided_conditions.spite` (`note_a_decided_condition`, from `build_if`, `build_while` and `build_assert`),
  judged by `proofs/proven_checks`; `reads.spite` counts each `Build` read it folds (`folded_build_read`).
- **Checked by**: tests/conditions/decided_if_true, tests/conditions/a_decided_condition_keeps_what_it_calls, tests/conditions/decided_if_false, tests/loops/decided_while,
  tests/failure/decided_fallback_false; tests/conditions/decided_conditions_kept, tests/testing/class_or_type_copies_keep_both_tests.

### A `crash` that folds false is a compile error

- **Status**: built.
- **Rule**: a `fallback` or a `crash` that asks only what is decided while compiling folds; a `crash` that folds false is
  refused when the program would stop there every time the function runs and the program reaches the function, naming
  the instance and each side of an `and`; a `fallback` that folds false answers its default and the rest of its block is
  not compiled, and so is the rest of a block after a `crash` that folds false
  ([metaprogramming.md](../../documentation/metaprogramming.md)).
- **Decided**: a `Build` field, a `Fact`, a Boolean constant, a comparison of two written numbers, and every answer of
  [a walk over known classes](#a-walk-over-known-classes-is-decided-while-compiling), and what
  [the next section](#a-crash-over-a-preloaded-file-is-worked-out) works out. The condition of an `if` on such a value decides which branch counts.
- **Not refused**: a `crash` in a branch that never runs; one under an `if`, a `while` or a `switch` case not decided while compiling, or after a `return`, a
  `fallback` or a `crash` under one, since the function can run without reaching it, and it stays a `crash` that halts at run time; one in a function the
  program does not reach, in every build. The refusal is this proof's and never the builder's, so a function built only
  because an inspectable build keeps it (`Environment.optimizes_the_program` is false), or called only from a branch a late fact drops, is not refused.
- **Reach**: `proofs/folded_crashes/reach.spite`, walked only once a `crash` is found, so a program with none pays nothing:
  from the entries, what tree shaking protects and the constructors of singletons, through `HighOptimizationPasses.References`, without the branch a decided
  condition drops. What lists a class's functions (`.functions`, and the functions that call one from there) is not followed, so a function that is only
  listed is not refused. One called by its name is judged by [its own section](#a-crash-only-a-name-reaches).
- **Buys**: a generic class that cannot work for a class is refused for it, and a broken shape of the program stops the
  build.
- **Falls back**: refused, "'crash ...' always halts in ...: its condition is decided while compiling and is false
  ...".
- **Lives in**: the proof `proofs/folded_crashes`, run once the facts are answered; `crashes.spite` (`build_crash`)
  stops compiling the block after a `crash` it folded.
- **Checked by**: tests/failure/folded_crash, tests/settings/folded_build_crash, tests/failure/folded_crash_and_side,
  tests/templates/empty_walk_crash, tests/functions/snapshot_argument_writes, tests/failure/folded_crash_checked,
  tests/failure/folded_crash_after_a_decided_if; tests/failure/folded_crash_uncalled, tests/failure/folded_checks, tests/failure/folded_crash_not_decided.

### A crash over a preloaded file is worked out

- **Status**: built (mortaro/spite#466).
- **Rule**: a `crash` that [the section above](#a-crash-that-folds-false-is-a-compile-error) would refuse if its condition were
  written `false`, and whose condition the compiler can run to the end on values it knows, is refused with the same words when the answer is
  false and the run read a preloaded file for it. The run is the one of [a making](#a-making-that-runs-to-its-end-on-what-it-makes-changes-nothing), so no function is
  known by its name: `text.contains("amount")` runs the library's own Spite code over the bytes of `text`.
- **Known**: a number, `null`, a text constant; what a function answers when the run follows it to its end; and
  - **a local** declared once in its function and never assigned, whose value is known. A text never changes once it is made. An object
    of another class counts only while every other line that names the local is one the run can follow as well, and
    hands on nothing but a number, an enum value or a text: the object is frozen, and a write on it ends the run. A line that makes another
    object of it, as `Model(bytes)` does, counts when the local that gets this object is declared once and only looked at in the same way.
  - **an attribute** of an object the run didn't make, when it holds an object and the only write to it in the whole
    program is its own default, and that default is a text or a singleton made with known arguments.
  - **an attribute no write but its default reaches**, of a text or a buffer the run knows the bytes of: its default's value.
  - **a singleton made with known arguments**, such as `Volume("shaders")`: its making is run once, and of its attributes
    those are known that nothing writes after a making and that hold a number, `null` or a text.
  - **a preloaded file**: the files are the ones the executable will hold, read through the same `Symbols.VolumeTable`.
- **Never runs an effect**: the run has no foreign call, no console, no clock and no file of the disk. It gives up there, and the `crash` is asked
  when the program runs, as it is after too many steps (100000, and 40 more for each byte of a preloaded file behind the values asked), 48
  calls deep, over a decimal, or over anything it doesn't know. The same
  code without `preload` reads the disk, so it is asked at run time.
- **A larger file**: one over 100000 bytes counts as 25000 of them. So a program that reads the head of each block and steps over the rest, as one
  does that looks for a part in a `.blend`, is followed through a file of any size up to 100 MB, and one that reads every byte isn't. Runs
  over larger files that gave up share 4 million steps in a build; after them no larger file is asked, so a program that
  carries a long text pays for it once and not at every `crash`. Giving up is never an error: the same `crash` is then asked while the program runs.
- **Two texts of other bytes are two objects**: `written == name` asks first if both are the same object. Of two constant texts that isn't known, since
  equal ones are kept once, unless their bytes differ.
- **Only over a preloaded file**: a `crash` over a text the program itself writes, or over a file its volume doesn't hold, still stops the program
  when it runs, as `tests/strings/color_from_text` says it does. So a program without a `Volume` isn't studied, and compiles as fast as before.
- **A filled default waits**: a default that fills a list or a dictionary, that nothing writes again and that comes to its end alone, without
  `this` and without a singleton, is run when something reads it. Every `String` has such tables for its plurals, and running them for each text
  took thousands of steps.
- **Buys**: a shader, a table or any other text the program carries is checked when the program is built.
- **Falls back**: the `crash` stays.
- **Lives in**: `high_intermediary_representation/closed` (`known_values.spite` for the function's locals, `outside.spite` for attributes and
  singletons, `preloaded_files.spite`), asked by `proofs/folded_crashes` for a `crash` nothing simpler decided.
- **Checked by**: tests/packages/crash_over_a_preloaded_file, tests/failure/crash_over_what_a_function_answers; tests/testing/a_crash_over_known_values_that_holds_runs,
  tests/failure/a_crash_the_compiler_cannot_work_out_runs.

### A call that stops over a preloaded file is worked out

- **Status**: built (mortaro/spite#466).
- **Rule**: the run of [the section above](#a-crash-over-a-preloaded-file-is-worked-out) follows a call too. If a line runs every time its function does, every
  local it names is known, a preloaded file stands behind one of them, and the run comes to a `crash` that is false, the line is refused:

  ```gdscript piece
  var knight = Model(text)
  var helmet = knight.object("helmt_3_01")
  ```

  `Model` keeps the parts it read from the file, `object` looks the name up and has `crash place != null`. The mistake names the call with what it was
  given, `object("helmt_3_01")`, and the `crash` it comes to.
- **Sure**: a `crash` counts only while the run has followed no condition it couldn't work out. After one, the program may have left before.
- **Never runs an effect**, and **falls back** like the section above: the call stays, and its `crash` is asked when the program runs.
- **Known**: an object such as `knight` counts while each other line that names it is one the run can follow, as above. A line that hands nothing on is one of
  them, and so is a line that stops.
- **Buys**: a part, a table or a text that a program asks its own files for by a wrong name is found when the program is built.
- **Lives in**: `high_intermediary_representation/closed` (`sure_stop.spite`, noted by `makings.spite`), asked by `proofs/folded_crashes`.
- **Checked by**: tests/packages/a_call_that_stops_over_a_preloaded_file, tests/packages/a_part_missing_from_a_preloaded_blend,
  tests/packages/a_part_of_a_blend_is_asked_at_run_time, tests/packages/a_call_that_may_stop_over_a_preloaded_file_runs.

### A crash only a name reaches

- **Status**: built (mortaro/spite#1295).
- **Rule**: `troll.functions["roar"]` names a function that nothing else may call. When `call_function()` calls it and the program gets there on every
  path from its start, a `crash` in it that folds false is refused with the words of the section above.
- **Followed**: from the entry's attributes and constructor, line by line, into every function of the program that a line always calls. The local that
  holds the function found is followed until something under a condition may have given it another.
- **Ends the walk**: a `while`; a `return` or a `fallback` that may leave; anything that may not come back, which is a call through a function value or a
  `type`, a C function, a call of the program's own that holds one of these, and every function of the library outside `_finite_classes`
  (`Console` without its reads, texts, lists, dictionaries, numbers). What the walk doesn't reach compiles and halts when it runs.
- **Buys**: a program that can only stop there is refused, and one that may work never is.
- **Lives in**: `proofs/folded_crashes/sure_runs.spite`, made only once a `crash` that folds false was found.
- **Checked by**: tests/failure/folded_crash_called_by_its_name; tests/failure/a_folded_crash_that_is_only_listed_runs,
  tests/paths/a_folded_crash_called_by_its_name_on_some_paths_runs.

### A walk over known classes is decided while compiling

- **Status**: built, for what `building/folded/constants.spite` answers.
- **Rule**: a class named in the code (a folder's class included), `$T`, `class`, the parameter of a walk over classes,
  and a `var` or a parameter given one of these and never assigned again are constants, and so are their `name`,
  `name_with_outer_classes`, `outer_class` (when there is one), `nested_classes`, `functions` and a class's `attributes` (when its fill lists them: not for `String`, a scalar, a list or a dictionary), `Spite.Class.instances` (the
  program's classes, which no code can add to or take from while it runs), a list literal that only names classes; `count()`, `is_empty()`, `map_name()`,
  `contains`, `count_name_starts_with` and `count_name_ends_with` of a constant list; `first()`, `last()`, `[n]` written as a
  whole number and `["Name"]` of a constant list of classes, which are the item (`first()`, `last()` and a name
  a constant `T?` holding it, proven present, so a `crash` on a local holding one is removed as proven, as after
  `Phase.values.find_by_name('update')`), or run time when there is none; `starts_with`, `ends_with`,
  `contains`, `split` and `length()` of a constant text; `+`, `-` and `*` of a count with another known whole number while
  the answer fits an `Integer` (`known_arithmetic`; one that does not fit stays at run time, where it halts as any
  arithmetic that does not fit); and `==`, `!=`, the orders, `and`, `or` and `not` over them.
  Each answers what the object made at run time would answer, from the same names (`DescribedNames`, `FolderMap.nested_classes_of`).
- **Walks**: `each` over a constant list of classes with a walker of the class is one call per item, of a copy
  of the walker that knows it: the copy binds the class as `Theme.nested_classes.each(...)` does (`walked_class_keys`),
  so inside it the class is a type, makes its objects and narrows `value.class == part`. A call of a function, of this class or of another object, handed a class
  constant is a copy for that value (a class alone binds it the same way, `_over_<Class>`), and inside any walk copy so is
  a call handed any constant, however deep (#601: a copy is made once per function and constant, and constants are
  only read from the program, so there are finitely many). A
  function that takes a class is never built on its own as an uncalled function (`is_a_walked_member`).
- **A list stays known only while nothing can write to it**: a local or parameter holding a known list is known only when each
  mention in the function is a read (`stays_as_it_was`) or an argument of a function that only reads it. Anything else is
  built as it was written, at run time, undecided.
- **Buys**: a walk whose every check folds costs nothing at run time: no reflection object is made for it, and a `crash` that
  holds is not written. A walk over `Spite.Class.instances` that checks the program's layout refuses the build, as the compiler's own `folder_layout` does (`tests/compiling/compiler_folder_layout_broken`).
- **Falls back**: what does not fold (an attribute's list, a call on another object handed no class, a filter over a constant list, a text with holes, an index that is not written as a number or a name, or names no item) is run time, so
  a `crash` under it is not decided.
- **Lives in**: `building/folded/constants.spite`, `building/folded/known_copies.spite`, asked first by `Values.value_of`.
- **Checked by**: tests/reflection/reflection_names_fold, tests/optimizing/attribute_list_folds, tests/optimizing/reflection_list_first_folds, tests/optimizing/reflection_list_last_folds,
  tests/optimizing/reflection_list_index_folds, tests/optimizing/reflection_list_name_folds, tests/templates/namespace_walk_decided, tests/templates/known_list_walk, tests/names/class_name_is_short; tests/reflection/reflection_name_crash, tests/templates/known_list_walk_crash, tests/numbers/known_count_sum_crash, tests/lists/known_count_product_that_does_not_fit_halts,
  tests/templates/walk_name_crash,
  tests/markup/registry_finds_components, tests/packages/namespace_argument_folds,
  tests/reflection/reflection_count_crash, tests/reflection/reflection_names_contains_crash, tests/templates/namespace_walk_crash,
  tests/templates/namespace_walk_helper_crash.

### Tree shaking: what `main` can reach

- **Status**: partly built.
- **Rule**: only what the entry reaches is kept, transitively: a function called, a member a dispatch may call, a
  function taken as a value ([compiler.md](../../documentation/compiler.md)).
- **Buys**: a program carries none of what it does not use.
- **Missing**: reach is decided only while the high representation is built: a function whose only callers were
  inlined, or that sits in a branch folded later, is still written; a function nobody calls is never built, so it
  is not type-checked; an inspectable build keeping everything.
- **Falls back**: keeps too much, never too little.
- **Lives in**: `builder.spite` (`build`), `building/context.spite` (`need`).
- **Checked by**: tests/programs/folded_helpers, tests/failure/folded_crash_uncalled, tests/unused/unreached_function_reads, tests/programs/hello.

### What a class object holds is known while compiling

- **Status**: built (mortaro/spite#54), for the attributes a class object's fill gives a constant.
- **Rule**: a class object (`Spite.Class`, `Spite.Enum`, `Spite.Union`, `Spite.Type`) is made
  once, by the fill the compiler writes for it, which runs the reflection class's defaults and then its constructor
  on the new object. An attribute of the reflection class that its constructor writes once, at the top of its body,
  from a parameter it never assigns, and that no other function of the program writes (its defaults aside, which run
  before the constructor) nor any `type` member of its name can reach, holds for the object's whole life what the
  fill handed that parameter. Where that is a whole number, a decimal, a text, `null` or another class object, it is
  known while compiling. The facts are proven from the built program at each compile, never taken from the library
  ([reflection.md](../../documentation/reflection.md#the-spite-classes)).
- **Buys**: a call of a function that only answers such an attribute (`get_name`, `get_is_singleton`, a value's text), on a class object written in the code, on another such answer (`Monster.outer_class.name`) or on a
  local given one and never assigned again, is the attribute's value, with no test of the object's slot and no fill
  (`high_optimization_passes/class_object_reads`).
- **A `dispose_foreign_resources()` too**: a `dispose_foreign_resources()` only gives things back to C (D5619), and a class object it reads is
  [static data](#a-class-object-is-static-data) that is never let go, so a read there folds like any other.
- **Falls back**: an attribute that is a list or a dictionary, one the fill works out from a late answer
  (`is_stateful` of a program class), a class object read from a list, an attribute that is not
  [only given by its defaults](#an-attribute-only-its-defaults-give-a-class-object-holds-it) or a parameter of a
  function that is not a copy for one class, and any build
  that keeps everything (`Environment.optimizes_the_program` is false) read the object at run time, as before.
- **Lives in**: the proof `proofs/steady_class_objects`, registered among the high passes right before
  `class_object_reads` (`HighProgram.steady_class_object_values`).
- **Checked by**: tests/optimizing/class_object_reads_fold, tests/lists/class_object_read_in_a_drop_at_exit, tests/reflection/reflection_names_fold,
  tests/enums/enum_reflection (output only).

### An attribute only its defaults give a class object holds it

- **Status**: built (mortaro/spite#54).
- **Rule**: an attribute whose every write in the built program is in a defaults function of its class, at the top of
  its body, writing one class object named in the code (the same in each defaults function the class has), holds that
  object whenever an object of the class is read, as long as nothing before the write in the defaults can reach the
  object being made: for a class with many objects, no value before it reads `this`; for a singleton or the entry,
  which another function can reach while it is made, no value before it reads `this` or calls anything. It falls when
  a `type` member shares the attribute's name, or when an object of the class is made without its defaults.
- **Buys**: a read of what a class object holds through such an attribute, on a local or `this`, is the constant
  `class_object_reads` gives that class object (`keeper.held.name` is `"Monster"`).
- **Falls back**: any other write (a constructor, a reflection writer, a write in a branch), and a read through a
  call, read the attribute at run time.
- **Lives in**: `high_optimization_passes/class_object_reads/steady_attributes.spite`.
- **Checked by**: tests/optimizing/class_object_read_through_an_attribute.

### A class object is filled only where it is read

- **Status**: built (mortaro/spite#54).
- **Rule**: a fill runs only from a read of its class object's slot, and the only values that read one are a class
  object written in a function and a `.class` of a value, which reads the object of each class it may answer. A fill
  that no function but the fills reaches through those, transitively through the fills that are reached, never runs.
- **Buys**: such a fill is not compiled, nor what only it called (`high_optimization_passes/unread_fills`).
- **Falls back**: a fill reached from a function that is dropped later stays; builds that keep everything
  (`Environment.optimizes_the_program` is false) keep every fill.
- **Lives in**: `high_optimization_passes/unread_fills`.
- **Checked by**: tests/unused/unread_fills_are_left_out, tests/optimizing/class_object_reads_fold, tests/enums/enum_reflection.

### A fill makes nothing but its objects

- **Status**: built (mortaro/spite#620).
- **Rule**: a fill is written by the compiler's reflection writer, and its statements are a making of a reflection
  object, a list, a dictionary, a `File` or a `Directory` kept in a local, an `append` or `set_at` into such a local,
  and the constructor of its own class object. Making those and filling them does nothing but allocate and read the
  class objects named in them. So a local of a fill that nothing reads but its own `append`s and `set_at`s (the
  collection of a reflection field that `unread_fields` took out of the constructor) can go with them, and with it
  every class object only it named.
- **Buys**: the fill does not make the parts nothing reads, and the fills only they reached are not compiled
  (`high_optimization_passes/unread_fills/unread_parts.spite`, before the reached fills are found).
- **Falls back**: a local read anywhere else, inside an `if` included, stays with everything that fills it.
- **Lives in**: `high_optimization_passes/unread_fills/unread_parts.spite`.
- **Checked by**: tests/unused/unread_fills_are_left_out, tests/classes/static_class_objects.

### A class object is static data

- **Status**: built (mortaro/spite#620; a class object a `dispose_foreign_resources()` reads too, mortaro/spite#1543).
- **Rule**: a fill only makes objects and stores them into its own class object; it reads what no other fill writes,
  and no fill reads what another class object holds. So the fills can run in any order, once each, before the entry
  runs and before any other thread starts, with every class object at an address fixed in the executable, and each
  read of a class object is that address. Such an object is never let go, so a `dispose_foreign_resources()` at exit reads it like any
  other code, and a `dispose_foreign_resources()` only gives things back to C (D5619): nothing in it can see when a fill ran.
- **Buys**: no test, claim or wait at a read, no fill nesting inside another, and no allocation of the object itself
  (`high_optimization_passes/static_class_objects`, `low_intermediary_representation/lowering/static_class_objects.spite`).
- **Falls back**: builds that keep everything (`Environment.optimizes_the_program` is false) fill on first read.
- **Lives in**: `high_optimization_passes/static_class_objects`.
- **Checked by**: tests/classes/static_class_objects, tests/classes/class_object_read_in_a_drop_is_static, tests/lists/class_object_read_in_a_drop_at_exit, tests/classes/threaded_class_objects.

### A reflection field's write that goes keeps what its value does

- **Status**: built.
- **Rule**: a write to a field of a reflection class that no built function reads goes with the field, and its object
  and its value are each kept as an evaluation unless they are quiet: a literal, a local, `this`, a read of something
  quiet, a conversion of something quiet, or a making with no arguments whose defaults and
  constructor `HighIntermediaryRepresentation.QuietValues` proves quiet. A call is never quiet here, since it may
  change the object it is called on, nor a making with arguments, since its constructor may change what it is handed ([reflection.md](../../documentation/reflection.md#what-the-compiler-leaves-out)).
- **Buys**: the field's slot and its write go without changing what the program prints or changes; the evaluation
  lets go of what it answered, so nothing made leaks.
- **Falls back**: keeps the evaluation, never drops one that could do something.
- **Lives in**: `high_optimization_passes/unread_fields`, which asks [`proofs/attributes_nothing_reads`](#a-field-of-a-reflection-class-that-nothing-reads).
- **Checked by**: tests/compiling/unread_reflection_field_keeps_its_effects.

### A field of a reflection class that nothing reads

- **Status**: built.
- **Rule**: an attribute of a class the compiler describes to programs (`Spite.Class`, `Spite.Function` and the others of
  that list) that no built function reads, that no shape names as a member and that no parent keeps, is unread. The
  proof also tells where those classes are made, with which arguments, and which names a constructor's body reads, so a
  parameter nothing reads can be told.
- **Buys**: the attribute has no slot and no write, and a constructor's unread parameter is dropped with its arguments
  ([a reflection field nothing reads has no slot](optimizations.md#a-reflection-field-nothing-reads-has-no-slot)).
- **Falls back**: the attribute stays.
- **Lives in**: `proofs/attributes_nothing_reads`, asked by `high_optimization_passes/unread_fields`.
- **Checked by**: tests/compiling/unread_reflection_field_keeps_its_effects.

## Memory

### Objects that never leave their function live in the frame

- **Status**: partly built (D801, D953).
- **Rule**: a fresh object of a class that holds only numbers, Booleans, enums and singletons, that never leaves its
  function, lives in registers or the frame; a constructor-made local whose class holds text or lists too
  ([memory.md](../../documentation/memory.md)). Comparing it with `==` or `!=` does not make it leave: its room
  in the frame is an address no other object has while it lives, so the comparison answers as it would on the heap,
  and an object compared is placed only in the frame, never in registers, where it would have no address.
- **Buys**: no allocation, no count.
- **Missing**: the fresh result of a function that is not inlined goes to the heap; an object that may be `null`
  goes to the heap; `.memory.section` answering `'stack'`.
- **Falls back**: a heap object.
- **Lives in**: the low proof `proofs/objects_in_the_frame`, run on the low representation after inlining and
  compile-time evaluation (and again after the late inlining, on the functions it changed): it follows each object
  a function makes through its copies, loads, stores, calls and returns, asks whether each callee keeps what it is
  handed (`kept_parameters.spite`: an address made from the parameter and stored only into the parameter, as a
  `Buffer` points at the room inside it, keeps nothing) and reads the class's free function, and records on the
  function how each object that never leaves it is placed (`LowFunction.placed_objects`: in shared registers, in
  registers of its own, in the frame, or, for a `Buffer`, in the frame marked as living inside another value) with
  the fields it has, and whether anything reads an object's count: a load of its count in the function, or a callee
  that loads it (or reads through an address made from it, or copies its bytes). It runs once more right after the
  first cleaning, for an object stored only into one placed then. The pass `low_optimization_passes/object_placement`
  right after it only writes what was recorded, and an object in the frame whose count nothing reads gets no count.
  Fields are noted only for objects the function itself makes, each object's in a list of its own, and the shared
  empty `Buffer` is followed only through the instructions that write a register that may hold it (`room_holders.spite`),
  so an object in a long function costs no walk over the fields and registers of all the others.
  What the callees keep is asked first, for every call of a function that makes something, and held in
  `parameter_answers.spite`. The studies of the functions then only read, so they run on every thread. The order of
  asking doesn't matter: a parameter handed on around a cycle of calls is kept, whichever call is asked about first.
  Only an argument that may be an object, a text's buffer or an address made in the calling function is asked about.
- **Checked by**: tests/generics/generic_vectors, tests/generics/written_codegen_in_frame, tests/classes/owned_objects (output only),
  tests/memory/compared_object_in_the_frame (counts with `--debug-memory`).

### A parameter handed to the same place of the same function is kept by nothing

- **Status**: built.
- **Rule**: a function that calls itself and hands its own parameter on at the same position keeps nothing of it when nothing else in it
  does. Whatever a deeper call does with the parameter, this function does too, so its own code already holds the whole answer.
- **Buys**: the row or the list handed to a function that calls itself (`walker.deep_sum({name: "round", crate: crate}, depth)`), which is
  too large to be written into its caller, lives in the caller's frame: 1,000 calls made 1,000 rows on the heap before and make none now.
- **Falls back**: a parameter that is handed to another position, or that comes back through another function, counts as kept.
- **Lives in**: `proofs/objects_in_the_frame/kept_parameters.spite` (`comes_back_to_itself`).
- **Checked by**: tests/optimizing/a_row_for_a_function_that_calls_itself_lives_in_the_frame.

### A function that may call itself gets no further rooms

- **Status**: built.
- **Rule**: a function that may come back to itself through its calls keeps only the objects in its frame that let go of
  nothing and that it holds one at a time. An object that lets go of its parts, and objects of [several places at
  once](optimizations.md#each-place-that-makes-an-object-has-its-own-room), stay on the heap there. Every room counts
  once for each time the function is on the stack: the compiler's own lowering took 4,208 bytes a level with these rooms
  and 1,584 without, and ran out of stack on a function with 32,768 blocks.
- **Buys**: a program that calls itself deeply reaches as deep as before.
- **Counts as a call**: a direct call; making a function value, for the function that makes it, since `items.each(visit)`
  calls `visit` while it runs; and a call of a function value read from an attribute or a list, to every function that
  flows there. A function that calls what it was handed, as `each` does, gets no further rooms itself and adds nothing to
  its callers: otherwise every caller of `each` would seem to reach every function anyone hands to it, which took 22,179 of
  the compiler's 28,277 functions for ones that call themselves, instead of about 4,900.
- **Falls back**: a function value whose flow is not known is not followed, so a circle only it closes keeps its rooms. A
  freeing is no call here: a circle through a `dispose_foreign_resources()` is as deep as the objects hang together, and
  [freeing takes no stack per link](optimizations.md#freeing-a-chain-takes-no-stack-per-link).
- **Lives in**: `proofs/objects_in_the_frame/repeating_calls.spite`, one walk over all calls, asked once by
  `low_optimization_passes/further_rooms.spite` before the first placement.
- **Checked by**: tests/optimizing/a_function_that_calls_itself_keeps_a_small_frame.

### An object with a drop lives in the frame

- **Status**: built (mortaro/spite#87).
- **Rule**: a `dispose_foreign_resources()` only gives things back to C, so it keeps nothing of its object. An object of a class with one that never leaves
  its function therefore lives in the frame like any other, and its `dispose_foreign_resources()` runs at the release that lets it go: as often, as early and
  in the same order as on the heap.
- **How**: the class's `_free_` function calls the `dispose_foreign_resources()` before it lets go of the attributes. `written_drop.spite` finds that call by its
  place, `kept_parameters.spite` asks whether the `dispose_foreign_resources()` keeps its object, and the rest of the free function is read as if the call weren't
  there. The object counts in its room, and the release that reaches zero sets the count to one, calls the `dispose_foreign_resources()`, lets go of the
  attributes and frees nothing.
- **Buys**: a handle made, used and let go in each pass of a loop allocates nothing.
- **Falls back**: an object in the heap. That is an object whose `dispose_foreign_resources()` keeps something of it, one that leaves its function, one
  whose class may be in a cycle or is freed link by link, and any in
  [a function that may call itself](#a-function-that-may-call-itself-gets-no-further-rooms). So is an object that may be missing, with a `dispose_foreign_resources()` or without. It never lives in registers, since the `dispose_foreign_resources()`
  needs its address.
- **Lives in**: the low proof `proofs/objects_in_the_frame` and the pass `low_optimization_passes/object_placement` (`run_its_drop`).
- **Checked by**: tests/optimizing/an_object_with_a_drop_lives_in_the_frame.

### A short text that never leaves its function lives in the frame

- **Status**: partly built (D1990).
- **Rule**: a text a function makes that never leaves it, reached only through its own address, the addresses
  added to it (its `Buffer`, the bytes inside) and the `Buffer` read from its slot, each only read, written
  through, compared, copied from or handed to a call that keeps nothing of it, lives in the frame when its bytes fit
  the room inside it; no function of the program keeps a text's `Buffer`
  ([standard_library.md](../../documentation/standard_library.md)).
- **Buys**: no allocation for a short text that only lives in its function.
- **Missing**: a short text held inside a 16-byte `String` value wherever it goes (stored, answered, passed to a
  call that keeps it), mortaro/spite#394.
- **Falls back**: a heap text, made in one block; a join longer than the room is made on the heap even in a
  function where its text never leaves.
- **Lives in**: the low proof `proofs/objects_in_the_frame` (`study.spite`, the derived addresses and the
  frees by class; `kept_parameters.spite`, whether any function keeps what it reads from a text's `_buffer`,
  asked once per program), and the pass `low_optimization_passes/object_placement`, which writes the room and the
  test of the length; `_free_String` (`low_intermediary_representation/lowering/freeing.spite`) leaves a text
  marked as living in the frame where it is.
- **Checked by**: tests/strings/short_text_allocations (counts with `program.live_allocations()`, at the 15/16 and the
  47/48 byte edges), tests/strings/short_text_boundaries (a stored, answered, foreign and handed-out text, output only),
  tests/strings/short_text.

### A default replaced before any read is not made

- **Status**: built.
- **Rule**: an attribute of a local just made, assigned in the straight statements after the making before any
  statement reads the local, and not read by its constructor, is never read with its default: until the local is
  read nothing else holds the object. A quiet default no staying default reads is left out of the making
  ([optimizations.md](optimizations.md#a-default-replaced-right-after-its-making-is-never-made)).
- **Buys**: the default's allocation, count and free.
- **Falls back**: the making runs every default; a branch, a loop, a `return` or a read of the local before the
  assignment keeps it.
- **Lives in**: embedded in the pass `high_optimization_passes/replaced_defaults` (`writes_after_making.spite`
  finds the writes, the pass trims the defaults), read by the lowering through `MakeObject.trimmed_defaults_key`.
- **Checked by**: tests/memory/default_replaced_after_making (counts with `--debug-memory`),
  tests/memory/jsx_nested_tags_set_children (counts with `--debug-memory`).

### A text is written only while nothing else holds it

- **Status**: built, a proof of its own that the pass `high_optimization_passes/constant_texts` asks (D2120).
- **Rule**: every write into a text (into its length, its `Buffer` or the bytes, by any function, through `this`,
  a parameter or a local) writes a text one local of one function holds: the local starts from a text nothing else
  holds (made there, a join, a literal, or the answer of a function that answers only such texts), and until the
  statement of its last write nothing hands it on (stores, answers or passes it to a call that keeps or writes it).
  A text a later pass [appends to in place](optimizations.md#text-appended-to-itself-grows-in-place) is still a plain
  join here. What a function does with its `this` and its parameters (keeps them, writes them) is summarised per function and
  followed through every call until nothing changes. A text's `Buffer` is never kept: it is only read where it is,
  handed to a call that keeps nothing of it, or named by a local that does the same. A function that writes a text
  it is handed is never taken as a value or called through a shape; one that writes a `Buffer` may be, since a text's
  `Buffer` never gets there. When anything breaks the rule the whole program
  keeps every text as today.
- **Buys**: [a text literal made once in the program's data](optimizations.md#a-text-literal-is-made-once-in-the-programs-data)
  and [a text split only to search it](optimizations.md#a-text-split-only-to-search-it-is-scanned-in-place): a text
  nothing writes keeps its bytes for the whole run.
- **Falls back**: every literal is made on each evaluation and every split is made, as before. A literal that starts
  a local the function writes into is made on each evaluation in a program where the rule holds.
- **Lives in**: `proofs/written_texts`, asked by the pass `high_optimization_passes/constant_texts`.
- **Checked by**: tests/memory/constant_texts (counts with `--debug-memory`, and literals appended to and kept),
  tests/optimizing/a_function_value_may_write_a_buffer (the entry makes no text). Since
  D4090 no public function of `String` writes into a text, so only the library and a program reopening `String`
  write one in place; text a program builds (`text = "{text}!"`) is [appended in place](optimizations.md#text-appended-to-itself-grows-in-place).

### A text that only ever holds constant texts is compared by its address

- **Status**: built, registered last among the high passes, on the final representation (D2707, confirmed by Mortaro).
- **Rule**: every text and every collection has a place: a name or a parameter of a function, a function's answer,
  an attribute of a class, or the items of the lists and dictionaries of a place. A text flows from where it is made
  to the place it is given (a name assigned, a parameter passed, an answer returned, an attribute written, an item
  appended, inserted or set, a dictionary value set); lists and dictionaries are joined as in [a list used only as
  a set](#a-list-used-only-as-a-set), so every name for one list shares its items. A place is tainted when a text
  that is not a literal living in the data can reach it: a join, a slice, a `String()`, the answer of a call the
  proof does not follow, a conversion out of a union, the `this` of `String`, a text read through a shape or a
  function value. A place given a value that is only told apart when it is read (a union, a shape, a started call) is
  tainted, because the same name or attribute is read as a `String` or a dictionary further on
  (`var held = json.value`, then `held["age"]` once `held.class` was tested), and nothing says where that one came
  from. A list or a dictionary handed to code the proof does not follow (a function it does not walk, a
  foreign call, a function value, a shape, a conversion into a union) taints its items. The parameters and answers
  of a function taken as a value, of a shape's filler, of the entry, of `String` and `Buffer`, and of every function
  no call of the program reaches (the code that calls it is the compiler's) are tainted, and so is a parameter a
  call leaves out. Taint goes along the flows and from a list to its items until nothing changes. A call of the
  library's `String.equals` whose receiver and argument are in places no taint reaches compares two literals of the
  data. Handing a text to code is not a taint: a text is never written once it lives in the data. The compile-time
  evaluation reads a literal as a copy that keeps the literal's count; it compares two copies of one literal as the
  same object, gives up on comparing a copy whose words changed, and writes a copy it answers as the literal's
  address, so a folded call keeps the identity too.
- **Buys**: [a text that only ever holds constant texts is compared by its
  address](optimizations.md#a-text-that-only-ever-holds-constant-texts-is-compared-by-its-address)
  (`Call.compares_constant_texts`).
- **Falls back**: the call to `String.equals`, as before; so does every marked call of a program whose texts are not
  held whole, which the lowering checks.
- **Lives in**: `proofs/constant_text_holders` (`places.spite`, the places, the flows and the taint;
  `proof.spite`, the walk), a step of `HighOptimizationPasses.Proving`.
- **Checked by**: tests/optimizing/texts_compared_by_address (literals through a list, a parameter, an attribute and a
  dictionary compare the same, and a join and a slice equal to a literal still compare equal),
  tests/strings/a_text_from_outside_equals_a_constant (texts out of a union, a Json, a file, a Buffer and a socket equal the
  literals they spell, and find them as keys).

### A dictionary whose keys only ever hold constant texts hashes their addresses

- **Status**: built, in the proof [a text that only ever holds constant texts is compared by its
  address](#a-text-that-only-ever-holds-constant-texts-is-compared-by-its-address) (D2709, to confirm).
- **Rule**: a dictionary's place has a place for its keys beside the one for its values; joined dictionaries join
  their keys, and a tainted dictionary taints its keys. The key handed to `get_at`, `set_at`, `contains` and
  `remove_at` flows into the keys; `keys()` answers a list whose items are those keys; `copy()` and `deep_copy()`
  share them. A dictionary class (one copy of `Dictionary` the program builds) hashes by address when every call of
  those functions on any of its dictionaries, from outside the class, is on a place whose keys no taint reaches,
  its key type is `String`, and no function of the class is taken as a value or fills a shape. Calls the class makes
  on itself are not counted: they hand on keys its callers handed it.
- **Buys**: [a dictionary whose keys only ever hold constant texts hashes their
  addresses](optimizations.md#a-dictionary-whose-keys-only-ever-hold-constant-texts-hashes-their-addresses)
  (`Call.hashes_constant_texts` on the class's `_text_hash` call, `Call.compares_constant_keys` on its `_same_text`
  call).
- **Falls back**: the class hashes and compares bytes, as before; so does a program whose texts are not held whole, and
  a dictionary class that a class object's fill makes in a release, whose dictionaries may be [written into the
  data](optimizations.md#what-a-class-says-about-itself-is-data-of-the-executable) with their slots worked out while
  compiling (`high_optimization_passes/static_class_objects`, `HighProgram.hashed_by_content`).
- **Lives in**: `proofs/constant_text_holders` (`mark_the_dictionaries`), lowered in `lowering/calls.spite`.
- **Checked by**: tests/optimizing/texts_compared_by_address (a dictionary of literal keys answers, orders and prints as
  before, and its class's `_tag_of` hashes no bytes; a dictionary of the same shape given a joined key keeps hashing
  bytes).

### A data constant is never counted

- **Status**: built, embedded in the pass `low_optimization_passes/uncounted_constants` (D2200, to confirm).
- **Rule**: a register holds a data constant when every write of it is the address of a text literal laid out in the
  program's data or of a static object, a `0`, a copy or a pick (`if`-select, a join of edges) of registers that
  hold one, or the answer of a function every `return` of which answers one; a parameter never does. Inside one
  block, a register the block has set to such an address (or copied from one) holds it until it is written again,
  even when other paths give the register something else: the count taken where an `if` gives a name a literal is
  left out there. Such an object
  is never freed and nothing writes it in place: a literal lives in the data only where [a text is written only while
  nothing else holds it](#a-text-is-written-only-while-nothing-else-holds-it), a write into one takes its copy as
  before, and a test for being held once (`_ready_to_grow$made`) sees a count far from one. Which functions answer only
  constants is worked out over the whole program until nothing changes; none is under `--hot-reload`, where a
  function can be replaced.
- **Buys**: [a data constant is never counted](optimizations.md#a-data-constant-is-never-counted): no retain and no
  release on such a register, so no locked count update on a constant, the count words every thread would share.
- **Falls back**: a register written once by anything else (a load, a parameter, an unknown call) is counted as
  before, even when it holds a constant at run time; a holder that lets go of a constant it was handed uncounted
  (a list, or the release of a name a constant reached on one path) takes its count down by one. A constant starts at 2^60, so no run takes one to zero (a billion such lettings go a
  second would take 36 years).
- **Lives in**: `low_optimization_passes/uncounted_constants` (`constant_registers.spite`, the registers of one
  function; `constant_answers.spite`, the functions that answer only constants), embedded.
- **Checked by**: tests/memory/data_constants_are_never_counted (counts with `--debug-memory`, texts let go by their list
  and read again), tests/optimizing/data_constants_are_never_counted_in_the_low_ir (no count update on a constant register).

### Labels nothing writes that hold the same text are one

- **Status**: built, embedded in the generator (`generators/windows_x64/portable_executable.spite`, D4120 to D4124, to confirm).
- **Rule**: two labels of the program's data may share one offset when both go to the read-only section (the labels
  the lowering marks constant), neither has an address filled into it (`pointer_labels`), and their bytes read as the
  same text. Nothing writes such a label (a write would be an access violation, never a changed constant), nothing
  compares two of them by address, and the generator lays out the place and call tables after the code is written,
  so a reader of either label reads the same bytes through either address. The place and call tables hold each
  distinct text once by construction: an entry says where its text is, and the crash report follows it.
- **Buys**: [each text a crash report reads is written once](optimizations.md#each-text-a-crash-report-reads-is-written-once):
  the compiler's own `.rdata` went from 313.7 MB to 44.6 MB.
- **Falls back**: a label whose bytes are not a text (a decimal, the cycle table), one an address is filled into, and
  every label of a hot-reload build keep their own offset.
- **Lives in**: `generators/windows_x64/portable_executable.spite` (`shared_text_of`), the tables in
  `generators/x64/places.spite`, `place_entries.spite` and `shared_texts.spite`, embedded, which both targets share;
  the Linux target's layout in `generators/linux_x64/executable_and_linkable_format.spite`.
- **Checked by**: tests/templates/each_crash_text_is_written_once (the read-only section of its own executable holds an inlined
  function's overflow words once), and every crash and frame report of the suite (tests/failure/crash_reports_frames and the
  hot-reload crash tests) for the tables.

### An interpolation compared in place answers what its text answers

- **Status**: built, embedded in the pass `high_optimization_passes/constant_texts` (D2125, to confirm).
- **Rule**: an interpolation handed straight to the library's `String.equals`, `contains`, `starts_with` or the
  compiler's `_holds_piece` is equal to a run of the other text exactly when each piece, in order, matches where the
  last one ended: a text piece byte for byte, an `Integer` or `Long` hole as the digits its text has
  (a `-` below 0, the digits from the last). The holes are worked out in the order the join works them out, and the
  join reads its text holes' bytes only after the last hole, as the comparison does, so no call runs between a hole
  and its reading that the join did not have too. A join on the left of `==` is compared in place only when the
  right side is a local, `this` or a literal, which nothing a hole calls can change. The written pieces are
  literals living in the program's data, so the rule runs only where [a text is written only while nothing else
  holds it](#a-text-is-written-only-while-nothing-else-holds-it).
- **Buys**: [an interpolation only compared is compared in
  place](optimizations.md#an-interpolation-only-compared-is-compared-in-place): no text is made for it.
- **Falls back**: the interpolation is made and compared, as before.
- **Lives in**: `high_optimization_passes/constant_texts/compared_joins.spite`, embedded; the comparisons are
  written by `piece_forms.spite`.
- **Checked by**: tests/memory/compared_joins (matches, mismatches, empty pieces, negative, zero and `Long` holes, the
  order of holes that call, and the counts with `--debug-memory`).

### Local and variadic lists in the frame

- **Status**: built (D991, D5585).
- **Rule**: a local list made by a literal or `List<T>()` and filled at its own level, then only read, lives in the
  frame; a variadic list its callee only reads lives in the caller's frame
  ([functions_and_operators.md](../../documentation/functions_and_operators.md)).
- **Why it holds**: only the function's own names reach the list, and each use of them is a read, so nothing writes to it,
  keeps it or answers it. A read is `count`, `[]`, or handing the list to a function that only reads it: one whose
  every mention of the list (its `this`, for a function of `List`) is a read of a number in it, the read of an item, or
  handing it to another such function. That question is asked of the whole chain of calls at once, and a refusal goes back to
  every function that hands the list on, so a function that calls itself is a reader when nothing else in it speaks
  against it. A function that may wait is never one, as its call could go on after the caller's frame is gone. A text or an
  object in the list is held by the function itself, one count each, from where it is written to where the list would
  have been let go.
- **Buys**: no allocation.
- **Missing**: a list written to (`list[0] = value`, `append` further on, `sort_by`); a list a function answers; items that
  sit inside the list's storage, or may be missing.
- **Falls back**: a heap list.
- **Lives in**: the speed proof `proofs/lists_in_the_frame`, which records on the list's declaration (and on a name that
  only holds it) how many items it holds (`Declare.frame_items`); the lowering lays out what was recorded
  (`lowering/frame_lists.spite`). It runs twice. After the acceptance proofs it takes the lists that are only counted and read
  by index, whose items alone lie in the frame. After the last high pass it takes those handed to readers (`Readers`),
  which lie there whole (`Declare.is_a_whole_list`). A name declared twice in one function is never
  placed in the frame. The first run comes before the cleaning passes, so a pass that hands such a list to a call takes it
  back out: a loop run in bands passes every list it reads to its band functions, which read a list object, so the
  banded loops pass clears `frame_items` on those lists and on the names that hold them, and the second run asks again.
- **Checked by**: tests/unions/frame_lists, tests/unions/frame_lists_of_decimals, tests/unused/variadic_answers_in_frame,
  tests/memory/a_list_of_texts_lives_in_the_frame, tests/memory/a_list_of_objects_lives_in_the_frame,
  tests/memory/a_list_handed_to_a_reader_lives_in_the_frame,
  tests/optimizing/a_short_list_for_a_function_that_calls_itself_lives_in_the_frame,
  tests/strings/text_building (output only), tests/lists/band_passes_read_a_list_the_frame_would_hold.

### A list its callee only walks is never made

- **Status**: built for literal lists of at most 8 items (mortaro/spite#486).
- **Rule**: a list made, filled with plain values and read only by one call, whose callee's whole body is
  `parameter.each(walker)` with a walker of the callee's own class, is the callee's copy taking the items, each walk
  one call per item in order ([optimizations.md](optimizations.md#a-list-made-only-to-be-walked-is-never-made)).
- **Why it holds**: the list is fresh and no other name reaches it, so the walker cannot change it; `each` reads its
  items in order and calls the walker once for each; the callee keeps, answers and hands on nothing of the list. The
  copy shows the callee's place, so a crash report names the same frames.
- **Buys**: no list, buffer or appends per call; the call costs what the hand-written calls of the walker cost.
- **Missing**: a callee that does more than walk (a count, an index, a test); a walker passed in; a list built in
  a loop.
- **Falls back**: the list is made and walked.
- **Lives in**: `proofs/walked_lists`, which the high pass `walked_lists` asks for each candidate call before it
  writes the copy.
- **Checked by**: tests/memory/walked_lists.

### A function value its callee only calls lives in the frame

- **Status**: built.
- **Rule**: a function value passed to a function whose every mention of it is a call lives in the caller's frame
  ([functions_and_operators.md](../../documentation/functions_and_operators.md)), also when it is one of several picked
  while running: [each place that makes one has its own room](optimizations.md#each-place-that-makes-an-object-has-its-own-room).
- **Falls back**: a heap function value with a counted receiver.
- **Lives in**: indirectly, `compile_time_evaluation/partial_evaluation.spite` (an optimisation, which calls a
  known closure directly) and the low proof `proofs/objects_in_the_frame` (a closure object the inlined callee only
  calls never leaves the caller; `kept_parameters.spite` asks a callee that is not inlined).
- **Checked by**: tests/each_place_that_makes_an_object_has_its_own_room, tests/functions/function_value_in_frame, tests/functions/held_value_functions, tests/templates/function_values.

### A back reference read holds its object

- **Status**: built (D1251).
- **Rule**: a back reference (the attribute of a cycle the compiler picks to hold no count,
  [memory.md](../../documentation/memory.md)) answers `null` once its object is freed, and a read of it holds its
  object for as long as the value read is used, so `child.parent.leave()` whose body lets the parent's owner go
  still runs on a live parent, and frees it when the call returns.
- **How**: the read calls `_back_counted`, which answers `null` when the object's count is zero and otherwise
  raises the count by one and answers the object; the value read is then an owned temporary, let go like a call's
  result. In a program with threads the test and the raise are one compare-and-exchange, retried when another
  thread changed the count between them, so a read never revives an object whose last release has begun.
  A back reference proven present (`crash child.parent`) may still lose its object at any later call that lets the
  owner go, so a read that relies on the proof tests the answer and halts on a freed object, "spite:
  'Child.parent' was proven present, but its object was freed since, and a back reference holds no count: prove it
  again after the call that lets it go, at ...", instead of using `null` as an object.
- **Buys**: no read of a back reference runs on freed memory, on one thread or on two.
- **Costs**: a call, a count up and a count down per read of a back reference, and a test of the answer where it
  was proven present; a program with no back reference
  carries nothing.
- **Lives in**: `low_intermediary_representation/lowering/freeing.spite` (`lower_the_back_counted`),
  `values.spite` (`held_back`).
- **Checked by**: tests/functions/back_reference_calls, tests/programs/back_reference_gone, tests/programs/parent_back_reference.

### A back reference is picked from how the program links its objects

- **Status**: partly built (D759, D1396, D2525, D2526, D2580, D2609, D2746 to confirm).
- **Rule**: an attribute `a: T?` of a class `C` holds no count when one function both sets `c.a = t` and stores `c`
  into `t`'s attribute `f`, which holds a `C` ([memory.md](../../documentation/memory.md)); never from the class
  graph alone, since taking an owning reference for a back one would free an object the program still holds. When
  a function makes `t` and links it this way (`leaf = Leaf(this)`), the made object is the one that points back, so
  `a` keeps its count whatever `f` is: a `f` that cannot be null (`var tree: Tree`) keeps its count too, and the
  cycle is freed by the count that knows it (D2746, #678; before, `a` was picked and the made object, held by
  nothing else, was freed at once, so `a` read `null`). An attribute that is given an object in the assignment that
  makes it (`badge = Badge(worn_by)`) holds that object, often as the only one, so it keeps its count wherever it is
  written that way, also when its own object was made beside it (`var panel = Panel()`, `panel.wear(panel)`). A
  collection `f` holds a `C` when its items are `C`, a union with `C` among its members, or a `type` every member of
  which `C` declares (D2525). An attribute `a: U?` holding a union, or `a: S?` holding a `type`, holds no count when
  every class it may hold links back that way: each class member of the union, or each class of the program that
  declares every member of the `type`; one that does not, or a member that is not a class, keeps it counted (D2526).
  Two objects one function makes side by side and links to each other directly (`question.answer = answer` beside
  `answer.question = question`) both die with that function when neither leaves it, so the attribute of the one made
  later is the back reference: when every function that links the two attributes this way makes the same one later
  and keeps both objects in, and no function stores into that attribute any other way (D2580). To see whether one
  leaves, a call on either object is read into the function it calls, and so is a name that a getter or a setter
  answers (`first.partner_name`, `first.nickname = "anna"`): what either gives out or stores leaves with it. The
  accessors the compiler writes hand on only their attribute and are not read. A pair one function makes where one
  object is reached through an attribute of an object it makes (`last.first`, the `Alpha` a `Link` constructor made)
  and the other is held by a `var` of its outer block, linked both ways there or by the functions it calls
  (`pair_down(head, second, 2)`), points back from the object reached through the attribute: when nothing the function
  makes leaves it, the object its outer `var` holds outlives every object it made, so that back reference is never
  read once its object is freed, but by a `dispose_foreign_resources()` as the function's names go (D2609).
- **How**: each function of the program is read for the stores it makes: `x.a = y`, `x.f.append(y)` (and
  `insert`, `prepend`, `add`, `set_at`), `x.f[k] = y`, and a constructor that keeps its argument in an attribute. The
  accessors, `equals`, `copy` and `deep_copy` the compiler writes into every class are not read: a setter's
  `a = value` would count as a store made apart from any link, and keep every back reference counted. A
  call of a program function adds that function's own stores, with `this` and its parameters replaced by the call's
  receiver and arguments, so `team.recruit(player)` beside `player.play_for(team)` links the two as
  `team.players.append(player)` beside `player.team = team` would (D1396). When two classes declare the name, the
  call is followed only into the function of the receiver's class, known when the receiver is `this`, a parameter
  of a class, an object the function makes, or an attribute of a class reached from one of these; any other
  receiver is not followed (D2525). A function's own stores
  include those of the program functions it calls, followed to a fixed point: one round over the program, then
  rounds over only the callers of a function whose summary grew, until none grows, so a link made any number of
  calls down counts (D1663, D1818, mortaro/spite#26, #495). A partial reading is never used: a link found only in a later
  round can decide that an attribute pointing both ways keeps its counts. An object a function makes is named by that function and its place
  in it (`#Team:sign:1`), the same on every reading, so a summary read again is equal. A summary keeps each store
  once, however many parts its keys have (`box.inner.deeper.deepest.first.beta`, #618). The functions are grouped
  into cycles of calls (`model/call_cycles.spite`: two functions share one when each calls the other, directly or
  through others), and a call into the reading function's own cycle is a recursive call. A store a recursive call
  would place with a key of more parts than the callee's summary gives it (`walk(node.next)` placing `@0.a` as
  `@0.next.a`) is folded: the summary keeps only the first part of its holder and of its value (`@0`, `a`, `@1`),
  marked folded, and a folded store is placed through every call like any other and folded again, so following
  recursive calls stops when they add no store the summary does not already hold (D2581, D2592, D2608). **Why it
  ends**: a summary only grows from one round to the next, since a reading places every store of each callee's
  summary and whether one is folded depends on that store and that call alone; so a round in which no summary grows
  is the last, and it comes once each summary is drawn from a finite set. It is, taking the cycles callees first: a
  cycle's summaries hold its functions' own stores (as many as the code writes) and the stores placed through calls
  into lower cycles (finitely many, those summaries being finite by the same argument), and a call inside the cycle
  never gives a key more parts, so every key in the cycle has at most as many parts as the longest that entered it,
  over finitely many names (the program's attribute names, `this`, the parameters' places and the objects the
  functions make); a folded store has one part each side. **Why folding hides no other-way link** (the induction
  step, #634): each store the summaries would hold with no folding and do not is a deeper copy, one recursive call
  further down, of a store a level above it, and the folded store has its attribute and the first parts of its keys
  in every reading it is placed in, since a call replaces only a key's first part and keeps the rest; the first
  parts are all a deeper copy shares with its level, and all a link needs from it. A link counts by its two
  attribute names; the made rule asks only whether one store's holder is an object some function makes (its key
  starts with `#`) and its value is not; and a pair made side by side needs both keys to be a single made object,
  which a deeper copy, with two parts or more on one side, never is. So each reading notes the attribute of each
  folded store placed in it whose holder is made and value is not (it may be the made store of a link `a|b`) and of
  each whose value is made and holder is not (it may be the other store of a link `b|a`). A link that folding hides
  only adds a back reference the program then misses (it keeps counting), unless it is the link the other way of one
  the made rule picks: an attribute `A` (`partner: Person?`, `beta: Beta?` beside `alpha: Alpha?`, or `leaf: Leaf?`
  beside `tree: Tree`, D2746) keeps its counts when its owning attribute `O` was noted the first way or `A` the second
  way, since a folded store may then be the link `O|A` that keeps both counted. A recursion whose deeper copies only
  repeat the level's own pair (`pair_down(link.next, second)` placing `link.first.beta = second` beside
  `second.alpha = link.first` one link further each call) notes `beta` and `alpha` the way the level does, so its
  pair is picked as the level's would be and freed (`tests/memory/back_reference_recursive_call_deeper`); one whose deeper
  copy closes the other way keeps both counted (`tests/memory/back_reference_other_way_one_call_deeper`,
  `tests/memory/back_reference_other_way_one_call_deeper_into_the_made`). Before #634 any name a deeper store wrote kept
  its pair counted (#602; before that, a store past a four-part budget hid such a link, the attribute was picked as
  the back reference and its object freed while still held, `tests/types/back_reference_other_way_six_parts_deep`).
  A call whose summary names an object the reading function itself makes (through recursion) adds
  nothing of that object, since it is another call's object under the same name. A link found in one
  function decides the attribute for the whole program. Every class an object back attribute holds gets a back word
  (the count of back references that keep its memory); the classes a union or `type` back attribute may hold put it
  at one offset, the first slot free in all of them, so the store, the read's freed check and the release use one
  slot whichever class the value holds, with no check of its class at run time (D2526). A pair made side by side
  stays in its function (`model/made_pair_walk.spite`) when the stores read for it (its own and its callees') put
  neither object anywhere but in the other's link, and each mention of either is a name a `var` gives one of them, a
  receiver of an attribute read, a link store, a narrowing alone, or the receiver of a call of one of the two
  classes' functions whose answer is discarded or holds no object; the functions called that way, and the classes'
  constructors, are read the same way with `this` and the two link attributes as the pair. Anything else (an
  argument, a return, a list, an assignment of the local, a function value) lets the pair leave. A pair reached
  through an attribute path (a closing pair whose holder key has two parts or more and starts at an object the
  reading makes, and whose value is a single object it makes, held by one name declared once, in the outer block) is
  read by `model/made_group_walk.spite` from that function (the root): its group is every object made there and every
  value read from one of the group through an attribute whose type may reach the back attribute's class (a class
  whose attributes or bound types reach it, a union, `type`, function or unknown class counting as reaching; a
  singleton never in it). The walk follows the group into every function called with one of it (its parameters bound
  to what they are given), every method called on one of it (the receiver's class known), and the constructors,
  attribute defaults and `dispose_foreign_resources()` of every class it makes that may reach the back class. It refuses: a group value
  returned, put in a list, an index, a text or an operator, stored anywhere but in a group object's attribute, or
  handed to a function value or a function it cannot read (a compiler-written function, a template, a walk copy); a
  group name assigned a value from outside the group, the outer `var` assigned at all, a value from outside stored
  in a group object's attribute that may reach the back class, and a store of the back attribute other than
  `group.a = held` (or `null`) in a function read by an explicit call. A function the root reaches through calls
  holds a store of the back attribute that counts as linked only when every mention of its name in the program is
  a call the accepted walks read, from a root or a function itself kept this way (the largest such set), and the
  name is none the compiler may call without it being written (`dispose_foreign_resources`, `equals`, `get_` and `set_`
  names, `_` names, and the others it calls by name). Every other store of the back attribute keeps it counted.
- **Missing**: a call of a function two classes name on a receiver whose class is not known (a local that is not
  made there), a link a recursive call may place the other way one attribute deeper, a pair whose two objects are
  both reached through attributes, or whose held object is not in the outer block, two objects made side by side and linked directly
  where one of them leaves the function (`return answer`), one attribute pointing both ways that
  [the pair below](#a-pair-linked-through-one-attribute-is-cleared-when-it-goes) does not cover (`first.join(second)`,
  as `tests/memory/memory_leak_summary`), a union or `type` back attribute one of whose classes does not link
  back, and a back attribute that cannot be null that [the proof below](#children-that-never-outlive-their-owner-point-back-without-a-count)
  does not cover: each keeps its counts and leaks, which `--debug-memory` names at exit. Nothing in the first three
  proves which side outlives the other; a class that does not link back could be freed while the program still means
  to hold it; and one that cannot be null has no `null` to answer once its object is freed.
- **Falls back**: counted; the cycle leaks until the program clears the `T?` field that closes it.
- **Lives in**: `model/back_references.spite`, `model/made_pair_walk.spite` and `model/made_group_walk.spite`, asked by `ProgramModel.holds_no_count`, which reads the program's links only for an attribute that can be null and
  holds an object, a union or a `type` (the only ones the rule above picks): any other is answered from
  [the proof below](#children-that-never-outlive-their-owner-point-back-without-a-count) alone, so a `--validate-unreached` whose
  deep copies ask only about lists and numbers never reads them; the shared back word in
  `high_intermediary_representation/layout/layout.spite` (`place_the_shared_back_words`).
- **Checked by**: tests/programs/parent_back_reference, tests/functions/back_reference_two_functions, tests/functions/back_reference_calls,
  tests/programs/back_reference_two_levels, tests/functions/a_back_reference_found_many_calls_down (73 calls down),
  tests/types/back_reference_other_way_six_parts_deep, tests/memory/back_reference_six_parts_deep,
  tests/memory/back_reference_named_by_two_classes, tests/memory/back_reference_union_items, tests/memory/back_reference_type_items,
  tests/memory/back_reference_union_attribute, tests/memory/back_reference_type_attribute,
  tests/memory/back_reference_made_side_by_side, tests/constructors/back_reference_made_side_by_side_leaving,
  tests/memory/back_reference_recursive_call_deeper, tests/memory/back_reference_recursive_call_deeper_made_together,
  tests/memory/back_reference_other_way_one_call_deeper, tests/memory/back_reference_other_way_one_call_deeper_into_the_made,
  tests/memory/back_reference_made_together_other_way, tests/memory/back_reference_made_together_leaving,
  tests/memory/back_reference_made_together_linked_elsewhere, tests/memory/back_reference_constructor_keeps_this.

### An object with one holder is copied without the table

- **Status**: built (mortaro/spite#561).
- **Rule**: a copy finds an object by following what holds it. An object that is held once is on one way only, so it
  is met once: its copy is neither looked for in the table nor written into it. `List<Order>.deep_copy()` of orders that
  nothing else holds then writes one entry, the list itself.
- **How**: `_deep_copy_in` of a class or a list asks once whether the object has one holder (`_is_held_once$made`), keeps
  the answer in `is_met_once` and tests it at both places.
- **Always in the table**: the object the copy starts from, since the caller may hold it without counting while something it reaches holds it
  too (an empty table says this is it); a class that an attribute without a count may name, since
  that attribute is settled at the end by asking the table where its object went; a dictionary; a
  class with its own `deep_copy()`.
- **Costs the compiler**: one look over every attribute of the program for all copies together, made again only when a class or a link was added
  (`study_what_is_settled`).
- **Falls back**: a count above one, whoever holds it, asks the table as before. The answer never changes the copy, only
  whether the table is asked.
- **What a program can observe**: the time and the memory of a deep copy.
- **Lives in**: `high_intermediary_representation/building/copying.spite` (`answer_unless_held_once`,
  `is_looked_up_at_the_end`).
- **Checked by**: tests/other_languages/a_deep_copy_asks_the_table_only_for_what_two_hold,
  tests/lists/a_deep_copied_list_keeps_what_others_hold_and_name, the same one in development, and the deep copy tests above.

### A deep copy is written when every class is known

- **Status**: built (mortaro/spite#1207).
- **Rule**: whether an attribute holds a count is one answer for the whole program, and it is asked once the build has
  read every class. A deep copy asks it for each attribute of the class it copies: a back reference is stored as it is
  and settled later, any other object is copied.
- **How**: a class may be read while the program is built (a class in a folder only a `Test` names, one a template
  makes), so a deep copy asked for early would answer without that class's links. While functions are built, the copy of
  a class, `copy()` and `deep_copy()` alike, gets its name and its defaults, and an empty body. When nothing waits to be built, the builder writes the
  bodies (`write_the_copies`). A body may need functions, and they may bring classes: the study counts the classes and
  the written functions it read (`links_learned`), and when that count has changed it is made again and every body is
  written again. A program holds finitely many of both, so the rounds end.
- **The functions nobody calls** are checked after the build with the study the program has, and their copies go with
  them; a study first made there is forgotten, since it read functions the program does not have.
- **What a program can observe**: nothing. Before, one unrelated `deep_copy()` could change which attribute points back,
  and an object the program still held was freed.
- **Lives in**: `high_intermediary_representation/builder.spite`, `building/late_copy.spite`, `building/copying.spite`,
  `model/program_model.spite` (`renew_the_study`).
- **Checked by**: tests/classes/a_deep_copy_elsewhere_frees_nothing_early, and for a class a save adds
  tests/reloading/hot_reload_a_class_a_save_adds_keeps_its_parent.

### A link counts what nothing shows to hold its object

- **Status**: built (mortaro/spite#1529, D5295 to D5297).
- **Rule**: an attribute the study above picks as a back reference keeps its count after all when one store of the
  program gives it an object that nothing shows to hold the object of the attribute. `player.team = blues` alone is
  such a store: `blues` holds no `player`, so `player` may be the only one that holds `blues`. A store is answered, and
  asks for no count, when the same reading stores the other way too (`blues.players.append(player)`), or when the
  object of the attribute was taken out of a list of the one it is given (`children[index].parent = this`).
- **How**: every function is read once more after the study knows what each call stores (`judge_a_store`). A store that
  isn't answered there is judged by its two ends. Are both what the caller gave, `this` or a parameter that was never
  assigned? Then each caller is asked: the store is followed into it like every other, and judged there. Anything else
  counts: an object made here, a local, an item of a list, the answer of a call. The last two have no name the study
  knows, so they are noted where they are assigned (`judge_an_assignment`, `judge_what_is_not_placed`).
- **Who the callers are**: a function that asks its callers must have no others. When one call can't be followed, or
  the function is taken as a value, the link counts. A constructor is asked by its parameter: a call that isn't
  followed may give `null` there and nothing else. These stores are kept by the attribute they write, since every pair of classes asks about its
  link again: one list of all of them took five minutes for 200 tests that read all 6,000 classes of this repository's tests.
- **An object made here** is answered only by a list or a dictionary, not by an attribute that holds one object, since
  that attribute is itself the back reference of the pair.
- **A default** that isn't `null` counts, and so does every link of a class the program calls `copy()` on: the copy names
  the same object, which holds the first one and not the copy. Which classes those are is known once the build has
  read every call, and the study is [made again](#a-deep-copy-is-written-when-every-class-is-known) when one is new.
- **Another class with a link to the same parent** may lose its parent once this link counts, so its link
  [counts too](#a-parent-that-can-hold-itself-is-counted-by-every-link).
- **Costs**: nothing where every store is answered: the link holds no count, as before. A link that counts costs one
  count up and one down at each store, and its cycle is freed by the count that knows it.
- **Missing**: `child.deep_copy()` names the parent of the first child without a count when the copy doesn't hold it.
- **What a program can observe**: the object stays.
- **Lives in**: `model/given_links.spite`, `model/open_store.spite` and the judging in `model/back_references.spite`.
- **Checked by**: tests/memory/a_link_keeps_what_it_is_given, the same one in development,
  tests/memory/a_link_to_a_choice_keeps_its_object, tests/optimizing/links_to_a_parent_are_reported.

### A parent that can hold itself is counted by every link

- **Status**: built (mortaro/spite#1529, #1578).
- **Rule**: a link to a parent holds no count only while the parent can't hold itself. When a way of holds that count
  leads from the parent back to it, every link to that parent counts, whatever the reason those holds count for.
- **Why**: a team holds its players and its coaches, and both name the team. When `coach.team` counts, a coach is one
  more way to hold the team, so [a held child keeps its parent](#a-held-child-keeps-its-parent) refuses
  `player.team`. A player held from elsewhere then read `null` where it had its team, because of a coach it never met.
- **How**: `SelfHoldingParents` reads once which class holds which, through attributes, the bound types of a list or a
  dictionary, and the classes that the program gives to a union or a `type`. A class that fits a `type` and is never
  given to it is no way: a box with a `name` holds a list of things with a `name`, and no box is ever put in it. The
  `type` knows them as its fillers, a union by `GivenMembers`, which the builder writes where a value becomes one of the
  union. A link that holds no count is no way. `CallCycles` finds the classes that lie on a ring. A link to one of them
  counts from then on and is a way itself, so the search goes on until no link joins. A
  [deep copy](#a-deep-copy-is-written-when-every-class-is-known) asks before everything is built, so a class given after
  that has the study made again, as a new class does.
- **When it does not apply**: a tree of one class, which has [its own way](#a-held-node-keeps-the-whole-way-up); a link
  that is never `null`; and a way through a function value, which the pair still refuses.
- **Costs**: one count up and one down at each store of such a link, and the count for cycles frees the ring.
- **Lives in**: `model/self_holding_parents.spite`, asked by `BackReferences.holds_no_count`.
- **Checked by**: tests/packages/a_link_beside_a_counted_one_keeps_its_own, tests/optimizing/links_to_a_parent_are_reported,
  tests/classes/a_link_given_a_new_object_spares_its_sibling, tests/failure/a_link_given_in_a_helper_spares_its_sibling,
  tests/testing/a_counted_link_spares_both_its_siblings, tests/testing/a_link_never_tied_both_ways_spares_its_sibling,
  tests/memory/back_reference_type_items, tests/memory/back_reference_union_items.

### A link is known by its class and its attribute

- **Status**: built.
- **Rule**: a link of the study above names two places, each a class and its attribute: `Entry.parent|Entry.children`.
  A link says something only about the attributes it names, so a menu whose `Entry.add` links `parent` and `children`
  changes nothing for a `Node` that has attributes of the same names.
- **How**: every store the study gathers carries the place it writes (`BackReferenceStore.slot`). The class of its
  holder is the class being read for `this`, the declared class of a parameter, the class an object is made of, and for
  a local the class of what it was given: an attribute's, or an item's of a list. A store followed into a caller keeps
  the place its own function knew. A place whose class isn't known (a union, a `type`, the answer of a call) is written
  `*.parent` and stands for that attribute in every class, both where a link is found and where one is ruled out.
- **When it does not apply:** two attributes of one class are told apart by their names alone, as they should be; and a
  link through a `*` place still reaches every class with an attribute of that name.

**Checked by:** tests/programs/a_tree_keeps_its_parents_beside_a_menu, tests/programs/a_tree_keeps_its_parents_alone.

### The back-reference study finds a store by its ends

- **Status**: built (D4240 to confirm).
- **Rule**: the back-reference study above gives the same facts however many stores a function gathers; finding the
  stores that answer one store costs about what those answers cost, not a pass over every store the function holds.
- **How**: three questions of that study pair one store with others: the stores that link back to it (`x.a = y`
  beside `y.f = x`, `link_back`), the earlier stores that close a pair through one attribute
  (`note_the_closing_slots`), and whether a summary or a reading's folded stores already hold a store
  (`is_new_in`). Each was a pass over every store of the function for every store, so a function whose calls
  expand into many stores paid their square: the compiler's own source spent about 35 s there, which a `--validate-unreached`
  pays once anything asks whether an attribute holds no count while building (a deep copy through a table does,
  mortaro/spite#653's desugared classes), and every build pays at layout. Each question now looks its stores up by
  their ends: a function's stores by holder and value, the earlier stores by holder, attribute and value, a
  summary's and a reading's folded stores by holder, attribute and value. Every store found is checked with the
  same comparison as before, and each list keeps the order its stores were written in, so the links, closing slots
  and summaries come out the same and in the same order.
- **A summary's own answers are noted once**: whether another store of the same summary links back to one of its
  stores (`x.a = y` beside `y.f = x`) was asked again at every call of the function, with a pass over the whole
  summary each time. A summary doesn't change once it is kept, so `model/closed_stores.spite` notes the answer on
  each store then, looked up by holder and value (mortaro/spite#1357).
- **Why it is the same answer**: a store the lookup leaves out has other ends than the ones asked for, so the old
  comparison was false for it; a store it finds is compared as before; and the stores of one key are visited in the
  order the old pass met them, so every link, slot and summary entry is noted in the same order.

### The back-reference study reads callees first

- **Status**: built (mortaro/spite#1357).
- **Rule**: a function's summary is worked out once everything it calls has its own, so a function outside a cycle of
  calls is read once with the summaries of its callees, and only the functions of a cycle are read in rounds.
- **How**: the study first reads every function without its calls, which gives each one's own stores and says who
  calls whom. `CallCycles.callees_first` lists the cycles of calls from the deepest callee up, the functions of a cycle
  in program order. A function waits for a reading when the summary of one it calls holds something new, so one whose
  callees store nothing is never read again. Each cycle is read until none of its functions waits, then the next one.
- **Why it is the same answer**: a summary only grows, and it grows only from the summaries of the functions called, so
  the stores it ends with don't depend on the order of the readings. Every function whose callee grew is read after
  that, in its own cycle or a later one.
- **The order of the stores**: a summary lists its stores as the reading meets them, a call's where the call stands.
  So the store that closes a circle ([a pair linked through one
  attribute](#a-pair-linked-through-one-attribute-is-cleared-when-it-goes)) is the later one in the source, and not
  the one an earlier round happened to find first. Inside a cycle of calls it is the order of the last reading that found
  something new, and what that reading didn't meet stands behind.
- **Measured** on the compiler's own source, 59,441 functions, `--validate-unreached` on Linux: the readings after the
  first go from 80,061 in 32 rounds to 8,791, and their time from 36.6 s to 10.2 s. The 944,359 stores and every link are
  the same, and the compiler builds itself to the same bytes as the compiler before it does. Nothing of the study is
  kept between builds, so a second one with one changed file takes as long (13.5 s and 14.8 s, both with two other
  checks or a build beside them).

### The back-reference study lets go of its summaries

- **Status**: built (mortaro/spite#684).
- **Rule**: once every function was judged, the study keeps its answers and lets go of the summaries they came from.
- **How**: `learn` ends with `let_go_of_the_summaries`. What is asked later (which attributes hold no count, which
  slots a function closes, why a link counts) is read from the answers alone. Only a hot reload reads a changed
  function again (`read_again`) and places the summaries of the functions it calls, so a build that reloads keeps
  them (`ProgramModel.reads_functions_again`).
- **Why**: the study learns when the lowering starts, which is where a build holds the most, and the summaries stayed
  until the build ended. For the compiler's own source they are about 1.4 million stores with a text for each end.

### The back-reference study ends

- **Status**: built.
- **Rule**: the rounds of the back-reference study above end on every program: a key can only grow a bounded number
  of parts, and a summary only grows, so the rounds reach a fixed point.
- **How**: two things make that so. First, every call the study follows is in the cycles it folds around: a call is
  noted as an edge whenever it is followed, in any reading, not only in the first one, and the cycles are worked out
  again when a function still waits after all of them were read. Before, a call found only later (on an object made in
  another function, whose class is known only once that function's summary is placed) was followed without being
  in any cycle, so a recursion through it deepened its keys every round without end, and `--validate-unreached` of the
  compiler's own source ran out of memory in `keep_in_a_summary`. Second, a function's summary keeps what
  its earlier readings found, so it never shrinks and the count it is compared by only grows.
- **Why it ends**: a key grows only when a call places it under an argument, and an argument's key is a path
  written in the calling function. Along calls that form no cycle, a key can grow only as many times as the chain of
  calls is long, which the program bounds. Along a cycle, a key that would grow is folded to its first part. An edge
  found late can make one round deepen through it before the cycles are worked out again, and the program has
  finitely many edges. So the keys a summary can hold are a finite set, and a summary that only grows reaches it.

### A held child keeps its parent

- **Status**: built for a parent and a child of two classes; a tree of one class has
  [its own way](#a-held-node-keeps-the-whole-way-up) (#1459).
- **Rule**: a back reference `c.a: P?` keeps its `P` while something outside `P` holds `c`, when every hold `P` itself
  can have on a `C` is in a place of `P`: an attribute of class `C`, a library `List<C>` or a library
  `Dictionary<K, C>` with a scalar or `String` key. The items of such a list or dictionary may also be of a `type` or a union that
  a `C` is given to somewhere in the program ([below](#a-child-in-a-list-of-a-type-pays-only-when-it-leaves)). Nothing else `P` or `C` holds, followed through its attributes,
  its bound types, the classes of a union or a `type`, the receivers of the functions the program takes as values and
  the links other pairs may keep, may lead to a `C` or a `P`; `C` has no second attribute without a count; the two are
  not one class; and no class is both a kept child and a kept parent.
- **How**: the count of a `P` reaching zero asks `_family_settle_P` before anything of it is freed, its `dispose_foreign_resources()`
  included. One look adds up the holds the places of `P` have on each child that names it; a child with more than
  those is held from outside. Each such child is marked: its own holds move from its count into its back word, so its
  count is what holds it from outside, and it takes one count on its parent. The parent then lives on as any counted
  object does, so a read of `c.a` is one count up and one down. The count of a marked child reaching zero moves its
  own holds back and gives the count on the parent up; the last one brings the parent to the same question again.
  The holds of a marked child are always its count and its back word together, so nothing is freed early whatever
  changes: a child taken out of a place only brings the next look sooner. Storing another parent takes the mark off.
- **One child after another**: a program that holds only the child it stands on (`current = current.next()`) lets the
  last mark go at each step. Where the parent keeps its children in one list or dictionary, each stands in it once, and
  none names another parent, the look after the first starts at the place of the last child it found and searches
  outwards to both sides, stopping at the first child held from outside; only that one is marked. A child added to the
  list, a child that moves away and a list held elsewhere bring the full look back. Such a parent leads to no other, so
  it closes no ring. A walk to a neighbour costs a few steps; a jump costs up to one look.
- **Places that change**: the lists of a kept parent carry a flag in their count. A child added to such a list, or
  stored into an attribute of a kept parent, is told: a marked child of that very parent moves the new hold into its
  back word, a marked child of another parent loses its mark. Storing another list into a kept parent takes every
  mark of it off.
- **Why nothing is left over**: two parents that hold each other's children would each keep the other. A look
  therefore follows each child of another parent it finds, over the marked children of kept parents, and a parent
  that would be reached again is not kept. One look visits each kept parent once and at most 1,000 of them; past that
  the parent goes as if it had been reached, so a let-go never walks the whole program. A ring closes only when a child is marked, which happens in a look, or
  when a marked child is stored, which takes the mark off, so no ring of marks ever exists. A child stored at the end
  of a list stands past the list's length until the list has counted it, and taking its mark off may bring its parent
  to the question in between: the list carries a second flag for that time, and a look reads one item more. With three classes in a
  chain a ring could pass through a parent that is held plainly by its own parent, where no look sees it, so the
  upper of the two pairs stays without a count.
- **Costs**: one compare where a child is written into a list of its class or an attribute of its parent, one where
  the last hold of a child or a parent goes. A parent that goes walks its own children up to three times; one walk
  tells that nobody holds any.
- **Threads**: where the program counts with several threads, one lock covers the looks and the changes of a mark, no
  code of the program runs under it, and a child whose last hold goes while its own holds are moved back waits for
  that let-go in a mark of its own.
- **Items of a type or a union**: the class of an item is read from the object before anything of a child is, so a list may hold
  children beside other things, numbers in a union included, and children of two classes. What else is given to that `type` or union
  is followed like any other hold of `P`; one that may lead to a `C` or a `P` refuses the pair. All lists that hold the child must
  then be of one class, since a child added to a list reads that list's length and storage. An item written goes through
  `_family_added_shared`, which finds the child's class, and only where the list may be one of a kept parent.
- **Reload**: a reload that would stop keeping a pair is refused, since the running program may hold such a parent.
- **Falls back**: the link reads `null` once the parent is freed, as every back reference does.
- **Lives in**: `model/parent_pair_study.spite` and `model/parent_pairs.spite` (which pairs), `Layout.kept_children`,
  `low_intermediary_representation/lowering/family_writing.spite` (the functions `_family_*`) and
  `family_places.spite` (where a place is written) and `nearby_looks.spite` (the look that starts at the last place).
- **Checked by**: tests/memory/a_held_child_keeps_its_parent, tests/memory/a_held_child_keeps_its_parent_however_it_was_made,
  tests/memory/a_child_held_in_two_places_of_its_parent_keeps_it,
  tests/memory/in_a_chain_a_held_child_keeps_the_nearest_parent, tests/memory/a_kept_child_leaves_its_parent,
  tests/memory/parents_holding_each_others_children_are_freed, tests/memory/a_child_added_to_a_kept_parent_is_let_go_with_it,
  tests/memory/a_child_held_beside_its_parents_list_stays_as_it_was,
  tests/memory/a_walk_over_held_children_finds_the_next_one_nearby, tests/reloading/hot_reload_refuses_to_let_a_kept_parent_go,
  tests/optimizing/links_to_a_parent_are_reported.

### A child in a list of a type pays only when it leaves

- **Status**: built (mortaro/spite#1605, D5296, D5297).
- **Rule**: a child that its parent keeps in a list of a `type` or a union [keeps its parent](#a-held-child-keeps-its-parent) only in
  a program where a child may be held longer than its parent. Where the compiler proves that none is, the link holds no count and nothing is
  asked when an item is written or an object is let go: the machine code is that of a program without the rule.
- **How**: the proof [below](#children-that-never-outlive-their-owner-point-back-without-a-count) reads every function, with two
  differences. It follows a value of a `type` or a union like the child itself when the child is given to that `type` or union anywhere in
  the program: into it, out of it, and as the receiver of a call through it. A member read through it is an attribute or a function that was read too; the getter
  the compiler itself makes for an attribute only reads what is stored. And the link may be `null`: a constructor may leave
  it out, the parent may store it into the child it just made (`note.box = this`), and anybody may cut it. Something
  else in the same list isn't followed. A child handed to a [started call](optimizations.md#any-call-the-frame-reaches-that-waits-is-started) may
  outlive the function that started it, so it counts as leaving.
- **Falls back**: the pair is kept, which costs what is written there. So it is in a development build that swaps code, where the next
  line may keep a child, with a dictionary, with two places, and with a child that another object made.
- **Missing**: a list of the class itself keeps its pair without asking this. A tree of one class whose nodes stand in a list
  of a `type` keeps no way up: its link reads `null` when the root goes.
- **What a program can observe**: nothing.
- **Lives in**: `proofs/children_stay_with_their_owner` (`ChildFlows.follows_types`), which tells `model/parent_pairs.spite` (`let_go`).
- **Checked by**: tests/attributes/a_child_from_a_list_of_a_type_keeps_its_parent,
  tests/memory/a_child_held_as_a_type_keeps_its_parent, tests/memory/a_child_of_a_type_leaves_in_every_way,
  tests/optimizing/children_of_a_type_that_stay_cost_nothing.

### A held node keeps the whole way up

- **Status**: built (#1459, D5295 to D5297).
- **Rule**: a back reference `n.a: N?` of a class `N` to itself keeps its `N` while something outside the family holds
  `n`, and with it every node above, when `N` keeps other `N` in an attribute, a library `List<N>` or a library
  `Dictionary<K, N>` with a scalar or `String` key, and has no second attribute without a count. The members of a
  family are the nodes found from its root through those places, each naming the node that holds it as its parent.
- **How**: a program pays nothing while the root is held. When the count of a node reaches zero, `_tree_settle_N` asks
  before anything of it is freed, its `dispose_foreign_resources()` included. `_tree_look_N` lists the members with a list of its own, so a
  deep tree takes no stack, and adds up in each member's back word how many places of the family hold it. Then it goes
  through them from the last to the first: a node with more counts than that is held from outside. It is marked, which
  gives its parent one count, so the parent has more than its places as well and is marked in turn: the whole way up is
  kept, up to the root. With no mark on the root the family is going, which is written into each member, so none of
  them is looked at a second time while the family is freed.
- **Letting go**: a marked node carries the bit a suspect carries, so its let-go comes by `_cycle_let_go`. When its
  count falls to what its places hold, the mark goes, its parent gives the count up, and so on up, in a loop. A root
  that comes to zero on the way is freed at once. A node taken out of its parent's places that still names it comes to
  the same point and lets the parent go. Storing another parent takes the mark off.
- **From one node to its neighbour**: `current = current.next` and `current = current.grow()` let go of one node while its
  neighbour is held. Before a mark goes, `_tree_nearby_N` looks at the nodes directly below, and does so at each node on
  the way up, in a list from the place where it found the last one, to both sides. A step down, up or to the side
  costs a few looks at single nodes. A variable or an attribute that takes another node never needs either look:
  [the hold is followed](#a-hold-that-moves-is-followed).
- **Why nothing is left over**: a mark is a count that an object holds, so a ring can run through it: two trees that hold
  each other's nodes. The count that knows a cycle therefore walks from a marked node to its parent as along any other
  attribute. A marked node is handed to it only where a ring is possible: where a member holds something outside the
  family, where somebody else holds one of the lists, and where a neighbour was marked without a full look. `N` holds `N`,
  so that count is there for it anyway; no class joins it for the link. When that count frees a ring whose nodes are
  still held from outside through a node without a mark, the node is marked on the way, and the ring stays. Its places
  are counted there as well (`_tree_places_N`), so the mark goes with the last hold and the tree is freed at once. A node
  that stands in an attribute, in a class that has a list of nodes too, may stand in both: its mark waits for that count.
- **Costs**: a node freed by itself is asked for the nodes below it. A family that goes is walked twice before it is
  freed, once down and once up; no program code runs in between. A back word is written, nothing is allocated per node.
  A node that moves pays one test of its own mark for each store of its link, one of the old node's mark where an attribute takes
  another node, and one where a count goes down and stays; the functions are called only when the mark is set
  (`NodeMarks`). An object of another class pays the test of its class. Beside threads a store of the link still takes
  the lock.
- **Threads**: the looks, the marks and a link read on a node whose count is zero take the lock of the cycles. A node is
  only looked into while nobody else can reach it: its count is hidden first, in one step that fails when somebody holds
  it. A node held elsewhere is marked without looking below it, and handed to the count that knows a cycle.
- **Reload**: a reload that would stop keeping such a link is refused, as for two classes.
- **Falls back**: a node that a `dispose_foreign_resources()` of its family stores away while the family goes keeps what it holds, and its
  link reads `null`, as does the link of a node of which another class keeps its parent.
- **Lives in**: `model/parent_pair_study.spite` (`refusal_in_a_tree`), `Layout.kept_trees`, and in
  `low_intermediary_representation/lowering`: `one_class_families.spite` (the functions `_tree_*`),
  `nearby_nodes.spite`, `node_marks.spite`, `tree_reads.spite` (reads beside threads), `suspect_walks.spite` (the link
  in the cycle's walk).
- **Checked by**: tests/memory/a_held_node_keeps_the_whole_way_up, tests/optimizing/a_node_moved_unmarked_makes_no_call, tests/memory/a_leaf_far_below_keeps_its_root,
  tests/lists/a_held_node_lets_its_tree_go_at_once_after_a_jump, tests/memory/trees_holding_each_others_nodes_are_freed,
  tests/memory/held_nodes_keep_their_trees_beside_threads,
  tests/reloading/hot_reload_refuses_to_let_a_kept_root_go, tests/optimizing/links_to_a_parent_are_reported.

### A hold that moves is followed

- **Status**: built (#1459, D5297).
- **Rule**: where a local or an attribute that holds a node of [a tree of one class](#a-held-node-keeps-the-whole-way-up)
  takes another node (`held = other`), the marks move from the old way up to the new one, and no node is looked for.
- **How**: both nodes are known there, and the new one is counted already. `_tree_follow_N(old, new)` runs before the old
  one is let go, and only does something when the old node is marked and this is its last hold from outside. It marks the
  new node and every node above it, up to the first one marked already (`_tree_keep_N`). When the old node is on that way,
  it keeps its mark and nothing more happens. Otherwise the marks go off the old way, up to the first node something else
  holds, and the old node, now without a mark, is let go like any other.
- **When the old tree goes**: when nothing would be left on its root (the new node is in another tree, or stands alone),
  the old way keeps its marks and the ordinary letting go frees the tree.
- **Threads**: all of it runs in the lock of the cycles. The last hold on a root can still go on another thread meanwhile;
  the step that takes it to zero sees that and frees the tree.
- **What it counts**: a node's places are read from the attributes of its parent; a node in none of them is taken to be
  in one list or dictionary once. Where that may be wrong the node isn't marked, and a mark with a count that was too low
  is taken off by the count that knows a cycle, which is handed every node marked here.
- **Costs**: one test of the old node's mark; else the steps between the two nodes in the tree, not its size. A hold that
  goes back and forth between the ends of one long line walks the line each time.
- **Falls back**: a hold let go in a step of its own (`held.append(other)`, then `held.remove_at(0)`), and a store into a
  list or into an attribute of the tree itself, aren't followed: there the look at the neighbours and at the family runs.
- **Lives in**: `low_intermediary_representation/lowering/followed_holds.spite`, `Counting.follow_the_new_node`.
- **Checked by**: tests/memory/a_hold_that_moves_keeps_its_tree, tests/memory/holds_that_move_beside_threads_keep_their_trees.

### Children that never outlive their owner point back without a count

- **Status**: built (#26, Mortaro 2026-11-18, D2598; reach D2601 to D2604 to confirm).
- **Rule**: a back attribute that cannot be null (`var parent: Parent` in `Child`, set from `Child(name, this)`, the
  children kept in `Parent`'s `List<Child>`) holds no count when the compiler proves that no child outlives its
  owner: every child is made by its owner, kept only in its owner's list, and every read of one, in any function, ends
  while its owner is still held ([memory.md](../../documentation/memory.md#a-parent-that-cannot-be-null)). The
  owner is then freed when its last other holder goes: its `dispose_foreign_resources()` runs, then the list is let go and each child's
  `dispose_foreign_resources()` runs, in the list's order. Where the proof does not hold, the attribute keeps its count and the pair leaks,
  which `--debug-memory` names at exit; a child is never freed early.
- **How**: the proof `proofs/children_stay_with_their_owner` names the candidates (`list_owning`): an attribute `a: P`
  of a class `C` (neither a singleton nor generic, `C` not `P`) where `P` declares exactly one attribute `L: List<C>`
  (neither of them nullable). It then reads every function
  the build made (the list class's own functions aside) on the high representation, where every value has its type,
  and follows each value that is a `C` or the list:
  - a `C` comes only from a making in a function of `P` that hands `this` where the constructor keeps `a` (each
    constructor of `C` stores one parameter into `a`, never assigned in it), the list's `get_at`, `first`, `last`,
    `remove_first`, `remove_last` or `find`, a parameter or local, or `this` in a function of `C`. The list comes
    only from reading `L` on an anchor, or from a fresh `List<C>()` stored into `this.L` by a function of `P`;
  - an anchor holds its object for the whole function: `this` in a function of `P`, a parameter never assigned, a
    local declared once in the function's outer block and never assigned, or `a` read on `this` in a function of `C`
    or on such a parameter or local of `C` (a caller holds what it passes for the whole call, and a local is let go at
    its block's end);
  - a `C` may be kept in a local, read for its attributes, called (a function the build made, never a constructor),
    passed to a function the build made, compared, tested or narrowed; nothing else: not stored in any attribute,
    returned, bound in a function value, handed to a function value, a foreign call or a `type` call, carried into a
    union or a `type`, or shown in a crash report. The list may be read, counted, cleared, searched (`contains`,
    `index_of`), walked by `each`, `any`, `all`, `count_where`, `find` or `remove_where` with a function the build
    made that takes a `C`, and appended to only by a function of `P` on its own list with a child it made there;
    nothing else (`copy()`, `filter`, a local holding the list);
  - `a` is stored only by a constructor of `C` from its parameter, or `null` by `_attribute_defaults`;
  - in `dispose_foreign_resources()` of `P` and of `C`, `this` is only read for its attributes, never `L` or `a`, and stored into, so
    nothing a freeing runs reads a child of the object being freed or its back attribute.
  A walk over `.attributes` needs no rule of its own: it is written out as plain reads and writes of the walked
  object before the proof reads it (`_walked.children`), and an `Attribute` kept in a name is made from the value
  handed to its constructor, so each is judged like the same code written by hand. A walk over another class costs
  nothing.
  Every `C` read in a function is then held by its owner until the function returns, and the only lasting holder of a
  `C` is its owner's list, so when the owner goes its children go with it. A `copy()` or `deep_copy()` reaching either
  class reads the list or stores a `C`, so it breaks the proof. An attribute asked about before the proof ran keeps its
  count.
- **Buys**: the pair frees with no `dispose_foreign_resources()` skipped; a read of `a` costs what a back reference read costs.
- **Costs**: a back word in `P`, and the read of `a` calls `_back_counted` and stops the program if the object was
  freed (`low_intermediary_representation/lowering/values.spite`), which the proof means never happens.
- **Missing**: a child that adds itself (`parent.children.append(this)`), a list held in a local, a child returned,
  stored or carried anywhere else, a `dispose_foreign_resources()` that reads the back attribute or calls a function of its own class, a
  `Dictionary` or another collection of children, and two such attributes on one class: each keeps its counts and
  leaks.
- **Falls back**: counted; the docs teach `Parent?` meanwhile (D2598).
- **Lives in**: `proofs/children_stay_with_their_owner` (`proof.spite`, `child_flows.spite`), registered among the
  high passes right after `unsubscribed_observers` (so a list's telling nobody hears is not a way out for a child),
  and only when the program is lowered; `model/back_references.spite` (`hold_back_without_null`, read by
  `holds_no_count`).
- **Checked by**: tests/memory/back_reference_without_null_freed, tests/memory/back_reference_without_null_leaving,
  tests/templates/a_walk_over_attributes_costs_only_the_class_it_walks, tests/templates/a_child_kept_by_a_walk_holds_its_parent.

### A helper its maker keeps holds its maker without a count

- **Status**: built (mortaro/spite#1365).
- **Rule**: an object that makes a helper with itself (`var walk = Rewriting(this)`) and keeps it in an attribute
  (`walking = walk`) forms a ring of two. The helper's link back (`rule`) holds no count when every helper of that class,
  anywhere in the program, is made by an object handing over itself, and stays with that object: in a local, a
  parameter, or an attribute of the very object that made it. The maker is then freed when its last holder lets go of
  it, its `dispose_foreign_resources()` first, then the helper's, with no search for rings. The link may be a class, a class that can be
  null, or a `type`, whichever classes the makers are of.
- **Why nothing is freed early**: whoever holds a helper got it in one of three ways, and in each the maker stays longer
  than the helper is used. It made the helper, so the maker is its own `this`, which its caller holds. It was handed the
  helper, so its caller has it. Or it read the helper from the maker's attribute, and then the maker is `this`, a
  parameter that is never assigned, or a local declared once at the top of the function and never assigned: each is
  held until the function returns. For the same reason a local that holds a maker never hands its count on at its last
  use (`Counting.moved_register`): the maker could go there while a helper still works.
- **How**: the proof reads every function on the high representation, as late as it can be read, right before the
  parameters a function takes over are chosen. It counts each place a value of the helper's class is written, and each
  place where one may stand: given to a local, handed to a function the build made (none of a generic class), called,
  read for an attribute, tested, compared, narrowed, shown by a crash, given as the function an `each` of the library
  walks with, or stored by its maker into its own attribute right where it was made. The two counts must be equal, so a
  use nobody thought of keeps the link counted. A place where a helper comes from is judged too: only the maker's
  attribute, as above, and a making that hands over `this`.
- **What rules a link out**: a store of it outside a constructor of the helper, or of anything but a parameter that is
  never assigned; a store of its name through a `type`; a making that hands over something else; a `dispose_foreign_resources()` of the helper
  that reads it; a `dispose_foreign_resources()` of a maker or a helper that uses `this` for more than its attributes. A helper handed to a
  [started call](optimizations.md#any-call-the-frame-reaches-that-waits-is-started) keeps every link of its class
  counted, since that call may outlive the function that started it. So does a helper or a maker that is a singleton,
  generic, or the program's entry, and a helper that makes helpers of its own class.
- **Buys**: the ring needs no closing store, no suspect and no walk, and the constructor and the freeing of a helper
  count one time less each. Unlike [a back reference](#a-back-reference-is-picked-from-how-the-program-links-its-objects)
  the link needs no word in the maker and its read asks nothing: the lowering treats it as a lent attribute.
- **Missing**: a helper kept in a list of its maker (the proof
  [above](#children-that-never-outlive-their-owner-point-back-without-a-count) covers one shape of it), or in an
  object between the two; a helper answered by a function, a getter included; a development, prompt or `--hot-reload`
  build, where a later line may keep the helper elsewhere.
- **Falls back**: counted; the ring is [found by the search](optimizations.md#a-cycle-is-freed-by-a-count-that-knows-it).
- **Lives in**: `proofs/helpers_stay_with_their_maker` (`proof.spite`, `helper.spite`, `steady_names.spite`), read by
  `high_intermediary_representation/layout/layout.spite` (`links_to_its_maker`) and
  `low_intermediary_representation/lowering/statements.spite` (`store_a_link_to_its_maker`).
- **Checked by**: tests/memory/a_helper_its_maker_keeps_is_freed_with_it,
  tests/memory/a_helper_that_leaves_its_maker_keeps_it, tests/memory/a_maker_let_go_while_its_helper_works_stays,
  tests/unused/a_maker_that_leaves_through_its_helper_is_kept.

### An object whose end no `dispose_foreign_resources()` can show

- **Status**: built (mortaro/spite#1537).
- **Rule**: the moment an object is freed shows only through a `dispose_foreign_resources()` of the program. None can tell for a class without a
  `dispose_foreign_resources()` when nothing it may hold, however deep, has one: the classes of its attributes, of its type parameters and of the
  members of a union.
- **How**: one walk over the classes that hang below it, each looked at once. A singleton below it ends the walk there,
  since letting go of its holder never frees it. An attribute of a `type` may hold any class that has the members of
  that `type`, so each of those is walked too, but only where the whole program is known; otherwise it isn't proven. A
  function value may hold any object, so it is never proven, nor is a handle.
- **Buys**: [a name the compiler makes](high_representation.md#a-name-the-compiler-makes-lives-as-long-as-its-statement)
  needs no block of its own.
- **Falls back**: the object is freed where the general rule says, and what depends on this proof isn't done.
- **Lives in**: `high_intermediary_representation/ownership/silent_ends.spite`.
- **Checked by**: tests/memory/what_a_statement_made_goes_with_it.

### A listing of attributes reads only the class it lists

- **Status**: built (mortaro/spite#1144, #1151, D5220, D5221).
- **Rule**: a proof that knows every place an attribute is read by its name must also know who reads it without the
  name. Two forms do. A listing on an instance (`lamp.attributes.each(visit)`, `lamp.attributes[declaration]`, or a
  bare `attributes` inside the class) reads or writes attributes of the listed object's class and of no other; one on
  a class (`Lamp.attributes`, `$type.attributes`, `value.class.attributes`) gives declarations and reads no object. A
  member template (`func take_<attribute: AttributeDeclaration>()`, called `lamp.take_act()`, or the library's
  `lamps.map_act()`) reads the attribute its caller's name spells.
- **How**: `model/listed_classes.spite` finds the class of each listed object from what the program wrote: `this`,
  a parameter, an attribute, a local made by a constructor (every class of that name) or taken from a list or a
  dictionary of a known class. Any other listed value, and every listing in a generic class, may be of any class, so
  every attribute is kept from the proof. An index by a declaration alone reads nothing while the program has no
  listing or spread template (`fill_attribute(...)`) to get a declaration from. `model/attribute_templates.spite`
  spells the names each template can be called by for an attribute (`take_act`, and without `get_` or `set_`), and
  looks for them among the names the program writes.
- **Buys**: a walk over one class leaves the proofs of every other class alone: [a function value bound to its own
  owner](#a-function-value-bound-to-its-own-owner-holds-it-back), [one its owner
  stores](#a-function-value-its-owner-stores-in-itself-holds-it-back), and the attributes an observer hashes.
- **Falls back**: the attribute keeps its count.
- **Missing**: the class of a call's answer, of an attribute of another object and of a generic parameter.
- **Lives in**: `model/listed_classes.spite`, `model/attribute_templates.spite`, asked by
  `model/own_function_values.spite` (`is_read_without_its_name`).
- **Checked by**: tests/templates/a_walk_over_attributes_costs_only_the_class_it_walks,
  tests/templates/a_walk_keeps_a_function_value_and_its_owner, tests/foreign/a_function_value_read_without_its_name_holds_its_owner.

### A ForeignCallback kept by the object it calls holds that object back

- **Status**: built (#473, D2536 to confirm).
- **Rule**: a `ForeignCallback(f, ...)` made in a function of a class `C` (not a singleton, not generic) from `f` or
  `this.f`, one of `C`'s own functions, and kept only in `C`'s own attributes holds its owner without a count, so
  `C` holding the callback and the callback holding `C` is no cycle: `C` is freed when its last other holder goes,
  its `dispose_foreign_resources()` runs (and tells C to stop) while the callback is alive, and then the callback is released with `C`'s
  attributes ([foreign_libraries.md](../../documentation/foreign_libraries.md#calling-back-into-spite)). A
  callback the program may also keep anywhere else keeps its count and so its owner (D232).
- **How**: `model/kept_callbacks.spite` reads every function's written statements for such a making stored in an
  own attribute, directly or through the local it was made in, and names its site (`function key|line:column`). The
  site counts only when nothing lets the callback out: every mention of the attribute's name in the program (any
  class, so a name another class also uses keeps the count) and of the local in its function is a read of
  `.address` or `.context`, an assignment to it, a `fallback`, `crash`, `if` or `while` on it alone, or (the local)
  one of those stores. `C` then gets a back slot in the layout like the target of a back reference, and the
  function value made at the site is a `Spite.FunctionValueHoldingItsOwnerBack`: it points back at its owner
  (`_point_back`) instead of counting it, keeps the slot's offset beside the receiver, and lets the owner go back
  (`_let_go_back`) when it is freed. The trampoline reads the owner with `_back_counted`, holds it for the call and
  lets it go after. No copy can share or remake the callback: `copy()` and `deep_copy()` of a class holding a
  `ForeignCallback` are refused while compiling (below), so the owner is alive whenever C can call, with no check
  while running.
- **Buys**: the pattern foreign_libraries.md teaches frees, with no `dispose_foreign_resources()` of the program skipped.
- **Costs**: a back slot in `C`, and a count up and down around each call from C.
- **Missing**: a callback stored in another object's attribute, kept in a list, made in an attribute's default, or
  read for anything but its numbers keeps its count and leaks with its owner, which `--debug-memory` names at exit.
- **Lives in**: `model/kept_callbacks.spite`, `high_intermediary_representation/building/foreign_crossing.spite`
  (`hold_the_owner_back`), `low_intermediary_representation/lowering/calls.spite` (`point_back_at_the_owner`),
  `freeing.spite` (`let_the_owner_go_back`), `callbacks.spite` (`call_through_held_back`).
- **Checked by**: tests/memory/foreign_callback_kept_by_its_owner_is_freed,
  tests/foreign/foreign_callback_kept_elsewhere_keeps_its_owner.

### A pair linked through one attribute is cleared when it goes

- **Status**: built (#26, Mortaro 2026-11-18, D2595).
- **Rule**: two objects one function makes side by side and links both ways through one attribute (`first.partner =
  second` beside `second.partner = first`) have no owner side, so no back reference can be picked. When neither leaves
  the function, the compiler clears the slot that closed the cycle (`second.partner`, the store written later) right
  before the locals holding the pair go, so the pair is freed then; that object's `dispose_foreign_resources()` sees the attribute as
  `null` ([memory.md](../../documentation/memory.md#two-objects-linked-both-ways-through-one-attribute)).
- **How**: `model/back_references.spite` (`note_the_closing_slots`) reads the stores of each function for two that
  close each other through the same attribute, both on objects the function makes itself. The pair counts when each
  object has one name, both names are declared once and in the same block (`model/declaration_blocks.spite`), and the
  pair stays in its function as `model/made_pair_walk.spite` reads it (the same walk D2580 uses). An object of the
  pair read for its `attributes` or `functions` leaves, since a walk over them hands out every value it holds. The
  closing object's name is recorded under the written function (`keep_the_closing_slots`); lowering
  (`low_intermediary_representation/lowering/statements.spite`, `note_a_closing_slot`, `clear_the_closing_slot`)
  stores `null` into that attribute wherever the local is let go: at its block's end and at every return that leaves
  the block.
- **A copy of a function clears the same slot**: the compiler copies a function per attribute a walk hands it, per
  type of a parameter and per known argument, and a copy may itself be copied. Each keeps the declaration it was
  copied from, so `closing_slot_of` finds the slot through that declaration, whenever the copy was made: the order the
  pair is freed in never depends on what else the program asks for (#1168). The slot is given only when the copy's
  local holds the class the slot was read for. A function a hot reload replaced has another declaration and is read
  again (`read_again`).
- **Buys**: the pair is freed with no `dispose_foreign_resources()` skipped and nothing written by the program.
- **Costs**: one store and one release where the local goes, written while compiling; nothing else at run time.
- **Missing**: a pair linked through calls of another function, made in different blocks, held under two names, or
  one of whose objects leaves the function keeps its counts and leaks, which `--debug-memory` names at exit.
- **Lives in**: `model/back_references.spite`, `model/declaration_blocks.spite`, `model/made_pair_walk.spite`,
  `low_intermediary_representation/lowering/statements.spite` and `counting.spite` (`release_held`).
- **Checked by**: tests/memory/partner_pair_cleared_when_it_goes, tests/templates/a_pair_in_a_walked_function_with_a_deep_copy_before and
  tests/templates/a_pair_in_a_walked_function_with_a_deep_copy_after (each `_in_development` too),
  tests/other_languages/a_pair_in_a_copy_made_for_another_type, tests/attributes/a_pair_handed_out_through_its_attributes_keeps_its_partner,
  tests/attributes/a_pair_answered_through_its_attributes_keeps_its_partner,
  tests/lists/a_pair_put_into_a_list_through_its_attributes_keeps_its_partner,
  tests/reloading/hot_reload_keeps_a_pair_the_new_body_hands_out.

### A function value bound to its own owner holds it back

- **Status**: built (#26, Mortaro 2026-11-18, D2596, D2597 to confirm).
- **Rule**: an attribute whose default names one of its own class's functions (`var act: Spite.Function<Nothing> =
  rest`) holds a function value bound to the object itself. When that value can only be called (`act()`,
  `holder.act()`, `act.call_function()`), narrowed (`fallback`, `crash`, `if`, `while` on it alone), cleared
  (`act = null`) or handed to `subscribe`/`unsubscribe` of a standard library `List`, `Dictionary` or `Observer` the
  class holds in an attribute or gets as a parameter (`names.subscribe(act)`) anywhere in the program, it holds its owner without a count, like a ForeignCallback kept by its owner,
  so the object is freed when its last other holder goes, its `dispose_foreign_resources()` runs, and the function value is released with
  its attributes ([functions_and_operators.md](../../documentation/functions_and_operators.md#functions-are-values)).
  A call through the value holds the owner for the call: the value's entry counts the owner up, calls, and counts it
  down, so the owner outlives a call that lets go of its last other holder. `copy()` and `deep_copy()` of the owner bind
  the copy's value to the copy, never to the original.
- **How**: `model/own_function_values.spite` reads every class's attributes for such a default (the class not a
  singleton, not generic) and every mention of the attribute's name in the program (any class, so a name another
  class also uses counts too); a mention that is not a call, a narrowing or a `null` store, or [a read without the
  name](#a-listing-of-attributes-reads-only-the-class-it-lists), keeps the count. The owner gets a back slot (`layout.spite`); the default
  is made a `Spite.FunctionValueHoldingItsOwnerBack` (`building/assignments.spite`, `hold_the_owner_back`), whose address is the
  entry `<function>$held` (`low_intermediary_representation/lowering/held_owner_entries.spite`): it reads the owner
  with `_back_counted`, stops the program naming the function if the owner was freed, calls the function and lets the
  owner go. `copying.spite` (`bind_to_the_copy`) makes the copy's value from the copy. Such an attribute holds only its
  default or `null`, so the class's given `equals` (`building/equality.spite`, `held_back_equal`) compares it by
  presence: both values are the same function on the two objects being compared, which are equal while they compare.
- **Buys**: the cycle the default makes frees, with no `dispose_foreign_resources()` skipped.
- **Costs**: a back slot in the owner, and a count up and down around each call through the value.
- **Falls back**: an attribute that is given another function somewhere, or is read for anything but a call, keeps its
  count. The object marks itself a suspect while it is made, and
  [the count that knows cycles](optimizations.md#an-object-may-hold-itself-before-it-is-made) frees it.
- **Missing**: one whose function waits (a resumable function) keeps its count and leaks, which `--debug-memory` names
  at exit.
- **Lives in**: `model/own_function_values.spite`, `building/assignments.spite`,
  `building/copying.spite`, `low_intermediary_representation/lowering/held_owner_entries.spite` and `calls.spite`
  (`lower_function_value`).
- **Checked by**: tests/fn_own_function_attribute_cycle, tests/memory/own_function_default_holds_its_owner_back.

### A function subscribed to an observer holds its owner back

- **Status**: built (mortaro/spite#637, #658, #659, #661, to confirm).
- **Rule**: an observer never holds the object its subscribed function is bound to: `Observer.subscribe` keeps
  `_held_back(function)`, the same function on the same owner held without a count, however the value reached it
  (made where it is handed, held in a local, read from an attribute or a list, kept by another function or answered
  by one). A reader that holds what it observes (`Row` holding the list it subscribed to) is freed when its last other
  holder goes. A call through the link counts the owner up for the call; once the owner was freed the call does
  nothing, and the observer lets go of that reader's link (D2688, D2689): at its next `notify`, when a `subscribe` or
  an `unsubscribe` meets the link on its way through the links, or at the walk `subscribe` runs whenever the links
  have doubled since the last one. A value made where it is handed to `subscribe` (directly or through functions that
  only hand that parameter on, `List.subscribe`, a class's own `watch_degrees(reader)`), first held in a local only
  handed so, or read from an attribute whose default names the class's own function, is made held there already, so
  `subscribe` makes nothing more for it.
- **How**: `Observer._held_back` is answered by a function the compiler builds per function type beside the
  comparers (`building/function_comparers.spite`, `held_form_of`): for each function taken as a value with that
  type whose owner may be held back (an object of an ordinary class, not a singleton, not the entry, not a `String`),
  a value whose address is that function's plain entry is answered as a fresh value of the same function on the same
  owner, made `<function>$held_or_skipped` (`held_owner_entries.spite`), which returns at once when the owner was
  freed; any other value (already held, a number's, a singleton's) is answered as it is. Each such owner gets a back
  slot (`ProgramModel.owners_held_by_observers`, read by `layout.spite`). The direct forms are still marked by
  `high_optimization_passes/unsubscribed_observers/held_subscribers.spite` (`holds_its_receiver_back`,
  `holds_its_owner_for_the_call`, `skips_a_freed_owner`) so their value is held from the start.
  `Observer._is_bound_to_a_freed_object` (`intrinsics.spite`) answers whether a link's value holds its owner back and
  that owner's count is 0, so the observer clears the link and never compares it; comparing two function values reads
  each candidate's entry address without making a value (`values.spite`, `address_of_a_made_value`).
- **Buys**: a reader holding what it observes is freed, with its `dispose_foreign_resources()`, whatever way its function reached
  `subscribe`.
- **Costs**: a back slot in each owner whose function of an observed type is taken as a value, a count up and down
  around each call, one small value made by `subscribe` for a value that was not held, a look at the links met on
  `subscribe` and `unsubscribe`, and the link of a reader that is gone (one small object and the owner's memory) until
  the observer lets go of it.
- **Missing**: a resumable function keeps its count (its entry cannot be held), so such a cycle leaks and
  `--debug-memory` names it. A cycle that does not pass through the observer (the reader also keeping its own function
  value) is the next rule's.
- **Lives in**: `high_intermediary_representation/building/function_comparers.spite`, `building/calls.spite`
  (`observer_intrinsic`), `high_optimization_passes/unsubscribed_observers/held_subscribers.spite`,
  `low_intermediary_representation/lowering/held_owner_entries.spite`, `high_intermediary_representation/layout/layout.spite`.
- **Checked by**: tests/memory/an_observer_reader_holding_its_list_is_freed, tests/memory/an_observer_lets_go_of_freed_readers,
  tests/memory/an_observer_reader_subscribing_its_attribute_is_freed, tests/memory/an_observer_reader_subscribing_a_local_is_freed,
  tests/memory/an_observer_reader_subscribing_from_a_list_is_freed, tests/memory/an_observer_reader_kept_by_a_function_is_freed.

### A function value its owner stores in itself holds it back

- **Status**: built (mortaro/spite#661, D2690 to confirm).
- **Rule**: a function value bound to an object and stored by a function into one of that object's own attributes
  (`act = given` in `keep(given)`, called as `keep(changed)`), or appended to a `List` the object holds in an attribute
  (`acts.append(changed)`, `acts.insert(0, changed)`), holds the object without a count, so the object is freed when
  its last other holder goes. It holds when the program never lets the value out of the object: every mention of the
  attribute's name anywhere in the program is a call through it, a narrowing, a store into it, a `null` store or a
  hand-off to `subscribe`/`unsubscribe` of a `List`, `Dictionary` or `Observer` the class holds; for the list, every
  mention is `append`, `insert`, `count`, `is_empty` or `clear`, an item called directly (`acts[0](change)`), or an
  item kept in a local (`var act = acts[0]`) that is only narrowed and handed to `subscribe`/`unsubscribe` (a call
  through such a local could outlive the object). The class is not a singleton, not
  generic, not the library's, and the compiler makes no `copy()` or `deep_copy()` of it (a copy would share the value
  bound to the original). A call through the value holds the owner for the call (`<function>$held`).
- **How**: `model/own_function_values.spite` (`stores_its_own_held_back`, `only_called` counting stores,
  `only_listed`) picks the attributes. Each store into such an attribute (`building/assignments.spite`) and each
  `append` or `insert` into such a list (`building/calls.spite`, `hold_what_it_lists`) passes the value through a
  function built per function type and class beside the comparers (`own_held_form_of`): a plain value of one of the
  class's functions bound to the very object stored into is answered as a fresh value of it held back; any other value
  as it is, so a function bound to another object keeps its count. The function is rebuilt with no candidates when the
  compiler made a copy of the class, so nothing is held then.
- **Buys**: the cycle such a store makes frees, with no `dispose_foreign_resources()` skipped.
- **Costs**: a back slot in the owner, one look and one small value per store of the owner's own function, and a
  count up and down around each call through it.
- **Missing**: the value stored any other way (in another object's attribute, a `Dictionary`, a list item set by
  index), read for anything else, or held by a class the compiler copies, keeps its count, so such a cycle leaks and
  `--debug-memory` names it.
- **Lives in**: `model/own_function_values.spite`, `high_intermediary_representation/building/function_comparers.spite`,
  `building/assignments.spite`, `building/calls.spite`.
- **Checked by**: tests/memory/an_observer_reader_subscribing_from_a_list_is_freed,
  tests/memory/an_observer_reader_kept_by_a_function_is_freed.

### An if on a late answer builds only the branch it keeps

`function_waits`, `function_writes_parameter` and `is_stateful` asked of a class the compiler knows are late answers:
they depend on every built body (D673). An `if` whose condition asks one builds only the branch the answer keeps, as
`has_function` and `argument_count` already do (D4800, D4875, mortaro/spite#165 and #166), so a branch that can never run
for a class need not compile for it. `$kind.is_stateful` is folded where it is read, to the same answer the class
object's fill gives.

- A function whose `if` asks a late answer waits until the rest of the program is built (`Building.LateAnswers`).
  Each monomorphised copy waits on its own: only copies that ask wait.
- When the building is quiet, the waiting functions are built once on a checkpoint, with every mistake held, only to
  find what they ask about (`find_the_late_questions`); everything is put back and the asked functions are built.
  A mistake held there (a branch that calls what the class lacks) never judges the recorded sites: that would prove
  what is present from half a program, and every function built later would be without its proofs
  (mortaro/spite#1216, tests/loops/what_a_late_branch_builds_is_proven_too).
- At the next quiet point the answers come from the bodies built so far (`decide_the_late_answers`, the same study the
  compile-time facts proof makes), and the waiting functions are built with each such `if` decided. A function that
  asks about another waiting function waits for it.
- The compile-time facts proof answers every question again once every function is built. An answer that differs
  from the one that chose a branch is refused: the branches it decides change the answer.

### A function taken only as a replaced default is never compared

- **Status**: built (mortaro/spite#717, D3600 to confirm).
- **Rule**: a function taken as a value only as the default of attributes of its own class (`var _called:
  Spite.Function<Nothing> = _not_made`), bound to the object being made, never exists while the program runs when every
  object of the class that runs its defaults is made by a constructor that writes the attribute first. The defaults
  must hold the value only in that attribute: nothing else in them reads the attribute, names `this` other than to
  read or write an attribute or to bind a function stored straight into one, or calls a function value. Each making of
  the class must skip the defaults or run a constructor whose statements, up to its write of the attribute, read
  nothing of `this` and do not return. A class the compiler makes elsewhere (a singleton, the entry, a class object's
  kind, `Buffer`, `String`) never counts. Such a function is no candidate of the function-value comparers, hashes and
  holders (`same_function_and_owner_*`, `hash_of_function_and_owner_*`, `held_form_*`, `own_held_form_*`), so its
  owner's `equals` is not built for them.
- **Buys**: the comparers name only functions that can reach them. `Spite.Function`'s `_not_made` made
  `Spite.Function.equals` and through it `Spite.FunctionDeclaration.equals`, which read every reflection field, so
  [unread fields](optimizations.md#a-reflection-field-nothing-reads-has-no-slot) kept them all.
- **Falls back**: any other taking of the function, any other making of the class (a copy, an object made without a
  constructor, a constructor that reads `this` or returns before the write), and a development build keep it a candidate.
- **Lives in**: `high_intermediary_representation/building/placeholder_defaults.spite` (embedded in the builder):
  `Context.note_a_taken_function` records where each function is taken, the builder judges the defaults at each quiet
  point before it recompares the comparers (`fill_the_reflection`), and `function_comparers.candidates_of` asks
  `never_exists`. Between quiet points a default not judged yet is left out, and the comparers are recompared once it
  is.
- **Checked by**: tests/optimizing/a_placeholder_default_is_never_compared. Its two `compares` lines are a release build's, the form
  the runner builds: a development build of it keeps both functions.

### A function value is compared only with the functions that flow to the comparison

- **Status**: built (mortaro/spite#723, D3730 to confirm).
- **Rule**: a function-value comparer, hash or holder (`same_function_and_owner_*`, `hash_of_function_and_owner_*`,
  `held_form_*`, `own_held_form_*`) gets a branch only for the functions that can reach its first parameter, by
  [the flow over the whole built program](#a-call-through-a-function-value-reaches-what-flows-into-it): where each
  function is taken, the locals, parameters, attributes, answers and list items it is written to, until it is handed
  to the comparer. Inside a comparer, the function it names in a branch is the value it was handed (the branch runs
  only when the addresses match), so a comparer's own branches never feed it. A `Lobby.typed` handed only to a
  `Field` that calls it is no candidate of the `Function<String, Nothing>` comparer an `Observer<String>` uses, so
  `Lobby.equals` is not built for it and `Lobby` is not held back by observers.
- **Buys**: the comparers name only the functions that reach them, not every function of their type taken as a value
  anywhere in the program; their owners' `equals`, and what those read, are built only for the functions compared.
- **Falls back**: where the flow cannot follow the value (a cast from a union, a foreign call's answer,
  a `Function.Fact`, a parameter of a function nobody calls in the program or one handed to C) the comparer keeps
  every function of its type, as before; so does a development build,
  and a comparer first made after the builder's last quiet point (by a high pass that builds later, or while checking
  the functions nobody calls).
- **Lives in**: `high_intermediary_representation/building/compared/flows.spite` (`Compared.Flows`), embedded in the
  builder: when the builder would stop, `follow` runs `FunctionValueReach` over every function built so far, the
  synthetic functions and the fills, and records what reaches each comparer; when that changed, the comparers are
  recompared and the builder builds on what they need, then follows again (`Builder.comparisons_flowed_further`).
  Until a comparer is first followed it has no branch, so the flow runs a few times per build, not at every quiet
  point. Each high pass that builds later follows again over the whole program and
  crashes the compile (never a silent wrong comparer) if more would reach a comparer
  (`check_the_late_flows`). A function that had callers when the flows were followed and lost them to a pass hands on
  nothing new, so it is not taken for one that somebody unseen calls.
  `function_comparers.candidates_of` asks `may_reach`; `FunctionValueReach.visit_a_taken_function` reads a function
  taken inside a comparer as the comparer's `left`.
- **Checked by**: tests/optimizing/a_function_value_is_compared_only_with_what_flows_to_it.

### A copy never shares or remakes a C registration

- **Status**: built (#512, Mortaro 2026-11-15, reach D2537 to confirm).
- **Rule**: a `copy()` or `deep_copy()` the compiler makes for a class is refused when the copy would reach a
  `ForeignCallback`: for `copy()`, an attribute of the class whose type is `ForeignCallback`, holds one as a type
  argument (`List<ForeignCallback>`) or is a union with it as a member; for `deep_copy()` also any class it reaches
  through attributes, type arguments, union members and the classes that fill a `type`, stopping at a class that
  declares its own `deep_copy()`. A copy of a `ForeignCallback` itself is refused too. The words name the class, the
  attribute and, when it is reached, the attribute it is reached through: "a copy of Window would share the C
  registration in '_on_close': ...".
- **How**: `Values.made_copy` and `made_copy_in`, the one place a class's copy is made, ask
  `validators/high_intermediary_representation/copied_registration` before making it, at the line being built: a
  written `x.copy()`, a bare `copy()`, a copy through a union or `type`, and the deep copy of a list of such objects
  all pass there. A class that declares its own `copy()` or `deep_copy()` is copied by it and not judged.
- **Buys**: the owner of a `ForeignCallback` it holds back (above) is the only object C can call, so the trampoline
  needs no run-time check, and `deep_copy()` no longer stops the compiler in `handed_over`.
- **Missing**: a copy through a `type` is judged by every class known to fill it, even one the program never copies.
- **Lives in**: `high_intermediary_representation/building/values.spite` (`judge_a_copied_registration`),
  `validators/high_intermediary_representation/copied_registration/validator.spite`.
- **Checked by**: tests/foreign/foreign_callback_owner_copied, tests/foreign/foreign_callback_owner_deep_copied,
  tests/foreign/foreign_callback_reached_by_a_deep_copy.

### A copied link counts

- **Rule**: in a program that deep-copies a class, no attribute of that class is a back reference without a count, nor one of a class the copy reaches.
- **Why**: `child.deep_copy()` copies the parent too ([memory.md](../../documentation/memory.md#do-call-copydeep_copy-for-an-independent-object)), and the copied child may be all that holds it. Without a count the copied parent would be freed at
  once. Until then the copy kept the original parent, and only where the proof held: an unrelated change decided what the program did.
- **How**: `Copying.let_its_links_count` notes the attributes in `ProgramModel.links_that_count` before the copies are written, and they are written again when writing them asked for the copy of one more class. The place of a `TreeNode` (`'place_above'`) isn't noted: a branch copied alone has no parent.
- **Costs**: such objects are found by the search for cycles.
- **Test**: tests/classes/deep_copy_back_reference_alone, a_parent_copied_with_its_child_lives.

### A deep copy copies a graph with its shape

- **Status**: built (D488, D724, D1252, D1397, D1754, D2545).
- **Rule**: every deep copy makes one new object per original object, so what the original reaches twice (two
  attributes, a list and an attribute, a union, a cycle, a back reference) is one object in the copy
  ([memory.md](../../documentation/memory.md)). A class is copied through a table made for the call unless the
  proof below shows that nothing its copy reaches can be reached twice.
- **Proof that drops the table**: for a class with no `deep_copy()` of its own, worked out per program from its
  monomorphised classes. It holds when the class cannot reach itself (no cycle, no back reference, no `type`
  attribute anywhere it reaches, a class with its own `deep_copy()` reaching only through its bound types, so a list's observer is no cycle), has no bound type that is copied (generic items can repeat), and the classes
  each of its copied attributes can reach (through object attributes, bound types and union members, a class
  with its own `deep_copy()`, `List` and `Dictionary` included, through its bound types only) are disjoint from
  those every other copied attribute can reach. Two ways to one object part at some object: at this class
  they leave through two attributes whose reachable classes share none, so no object is on both; below it the
  attribute's own `deep_copy()` keeps the shape, by the same rule. A `List` or `Dictionary` whose items are
  copied (objects, unions, `type` values) always copies them through one table, since two items can be one
  object; a copy without a table calls that table copy for such an attribute.
- **How**: a class reaches another through an object attribute, a bound type, or a union attribute (each member of
  the union); a union attribute inside a table copy is copied through its member's `_deep_copy_in`, dispatched on
  the class it holds, with the same table. A class that reaches a `type` attribute is copied through a table
  whatever fills it, since the classes that fill a `type` are known only once the whole program is built (D1397),
  and the `type` value is copied through `_deep_copy_in` with the same table.
  A `List` or `Dictionary` whose items reach such a class (or a union or a `type`) is copied through one
  table for all its items (`_deep_copy_through_a_table`, made when a `deep_copy()` of it is built), so items that
  hold each other stay one graph; one reached inside a table copy uses that table (its `_deep_copy_in`), and is
  itself one copy however many objects hold it (`tests/lists/deep_copy_list_graph`, `tests/memory/deep_copy_shared_collections`).
  A collection whose items need no table copies them one by one and makes none. The table finds a copy through
  the hashed `Dictionary<Long, Long>` of `Spite.CopyTable`.
  Inside a table copy a class with its own `deep_copy()` is copied through it once and remembered, so it too is
  one object in the copy however often it is reached.
- **Falls back**: a table, whenever the proof cannot show the ways apart: a class that reaches a `type` (even when
  no filler reaches it back), two attributes of one class or of classes that reach a common one (even when the
  program only ever stores fresh objects in them), and any list or dictionary of objects.
- **While it runs**: a part with one holder leaves the table alone
  ([below](#an-object-with-one-holder-is-copied-without-the-table)).
- **Lives in**: embedded, `high_intermediary_representation/building/copying.spite` (`uses_a_table`,
  `two_ways_can_meet`, `classes_reached_from`, `holds_a_type`, `copy_in_call`, `deep_copy_call`).
- **Checked by**: tests/classes/deep_copy_graphs, tests/lists/deep_copy_list_graph, tests/memory/deep_copy_shared_collections,
  tests/unions/deep_copy_union_cycles, tests/types/deep_copy_type_cycles, tests/memory/deep_copy_shares_a_leaf_through_two_attributes,
  tests/memory/deep_copy_shares_a_leaf_through_a_list_and_an_attribute, tests/memory/deep_copy_shares_a_leaf_through_a_union,
  tests/memory/deep_copy_shares_an_object_with_its_own_copy.

### What belongs to one object is never copied from it

- **Status**: built (D5319, D5333).
- **Rule**: some attributes say something about one object only, and `building/own_parts.spite` (`OwnParts.part_of`)
  is the one place that names them; the copies and the given `equals` both ask it. `'watches'` is the list of braces
  reading the object, `'listeners'` what a place keeps about who hears it, `'place_above'` the place a place is under,
  `'place'` the place the compiler gives an object that stands in a tree, `'tree_node'` the node its class declares
  over that place, and `'place_of_the_children'` where its `{children}` stand. A place is an object of the library's
  class that tells a move (`Spite.Tree.Place`), known by the function that tells it.
- **How**: a copy starts with no watches and no listeners. A deep copy never copies through `'place_above'`: like a
  back reference it is looked up in the table when every copy is made, and it is `null` when its object was not
  copied, where a back reference stays on the original. A `copy()` makes a new place for the copy, with no parent and
  no children, and a new node over it, and forgets where the original's `{children}` stand. Any other attribute that
  holds a tree node points at somebody else's place and is shared.
- **When a class gets its place late**: a class gets a place only once something asks for its tree, which may be after
  its copy or its `equals` was asked for. Copies are written when every class is known, and `equals` is written again
  (`compare_again`) when the class gets its place.
- **Buys**: a deep copy of a branch makes only the branch, and two objects never share one place in a tree.
- **Falls back**: an attribute the question doesn't name is copied as any other.
- **Missing**: a class of a program with the same shape, an object made for the one that holds it, is not recognised.
- **Lives in**: embedded, `high_intermediary_representation/building/own_parts.spite`, `building/copying.spite`
  (`take_its_own_place`, `take_its_own_tree_node`, `settle_a_back_reference`), `building/equality.spite`.
- **Checked by**: tests/proofs/a_copied_branch_stands_alone, tests/classes/a_copied_object_takes_its_own_place,
  tests/conditions/a_copy_of_a_watched_branch_is_not_heard, tests/conditions/a_branch_copied_on_every_thread,
  tests/classes/an_object_somebody_hears_equals_one_nobody_hears.

### A singleton made at the start is never tested again

- **Status**: built.
- **Rule**: a singleton the entry class's attribute defaults make on every path is made before the entry function
  starts, so a function that cannot run before those defaults end reads its slot without testing that it is made;
  the functions that may run before are the ones reached by calls and function addresses from what the start calls
  up to the defaults, the fault handler and every singleton's destroy at exit. The entry's constructor starts with those
  defaults like any constructor; a build that runs this proof lowers them apart, as `{entry}$defaults`, which the start
  calls before the entry function.
- **Buys**: no first-use test, and a slot load that never changes (moved out of loops, shared across calls).
- **Falls back**: the test stays in every function that may run before the defaults end, and for every singleton
  made only on some paths.
- **Lives in**: the low proof `proofs/singletons_made_at_start`, run on the low representation before the singletons
  are settled, which records `LoweredProgram.made_at_start` and `runs_before_the_entry`; the passes
  `low_optimization_passes/made_singletons` (once, and `Settled` in each cleaning) skip the tests it recorded.
- **Checked by**: tests/singletons/singleton_attribute_reads (output only).

## Borrowing and lending

These proofs let the lowering pass a value uncounted where its holder outlives the use. A `List` that stores its items inline (#205) keeps counted every item it cannot follow, and
refuses nothing (D1781).

### A list element lent to a row

- **Status**: missing.
- **Rule**: a row line calling a singleton function that only reads `list[i]` gets one count per row and takes the
  lock once.
- **Falls back**: a counted call and a lock per call.
- **Checked by**: tests/lists/lent_list_elements, tests/lists/lent_list_elements_parallel (output only).

### An argument its caller holds is passed uncounted

- **Status**: built (as a convention: a function counts only the parameters it assigns again).
- **Rule**: a caller holds what it passes for the whole call, so an argument read from a place the call cannot
  assign is not counted.
- **Falls back**: an argument read from a place the call may assign is counted before the call and let go after.
- **Lives in**: the lowering, `function_lowering.spite` (`note_the_borrowed_parameters`), `calls.spite` (`is_steady`).
- **Checked by**: tests/functions/held_arguments, tests/functions/held_value_functions.

### An attribute a call cannot assign is passed uncounted

- **Status**: built.
- **Rule**: an attribute path from `this` or a held name whose callee may assign none of its attributes is passed
  uncounted; see `optimizations.md`.
- **Falls back**: counted before the call and let go after.
- **Lives in**: the lowering, `calls.spite` (`keeps_the_attribute`), `high_intermediary_representation/assignments.spite`
  (`may_assign`).
- **Checked by**: tests/paths/held_paths.

### A singleton no band writes takes no lock

- **Status**: built (mortaro/spite#1296).
- **Rule**: a loop that runs in bands is joined before the function that started it goes on. So when nothing any band
  reaches writes what a singleton holds, the singleton only changes while no band runs, and its functions and its
  attributes are read and written with no lock and no atomics, as in a program without threads. The objects it holds
  are still counted atomically where several bands may count them.
- **How**: the state of the singleton is its class and every class its attributes and their type parameters name, all
  the way down. Every band is followed through all it calls and every `dispose_foreign_resources()` that may run
  (`Assignments.writes_none_of`); a write of an attribute or an item of one of those classes keeps the lock, and so
  does a call that cannot be followed. A write a band [puts off to the join](#a-call-that-only-changes-a-singleton-waits-for-the-join)
  keeps it too. A band that waits for its own halves waits for work that is followed as well. A class holding a `type`
  or a union keeps the lock, as those name no class to look for. A function a singleton holds (the observer of each of
  its lists holds one) changes nothing until it is called, and a call of a function value cannot be followed.
- **Missing**: a program with a `ForeignCallback`, whose threads are not joined, and one where
  [calls in a row](../../documentation/optimizations.md#calls-in-a-row-that-only-compute-a-number-run-at-once) run at once, keep the locks.
- **Falls back**: [the cheapest safe form](optimizations.md#thread-safety-for-singletons-the-cheapest-safe-form).
- **Lives in**: `high_intermediary_representation/waits.spite` (`unlock_what_no_band_writes`), asked by the pass
  `singleton_locks` in a release build of the whole program.
- **Checked by**: tests/optimizing/a_singleton_no_band_changes_takes_no_lock, tests/optimizing/a_singleton_a_band_changes_keeps_its_lock,
  tests/singletons/objects_of_a_singleton_without_a_lock_are_counted_by_every_band (bands that keep the objects of such a
  singleton still count them atomically).

### A singleton attribute that never changes is read in place

- **Status**: partly built.
- **Rule**: an object attribute of a singleton assigned by no function but its constructor is read from other
  classes as its address, with no count and no lock. Attribute by attribute: a number, `Boolean`, enum or object
  attribute (not a text, not nullable, not embedded, lent or a back reference) that nothing assigns after its
  singleton is made, and of a class no `type` writes through, holds the same value for the rest of the program, so
  its load through a singleton made at the start is the same everywhere and is moved out of loops and shared.
- **Also read by**: [a local that sometimes holds such an object](optimizations.md#a-local-that-sometimes-holds-such-an-object-counts-only-the-others),
  where the name is assigned again later. It takes the object attributes of every other class as well (`HighProgram.steady_attributes`), for a function that reads them from its own `this`.
- **Missing**: the read with no count where the object is answered by a function.
- **Falls back**: a counted read, loaded where it is written.
- **Lives in**: `high_intermediary_representation/singleton_forms.spite`, the low proof
  `proofs/singletons_made_at_start` (the next section), the passes `made_singletons` and `unread_objects`; the
  attributes by the proof `proofs/steady_singleton_attributes`, the last of the high passes
  (`HighProgram.steady_singleton_attributes`), which `made_singletons` reads to mark the loads. Not in the
  inspectable builds.
- **Checked by**: tests/singletons/singleton_attribute_reads, tests/singletons/steady_singleton_reads (output only),
  tests/optimizing/a_steady_object_in_a_local_that_changes_is_not_counted,
  tests/optimizing/a_steady_object_of_this_in_a_local_that_changes_is_not_counted.

### A list's templates read their elements uncounted

- **Status**: built.
- **Rule**: in a template's pass, an element is read uncounted when the rest of the pass cannot let go of an object
  or write a list of the element's class.
- **Falls back**: a counted read.
- **Lives in**: the lowering, `statements.spite` (`is_a_borrowed_local`, `gather_the_sources`).
- **Checked by**: tests/optimizing/fused_chain_allocations, tests/names/fused_chains, tests/templates/kept_templates,
  tests/templates/member_templates.

### A count taken across an `if` that only computes is not taken

- **Status**: built.
- **Rule**: a `retain` and its release are removed together when the way between them crosses an `if` whose one side
  only computes and meets the other side, with no call, store, stop or exit in it (see [the
  optimisation](optimizations.md#a-count-taken-and-let-go-with-nothing-between-is-never-taken)). An arithmetic check
  may stand in that side, as on the way itself: if it fails, the program halts with the same words, line and exit code
  as with the count kept.
- **After a crash**: removing the pair never takes away a count a holder gives, since the list still holds the item,
  and a session that goes on after a crash (hot reload, the REPL) runs a development build, which [runs no
  optimisation pass](hot_reload.md#a-development-build-runs-no-optimisation-pass), so it keeps the pair anyway.
- **Falls back**: the count is taken and let go.
- **Lives in**: `low_optimization_passes/counted_pairs/pass.spite` (`passes_quietly_to`).
- **Checked by**: tests/optimizing/a_count_where_given_a_test_that_writes_nothing_counts_no_item,
  tests/optimizing/a_check_that_fails_beside_an_uncounted_item_stops_as_before,
  tests/optimizing/a_check_that_fails_beside_a_counted_item_stops_the_same_way.

### An item written back to its own slot is the slot

- **Status**: partly built.
- **Rule**: between `var item = list[index]` and `list[index] = item`, with nothing between that may change the
  name, the index, the path or the list, the write-back is not written and the read is uncounted.
  A write-back nested in an `if`, a `while` or a block after the read is the slot too, when the index never moves in
  the rest of the block and nothing else there can change the name, the path or the list.
- **Missing**: lists other than a library `List` of numbers or objects.
- **Falls back**: a counted read and the write-back written.
- **Lives in**: the lowering, `statements.spite` (`write_back_of`, `is_a_write_back`,
  `leaves_alone_but_a_nested_write_back`).
- **Checked by**: tests/templates/slot_write_backs, tests/markup/nested_write_backs.

### A value followed through calls is the slot it was read from

- **Status**: built for stores into lists and assignments of attributes.
- **Rule**: a place (a name or an attribute) is known to hold what it was last set to: another place, a number, or the item read from `list[index]`. A
  called function is walked the same way from nothing known, and what its attributes hold at its end is known after the call, with its
  parameters replaced by the arguments. Whatever a statement may change is forgotten, by the same reading as for
  [two equal calls](#two-equal-calls-with-nothing-between-them-answer-the-same). A call made as a statement that only stores back what each slot already holds
  is dropped.
- **Falls back**: the call runs. So it does after a function that may return early, for an argument that is more than a name, an attribute or a constant, and when
  a place is reached through more than three others.
- **Lives in**: `high_optimization_passes/written_back_items` (`places.spite` holds what is known, `slots.spite` what each function leaves, `renaming.spite` puts
  the arguments in).
- **Checked by**: tests/optimizing/a_call_that_changes_nothing_is_not_made, tests/attributes/mirrored_write_backs (output only).

### An item a name holds from its list is not counted

- **Status**: built (D992).
- **Rule**: `var item = list[index]` with a proven read, when nothing after it in its block can write the slot,
  holds no count.
- **Falls back**: a counted read; a name kept across a call that may write a list of the item's class keeps its
  count, unless [the two lists never meet](#an-item-held-while-another-list-is-written).
- **Lives in**: the lowering, `statements.spite` (`is_a_borrowed_item`), `list_reads.spite` (`held_item`).
- **Checked by**: tests/programs/held_items, tests/templates/slot_write_backs.

### An item held while another list is written

- **Status**: built (mortaro/spite#182).
- **Rule**: `var card = hand[index]` holds no count when something after it in its block writes `discard`, a list of the same class, and
  [the two lists never meet](#two-lists-that-never-meet-are-told-apart). Only a write into a list of `hand`'s own group counts against it.
- **How**: it is asked only for an item that the class alone would count. Each call that writes the items of the list it is called on is
  then noted for the group of that list (`WrittenLists`), once for the whole program, and the calls after the read are followed to those
  writers. `Declare.is_held_apart` carries the answer to the lowering.
- **Buys**: no count taken and let go for an item held across a call that fills or clears another list.
- **Falls back**: a counted read. That is an item of a list in a lost group (one from another list, or given through a `type`, a union or a
  function value), one in a list that holds its objects inside its storage, one in a function that waits, and one in a program
  where another thread may write the list.
- **Lives in**: the speed proof `proofs/items_held_apart`, and the lowering, `statements.spite` (`is_held_apart`).
- **Checked by**: tests/optimizing/an_item_is_held_uncounted_while_another_list_is_written,
  tests/optimizing/items_held_over_a_wait_outlive_their_list (an item held over a wait is counted),
  tests/optimizing/items_another_thread_may_take_are_counted.

### A row made for a call borrows its items

- **Status**: built (mortaro/spite#93, mortaro/spite#178).
- **Rule**: a row written for one call (`matcher.worth({left: lefts[at], right: rights[at]}, depth)`) doesn't count the items and
  attributes it is filled with, when the function it is handed to only reads the row and nothing up to the end of that call can
  write the places they came from. Each item is held by its list for the whole call. A row kept in a name may be read after the call,
  one attribute at a time (`total = total + row.left.size`), when nothing up to the end of its block can write those places.
- **How**: the proof looks for an object literal that the function names once more after filling it, as an argument of a function that only
  reads that parameter, all the way down. `Declare.steps_to_its_reader` says how many statements further the call stands, or, when the
  statements after the call still read attributes of the row and nothing else of it, how far the end of the block is. The lowering stores such an item in the row
  without a count, and empties the slot right before the row is let go, so the row lets go of nothing there.
- **Buys**: no count per item and call. The row itself [lives in the frame](#objects-that-never-leave-their-function-live-in-the-frame).
- **Falls back**: the row counts what it holds. That is a row that is kept, answered, written to, waited with or handed on through a function
  value, an item of a list that the call may write, an item that lies inside its list's storage, and a name.
- **Lives in**: the speed proof `proofs/rows_that_lend`, which asks the `Readers` of `proofs/lists_in_the_frame`, and the lowering,
  `lent_rows.spite`.
- **Checked by**: tests/optimizing/a_row_made_for_a_call_borrows_its_items,
  tests/optimizing/a_row_read_after_its_call_counts_neither (read after the call; counted when its list is written after it),
  tests/memory/a_row_read_after_its_call_holds_what_its_list_let_go (the list is cleared, replaced, handed on or let go first),
  tests/optimizing/items_held_over_a_wait_outlive_their_list (an item held over a wait is counted),
  tests/optimizing/items_another_thread_may_take_are_counted.

### A list item read only to test it is not counted

- **Status**: partly built.
- **Rule**: a presence test of `list[index]` tests the slot in place.
- **Missing**: lists of nullable items.
- **Falls back**: a counted read and its release.
- **Lives in**: the lowering, `values.spite` (`lower_presence_test`), `list_reads.spite`.
- **Checked by**: tests/programs/tested_items.

### An item used at once is not counted

- **Status**: partly built.
- **Rule**: a proven `list[index]`, or an attribute or an item reached through one (`tracks[at].name`,
  `tracks[at].marks[other]`), used once, as a receiver or passed to a call, is read in its slot. The list is reached by
  steady places only, the index is a path of names, attributes, numbers and such items, the call can write neither an
  item of a list of that class nor an attribute on the path, and
  [what is read after it for the same call](#a-value-read-for-a-call-is-there-when-the-call-runs) can't either. Where
  nothing runs between the read of the item and the read through it (a number, a count, an item of the item), the
  index alone decides. In a list whose items may be missing, the test `tracks[at]` reads the slot without counting it,
  and `tracks[at].name` after it is read in the slot too, stopping with the words of its place if the slot is empty.
- **Missing**: an index that is computed, a call through a function value, and a function that waits.
- **Falls back**: a counted read. An item whose list was itself counted for the read (a singleton's list read under its
  lock) is counted too.
- **Lives in**: the lowering, `item_paths.spite`.
- **Checked by**: tests/lists/held_item_arguments, tests/optimizing/a_path_through_an_item_is_not_counted,
  tests/optimizing/a_path_through_an_item_that_may_be_missing_is_not_counted.

### A value read for a call is there when the call runs

- **Status**: built.
- **Rule**: the receiver and the arguments of a call are read one after the other. One read from an attribute or an item
  goes uncounted only when the ones read after it can't write that place: they are plain reads, or no call in them
  reaches a write of the attribute or of an item of a list of that class. In `name == renamed()`, where `renamed()`
  gives `name` a new text, the old text is counted until the comparison is done.
- **Falls back**: counted before the next value is read, and let go after the call.
- **Lives in**: the lowering, `item_paths.spite` (`stays_until_the_call`),
  `high_intermediary_representation/assignments.spite` (`values_leave_alone`).
- **Checked by**: tests/missing_values/a_value_compared_with_an_answer_that_replaces_it.

### A loop keeps what its calls cannot write

- **Status**: built (mortaro/spite#139).
- **Rule**: an attribute a loop reads and never writes itself holds one value through every pass when no function the loop
  calls may write it, neither itself nor through anything it calls or lets go of. What each function writes is the study
  [An attribute a call cannot assign is passed without counting](optimizations.md#an-attribute-a-call-cannot-assign-is-passed-without-counting)
  asks: its calls, the `dispose_foreign_resources()` calls it may run and its writers, followed once for every function together before the first
  low pass. A function the lowering writes itself (`_free_...`, `_make_...`) is not in the study and is read from its own
  body; one that calls through an address there may write everything. Copies per type that were joined count as all of
  them.
- **How it is followed**: each function gets a row of bits, one for each attribute, and takes over the rows of what it calls.
  What is called comes first, so a round over all functions settles nearly everything and the last one finds nothing new.
- **Buys**: `while index < limit` with `total = total + weight_of(words[index]) * factor` reads `factor` and the count and storage
  of `words` once, before the loop, and keeps them in registers.
- **Falls back**: the read stays in the loop. So does a read of an item of a list, of an attribute of an object laid out inside
  another object or a list, of a lent attribute and of the compiler's own `Spite` classes, whatever the calls write, and one
  through an object that may be missing: a getter may have tested it, and the loop would have stopped there with its
  report. In a program with threads the attribute must also be one
  [no other thread writes](#a-value-no-other-thread-writes-leaves-its-loop).
- **Lives in**: `low_intermediary_representation/studied_calls.spite` (what lowering keeps of the study), the low proof
  `proofs/what_calls_write`, `low_intermediary_representation/written_by_calls.spite` (`may_write`), and the pass
  `loop_invariants` (`stays_through_the_calls`).
- **Checked by**: tests/optimizing/a_loop_reads_once_what_its_calls_cannot_write,
  tests/foreign/a_loop_reads_again_what_a_callback_wrote_during_its_call (a callback a foreign call runs counts as called by it),
  tests/templates/a_loop_reads_again_what_a_getters_wrapper_wrote.

### A function only a stop reaches is written small

- **Status**: built (mortaro/spite#1535).
- **Rule**: a function runs at most once, right before the program ends, when every call of it stands in a block that only
  leads to a stop, or in a function of which the same is true. No function is named for it: the crash report's functions are
  found because only the fault handlers and the stops call them.
- **How it is followed**: from the entry and what the runtime calls by name, through every block from which the program can
  go on. What that reaches runs for some other reason too. The rest is `is_reached_by_stops_alone`. The `Exit`
  instruction counts as a stop, since a crash ends with one, except in the entry: the program's own end isn't rare for what
  it calls. `program.exit()` is no such instruction but a call of the library, so the work a program does right before it is
  built for speed. The functions the system runs after a fault (`LoweredProgram.keys_a_fault_reaches`) aren't followed.
- **Buys**: [no loop is written out there and no call is copied in that makes it longer](optimizations.md#what-only-a-crash-runs-is-written-small).
- **Falls back**: a function that ordinary code reaches as well is built as before, and so is one whose address is taken
  outside a stop. A wrong answer would cost time or size, never a result.
- **Lives in**: the low proof `proofs/reached_by_stops`, asked right after the crash reports are set apart, and
  `LowFunction.is_reached_by_stops_alone`.
- **Checked by**: tests/optimizing/the_code_of_a_crash_is_small and work_before_an_exit_is_no_crash.

### A value no other thread writes leaves its loop

- **Status**: built (mortaro/spite#139).
- **Rule**: only two kinds of work can change a value while a loop reads it: a function a foreign library may call back on a
  thread of its own, and [started work](#a-helper-thread-counts-beside-started-work-only), which runs beside a helper thread.
  The threads the compiler starts by itself can't: a band touches only its own items, and
  [calls that share nothing written](#calls-that-share-nothing-written), or that [write apart](#calls-in-a-row-that-write-apart), read nothing another one writes. In a program with
  neither kind a loop reads an attribute it can't change once, on whichever thread it runs, as in a program with one thread. In a
  program with either, a loop outside that work reads an attribute once when none of that work, nor any `dispose_foreign_resources()`, may write
  it. The study of [what calls write](#a-loop-keeps-what-its-calls-cannot-write) answers both questions: what that work
  reaches, and what it writes. A frame loop's started call is started work too: a line of the frame that reads what it
  writes reads it again.
- **Rests on**: work the compiler starts in parallel writing nothing another loop reads. A band writes its own copies and
  items, and the same attribute of the original is written by nobody while the bands run; overlapped work writes no
  attribute at all. [Calls in a row that write apart](#calls-in-a-row-that-write-apart) do write attributes. But only the calls of one run stand between
  their start and their join, and what one of them writes no other one reads, so a loop inside one never sees another's writes. Every loop around them, and
  everything else that runs beside the function, still counts their writes: the study takes a started call as a call of the function that starts it. A row of what a function writes can't tell a copy from its original, so this is not asked while
  compiling. Instead, every file that starts work in parallel (`handle_of("Parallel"...)`) is listed by
  tests/loops/work_started_in_parallel_writes_nothing_the_loop_rule_trusts and links here. A new one fails that test until
  someone proves it writes nothing shared and lists it. The same test checks that `note_what_runs_beside` still leaves
  `started_in_parallel` out and that `Waits` notes a parallel start apart in its two places.
- **Buys**: a program whose two long calculations run at once no longer reads its own attributes again in every pass of its
  other loops, and a program with a callback reads once what the callback does not write.
- **Falls back**: the older rule, by class: an attribute of a class no such work touches (`find_the_shared_classes`, which follows the functions C calls back and leaves
  the threads the compiler starts out, as the study does). It decides for a loop that such
  work may itself run, since the program goes on beside it, and for every loop when the work may call a function nobody knows.
  A read of memory without a name, as in the loops a waiting thread runs, stays where it is.
- **Lives in**: `low_intermediary_representation/studied_calls.spite` (`note_what_runs_beside`), `proofs/what_calls_write`
  (`places_reached_from`), `written_by_calls.spite` (`stays_beside_threads`), `loop_invariants` (`no_other_thread_writes`).
- **Checked by**: tests/optimizing/a_program_that_calculates_at_once_reads_its_attributes_once,
  tests/optimizing/a_loop_reads_once_what_no_callback_writes,
  tests/optimizing/a_loop_reads_once_what_its_calls_cannot_write,
  tests/loops/a_poll_inside_a_frame_sees_what_a_started_call_wrote,
  tests/lists/a_started_call_sees_a_flag_set_after_it_started,
  tests/loops/work_started_in_parallel_writes_nothing_the_loop_rule_trusts.

### A list held only in a slot of another list

- **Status**: partly built, for inner lists of numbers, `Boolean`s and enums.
- **Rule**: inner lists put fresh into a `List<List<T>>` and only used through it live inside the outer list's storage.
- **Buys**: [a list held only by another list lies in its slot](optimizations.md#a-list-held-only-by-another-list-lies-in-its-slot).
- **Missing**: inner lists of texts, objects or lists.
- **Falls back**: a list of references.
- **Lives in**: `high_optimization_passes/inline_items`, which asks the same of a row as of any object in a list.
- **Checked by**: tests/optimizing/a_list_held_only_by_a_list_lies_in_its_slot.

### A list only its class fills holds only what it fills

- **Status**: built (mortaro/spite#77).
- **Rule**: a list an attribute holds has only the items the program puts into it. When every mention of the attribute
  is the receiver of `append`, `prepend`, `insert`, `[index]`, `[index] = value`, `first`, `last`, `count`, `is_empty`,
  `clear`, `remove_at`, `remove_first` or `remove_last`, and the attribute is only ever given a new empty list, nothing
  else can put an item in. The list then holds the constants those calls hand it (at most 8), found by the walk of
  [the proof about constants](#a-parameter-every-call-passes-the-same-constant-is-that-constant), and an `==`
  against a value it never holds is decided.
- **A local** that is declared once and never assigned again holds one of the values its declaration may have, so
  `var step = steps[index]` is followed as well.
- **Example**: in `steps.append(step)` called with `'double'` and `'halve'` only, `if step == 'forbidden'` and its
  branch leave the program, however many items the list gets.
- **Falls back**: the test runs. That is so when the list is passed on, copied, given a name, watched (`subscribe`) or
  read by a function the proof does not name, when its items
  [are written in its declaration](optimizations.md#a-list-of-constants-nothing-changes-is-made-once), and in a program that
  [replaces a function of `List`](#a-program-that-replaces-a-function-of-a-list-keeps-its-own).
- **Lives in**: `high_optimization_passes/passed_constants/listed_items.spite`.
- **Checked by**: tests/optimizing/a_value_a_list_never_holds_is_not_tested, tests/programs/listed_values.

### A list its setup fills holds what the setup made

- **Status**: built.
- **Rule**: a list attribute read only by functions whose one statement appends their parameter to it (a copy made for
  each class it is given counts as one) and by counted loops over it, written by nothing but a default that makes it
  empty, filled only from the class's setup with objects the setup makes, and walked by nothing the setup calls
  (a `register` called anywhere else leaves the loop as written, D1781),
  holds exactly those objects, in the order the setup made them, whenever a function of the object runs after its
  setup.
- **Buys**: a loop over the list that calls through the list's `type` calls each item's function directly
  ([a walk over a list its setup filled calls each item directly](optimizations.md#a-walk-over-a-list-its-setup-filled-calls-each-item-directly)).
- **Falls back**: the loop as written; nothing is refused.
- **Lives in**: the proof `proofs/setup_lists`, a speed proof run after the acceptance proofs; it records each walk it
  proves (`HighProgram.setup_list_walks`) for `high_optimization_passes/setup_list_calls`.
- **Checked by**: `tests/optimizing`: `a_list_its_setup_fills_is_walked_by_direct_calls` and
  `a_list_that_may_differ_from_its_setup_keeps_its_loop`.

### A constructor fills a list with a fixed number of items

- **Status**: built.
- **Rule**: a list attribute whose default is empty holds `N` items when the constructor ends, if every path through every
  constructor of the class appends to it exactly `N` times. Both branches of an `if` must append equally often, a loop must
  not append at all, and a `return` must come after the last append. Until the last append the constructor uses `this` only
  to read or write its own attributes and does not read the list, and the defaults of the class don't hand `this` on, so
  nothing sees the list before it is full. Every object of the class is made by one of these constructors, and no
  constructor is called on an object that is already there.
- **Buys**: [a list of fixed size lies inside its object](optimizations.md#a-list-of-fixed-size-lies-inside-its-object).
- **Falls back**: the list stays an object of its own; nothing is refused.
- **Lives in**: `high_optimization_passes/inner_lists`, `filling.spite` for one constructor and `pass.spite` for the program.
- **Checked by**: tests/memory/a_list_filled_by_its_constructor_lies_inside_its_object.

### A function only reads what it is handed

- **Status**: built.
- **Rule**: a function only reads a parameter when its body uses it for nothing but attributes (read or written) and calls of the
  class's own functions, never gives it another value, and hands it on only to functions that only read it too. So nothing of the object
  is held once the function has returned. Functions that hand the object to each other in a circle are judged together: one that keeps
  it spoils all. An item's own function may hand on `this` the same way. A function that waits, one that is started to run beside its caller, one nobody reaches and one without a body don't count as readers.
- **Buys**: [an item that lies inside its list may be handed to a function](optimizations.md#an-item-handed-to-a-function-that-only-reads-it).
- **Falls back**: the list holds pointers; nothing is refused.
- **Lives in**: `high_optimization_passes/inline_items`, `handed_items.spite`. It is the high representation's answer, asked before the memory is laid out.
  `kept_parameters` answers a wider question in the low one.
- **Checked by**: tests/optimizing/items_handed_to_a_reader_sit_in_their_list.

### A class that can never lead back to itself

- **Status**: built.
- **Rule**: an object can't be part of a cycle when its class, and every class reached from there through attributes and the types a
  generic class is given, holds only numbers, `Boolean`s, enums, texts and objects of such classes, and none of them comes back to a class on
  the way. A union, a shape, a function, a back reference, a class with a `dispose_foreign_resources()` and a singleton all end the proof.
- **Buys**: [an item that lies inside its list may hold texts and objects](optimizations.md#a-lists-objects-may-hold-texts-and-other-objects),
  and so may [a part inside its holder](optimizations.md#a-part-inside-its-holder-may-hold-texts-and-other-objects).
- **Falls back**: the list holds pointers; nothing is refused.
- **Lives in**: `high_intermediary_representation/counted_parts.spite`.
- **Checked by**: tests/optimizing/items_holding_texts_or_objects_sit_in_their_list, tests/style/a_held_object_with_texts_lives_inside_its_holder.

### An inner list is read while its object is held

- **Status**: built.
- **Rule**: a list that lies inside its object is read or handed on only while something holds the object. That is so when
  the object is `this` or a local. For an object found further away (`holder.box.margins[at]`), the index and the arguments
  may only be names, numbers, attributes, operations and other list reads, because a call between finding the object and
  reading the item could let go of the object.
- **Falls back**: the list stays an object of its own; nothing is refused.
- **Lives in**: `high_optimization_passes/inner_lists`.
- **Checked by**: tests/memory/a_list_filled_by_its_constructor_lies_inside_its_object.

### A table filled once holds what its setup put in

- **Status**: partly built (by whole-function evaluation).
- **Rule**: a table filled by one setup function and never changed is read as constants. For a list of whole numbers or texts that an
  attribute holds, or a dictionary of them keyed by texts or whole numbers, a constructor without parameters or the call in its default
  is run while compiling ([a table the program fills by itself is worked out](optimizations.md#a-table-the-program-fills-by-itself-is-worked-out)),
  and the table may stand for all objects [as one written out may](#a-list-of-constants-nothing-changes). A dictionary is written out
  in the order the run put its keys in, which is the order a walk over it answers.
- **Missing**: a list or a dictionary of decimals or objects that a loop fills; a constructor that changes something else too.
- **Falls back**: the function as written.
- **Lives in**: the pass `low_optimization_passes/compile_time_evaluation` for tables of one function;
  `high_optimization_passes/constant_tables` (`worked_out_tables.spite`, `filled_tables.spite`) for those of an attribute.
- **Checked by**: tests/programs/configured_tables, tests/memory/a_table_the_program_fills_is_worked_out,
  tests/memory/a_dictionary_the_program_fills_is_worked_out.

### A program that replaces a function of a list keeps its own

- **Status**: built (mortaro/spite#788).
- **Rule**: many proofs know what a function of a collection does by its name: `append` adds one item at the end,
  `contains` answers whether an equal item is held, `get_at` reads and writes nothing. That holds for the library's own
  functions only. A loaded `spite/` folder may [reopen the class](../../documentation/classes_and_files.md#reopening-a-class)
  and replace one of them, so the symbol table, which notes every replaced function, tells the program which classes of
  the library had one replaced. When `List`, `Dictionary`, `Observer` or `Buffer` is among them, every pass that goes by
  such names leaves the program as it is: set, queue and smallest lists, worklists, filled tables and literal
  dictionaries, texts held in constants, walked lists, items kept inside their list, and bands. Reading a file inside a
  band is trusted only when no class of the library had a function replaced. A function a program adds under a name of
  its own changes nothing here: its body is read as any other.
- **Example**: a `contains` that skips the first item answers the same in a release as in development, and an `append`
  that puts the newest item first keeps its order.
- **Falls back**: the program runs as written, in order.
- **Lives in**: `symbols/replaced_library_classes.spite`, `high_program.spite`
  (`collections_are_the_librarys`).
- **Checked by**: tests/functions/release_calls_a_replaced_contains, tests/functions/release_calls_a_replaced_append.

### A list used only as a set

- **Status**: built.
- **Rule**: every list value has a place: a name or a parameter of a function, a function's answer, an attribute of a
  class, or the items of the lists and dictionaries of a place. Assigning, passing, answering, putting a list into
  another list or a dictionary and reading it back join two places into one family, and the items of joined lists
  are joined too. A family is used only as a set when code that no other code runs beside searches it (`contains`,
  `index_of`, or a [search loop](optimizations.md#a-search-loop-over-such-a-list-is-one-lookup)), when no call writes it but `append`
  and `truncate` (any other function of `List` that writes, and any the proof does not name, marks the family written; `==`, the
  `equals` a list or a dictionary is given, only reads both), when none
  of its lists reaches code the proof does not follow (a foreign call, a function value, a call through a `type` that
  some class fills with something other than a function the program builds, a conversion into a union or a shape,
  an answer one of those hands back, a name, an attribute or an item given a value that is only told apart when it is
  read (a union, a shape, a started call), or the receiver of a function taken as a value: each taints the family, and
  the items of a tainted list are tainted too), and when its items are `String`s or whole numbers. A call through a
  `type` whose every filler is a class with that member as a function the program builds is followed like a call of
  each of them: its arguments join each filler's parameters and its answer joins their answers (the compiler's own
  `Outputs.Generator`, filled by both generators, hands the reload its declared keys this way). The functions of `List` and `Dictionary` themselves are not walked: a call of one is judged by its
  name. Where a list was made does not matter: a list made elsewhere holds no index yet and is searched item by item
  until its searches index it.
  A search that may run at once with other code only asks (`Call.only_asks_the_index`, `While.only_asks_the_index`):
  `contains$set` writes the list's count of items read and builds and stores its index, which two threads searching
  one list would do at the same time, while `contains$asked` reads the index the list has, or its items. Code that
  runs beside nothing builds the index, so no thread reads one while it is built, and an `append` or a `truncate`
  writes the index with the list: what lets it write the list at once (a list of its own, a lock, a wait) covers
  both. The work of a frame loop's started calls takes turns with the frame on one thread and changes over only at a
  wait, and [bands hold the frame](#a-started-call-holds-the-frame-while-its-bands-run), so building an index never
  stands beside a search, also where such work is still left running. Code that may run at once is every function the compiler starts on the pool (a band of a banded
  loop, a call of overlapped work) and the frame work of a frame loop, what its starter does from the start to
  the join that answers it in the same block (the whole starter when that join is anywhere else), and everything
  that code reaches: every function it calls, every filler's member of a shape it calls through, every
  constructor and attribute defaults of what it makes, every function handed straight to the parameter whose value
  it calls (every function taken as a value when it calls one that is not a parameter, a parameter that was handed
  on or reassigned, or once any function value goes to a call through a shape, a function value or a foreign
  function), and every `dispose_foreign_resources`. A function that code run at once enters only by calls (a call or a constructor,
  never as a value, a `dispose_foreign_resources`, a whole starter or a filler) calls through its parameter only what those calls hand
  it, which they reach themselves, so `list.each(f)` run at once reaches `f` and not every function the program
  hands to `each` elsewhere (D2290). The passes that start work run before this proof and leave each start in the
  IR (`Conversion` of kind `into_handle`), so the proof reads them there; nothing else records them.
  A search, an `append`, a `truncate`, a take from the front, a `clear`, or a write of a dictionary's entry in a
  band of a loop over a list's positions counts and builds like code that runs alone when the band's own proof
  ([passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach)) saw its list, in
  every study of it, only as the pass's alone: a list the pass made (made in the pass, or read from an attribute of
  something the pass made into which the pass stored only lists it made), or one it reaches only through its own
  element (read from an attribute of the element, or of what the element alone reaches), and the function holding
  it runs at once only in such bands, outside a starter's region: no other band, and no other thread, reaches a
  list a pass made, and a list reached only through the pass's own element is one the run's walk proves held once
  before the bands start, so the count, the index its searches write and the place of its first item are the
  band's own (D2290, mortaro/spite#1192). A search is a read of a plain list, so a search of the element's list
  counts as the pass's alone only when the pass writes its element anyway (the walk runs then, and follows the
  searched list as a write); otherwise it stays a read, and the loop needs no walk for it
  (`Owned.Writes.settle_the_owned_searches`). That walk asks each list whether it is held once, which reads its count
  and leaves every form as it is; a walk that goes on through the list's items reads them by position, where a queue
  has empty places at its front, so a list walked that way keeps no form (`Proof.only_asks_who_holds`). The `append`
  of a loop that
  [gathers into a list by chunks](#a-list-the-function-made-is-appended-to-by-chunks) is one of them: each chunk
  appends to a list its band made, handing that list to the chunks' table only keeps it until the join, asking before
  the loop whether two lists are the same object only reads their addresses, and the appends after the join stand in
  the function around the loop, which counts them when it runs at once itself. A family a loop gathers into
  in bands is never a [priority queue](#a-list-used-only-as-a-priority-queue), whose lists keep their items in another
  order. Everything else that runs at once only asks: overlapped
  work, a frame loop, a band of `list.each_f()`, a starter until its join, a `dispose_foreign_resources`, a function value, and what a
  band reaches only through a block that ends the program, which its proof does not study.
- **Buys**: [a list used as a set keeps a hash index](optimizations.md#a-list-used-as-a-set-keeps-a-hash-index): it
  marks each `contains`, `index_of`, `append` and `truncate` of the family (`Call.is_on_a_set`) and each search loop
  over it (`While.searches_a_set`). A `truncate` drops the index (D4271).
- **Falls back**: the list as written, searched item by item; nothing is refused.
- **Lives in**: the proof `proofs/set_lists`, a step among the high passes in `HighOptimizationPasses.Proving`
  right before `indexed_lists`, which acts on its marks; a search loop's shape is
  `high_intermediary_representation/search_loop.spite`; what runs at once is `high_intermediary_representation/run_at_once.spite`
  with `reaches_only_handed_values` on, walked
  twice: once from every start, and once leaving out the bands whose proof followed every list (`HighProgram.band_fresh_classes`)
  but walking the blocks their proof skipped (`HighProgram.band_ending_blocks`). The band proof marks each search and
  `append`, and each call of the queue's and the priority queue's it studied, by the lists it saw there
  (`Call.receiver_reached_by_its_pass_alone`, `Call.receiver_reached_by_other_passes`,
  `Owned.Writes.keep_the_set_calls`) once the loop is banded.
- **Checked by**: tests/lists/a_list_out_of_a_union_is_searched_as_it_stands (a list searched through a union's name after its
  items changed), tests/lists/lists_used_as_sets (a 100,000-item set answers `contains` about as fast as a 1,000-item one,
  and a list that stops being a set keeps its answers), tests/lists/a_list_handed_through_a_type_keeps_its_index (a list handed
  through a `type` two classes fill is searched as fast as one handed straight to a class),
  tests/lists/a_shortened_list_keeps_its_index (a set that is truncated keeps its index, and answers
  the same after the truncate), tests/programs/set_searched_in_bands (a set only bands search
  keeps its plain `contains` and answers the same every run), tests/optimizing/set_indexed_alone_is_asked_in_bands (a set
  searched alone and by every band, with an index and with none yet, answers the same, and the bands' search builds
  nothing), tests/optimizing/set_filtered_in_bands_keeps_its_index (a set
  another function filters in bands keeps its index), tests/optimizing/set_private_to_a_band (a set each pass of a
  band makes keeps its index, read from the high representation), tests/optimizing/set_shared_between_bands (a set made
  before the loop and searched by every band is made ready before them:
  [a set the bands search is made ready before them](#a-set-the-bands-search-is-made-ready-before-them)),
  tests/optimizing/lists_of_its_own_object_keep_their_form_in_bands (a set, a queue and a priority queue each item of a loop
  in bands holds keep their forms, read from the high representation), tests/optimizing/a_list_written_beside_its_bands_is_searched_as_written
  (a list a frame's work appends to between the bands that search it: all of its searches run beside a frame loop, so none
  builds an index).

### The lists of a set part from the other lists of their class

- **Status**: built (mortaro/spite#434).
- **Rule**: a family of [lists used only as a set](#a-list-used-only-as-a-set) can have a class of its own when the compiler sees
  every place that holds one of its lists and every place that makes one. Then no list of another family ever stands where
  one of this family is expected, or the other way round. A family stays with its class when one of its lists
  - is an item of a list or a dictionary;
  - comes from a function of `List` or `Dictionary` that makes a new one (`copy()`, `filter`, `keys()`), or from anything but a list
    written out, `List()`, a name, an attribute, an answer or `null`;
  - is handed to a function of `List` or `Dictionary`, or is asked by one that takes another list (`==` does both);
  - is used by code that may run at once with other code, or goes through a call through a `type`;
  - is asked for its class.

  One such family keeps the whole class together: its lists need the index, and the others can't be told from them. A class
  parts only when it has lists of both kinds.
- **Buys**: [only the lists used as a set hold the index](optimizations.md#only-the-lists-used-as-a-set-hold-the-index).
- **Falls back**: every list of the class holds the index's two attributes.
- **Lives in**: `proofs/set_lists/parting.spite`, told by the walk of the set proof; what parts is in
  `high_intermediary_representation/parted_lists.spite`.
- **Checked by**: tests/lists/a_list_beside_a_set_holds_no_index (a list beside a set takes the same bytes as in a program without one),
  tests/lists/a_set_that_meets_other_lists_keeps_their_class (each of the families above answers the same, and its class isn't parted)

### A set the bands search is made ready before them

- **Status**: built (mortaro/spite#1192, mortaro/spite#411).
- **Rule**: a search in a band only [asks](#a-list-used-only-as-a-set) the index its list has. So a list that only bands search would
  never get one, since only code that runs beside nothing builds it. The function that starts the bands is such code,
  unless it runs at once itself. So right before the bands it builds the index of each list they search that
  is handed to them from before the loop: a name not declared in the loop's body, `this`, or an attribute of
  one of those, at a call in the body itself (`Owned.Writes.handed_lists`), of the family of a search the loop's study
  saw (`Call.searched_in_bands_of`). The list must stand before the loop, since the driver reads it there
  (`HandedLists.stands_before_the_loop`): it is not reached through the loop's own item, and neither it nor anything
  on the way to it is declared as one that may be null, even where the body has narrowed it. No band writes such a list
  (a band that writes what it does not own is refused), so the index holds while the bands run.
- **Buys**: the driver calls `_index_ready$set(passes)` on each such list (`BandSearch.readied`): it builds the index
  when there is none, the list holds at least 16 items and the loop at least 16 passes, so a short list or a short
  loop keeps the plain search. Such a search makes its family a set, as a search by code that runs beside nothing does.
- **Falls back**: the bands ask an index another search built, or read the items as written. A family that only
  code run at once searches, with no list made ready, is not a set.
- **Lives in**: `proofs/set_lists` (`Proof.settle_the_band_searches`), `high_intermediary_representation/band_search.spite`,
  `high_optimization_passes/indexed_lists` (`SetFunctions.readying_function_of`).
- **Checked by**: tests/optimizing/set_shared_between_bands (a set every band searches answers as in order, is asked for its
  index in the bands and made ready once in the loop's function),
  tests/loops/a_set_of_the_loops_own_item_is_searched_in_bands and
  tests/missing_values/a_set_held_by_an_object_that_may_be_null_is_searched_in_bands (neither is made ready before the bands),
  tests/optimizing/a_list_written_beside_its_bands_is_searched_as_written (the function that starts the bands runs beside a
  frame loop itself, so it makes nothing ready, and the searches answer as in order).

### A list used only as a queue

- **Status**: built (mortaro/spite#828).
- **Rule**: the walk of [a list used only as a set](#a-list-used-only-as-a-set), with its families of places, also
  notes how each family is called. A family is used only as a queue when some call takes from its front
  (`remove_first`), when every call on its lists is `append`, `count`, `is_empty`, `remove_first`, `first`,
  `get_at` or `clear` (any other function of `List`, `==` and the `equals` a list is given included, reads or
  writes its items by position from the first, so it leaves the family as written), when none of its lists is
  tainted (the same rule as for sets: a foreign call, a function value, an unfollowed call through a `type`, a
  union or a shape, the receiver of a function taken as a value), when no list or dictionary holds its lists as
  items (the functions of `List` and `Dictionary` are not walked, and one of them, `contains` or `equals` of the
  outer list, would read an inner list from its first slot), and when no code that may run at once with other code
  takes from it, clears it or appends to it (what runs at once is the set proof's; a list a band's pass made
  itself, or reaches only through its own element, does not count, as for sets: mortaro/spite#1192). Reading from code run at once is left to the rule that already holds for
  the plain list.
- **Buys**: [a list used as a queue keeps where it starts](optimizations.md#a-list-used-as-a-queue-keeps-where-it-starts):
  it marks each `count`, `is_empty`, `remove_first`, `first`, `get_at` and `clear` of the family
  (`Call.is_on_a_queue`). `append` is not marked: it writes past the last item, as written.
- **Falls back**: the list as written, each `remove_first` moving every item behind it; nothing is refused.
- **Lives in**: `proofs/set_lists` (`Places.is_a_queue`, `Proof.note_a_queue_use`), read by the high pass
  `queued_lists` right after `indexed_lists`.
- **Checked by**: tests/lists/a_list_used_as_a_queue_takes_from_its_front (a million pops go through the queue form, a queue of
  objects lets go of each, and a list read by `each` or held in another list answers as before),
  tests/optimizing/lists_of_its_own_object_keep_their_form_in_bands (a queue each item of a loop in bands holds takes from its
  front without moving the rest), tests/optimizing/a_queue_each_item_drains_in_bands_keeps_its_form (the issue's own program:
  64 items of `each_` in bands each fill and empty a queue of 32,000, which keeps its form, and the report names no list),
  tests/templates/a_queue_of_objects_is_walked_from_its_first_item (a queue whose items the bands write is walked item by item
  before they start, so it stays as written and answers the same).

### A list used only as a priority queue

- **Status**: built (mortaro/spite#900, mortaro/spite#976).
- **Rule**: the walk of [a list used only as a set](#a-list-used-only-as-a-set), with its families of places, also
  looks for a take of the smallest: declarations of `chosen = 0` and a counter from `0` or `1` (and, when the key
  is kept in a name, of items read at `0` or `chosen`, crashes on them and the kept key read from one of them),
  then `while counter < list.count` whose body only reads `list[counter]` and `list[chosen]` into names, crashes
  on them, steps the counter by one and holds one `if` that sets `chosen = counter` (and the kept key to the key of
  the item read at the counter) when the key of that item is less than the key of the item read at `chosen`, or
  than the kept key (`<` or `>` the other way round: the first of equal keys stays chosen; `<=` or `>=`: the last of
  equal keys is chosen), or, with both keys read from the items, when it is less, or equal with a whole-number
  attribute of the item less than the same attribute of the held one (`key < held or key == held and tie <
  held tie`). A key is one attribute of the item of a whole-number type (`Integer`, `Long`, `Short`,
  `Byte` and the unsigned ones) or a decimal one (`Float`, `Double`), or a call of a function of one statement
  that answers such an attribute of its item (its `this`, for a method of the item class, or its only parameter),
  or, for a decimal answer, sums, differences, products and quotients of decimal attributes of its item and decimal
  literals. Both sides of the comparison read the same key. The item class is not nullable. After the loop the
  block may read `list[chosen]` into names, crash on them and call `list.remove_at(chosen)` once; past those,
  nothing in the block reads `chosen`, the counter, the kept key or the items read before the loop again. A family
  is used only as a priority queue when some take is found on it, when every take on it compares the same key the
  same way, when every other call on its lists is `append`, `count`, `is_empty` or `clear` (a `get_at` or
  `remove_at` outside a take, and any other function of `List`, reads or writes items by position), when none of
  its lists is a copy (`copy`, `filter`, `sort_by` and the other reads that answer a list), tainted, held as an item
  or written from code run at once (the same rules as for a queue), and when the key is steady: every write of
  each attribute the key reads is one of the first writes of a constructor of its class to its own `this`, from a
  value that does not read `this`, and no write through a shape names it. A steady key cannot change while its
  item is in a list.
- **Buys**: [a list used as a priority queue is kept as a heap](optimizations.md#a-list-used-as-a-priority-queue-is-kept-as-a-heap):
  it marks the loop of each take (`While.takes_the_smallest`) and each `append`, `clear` and taking `remove_at`
  of the family with its key (`Call.smallest_by`).
- **Falls back**: the list as written, each take walking every item; nothing is refused. A key that can be `nan`
  is kept exactly: the scan never moves `chosen` to or away from a `nan` key, so the heap counts its `nan` keys and,
  while there is one, finds the item appended first and takes it when its key is `nan`.
- **Lives in**: `proofs/set_lists` (`Smallest.Take`, `Smallest.Key`, `SteadyKeys`, `Places.smallest_key_of`,
  `Proof.note_a_smallest_take`), read by the high pass `smallest_lists` right after `queued_lists`.
- **Checked by**: tests/lists/a_list_used_as_a_priority_queue_takes_its_smallest_quickly (a pathfinding open list
  takes its smallest in logarithmic time and answers each take as the plain scan does, ties included),
  tests/numbers/a_list_used_as_a_priority_queue_with_decimal_keys_takes_as_its_scan_does (the same with `Float` keys,
  `nan`, both zeros and both infinities) and tests/programs/a_priority_queue_taken_another_way_is_kept_as_a_heap (`<=`,
  a kept key, a key read through a method and through a function).

### A dictionary used only as a priority queue

- **Status**: built (mortaro/spite#976).
- **Rule**: the same walk looks for a take of the smallest entry: declarations of `nodes = dictionary.keys()`,
  `best = nodes[0]`, a counter from `0` or `1`, optionally a kept value `best_value = dictionary[best]`, and crashes
  on them, then `while counter < nodes.count` whose body reads `nodes[counter]` into a name, the dictionary at
  that name (and, with no kept value, at `best`) into names, crashes on them, steps the counter and holds one `if`
  that sets `best` to the key read at the counter (and the kept value to its value) when its value is less than the
  held one (`<`, `>`, `<=`, `>=` as for a list), or less, or equal with a smaller key
  (`value < held or value == held and key < best`, for a whole-number key). The values are whole numbers or
  decimals, not nullable. Past the loop nothing reads the counter, `nodes` or the kept value; `best` may be read,
  since the heap answers the same key. A family of dictionaries is used only as a priority queue when every take
  on it compares the same way and every other call on it is `get_at`, `set_at`, `contains`, `count`, `is_empty`,
  `remove_at` or `clear` (`keys`, `values`, `each`, `copy` and the others read the entries in order), and when
  none of them is tainted, held as an item or written from code run at once.
- **Buys**: [a dictionary used as a priority queue is kept as a heap](optimizations.md#a-dictionary-used-as-a-priority-queue-is-kept-as-a-heap):
  the loop is marked as for a list, and each `get_at`, `set_at`, `remove_at` and `clear` of the family carries its
  order.
- **Falls back**: the dictionary as written; nothing is refused.
- **Lives in**: `proofs/set_lists` (`Smallest.EntryTake`, `Proof.note_a_smallest_entry_take`).
- **Checked by**: tests/dictionaries/a_dictionary_used_as_a_priority_queue_takes_its_smallest_quickly,
  tests/strings/a_dictionary_with_text_keys_used_as_a_priority_queue_takes_as_its_scan_does.

## Threads and locks

The rules are in [concurrency.md](../../documentation/concurrency.md) and, for the counts,
[memory.md](../../documentation/memory.md).

### Calls that share nothing written

- **Status**: partly built (mortaro/spite#218).
- **Rule**: in a straight run of declarations `var name = receiver.function(arguments)`, a call is quiet work when
  its receiver is `this` or an attribute of `this`, its arguments and answer are numbers, and its function, through
  every function it calls, belongs to an ordinary class of the program or to the entry class (no singleton), takes
  and answers only numbers, writes only its own locals, reads only its parameters, its locals and the
  [named numbers](#an-attribute-nothing-writes-is-read-as-its-default) of `this` (an attribute nothing writes, whose
  default is a number), calls only functions of
  `this`, and holds no object, text or list, no other attribute, no fallback (it writes the fallback ring), no foreign call or
  function value, and no recursion. It may halt (D1747): a block that ends the program (a `crash` and its report),
  whole-number arithmetic that keeps its overflow or divisor check, and a narrowing of one number into another.
  Each quiet declaration whose work may halt is marked too (`Declare.quiet_work_may_halt`), found by proving it again
  with nothing that halts allowed. Two quiet calls in a
  row are independent when the later one's arguments read no name the earlier ones of the run declare; neither can
  see the other, since neither writes anything another reads. The proof marks each quiet declaration
  (`Declare.is_quiet_work`), and each other one that works out a number and can't halt (`Declare.is_a_quiet_number`). What else
  may [stand between two calls](optimizations.md#independent-calls-run-at-once-wherever-they-stand) the pass asks itself
  (tests/optimizing/overlapped_work_wherever_it_stands).
- **Buys**: [independent calls in a row run at once](optimizations.md#independent-calls-in-a-row-run-at-once).
- **Missing**: statements that aren't calls (a loop beside another in one body), and output kept in order. Calls that answer nothing and
  calls that write are proved apart [below](#calls-in-a-row-that-write-apart).
- **Falls back**: the calls run in order, as written.
- **Lives in**: the speed proof `proofs/independent_work`, registered among the high passes right after
  `banded_loops`; the high pass `overlapped_work` right after it only acts on its marks.
- **Checked by**: tests/programs/overlapped_work, tests/optimizing/overlapped_work_runs_at_once,
  tests/optimizing/overlapped_work_counted_to_a_name, tests/failure/overlapped_work_crashes,
  tests/programs/overlapped_work_halts.

### What a union or a type holds is walked by its class

- **Status**: built (mortaro/spite#131).
- **Rule**: an attribute, a list item or a loop's item whose type is a union or a `type` may hold an object of each class in it
  (`ProgramModel.classes_inside`). So the question whether everything that leads to a write is held once follows each of them: it tests the class and walks that class.
  One that may also hold a number has no count to ask, and the loop runs in order.
- **Why**: two pots that share one tree through `var _plant: Plant` wrote it from two bands, and the answer changed from run to run.
- **Falls back**: the work runs in order.
- **Lives in**: `banded_loops/owned/walks.spite`.
- **Checked by**: tests/optimizing/what_a_union_holds_is_asked_for_too.

### An object the function still uses is not asked about

```gdscript piece
var ledger = Ledger()
var worker = Worker(ledger)
worker.work()
other.work()
console.print(ledger.total)
```

- **Status**: built (mortaro/spite#109).
- **Rule**: `ledger` is held by `worker` and, as it's read after the calls, by this function. So the question whether it is held once always gets the answer no. The
  calls stay in order without being asked about. It follows what each `make` was handed (`calls_apart/held_here.spite`), also through
  an object made with another one.
- **Buys**: the calls are copied into the function and keep their numbers in registers, as before. Asking in vain made such a loop 8 to 20 % slower.
- **Missing**: these calls could run at once, since the function does nothing with the object meanwhile. That needs a count that knows which names of the
  function hold it. An object handed over by a call that isn't a `make` is asked about as it runs.
- **Lives in**: `calls_apart/held_here.spite`.
- **Checked by**: tests/optimizing/calls_that_may_meet_run_in_order.

### Two calls that keep one constant text stay in order

- **Status**: built (mortaro/spite#109).
- **Rule**: a constant text lies in the program once, and its count tells how many places hold it. Each time a call puts `"data"` into an attribute or a list, it
  counts the text up, and down again when the place is given something else. When two calls do that at once with the same text, both processors want the same few
  bytes. So each call is weighed a second time, by how many constant texts it keeps (`WorkWeights.count_the_texts`). When one kept text comes for less than 128
  steps in both calls, and both keep the same text, they stay in order.
- **Kept** is a text given to an attribute, or handed to a function that puts it into one or into a list (`proofs/kept_texts.spite` follows the parameter, so
  `append`, `insert` and a constructor are all seen). A text that is only compared, joined or answered costs nothing extra.
- **Why**: two searches that each list 22 words three million times took 1.5 s in order and 4.9 s at once. Storing one text costs about 80 ns when two
  threads do it, as much as 130 steps.
- **Falls back**: the calls run in order, as written.
- **Missing**: an object that both calls only read but keep again and again in an attribute costs the same and isn't asked about, nor are the bands of a loop.
- **Lives in**: `calls_apart/shared_texts.spite`.
- **Checked by**: tests/optimizing/calls_that_may_meet_run_in_order, tests/loops/small_set_searched_in_a_loop.

### Calls in a row that write apart

- **Status**: built (mortaro/spite#109, mortaro/spite#218).
- **Rule**: each call is studied alone with the rules for
  [passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach) (`Writes.proves_a_call`): which places it may write and
  which it uses, a place being an attribute of a class or the items of one kind of list. Two calls are apart
  1. **by place**, when no place that one writes is used by the other. This needs nothing about which objects they are. Here the call may write
     its own object and what it is handed; or
  2. **by owner**, when both write the same place of objects that only one of them reaches. Here a call may write only what it reaches from its root:
     the object it is called on, when that is an attribute of `this` or an object made once in this function, and, for a call on `this` itself, each
     attribute of `this` that it uses and that leads to something written. Two calls on `this` may share `this`, and no such attribute. No two calls share a root otherwise, no call on `this` writes an attribute of `this` that the other uses, and
     nothing one writes is read by the other through an object that isn't its own. Whether the roots and every step from them to what is written are held once is
     asked when the program runs (`CallsApart.HeldApart`, with the same `Walks` as the bands). If so, each written object has one holder, and a chain of
     holders leads to one root.

  In both cases, what a call is handed is worked out when the call starts. So it reads no name that an earlier call gives a value to, and no place that an earlier
  call may write. A call that uses a singleton, leaves work for after the join (a taken `fallback` and its place are written down that way), makes a foreign call or may
  let go of an object whose end runs code (`CallsApart.Endings`) is never apart.
  A call may still end the program. Then the crash that comes first is the one that is told, as with any two threads (D1747).
- **Buys**: [calls in a row that write apart run at once](optimizations.md#calls-in-a-row-that-write-apart-run-at-once).
- **Asked last**: whether it pays, since [two calls that keep one constant text stay in order](#two-calls-that-keep-one-constant-text-stay-in-order).
- **Falls back**: the calls run in order, as written.
- **Lives in**: the high pass `calls_apart`, right after `smallest_lists`, so that a list which one call alone reaches keeps its index, its queue or its heap (`work.spite` studies one call, `run_of_work.spite` compares two, `held_apart.spite`
  writes the question).
- **Checked by**: tests/optimizing/calls_that_write_apart_run_at_once, tests/optimizing/calls_that_may_meet_run_in_order,
  tests/optimizing/objects_shared_deep_down_are_written_in_order.

### Classes in a list that share nothing written

- **Status**: built (mortaro/spite#131): the pass is studied once for each class an item can have.
- **Buys**: [a loop over objects of different classes runs in bands](optimizations.md#a-loop-over-objects-of-different-classes-runs-in-bands).
- **Falls back**: a plain loop.
- **Checked by**: tests/optimizing/items_of_different_classes_run_in_bands.

### A pass whose inputs did not change is skipped in a fixed-point loop

- **Status**: built (mortaro/spite#421): the five obligations below are proved, and a production build runs each loop that meets them as a
  [worklist](optimizations.md#a-fixed-point-loop-revisits-only-the-passes-whose-inputs-changed).
- **Rule**: in `changed = true; while changed { changed = false; list.each(f) }` (`f` a function of the loop's class,
  taken on `this`), the pass `f(item)` is skipped when nothing it reads has changed since its last run, and every
  other pass runs in list order, so writes and their order stay as written: a skipped pass would read the same
  values, take the same path and write what is already there. Which passes read what is decided while compiling
  (no table filled while the loop runs, no check choosing a path; Mortaro, 2026-11-13). D2270 lets the compiler
  build, once before the loop, the reverse of the relation the passes list their callees in, and revisit a pass
  only when it is new since the loop last ran, or it or a callee it listed changed its own entries. The pass
  group is `f` and every function of its class it reaches on `this`, called or taken as a value; a call on
  another object of the class refuses the loop. Five obligations, each proved from the code on every compilation
  (no declared or trusted law; when one fails the loop runs as written):
  1. [every key a pass reads another item's entries under is one it listed](#a-key-a-pass-reads-under-is-one-it-listed);
  2. [the list the passes add new items to is drained before the loop](#a-pass-adds-new-items-only-before-a-fixed-point-loop);
  3. [what a pass writes for itself is scratch or put back](#state-every-pass-writes-before-reading-is-dead-after-a-fixed-point-loop);
  4. [a pass changes what others read only through its own entries](#a-pass-changes-what-others-read-only-through-its-own-entries);
  5. no pass may take a `fallback`: a skipped pass would have written the fallback ring, which a later crash
     prints (D1747). A loop that fails only this one still runs as a worklist, which writes one ring line
     (`spite.skipped`) after each round that skipped a pass, so the crash report says passes were left out.
- **Missing**: the two loops this was made for still run as written, and are no longer worth a worklist. Of 48,130 samples
  of a release build of the compiler, none is in `ExactSums` any more, which took 20 % of a build: it studies the program only once a loop asks it for a
  fact ([a loop is tried before the whole program is studied](optimizations.md#a-loop-is-tried-before-the-whole-program-is-studied)). `Facts` takes 4.2 %, since it reads
  callees before callers and goes round only inside a cycle of calls. `Facts.study` is refused by (1) the bound on the search, (4)
  `read_function` handing on `bodies`, and (5) its `fallback`s. `ExactSums.study` would need a proof that `Exact.joined` absorbs a fact it has joined before.
- **Falls back**: every pass runs every round.
- **Lives in**: `proofs/fixpoint_loops` (`LoopShape` finds the loop, `PassGroup` the passes, `Scratch` proves (3),
  `StateUses` with `ListedKeys` proves (1), (2), (4) and (5), `LoopStudy` gathers them), run first among the high
  passes.
- **Checked by**: tests/optimizing/fixpoint_loops_reported (one loop meeting every obligation, and one refused by each),
  tests/proofs/fixpoint_rounds, tests/fixpoint_shared_writes, tests/fixpoint_callers (output only).

### A key a pass reads under is one it listed

- **Status**: built (mortaro/spite#421).
- **Rule**: state other passes read (an attribute a pass reads through `contains` outside the test before an
  `append`, or an entry of a `Dictionary` it reads) is read only under the pass's own item (an attribute every pass
  sets to its item first, or the item itself) or under a key the pass has listed by then: an `append` to the entry
  of a `Dictionary` under its own item, after `if not entry.contains(key)` or in it, lists `key`. A key is followed as
  a symbol of the function's parameters and of what the loop does not change (`function.key()` of a parameter); a
  function that lists its parameter on every way out lists the argument for its caller, and a key listed at every
  call of a function is listed in it. A text key whose own item is told apart from another's only by the separator
  after it (`"{key}|{slot}"`) is refused too: no proof shows a key never holds the separator.
  - **What a function cannot show its callers show.** A read under a key a function names only through its
    parameters (`lists_a_return(key, slot)` reading `returned[key]`) is a requirement on the function, checked at
    every call inside the passes with the arguments put in (a call from outside the passes runs outside the loop);
    a parameter passed `null` meets any requirement about it. Inside the function its own requirements hold (a recursive call is shown
    from them), and a function that shows a need only through them keeps them for the next round, so a requirement
    is not dropped by the round it made true. A read under the
    pass's own item needs no listing wherever the item is handed. A need that a key a parameter names is listed is
    passed to the callers as it is; only a deeper one is widened to a walk. What a function leaves for its callers
    keeps facts at most two list elements deep (`node.children[*].children[*]`), so a recursive walk's summary stops
    growing; a deeper fact follows from the walk's summary when it is asked.
  - **Two walks of one tree.** A call `walk(value)` of a pass function leaves the fact that `walk` ran on `value`.
    For a walker that tests its parameter's class (a `switch`), the facts it leaves on every way out where the
    parameter is of class `C` are its summary for `C` (an arm's facts survive the join of the chain as facts that
    hold where the value is of that class). Where a value's class is known (its parameter's class, or a class test
    around it), that it was walked gives the summary for its class, so `look(value)` before `roots(value)` lists
    the key of every call `roots` meets: `look` lists `call.function.key()` for a `Call` and walks its receiver and
    each argument, and `each(look_present)` walks every element of a list. A requirement a function meets only for
    one class of its parameter is passed to its callers for that class only; one that grows through a recursion is
    widened to "this parameter was walked", which is what the walk's summary repeats.
  - A local assigned again, or whose value has no symbol, is its own symbol, and what was listed of it is
    dropped when it is assigned and at the start of a loop that assigns it.
  - The search is bounded: at most 400 facts follow from what a point lists, and at most 5,000 such closures are
    worked out for one loop. Past that nothing more follows, and the loop is refused under (1), so a proof that would
    take too long only keeps the loop as written. A proof whose summaries still change after 64 rounds is refused
    under (1) too.
- **Falls back**: the loop runs every pass. **Lives in**: `proofs/fixpoint_loops/listed_keys.spite`,
  `state_uses.spite`. **Checked by**: tests/optimizing/fixpoint_loops_reported.

### A pass adds new items only before a fixed-point loop

- **Status**: built (mortaro/spite#421).
- **Rule**: an `append` to the list the function drains before the loop
  (`while not waiting.is_empty() { key = waiting.remove_last(); if not list.contains(key) { list.append(key); f(key) } }`)
  sits under `if not list.contains(key) and ...` with the rest of the condition reading only what the loop does
  not change, and nothing else adds to or replaces the loop's list. A pass reads only its item, what the loop does
  not change and the entries of (1), so a pass run again with nothing changed meets the keys it met when the drain
  ran it, every one of them already in the list: the `append` never runs inside the loop.
- **Falls back**: the loop runs every pass. **Lives in**: `proofs/fixpoint_loops/loop_study.spite`,
  `state_uses.spite`. **Checked by**: tests/optimizing/fixpoint_loops_reported.

### A pass changes what others read only through its own entries

- **Status**: built (mortaro/spite#421).
- **Rule**: every attribute the passes write ([whether a function writes a parameter](#whether-a-function-writes-a-parameter))
  is scratch or put back (3), the loop's flag, or loop state written only as: an `append` under
  `if not same.contains(value)` (or after `fallback not same.contains(value)`), a new list stored into a
  `Dictionary` entry found missing, or anything inside a block that adds the pass's own entry (keyed by its item)
  after such a test and sets the flag; that block runs once for each entry. State other passes read is changed only
  inside such a block, so every change of what another pass reads sets the flag and names its own item. A new empty
  list stored into the pass's own entry found missing belongs to the block after it, in the same block of statements
  with no `return` between, that binds that entry and tests `if not entry.contains(value)` before appending `value`
  and setting the flag: on the way that made the entry, the entry is empty, so the test is true and the flag is set
  (`if not marks[current_key] { marks[current_key] = List<String>() }` before `note`'s append). A new object
  stored into the pass's own entry found missing by an `if` of the pass function itself, with no `return` before
  it, is made on the item's first pass, which the drain runs (2): in the loop the entry is always there, and the
  loop's first round runs every pass after the drain. The flag is
  set only there and never read by a pass, and no pass hands the loop's state to anything else, but for the report of
  a failed `crash` ([A crash's report changes no proof](#a-crashs-report-changes-no-proof)).
- **Falls back**: the loop runs every pass. **Lives in**: `proofs/fixpoint_loops/state_uses.spite`,
  `own_entries.spite`.
  **Checked by**: tests/optimizing/fixpoint_loops_reported.

### A one-entry memo answers by its key alone

- **Status**: missing (mortaro/spite#421).
- **Rule**: a pair of attributes `key` and `answer` used only as `if key != asked { answer = made_from(...); key = asked }`
  is a memo: reading it is not a read of loop state, and writing it is not a change, when what fills `answer`
  reads only state the loop does not write and values the caller names by `asked` (in `Holders.keys_of`,
  `defined_function` and `definition_lists`, filled from `program.lowered_functions[function_index]`, passed with
  its own index by every caller).
- **Missing**: all of it. **Falls back**: the memo is loop state, so every pass that reaches it reads what the pass
  before wrote. **Checked by**: tests/proofs/fixpoint_rounds (`remembered_for` and `remembered_weight`).

### State every pass writes before reading is dead after a fixed-point loop

- **Status**: built (mortaro/spite#421): `proofs/fixpoint_loops/scratch.spite`. An attribute every
  pass writes only between `var saved = this.name` and `this.name = saved`, with no return between, is put back.
- **Rule**: an attribute every path of a pass writes before it reads it (`ExactSums.local_wholes`, `is_local`,
  `current`, `Operands.defines`; `Facts.current_key`, `aliases`, `held_locals`, `moved_locals`) carries nothing from
  one pass to the next, so it is not loop state, when nothing after the loop reads it before writing it again.
  Proved over the pass group: every read of the attribute follows a write on every way to it, counting at the
  start of a function only what every call of it (a value taken counts as a call) has written, and no function
  outside the passes reads it. A read that is only the object of a call whose function never uses its object (no
  `this` in its body, like `aliases.add_all(found, slots)`) reads nothing the attribute holds.
- **Missing**: the worklist that uses it. **Falls back**: the attribute is loop state written by every pass, so
  every pass marks every other. **Checked by**: tests/proofs/fixpoint_rounds (`visiting`, read after the loop),
  tests/optimizing/fixpoint_loops_reported.

### Passes that write only what they alone reach

- **Status**: partly built (mortaro/spite#411).
- **Rule**: the passes of `list.each_f()`, or of a loop over a list's positions, run in bands when every value one
  handles, through every function it calls (the library's included) and every constructor and attribute defaults
  of what it makes, has a known origin, and it writes only through values that are its own. A value is made in the
  pass (an object or a list it makes), the element itself, or shared (anything else: a text written in the
  source, an attribute of the element or of anything shared, what a shared list holds). A write of an attribute,
  and a write the compiler supplies for a list or a buffer (`_write_value`, `_write_*_at`, `_forget_value`,
  `_reserve`), goes only to the element or to what the pass made. What a pass reads back from an attribute of
  something it made is what any pass stored there, joined, so a shared value kept in a fresh list is read back
  shared. A shared value that could be an element (of the element's class, a union, a shape or a function value)
  refuses the pass when a pass writes an element, through the element or through anything else that is not its
  own, or writes its slot, so no pass reads what another writes; when no pass writes one, reading another's element
  is reading something that does not change while the bands run (D4903), as a loop over a list of texts that
  only reads them. Each function is studied once for each origin of its
  receiver and arguments; the stores are joined over the whole pass until they settle. A taken `fallback`, and any
  [call that only changes a singleton](#a-call-that-only-changes-a-singleton-waits-for-the-join), is no use of
  it. A singleton the pass names (as an attribute default of an object it makes often does) is shared, and it is
  refused when a call on it waits for the join (D4904). A pass may read files (`File`'s `read_as_string`,
  `read_as_buffer`, `read_buffer_at`, `byte_count`, `exists`, `last_written`): what it reads nothing in the
  bands writes, and a read waits like any other wait (D4910). In a loop over a list's positions the bands run only when
  every such singleton made with no arguments is already made when the loop starts (a test of its slot); otherwise
  the loop runs as one band, in order, so the bands never make one (D4908). In a walk its making is followed as any
  other, and it is refused when its end at exit may run a `dispose_foreign_resources` (the bands could make two singletons in another
  order, and they end in the reverse order).
  A call through a shape is a call to each class that fills it, and a pass may turn an object it made into a shape
  ([a shape is a call to each class that fills it](#a-shape-is-a-call-to-each-class-that-fills-it)).
  Refused: a write into a singleton, a foreign call, a function value, a shape filled by a function the compiler
  supplies, a wait or a handle, recursion, and a function the compiler supplies outside that list. A block
  that only ends the program (a `crash` and its report) is not studied: the pass may halt (D1747).
  A function handed to a function the pass calls is followed to the one given at the call, and refuses the pass when
  the function it is handed to assigns that parameter again. What the compiler adds to a class for its bands, and
  every function it supplies there, has a `$` in its name (`_claim_room$made`), so it is never a function of the
  program's own of the same name.
  A `contains` of a shared list stays a read: [a list used only as a set](#a-list-used-only-as-a-set) keeps no
  index for a list that code run at once searches, unless the pass made that list itself. In a loop over a list's
  positions the pass may also write its own slot of the walked list, and, for a [walk given a named
  function](optimizations.md#a-walk-given-a-named-function-runs-in-bands) that is a `map`, its own slot of the
  answer list the compiler made just before the loop (`set_at` at the counter): no other code holds that list yet.
- **Buys**: [bands](optimizations.md#a-loop-whose-passes-write-only-their-own-item-runs-in-bands) for a pass that
  makes objects, lists and texts per element and writes any attribute of its element.
- **Missing** (mortaro/spite#411): writes through objects the element alone reaches (a run-time walk that every
  one is held once), function values, the compiler's
  own form of a loop over a list's positions that hands each item to a fresh worker and writes its answer back
  to the item's slot, and appends to shared lists joined in item order.
- **Falls back**: the loop in order, as written: `--inspect=low-ir` has no `_parallel_` function for it.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite`, asked by the high pass `banded_loops`
  (`position_loops.spite`) for a loop over positions and for each `each_f()`, which `member_walks.spite` writes as such
  a loop. A pass is weighed as [calls in a
  row](optimizations.md#independent-calls-in-a-row-run-at-once) are (`proofs/work_weights.spite`), every function it
  reaches included.
- **Checked by**: tests/programs/band_passes, tests/programs/banded_pass_halts (a pass that halts prints what came before the loop
  and nothing after it, as running in order does, mortaro/spite#222), tests/constructors/band_passes_that_make_objects,
  tests/optimizing/a_pass_is_weighed_through_what_it_assigns, tests/optimizing/a_light_guess_is_reported, tests/optimizing/loops_run_in_order_reported (a
  pass with a fallback still runs in bands), tests/optimizing/band_passes_read_each_others_texts,
  tests/optimizing/band_pass_makes_a_singleton_it_reads.

### A deep copy in a pass has a table of its own

- **Status**: built (mortaro/spite#411).
- **Rule**: a pass may make deep copies. The copy the compiler writes looks objects up by their address: the address of
  an original leads to the address of its copy. That is allowed in exactly one form, the one the copy uses, and every
  other address refuses the pass as before:
  - the table is one the pass itself made, so no other thread sees it;
  - the address of an object is only a key or an answer handed to that table (`copy_at`, `remember`);
  - an address becomes an object again only when that table answered it. What comes out was put in by a `remember` of
    this pass, so it has the origin of what the pass remembered: what any `remember` of the pass stored, joined.
- **The original is only read**: the copy reads the attributes of the original as any other code of the pass does. When
  a pass writes such an attribute, or an element that could be the original, the loop runs in order. Two passes may copy
  objects that share a part: each reads the part and makes its own copy of it.
- **Back references**: they are settled at the end by the functions the copies left in the table (`later`). `settle` is
  studied as a call to each function the pass left, on the copy that left it.
- **Nothing depends on an address**: the table is asked for one key at a time and never walked, so where objects lie
  changes neither the copy nor the order of anything.
- **Falls back**: a table the pass did not make, a program that replaces a function of the copy table, a list, a dictionary,
  an observer or a buffer, and a pass that puts the object it writes itself into a table: the loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`origin_of_a_table_call`,
  `is_a_found_copy`, `origin_of_the_settling`).
- **Checked by**: tests/optimizing/a_deep_copy_in_a_pass_runs_in_bands, tests/optimizing/a_pass_that_copies_what_another_writes_runs_in_order,
  tests/loops/a_copied_part_that_answers_itself_keeps_the_loop_in_order.

### A singleton a pass reaches is shared

- **Status**: built.
- **Rule**: a singleton read from an attribute or an item of an object belongs to every pass, whoever owns the object.
  So a pass that changes one runs in order (`number = counter.next()`, where `counter` is an attribute of the walked
  item), unless the call [waits for the join](#a-call-that-only-changes-a-singleton-waits-for-the-join) or
  [the singleton only remembers answers](#a-singleton-that-remembers-answers-is-read-under-its-lock). The check at run
  time that an object is held once can't tell: nothing counts who holds a singleton.
- **Falls back**: the loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`may_be_a_singleton`).
- **Checked by**: tests/singletons/a_pass_that_changes_a_singleton_its_item_holds_runs_in_order.

### A pass that writes its own number reads no other slot of its list

- **Status**: built (mortaro/spite#1346).
- **Rule**: a pass that writes its own slot of a list of numbers (`numbers[index] = ...`) may read that slot and the
  list's `count`, and nothing else of the list: in order, a pass reads what the earlier passes left in the other slots,
  and in bands it would read whatever stands there. Another list of the same class may be the walked one under a second
  name. When the loop can name it before it starts (`others`, `this.speeds`), the loop compares the two addresses
  and runs in order when they are one list. A list only its object makes and never hands out is another list for
  certain. A list the pass finds as it runs (`rows[index]`, an attribute read inside a function it calls, a
  union that may hold one) orders the loop, and so does a singleton that remembers answers, since its function may read the list.
- **Buys**: loops over columns of numbers run in bands, and give the numbers they give in order.
- **Falls back**: the loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`slot_list`), `same_list_guards.spite`
  (`guard_the_slot_list`).
- **Checked by**: tests/optimizing/a_pass_that_writes_its_number_reads_no_other_slot,
  tests/optimizing/a_light_loop_over_numbers_runs_in_bands.

### A pass that writes only its item asks only for the item

- **Status**: built (mortaro/spite#1120).
- **Rule**: a pass is first proven with its item as the one object it may write: whatever the item points at counts as
  shared, so the pass may read it and not write it. When that holds, bands need each item to be held once, and nothing
  about what the items point at. When it doesn't, the pass is proven again with everything the item alone reaches as
  its own, and the bands also walk that and ask whether each object there is held once.
- **Buys**: an orbit that holds its world and reads `world.tick` runs in bands. Every orbit holds the same world, and the
  world holds the list, so a walk from an orbit would find the world held by all of them.
- **Falls back**: the second proof, and then the loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`item_origin`), asked twice by
  `position_loops.spite` (`proof_of`).
- **Checked by**: tests/optimizing/a_pass_that_reads_what_points_back_runs_in_bands,
  tests/unused/a_pass_in_bands_reads_the_counter_of_its_rounds,
  tests/programs/rounds_ask_again_what_ends_them.

### An object made for its owner is told apart

- **Status**: built (mortaro/spite#109): a loop's item and everything that leads from it to what its pass writes
  ([passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach)), and the object each of several calls in a row is called on
  ([calls in a row that write apart](#calls-in-a-row-that-write-apart)). Which object belongs to whom is asked when the program runs, by its count.
- **Falls back**: the work runs in order.
- **Checked by**: tests/optimizing/items_of_different_classes_run_in_bands, tests/optimizing/calls_that_write_apart_run_at_once.

### No other thread counts a class

- **Status**: built.
- **Rule**: code that can run on another thread is every function pool work or frame work starts (a band of
  a banded loop among them: the compiler starts it with the same IR node), every function those call, every constructor and attribute defaults of what they make, and, where they call a function
  value, every function that can flow into it ([A call through a function value reaches what flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it), the one `Waits.reach`). A class is counted by another thread when that code names a
  value, a local, a parameter, an answer or an attribute of it, or of anything that holds it (an attribute that has
  a slot, a list's or a dictionary's items, a union's member, a shape's filler). An attribute the whole program
  leaves out (`HighProgram.absent_attributes`) has no slot, so no object holds anything there and its class is not
  followed. A function value there counts every class whose
  function is taken as a value, and a union or shape whose members are not known counts every class; a `type` the
  program knows and nothing fills counts none ([below](#a-type-nothing-fills-holds-nothing)). The function a
  `ForeignCallback` hands to C is such code too, with what
  [a callback counts](#a-callback-counts-only-the-classes-it-reaches). Started work counts more than what it calls:
  [below](#a-helper-thread-counts-beside-started-work-only).
  Every band asks the question for itself, with its own classes left out, so a body is read once into the steps it
  gives (a class it counts, a function it follows) and every band walks those steps (`ReadBodies`).
  A band of a loop over a list's positions is walked on its own, and leaves out the classes its proof
  ([passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach)) saw only as
  objects the pass made (`Writes.fresh_classes`), less every class a value the pass did not make, or a write
  through its item, can reach (`Writes.held_types`, followed through attributes, list items, union members and
  shape fillers); a block that only ends the program counts every class it names.
- **Buys**: [plain counts](optimizations.md#plain-counts-where-no-other-thread-counts-a-class) for every other
  class whose objects' class is known where they are counted, for a union or a `type` no member or filler of which
  another thread counts, and for function values where no code on another thread names one
  (`HighProgram.thread_counts_function_values`).
- **Falls back**: an atomic count wherever the class is not known while compiling, or another thread may count it, and
  everywhere [in a build that swaps code](hot_reload.md#a-build-that-swaps-code-counts-with-a-lock).
- **Lives in**: `proofs/no_thread_counts`, registered among the high passes right after `singleton_locks`, whose
  walk it reads; it records `HighProgram.thread_counted_classes`.
- **Checked by**: tests/programs/plain_counts, tests/classes/thread_counted_classes (output only), tests/optimizing/plain_counts_in_bands
  (a class only a band's passes make takes no locked count, and one the bands share keeps them, read from the low
  representation).

### A helper thread counts beside started work only

- **Status**: built (D5226, Claude's; mortaro/spite#1144, #1200).
- **Rule**: in a program with started work, a library function that blocks (`Waits.blocks`: a file read or written, a
  socket, a line typed) runs whole on
  [a helper thread](../../documentation/concurrency.md#what-the-compiler-does-at-a-wait), its last releases included.
  Two threads can count one object then, but one of the two always stands in started work:
  - the caller of the helper goes on only after the helper has let go of everything it was handed (`_pool_join`), so
    the two never count at once;
  - meanwhile the program's thread runs started work and nothing else (`_scheduler_wait_for_a_helper` steps the
    started frames), or, when it was started work that called the helper, any code of the program.

  So a class is counted with a lock when started work can count it, and what only the helper and its caller count is
  counted plainly, however often the program hands it on. What started work can count is what it calls, and also what
  runs without a call being written: the `dispose_foreign_resources()` of a class it counts, the constructors and attribute defaults of a
  singleton it counts, and the fault report, the same walk as [a callback's](#a-callback-counts-only-the-classes-it-reaches).
- **Buys**: a program that reads files beside started work and hands many `Path`s on counts them plainly.
- **Falls back**: every class counts with a lock when started work meets a union or a shape whose members are not
  known, and in a build that swaps code.
- **Lives in**: `proofs/no_thread_counts/proof.spite` (`add_what_started_work_runs`).
- **Checked by**: tests/optimizing/a_helper_thread_counts_with_a_lock (bytes started work writes are locked, a class it never
  reaches is not).

### A band counts of its own object only what it reads

- **Status**: built (D5225, Claude's).
- **Rule**: a band belongs to the class its loop is written in, and is handed that object (`this`) to call its functions
  on. The thread that opened the loop stands in a function of the object and waits until every band ended, so no band
  lets the last count of it go, and none frees what it holds. Another thread therefore counts the object's own class,
  and of what it holds only the types the band reads: `this.orders` counts `List<Order>` and `Order`, a function called
  on `this` is followed the same way. The whole class counts, with everything it holds, as soon as code on another
  thread uses `this` as a value (an argument, an answer, a `var`, a kept function value), writes one of its attributes,
  or has another object of the class.
- **Buys**: a loop in a class that holds much (a game's world, a program's entry) no longer locks every class the
  object can reach: a [copy nothing changes](#a-copy-nothing-changes-is-the-original) and a lent attribute of the other
  classes keep their proofs, and their counts take no lock.
- **Falls back**: the whole class, for code that pool work, frame work or a callback starts: it may hold the object
  longer than the function that started it.
- **Lives in**: `proofs/no_thread_counts/thread_reach.spite` (`add_a_band_root`, `read_the_object`,
  `count_the_object_alone`).
- **Checked by**: tests/optimizing/a_band_reaches_only_what_its_loop_reads (three classes with the same loop: one whose band reads a
  number, one whose band hands `this` on, one whose band reads the list; only the first one's list is shared),
  tests/optimizing/a_loop_in_bands_changes_only_what_it_reaches, tests/optimizing/a_lent_attribute_a_band_reaches_is_counted.

### A type nothing fills holds nothing

- **Status**: built (D5223, Claude's).
- **Rule**: when a whole build knows a `type` and no class fills it, every place of that `type` holds `null` for the
  whole run. So code on another thread that meets such a place, or a call through it, counts no class there. Every way
  into a `type` records its class first (`Fitting.filled_shape`, or `refill_a_shape` from another `type`, repeated until
  nothing is added): a value handed over, a default, an attribute written through reflection by its name, an object made
  from a `Json`, and the `type`'s own object made from a `Buffer`. A write through a `Spite.Attribute` of a `type`
  is refused. The lowering already depends on the same list: a call through a `type` tests exactly those classes.
- **Buys**: the standard library's `Spite.FunctionDeclaration` holds a function of `Console.Shown`, which most
  programs never fill. Without this rule every program whose other thread reaches a function's facts, a window's
  callback among them, counts every class with a lock.
- **Falls back**: every class is counted, as for a union whose members are not known, when the program has no `type` of
  that key (the list of an unknown key is empty too), and in a build that holds every function, where a reload or a
  typed line can fill the `type` later.
- **Lives in**: `proofs/no_thread_counts/thread_reach.spite` (`holds_nothing`).
- **Checked by**: tests/optimizing/a_type_locks_every_class_that_fills_it (a `type` filled in one far place, through another
  `type`, as a list's item, as an argument of a function value, as a default, through reflection, from JSON, beside a
  boxed number and from bytes: each class keeps its lock, and a class no `type` holds has none),
  tests/optimizing/a_type_nothing_fills_locks_nothing, tests/optimizing/a_held_build_locks_beside_a_type_nothing_fills.

### A callback counts only the classes it reaches

- **Status**: built.
- **Rule**: C may call the function of a `ForeignCallback` on a thread of its own at any moment, while the program's
  thread runs any function at all. So it is not enough that the callback never reaches a function: that function could
  still count, without a lock, an object the callback is counting. The rule goes by class: a class the callback's code
  can count stays counted with a lock everywhere, and every other class counts plainly. What the callback counts is
  what [other code on another thread counts](#no-other-thread-counts-a-class), and also, since nothing waits for it:
  - the `dispose_foreign_resources()` of a class it counts, which runs on C's thread when that thread lets the last one go;
  - the constructors and attribute defaults of a singleton it counts, which run on C's thread when it is the first to
    ask for that singleton;
  - what the fault report counts, since a crash inside the callback is told on C's thread.
- **Buys**: a program that opens a window counts its own classes plainly: the window's callback reaches the window's
  queues, events and texts, and nothing of the program's. A singleton's lock is claimed with
  [a plain store while no task runs](optimizations.md#while-no-task-runs-a-singletons-lock-is-claimed-with-a-plain-store)
  unless the callback reaches that singleton.
- **Falls back**: every class counts atomically and every free lock is claimed with a compare-exchange when the
  callback's function is not a plain function value, when its code meets a union or a shape whose members are not known,
  and in a build that runs no proofs.
- **Beside a function only one thread runs**: with a callback, a function that no band, no started call and no callback
  reaches is marked `runs_alone_beside_callbacks`. In it a count of an object of a known class is plain when the callback doesn't
  count that class, decided at each count and each release, also for a class the bands count with a lock. A union, a
  shape and a class the callback counts keep their lock there.
- **Missing**: the `<key>$alone` copies of [a function only one thread runs](#a-function-only-one-thread-runs-counts-plainly),
  which count every class plainly, are made only in a program with no callback.
- **Lives in**: `proofs/no_thread_counts` (`beside_the_program`, `ThreadReach.runs_beside_the_program`), which records
  `Waits.classes_callbacks_count`; `Waits.skips_the_lock_while_idle`.
- **Checked by**: tests/optimizing/a_window_leaves_the_counts_its_callback_never_makes_plain, tests/optimizing/a_callback_locks_only_the_counts_it_reaches (one object counted by both threads through a
  list, a singleton, a stored function value, a band the callback starts, a `dispose_foreign_resources()`, a singleton's constructor, a
  dictionary, a union and a function value an object holds, each still locked, beside one class only the program's
  thread counts; read from the low representation), tests/memory/foreign_callbacks_count_references_atomically.

### A function only one thread runs counts plainly

- **Status**: built.
- **Rule**: a function runs alone when no code that may run at once with other code reaches it, by the walk of
  [a list used only as a set](#a-list-used-only-as-a-set) (`high_intermediary_representation/run_at_once.spite`,
  with `reaches_only_handed_values` off, so a function run at once that calls through its parameter reaches every
  function the program hands to it anywhere, not only what the calls run at once hand it as D2290 lets the set walk do):
  not a function the compiler starts on the pool, nor one they reach, nor a `dispose_foreign_resources`, nor a function that starts work
  itself. Such a function only ever runs while no other thread the compiler made runs: every start is joined in the
  block that made it, and the join waits for the work and everything it let go, so what the bands counted is
  settled before the function goes on. So every count it takes or lets go, of any class, a union, a shape or a
  value whose class is not known, is plain. It holds for the whole program only when nothing else can run beside
  it: no `ForeignCallback` (C may call it on a thread of its own; then only
  [the classes it doesn't count](#a-callback-counts-only-the-classes-it-reaches) are plain), no start whose join is not in its own block (the
  work may outlive the function that started it; the join may declare its answer, assign it, or answer nothing), and no interactive build (the prompt and the reloader start
  threads of their own).
  The lowering then checks the rule against what it wrote: from every function that does not run alone (the
  functions the compiler writes itself among them, but `_start`, which runs before any thread), it follows every
  call, function address and thread start it wrote; a function counted plainly that one of those reaches is
  counted atomically again, and so on from it, so a call the lowering adds that the walk did not see never runs a
  plain count beside another thread. A band's `<key>$logged` copy
  ([a call that only changes a singleton waits for the join](optimizations.md#a-call-that-only-changes-a-singleton-waits-for-the-join))
  never counts alone, whatever its function's mark: only bands call it, and they run at once.
  A function that starts work itself is followed only
  [where its work runs](#a-function-that-starts-work-runs-beside-it-only-until-the-join).
  A function both kinds of code call is written once and
  [asks before it locks](optimizations.md#a-function-both-kinds-of-code-call-asks-before-it-locks): from every function that runs
  alone (and `_start`, which runs before any thread), each function a direct call reaches and that does not run alone asks the
  pool, at each count, whether a work is unfinished. The answer is what is so at that moment, whoever called, so a
  function that starts work may ask too: its next count reads that the work it just gave the pool is unfinished. A function that starts a
  thread of its own, a resumable step and the end of a thread don't ask, and lock.
- **Buys**: [plain counts in code no other thread runs](optimizations.md#a-function-only-one-thread-runs-counts-plainly).
- **Missing**: inside a band, an object made and let go there, or held once through its item, still counts
  atomically unless its class does not reach another thread
  ([a class only a band's passes make](optimizations.md#a-class-only-a-bands-passes-make-is-counted-plainly)).
- **Falls back**: the counts of [no other thread counts a class](#no-other-thread-counts-a-class).
- **Lives in**: the proof `proofs/alone_counts`, registered last among the high passes, which marks
  `HighFunction.runs_alone`; the lowering (`counting.spite`) counts plainly where `FunctionLoweringState.counts_alone`
  holds, and `lowering/alone_counts.spite` checks the calls it wrote; the functions that
  ask are found by `low_intermediary_representation/asking_counts.spite`, and `generators/x64/count_locks.spite` writes the question.
- **Checked by**: tests/optimizing/plain_counts_alone (a function only the program's thread runs lets go of a class the bands
  count without a locked count, while one the bands call too keeps its locked counts; read from the low
  representation), tests/programs/set_searched_in_bands, tests/programs/band_passes (the same output on every run).

### A function that starts work runs beside it only until the join

- **Status**: built.
- **Rule**: a function that starts work, and that no started work reaches, runs on the program's own thread. Something runs
  beside it only between a start and the join of it. So of the calls it makes, only those that can run in between may meet
  another thread, and only those are followed when [the lowering checks its plain counts](#a-function-only-one-thread-runs-counts-plainly).
  What it calls before the start or after the join counts plainly.
- **Why it matters**: the main line of a program often starts something. Following everything it calls made nearly the whole
  program count with locks: the compiler itself needed half as long again for the same program.
- **How**: `WorkRegions` walks the blocks of the lowered function with the number of works that are unfinished at each place,
  the largest over all ways that lead there. Every function named while the number isn't zero is followed.
- **Falls back**: a function that starts a thread of its own, or has a start without a join of its own, is followed whole. The
  function's own counts stay locked or ask first.
- **Lives in**: `RunAtOnce.only_starts_work`, `low_intermediary_representation/lowering/work_regions.spite`, asked by
  `lowering/alone_counts.spite`.
- **Checked by**: tests/optimizing/calls_at_once_leave_the_rest_counting_plainly.

### What one of the calls run at once counts

- **Status**: built for [calls that write apart](#calls-in-a-row-that-write-apart): each is asked as a band is ([no other thread counts a class](#no-other-thread-counts-a-class)),
  so a class of which the work only makes its own objects is counted plainly, and one that the calling thread alone uses is too.
- **Falls back**: an atomic count.
- **Checked by**: tests/optimizing/calls_that_write_apart_run_at_once.

### Objects of a class made on one thread

- **Status**: built (mortaro/spite#196).
- **Rule**: a function that [runs alone](#a-function-only-one-thread-runs-counts-plainly) runs on the thread the program began on.
  The check of the calls the lowering wrote makes sure of it: only `_start` and other functions that run alone reach it. So
  when every allocation that makes an object of a class stands in such a function, each object of the class lies in a block
  of that thread. An allocation in any other function takes the class out, also in one that both kinds of code call.
- **Buys**: [a free that compares no thread](optimizations.md#the-first-threads-free-blocks-stand-at-a-fixed-address).
- **Missing**: texts, buffers, the boxes of numbers and the storage of lists, which no class names where they are let go.
- **Falls back**: the free compares the number of the thread in the block's tag with the first thread's.
- **Lives in**: `lowering/alone_counts.spite`, which marks `Free.is_from_the_first_thread` right after it settled which
  functions run alone. The mark says where the block came from, so it stands in `_free_<Class>` too, and a copy of a free keeps
  it. Only code that runs alone may use it.
- **Checked by**: tests/optimizing/the_first_thread_finds_its_free_blocks_without_asking,
  tests/optimizing/objects_of_other_threads_go_back_to_them

### Which classes are asked for their identity

- **Status**: built.
- **Rule**: a program asks a class which object it is when it compares two of its addresses: `===`, `!==`, an `==` between
  objects that declare no `equals`, or a dictionary with that class as its key, if the program makes one or reaches a function
  of it other than its count and `is_empty`. The `equals` a class is given compares attributes and is not read for this. A test
  against `null` isn't one either. A comparison of a union asks every class in it, and one of a shape may ask any class.
- **Buys**: two objects may be one where nobody can tell them apart:
  [a copy nothing changes](#a-copy-nothing-changes-is-the-original) and
  [an object that holds nothing](optimizations.md#an-object-that-holds-nothing-is-static).
- **Lives in**: `proofs/identity_questions`, asked by both.
- **Checked by**: tests/optimizing/an_object_of_constants_asked_which_it_is_stays_its_own,
  tests/dictionaries/a_copy_is_another_key_than_its_original.

### A copy nothing changes is the original

- **Status**: built.
- **Rule**: while a `copy()` or `deep_copy()` kept in a `var` is still read, up to the last statement of its block that reads it or a name given something of it, nothing writes anything the copy could hold (no attribute, no list,
  no buffer's bytes, in its statements or in what they call), nothing of it outlives its block, and nothing in the
  program [asks a copied class which object it is](#which-classes-are-asked-for-their-identity); the copied classes have no `dispose_foreign_resources()`, no back reference and no
  cycle, and [no other thread counts](#no-other-thread-counts-a-class) one of them, so nothing another thread runs
  meanwhile can write to the original ([memory.md](https://github.com/mortaro/spite/blob/master/documentation/memory.md)).
- **A name given something of it** is followed round a loop too: after `far = near` and `near = copied` in one, `far` holds the copy from the second round on, so a read of `far` counts.
- **After its last read** the block may write what it likes: `console.print("{first}")` after the last call given the copy can't change what that call was given (mortaro/spite#2089).
- **A text in the copied class** never stands in the way, also where it is a key of some dictionary: texts are compared by what they say, so nobody can ask which text it is.
- **C**: a call into C, also one that a called function makes, may write what C was handed (a list of numbers, a `Buffer`), so it keeps the copy.
- **What the copy can't hold**: an attribute that is a number, a `Boolean` or an enum, of a class that is neither the copied class nor reached from it
  through its attributes, its items or its keys. `tally.total = tally.total + copied.sum_total()` changes a `Tally`, and no list of orders holds one
  (mortaro/spite#98). A write of the same class keeps the copy, since the object may be the one that was copied.
- **Buys**: the copy is the original, counted once more: no object is made and none let go
  ([optimizations.md](optimizations.md#a-deep-copy-nothing-changes-is-the-original)).
- **Falls back**: the copy, as written: any other write while it lives, a call whose effects are not known, a copy
  kept or answered, a comparison of a copied class anywhere, a copied class code on another thread can reach, a program
  that starts a call which waits (a join may let it run on), an interactive build.
  Nothing is an error, and nothing changes in what the program prints.
- **Lives in**: the speed proof `proofs/copies_nothing_changes`, registered among the high passes right after
  `no_thread_counts` (it reads what each call may assign, `HighProgram.assignments`, and the waits), which marks the
  declaration (`Declare.shares_the_original`); the high pass `shared_copies` right after it only acts on the mark.
- **Checked by**: tests/memory/a_copy_stays_apart_when_c_writes_the_list, tests/memory/a_dictionary_only_named_in_a_signature_lets_a_copy_be_the_original,
  tests/dictionaries/a_copy_is_another_key_than_its_original, tests/optimizing/a_shared_copy_and_a_lent_page_are_not_counted (read from the high representation: a deep copy
  only read is the original, one that is changed is a copy), tests/memory/a_copy_only_read_makes_no_object,
  tests/memory/a_copy_beside_writes_to_another_class_makes_no_object and tests/memory/a_copy_is_made_when_it_or_its_original_changes and tests/memory/a_copy_read_before_a_print_makes_no_object (the allocations), tests/classes/shared_copies (output only),
  tests/optimizing/a_loop_in_bands_changes_only_what_it_reaches (beside a loop in bands: a list the bands never reach is shared,
  the list they walk is copied; read from the high representation).

### A copy of a class nothing changes is the original

- **Status**: built.
- **Rule**: once an object of the class is made, no line of the whole program writes one of its attributes. Then nothing can ever tell the copy
  from the original, wherever the copy goes: into a list, into an attribute or out of the function.
- **While it is made** an object may be written as often as the program likes: by its constructor and its defaults, when they use `this` only to read and write
  attributes, and right after `var crate = Crate()`, until the first line that does anything else with `crate` than to read or write its attributes. So nobody can have copied it before its last write.
- **What changes a class**: any other write of one of its attributes, a write of an attribute of that name through a `type`, a constructor that hands on `this` or calls its own functions, a function value bound
  to one of its objects, and an object handed to C.
- **`copy()`** asks this of the class alone, since the copy shares what its attributes hold anyway. **`deep_copy()`** asks it of every class it reaches too, so a list, a dictionary or
  a `Buffer` below it keeps the copy.
- **The rest** is asked as for [a copy nothing changes while it lives](#a-copy-nothing-changes-is-the-original): no `dispose_foreign_resources()`, no back reference, no cycle, no question which object it is, and
  [no other thread counts](#no-other-thread-counts-a-class) the class.
- **Falls back**: the copy, as written. A program that copies a list of objects all the way down keeps every copy, since the table such a copy needs asks which object is which.
- **Lives in**: the speed proof `proofs/classes_nothing_changes`, which writes down the functions that answer their own object (`HighProgram.copies_of_the_unchanged`). It reads the program once, and only if the program
  copies a class that could be meant. The high pass `kept_copies` right after it puts the original in the place of each call.
- **Checked by**: tests/memory/a_kept_copy_of_a_class_nothing_changes_is_the_original, tests/memory/a_kept_copy_outlives_its_original, tests/memory/a_kept_copy_is_made_when_its_class_changes
  and tests/memory/a_kept_copy_is_made_when_threads_share_its_class.

### Nothing writes the bytes while a part is read

- **Status**: built.
- **Rule**: from the declaration of a part to the last statement of its block that reads its bytes or its count, no statement and nothing
  a statement calls writes the bytes of any `Buffer` or gives a text another one, and no other thread counts a `Buffer` or a `String`, so
  none can write one meanwhile. A branch that leaves the function and reads nothing of the part doesn't count: no part is read after it. The
  whole is held in a local of its own, so it lives as long as the part would.
- **C**: every call into C, and opening or closing a library, which runs C too, may write the bytes of any `Buffer`: one it is handed, one it was
  handed earlier, and one that stands on memory of C. `Assignments` keeps that apart from what Spite itself writes (`bytes_c_may_write` beside
  `bytes_of_a_buffer`), since C writes only contents, never a buffer's count or where its bytes are, and
  [a loop may keep those two](#a-loop-keeps-what-its-calls-cannot-write).
- **Buys**: the part is not copied ([optimizations.md](optimizations.md#a-part-that-is-only-read-is-read-where-it-stands)).
- **Falls back**: the copy. Any write counts, also one of a buffer that has nothing to do with the whole: a text built between two reads
  keeps the copy.
- **Lives in**: `high_optimization_passes/parts_in_place/part/reads.spite`, which asks `HighProgram.assignments`.
- **Checked by**: tests/optimizing/a_part_that_is_only_read_copies_nothing, tests/optimizing/a_part_is_copied_when_bytes_may_change,
  tests/optimizing/a_part_is_copied_when_c_writes_the_bytes.

### Nothing changes a list while a part of it is read

- **Status**: built.
- **Rule**: from the declaration of a part of a list to the last statement of its block that reads it, no statement and nothing a
  statement calls, a passed function and every `dispose_foreign_resources()` it may run included, writes a list of the part's class: its slots, its growth or
  any of its attributes, the watched writes of [a fused chain](#a-fused-chain-leaves-its-first-list). No call into C may write bytes, and
  no other thread counts the class. The first list is held in a local of its own, so it lives as long as the part would.
- **Buys**: the part is not made ([optimizations.md](optimizations.md#a-part-of-a-list-that-is-only-read-is-read-where-it-stands)).
- **Falls back**: the list, as written. Any write counts, also an append to another list of the same class.
- **A passed function**: the quick reading of `HighProgram.assignments` takes a call through a function value for a call of any function the
  program passes. When the statements hand on a function value, the careful reading the chains use (`read_for_narrowings`, made once
  for the pass, and only then) follows the function handed to `each` to where it is called.
- **Lives in**: `high_optimization_passes/parts_in_place/pass.spite` (`what_changes_a_list`, `careful_study`), which asks `HighProgram.assignments`.
- **Checked by**: tests/optimizing/a_part_of_a_list_is_copied_when_a_list_changes.

### A fused chain leaves its first list

- **Status**: built.
- **Rule**: nothing a chain's steps do for an item (the code in their loops, the members it calls and the functions
  passed at this call) reaches, through everything it calls and every `dispose_foreign_resources()` it may run, a write of the chained list's class: its slots
  (`_write_value`, `_forget_value`), its growth or any of its attributes (`_length` among them). The writes are those `HighIntermediaryRepresentation.Assignments`
  gathers, keyed by class, so a member that writes any list of that class counts. An append to a list the step made
  itself does not count, since no step can hold the first list under that name. A passed function that is only known
  while running may be any function the program passes. A step that only reads attributes writes
  nothing (mortaro/spite#240).
- **Buys**: the chain runs as one loop over the first list read in place
  ([optimizations.md](optimizations.md#a-chain-of-loops-over-lists-runs-as-one-loop)).
- **Falls back**: the one loop walks a copy of the first list, made by the library's `List._copy_to_walk` before the call, so
  the order and the answer are those of a chain over a list nothing changes.
- **Lives in**: `proofs/chains_leave_their_list`, asked by the high pass `fused_chains` for each step of a chain it would
  fuse, with the step's loop as `AskedCopy` writes it out for this call;
  it reads the program's assignments itself, the first time a step calls something, since `call_assignments`
  runs later. A compile server asks it again from the assignments it keeps
  ([hot_reload.md](hot_reload.md#a-reload-asks-again-which-chains-are-one-loop)).
- **Checked by**: tests/reflection/fused_chain_changes_its_list, tests/lists/a_chain_of_passed_functions_changes_its_list,
  tests/lists/a_chain_over_a_list_its_member_appends_to,
  tests/lists/a_chain_given_what_fills_a_list_of_its_own_is_one_loop,
  tests/reloading/hot_reload_changes_a_fused_member.

### What a later step is given is worked out first

- **Status**: built.
- **Rule**: the arguments of a later step, and the values its function starts with, are worked out before the chain's
  loop, and a step that writes what they read changes nothing about them. This is the language's rule and asks for no
  proof (mortaro/spite#1714), so the order is the same whatever a step writes, and whether or not the values it starts
  with show something, wait or call a function that was passed. Working the values out must leave the first list alone,
  the first step's own included, or the loop walks a copy of it.
- **A halt does not count**: `limit * 1000` may stop the program, and then it stops before the first element's members
  run, in every build. No question here asks what a range proof found, since that may differ between builds (D5324).
- **Buys**: `lamps.filter_is_lit().find_by_size(limit * 2)` is one loop.
- **Lives in**: `fused_chains/pass.spite`.
- **Checked by**: tests/lists/a_chains_order_does_not_depend_on_what_a_step_is_given,
  tests/lists/a_steps_first_lines_run_before_the_first_item, tests/unused/a_step_starts_with_what_only_answers,
  tests/generics/a_step_changes_what_a_later_step_is_given, tests/proofs/every_step_of_a_chain_keeps_its_order,
  tests/numbers/a_sum_that_does_not_fit_stops_before_the_chain, tests/lists/a_chain_of_passed_functions_changes_its_list.

### A map may wait for the steps before it

- **Status**: built.
- **Rule**: a chain that ends in a map may run its other steps over the whole list first, and the map after them, when nothing
  tells that order from one element after the other (D3350). Two things are asked:
  - The steps before the map are unseen. What they do for an item reaches only [pure](#whether-a-function-is-pure) functions
    and makes no object of a class with a `dispose_foreign_resources()`. A taken `fallback` is only noted, so it is allowed as long as the map's
    function takes none and the build doesn't print them.
  - The map's function is pure, and it leaves alone what those steps read, a `dispose_foreign_resources()` it may run included.
    A write is asked after three times, and only while the answer is yes: of the assignments; of a study that skips what goes
    into new objects; and, for a step that reads `names.count` or `names[0]`, by the lists themselves (`FollowedLists`). A
    list [followed](#a-followed-list-tells-only-its-own-changes) through every place that holds it changes only where one of
    those places is written, so a function that appends to another list of the same class leaves the step as it was.
- **Buys**: [the map runs in bands over a long list](optimizations.md#a-map-that-ends-a-chain-runs-in-bands-over-a-long-list).
- **Falls back**: the chain is one loop at every length.
- **A step and the map's function may stop the program.** Neither shows anything before, so the program stops either way. Of
  two calls that would stop, either may be the one reported, as in
  [any band](optimizations.md#a-walk-given-a-named-function-runs-in-bands).
- **Lives in**: `proofs/chains_leave_their_list` (`WaitingMaps`, and `leaves` for what the steps read), asked by `fused_chains/maps_apart.spite` only for a chain that
  ends in a map given a named function. The study of the program's bodies is made for the first such chain.
- **Checked by**: tests/optimizing/a_map_waits_only_for_steps_nobody_sees.

### What still switches an optimisation off for the whole program

One thing somewhere in a program should cost only what it can reach (mortaro/spite#1144). These still give up
everywhere, each for a reason:

- [A function only one thread runs](#a-function-only-one-thread-runs-counts-plainly): started work nothing joins, and a
  `ForeignCallback` whose function can't be followed. Beside a callback that can be, such a function keeps the lock only
  on counts of [the classes the callback counts](#a-callback-counts-only-the-classes-it-reaches), of unions and of shapes.
- [A copy nothing changes](#a-copy-nothing-changes-is-the-original): a call that waits and is started, since a join
  anywhere may let it run on; and a `===` on a union or a shape, or a `Dictionary` keyed by one, since it may ask
  which object any member is.
- [A text is written only while nothing else holds it](#a-text-is-written-only-while-nothing-else-holds-it): one text
  written while something else may hold it. The same bytes in the program's data answer every read of a literal, so
  one unknown write could change any of them. Only the library and a program that reopens `String` can write so.
- A singleton read in a loop is made before it
  ([optimizations.md](optimizations.md#a-singleton-the-entry-class-makes-is-never-tested-again)): a `dispose_foreign_resources()` of the
  program's own that meets the singleton's class, or calls through a function value or a shape. Making a singleton
  earlier changes the order singletons are let go at exit, which only such a `dispose_foreign_resources()` may see.
- [A class word nothing reads](optimizations.md#a-class-word-nothing-reads-is-left-out): more than 30,000 classes, the
  most the word has room to number.

### Which singletons another thread reaches

- **Status**: built.
- **Rule**: walk the calls from every function the pool can run, and from every function handed to C
  as a `ForeignCallback`, which C may call on a thread of its own (D1137); a reached singleton is made safe, an
  unreached one takes no lock. A reached function that reads or writes an attribute of a singleton of the program
  directly, from another class, reaches that singleton too (D1138).
- **Falls back**: locked.
- **Lives in**: `high_intermediary_representation/waits.spite`, recorded by the high pass `singleton_locks`.
- **Checked by**: tests/foreign/foreign_callbacks.

### A drop runs on the thread that lets go

- **Status**: built (mortaro/spite#1148).
- **Rule**: an object is let go by whichever thread lets go of it last, and its `dispose_foreign_resources()` runs there. So a function that
  another thread runs also reaches the `dispose_foreign_resources()` of every class whose objects it can let go of
  ([A call runs only the drops it can let go of](#a-call-runs-only-the-drops-it-can-let-go-of)), with everything that
  `dispose_foreign_resources()` reaches. This counts for [which singletons another thread reaches](#which-singletons-another-thread-reaches),
  for [singletons whose locks cross](#singletons-whose-locks-cross-share-one-lock), for
  [a band that would wait for a lock held while it runs](#a-band-never-waits-for-a-lock-held-while-it-runs) and for a
  function that [only reads its singleton](#reading-functions-share-the-lock). A singleton's own `dispose_foreign_resources()` runs at the
  end of the program and counts for none of them.
- **Buys**: before it, a singleton that a second thread changed only through a `dispose_foreign_resources()` took no lock, and changes were
  lost.
- **Falls back**: a function that lets go of a value whose class can't be followed reaches every `dispose_foreign_resources()`, so a
  singleton may take a lock it does not need.
- **Lives in**: `high_intermediary_representation/waits.spite` (`drops_run_in`), which asks `held_drops.spite` through
  the assignments the pass `call_assignments` leaves.
- **Checked by**: tests/optimizing/singletons_crossed_through_a_value_or_a_type_share_a_lock.

### An attribute that only holds an item is never read before its write

- **Status**: built (D1062; for objects that are no singletons mortaro/spite#106).
- **Rule**: the default of [an attribute that only holds an item of its holder's
  list](optimizations.md#an-attribute-that-only-holds-an-item-of-its-holders-list-is-not-counted) is left out when no read can come first. A
  read comes after a write when the write, or a call of a function that always writes it, stands before it in its block or in one around
  it, on the same object. The object is `this`, or a local that is given a value once: `desk.take(0)` covers `desk.open`, and not
  `other.open`. A read of `this` that stands before every write is covered when each call of its function is, seen from the object it is
  called on. There is only one object of a singleton, so any write of it counts.
- **Falls back**: the attribute is counted and its default is made. So it is for an object read any other way (`desks[0].open`,
  `room.desk.open`, an answer), for a function taken as a value or reached through a `type`, and for a constructor or a default that reads it.
- **Lives in**: `high_optimization_passes/lent_attributes` (`is_never_read_unwritten`).
- **Checked by**: tests/memory/a_desk_lends_its_open_page, tests/memory/a_copied_desk_keeps_its_open_page,
  tests/memory/an_attribute_its_list_lets_go_of_is_counted.

### Another list's items may be replaced

- **Status**: built (mortaro/spite#106).
- **Rule**: [an attribute that only holds an item of its holder's
  list](optimizations.md#an-attribute-that-only-holds-an-item-of-its-holders-list-is-not-counted) needs that one list to keep the item. A
  call that may let an item go (`remove_at`, `clear`, `pages[index] = page`) only matters on a list that can be the same one, by the groups of
  [Two lists that never meet are told apart](#two-lists-that-never-meet-are-told-apart). With `drafts.remove_at(0)` somewhere in the program,
  `desk.open` stays uncounted as long as `drafts` and `desk.pages` can never be one list.
- **How**: every call on a list, and every function of a list taken as a value, is noted with the value it is called on. A list's own function counts as letting go when it, or one it
  calls on its own list, writes or forgets an item. The groups are worked out only for an attribute that nothing else refuses.
- **Falls back**: the attribute is counted. So it is when the list leaves the compiler's sight, when it may be the one that is changed, and when a function of the list class
  changes the items of another list than its own.
- **Lives in**: `high_optimization_passes/lent_attributes/replaced_items.spite`.
- **Checked by**: tests/memory/a_desk_beside_a_list_that_shrinks_lends_its_page,
  tests/memory/a_list_that_shrinks_under_another_name_counts_its_open_page.

### An item replaced right before the attribute is given one

- **Status**: built (mortaro/spite#106).
- **Rule**: `pages[index] = page` lets the old item go, and the attribute may still point at it. That doesn't matter when the next thing the function does is
  `open = pages[index]` on the same object: nothing reads `open` in between, and giving it an item releases nothing. Only the
  `crash pages[index]` that proves the item may stand between the two.
- **Falls back**: the attribute is counted: when anything else stands between, when `pages` didn't begin as a list of its own in each object (`shelf.pages` is
  one list for two desks, and only one of them is given the new page), and when the list tells somebody of its changes, since that code would run in between.
- **Lives in**: `high_optimization_passes/lent_attributes/given_next.spite`, asked by `replaced_items.spite` (`gives_an_item_again`).
- **Checked by**: tests/memory/a_page_replaced_and_opened_at_once_is_not_counted,
  tests/memory/two_desks_that_share_a_list_keep_their_open_page.

### Items a list only moves among its slots stay held

- **Status**: built for `reverse` and `swap` (mortaro/spite#106).
- **Rule**: a function of a list that reads two slots into names and then writes each name into one of the same two slots lets no item go,
  however the two slots lie: every item it read is in the list again, and the names held each one while its slot was written. So
  `pages.reverse()` and `pages.swap(0, 1)` leave `desk.open` uncounted. Each block of the function is looked at alone, a loop's body too, and nothing in it
  may assign a name or call anything between the first read and the last write.
- **Falls back**: the function counts as letting go, as [another list's items may be replaced](#another-lists-items-may-be-replaced) says. So do
  `insert` and `prepend`: they move every item one slot up and write the new one into the slot that is free then, which lets nothing go, but one block alone
  doesn't show it. `remove_at` does let an item go, so it can't be made safe: after `desk.take(1)` and `desk.pages.remove_at(1)`, an uncounted
  `desk.open` would point at a page that is freed, and `desk.open.words` would read freed memory.
  With three slots or more, two names may stand for one slot, and an item could be written over twice, so such a function counts as letting go.
- **Lives in**: `high_optimization_passes/lent_attributes/moved_items.spite`, asked by the pass for each call that writes an item.
- **Checked by**: tests/memory/a_desk_that_turns_its_pages_lends_its_page.

### No other thread touches a singleton

- **Status**: built, by the order of the passes (mortaro/spite#198).
- **Rule**: a singleton that a `ForeignCallback` can reach on another thread takes a lock. `passed_constants` runs
  before `singleton_locks`, and takes out the functions only a branch that never runs calls, so a callback made in
  such a branch is not there to reach anything. No second walk is needed.
- **Buys**: no lock for a singleton whose callback stands behind a setting, a count or a text that never lets it run.
- **Missing**: a branch [`passed_constants`](#a-parameter-every-call-passes-the-same-constant-is-that-constant)
  can't decide.
- **Falls back**: the singleton takes its lock.
- **Checked by**: tests/optimizing/a_singleton_whose_callback_is_never_made_takes_no_lock.

### Read-only and atomic singletons

- **Status**: built.
- **Rule**: a singleton nothing changes after it is made takes no lock; one whose changing attributes are numbers
  touched once per function, outside loops, is atomic. In a singleton that keeps its lock, a whole number or `Boolean`
  attribute that each of its functions writes at most once, outside loops, not again through another of its
  functions and not beside a call through a function value or a `type`, is atomic on its own: it is never seen half
  changed, so a read of it from another class takes no lock.
- **Buys**: no lock for the singleton, or for each read of an attribute atomic on its own from another class.
- **Falls back**: the whole singleton takes its lock; a write from another class to an attribute atomic on its own
  still takes it, around the whole statement.
- **Lives in**: `high_intermediary_representation/singleton_forms.spite` and `waits.spite`, recorded by the high pass
  `singleton_locks`; the attributes atomic on their own by the proof `proofs/lone_atomic_attributes`, registered among
  the high passes right after `singleton_locks` (`HighProgram.lone_atomic_attributes`), read by the lowering
  (`singletons.spite`, `reads_under_the_lock`). Not in the inspectable builds.
- **Checked by**: tests/singletons/singleton_forms, tests/singletons/singleton_lock_calls, tests/markup/lone_atomic_counter,
  tests/singletons/steady_singleton_reads (output only).

### A pass that reads what another pass writes runs in order

- **Status**: built for loops over a list's positions (mortaro/spite#1308).
- **Rule**: the walk at run time finds an object two items hold, by its count. It can't find an object a pass
  reaches without its own item: through the walked list itself (`members[0].part.amount`), through a back reference,
  which holds no count, or through a name declared before the loop, which may borrow its object. So
  when the passes write an attribute or a list's items through their item (`Part.amount`), and also read that
  same attribute or those items through something shared, the loop runs in order if a pass reads a shared value
  that could be an element, or reads through such a back reference or name to a class an item reaches. An
  attribute the passes only read, or only write, never puts a loop in order by this rule.
  A loop [proven on its item alone](#a-pass-that-writes-only-its-item-asks-only-for-the-item) doesn't need the rule: what its passes
  write is an attribute of the item, and reading that of another object takes a value that could be an element, which
  that proof refuses.
- **Falls back**: the loop runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`reads_what_another_writes`), asked by
  `position_loops.spite`.
- **Checked by**: tests/markup/a_pass_reading_what_another_writes_runs_in_order, tests/programs/band_passes_of_linked_items,
  tests/optimizing/an_ordered_loop_names_what_another_pass_writes.

### A pass that may change how long its own list is asks the count

- **Status**: built for loops over a list's positions and for `each_step()` (mortaro/spite#1317, D5230).
- **Rule**: `while index < steps.count` ends where the list ends at that moment, also when a pass made it longer or
  shorter. A loop whose passes append to the list they walk by its own name never runs in bands. When they may reach
  that list through something else (`frog.pond.frogs.append(other)`, a name that may hold the same list, an attribute
  the list is read through), the walk at run time decides as always: the objects they share put the loop in order,
  and running in order asks the count before every pass, exactly as the loop is written. The counter keeps the place
  where the loop stopped, and a counter that starts past the end stays there. An item measured before the bands are chosen is no exception: the length is read again after
  it.
- **Costs**: one read of the count per pass, only in such loops. A loop whose passes can't write a list of the walked
  class reads the length once.
- **Lives in**: `high_optimization_passes/banded_loops/position_loops.spite` (`may_change_how_long`,
  `leave_where_it_stopped`), `banded_loops/places.spite` (`is_reached_through`).
- **Checked by**: tests/loops/a_loop_reaches_what_its_passes_add, tests/lists/a_loop_over_a_list_its_passes_change,
  tests/classes/a_walk_ends_where_its_list_ends.

### A pass that writes its own object first gets a copy per band

- **Status**: built for loops over a list's positions (mortaro/spite#788, D4902).
- **Rule**: a pass may write attributes of the object whose function holds the loop (its own object, not a
  singleton) when every attribute it writes there is written before it is read on every path through a pass,
  following calls on the same object. When the loop splits into bands, each band works on a copy of the object: a
  copy is made once before the split, each band copies it again and runs its passes on that copy, and the band that
  runs the list's last position writes the attributes back into the object, so after the loop the object holds what
  the last pass left there. A loop that runs as one band (a short list, or a guarded singleton not yet made) runs its
  passes on the object itself and makes no copy, so a short loop called often costs what the loop as written costs.
  An attribute a pass may leave unwritten is allowed only when
  [the passes alone read it](#what-a-pass-may-leave-unwritten-is-read-only-by-the-passes).
  What the right side of an `and` or an `or` writes counts as unwritten: a pass may never come to it.
  The own object is not handed on (passed, kept, compared or answered), the attributes it writes are read only
  through it, and neither its class nor what those attributes hold has a `dispose_foreign_resources` that does work, so the copies are
  told apart from the object by nothing the program does. A number attribute nothing writes is handed to the
  copy only where it keeps a slot, and that is no write of it: the copy holds what its default gives every object
  ([an attribute nothing writes](#an-attribute-nothing-writes-is-read-as-its-default)).
- **Buys**: bands for passes that keep per-item working state in their own object, such as a proof's per-function
  `ranges`, `declared` and `proving`.
- **Missing**: objects other than the loop's own; attributes read after the loop that a pass may leave unwritten (each
  band would note whether it wrote, and the last writer in the list's order would copy back).
- **Falls back**: the band refuses the pass, which runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`write_its_own`,
  `check_the_own_copy`), `owned/own_copy_order.spite`, `owned/late_readers.spite`, `owned/written.spite`,
  `banded_loops/own_copies.spite`, `banded_loops/position_loops.spite` (`claim_the_chunks`, `driver`).
- **Checked by**: tests/optimizing/band_own_object_copied, tests/optimizing/band_own_object_read_first_runs_in_order,
  tests/optimizing/band_own_object_keeps_a_number_nothing_writes, tests/numbers/band_own_object_reads_its_named_numbers
  and its twin in development, tests/loops/a_loop_in_bands_keeps_what_some_passes_write and its twin in development,
  tests/loops/a_loop_in_bands_keeps_what_is_written_behind_an_and.

### What a type reaches is asked in one place

- **Status**: built (mortaro/spite#1323).
- **Rule**: a call or a read through a `type` runs, in each class that fills it, the function of the member's name, its
  getter, or the function that turns its answer into the member's type; a write runs the class's setter. A study that
  follows a `type` asks `ProgramModel.functions_filling` and `ProgramModel.setters_filling` for them, or
  `AccessorNames.names_filling` where it only needs the names, and never puts such a key together itself: one that
  forgets the getter takes a waiting read for a plain one, or drops a function a `type` still reaches.
- **Lives in**: `model/program_model.spite`, `model/accessor_names.spite`; asked by `waits.spite`,
  `building/frame/mentions.spite`, `building/frame/accesses.spite`, the proof `no_thread_counts`, the passes
  `constant_texts`, `split_classes` and every one that asks `high_optimization_passes/references.spite`, and
  `lowering/unreached_holders.spite`.
- **Checked by**: tests/templates/a_waiting_function_behind_a_type_gives_way, tests/getters/a_waiting_setter_behind_a_type_gives_way and
  their twins in development, tests/getters/a_getter_a_type_still_reaches_is_kept.

### What a pass may leave unwritten is read only by the passes

- **Status**: built for loops over a list's positions (mortaro/spite#1320).
- **Rule**: when a pass writes an attribute of its own object only on some paths, the band with the list's last position
  holds the loop's last value only if one of its own passes wrote it. So such an attribute gets a copy per band only
  when every read of it in the program is one the passes make, and those read only what they wrote themselves. A
  function counts as the passes' only when each of its calls is in the loop or in another such function, and nothing
  else can enter it: no call on another object, no function value kept anywhere, no `type` whose member it fills, no
  wrapper, no constructor. A function handed to a walk over a list, a dictionary or a range (which a counting `while`
  is) is called there and nowhere later, so that counts as a call where it stands. Every other read counts as one after the loop, wherever it stands: beside the loop, in
  another function, on another object, through a `type`, in a walk over the attributes, in a second loop. Whether the
  reader writes the attribute first isn't asked, since the loop may run between that write and the read.
- **Buys**: bands for passes that write their working state only when an item needs it, as a proof that skips some
  functions does.
- **Missing**: a reader that always writes the attribute first and never reaches the loop.
- **Falls back**: the loop runs in order.
- **How**: which functions name which classes is read once from the whole program, then kept up to date with the
  functions the pass changes or adds (`owned/mentioning_functions.spite`), so a question about one class walks only
  the functions that name it, and those that call through a `type`, which may reach any class.
- **Lives in**: `high_optimization_passes/banded_loops/owned/late_readers.spite` and `owned/mentions.spite`.
  What the program reads and calls of a class is gathered once and kept until a loop changes the program
  (`Writes.mentions_of`), since many loops ask it of the same class.
- **Checked by**: tests/loops/a_loop_in_bands_keeps_what_some_passes_write and its twin in development,
  tests/loops/a_loop_in_bands_keeps_what_is_written_behind_an_and;
  tests/optimizing/band_own_object_copied keeps its bands.

### A shape is a call to each class that fills it

- **Status**: built for the band proof (mortaro/spite#860 box 3, train nr6, D4882).
- **Rule**: the program is whole, so every class that fills a shape is known (`ProgramModel.fillers_of`, the list the
  lowering dispatches over). A call through a shape is studied as a call of that member on each filling class, with
  the receiver's and the arguments' origins, and its answer joins theirs; a class that fills the member with an
  attribute is a read of that attribute on the receiver. When the pass made the receiver, only the classes the pass
  itself turns into a shape can stand there, so no other class is studied (`owned/shaped_classes.spite`,
  mortaro/spite#1314). An own attribute counts too: a pass that may read it before writing it is refused. It is refused when no class fills the shape, a class fills it
  with a function the compiler supplies, or an attribute fills a member that is handed arguments. Turning an object the pass made
  into a shape keeps it the pass's own (`into_shape` of a fresh object is fresh), and so does turning a number, a
  Boolean or an enum value into one, as a text does with a value that may be null: nothing else holds it. An object the
  pass did not make is refused when it becomes a shape, since its shape may reach what the bands share.
- **Buys**: bands for passes whose objects hold a shape chosen when they are made, such as a `LoweredProgram`'s
  `header`, `rescue` and `check_pointing`, which are picked once (D4531) and the low passes read per function.
- **Missing**: a shape value the pass did not make; a member a function the compiler supplies fills.
- **Falls back**: the pass runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`origin_of_a_shape_call`,
  `origin_of_a_shaped_object`).
- **Checked by**: tests/optimizing/band_passes_call_through_a_shape, tests/optimizing/bands_show_numbers_that_may_be_missing,
  tests/optimizing/bands_hold_beside_another_class_that_fills_their_shape.

### A pass calls each function a value may hold

- **Status**: built for the band proof (mortaro/spite#1299 box 3).
- **Rule**: a call of a function value that no binding of the pass names, such as `step(number)` where `step` is an
  attribute the item holds, is studied as a call of every function that
  [flows into it](#a-call-through-a-function-value-reaches-what-flows-into-it), and its answer joins theirs. The object
  a function value was taken from is not known at the call, so each function is studied on an object other passes may
  reach: it may read it, and a write to it keeps the loop in order. So nothing is written through a function value, and
  the check before the bands never walks into one the item holds. The flow is worked out once for the banding of a
  program, and only when a pass calls such a value (`owned/reached_values.spite`).
- **Buys**: bands for passes whose items hold a function chosen when they are made.
- **Missing**: a function value read from a local the pass did not bind.
- **Falls back**: when something flows into the value that the compiler cannot follow (a parameter of a function handed
  to C, say) or one of its functions has no body, the pass runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`origin_of_a_reached_call`),
  `owned/reached_values.spite`.
- **Checked by**: tests/optimizing/a_pass_calls_each_function_a_value_may_hold.

### Calls a proof follows only because a class exists

Asked in mortaro/spite#1314. A call by name is followed because the pass makes it. These are followed because some class of the program could stand there:

| Where | What it follows | With one more class in the program |
|---|---|---|
| a `notify` of an object the pass made | [nothing](#an-observer-the-pass-made-tells-no-one) | the loop keeps its bands |
| a call through a shape the pass made | [the classes the pass turns into a shape](#a-shape-is-a-call-to-each-class-that-fills-it) | the loop keeps its bands |
| a call through a shape the pass was handed | every class that fills the shape | it runs in order if one of them prints or writes what is shared |
| a call through a shape in what waits for the join | nothing: the loop runs in order, whichever classes there are | nothing changes |

The third is left. Its smallest program is a `Scorer` with `var weighing: Weighing = Halved()`, whose loop appends
`weighing.weight(number)` to a list of its own, beside a class `Loud` that prints in `weight` and is held as a `Weighing` somewhere
else. To repair it, a proof has to note which classes each attribute of a shape is given. A loop that writes its items runs
in order there without `Loud` as well, since the shape could be another pass's item.

### An observer the pass made tells no one

- **Status**: built for the band proof (mortaro/spite#1314).
- **Proves**: a `notify` the passes call on an observer of an object they made (a `List`, a `Dictionary`) runs no
  subscriber: nothing outside the pass has seen the object yet, and a pass that subscribes or unsubscribes anything
  runs in order.
- **Rule**: a call of the library `Observer`'s `notify` whose receiver the pass made (fresh, and only fresh) is
  studied as a call that does nothing; a call of its `subscribe` or `unsubscribe` gives up. `_is_bound_to_a_freed_object`,
  which only asks about the function it is handed, is a read.
- **Buys**: a loop that makes texts keeps its bands in a program that subscribes to a list or a dictionary of texts
  anywhere. Making a text makes the `String`'s tables (`irregulars`, `uncountables`) where the proof looks, and once any
  program subscribes to a `Dictionary<String, String>` or a `List<String>`, those fills call `notify`.
- **Handed out**: an object the pass made may leave it while the pass runs: appended to a list it made, stored in an
  item it alone writes, or handed to a singleton's function. The rule still holds after that. A thread that subscribes
  to the object before the join writes the object's observer while the pass may still write to the object, with no lock
  between them (the object is no singleton, and a singleton's lock taken to hand it over is let go before the pass
  goes on). The plain loop has the same unsynchronised meeting, so bands add none. Within the pass, a subscription
  from the bands themselves gives the band up. A subscriber added after the join is told about every change from then
  on, as in a plain loop.
- **Falls back**: an observer the pass did not make is studied as before; a subscriber the proof cannot name runs the
  loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`tells_no_one`, `is_an_observers`, `supplied`).
- **Checked by**: tests/optimizing/a_subscriber_to_texts_leaves_a_loop_making_texts_its_bands,
  a_list_a_band_made_and_handed_on_tells_its_later_subscriber,
  band_asking_who_came_first_runs_in_order, band_beside_a_function_named_like_a_supplied_one (development builds keep
  their observers, so both met it).

### A singleton that remembers answers is read under its lock

- **Status**: built for the band proof (mortaro/spite#788, D4909), the lock form.
- **Rule**: a pass may call a function of a singleton that remembers answers: one with a cache, a dictionary
  attribute that only the singleton's own functions make and use, and only by key (`get_at`, `set_at`, `contains`,
  each given a parameter of the function it is in), whose answers
  [depend on their key alone](#a-remembered-answer-depends-on-its-key-alone). The function, through what it calls, is
  studied as a pass on a fresh object whose caches are fresh and whose other attributes are shared: it may write the singleton's
  attributes, its caches and what it makes, and read files; it may not write what a cache already held or anything
  else. What it reads of shared objects on the way counts as read by the pass: a loop whose passes write such a place, or append to
  such a list, runs in order, since the answer then depends on how far the loop is. So does a loop with a call that waits for the join
  and changes a singleton it reads. Every other attribute it writes is written before it is read by whatever calls the singleton from outside, so
  no call sees what another left. The pass hands it nothing of its own that can change: each argument is a number,
  shared, or a text the pass made (a text never changes, and the singleton may keep it as a key, so its class is
  counted as one other threads hold). A singleton the function makes for itself (the system's, reached when it reads
  a file) is guarded as one the pass makes: the loop runs in bands only once it exists. The answer for a key is then
  the same whichever band asks first, and the bands reach the singleton, so it takes its lock and two bands never run
  its functions at once.
- **Buys**: bands for passes that ask a memo, as the compiler's lookups do.
- **Missing**: a copy of the cache per band when it holds only plain values (no lock); a miss whose work has effects
  outside the singleton, such as the content cache's notes (D4909 notes the limit: logged in-order replay would put
  such a miss's effects where running in order puts them only when the miss lands in the same pass).
- **Falls back**: the call is studied as any other, so a write into the singleton refuses the band.
- **Lives in**: `high_optimization_passes/banded_loops/owned/memo_singletons.spite`, `owned/writes.spite`
  (`is_a_memo_call`, `give_up_on_a_write_a_memo_reads`), `owned/memo_reads.spite`, `owned/own_copy_life.spite`.
- **Checked by**: tests/optimizing/band_passes_ask_a_memo_and_read_files, tests/optimizing/a_loop_never_writes_what_its_memo_reads,
  tests/singletons/a_singleton_that_remembers_reads_an_item_the_passes_write,
  tests/singletons/a_singleton_that_remembers_asks_one_that_reads_what_the_passes_write,
  tests/singletons/a_singleton_that_remembers_reads_one_a_waiting_call_changes,
  tests/singletons/a_remembering_singleton_keeps_its_lock_beside_a_fallback (the copies of a function that write a failing
  `fallback` down for the join take the same lock the function takes).

### A remembered answer depends on its key alone

- **Status**: built for the band proof (mortaro/spite#788).
- **Rule**: bands ask a cache in an order that changes from run to run, so a cache is one only when no answer tells who
  asked first. One function answers from it: one of its parameters is the key of every use, and only it may
  call the other functions that use the cache, handing the key on unchanged; none of them assigns the key again, is
  taken as a value or is called through a shape, and nothing makes the cache again once its class has its defaults. So
  everything that function works out follows from the key. The first thing it does with the cache is to look the key up
  and answer what it finds, storing nothing on that path. After that check, an answer given once something may have
  been stored is what the cache holds, or the local just stored in it, so the first asker hears what every later one
  does.
  Its other parameters must follow from the key: at every call in the program each is the same arithmetic on the key
  and written numbers (`area_of(side, side * 2 + 1)`).
- **A list as a cache**: a `List` of values that may be missing, asked by its position, is a cache under the same rule when one
  function uses it. That function may also make room, with `while known.count <= number` around nothing but
  `known.append(null)`, in its own block and before it stores. Any other use of the list's `count` or `append` would tell who
  asked first.
- **Two caches one function fills**: `width_of(number)` and `height_of(number)` each look into a cache of their own, and
  whichever misses calls `measure(number)`, which fills both. So `measure` is called from a function that never looks into
  the other cache. That call is allowed when `measure` is the only function that stores in the cache, only stores in it,
  and always does (in its own block, before any `return`), when its other parameters follow from the key as above, and
  when the caller looked the same key up in another cache of the singleton. Each of the caches is proven this way by itself, so
  `measure` runs once for a key, and both hold the same whoever asked first.
- **Example that must not run in bands**: `first_of(name, number)`, which stores `number` under a new `name`: with one
  thread the first item of each name decides, in bands whichever came first. The same for `is_new(name)`, which answers
  true the first time only, and for a second function that looks into the cache without filling it.
- **Missing**: one function that looks into two caches; two lists one function fills; a list filled beforehand with a number that stands for "not known yet";
  a parameter that follows from the key through a call.
- **Falls back**: the attribute is shared as any other, so the write into it refuses the band.
- **Lives in**: `high_optimization_passes/banded_loops/owned/steady_answers.spite`, `owned/cache_fills.spite`.
- **Checked by**: tests/optimizing/band_asking_who_came_first_runs_in_order, tests/optimizing/band_passes_ask_a_memo_and_read_files,
  tests/optimizing/band_passes_ask_a_list_and_a_cache_of_several_parameters,
  tests/optimizing/band_passes_ask_two_caches_one_function_fills.

### A list the function made is appended to by chunks

- **Status**: built for loops over a list's positions (mortaro/spite#788, D4911).
- **Rule**: a pass may append to a list held by a local of the function around the loop when that local is declared
  once, made there with no arguments and never assigned again, every read of it in the function is the receiver of
  one of the list's own functions other than `subscribe` (so it is never handed anywhere), and every read of it in
  the loop is the receiver of `append`. Nothing but the loop can reach the list, and the loop only appends. An
  append excused this way stands in the loop's own body: a function a pass calls may have a name of its own spelled
  the same, and its append is studied like any other write. Each chunk a band takes appends to a list of its own,
  kept by the chunk's place in a table; after the join the chunks' lists are appended in place order, which is the
  order running in order appends in. A loop run in order (one band,
  chunks of no size) is handed the list itself. A list given as a parameter, or held by a local the function did not
  make, may be appended to the same way when the loop only appends to it and the function never assigns the local;
  then any list of its type the passes read could be it, so every such read must be of a list a pass made, or of a
  place outside the loop (a local, `this` or an attribute of one that no pass writes), and at run time the loop runs
  as one band when one of those places holds the very list it appends to (D4912). A call through a `type` that the
  list fills, or through a function value that may be one of the list's own functions, could read it too, so it keeps the
  loop in order. Such a list may also have a listener, so the loop
  runs in order when the program calls `subscribe` of a list of its type: one who listens hears of each item before the next pass
  (mortaro/spite#2025). A list the function made has none. The check that each object is
  held once, which runs before the tables are made, is not handed the tables.
- **Buys**: bands for loops that gather texts or objects into a list.
- **Missing**: lists held by attributes; appends made by a function the pass calls.
- **Falls back**: the append is studied as any write into a list the pass does not own, and refuses the band.
- **Lives in**: `high_optimization_passes/banded_loops/parted_lists.spite`, `chunked_appends.spite`,
  `same_list_guards.spite`, `owned/writes.spite` (`is_a_parted_append`); the table in `low_intermediary_representation/lowering/chunk_parts.spite`.
- **Checked by**: tests/optimizing/band_passes_append_to_a_list_their_function_made,
  tests/optimizing/band_passes_tell_a_listener_in_order,
  tests/optimizing/an_appended_list_read_in_another_way_keeps_its_loop_in_order,
  tests/optimizing/band_helper_with_a_list_of_the_same_name_runs_in_order (a function the passes call has a parameter with
  the list's name, and it holds a list every pass shares).

### A list an attribute holds is appended to as a local

- **Status**: built for loops over a list's positions (mortaro/spite#1299 box 6).
- **Rule**: a loop whose passes append to a list an attribute of its own object holds (`texts.append(...)` in a
  function of `Meter`) appends to it as to a list it was handed: before the loop, the attribute is read once into a
  local (`band$held0`), and the appends of the loop go to that local, so the bands keep their parts by chunk and join
  them in the order of the items, as [above](#a-list-the-function-made-is-appended-to-by-chunks). It holds when the
  loop reads the attribute only to append to it, assigns it nowhere in its body, the object is not a singleton, and no
  pass writes the attribute, directly, through a function it calls or through its item, which may be that very object
  (`node.texts = List<String>()` in a loop of `Node` over nodes): a pass that replaces the list would append to the new
  one where the local still holds the old.
- **Missing**: an attribute of another object, and a list a function the pass calls appends to.
- **Falls back**: the appends stay as written, and the loop is refused as any loop that appends to a list it does
  not own.
- **Lives in**: `high_optimization_passes/banded_loops/held_lists.spite`, asked by `position_loops.spite`
  (`band_a_loop`).
- **Checked by**: tests/optimizing/a_list_an_attribute_holds_is_appended_to_in_bands.

### A dictionary the passes only write gets its entries from the chunks

- **Status**: built for a dictionary held by a local or a parameter (mortaro/spite#436, D5749).
- **Rule**: a pass may write entries of a dictionary (`sums[item.number] = item.sum`) when
  [the rule for a list it appends to](#a-list-the-function-made-is-appended-to-by-chunks) holds for it: a local of the function
  around the loop that is never assigned again there, and that the loop uses for nothing but writing. Each chunk writes into a
  dictionary of its own; after the join their entries are written into the dictionary, chunk after chunk, each in the order its keys came.
  So the same key twice keeps the value of the later position, and the place its first write gave it: what running in
  order leaves. The keys need not be proven to differ.
- **A dictionary that could be the same one**: one that is given as a parameter, or handed on by the function, is asked about
  like a list that is: the loop runs as one band when another place holds the very same dictionary.
- **Falls back**: the loop runs in order when
  - a pass reads the dictionary, also only its `count`;
  - the dictionary is given as a parameter or handed on, and the program calls `subscribe` of one of that class: the one who listens would hear of two writes to one key once;
  - writing over an entry may run a `dispose_foreign_resources`;
  - the passes do little beside the writes (less than makes a loop worth a band at all), since one thread repeats the writes after the join,
    or a write stands in a loop inside the pass.
- **Buys**: bands for loops that work something out for each item and keep it under the item's key.
- **Costs**: a dictionary for each chunk, and each key is hashed twice: in its chunk, and once more after the join.
- **Missing**: a dictionary held by an attribute; a write made by a function the pass calls.
- **Lives in**: `high_optimization_passes/banded_loops/keyed_writes.spite`, `parted_lists.spite`, `chunked_appends.spite`,
  `owned/writes.spite` (`study_a_keyed_write`).
- **Checked by**: tests/optimizing/band_passes_write_a_dictionary,
  tests/optimizing/band_passes_that_keep_their_dictionary_writes_in_order.

### A call that only changes a singleton waits for the join

- **Status**: built for calls from bands (mortaro/spite#441, D2210, D2211).
- **Rule**: in a pass the band proof studies, a call is written down instead of made when its receiver is a singleton
  made with no arguments, its function answers nothing and is not a constructor, and each of its arguments (at most
  eight) is a text, a number, a `Boolean`, an enum or [an object](#what-a-call-that-waits-for-the-join-is-handed-stays-as-it-was), and everything the function writes, through
  what it calls, is the singleton's own attributes or a list or dictionary of numbers, enums or texts that the singleton
  alone holds: every write of that attribute makes a new one in the singleton's own functions, and every read of it
  there calls a function on it that answers no object but a text (D4907). Such a function is studied as a pass on a
  fresh object with those holdings fresh and the rest shared; a function that writes anything else is not written down,
  so the band studies it in place. A call it makes on another singleton's function that answers nothing (the fallback
  ring writing its trace line to the console, the text turned into the `Printable` it takes) runs when it is replayed,
  and that singleton joins the ones the call may change, so a pass that reads it refuses and a call of the pass on it is
  written down in the same order or refuses (D4913). A pass that reads an attribute of a singleton such a call may
  change, by any path (an attribute, a local, a parameter, a list's item, an object holding it, or a function of the
  singleton), refuses the band (D4906): the singletons a call may change are its own and every one its function and what
  it calls name, and all of them when it calls through a shape or a function value. So nothing a band runs reads what
  such a call changes, and the arguments need no count. The other way round, such a call made after the join would find
  every pass finished: when it reads, through what it calls, an attribute or a list of a class the passes write, the
  loop runs in order. A text never changes and a singleton of the library reaches no object of the program, so a
  `fallback` costs no loop its bands. A band chunk's calls are replayed in the order of the list's
  positions after the join, so the singleton sees the calls in the order running in order makes them. A `fallback` is such a call as
  well, on the fallback ring. The band calls copies of the functions it reaches (`<key>$logged`), and only the copies
  write the call down; every function a band can reach the call from is copied, reading the lowered calls, with a call
  through a function value taken to reach every function made a value, whose value made in a copy names the copy. Code
  outside bands is lowered as written.
- **Buys**: [bands for passes that take fallbacks](optimizations.md#a-call-that-only-changes-a-singleton-waits-for-the-join),
  and no lock for a singleton only bands reach this way: the walk of [which singletons another thread
  reaches](#which-singletons-another-thread-reaches) stops at such a function from a band, after every other start
  is walked whole.
- **Missing**: calls from overlapped work (they keep the lock); arguments that are
  lists, dictionaries, numbers that may be missing or objects whose end runs a `dispose_foreign_resources`; a singleton split into one per group of attributes its callers use apart (D2210).
- **Costs**: whether a singleton keeps a list to itself is asked of the functions that touch the list, found through one
  reading of the program (`high_intermediary_representation/touching_functions.spite`), not of every function for each list.
- **Falls back**: the band refuses the pass, which runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`is_a_deferred_call`,
  `give_up_on_a_singleton_a_call_changes`, `give_up_on_a_write_a_call_reads`), `owned/deferred_confinement.spite`,
  `owned/deferred_reads.spite`,
  `high_intermediary_representation/waits.spite`
  (`reach_from_a_band`), the lowering (`band_copies.spite`, `deferred_writing.spite`).
- **Checked by**: tests/failure/band_fallbacks_replayed, tests/failure/band_fallbacks_traced, tests/optimizing/band_singleton_calls_replayed,
  tests/optimizing/band_deferred_singleton_read_back_runs_in_order, tests/unused/a_held_back_call_reads_what_earlier_passes_left.

### What a call that waits for the join is handed stays as it was

- **Status**: built (mortaro/spite#1298).
- **Rule**: the log keeps a count of each text and object it is handed until the call is made after the join, so nothing
  it holds is let go of early. A text never changes: appending to one that something else holds makes a new one. An
  object may change between the call and the join, so the loop runs in order when the function reads an attribute,
  or the items of a list class, that a pass writes: on what the pass owns, or on an object the pass made, after it was made. What
  a constructor and the defaults give their own object is not such a write, and an object is not handed on while it is
  being made. An object is a plain one of the program's own classes, whose end runs no `dispose_foreign_resources`. A text or an
  object may also be missing (`String?`): then the log holds nothing for it.
  A function of the library itself, which is written down whatever it reaches, takes only the plain forms: at most two arguments,
  no object and no text but one written in the source. So `console.print("sold {name}")` in a pass keeps the loop in
  order, and what it prints is there when a later pass crashes.
- **Costs**: what the log holds stays until its call is made after the join: a million passes that each hand over a text
  they made hold about 80 MB more than before the loop on Linux, the log's 40 bytes for each call and the text. After the
  join it is let go and used again: three more such loops keep the program within 16 MB of where the first three left it.
- **Falls back**: the loop in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/writes.spite` (`is_a_handed_object`,
  `give_up_on_a_write_a_call_reads`), `lowering/deferred_writing.spite` (`keep_what_the_log_holds`).
- **Checked by**: tests/optimizing/a_held_back_call_takes_texts_objects_and_more_arguments,
  tests/optimizing/a_held_back_call_takes_decimals_and_missing_texts,
  tests/optimizing/a_text_grown_after_a_held_back_call_keeps_its_letters, tests/constructors/a_pass_that_prints_what_it_made_prints_it_before_a_crash,
  tests/optimizing/a_held_back_call_lets_go_of_what_it_held_after_the_join.

### A call that meets the passes does not wait for the join

- **Status**: built (mortaro/spite#1317, mortaro/spite#1322).
- **Rule**: a call is written down for after the join only when it is proven to change nothing a pass reads or writes, through
  every call it makes; what the proof doesn't know counts as a change, and the loop runs in order, as written. As written,
  the next pass sees the change; written down, it would come after the last one. What such a call reads is
  [the rule before this one](#a-call-that-only-changes-a-singleton-waits-for-the-join).
  - The walked list: a pass that calls `note_growth(number)`, which appends to the `numbers` the loop walks, or one that
    gives the attribute a new list (`cells = List<Cell>()` under `while index < store.cells.count`). A singleton's function
    that is written down writes only what the singleton alone holds, so its list is the walked one when it's the same attribute. A
    journal that appends to another list of the same type keeps the bands.
  - A function of another singleton it calls: `journal.note(size)` calls `board.raise(size)`, which changes the
    `scale.factor` every pass reads. If that function is written down by the same rule itself, nothing more is asked. If not, every
    attribute it writes and every list or dictionary it changes is compared with what the passes use, by class and attribute and
    not by object. A call through a type or a function value, a call into a foreign library, and an object of
    the program handed to a function of the library count as reaching anything.
  - The library's own functions hold no object of the program, so printing and a taken `fallback` always wait.
- **Falls back**: the loop runs in order.
- **Lives in**: `high_optimization_passes/banded_loops/owned/held_back_changes.spite`, asked in `position_loops.spite`.
- **Checked by**: tests/templates/a_held_back_call_and_the_walked_list, tests/optimizing/a_held_back_call_that_meets_the_passes.

### A function that touches no changing state takes no lock

- **Status**: partly built.
- **Rule**: a function that reads or writes no changing attribute, and calls nothing that does, runs unlocked; a
  call from a locked function to another of the same singleton goes to its unlocked body.
  A read of a number, `Boolean` or enum attribute of its own that nothing assigns after the singleton is made is no
  touch: it holds the same value for the rest of the program.
- **Falls back**: the lock. A lock that would wait forever is still judged by the
  attributes a function names, so a function naming an attribute nothing changes is
  refused there as before.
- **Lives in**: `high_intermediary_representation/waits.spite` (`touch_what_reads_a_changing_attribute`),
  `function_lowering.spite` (`is_locked_here`), `calls.spite` (`lower_call`).
- **Checked by**: tests/singletons/singleton_function_values, tests/singletons/steady_singleton_reads
  (output only).

### A call under a lock its caller holds takes none

- **Status**: built (mortaro/spite#199).
- **Rule**: a function that takes its singleton's lock holds it until it answers. So a call from it to another locked
  function of the same singleton goes to a copy of that function that takes no lock (`<key>$unguarded`), and the same holds
  for the calls in that copy. The lock is one word per class, and a singleton is one object, so the lock the caller holds
  is the one the called function would have asked for.
- **Falls back**: the lock, taken again by its owner, which only counts how often it has it. That is so for a called function that
  may wait, in a function that can be resumed, and in a copy made for a band.
  A copy for a band is lowered again from the function, so it calls the version with the lock where the function calls the one
  without. `band_copies.spite` (`copy_a_called`) therefore copies both.
- **What it costs**: a function that is called both from outside and from a locked function is written twice. The copy with
  the lock is left out when nothing else calls it.
- **Lives in**: `calls.spite` (`is_under_its_own_lock`).
- **Checked by**: tests/singletons/a_held_lock_is_not_taken_again.

### Threads that wait for each other forever stop the program

- **Status**: built (#1130) for circles that hold at least one singleton's lock: a thread waits for a lock whose
  holder waits for another lock or for work that a thread of the circle runs. A circle of joins alone can't be
  written: a thread joins only work it started itself, and work that is started always gets a thread, one that is idle
  or a new one, so joins alone make a tree.
- **Proves**: a program whose threads can never go on ends with a crash report instead of hanging, and a wait that
  does end is never taken for one.
- **Rule**: every wait is written down when it starts: a thread that has spun for a lock 65,536 times notes the
  lock, a thread that sleeps at a join notes the work, each with a new number for that wait, and a worker writes its
  thread into the work it takes (one store per piece of work, the only cost a program that never waits pays). At each
  further 65,536 spins the spinning thread follows its lock's holder, what that thread waits for, and so on; when the
  chain comes back to a thread it has met, it keeps the chain's numbers. The same chain met four checks in a row
  stops the program: no thread on it moved in between, since any that left its wait and came back has a new number,
  and one that left it has no wait noted. A chain that reaches a free lock, finished work, work not yet taken or a
  thread that is running ends the check, so a long wait that ends is never a circle.
  A thread gives its place among the noted waits back when its wait ends, so the places are for the threads that wait
  at one moment, however many waited before.
- **Falls back**: while 256 threads wait, a further one notes nothing. It asks for a place again at its next check when
  it waits for a lock; at a join it is not watched.
- **Lives in**: `low_intermediary_representation/lowering/wait_watch_writing.spite` (`_waits_lock`,
  `_waits_work`, `_waits_left`), `singletons.spite` (`watch_the_wait`), `pool_writing.spite` (the worker's note,
  the join).
- **Missing**: a wait inside C is not seen: a thread that holds a singleton while a C call waits for a thread C
  started, which wants that singleton, waits forever unreported, since the watch counts a thread inside C as running.
- **Checked by**: tests/optimizing/a_long_wait_for_a_singleton_that_ends_is_no_hang (a wait of many checks that ends, and the one store per
  piece of work), tests/singletons/singletons_crossed_beside_started_work_stop_with_a_report (two singletons whose locks cross, one of
  which starts work while it holds its lock, so that [they can't share one](#singletons-whose-locks-cross-share-one-lock)),
  tests/singletons/singletons_crossed_beside_started_work_share_a_lock_in_development (the same program in a development build, which
  starts no such work: they share a lock and nothing waits forever),
  tests/programs/a_circle_is_found_after_many_threads_waited (300 threads waited before the two that cross),
  tests/singletons/crossed_singletons_stop_with_a_report (two such singletons, crossed by a thread the system started).

### Singletons whose locks cross share one lock

- **Status**: built (#1148).
- **Proves**: two threads never wait for each other forever over the locks of singletons the program never wrote a
  lock for: when a locked function of one singleton, holding its lock, can take the lock of another, and a locked
  function of that one can take the first's, directly or through more of them, they are one circle and every
  singleton of it takes one lock, the lock of the first of them by name. A thread holding it holds them all, so no
  order between them is left to get wrong, and a thread that takes it again, through any of them, only goes deeper,
  as it does for one singleton.
- **Rule**: for each locked singleton, the compiler walks every function its locked functions reach while they hold
  its lock, through calls, function values, the `dispose_foreign_resources()` calls of what they let go of and attribute writes and reads of other
  singletons, and stops at a locked function of another singleton, which it notes. Singletons that reach each other through those notes are a circle.
  A lock that a started call [keeps between its steps](optimizations.md#a-call-keeps-its-singletons-lock-between-its-steps) can be held
  while the thread asks for any other, so such a singleton reaches them all.
  Only singletons that are locked share: one reached by one thread only has no lock, so a program with one thread
  and no callbacks pays nothing, and a program without a circle keeps one lock per singleton. A circle's singletons
  never share their lock with readers ([below](#reading-functions-share-the-lock)), since a thread reading one of
  them could not then take another to write.
- **Falls back**: a singleton whose locked functions, while holding its lock, wait for work the program started
  (a join) keeps a lock of its own: a lock shared with what that work runs would never be let go. Work started and
  not waited for is no danger, and neither is a loop run in bands: a band whose passes reach a locked function
  runs in order ([above](#a-band-never-waits-for-a-lock-held-while-it-runs)), so no other thread waits for the lock
  its holder keeps. Work a thread joins is quiet, so it takes no lock, and a circle through it is stopped by
  [the watch](#threads-that-wait-for-each-other-forever-stop-the-program).
- **Lives in**: `high_intermediary_representation/waits.spite` (`share_the_locks_of_circles`,
  `locked_while_holding`, `lock_owner_of`), `low_intermediary_representation/lowering/singletons.spite`
  (`lock_label_of`).
- **Checked by**: tests/classes/singletons_crossed_by_another_thread_share_a_lock,
  singletons_crossed_while_one_runs_bands_share_a_lock (one of the two runs a map in bands while it holds its lock),
  singletons_crossed_through_a_value_or_a_type_share_a_lock.

### Reading functions share the lock

- **Status**: partly built (D988): only for a counted loop that holds the lock.
- **Rule**: neither the loop, its condition included, nor anything it calls or makes writes the singleton's state or
  asks for a lock, a read of a locked attribute from another class included. Taking the lock waits until every reader
  is gone, so a thread that shares it and asks for it waits for itself.
- **Falls back**: the lock alone.
- **Lives in**: `high_intermediary_representation/waits.spite`, `coarse_loops.spite` and `locks_inside_a_share.spite`.
- **Checked by**: tests/singletons/singleton_reads, tests/proofs/a_loop_that_shares_a_lock_never_asks_for_it_again,
  tests/dictionaries/a_loop_whose_condition_fills_a_dictionary_locks_alone, tests/optimizing/a_loop_that_only_reads_shares_its_lock.

### A counted loop takes a singleton's lock once

- **Status**: built.
- **Rule**: a counted `while` that calls only one singleton's functions and plain helpers, and reaches no wait,
  start or other lock, takes the lock once.
- **Falls back**: a lock per call.
- **Lives in**: `high_intermediary_representation/coarse_loops.spite` and `waits.spite`.
- **Checked by**: tests/programs/coarse_locks.

### A band never waits for a lock held while it runs

- **Status**: built (#1121).
- **Proves**: no band spins on a lock whose owner waits at the join for that band.
- **Rule**: a band root's starters are the first functions outside the functions the loop was cut into (its pieces,
  the band's driver among them) on every call path up to it. When every starter is a function of the band's
  singleton that takes its lock for the whole call (not a constructor, not one that reads first and lets the lock
  go), and nothing the band's root reaches assigns an attribute of the singleton, the pieces skip the lock: the starter
  holds it until the join, so every other thread still waits. The pieces may read any attribute, a list or an object
  included: the band proof refuses a pass that writes into an object it does not own, and the functions that fill a
  cache under the lock are calls, which take it and so make the loop run in order.
  A getter of the singleton the pieces call straight (or a getter such a getter calls) runs under the starter's lock
  too: the call goes to the getter's `$unguarded` body when nothing the getter reaches writes what the singleton
  holds, it starts no wait, and the call isn't through a `type`. Any other call to a function of the singleton takes
  the lock, and so orders the loop.
  Any other band whose passes reach a function taking a lock that may be held while the band runs runs in order
  (a function of the locked singleton, or one of another class that uses an attribute of it something assigns after
  it is made, which [takes the lock for that use](#no-attribute-is-read-past-the-lock)):
  the singleton-locks pass makes the root's first statement `bands = 1`, so one band claims every chunk on the
  starter's thread, however the root is called. A lock may be held while the band runs when the functions that take
  it (those of every singleton that [shares it](#singletons-whose-locks-cross-share-one-lock)) reach the band's root, through every call the waits graph knows: functions of other locks, function values by
  what they may reach, and the program's callbacks once a function C calls back is reached. The lock of a started call that
  [keeps it between its steps](optimizations.md#a-call-keeps-its-singletons-lock-between-its-steps) may be held while any band runs. A band root no call
  reaches (its starter unseen) counts every lock as held. A lock no holder of which reaches the root (the one
  `Spite.Asserts` reports a failing `fallback` under, the console's) is walked through, and the locks its functions
  take are judged the same way: a band waits for it at most while another thread finishes a call that never waits
  for the band.
- **Costs**: each function on these walks is read once for all bands (`LockStep`), and a walk goes from number to number.
- **Missing**: a getter that builds a text keeps its lock, since the bytes it writes can't be told from those of a list.
- **Falls back**: the loop runs in order.
- **Lives in**: `high_intermediary_representation/locks_over_bands.spite`, read by `waits.spite`
  (`runs_under_its_starters_lock`) and `low_intermediary_representation/lowering/function_lowering.spite`;
  `high_optimization_passes/singleton_locks/bands_in_order.spite`.
- **Checked by**: tests/optimizing/band_runs_under_the_lock_its_function_holds, band_calling_its_locked_singleton_runs_in_order,
  band_whose_helper_reads_its_held_singleton_runs_in_order, band_noting_in_its_held_singleton_runs_in_order,
  band_under_a_lock_held_further_up_runs_in_order, band_writing_its_locked_singleton_runs_in_order,
  band_asking_a_remembering_singleton_under_a_held_lock, loops_run_in_order_reported (loops whose passes can reach a failing
  `fallback` keep their bands), a_band_calling_the_singleton_it_shares_a_lock_with_runs_in_order, band_reaching_a_held_lock_through_another_lock_runs_in_order (the lock's function
  reaches the band only through another singleton's function),
  band_reading_a_held_singleton_from_outside_runs_in_order (a pass reads the held singleton's attribute from another
  class), band_in_a_fixer_names_who_holds_the_lock (the
  fixer takes the lock, and its loop runs in bands under it), a_band_asks_the_getters_of_its_locked_singleton (a
  getter, a getter that asks another, one with a failing `fallback`, and a function that fills a cache, which orders
  its loop), and each shape a band is made in, inside a locked
  singleton, ending with its answer: band_mapping_with_a_singletons_function_ends,
  band_mapping_a_range_with_a_singletons_function_ends, band_over_positions_writing_its_items_in_a_singleton_ends,
  band_appending_in_a_singleton_ends, band_summing_in_a_singleton_ends.

### A loop that starts no task tests for tasks once

- **Status**: missing. **Falls back**: the task count is tested on every call. **Checked by**: none.

### No attribute is read past the lock

- **Status**: built (D1138, D1254).
- **Rule**: no attribute of a locked singleton is read or written directly from another class, except a lone atomic
  one, without its lock.
- **How**: the lowering takes the singleton's lock (re-entered by the thread that holds it) around a load of a
  locked singleton's attribute from a function of another class, and around the whole statement that assigns one,
  so `tally.total = tally.total + 1` from another class adds once per run. An attribute nothing assigns after the singleton is
  made (outside its constructor and defaults) is read with no lock, since it holds the same value for the rest of
  the program. A counted attribute (an object, a list, a text) read this way is counted before the lock is let go,
  so a write on another thread cannot let it go between the load and the count (D1254).
- **Lives in**: `low_intermediary_representation/lowering/singletons.spite` (`locks_from_outside`), reading
  `waits.spite` (`is_a_locked_class`).
- **Checked by**: tests/singletons/singleton_outside_writes.

### A loop that can never end is an error

- **Status**: built (mortaro/spite#202).
- **Rule**: every `while true` is refused, since a loop states the condition it runs under (D1746, "A condition
  known while compiling is an error"). A loop whose condition nothing in it can change, and that nothing in it can leave,
  is endless too. A loop that calls nothing is told from the text alone ("'while running' never ends: ..."), one that
  calls something once the whole program is built ("once this loop starts, it never ends: ...").
- **A loop that walks away**: `while index < 10` with `index = index - 1` as the only thing that changes `index` never
  comes to its end either, so it is refused in the same two ways (mortaro/spite#1707). Each side of the `<`, `<=`, `>` or `>=`
  is steady, or every write to it in the loop adds or takes away a written number above zero, always in the same direction:
  the one that leads away from the other side. A whole number would stop the program at last, once it no longer fits,
  billions of steps later. It lives in the two `way_to_the_end.spite`, one that reads the text and one that reads the built
  program, and is checked by tests/loops/a_loop_that_walks_away_from_its_end, tests/loops/a_loop_that_calls_and_walks_away and
  tests/loops/loops_that_come_to_their_end.
- **How**: `loops_that_never_end` looks at each `while` of the program's own functions. Its condition may read numbers,
  Booleans and enum values that are locals, parameters or attributes reached from `this` or a local. Then it asks the
  study that follows [what a call may assign](#a-call-keeps-a-proof-it-cannot-change), through function values, `type`s
  and drops: nothing in the loop or in what it calls writes one of them, or an attribute on the way to it.
- **What leaves a loop**: a `return`, `fallback` or `crash` in the loop; a `crash` in a function of the program that the
  loop reaches; a foreign call the program makes itself; and a call of the library that asks the system for anything but
  writing out or reading a clock, since that may wait (a sleep, a read, a connection) or end the program (`exit`). The
  report of a library function's own `crash` is a failure and no way out.
- **When it does not apply**: a step the run decides (`index = index - step`), a side that is also set some other way, and
  a loop with two conditions, one of which may still end it; a condition with a call, a getter, a text or an object in it; a program with a foreign
  callback, which may change an attribute or end the program from another thread; an attribute in a build with a prompt, a
  `--repl-port` or hot reload, since a line typed there may write it. Those loops build as before.
- **What it costs**: the functions that leave, and those that end the program, are each one set of bits, made once
  (`WaysOut.leaves_in`, `ends_in`). A call of a loop asks whether that set and what the call reaches have a function in
  common. Looking every function up again for each call made the compiler's own Linux build take more than 50 minutes
  instead of 20. Counted by tests/compiling/loops_look_the_ways_out_up_once.
- **Lives in**: `decided_conditions.spite` (`note_a_decided_condition`), `validators/tree_rules/unchanged_loop`,
  `proofs/loops_that_never_end`, `ways_out.spite` (`may_leave`),
  and the class of each target (`calls_that_come_back`, `calls_that_end`).
- **Checked by**: tests/loops/spinning_loop, tests/loops/unchanged_loop, tests/loops/a_loop_that_calls_and_never_ends;
  tests/loops/loops_ended_by_what_they_call, tests/loops/a_crash_in_a_called_function_ends_a_loop, tests/loops/parallel_loop_that_leaves, tests/reloading/repl_port_check_point_in_a_spin_loop.

### A write to an object only this function holds must be read

- **Status**: built.
- **Rule**: a write to a local only this function holds, never read after it, is refused
  ([failure.md](../../documentation/failure.md#nothing-fails-silently)). The local holds a constructor's result,
  a copy the compiler or the library makes (a class's own `copy()` or `deep_copy()` is read like any other function, since
  it may hand back what is there), or the answer of a function (its own class's, `this`'s or another object's, through any number of calls) whose
  every `return` is such a result or a local made so that it only reads or writes through; the last whole
  assignment before the write (`made = Tally()`) says what it holds. A write inside a branch of an `if` or a
  `switch` to a local an outer block made is judged the same way, when nothing after it in any block around it
  names the local and nothing from the declaration to the write (the conditions and the other branches included)
  can let the object go. A loop between them is crossed only when the loop names the local just to write it
  (`tally.count = round`, `first = round` for a local read from a list item); any other mention in the loop may be
  its next pass reading the write.
- **Falls back**: not refused for a library class's answer, a loop that reads the local, a class with a `dispose_foreign_resources()`, or an
  attribute whose class writes a setter that does more than store its parameter (`Accessors.writes_its_storage`;
  the setter the compiler writes for every attribute only stores).
- **Lives in**: the proof `proofs/lost_writes`, judging every assignment the builder recorded (a `StatementSite`),
  and `validators/high_intermediary_representation/lost_write`, handed whether anything lets the object go.
- **Checked by**: tests/attributes/lost_writes, tests/conditions/lost_write_in_a_branch, tests/loops/lost_write_in_a_loop,
  tests/loops/lost_item_in_a_loop, tests/attributes/lost_write_answered_elsewhere, tests/attributes/lost_write_after_a_new_object,
  tests/constructors/lost_write_made_by_a_function, tests/attributes/lost_writes_copy_kept, tests/constructors/lost_writes_made_object,
  tests/lists/attribute_list_in_a_local, tests/proofs/memory_replaced_depth_5 (an item answered through five calls);
  tests/unused/lost_writes_read_later keeps writes that are read, tests/templates/an_own_copy_that_hands_back_the_object_is_used writes
  through a class's own `copy()`.

### A name read from a list, assigned and never read, is an error

- **Status**: built.
- **Rule**: a local read from a list item, then assigned as its last mention, is refused: the list still holds the
  old item ([memory.md](../../documentation/memory.md#a-name-read-from-a-list-names-the-item-until-you-assign-it)).
- **Lives in**: the proof `proofs/lost_writes` (`check_a_replaced_item`), and
  `validators/high_intermediary_representation/lost_write`, handed whether the local still holds the item.
- **Checked by**: tests/programs/replaced_items, tests/conditions/memory_replaced_branch,
  tests/proofs/memory_replaced_answered, tests/proofs/memory_replaced_unwritten; tests/proofs/memory_replaced_allowed.

### Which calls suspend work the compiler starts

- **Status**: built.
- **Rule**: a function the compiler starts as a state machine (a wait in a frame, reads in a row) that can wait, and
  every waiting function it calls, gets a resumable copy.
- **Falls back**: a wait the study does not see as such runs the event loop in place.
- **Lives in**: `high_intermediary_representation/waits.spite`, `lowering/machine_writing.spite`.
- **Checked by**: tests/programs/frame_waits, tests/optimizing/frame_waits_kept.

### A wait in a frame is started

- **Status**: built.
- **Rule**: in a loop that sleeps, a call with no arguments and no answer that can wait is started as a
  state machine of the compiler's own, unless either side writes back a value read before a wait
  ([concurrency.md](../../documentation/concurrency.md#a-wait-in-a-frame-does-not-hold-the-frame)). The study
  leaves out every function only a constant no call passes would reach
  ([above](#a-parameter-every-call-passes-the-same-constant-is-that-constant)), in every build, so a Linux program's
  `"kernel"` opens no loader that reads a file and waits. The builder starts it once reflection is filled and every
  function it needs is built; it studies decided copies and leaves the bodies as built.
- **Falls back**: it waits where it is written.
- **Lives in**: `high_intermediary_representation/building/frame/starts.spite`.
- **Checked by**: tests/programs/frame_waits, tests/optimizing/frame_waits_kept, tests/attributes/state_machine_keeps_written_order on Linux.

### A started call holds the frame while its bands run

- **Status**: built (mortaro/spite#1472).
- **Rule**: a frame loop's started call pauses only at what waits: a sleep, a file, a server, another started call. The
  join of work on the pool (the bands of a loop, [calls in a row](../../documentation/optimizations.md#calls-in-a-row-that-only-compute-a-number-run-at-once))
  is no such place. The program's thread runs bands itself until the last one is done, and only then goes on, as it does for the
  same loop outside a frame, and as it would for a loop that runs in order. So a frame never runs beside the bands of a started call, and the
  promise that nothing changes between two lines
  ([concurrency.md](../../documentation/concurrency.md#what-the-compiler-does-at-a-wait)) holds for a loop that runs in
  bands too. Bands always end, so the frame is never held for ever.
- **Why**: a band reads lists and attributes without a lock, because its proof saw that no pass writes them. The proof
  looks at the loop alone, and what follows a started call is checked against what the call writes and reads only where
  it may pause. A frame running meanwhile could append to a list the bands read, or build the index they ask
  ([a list used only as a set](#a-list-used-only-as-a-set)). That page counts on this: work left running never runs
  beside the frame, so whether it was left running is no question there.
- **How**: `Waits.pauses` follows the calls to a real wait, and only a function that reaches one gets a state machine.
  `Waits.waits` still counts the joins of the pool, for the locks held over them. A function that both pauses
  and runs a loop in bands takes the room the bands claim their chunks through (`FunctionLowering.frame_room`) from its
  own state, as slots after its values, since its machine stack doesn't outlive a pause. So does a decimal on its way into
  or out of a union.
- **Falls back**: nothing; a loop too short for bands holds the frame in the same way.
- **Lives in**: `high_intermediary_representation/waits.spite` (`note_a_wait_for`, `pauses`) with `waiting_reach.spite`,
  `lowering/working.spite` (`joined`), `lowering/function_lowering.spite` (`frame_room`),
  `generators/x64/instructions/frame_room.spite`.
- **Checked by**: tests/singletons/a_started_call_holds_the_frame_while_its_bands_run, tests/other_languages/a_started_call_keeps_a_decimal_in_a_union,
  tests/failure/a_crash_in_a_started_calls_band_names_its_callers (before, the compiler stopped at all three).

### Reads in a row are independent

- **Status**: missing. **Falls back**: the reads run one after another. **Checked by**: tests/unused/overlapped_reads
  (output only).

## Other refusals built on an analysis

### Unused is an error

- **Status**: built.
- **Rule**: a name, parameter or attribute only written and never read is refused
  ([style.md](../../documentation/style.md#nothing-unused)). An attribute is read when a built function
  reads it, counted for the class that owns it (every `AttributeRead` of the high representation, whatever made
  it: the program's code, a template's walk, a cast to Json or Buffer, `equals`, `copy`), so another class's attribute
  of the same name never hides it. A read the builder folds away, as `leaf.size` in `leaf.size.class == Integer`, still
  counts (`HighFunction.dropped_reads`): the source names the attribute, so removing it would leave a file that no
  longer compiles. A folded read of a walk's item (`x.attributes[attribute].value.class`) does not: no line names the
  attribute, and the walk is one shorter without it (`AttributeRead.is_of_a_walk`). What a crash report shows is no read:
  the report of a failing `crash` lists the class's attributes, so the statements from the report's first
  (`Declare.starts_a_report`) to its `Stop` are not walked. A function no call reaches counts the same way, from the functions
  `Builder.check_the_unreached` builds before it puts them back (`HighProgram.checked_functions`) in a build that
  checks every function (`--validate-unreached`); in any other build it is not built, so it counts from the syntax tree as below. Code the
  builder does not build still counts from the syntax tree: a bare name as its own class's attribute, and `x.name`
  by name for every class, unless `x`'s class is written where it is declared (a parameter's or local's type, a
  local made by a constructor or a list literal, an attribute of the file), when it counts for that class alone,
  so an uncalled `names.count` of a `names: List<String>` cannot hide a program's unread `count`; a class
  asked whether it fits a `type`, which it does, has the attributes the type names read (`Context.copied_fits`), and an
  attribute that is part of an `attributes_fingerprint` is read (`Context.numbered_attributes`), since removing it would change the number; a call `x.name()`
  counts only for an attribute holding a function; that is a function the unreached check skips (a generic class's, one taking a
  function, a shape or a walked member), an attribute default of a class never made, and a
  whole function from which the builder folded a branch away (it records each one, `Context.folded_functions`).
  Standard library code the builder neither built nor folded counts no `x.name`: it never runs, and the library's
  own attributes are not checked, so its uncalled `other.red` cannot hide a program's unread `red`. Library code the builder
  folded counts no `x.name` either: library code names only library classes and reaches a program's class only
  through a copy made for it, which is built and counted by type. Such an `x.name` in a generic class of the program
  counts only for the classes that template reaches (`proofs/every_attribute_is_read/template_reach.spite`): the
  bound types of its copies, the classes its file names, and, from each of those, the classes its attributes,
  parameters and answers name. An `x.name` on `.attributes[...]` is a
  `Spite.Attribute`'s own value and counts for no attribute. A member of a shape a class fills is read. In a folder the
  program loads only singleton bindings are checked, counting reads from inside that folder.
- **Falls back**: an unread attribute is refused (`the attribute 'label' is never read: remove it`); an unread
  singleton binding's words add the other way out, since its making may do more than set its own attributes
  (D5400): `the attribute 'watcher' is never read: remove it, or read something of it if what making it does must stay`.
- **Lives in**: `validators/tree_rules/unused_names`, and the proof `proofs/every_attribute_is_read`
  for attributes, which hands what it found, and whether its fix removed it, to
  `validators/high_intermediary_representation/read_attribute`.
- **Checked by**: tests/unused/unused_names, written_not_read, unused_attributes, attribute_read_in_another_class,
  loaded_singleton_unread, template_unused_attribute, template_unused_function,
  attribute_hidden_by_an_uncalled_read, attribute_hidden_by_an_uncalled_library_read,
  attribute_hidden_by_an_uncalled_call, attribute_hidden_by_a_library_template,
  attribute_hidden_by_a_program_template, unread_attribute_in_development, unread_singleton_made_for_what_it_does;
  tests/unused/attribute_read_by_an_uncalled_function, attribute_read_by_an_uncalled_template,
  attributes_read_only_by_written_code_are_kept, a_class_test_reads_its_attribute.

#### An attribute that is only listed is an error

A walk that shows the names of a class's attributes shows less when one is taken away. So an attribute whose value nothing reads stays in its file
when something lists it, and is an error that names the function that lists it. The proof mostly asks the built functions
(`proofs/every_attribute_is_read/listed_reads.spite`), in four forms:

- **A copy made for one attribute** (`show_over_Monster_health`, or a member template's copy) lists that attribute when
  its body does something: calls, prints, writes something else. A copy whose guard was folded to nothing, one that only
  writes the walked attribute, and a walk that skips the attribute because its class doesn't fit
  (`Attribute<Integer>`) list nothing, so that attribute is removed like any other that nothing reads.
- **A list that exists while the program runs** (`Monster.attributes.keys()`, a filter, a stored list) is a call of the
  getter `attributes` of a class object. On a class named in the code it lists every attribute of that class,
  and with a name in `[]` that one only. On a class known only at run time it lists those of every class described.
- **A count folded while compiling** (`Monster.attributes.count`) leaves no call, so the builder notes the counted
  attributes and the function that counts them in `Context.counted_attributes`.
- **A walk in a function nobody calls** isn't built, so it is read from its syntax tree: `Monster.attributes` there, or an
  object of a known class with `.attributes`, lists every attribute, whatever the walked function leaves out.

A line that only binds a singleton is in no list
([a walk skips it](../../documentation/reflection.md#a-singleton-a-class-uses-is-not-an-attribute)).

- **Checked by**: tests/unused/a_listed_attribute_nobody_reads, tests/unused/a_listed_attribute_nobody_reads_in_development,
  tests/templates/an_attribute_a_walk_leaves_out_is_removed, tests/templates/a_walk_nobody_calls_lists_its_attributes,
  tests/unused/unused_marker, tests/unused/a_listed_attribute_that_is_read_stays.

#### A class made from bytes reads every attribute

The attributes of a class are the format of its bytes. A program that makes a `Message` from a `Buffer` and reads only its name can't
leave out `score`: without it the bytes no longer fit. So the function the compiler writes to fill an object from bytes (`fill_Message`)
reads every attribute it fills, in every class it reaches. What only that function reads takes
[no room in the object](optimizations.md#an-attribute-only-its-bytes-know-has-no-slot). A class with a `func Message(from: Buffer)` of its own is judged by what that function reads.

- **Checked by**: tests/other_languages/a_class_made_from_bytes_keeps_every_attribute, tests/bytes/a_class_made_from_bytes_keeps_every_attribute_in_development.

### A test run builds only what its tests call

- **Status**: built, for mortaro/spite#1752.
- **Rule**: an attribute can be read without its name: a copy, a cast to Json or Buffer, `equals` and a walk over the attributes read every one. A
  test run leaves out each function that no test calls, and such a reader with it. So a test run judges only the classes that hold tests, and only
  when all tests run. With `--test=name` it judges none, since the reader may stand in a test nobody named. A `preload` nobody reads is judged
  in no test run, for the same reason: the function that reads its volume may be one no test calls.
- **Falls back**: `--test --validate-unreached` builds every function to check it, so it judges every class, as an ordinary build does.
- **Buys**: a run of one test never removes an attribute that another test or the program itself reads.
- **Lives in**: `proofs/every_attribute_is_read/proof.spite` (`note_what_a_test_run_reaches`), `proofs/every_preload_is_read`.
- **Checked by**: tests/testing/a_test_run_keeps_what_other_code_reads, tests/testing/a_function_no_test_reaches_is_not_built, tests/testing/a_test_run_leaves_the_reader_of_a_preload_out.

### An attribute only another part reads

- **Status**: built, for mortaro/spite#1798.
- **Rule**: a large test run [is compiled in parts](settings_and_plan.md#a-large-test-run-is-compiled-in-parts), and an attribute of a class with tests may be read only by a
  test of another part. So a part judges no attribute. For each class that holds tests, its own or another part's, it writes down which attributes something it
  built reads and which nothing reads. An attribute is unread when every part that knows its class says so, which is what one program of all
  tests would have found.
- **Then**: the part that tests the class is compiled once more by itself, reads every class, and judges those attributes alone. So the
  error or the fix has the same words, and a write in a class of another part is seen before anything is removed.
- **Falls back**: when a function left out on this system may read the attribute, the part counts it as read.
- **Lives in**: `proofs/every_attribute_is_read/proof.spite` (`check_an_attribute`), `testing/parts_at_once.spite` (`finds_an_unread_attribute`).
- **Checked by**: tests/testing/a_test_run_in_parts_answers_as_one (`reading` and `writing`).

### A constructed object must be kept and used

- **Status**: built.
- **Rule**: a construction written as a statement of its own is refused
  ([classes_and_files.md](../../documentation/classes_and_files.md#a-constructed-object-is-kept-and-used)).
- **Lives in**: `validators/tree_rules/dropped_construction`.
- **Checked by**: tests/unused/dropped_construction.

### A `dispose_foreign_resources()` only gives things back to C

- **Status**: built (D5619, mortaro/spite#1543).
- **Rule**: a written `dispose_foreign_resources()` calls C or a function that does nothing but one such call, reads anything, writes its own numbers,
  `Boolean`s, enum values and texts, and makes and changes values for the call
  ([memory.md](../../documentation/memory.md#dispose_foreign_resources-only-gives-back-what-c-gave)). Anything else is refused. The proof reads the built
  body of the drop, and of each function of the same class that it calls on `this`, once each. The branch of a
  `crash` that reports and stops isn't read.
- **What a called function does decides, never its name**: a function of another class is fine when its whole body makes exactly
  one foreign call and otherwise only reads and makes values (`Windows.Kernel32.close_handle`). Any other is fine when
  it doesn't wait, doesn't reach the system, writes no singleton, and changes its receiver and arguments only where the
  drop made them: a local declared from a new object and never assigned again.
- **What belongs to the one call**: the object C's answer is put in (`DynamicLibrary.CPointer`), and a value turned into a
  C class to hand it over. A `DynamicLibrary.CWideString` converts its text, on Windows by asking the system, and that is
  no second call of the drop's.
- **Why a buffer the object holds may not be written**: two objects can hold the same one, so a write would be a counter
  others read. C may write into it.
- **The same answer in every build**: it reads the program before any optimisation, in a release build, a development
  build and the build of a save under hot reload.
- **A line that only lets go is taken out**, not refused: `held = null`, an empty list or dictionary, `held.clear()`, an `if` of only
  such lines whose condition calls nothing, and then a `dispose_foreign_resources()` left empty. `held.clear()` also empties the list for
  anyone else who holds it, so it is taken out only where nothing else can (`Building.SoleHolder`): every store of the
  attribute gives it a new list, and every read of it calls a function that doesn't keep or answer the list.
  Otherwise it is an error. Where the fixer may not write (another
  package's file), and in a function the drop calls, such a line is an error.
- **Not read**: a drop the compiler wrote itself, what C does when it calls back, and a drop of the library in a program that
  reopens a function of the library (mortaro/spite#1800). The library's drops were judged with its own classes before the compiler was released, and
  nobody could repair a file of the library because of a `List` of their own.
- **Lives in**: `proofs/disposals_only_give_back`, the texts in
  `validators/high_intermediary_representation/more_than_giving_back` and `validators/high_intermediary_representation/let_go_in_a_disposal`,
  the removal in `fixes/after_building/let_go_in_a_disposal`.
- **Checked by**: tests/unused/a_drop_that_does_more_than_give_back, tests/unused/a_drop_that_does_more_in_a_function_it_calls,
  tests/unused/a_line_that_only_lets_go_leaves_the_drop; tests/unused/a_drop_gives_back_through_functions,
  tests/foreign/a_drop_tells_its_moment_through_c.

### A `dispose_foreign_resources()` keeps nothing of its object

- **Status**: built (D2792).
- **Rule**: a `dispose_foreign_resources()` runs right before its object is freed, so it may not keep `this`
  ([memory.md](../../documentation/memory.md#dispose_foreign_resources-only-gives-back-what-c-gave)). The proof follows
  `this` through the drop's body: the locals that hold it, a function value bound to it, an object made in the drop
  that holds it (a list literal or a variadic argument among them, since those are lists the drop makes), a call
  that answers it back. It refuses a store of any of these into an attribute or through a `type`, and a call or a
  constructor that keeps one. Whether a function keeps a parameter (or its receiver) is settled over every function
  the drop reaches, with no round limit: a store into an attribute or through a `type`, `List._write_value`, or a
  call that keeps it keeps it; a store into its own receiver keeps it there, which keeps it for good unless that
  receiver is an object the drop made: a local that is given only objects made there, never one from elsewhere
  too. The words name what keeps it and `copy()`: "'dispose_foreign_resources' can't keep 'this':
  'keep' keeps it, but the object is freed when 'dispose_foreign_resources' returns; keep a copy instead, 'copy()', ...".
- **Falls back**: what the proof cannot see is not refused: a call through a function value or a `type` member, a
  C function, and a path that reaches `this` through what the object already holds (`partner.partner`, a list it
  is in). Those are links the program makes while it runs, and the cycle collector frees such an object all the same.
- **Lives in**: `proofs/disposals_keep_nothing_of_this`, the rule in
  `validators/high_intermediary_representation/kept_this_in_a_disposal`.
- **Checked by**: tests/other_languages/drop_keeps_this_in_a_list, tests/other_languages/drop_keeps_this_in_an_attribute,
  tests/other_languages/drop_keeps_this_through_a_call,
  tests/other_languages/drop_keeps_a_list_holding_this,
  tests/other_languages/drop_keeps_this_in_a_name_made_first.

### Singletons that make each other in a circle are an error

- **Status**: built (D1444; circles that read nothing allowed by mortaro/spite#456).
- **Rule**: following every attribute of every singleton through the objects those attributes make, a path back to
  the start is refused when a class on its circle reads, while it is made, an attribute that closes the circle
  ([classes_and_files.md](../../documentation/classes_and_files.md#singletons)). An attribute whose default
  constructs its class links to it, and so does a literal its class is made from (`var place: Path = "home"`, a text,
  number, list or dictionary literal): "binds" for a singleton, "makes" for an ordinary object. The links are grouped
  into circles (`model/binding_circles.spite`, the strongly connected classes of `CallCycles`); a class reads a link
  when its name (or `this.` name) is written in a default, a constructor, or a function of the class they reach by
  name, a local of the same name counted too. A refused circle has a singleton on it, told from the last singleton
  on it, at that singleton's attribute that starts the rest: "singleton 'Metronome' makes 'Tick', which binds
  'Metronome': singletons initialise each other in a circle, ...". A circle of ordinary objects alone is not this
  rule.
- **Why an allowed circle is safe**: a singleton on a circle is held in its slot (at 64) as soon as it is allocated,
  and whoever closes the circle while it is made is handed that object instead of halting; since nothing
  on the circle reads a link while it is made, nobody sees the attributes not yet given. Another thread still waits
  until it is made, and so does [another started call](optimizations.md#a-call-that-asks-for-a-singleton-being-made-waits-for-it).
- **A constructor's lines**: a circle that needs a line of a constructor is refused too, with the same words, when that line always runs: a construction
  before the constructor's first `if`, `while`, `switch`, `return`, `fallback` or `crash`. Such a singleton isn't handed out while it is made, so the
  program would stop each time it is asked for, whether or not anything on the circle is read. A circle one of whose singletons is also on a circle
  of attributes alone isn't refused, since that singleton is handed out.
- **Falls back**: a circle that needs a line after one of those, or a function the constructor calls, halts at run time if it closes,
  "spite: singleton ...: singletons initialise each other in a circle".
- **Lives in**: `validators/name_resolution/singleton_circle`, `validators/name_resolution/making_circle` (the circles with a constructor's
  line, its second walk), `model/binding_circles.spite`,
  `low_intermediary_representation/lowering/singletons.spite`.
- **Checked by**: tests/singletons/singleton_circle, tests/singletons/singleton_circle_through_an_object,
  tests/singletons/singleton_circle_through_a_constructor, tests/singletons/a_singleton_makes_an_object_that_binds_it;
  tests/singletons/singleton_circle, tests/singletons/classes_singleton_reaches_itself, tests/conditions/a_circle_whose_condition_never_holds_runs, tests/templates/singletons_bind_each_other,
  tests/singletons/a_singleton_made_through_a_literal_conversion_binds_in_a_circle.

### Objects that make each other in a circle are an error

- **Status**: built (mortaro/spite#670).
- **Rule**: following, from every class, the attribute defaults that construct a class and the constructor lines
  that do before its first `if`, `while`, `switch`, `return`, `fallback` or `crash`, a path back to the start is
  refused ([classes_and_files.md](../../documentation/classes_and_files.md#objects-that-make-each-other-in-a-circle)),
  at the line that begins it in the first class the walk reaches: "'Flow' makes 'Grid', which makes 'Flow': objects
  that make each other in a circle never finish being made, ...". A link is a call named like the class it makes,
  not a preset constructor or a cast constructor; a singleton ends the walk, so a circle through one is the singleton rule's.
- **Falls back**: a making under a condition, inside a function the constructor calls, or after a statement that
  may leave is not followed, and such a circle overflows the stack when it runs.
- **Lives in**: `validators/name_resolution/making_circle`.
- **Checked by**: tests/templates/defaults_make_each_other, tests/constructors/constructor_makes_in_a_circle;
  tests/constructors/making_circle_broken.

### Build settings are constants

- **Status**: built.
- **Rule**: a flag's value, a variable's and a `.env` line's has its field's type, a field's type is one a text becomes, an unknown flag is refused, and an `if` around a `load` is decided
  from Build fields and literals ([programs.md](../../documentation/programs.md#compile-time-settings-build)). A
  setting of the compiler's own is checked once, by the library's `Environment` as it reads it
  ([settings](settings_and_plan.md#what-it-answers)); `known_flag` checks the program's own `Build` fields.
- **Lives in**: the library's `Environment`, `model/setting_text.spite`, `validators/command_line/known_flag`, `validators/name_resolution/settings`,
  `validators/tree_rules/load_statement`.
- **Checked by**: tests/settings/flag_value, build_setting_type, build_setting_enum_value, build_setting_class_value,
  build_setting_decimal, build_setting_too_large, build_setting_no_text_becomes, load_unknown_condition, unknown_compiler_flag, bare_flag_not_boolean,
  flag_given_twice, setting_named_like_flag, program_flag, underscore_flag, repl_port_not_a_number.

### A value fits a `type`

- **Status**: partly built.
- **Rule**: a value fits a `type`, and a `$T` its constraint, on its attributes, its functions, their types and
  not-null ([values_and_types.md](../../documentation/values_and_types.md#inline-types-and-duck-typing)).
- **How**: a class passed as a `type` must have each attribute with the type's type, and each function with as many
  parameters, exactly the same parameter types (a parameter typed by the type's own name is also met by the class
  itself, so `Integer`'s `sum(Integer)` meets `Number`; a narrower class that fits is not, mortaro/spite#415) and
  the same answer (D1136), the type's own name elsewhere meaning the type, any class that fits it, never only the
  class being checked (mortaro/spite#545); a `type` given to a constrained `generic` is compared member by member
  the same way (mortaro/spite#415); while a class is judged against a
  `type`, the class counts as fitting it inside the members, so a missing member is what the refusal names. A member whose type is a union is filled by the same union or by one of its classes; one whose type is a
  `type` by the same `type`, or by a class or a union whose classes each have the `type`'s members; one whose type
  is a function value by a function value with the same parameter types and answer (D1255).
- **How, for a `$T`**: the class a `$T` is given is compared with its constraint the same way, each member's types
  as well as its name (D1398), and a `type` member's own members are compared by type too, a pair of class and
  `type` already being compared counting as fitting so a `type` that names itself ends. Every member has to fit, so
  a pair met once isn't compared again until the outermost comparison ends (`PairsMet`, mortaro/spite#1354). A `T?` is compared as its `T`,
  and null has to fill every member too: it has a text (`String(from: Null)`) and nothing else
  (D754, D1934).
- **Missing**: nothing known.
- **Falls back**: refused, "'...' does not fit type '...': it has no function '...'", "... it has no attribute
  '...'", "... attribute 'size' is a String, but the type needs an Integer", "... its 'render' returns an Integer,
  but the type needs a String", "... argument 1 of its 'scaled' is a String, but the type needs an Integer", "... its
  'scaled' takes 2 argument(s), but the type needs 1".
- **Lives in**: embedded, `fitting.spite` (`filled_shape`, `fits_as_a_class`), `constraints.spite`.
- **Checked by**: tests/types/shape_mismatch, shape_function_mismatch, shape_attribute_type_mismatch,
  shape_return_type_mismatch, shape_parameter_type_mismatch, shape_parameter_narrower_than_the_type,
  shape_parameter_wider_than_the_type, generic_constraints, generic_constraint_nullable,
  generic_constraint_not_a_type, generic_constraint_given_a_type, shape_operator_without_function,
  generic_constraint_mistyped, tests/missing_values/nullable_meets_printable, tests/generics/generic_constraint_given_a_type_that_fits,
  tests/templates/types_that_name_each_other_are_fitted.

### A value written through a `type` fits the attribute

- **Status**: built (mortaro/spite#414).
- **Rule**: an assignment through a `type`, `keeper.pet = other`, stores a value known only as the member's type
  into the attribute of whichever class the value really is, so it can never store what that attribute does not hold.
- **How**: a call handing a class to a function taking the `type` calls its copy for that class
  ([a function taking a union or a `type` is copied per argument type](#a-function-taking-a-union-or-a-type-is-copied-per-argument-type)),
  where the write is checked as written for the class. What is left is a value whose class is known only while
  running: once the program assigns a member through a `type`, every class that fits the `type` must hold the member's
  own type in that attribute (the member's type fits the attribute's, and an attribute that may hold nothing meets
  a member written with `?`), checked for the classes that already fit when the assignment is built and for each
  class that fits later. Reading alone keeps the wider rule of [a value fits a `type`](#a-value-fits-a-type): a `Cat`
  attribute meets a `pet: Named` member until the program writes `pet` through the `type`. A class with a setter and no
  such attribute is judged by what its setter takes.
- **Missing**: nothing known.
- **Falls back**: refused, "'CatKeeper' does not fit type 'Keeper': this program assigns 'pet' through the type,
  which can store a Zoo.Named there, but attribute 'pet' is a Cat".
- **Lives in**: `fitting.spite` (`judge_the_assigned_members`), `validators/high_intermediary_representation/shape_fit`.
- **Checked by**: tests/templates/type_member_written_wider, tests/templates/type_member_written_where_the_attribute_holds_the_type,
  tests/getters/a_write_through_a_type_runs_each_classs_setter.

### A function taking a union or a `type` is copied per argument type

- **Status**: built (mortaro/spite#496, #414, D2500; the standard library's and generic classes' functions,
  constructors and variadic parameters by #507).
- **Rule**: a call handing a class to a function whose parameter is a `union`, a `type` or a generic holding one (of
  the program, of the standard library, or of a generic class inside its copy per `$T`) calls a copy whose
  parameter is that class, and the copy is checked as if written for it, so nothing
  tests the class while running and a body that does not fit the class is refused.
- **How**: `Arguments.fitted_or_kept` keeps an argument whose type is a class that fits the parameter
  (`TypedCopies.copied_type`: a member of the union, a class with the `type`'s members, the same generic with each
  bound type the same or such a class), and `TypedCopies.copy_for` makes the copy with those parameters retyped,
  which the builder builds from the same declaration. In the copy a class test on a value of one class is decided
  (`Operators.copied_class_test`) and a `switch` on such a parameter builds the case naming its class
  (`Switches.case_of_the_copied_class`); neither is a decided condition to fix, since the copy is walked. Copies whose
  lowered code is the same are joined before the first low pass and folded again after the last one by
  `identical_functions`, which compares that code
  ([optimizations.md](optimizations.md#copies-per-type-that-are-the-same-are-joined-first)). A parameter the body
  assigns or copies into an untyped local keeps its declared type (`TypedCopies.keeps_its_type`), `==` on a copied
  parameter compares it as its declared type (`TypedCopies.as_declared`), and the function as written is built
  first and dropped by `unreached_functions` when no call reaches it.
- **Constructors and variadic parameters**: a constructor is copied like any function (`Calls.constructed_as`, the
  copy keeps the constructor's `declared`), and a variadic parameter is copied when every value given to it is of one
  class (`Collections.gathered_list_by_class` gathers a `List` of that class, each value's own statements kept in
  order). A cast constructor is met only by the class it names and a preset constructor takes no argument, so neither has a copy.
- **Missing**: a value whose class is known only while running, and a variadic list of values of several classes,
  reach the function as written.
- **Falls back**: the copy's mistake with ", in its copy for (Link, Chain) that the call at line 10 in Zoo.Zoo makes".
- **Lives in**: `high_intermediary_representation/building/typed_copies.spite`, `arguments.spite`, `calls.spite`.
- **Checked by**: tests/type_parameter_copied_per_class, tests/union_parameter_copied_per_class,
  tests/optimizing/generic_class_function_copied_per_class, tests/constructors/constructor_copied_per_class,
  tests/functions/variadic_parameter_copied_per_class, tests/templates/type_member_written_in_a_constructor_copy,
  tests/lists/list_of_a_class_where_a_type_is_wanted, tests/templates/type_member_written_in_a_copy_that_fits,
  tests/lists/list_copy_appends_what_does_not_fit, tests/templates/type_member_written_in_a_copy.

### A member template fits

- **Status**: built (D1441, D1443).
- **Rule**: the member a template names exists and has the right kind (a Boolean for `filter_`, a number for
  `sum_`), and a passed function takes the element
  ([collections.md](../../documentation/collections.md#member-templates-loops-you-do-not-write)).
- **How**: on a library collection, `sum_` needs a number, `count_` a Boolean, `each_` a function, `map_` a member
  that answers something, `sort_by_` a number or a text, and `filter_`, `any_` and `all_` a Boolean, each refused at
  the call with its own text (D1142).
- **Program collections**: the same checks hold for a member template of a program's own class that holds an
  `$element_type`; before, `bag.sum_name()` on a `String` member summed the texts onto "0" (D244). A program class
  with no `$element_type` names its templates as it likes, so its prefixes say nothing.
- **`each` given a value**: "'each' takes a function to call with each element, such as 'each(say_hello)' or
  'each(greeter.say_hello)', and 'engine' is not one".
- **Falls back**: refused with its own text.
- **Lives in**: embedded, `templates.spite` (`specialized_over_a_class`), judged by
  `validators/high_intermediary_representation/member_fit`, `mapped_test` and `template_member`.
- **Checked by**: tests/templates/member_template_mistakes, member_template_map_nothing, member_template_sort_boolean,
  member_template_filter_text, member_template_any_number, own_member_template_mistakes, each_of_a_value,
  tests/functions/passed_functions.

### A value can be written

- **Status**: built.
- **Rule**: the `T` of a JSON or binary writer or reader holds no union, `type` or function value anywhere
  ([json.md](../../documentation/json.md)).
- **Lives in**: `constraints.spite` (`check_the_written_form`, judged by `validators/high_intermediary_representation/generic_constraint`), `validators/high_intermediary_representation/serializer`.
- **Checked by**: tests/json_texts/json_unwritable, to_bytes_union, binary_object_key.

### What crosses into C

- **Status**: built.
- **Rule**: numbers, Booleans, enums, text, lists of numbers, number-only `type`s and function values cross into C;
  a callback's parameters and context are checked
  ([foreign_libraries.md](../../documentation/foreign_libraries.md#what-crosses)).
- **Lives in**: `high_intermediary_representation/building/foreign_crossing.spite`.
- **Checked by**: tests/foreign/foreign_call_mistakes, foreign_call_through_parameter, foreign_callback_mistakes,
  foreign_callback_context_literal, foreign_callback_named_directly, foreign_callback_needs_singleton,
  foreign_callback_text_parameter, foreign_callback_text_result, foreign_callback_thread_reach,
  foreign_list_of_text, foreign_type_with_text, foreign_size_of_shape, foreign_literal_arguments.

### The short form is proven the same, and the long form refused

- **Status**: built.
- **Rule**: a `while` a member template already says, a chain of `if`s that is a `switch`, the same call opening
  every branch, a switch that is a class test and a text that is one hole are rewritten to the short form where it
  has one, and refused naming it otherwise ([control_flow.md](../../documentation/control_flow.md)).
- **Lives in**: `validators/high_intermediary_representation/template_walk` (called from `loops.spite`),
  `validators/high_intermediary_representation/switch_chain` (called from `ifs.spite`, where the compared value's
  enum is known), `validators/abstract_syntax_tree/repeated_branch_call`, `switch_cases`, `lone_hole` (run by
  `proofs/rules_after_building`, reading whether the builder built each declared hole as text:
  `statements.spite`, `note_a_lone_hole`, so `'var shown = label'` is named for any text, an attribute or a call
  included).
- **A condition runs before its branches**, so a call that a condition changes the answer of
  [stays where it is](#a-call-in-both-branches-stays-when-the-condition-changes-what-it-reads).
- **Checked by**: tests/templates/walk_with_function, argument_walk_without_function, repeated_branch_call,
  a_call_after_a_condition_that_changes_something,
  repeated_branch_call_chain, switch_chain, switch_chain_else_if, switch_chain_or, lone_hole and its variants.

## A crash report lists the fallbacks that help

A taken `fallback` notes its place for the crash report ([failure.md](../../documentation/failure.md#what-a-crash-reports)),
and the ring keeps the last 32. A line helps only when it says where a value went missing. Two proofs take out the notes
that can't say that, in every build, so a development and a release build print the same report. With
`--trace-fallbacks` they don't run, and every line is printed (D5641, D5766). They live in `proofs/useful_fallbacks`, and run
after the other proofs, where they see every call of the program. A build that swaps single functions into a running
program doesn't run them: there a function is translated alone and keeps all of its notes.

### A fallback that only hands on is listed where the value went missing

- **Status**: built.
- **Rule**: `fallback user` after `var user = find(name)`, or `fallback find(name)`, doesn't note its place when every
  way `find` can answer what the `fallback` refuses is itself noted: a noted `fallback`, or `return` of a call to a
  function that is such a function too. Any other `return` counts when it can't answer that: a `fallback` about presence
  takes an object that is there, a constant or an object it makes; one about truth takes a constant that isn't `0`,
  `false` or `""`. A function that calls itself counts, since a taken answer began at a way out that isn't a call.
- **Buys**: one line for one missing value. `find` returned `null` is listed, and `city_of` and `label_of` that only
  handed it on are not (tests/failure/a_fallback_that_hands_on_is_listed_once).
- **Falls back**: the line stays, as where `find` ends with a plain `return null`
  (tests/failure/a_fallback_after_a_plain_null_is_listed).
- **Lives in**: `proofs/useful_fallbacks/passed_on.spite`, with `answered_exits.spite` for the ways out of each
  function and `noted_fallback.spite` for what a noted `fallback` tests.

### A fallback whose answer is asked at once is not listed

- **Status**: built.
- **Rule**: a function whose every call is asked about in place (`if is_small(number) {`, `while`, `not`, a comparison
  of its answer), never kept, never handed on by a `fallback`, a `return` or a branch that leaves, and never named as a
  function value, doesn't note the `fallback`s whose condition reads only its parameters and constants. Such a
  `fallback` answers a question about what it was given: nothing went missing in it.
- **Buys**: a loop that asks a question thousands of times doesn't push the line that explains the crash out of the
  ring (tests/failure/a_fallback_asked_at_once_is_not_listed).
- **Falls back**: a `fallback` that reads an attribute, a list, a dictionary or a call stays, since it may be where a
  value went missing even when the caller only asks (tests/failure/a_fallback_that_reads_what_it_was_not_given_is_listed).
- **Lives in**: `proofs/useful_fallbacks/handled_at_once.spite`.

## Every loop in a proof settles with no round limit

A proof that repeats a step until a round changes nothing has no round limit (#495, #576): a limit that stops it
early leaves an answer that has not settled, which the proofs below then threw away. Each loop ends because what
it changes only goes one way over finitely many things.

- [Passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach)
  (`high_optimization_passes/banded_loops/owned/writes.spite`): where a name's value may come from (made here, the
  item, shared, owned) and what a pass stores in a class only gain kinds, over a function's names and the
  program's classes. Before, 16 rounds for what is stored and 8 for the names, past which the loop was refused
  ("did not settle").
- [A text is written only while nothing else holds it](#a-text-is-written-only-while-nothing-else-holds-it)
  (`proofs/written_texts/proof.spite`): what holds the text at a loop's head is the
  larger of itself and what the body leaves, so it only rises over three states (held by nothing, held alone,
  handed on) and settles in three rounds at most, which the old limit of 3 allowed.
- The registers never negative that [a signed test](#a-counted-loop-reads-its-items-unchecked) proves bounds with
  (`proofs/bounds_proven_by_signed_tests`), and those [the range of a register](#the-range-of-a-register) floors at
  0: a register only loses the mark. [The range of a register](#the-range-of-a-register) learns a register's
  bounds once and never forgets them, so a round that learns nothing ends (8 rounds before).
- The dominators of [a test a dominating test made](#a-test-a-dominating-test-already-made-is-answered)
  (`proofs/dominating_tests`): a block's dominator only moves up the tree towards the first block, as in the
  passes after lowering ([optimizations.md](optimizations.md#every-loop-after-lowering-settles-with-no-round-limit)).
  Before, past 64 rounds the proof answered nothing.
- [A signed test](#a-counted-loop-reads-its-items-unchecked) follows a register to the one it copies while both
  are written once, and walks up from a block to the one way into it; [the range of a register](#the-range-of-a-register)
  walks up the same way. Each stops at a register or a block it passed (copies in a ring, or blocks with one way in
  that come round, out of reach from the start), so it passes each once (8 steps before, #581).
- [Passes that write only what they alone reach](#passes-that-write-only-what-they-alone-reach) studies a function
  once per round for each context: where `this` and each argument come from, and the function values its parameters
  hold. Each answer is kept for the round, and a function already being studied in the same context answers
  shared, so a round ends: a program has finitely many functions, origins and function values. Before (#581) it
  gave up past 4 000 studies ("it reaches more than 4000 functions") and ran the loop in order.
- [A write to an object only this function holds](#a-write-to-an-object-only-this-function-holds-must-be-read)
  follows the item a function answers through the attribute it calls on, and stops at a function it asked already;
  whether every return of a function makes a new object asks the functions it returns from, and one asked again on
  the way answers no, so each walk passes a function once on its way. Before (#581), it stopped after four calls,
  so a fifth call's lost write was not refused (now tests/proofs/memory_replaced_depth_5).

Measured (#581) the same way: walking up through blocks with one way in, the range of a register goes up to 508
blocks in the compiler (`Collections.watch_the_shared_lists`; 6 091 functions went past 8) and 596 in the spec
programs (`Color.named_hex`, 4 948 functions past 8), so 8 dropped facts from tests further up in thousands of
functions; the signed tests' copies and blocks never went past 8, and the banded loops' proof never studied 500
functions in one round, far under the old budget of 4 000.

Measured (#576) with every loop counted while building the compiler and the 3 027 spec programs: the registers
never negative of the signed tests need up to 58 rounds (`native_fault_stack`'s constructor, and 56 in
`ForeignSiteIsTheFaultingThreads`), where 32 dropped every mark and the proof answered nothing in those
functions; the ranges settle in at most 5 rounds, the dominators and the banded loops' proof in at most 4, and the
texts in at most 3, so the other limits never stopped a loop.

## Live reload

### A reload compiles only the changed classes

- **Status**: built in part: the proof finds what changed; the compile does not skip the rest yet.
- **Rule**: a reload compile (`--reload-at`) compares a digest of each of the program's files with the one the
  running program's manifest holds. No file changed, added or removed answers `unchanged` before anything is
  lowered; otherwise the classes the changed files declare are the reload's changed classes
  (`HighProgram.reload_changed_classes`), and a removed file counts as changed
  ([repl.md](https://github.com/mortaro/spite/blob/master/documentation/repl.md#how-it-works)).
- **What it buys**: a save that changed nothing answers at once, and the generator swaps in only the functions whose
  machine code changed (their digests, [hot_reload.md](hot_reload.md#the-parts)), so an unchanged class's functions
  keep the code the program runs.
- **When it does not apply**: the whole program is still compiled to find which functions changed: compiling only
  the changed classes against the manifest's facts is to build.
- **Lives in**: `proofs/reload_changed_classes`, listed only by a build with a running program
  (`Environment.has_a_running_program`, D4872).
- **Checked by**: tests/reloading/hot_reload_swaps_a_function (a save that changed nothing answers `unchanged`), hot_reload_watches_saved_files.

### A reload reaches every object whose attributes it changes

- **Status**: built (D3743): objects of a program class move in place; other changes are refused.
- **Rule**: after the last high pass, every class the running program's manifest describes is compared with the
  layout the reload compiled (its size, and each attribute's name, type and place). A program class is laid out from
  the running layout (a kept attribute keeps its place, a new one takes a free place within the room every object was
  made with), so a class whose size stayed the same takes the reload and `_reload_settle` moves its live objects
  ([hot_reload.md](hot_reload.md#a-reload-moves-objects-to-new-attributes)). A class that outgrew its room, a class of
  the standard library whose layout changed, and a class whose generated `_live_*` tag state changed refuse the
  reload, naming the class and the attributes that are new or gone; an enum whose values change other than by new ones
  added last refuses it too, since a value the program holds keeps its number. Class ids are seeded from the manifest,
  so a class keeps the id its objects carry. Object literals of one layout in one function are told apart only by
  their place among each other (`Object_<layout>_<n>`), so a reload that changes how many a function writes is
  refused: the running objects of one would take the other's class.
- **What it buys**: no reloaded function ever reads a live object through a layout it was not made with: the objects
  move first, or the reload is refused and the program keeps all of its code.
- **When it does not apply**: a build without `--hot-reload` has no reload.
- **Lives in**: `proofs/reload_reaches_moved_objects`, registered after `lent_attributes` through
  `HighOptimizationPasses.Proving`, only by a build with a running program (`Environment.has_a_running_program`, D4872).
- **Checked by**: tests/reloading/hot_reload_takes_new_attributes, tests/reloading/hot_reload_moves_objects_to_new_attributes,
  tests/reloading/hot_reload_refuses_attributes_past_the_room.
