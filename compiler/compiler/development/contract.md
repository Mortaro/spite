# development

What a development start decides that no other build does
([development_builds.md](../../documentation/development_builds.md#what-is-written-whole-at-the-start), mortaro/spite#866). It reads
the lowered program and changes only which functions are left to their first call; the code of every function is the
code any build of the same plan writes.

- `link.spite`: `Development.Link(low)` notes, for every lowered function, what it calls, takes the address of and
  starts a thread on (`callees`). `run(profile, buildable)` writes whole the compiler's own functions,
  the fault reports, the reloader (`Spite.ReloadPoint`, `Spite.HotReload`) with its check point, the first-call answer, what runs before the entry and everything `_start`
  reaches, with the start profile's functions and everything they reach; every other function the server can
  build again is listed in `compiled_on_first_call`.

- `development.spite`: the contracts the plan fills with a development stage (`SessionWiring`, `Reloading`).
- `added_reloader.spite`: `Development.AddedReloader()`, how a build that swaps code adds `Spite.ReloadPoint` (its
  start, check point, first-call answer and the session's prompt) once the builder is quiet; `no_reloader.spite` adds
  nothing (`BuildPlan.reloading()`). `running_classes.spite` gives each `type` the classes back that the running program
  gave it.
- `session.spite`: `Development.Session(plan)` wires a session into a build that has one: the typed session file and
  its typed lines, the program held in `start`, the loop on the console or a port, and `serve` as the prompt
  ([architecture.md](../../documentation/architecture.md#a-session-is-wired-in-by-the-plan)). `no_session.spite` wires nothing.

- `reload_additions.spite`: `Development.ReloadAdditions(plan)`, what the lowering adds in a build that swaps code
  ([architecture.md](../../documentation/architecture.md#the-lowering-is-given-what-a-development-build-adds)). It sets the
  program's `CheckPointing` to `check_points.spite` (`Development.CheckPoints`: loops and waits check the reload point,
  `Program.sleep` answers the prompt), its crash rescue to `rescued_crashes.spite` and, with the blocks laid out to be
  walked, its `ObjectFinding` to `WalkedBlockFinding`.

The compile server runs it (`../command_line/compile_server/first_calls.spite`), and the x64 generator writes the
listed functions as a call of the first-call stub (`../generators/x64/first_calls.spite`).
