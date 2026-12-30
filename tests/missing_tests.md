# What the tests miss, and which ones to drop

A review of the test suite on `every_test_is_a_test` (85aca6ed), for whoever works on the tests next.

**Nothing here was compiled or run.** It was written on a computer without a Spite compiler, by reading the sources and by scripts over them. Each
entry says how sure it is:

- **read**: the code and the nearest tests were read, and the reviewer checked the finding a second time.
- **read once**: read by one helper of the review, not checked again.
- **script**: only a search says so.

This page is a handoff and doesn't stay. What proves true becomes a test or an issue, as [AGENTS.md](../AGENTS.md) asks, and then this file goes,
before the branch reaches `master`.

## Do these first

Ranked by the damage a bug would do. The first one decides what all the others are worth.

| | What | State |
|---|---|---|
| 1 | [`spite --test` runs no optimisation](#1-spite---test-runs-no-optimisation) | a hole in the plan, read |
| 2 | [Three fixes change what a program does](#2-three-fixes-change-what-a-program-does), and save it into the author's file | suspected bugs, read |
| 3 | [One stranger's garbage ends another visitor's TLS connection](#3-one-strangers-garbage-ends-another-visitors-tls-connection) | suspected bug on Linux, read |
| 4 | [Overflow is never seen to stop most number types](#4-overflow-is-never-seen-to-stop-most-number-types) | no test, script and read |
| 5 | [Nothing divides by a negative constant](#5-nothing-divides-by-a-negative-constant) | no test, read |
| 6 | [Vector loops are barely entered](#6-vector-loops-are-barely-entered) | no test, read once |
| 7 | [A run that tested nothing can be green](#7-a-run-that-tested-nothing-can-be-green) | suspected bug, read |
| 8 | [A kept build ignores a changed setting](#8-a-kept-build-ignores-a-changed-setting) | suspected bug, read |
| 9 | [Data that can be lost](#9-data-that-can-be-lost) | suspected bug and missing tests |
| 10 | [Wrong answers from the library](#10-wrong-answers-from-the-library) | suspected bugs, read |

A suspected bug is only that until a compiler shows it. A test for one is expected to fail today.

### 1. `spite --test` runs no optimisation

The [command that tests everything](README.md#run-them) has no `--release`, so it makes a development build
(`choose_the_build` in `compiler/compiler/command_line/command_line.spite`), and `LowPassList` in `compiler/compiler/build_plan/low_pass_list.spite`
registers no pass for that. The old runner built each program with `--release` (`release_flag` in `specification/runner/runner.spite`): 3,259 of the
3,487 old programs run that way.

So an old program that becomes a plain `crash value == expected` stops testing the optimiser, and the run stays green. On the branch
`the_rest_of_the_tests` (mortaro/spite#1710) this has begun: `unsigned_operations_answer_alike_at_every_edge`, `lanes_hold_longs_from_outside`,
`maths_folding` and `dictionary_folding` are about optimised code, and are plain tests there.

To do:

- [ ] Run everything twice, with and without `--release`, and say so in [README.md](README.md#run-them). mortaro/spite#1709 is what makes the release
  run hard today, so it blocks this.
- [ ] Until then, don't delete an old program whose answer depends on optimised code. This lists the ones that read it:
  `git grep -lE "low-ir|optimization-report" -- specification/tests`. Those about arithmetic, loops, lists used as sets or queues, bands and copies
  belong to them as well, although they only print an answer.
- [ ] The two ways of building should give the same answers. The old runner's `--both` compares them, but its list `same_in_both_builds.txt` names no
  program about division, shifts, sets, queues, vector loops or deep copies.

### 2. Three fixes change what a program does

[self_healing.md](../documentation/self_healing.md#what-it-never-does) says: "It never changes what your program does." These run on every compile and
write into the author's files, so a wrong one is worse than a wrong error. All three were read, and none has a test for the case.

**A constructor leaves the `and` in front of it.** `read_binary` in `compiler/compiler/fixes/abstract_syntax_tree/constructor_argument/fix.spite`
walks both sides of `and` and `or`, and lifts a constructor above the statement. Its 19 tests have a lone call.

```gdscript piece
func fits(total: Integer, parts: Integer): Boolean {
    return parts != 0 and holds(Share(total / parts, parts))
}
```

`fits(8, 0)` has to answer `false`. With the fix, `Share(total / parts, parts)` is made first and divides by zero. Expected: refused, with the file
unchanged (`is_changed(file, [])`), as `constructor_argument_in_if` is.

**A renamed attribute takes the name of a parameter.** `check_a_rename` in `compiler/compiler/validators/abstract_syntax_tree/names/validator.spite`
looks for an attribute or a function with the new name, never for a parameter, a local or another value of the enum.

```gdscript piece
var playerName = "ada"

func greet(player_name: String): String {
    return "{player_name} meets {playerName}"
}
```

`greet("bob")` has to answer `bob meets ada`. Renamed everywhere, it answers `bob meets bob`. The page leaves "a better name that is already taken" to
the author. The same with `'Knight'` beside `'knight'` in one enum.

**An `if` on an empty text forgets `null`.** `shortened_comparison` in `compiler/compiler/abstract_syntax_tree/default_guard/opposite.spite` turns
`if name == "" { return }` into `fallback name`, without knowing the type.

```gdscript piece
func tell(name: String?) {
    if name == "" {
        return
    }
    console.print("told")
}
```

`tell(null)` prints `told`, since `null == ""` is false ([failure.md](../documentation/failure.md)). With `fallback name` it prints nothing. Ask it with
`null`, `""` and `"a"`, and the same with `!=`.

Two more of the same kind, read:

- `{"a": next_ticket(), "a": next_ticket()}` loses a call: `written_entry` in the validator `duplicate_key` compares the printed words, and D3992 says
  "same literal key and value". Expected: two tickets, or an error.
- `total += price_of(` with its arguments on the next lines: `value_end` in the validator `compound_assignment` stops at the end of the line, so the
  parenthesis closes in the middle of the call. Expected: `total = total + price_of(...)`. Also `total -= first - second`, where a lost parenthesis
  changes the answer. Every test today has its value on one line.

### 3. One stranger's garbage ends another visitor's TLS connection

On Linux, a handshake that fails leaves its error in OpenSSL's queue for the thread. `_fed_after` in
`standard_library/linux/spite/tls/connection.spite` asks `error_of` for the next connection without clearing the queue first, so a healthy one that
only has to wait is taken for a broken one and closed. The same calls, made to OpenSSL 3.0.13 from another language, showed this.

`tls_accepts_past_a_silent_client` sends garbage too, but reads that connection last, when the good visitor is done. Take its `Host` and change the
order:

```gdscript piece
crash peer.read_line() == "ada"
crash garbled.read_line() == null
crash peer.write_line("go on")
crash peer.read_line() == "grace"
```

The visitor sends `grace` after it hears `go on`. Also missing:

- **A certificate that has run out is refused** ([network.md](../standard_library/documentation/network.md) promises it). No test has one. It needs a
  fixed certificate for `localhost` with dates in the past. `trust` must not switch the check of the dates off, on either system.
- **A server with a chain of certificates and an ECDSA key**, "as Let's Encrypt gives you". The only certificate with a key in the tests is one RSA
  certificate alone.

### 4. Overflow is never seen to stop most number types

"Arithmetic that does not fit halts" ([values_and_types.md](../documentation/values_and_types.md)). Each width, sign and operator takes its own way in
`compiler/compiler/generators/x64/instructions/arithmetic.spite`, and a lost check is a wrong number without a word. This is every combination that
some expected text shows:

| Type | Seen to stop | Never seen |
|---|---|---|
| `Integer` | `+`, `*`, `/ -1`, negation | `-` below the smallest, `*` below the smallest |
| `Long` | `*` | `+`, `-`, negation, `/ -1` |
| `Short` | `*` | `+`, `-`, `/ -1` |
| `Tiny` | `+` | `-`, `*`, `/ -1` |
| `Byte` | `+` | `-`, `*` |
| `UnsignedShort` | `-` | `+`, `*` |
| `UnsignedInteger` | `-` | `+`, `*` |
| `UnsignedLong` | `+`, `*` | `-` |

A test has to be a program that stops, one for each cell, with both numbers as parameters, and once more with a written constant on the right:

```gdscript piece
func lowered(count: UnsignedLong, by: UnsignedLong): UnsignedLong {
    return count - by
}
```

`lowered(3, 4)` stops with `'count - by' does not fit in an UnsignedLong (3 - 4)`. Division and remainder by zero are only seen with an `Integer`.

`stops_with` and `prints`, which [README.md](README.md#a-test-that-runs-a-program) describes, are not in `tests/compiled.spite` yet, so the new folder
can't hold such a test today.

### 5. Nothing divides by a negative constant

`divide_by_a_negative` in `compiler/compiler/generators/x64/division.spite` has ways of its own, for powers of two and for the rest. No program in the
old tests, the new tests or the pages has a written divisor below -1. `divisions_apart` has negative numbers, but only positive divisors.

The value must not be known while compiling, and only an optimised build takes this way, so it has to be a release build:

| | `/ -3` | `% -3` | `/ -7` | `/ -8` |
|---|---|---|---|---|
| 7 | -2 | 1 | -1 | 0 |
| -7 | 2 | -1 | 1 | 0 |
| 2147483647 | -715827882 | 1 | -306783378 | -268435455 |
| -2147483648 | 715827882 | -2 | 306783378 | 268435456 |

Better still is a sweep: each divisor from 2 to 1000 and its negative, as a constant and as a number read from a list, for `Integer` and `Long`, over
the smallest, the largest and the numbers around 0. Nor is the smallest `Integer` or `Long` divided by any positive constant yet.

`x % 4 == 0` becomes a mask (`remainder_tests`), and about 27 programs have one, none found with a negative `x`: `-6 % 4 == 0` is false, `-8 % 4 == 0`
is true, and `-5 % 4 == 3` is false, since it is -1.

### 6. Vector loops are barely entered

4,500 lines, and a mistake is a wrong number. `counted_loops` looks like their test, but its lists have three to five items, and a group is at least
eight. Read once, in `low_optimization_passes/vector_loops`:

- Two names for one list. A hundred items; every one has to become the first:

```gdscript piece
func shift_into(into: List<Integer>, from: List<Integer>) {
    var last = from.count - 1
    var index = 0
    while index < last {
        into[index + 1] = from[index]
        index = index + 1
    }
}
```

- A total that overflows in the middle of a group: `[2147483647, 1, -5, …]` summed into an `Integer` has to stop, not come out right at the end.
- Counts of 7, 8, 9, 15, 16, 17, 31, 32 and 33.
- Decimals: dividing, subtracting, square roots, comparing with not-a-number, and a long sum that rounds.

Each reads `vector loop of` in `--low-ir`, or it may never have entered one.

The same doubt without vectors: a loop keeps an attribute in a register (`loop_invariants`), and no test reaches one object by two names.

```gdscript piece
func grow(kept: Tally, read: Tally) {
    var index = 0
    while index < 3 {
        kept.total = kept.total + read.total
        index = index + 1
    }
}
```

With a `total` of 1, `grow(tally, tally)` gives 8. A register that isn't read again gives 4.

### 7. A run that tested nothing can be green

`TestRun` makes the program before it runs a test (`source` in `compiler/compiler/testing/test_start.spite`). If that constructor calls
`program.exit(0)`, no test runs and the command ends with 0. A test class whose constructor does it counts as passed (`_verdict` in
`standard_library/common/spite/test.spite`). D5596 says that a run that tested nothing must not look like a success.

```gdscript piece
func Shop() {
    program.exit(0)
}

func test_never_reached() {
    crash 1 == 2
}
```

`spite --test` must not end with 0. The pages don't name this case, so the words of the message are Mortaro's.

The tool that decides the 2,087 tests that compile a program had no test either. [answer_tests.spite](testing/answer_tests.spite) is a first one: `...`,
the order, what doesn't count, and the lines that changed. It has never been compiled. Still open:

- [ ] 136 tests that are healed, and 102 refused ones that name a fix, don't ask what was written into the file. The second compile only shows that
  it compiles. A line with `is_changed` in each is cheap. Among them are all tests of the fixes `type_test`, `negated_order`, `unneeded_load`,
  `let_go_in_drop` and `misspelt_keyword`.
- [ ] A test of an open bug (`known_fault.txt`, D5657) has no place in `tests/` yet. Without one, the tests on this page that fail today can't land
  before their repair.

### 8. A kept build ignores a changed setting

A development run starts the last executable again if nothing changed. `key()` in
`compiler/compiler/command_line/compile_server/kept_build.spite` holds the compiler and the flags, but not the environment and the `.env` file, which
`Build` reads too ([programs.md](../documentation/programs.md)). So the old value runs, without a word.

A program that prints `build.player_count`, with a default of 1, run three times without an edit: plain, with `PLAYER_COUNT=2`, and with
`PLAYER_COUNT=3` in `.env`. Expected: 1, 2, 3. The two tests of settings from the environment build with `--release`.

Read once, in the same place: a preloaded file that changed between two runs, a nearer file that takes a name over, an edited library given by path, and
a `load` added to a file that nothing names.

### 9. Data that can be lost

- **`--final-classes=.` writes over the sources.** `path_of` and `write_at` in `compiler/compiler/outputs/final_classes.spite` put each merged class at
  the given folder and its place in the program, and nothing asks whether that is the source itself. Expected, as a proposal: refused, and every file as
  it was. Read. Try it only on a copy.
- **A full disk keeps the old file** ([files.md](../standard_library/documentation/files.md)). Each system has code that reserves the room first, and no
  test fills a disk. On Linux a small `tmpfs` does it, where the machine allows one. With a limit on the file's size (`ulimit -f`) the reservation
  seems to succeed and the old content is gone. Read once.
- **Two files of one folder are both watched.** On Linux, `inotify` gives one number to a folder watched twice, and `_note_notice` in
  `standard_library/linux/spite/file_system_watcher.spite` finds only the first entry of that number. The second file is never told. `file_watching` watches a
  folder and a file in two different folders. Read. The same number stays when a folder is renamed, so its files are told under the old path.

### 10. Wrong answers from the library

Suspected bugs, each found in the source:

| Test | Expected | Today, by reading | Where |
|---|---|---|---|
| `Range(0.0, 1.0, 0.1)` | `count` and `last` agree with `to_list()` | `count` is 11, the list has 10 | `range.spite`, `_whole_steps` divides, the walks add |
| `Range<Byte>(254, 255, 1).to_list()` | 254 and 255 | stops: it adds the step after the last one. Every type at its largest | `range.spite`, `to_list` and every walk |
| `Range<Byte>(5, 10, 1).contains(3)` | false | stops: it subtracts first | `range.spite`, `contains` |
| an HTTP answer `100 Continue` before the `200 OK` | the `200` and its body | the `100` is the answer, and the next request gets the old one's | `http/client.spite`, `_read_response` |
| `"\ud83d \ude00"` with a space inside, as JSON | `null` | an emoji: `_consume` skips spaces | `json/parsing.spite`, `_unicode_escape_of` |
| a zone file that ends in `EST999999` | `null` | stops: six digits times 3,600 don't fit in an `Integer` | `time_zone.spite`, `_posix_offset_between` |

Also read: `"waves".singular` is `wafe`, `"caches".singular` is `cach` and `"cookies".singular` is `cooky`. Claude proposed these rules in D328, so Mortaro
decides.

Read once:

| Test | Expected | Where |
|---|---|---|
| `hsl(1e39, 100%, 50%)` as a `Color` | `null`. Today its blue is not a number | `color.spite` |
| a `.gz` file of two members, as `cat a.gz b.gz` makes it | both texts, or a page that says it can't | `gzip.spite` |

## More gaps

Read once, or found by a script. Most of these should pass today: they are places where a later bug would show nowhere.

**Security**

- A pin of seven letters that is really a branch or tag of that name, like `deadbee`: `check_a_commit_named_otherwise` in the validator `git_load` is
  the only defence, and no test shows its error. That a pin leaves its repository or follows a link is well tested.
- WebSocket: every mask in `web_socket_server_side` is four zeros, so a wrong mask passes. RFC 6455 gives one: the bytes
  `129 133 55 250 33 61 127 159 77 81 88` are `Hello`.
- Argon2 is compared with one known value. These two are of the reference implementation, for `password` and `somesalt`:
  `$argon2id$v=19$m=256,t=2,p=2$c29tZXNhbHQ$bQk8UB/VmZZF4Oo79iDXuL5/0ttZwg2f/5U52iv1cDc` and
  `$argon2i$v=19$m=256,t=2,p=2$c29tZXNhbHQ$T/XOJ2mh1/TIpJHfCdQan76Q5esCFVoT5MAeIM1Oq2E`. Compare them with its `test.c` first.
- Answers without a body (`HEAD`, 204, 304) and HTTP/1.0 on a kept connection: no test at all. A body too many spoils the next answer.
- A kept connection that the server closed between two requests is asked again ([web.md](../standard_library/documentation/web.md)).

**Values**

- Numbers with the same bits in a union: `union Amount { Integer Float Boolean }`, where 1 and `true`, 0 and `false`, 0 and `0.0` must differ
  ("Values of different classes are never equal"). Also as an attribute, in a list and with `contains`.
- `counter + bumped()` where `bumped()` changes `counter`, in both builds. No page says which is read first, so Mortaro decides. The fix
  `swapped_comparison` turns such sides around.
- A chain of 100,000 objects under `deep_copy()` and `==`. Only freeing one is tested.
- A `Double` near 2^63 into a `Long`, and near 2^64 into an `UnsignedLong`.

**Library**

- Numbers in place in a `Buffer`: 17 functions `write_…_at`, two of them called anywhere. No old or new test writes a big endian one in place.
- Packed data from other programs. These should pass, and are three ways no test takes: `eAEBBQD6/2hlbGxvBiwCFQ==` (zlib, stored) and
  `H4sIHgAAAAAC/wIAYWJuAGMAN2vLSM3JyQcAhqYQNgUAAAA=` (gzip with every header field) are both `hello`, and
  `eNodisERADAMgmYFm/1XaKIvDpQHASSlcvQMFzt7Wg9TMVs+utMW6A==` (zlib, dynamic) is
  `badaacaaabacdaacacaaabcbbaabaaadaaaaaaabaacaabcbaaeaaaaaedaa`.
- `sine` far out: of 10^22 as a `Double` it is -0.8522008497671888. Nothing beyond small angles is asked.
- An object placed below itself in a tree must stop ([tree.md](../standard_library/documentation/tree.md)).
- A C function that calls back with more arguments than registers: ten decimals, eight numbers and the context at the end.

**Optimiser**: answers are tested, but nothing notices when one of these is lost or goes too far

- `setup_list_calls` and its proof `setup_lists`: only the case where it must stay out.
- `split_classes`: answers only, and no object that holds `true` on one way and `false` on the other.
- `folded_dictionaries`, `power_divisions`, `remainder_tests`, `version_coalescing`, `edge_copies` (no program swaps two numbers in a loop).

**Compiler**

- Hot reload: a save that changes how many object literals of one form a function has, and new tags in a constructor that does other work after its
  first tag. Both refusals exist (`validators/command_line/hot_reload/validator.spite`), no test shows them.
- A mistake in a package is told and its file left alone. About 60 errors exist only for that, and one test shows one of them. A package with `let`,
  `++`, `&&`, `new` and `a ? b : c` shows many at once.
- Errors that no test shows: a class and an enum of one name in a folder (`member_clash`), an attribute added to `String` whose default makes a text (`recursive_default`),
  `Integer.maximum = 3` (`constant_assigned`), `build.release = true` (`build_write`), `value.to_json()` (`json_call`), overlapping loads.
- `if reader.skip(2) { reader.read(4) … } else { reader.read(4) … }` is refused with "compute it once before the 'if'", which would read before the
  skip. `check_chain` in the validator `repeated_branch_call` doesn't look at the condition.
- The cache's cleaning: a pack older than 30 days goes, one used today stays, and a `joining/` folder left behind stops nothing.
- `spite --connect` typed by hand, over several lines. Only `--command` is tested.

**Open bugs without a test.** Each issue holds its program: #1708 (a folder named `null`, silent), #1701, #1702, #1705, #1706, #1605, #1480, #1694, #1700,
#1319, #1528, #1668, #1667, #1659, #1699, #1703.

## Tests to drop

Fifteen, each opened and held against the one that covers it. None was deleted.

**How to confirm one:** both have to pass. Then break what the test is about in the compiler or the library, and see that the one that stays fails.
A search for the name shows whether a page links to it.

Old programs (`specification/tests/`):

| Drop | Why | Stays |
|---|---|---|
| `overflow_halts_debug_memory` | the same program, flags and output | `integer_overflow_debug_memory` |
| `overflow_halts_optimized` | the same program, flags and output | `integer_overflow_optimized` |
| `integer_overflow_optimized` | the same but for `--optimized`, which "changes nothing" (`spite --help`) | `integer_overflow` |
| `unsigned_overflow_optimized` | the same | `unsigned_overflow` |
| `crash_scope_values` | the same program and output | `crash_report_values` |
| `folder_union_named_through_its_class` | the same program and output | `entry_union_named_from_another_namespace` |
| `remainder_by_zero_halts` | the same stop, without the good answer before it | `fn_remainder_by_zero_halts` |
| `moving_files_and_folders` | a rename and a refused one, both there | `moving_files` |
| `dictionary_tasks` | adding, replacing, a missing key, `values()` | `dictionaries` |
| `number_keys_tasks` | keys, one removed, joined | `number_keys` |
| `letters_of_a_word` | the same walk over two of its four letters | `rune_members` |
| `time_period_weeks` | two weeks are 14 days | `calendar_math` |
| `dictionary_changes_doc` | four of its changes, without the values | `dictionary_tells_its_changes` |

New tests (`tests/`):

| Drop | Why | Stays |
|---|---|---|
| `dictionaries`: `test_operator_call_on_a_dictionary` | the same program and answer | `test_function_direct_dictionary_get_at` |
| `functions`: `test_maths_value_function_on_class` | the same program and answer | `test_maths_function_on_class` |

### To merge

| Tests | Into |
|---|---|
| `strings`: `test_classes_private_function_full_text`, the same program as `functions`: `test_classes_private_function` | one, in `functions` |
| `settings`: `test_underscore_setting`, a shorter expected text for the same mistake | `test_underscore_flag_exact_words` |
| `settings`: `test_compiler_flag_mode`, `test_compiler_flag_output`, `test_no_lint_flag`, `test_unknown_compiler_flag`: one message with four names, which breaks four times when `Build` gains an attribute | one test, with the whole message for one flag |
| `test_literal_conversion_refused_in_check`, `…_in_development`, `…_in_hot_reload`, `…_in_repl` (`constructors` and `settings`) | one test that asks with each of the flags |
| `functions`: `test_a_mistake_in_a_function_nobody_calls_is_refused_by_check` and `test_an_uncalled_function_is_checked`; `failure`: `test_folded_crash_checked` and `numbers`: `test_folded_crash_numbers`. Each pair differs only in `--validate-unreached` alone or with `--build` | one test each, asked both ways |
| `watch_folder`, `ip_address_forms`, `udp_waits` | `file_watching`, `ip_addresses` (keep the IPv6 address written as a literal), `datagrams` (keep the wait in a function that is called) |

### To repair

These pass, but not for the reason in their name:

- `packages`: `test_reopened_variable_type_written` is the same program as `test_reopened_variable_type`. Its attribute was probably meant to have its type
  written out (`var level: String = "one"`).
- `settings`: `test_setting_value` and `test_bare_flag_not_boolean` say that they give a wrong value and a bare flag, but `volume` stands in
  `Environment`, so both only show that `--volume` is unknown. With `volume` in `spite/build.spite` they would test what they say.
- `packages`: `test_a_package_file_is_left_to_its_own_compile` expects that the package's file **is** changed.
- `a_float_remainder_is_the_double_remainder_narrowed`: its `wide_…` values were meant to be a `Double`, but a decimal is a `Float`, so it asks what
  `float_remainder` asks.
- `string_code_at_edges` stops at the first bad place, so its line for `-1` never runs. `string_byte_at_negative` has that one.
- `a_refused_write_keeps_the_file` and `a_write_another_program_locks_out_keeps_the_file` pass whether the
  lock refuses the write or not: they only ask that the file holds what the answer says. Windows has to answer `false`, and a test can ask that.
- Twelve old programs give their answer only as an exit code: `and_if`, `and_value`, `boolean_layout`, `branches`, `divisions`, `exit_code`,
  `generic_collections`, `if_only`, `numbers`, `objects`, `or_if` and `sum`. D5666 ends that, so each needs a `crash`, or goes where a value test has it.

## Well covered

Nothing to do here for now. By reading and by counting:

- `List`, `Dictionary` and `Observer`: more than 150 programs, with long random runs against a plain copy.
- Number casts, all ten types against each other, and shifts and bits at every edge.
- Hostile requests to `Http.Server`, header injection, limits and slow clients. Reading JSON, with 20,000 damaged texts.
- Assignment order, short circuits, and proofs that a call or a write ends (135 tests).
- Bands and locks (more than 100), priority queues, fused chains, rotations, paired numbers.
- Hot reload (163 programs), packages (about 143), settings (42), the REPL (48). Every compiler flag has a test.
- Foreign calls with structs of 23 shapes. mortaro/spite#1579 looks mostly done: nine `runs_on.txt` are left.
- Nearly every `fixed:` message. Of the 83 bugs closed since #1400, 77 name a test that exists.

There is little to drop because there is little that repeats. A script compared the programs of all 5,600 tests with their names taken out. 72 groups of old
programs are alike, nearly all of them one program in two builds, which is what
[the skill](../compiler/skills/compiler/SKILL.md#test-the-compiler) asks for, and 22 groups of new tests share a program, most with other flags.

## Not judged

- Whether any test passes today, and whether a suspected bug is real.
- Whether the 571 tests that so far exist only on Mortaro's computer cover something here. They are said to be conversions of old programs, so a gap in the
  old programs is one there too.
- Windows: certificates, the window, the console. Threads that meet at a bad moment. Reflection beyond a look, and the proofs matched only by a script.
- How long the compiler takes. Ten closed bugs about time and size have no test that measures (#425, #737, #781, #782, #802, #803, #812, #857, #881, #1600);
  mortaro/spite#1606 is the plan for that.

## How it was counted

| | Number | How |
|---|---|---|
| tests in `tests/` | 2,090 | `grep '^ *func test_'` outside of `.programs`, before this branch added seven |
| of these, that compile a program | 2,087 | a `Compiled(…)` in the function |
| `is_refused`, `is_healed` | 1,578 and 511 | the same script. One function may have both |
| old programs that run | 3,487 | folders in `specification/tests` |
| old programs that are refused or healed | 27 | folders in `specification/conformance` |
| titled programs in the pages | 501 | blocks with a `title=`, which the old runner compiles and runs |
| messages of the compiler and the library | 3,120 | texts of two spaces or more. 1,360 stand in a test. Most of the rest is no message: code the compiler writes, or the name of a fix |
| public members of the library | 1,475 | without what only the system or the reload uses. 88 are named in no test, 72 of them on no page either. A name that is found is no proof |
| suspected bugs on this page | 21 | none run |
