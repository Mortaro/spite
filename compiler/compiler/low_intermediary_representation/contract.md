# low_intermediary_representation

The program as functions of blocks of instructions over virtual registers, once the high passes have decided everything.

- `low_intermediary_representation.spite`: the entry, `LowIntermediaryRepresentation(high)`; its `run` lowers every reached function into a `lowered_program.spite`. It also declares `ObjectHeader`, where an object's class number is and how it is read (`counted_header.spite` when the allocator counts each allocation, `tagged_header.spite` when the layout tags classes, `plain_header.spite` otherwise); the lowering picks one, and the loop invariants and the frame study ask it instead of testing the counted allocator. `CheckPointing` says whether loops and waits check the reload point and how `Program.sleep` is lowered (`uninterrupted.spite` here, `Development.CheckPoints` in a build that swaps code); `ObjectFinding` says how a reload's settling finds the live objects (`live_list_finding.spite`, or `walked_block_finding.spite` when the blocks are laid out to be walked).
- `lowering`: the builder, one file per concern.
- `no_additions.spite`: the `LoweringAdditions` of a build that does not swap code: none ([architecture.md](../../documentation/architecture.md#the-lowering-is-given-what-a-development-build-adds)).
- `lowering_settings.spite`: what the plan tells the lowering (`program.settings`, [architecture.md](../../documentation/architecture.md#the-lowering-is-given-its-settings)); the lowering never asks the mode.
- `instructions`: one file per instruction kind. An instruction does one job: a run-time halt is an instruction of its own (`instructions/stop.spite`, and `instructions/check.spite` right after the `Arithmetic` it guards, with nothing between them), never fields on the operation (D1939).
- `checks.spite`: what a pass asks of an arithmetic and its check (`check_after`, `is_checked_at`, `end_of`, `operation_count`).
- `vector`: the vector instructions.
- `low_function.spite` and `low_block.spite`: a function and its blocks.
- `lowered_unit.spite`: what the lowering of one built function wrote, with data labels of its own; `lowering/unit_join.spite` joins the units into the program in the order of the built functions (documentation/development_builds.md, "A function's lowering writes only its own unit").
- `placed_objects.spite`, `proven_tests.spite` and `register_ranges.spite`: the facts a proof records on a function; `call_frames.spite`: the frame of a call.
- `alone_copies.spite`: which functions get a copy for the code run alone (no lock on its counts), decided once for every target (D4431); each target's emitter writes them.
- `uncounted_rooms.spite`: run once every function is lowered, it crashes on code that counts, keeps or asks the class of an object laid inside its holder ([optimizations.md](../../documentation/optimizations.md#nothing-counts-a-room)), a fault of the compiler.
- `written_functions.spite`: run once the low passes end, it crashes on a call of a function the program never wrote, a fault of the compiler.

It only lowers: every decision the lowering reads was recorded by a high pass.
