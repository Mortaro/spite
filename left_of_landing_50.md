# What landing 50 left open

The boxes of these issues, each with the test that shows it. **Only what does not say `shown` is yours.** Landing 50 is on `master`. Your message names the issues; how you work stands in `old_issues.md`. Begin from `landing_51`.

## #1797: 4 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| a run learns what its tests take | `Tests.Testing.TestingTests.test_a_test_run_counts_what_the_programs_of_a_test_hold`, both | shown | Windows. The Linux test `test_a_test_run_tells_what_its_tests_take` is skipped here |
| runs and compiles share; two runs at once both finish | `Tests.Testing.TestingTests.test_a_test_run_writes_its_claim_only_when_a_test_starts_or_ends`, both | partly | a run heeds another's claim (written by the test). No test starts two runs. A plain compile tells nothing (pull request 2007, "Left") |
| fewer tests while something needs memory; a large one gets its turn | the same test: one test at a time under a claim that leaves no room | partly | "until there is room again" is not asked: remove that claim and see more tests start |
| a test out of memory or time beside others is repeated alone | none; D5774 and D5674 leave only memory | partly | measured by hand on Linux (pull request 2007), no test |
| 8 GB and two processors finish the same suite | none | open | measured for part of the suite only |
| no flag, no order; the page says so | `documentation/testing.md`, "A run starts as many tests at once..." | shown | |

Commits: `c62a2fc8c`, `f1ae6ef7f`, `515e03ce2`, `35f114a35`, `039f970d4`, `2ec9af45d`, `65a069086`, `09389e518`, `b10049b20`, `e75464e21`, `311e44c92`

**Verdict:** open

## #2043: 2 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| a test program gets a free port (`listen_at_a_free_port`, `--repl-port=0`) | tests take a port with their own helper `FreePort` | partly | D5830 names `listen_at_any_free_port()` and `port`; the library has neither yet |
| no test names a fixed port, and `tests/style` says so | `Tests.Style.NoTestNamesAFixedPort.test_no_test_names_a_fixed_port`, both | shown | |
| two whole runs of `reloading` and `packages` at the same time pass | none | open | the l50b runs of the two didn't overlap |

Commits: `f0cd035f9`, `bdb97b9d5`

**Verdict:** open

## #1588: 2 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| release: attributes, functions and arguments are data, a walk takes no memory | `Tests.Reflection.ReflectionTests.test_what_a_class_says_takes_no_memory_in_a_release`, both | partly | a program that reads a function's arguments or `returns` still gets a fill in code (pull request 2028, "Left"); the test reads neither |
| development describes only the class asked | `Tests.Reflection.ReflectionTests.test_asking_one_class_describes_only_that_class`, `..._without_hot_reload`, both | shown | |
| a description that can't be data is let go, or the issue says why not | none | partly | the reason is only in pull request 2028; post it as a comment on the issue |
| the same object each time, a reload updates it | `Tests.Reloading.ReloadTests.test_hot_reload_tells_a_held_class_what_changed`, both; the release test above | shown | |
| memory test for each build; size and time before and after | the tests above; pull request 2028's table | shown | measured; instructions counted in place of time (D5674) |

Commits: `3a06443ce`, `c93d39c43`, `e1fa53f7d`, `689f95ba6`, `fe5438809`, `034d2b5d7`

**Verdict:** open

## #1393: 3 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| measure what a start after a fix does again | the table in pull request 2052 | shown | measured |
| all fixes of one kind found in one pass, also those another fix makes possible | none | partly | an attribute read only by a removed local takes one start more (pull request 2052, "Found") |
| errors that need only the files are told together | none | partly | tried by hand in pull request 1858; no test |
| fixes in several late stages take at most two starts | `Tests.Compiling.CompileTests.test_fixes_of_three_late_stages_take_two_starts`, both | partly | the program of the second row takes three |

Commits: `51c57b167`, `b2a6f3ba4`

**Verdict:** open

## #1119: 5 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| machine code confirmed one at a time, timed in a benchmark | `Tests.Counting.CountedTests.test_counted_solver`, both | partly | counted, not timed; `Matrix4` not looked at |
| share of a Slop frame measured | comment of 2026-12-22 | shown | measured |
| the pass, on 2, 4 or 8 numbers | `Tests.Optimizing.OptimizerTests.test_values_of_a_solver_are_computed_in_pairs`, `Tests.Optimizing.OptimizerTests.test_neighbouring_numbers_are_computed_in_pairs`, both | partly | pairs only |
| same bits, and a stop in the same place | the first of those tests: 19008 compared, 0 wrong | partly | no case that stops |
| without AVX2, the 4-wide instructions | none | partly | pairs need SSE2 only; no group of four exists |
| left alone where it costs more | the same test: a lone distance is not paired | shown | |
| built once for Windows and Linux | the pass has no system code | shown | |
| spec tests, benchmark, section with times and size | tests above; `optimizations.md` "Two neighbouring numbers stay side by side between blocks" | partly | counts and an unchanged size, no times |

Commits: `7db3a9077`, `3d90af0ec`, `bea9a6890`, `d5a7ce7d6`, `e4305d589`, `a8a278f07`, `0a4a771c1`, `cde55c859`

**Verdict:** open

## #1429: 12 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| a negative index counts from the end | none | open | not built |
| a `Dictionary` key stays a key | none | open | no test asks `ages[-1]` |
| an index proven 0 or more costs nothing new | none | open | |
| `position < count` alone proves no read | none | open | |
| measure first what is newly refused | pull request 2012: 5684 reads, 273 with lower bounds | partly | Slop not measured |
| proven inside `if index > 0` and in a loop from 1 | `Tests.Lists.ACounterFromOneReadsThePlaceBeforeIt.test_a_counter_from_one_reads_the_place_before_it`, `Tests.Lists.ListTests.test_a_counter_from_zero_does_not_read_the_place_before_it`, both | partly | the loop only; not `if index > 0` |
| a possibly negative index is narrowed in every use | none | open | |
| the error names both ways out | none | open | |
| `first` and `last` leave `List` | none | open | both are still in `list.spite` |
| `names[names.count - 1]` written `names[-1]` | none | open | |
| `remove_*` and `Range` stay | none | partly | unchanged; nothing asks it against the new rule |
| tests, pages, skill | none | open | |

Commits: `38ea13f04`, `20467788f`, `2c0691bc5`, `156ab08b9`

**Verdict:** open

## #1192: 4 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| own list keeps its queue form in bands | `Tests.Optimizing.LoopTests.test_lists_of_its_own_object_keep_their_form_in_bands`, `Tests.Optimizing.BandsReachTests.test_a_queue_each_item_drains_in_bands_keeps_its_form`, both | shown | |
| the same for a set and a heap | the first of those | shown | |
| a shared list: not slower than in order | `Tests.Optimizing.OptimizerTests.test_two_passes_sharing_one_list_run_in_order_as_a_queue`, both | shown | |
| tests count items moved, not time | the tests above | shown | |
| the report names the loop | `Tests.Optimizing.LoopTests.test_a_report_names_the_loop_that_searches_a_list_at_once`, both | shown | |
| reach worked out from real calls; the report names the call | none | open | |
| lists lost are counted before banding | none | open | |
| `evaluate_every_function` in bands again | none | open | pull request 2063: runs in order |
| a test counts the lists kept in form beside a banded loop | none | open | |

Commits: `c1ae2ae42`, `389904e4d`, `80424f27c`

**Verdict:** open

## #1569: 7 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| walk only the ways writes go | `Tests.Optimizing.BandsReachTests.test_a_shared_object_the_passes_only_read_keeps_the_bands`, both | partly | walks every attribute read from an owned object, more than the ways of writes |
| safe where two ways meet, four cases | `...BandsReachTests.test_a_write_through_a_shared_object_keeps_its_walk`, `...test_a_write_through_a_type_the_catalog_also_holds_answers_as_in_order`, both | partly | no ring |
| 810d984d8's form runs in bands; the compiler built with 1568 taken back | the first test | partly | the compiler's build not tried |
| only the items that share run in order | none | open | |
| the report names the attribute | none | open | |
| counts of shared reads, or a copy for each band | none | open | |
| a copy of scattered data for each band | none | open | |

Commits: `c1277fd96`, `cc33ff19f`, `389904e4d`, `7312d5797`, `3ed24920f`, `80424f27c`

**Verdict:** open

## #2091: 4 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| the walk leaves out what no pass can write | `Tests.Optimizing.BandsReachTests.test_a_shared_object_the_passes_only_read_keeps_the_bands`, both | partly | an attribute a pass reads from an owned object is still walked, also when only stored on |
| the four loops run in bands again | none | open | not checked with this compiler |
| the compiler shares its lists again | none | open | |
| tests: a list no pass touches; a list one pass writes, also under another name | the test above, `...test_a_write_through_a_shared_object_keeps_its_walk`, both | partly | neither has items sharing a list that no pass touches |

Commits: `80424f27c`

**Verdict:** open

## #1541: 2 boxes are open

| Box | Test and result | Verdict | Beside it |
|---|---|---|---|
| small innermost loops start on a cache line, release only | `Tests.Optimizing.LoopTests.test_a_small_hot_loop_begins_on_a_cache_line`, both | shown | |
| `compared_set_keeps_its_index` within 2 % at four placements | none | open | not measured; needs the notebook |
| no baseline slower; code +1.5 % at most; rare loops left out | `Tests.Optimizing.OptimizerTests.test_a_loop_only_a_crash_runs_keeps_its_place`, both; pull request 2053's sizes | partly | sizes shown; baseline times not measured |
| one measurement on Intel | comment of 2026-12-30 | shown | measured |
| a test shows where such a loop starts | `Tests.Optimizing.LoopTests.test_a_small_hot_loop_begins_on_a_cache_line`, both | shown | |

Commits: `2ba2fb6ad`, `e47ed2bab`

**Verdict:** open
