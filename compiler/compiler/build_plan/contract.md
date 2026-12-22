# build_plan

The one place a build's mode is decided ([development_builds.md](../../documentation/development_builds.md#9-why-the-architecture-stays-clean),
D4531): the plan is made from the flags, and it chooses which passes and proofs run and the settings each is given.
A pass or proof never tests the mode itself.

- `build_plan.spite`: the entry, `BuildPlan(flags)`. The build has one plan, `CommandLine.plan`: `command_line` decides
  it from the flags (`decide`) once they are read and again once the program's `Build` is read (and the compile server
  when it names the reload address), and hands that one plan on: `Symbols` and `HighIntermediaryRepresentation` take
  it as a parameter (the symbol table's `plan`, the building context's `plan`, which the lowering reads through the
  high program). No stage makes a plan of its own. `kind` is one of `release`, `validation` (`--validate-unreached` without `--build`), `development`
  (a build without `--release` on Windows, which `CommandLine.choose_the_build` gives `--development` and
  `--hot-reload`, D4700; or `--development`, `--hot-reload`, `--repl`, `--repl-port`), `reload` (a reload compile or the compile server) and
  `typed_line` (a reload with a REPL session). Beside it, what the stages not moved yet still ask (steps 2b and 2c of
  mortaro/spite#860): `holds` (an inspectable build, D1384), `swaps` (a build that swaps code), `has_a_session` (every build that swaps code for Windows has one and
  listens on a port, a chosen one unless `--repl-port` names it, D4690; for Linux only `--repl` or `--repl-port` asks one), `calls_quickly` (only `--repl` or `--repl-port`
  asked: the session calls the entry's functions without compiling, which builds every one of them, D4703), `translates_alone` (a lowered build that swaps code) and `starts_a_development_program` (the
  judges run after the start). `proofs()`, `high_passes()` and `low_passes()` answer the plan's lists; `class_layout()`, `call_shape()`, `value_allocation()`, `block_keeping(low)`, `session()`, `program_writing()`, `program_reading()`, `lowering_additions()` and `reloading()` the implementations the layout and the generators are given (below); `windows_generator(low)` is the Windows generator made with them and `crash_rescuing()`; `linux_generator(low)` the Linux one, with `linux_crash_rescuing()` and whether it carries every system routine.
- `proof_list.spite`: the proofs `Proofs` runs, in order. An inspectable build leaves out `setup_lists`; a
  build `--repl` or `--repl-port` asks for leaves out `every_attribute_is_read` (D5301); a reload's compile judges it in
  a session (`in_a_session`: nothing removed, a public attribute told without stopping, D5287). `proofs_after_a_swap()`
  leaves it out: the checks after a swap judge the read sets the compile server keeps instead.
- `high_pass_list.spite`: the high passes and the proofs registered among them, in order
  ([architecture.md](../../documentation/architecture.md#the-high-passes-in-order)). An inspectable build leaves out the passes
  that need the whole program and runs `unsubscribed_observers`' `HeldOwners` and `ToldWhenSubscribed` and `constant_texts`' `MadeEachTime`
  in their place; a build that translates each function alone leaves out `fused_chains`, `banded_loops`,
  `embedded_attributes`, `inline_items` and `lent_attributes`, and runs `taken_parameters`' `NothingTaken`
  ([hot_reload.md](../../documentation/hot_reload.md#a-build-that-swaps-code-translates-each-function-on-its-own)); a build that
  swaps code leaves out `alone_counts`.
- `low_pass_list.spite`: the low passes, in order ([architecture.md](../../documentation/architecture.md#the-low-passes-in-order));
  a build that holds its functions (a development build, swapping or not) runs none.

## The settings each stage is given

| setting | given to | from the plan |
|---|---|---|
| `may_build_worklists` | `proofs/fixpoint_loops` | not inspectable |
| `folds_the_steps` | `high_optimization_passes/folded_lookups` | does not swap code |
| `shrinks_every_class` | `high_optimization_passes/untouched_attributes` | not inspectable |
| `trims_each_constructor_alone`, `reads_every_attribute` | `high_optimization_passes/replaced_defaults` | translates alone; inspectable |
| `lowering_settings()`: `shares_the_empty_room`, `follows_parameters`, `passes_foreign_faults` | `low_intermediary_representation/lowering` | does not swap code |
| `lowering_settings()`: `marks_every_suspect`, `frees_every_cycle_at_the_end`, `names_its_state` | `low_intermediary_representation/lowering`, `lowered_program` | swaps code ([architecture.md](../../documentation/architecture.md#the-lowering-is-given-its-settings)) |
| `lowering_settings()`: `checks_the_memory` | `low_intermediary_representation/lowering` | `--debug-memory` |
| `lowering_settings()`: `watches_the_counts`, `forgotten_class`; the two passes that place an object inside its holder left out | `low_intermediary_representation/lowering`; `high_pass_list.spite` | `SPITE_WATCHES_THE_COUNTS` in the environment, for tests alone ([architecture.md](../../documentation/architecture.md#a-test-build-watches-every-count)) |
| `lowering_settings()`: `settles_after_a_reload` | `low_intermediary_representation/lowering` (intrinsics) | swaps code |
| `folds_every_build_setting` | `high_intermediary_representation/building` (the build setting reads) | not `--hot-reload`, `--repl` or `--development` (a live build folds only the library's options) |
| `fallback_trace_streams` | `high_intermediary_representation/building` (crash sites) | 1 with `--trace-fallbacks`, else 0 |
| `names_crash_sites_briefly` | `high_intermediary_representation/building` (crash sites) | `--optimized` |
| `follows_the_compared_flows` | `high_intermediary_representation/building` (compared flows) | not inspectable ([proofs.md](../../documentation/proofs.md#a-function-value-is-compared-only-with-the-functions-that-flow-to-the-comparison)) |
| `leaves_replaced_defaults_uncompared` | `high_intermediary_representation/building` (placeholder defaults) | not inspectable ([proofs.md](../../documentation/proofs.md#a-function-taken-only-as-a-replaced-default-is-never-compared)) |
| `watches_the_folders` | `high_intermediary_representation/building/reload` (the reload point watches the program's folders) | `--hot-reload` |
| `checks_the_loaded_files` | `proofs/reload_changed_classes` | a session without `--hot-reload` |
| `needs_the_fault_frames`, `reports_through_the_rescue` | `high_intermediary_representation` (the builder) and `high_intermediary_representation/building` (reports) | swaps code |
| `has_a_running_program` | `proof_list.spite`, `high_pass_list.spite`: the two reload proofs are listed only then, and take the running program's host as given | a reload with `reload_at` (the compile server's first build has none, D4872) |
| `live_settings()`: `names_tags_by_place`, `keeps_every_brace_live`, `keeps_every_setter`, `dispatches_the_writes`, `assembles_again`, `passes_tags_again`, `listens_to_reloads` | `abstract_syntax_tree/markup` (through `symbols` (desugaring)), the desugared cache key | `--hot-reload` or `--repl` ([architecture.md](../../documentation/architecture.md#markup-is-given-its-live-hooks-by-the-plan)) |

## The implementations each stage is given

| contract | given to | every other plan | a plan that swaps code |
|---|---|---|---|
| `Generators.X64.CallShape` (`call_shape()`) | the target's generator, its emitter, small blocks and vector kernels | functions aligned to 16, called directly, constants read-only | `jmp [slot]` at each start, aligned to 32, routine calls noted, every label writable |
| `Generators.X64.ValueAllocation` (`value_allocation()`) | the target's emitter | registers allocated, except a held development build, which keeps each value in its own frame slot too | each value in its own frame slot |
| `Generators.X64.BlockKeeping` (`block_keeping(low)`, from what the lowering laid out) | the target's small blocks | the allocator's own state, nothing listed | the lowering's walked state, class tags kept, chunks and large blocks listed for a reload's walk |
| `Development.SessionWiring` (`session()`) | the builder and the reload point's source writer | (no reloader is added) | `Development.Session` when the build has a session (`reads_the_console`, `repl_port`, `continues_a_session`, `answers_in_the_server`), else `Development.NoSession` |
| `Outputs.ProgramWriting` (`program_writing()`) | outputs | `ExecutableWriting` | `HostedExecutableWriting` on Windows; `ReloadWriting` for the reload plan |
| `Symbols.ProgramReading` (`program_reading()`) | symbols | `ReachedFiles` | `EveryFile` (also for `--validate-unreached`) |
| `LowIntermediaryRepresentation.LoweringAdditions` (`lowering_additions()`) | the lowering | `NoAdditions` | `Development.ReloadAdditions` |
| `Development.Reloading` (`reloading()`) | the builder, once it is quiet | `NoReloader` | `AddedReloader`: `Spite.ReloadPoint` and the session's prompt |
| `Generators.WindowsX64.CrashRescuing` (`crash_rescuing()`, set by `windows_generator(low)`) | the Windows emitter, its runtime routines | `StoppedCrashes`: a crash ends the program (`ExitProcess`) | `RescuedCrashes`: the rescue routines, a crash goes to `_crash_rescue` |
| `Generators.LinuxX64.CrashRescuing` (`linux_crash_rescuing()`, set by `linux_generator(low)`, with `carries_every_routine`) | the Linux emitter, its runtime and system routines | `StoppedCrashes`, and only the system routines the code calls | `RescuedCrashes`, and every system routine, so a reload library may call any |
| `HighIntermediaryRepresentation.Layout.ClassPlacing` (`class_layout()`) | `high_optimization_passes/layouts_by_use` (the `Layout` it makes) | `Packed`: every class laid out in place | `Movable`: the program's classes laid out to move, class ids seeded from the running program |

([architecture.md](../../documentation/architecture.md#a-call-shape-and-a-value-allocation-are-chosen-by-the-plan))
