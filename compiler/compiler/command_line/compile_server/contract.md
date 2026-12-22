# compile_server

The compile server a `--hot-reload` or REPL run starts beside the program (`documentation/hot_reload.md#a-compile-server-translates-a-changed-body-alone`).

`launch.spite` writes the batch file that starts the server, lets it rest for the next run of the same build or stops it when the program ends, and takes a resting one (`documentation/hot_reload.md#a-program-started-again-reuses-its-compile-server`), `kept_build.spite` starts the kept build and marks it, `server.spite` builds
the program once, keeps it and answers on a local port, `client.spite` is a reload compile's question to it, and
`quick_reload.spite` translates the changed bodies alone, or answers `full`; `swap_checks.spite` runs the checks after a
swap and the checks of a typed line, and lists what a check refuses;
`built_texts.spite` keeps the text each function was built as and what a rebuilt one reads now, `class_skeletons.spite`
tells whether a class changed more than its bodies, and `study_differences.spite` names what a study of the whole
program answers differently;
`grown_types.spite` finds the functions to lower again when a type holds a new class; `studied_writes.spite` tells what a rebuilt function writes that it did not, and a drop no longer kept local.

A development start goes through the server (`documentation/development_builds.md#how-a-start-runs-today-step-4`): `launch.spite`
starts the batch whose first line runs the server with `--writes-the-start` and waits for `<name>.development_start`
or `<name>.development_start_ended`; `server.spite` then writes the executable with most bodies left to their first
call, and `first_calls.spite` answers a function's first call (`first <room> <start> id=<id>`) with a reload library
holding it and what it calls, and keeps the start profile. It keeps each library by the room address it was asked
for, and answers `behind` with that library to a process that asks from an address already written (another
process of the same executable).
