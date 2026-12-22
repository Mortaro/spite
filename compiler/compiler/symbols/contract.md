# symbols

The classes of the program, read a class at a time as names ask for them.

- `symbols.spite`: the entry, `Symbols(map, folder, flags)`; its `run` answers a `symbol_table.spite`.
- `reached_files.spite` and `every_file.spite`: the `ProgramReading` the plan chose: the files the program reaches, or every file ([architecture.md](../../documentation/architecture.md#the-plan-chooses-which-files-are-read)).
- `mention_reading.spite`: a class read whose mentions still wait to be read (`documentation/architecture.md#mentioned-classes-are-read-from-a-stack`).
- `build_condition.spite`: which build conditions hold.
- `library_members.spite`: each library member the compiler builds on, named once through reflection, or as a text where reflection cannot reach it ([architecture](../../documentation/architecture.md#the-librarys-members-are-named-by-reflection)).
- `library_names.spite` and `machinery_names.spite`: the library functions that wait, the members the loaded library is checked for, and the classes the compiler writes itself.
- `preloads.spite`, `preloaded_volume.spite` and `volume_table.spite`: the volumes the program's `preload` lines make, and their files as the sorted table the lowering lays out.
- `desugaring.spite`: hands a class just read to its desugar, with the tags whose class declares `set_children` (their children are made where a brace places them, mortaro/spite#707), after marking the attributes that hold a singleton.
- `file_questions.spite`: what the file rules and the fixes may ask other classes and the file's place, each question recorded with its answer for the checked and fixed entries ([../cache/contract.md](../cache/contract.md#the-checked-entry)).
- `indexed_classes.spite`: whether a class may declare the `get_at` or `set_at` its `[ ]` calls, which decides if a walked index is rewritten (mortaro/spite#1156).
- `singleton_attributes.spite`: marks each attribute whose class is a singleton (its declared type, else the class its default makes), which the file order groups first (mortaro/spite#765).
- `read_digests.spite`: in a build that swaps code, the digest of the bytes read from each program and library file, which the kept build's manifest lists, so a file changed by anyone after it was read is a change at the next start ([hot_reload.md](../../documentation/hot_reload.md#a-run-starts-from-the-kept-build)).
- `files_on_disk.spite`: the folder name as the disk spells it, and whether a listed file is still on disk when its class is read, so a file another process moved or removed after the listing is left out instead of stopping the compile (mortaro/spite#814); `SPITE_MOVE_BEFORE_READING` names a file the compile moves away just before reading it, standing in for that process in spite_spec's test `a_file_moved_during_the_compile_is_left_out`.
- `live/watches.spite`: after every class is read, the watcher lists of mortaro/spite#675 (D2755): the classes whose attributes a live piece reads get a hidden `Observer<String>` their setters tell, and each piece its watching functions.
- `live/chain_path.spite`: for `live/watches.spite`, how a piece reads the object at the end of a chain: each step that may be null narrowed first, an entry of a list held in a local (mortaro/spite#1196).
- `live/names.spite` and `live/name.spite`: what a name written in a class stands for when it is an enum, a union or a `type`, looked up as name resolution does (the class's own first), so `live/watches.spite` never takes it for a class of the same name elsewhere (mortaro/spite#1194).
- `live/types.spite`: for `live/watches.spite`, an object read through a `type`: what its members are, and which classes of the program have them, so each can tell its writes, classes read late included (mortaro/spite#1195).
- `live/holds.spite`: for `live/watches.spite`, the pieces that read through a local (roots starting with `%`, D4500): the call after each line giving the local a value that listens to what it holds while the piece runs, the letting go at the start of each run, and the hearing that runs the piece again.
- `live/watch.spite`: for `live/watches.spite`, one object, list or node a piece listens to from the end of its constructor on; a piece with several leaves them all, then joins them all, so one change runs it once (mortaro/spite#1209).
- `live/nodes.spite`: which class a member or a lookup of a tree node answers, the class written in the lookup included (`find_first_child(Pod)` a `Pod?`), as a step of the path a piece follows (mortaro/spite#1209).
- `live/reach.spite`: which moves can change what a lookup of a tree node reads, taken from the lookup's own body: its parents, its children, its parent's children or everything below (mortaro/spite#1248, mortaro/spite#1249).
- `live/holder.spite`: for `live/holds.spite`, the members that keep what a piece holds in one place it reads: each run compares place by place with the last one and joins only what is new, so an append to a long list costs one join (mortaro/spite#1223, D5364). Lists are remembered by their observer, never stored as items of another list, which would undo the proofs about every list of their type.
- `item_places.spite`: puts the call that holds `pods[index]` right before each line reading it (mortaro/spite#1223).
- `live/operations.spite`: what an operation of a list or dictionary reads of its items (`sum_size`), whether it changes the list, and what it answers, all taken from the library's own declarations (mortaro/spite#1223).
- `live/reads.spite`: what a function of another object reads, or that it does more than read, so a brace reading `hero.total` hears exactly that (mortaro/spite#1209, D5363); `SymbolTable.live_followed` keeps each answer for the compile server.
- `repetition.spite` and `repeated_declarations.spite`: the unions and types two classes declare alike.
- `written_class_paths.spite`: for three or more classes of a folder whose names start with one word, which file writes one of them and, for `fixes/symbols/prefixed_classes`, each written name through the new folder (`Backend.HighBlock` as `Backend.High.Block`).
- `replaced_library_classes.spite`: the classes of the library a loaded folder reopened to replace one of their functions, so no later stage trusts what those functions do by their name alone.
- `loaded_mentions.spite`: before the unneeded-load fix, scans every file of every loaded folder nothing read yet for the names it writes, so a `load` stays while any file `--validate-unreached` checks names it (mortaro/spite#808).

`SymbolTable.read_the_standard_library()` adds the folder of the system compiled for, from the library
`command_line` chose (`Mapping.StandardLibrary`), as the first root after the program's, before the entry is read.
A `load` of that library is not followed: `validators/mapping/library_load` answers it fixable and
`fixes/symbols/library_load` removes it; a `load` of another library is that rule's mistake.

It reads each class through `abstract_syntax_tree`; what it finds wrong goes to `validators/abstract_syntax_tree` and `validators/mapping`.
