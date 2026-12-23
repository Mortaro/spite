# compile_server

The compile server a `--hot-reload` or REPL run starts beside the program (`documentation/hot_reload.md#a-compile-server-translates-a-changed-body-alone`).

`launch.spite` writes the batch file that starts the server and the watcher that stops the server and its start loop when the program ends (`documentation/hot_reload.md#a-compile-server-ends-with-its-program`), `kept_build.spite` starts the kept build, `server.spite` builds
the program once, keeps it and answers on a local port, `client.spite` is a reload compile's question to it, and
`quick_reload.spite` translates the changed bodies alone, or answers `full`; `swap_checks.spite` runs the checks after a
swap and the checks of a typed line, and lists what a check refuses;
`file_shapes.spite` writes what a file declares, which a changed body leaves the same;
`before_the_line.spite` holds what a typed line changes, and puts it back when the line is refused;
`grown_types.spite` finds the functions to lower again when a type holds a new class; `studied_writes.spite` tells what a rebuilt function writes that it did not, and a drop no longer kept local; `kept_cycles.spite` tells when classes the program runs may newly hold each other in a ring; `differences.spite` names what the whole-program studies answer differently.

A development start goes through the server (`documentation/development_builds.md#how-a-start-runs-today-step-4`): `launch.spite`
starts the batch whose first line runs the server with `--writes-the-start` and waits for `<name>.development_start`
or `<name>.development_start_ended`; `server.spite` then writes the executable with most bodies left to their first
call, and `first_calls.spite` answers a function's first call (`first <room> <start> id=<id>`) with a reload library
holding it and what it calls, and keeps the start profile. It keeps each library by the room address it was asked
for, and answers `behind` with that library to a process that asks from an address already written (another
process of the same executable).
