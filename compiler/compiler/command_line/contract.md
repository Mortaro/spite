# command_line

The settings a run is given.

`command_line.spite` is the entry: `CommandLine`'s `run()` reads `Settings()`, names the program's folder and entry
(`program_folder`, `program_name`), chooses the build (`choose_the_build`: without `--release`, on Windows, the
development build, `--development` and `--hot-reload` unless given, D4700), and removes the last build unless the run
is a reload or a `--validate-unreached`, and a port file a run before it left (`.spite/build/<name>.repl_port`, D4702).
`connect.spite` answers the connect flag, read from the flags given (not a typed setting, since a bare one finds
the port in the port file of the folder it runs in), handing the port, or the port file's text, to
`validators/command_line/connect_port` and what the socket answered to `validators/command_line/connection`, `settings_file.spite` reads the `.env` file and
`reload_host_reader.spite` reads a running program's manifest, and `quick_call.spite` answers a REPL line that only calls
a function of the entry with literals without compiling anything (`documentation/hot_reload.md#a-line-that-only-calls-a-function`). `compile_server/` is the compile server a `--hot-reload` or REPL run starts beside the program (its own `contract.md`). `library_folder.spite` finds the standard library
(`--standard-library-path`, else the volume of the library the compiler preloads when it is built) and what it
holds, which `validators/command_line/standard_library` judges before `Mapping.StandardLibrary` keeps it.

## What it answers

`Settings()` reads the compiler's own settings, declared in `spite/environment.spite` like any program's (D1812, D1813, D1815):
the library's plain walk fills and checks each from its flag or its variable, cast to the setting's type, and refuses a
word given by position. The compiler's `Environment` replaces the library's `_refuse_the_undeclared` (a reopening
replaces a body like any class's) so that it refuses only a word given by position, and hands every flag given through
`given_flags()`; `known_flag` checks the ones that name no compiler setting against the `Build` the program declares
(`validators/command_line/known_flag`), since only the program's own spite/build.spite says which those are (D5056).

- `folder`: always `.`, the folder the compiler runs in (D1775).
- The compiler's own settings are the typed fields of its `Environment` (`environment.hot_reload`), read and
  checked by the library's walk; a `Build` option the program's own spite/build.spite declares is written into the same
  field (`Environment.take_an_option`), and `CommandLine.is_decided` says whether a setting was given or so declared
  (D5055). Nothing reads them as text: `BuildPlan` decides from them, and `Environment.handed_settings()` writes them
  back as flags only for the process a reload or a compile server starts.
- `build_values`: each flag given that names no compiler setting, a field of the program's own `Build`, as written;
  a field with no flag is read from its variable (`PLAYER_COUNT`), then from the `.env` file of the folder built
  (`SettingsFile`, which build conditions read too). `build_constants()` adds every setting the program may read as
  `Build.x`, as the text its build conditions and constants are folded from. `written_flags` and `bare_flags` as written.
- `CommandLine.runs_the_program()`: neither `--validate-unreached` nor `--build` was given, so the program is run once it is built.
- `release`: from `--release`, the compiler's own flag (not a `Build` field): the optimised build. With
  `--development`, `--hot-reload`, `--repl` or `--repl-port` it is refused (`known_flag`'s `check_the_release`).
- `writes_high_ir`: from `--high-ir`, a Boolean; the whole program's high representation is written to
  `.spite/build/<name>.high_ir.txt`.
- `writes_low_ir`: from `--low-ir`, the same for the low representation, `.spite/build/<name>.low_ir.txt`.
A reload reads the running program's manifest (`reload_host_reader.spite`) and hands each line, and what cannot be read, to
`validators/command_line/hot_reload`; a program the system cannot start is decided by `validators/command_line/runnable_program`.
A fix found after building restarts the compile on the fixed files: `fixes/fixes.spite` runs the compiler again with the
flags it was given, in the same folder and environment, and ends this run with that run's exit code (D1833).
`Build.program` is the full path of the folder built. The program it runs is given no flags: its settings come from
the environment.

## The flags

`spite/environment.spite` declares every flag once, a line each, `var verbose = false`. Nothing else lists them: `Settings()`
walks `Environment.attributes` and reads each by its type, and `Environment` answers by name what the rest asks
(`flag_names()`, `is_build_option`, `is_output`, `is_the_compilers_own`, `is_read_without_a_library`,
`is_left_out_of_a_reload`, `is_connection`). A flag that no group names is a plain flag of the compiler: read, checked as
its type, and never asked of the program's `Build`. The groups are the private lists of the file, each entry a name
the compiler checks (`Environment.attributes["validate_unreached"].name` is a compile error for a flag that does not exist), so a
removed or misspelled flag stops the build instead of being ignored. A flag joins a group only to say more about it:
`_outputs` change nothing the program does, `_program_options` are the ones a program reads as `Build.x`,
`_other_build_reads` the three more `Build` reads (`final_classes`, `desugar`, `target_operating_system`), `_without_a_library` the two a program with no `Build` takes, and
`_connection` the flags of the connect flag (`connect` itself is no attribute: `connect_flag()` names it, and
`Connect` reads it from the flags given). `scripts/flag_is_one_line.sh` builds a copy of the compiler with one more flag and checks it is read, checked and refused.

## What it does not do yet

The original's options (`--validate-unreached`, `--build`, `--executable-path`, the program's own `Build` and `Environment`
settings, and the exact texts it refuses each one with) are issues labelled `tools`.
