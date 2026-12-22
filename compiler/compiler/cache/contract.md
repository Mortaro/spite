# cache

The machine-wide store of what a build learns, shared by every build plan and every program on the machine
(mortaro/spite#865, step 3 of [development_builds.md](../../documentation/development_builds.md#2-the-cache)). It is not a stage:
it sits at a stage boundary, where a stage would run on an input it already ran on, and the stage never knows
whether its output came from here. No stage tests the build mode to use it, and no plan skips it.

- `cache.spite`: the singleton store, `Cache`. `command_line` opens it once with its root, the running compiler's
  path and the program's folder; the compiler's tree, `<root>/<compiler digest>/`, is made on first use. `entry(key)`
  answers an entry's bytes or `null`; `keep(key, bytes)` writes one; `record_of(early_key)` and
  `keep_record(early_key, record)` do the same for records. Nothing else writes in the tree.
- `command_line/cache_root.spite` (in `command_line`, the only reader of the environment) chooses the root, the
  `--cache-path` setting (D5009, mortaro/spite#897): the flag, else `CACHE_PATH` in the environment, else the
  program's `.env`, else the program's own `.spite/cache`; a relative path counts from the program's folder. It names
  no system. Programs that name the same folder share its entries.
- `compiler_digest.spite`: what names the running compiler's tree, so a new compiler starts a new tree and never
  reads an entry another compiler wrote: the digest of its source when its `.functions` names one (below), else the
  SHA-256 of its executable's bytes, hashed on every compile (never remembered under its size and time).
- `source_digest.spite`: the digest of every text a build read, which `outputs` writes into the executable's
  `.functions` (below).
- `key.spite`: a key is the SHA-256 of the stage's name, its output format's version and every input it declares,
  each written with its length. `hexadecimal.spite` writes a digest as text.
- `seal.spite`: every entry and record ends with its length and a 64-bit digest of its bytes; `opened` answers
  `null` for a file that is short, long or changed, which the store renames into the `temporary` folder and removes, so the stage runs again and
  the entry is written again. A cache can never make a build wrong; at worst it is not used.
- `byte_writing.spite` and `byte_reading.spite`: counts as LEB128, numbers zigzagged, texts written once and then
  named by their place, a flag per optional value.
- `record.spite`: the questions an entry asked about other units and the digest of each answer, kept under the early
  key (the key without the answers). The format lands with the store; step 6 is the first to write records.
- `file_digests.spite`: `.spite/file_digests` in the program's folder, `digest, length, fast hash, path` per file
  read. Every read goes over the bytes just read: when their length and their 64-bit fast hash (FNV-1a over every
  byte) are the ones kept for that path, the kept SHA-256 is taken, otherwise the SHA-256 is made anew. A file's size
  and modified time never stand for its bytes: a copy, a restored backup, `git checkout` or an unpacked archive can
  give other bytes the same size and time. A kept file with a line that does not read whole (damaged, half written)
  is dropped, and every file is hashed anew.
- `sweep.spite` and `stored_entry.spite`: once a day (`<root>/swept`), the trees of compilers unused for 30 days
  (their `last_used`), temporary files past their age, and, past 8 GB in this compiler's tree, its oldest
  entries down to 6 GB. Everything is renamed into the `temporary` folder before it is removed, so a reader never meets half a
  file; a session that loses an entry to the sweep builds it again.
- `folders.spite`: makes a folder, touches a file, removes one.
- `file_reading.spite` and `file_entry/`: the file entry and the desugared entry, below.
- `checked_files.spite`: the checked entry, below.
- `fixed_files.spite`: the fixed entry, below.

## A cache folder can be sent

A cache folder copied to another path or machine and named by `--cache-path` is reused whole (D4556): no key or
entry holds an absolute path or anything of the machine, and the compilers memo is only a shortcut keyed by the
compiler's own path, so on another machine the compiler is hashed once. Only a stage whose output differs per system
(machine code, system calls) will put the target in its key; the file entry and the desugared entry put none, so a
folder made on Windows is reused on Linux for every file both read (below).
A stage that ever keeps a lowered or generated unit puts the program's answer to whether threads can enter in its key
([`optimizations.md`](../documentation/optimizations.md#whether-threads-can-enter-is-asked-before-lowering)): a count
is plain or locked by it, so a unit kept from a program with no thread must never be reused in one with threads.
`scripts/cache_moves_with_its_folder.sh` checks a moved folder; the store's root is chosen in
`command_line/cache_root.spite` alone, so a store in the program's `.spite/` would be a change there.

## A compiler names its tree by its source

Every build notes the SHA-256 of each text it reads (`FileReading.tree_of`, every read of a class) in
`SourceDigest`, as a line `namespace, file name, digest` with no folder in it, and `outputs` writes the digest of
those lines, sorted, as the second line of `.functions`: `# source <digest>` (a crash report reads only the lines
with an offset). The texts of the library's folder for the target system (its `windows`, `linux` or `mac` folder) are left out:
they are the system calls, and the rest of a compiler is the same text on every system. So a compiler built for
Windows and one built for Linux from the same source carry the same digest, and `CompilerDigest` names the tree by it
when the running compiler's `.functions` holds the line; a compiler without it (an older one, or one copied without
its `.functions`) keeps the executable's digest. What a compiler reads of `Build.target_operating_system` only picks
paths in `command_line`, never what a stage writes.

Two compilers of one source share a tree, so a round of a fixed-point build would take what the round before it
worked out: `scripts/bootstrap.sh`, `scripts/selfbuild_on_linux.sh` and `scripts/release.sh` give each round a cache
of its own (`CACHE_PATH`, which an older compiler leaves unread instead of refusing a flag it does not know).

## The tree of one compiler

    objects/ab/abcdef0123...        one file per entry, named by its key; never changed once written
    records/cd/cdef4567...          one file per early key
    temporary/<session>-<n>         files being written, then renamed to their key
    last_used                       written by every session that opens the tree; the sweep reads its time

A writer writes into the tree's `temporary` folder, then renames the file to its key, failing if the name exists (`File.move_to`:
`MoveFileExW` without replacing on Windows; on Linux `rename` replaces it with the same bytes, which a reader cannot
tell apart). If the name exists, another session wrote the same entry first and the writer removes its copy. Two
sessions that need the same entry both build it once. No lock is taken anywhere.

## The file entry

`file_reading.spite`'s `tree_of(parsing, is_on_disk)` is where the reading of one text happens, for every caller of
`AbstractSyntaxTree.run` that reads a class (`symbols/symbol_table.spite`, `model/scalars.spite`, the compile
server's `command_line/compile_server/quick_reload.spite`). Its key is the stage `file`, format 1, the class's namespace, the class the reading
may fix and the class whose budget it checks (both empty when it does neither), whether it keeps comments, and the
digest of the text. The text's path is not in the key: a stored path is written as "the file's own path" and read
back as the path being read, so the same Slop file loaded by two games, from two folders, is one entry.

The entry holds what `run` answers: the tree (`abstract_syntax_tree/shapes`, every attribute, in the order each
class declares them) and the tokens, after lexing, parsing and the per-file marks (`StandingBraces`), before
desugaring and before any question about another class. `file_entry/tree_writing.spite` writes it and
`file_entry/tree_reading.spite` reads it back attribute for attribute; a shape that gains an attribute gains a line
in each, and the format's version in `file_reading.spite` goes up. An entry is written only when reading raised
nothing (`Diagnostics.Gathering.raised` unchanged: no problem added, told or not, and no check failed) and fixed
nothing, so a hit stands for a reading that told nothing; a text with a mistake is read again on every build and
tells its mistakes as before.

A file the read rewrote (formatted, or fixed) is parsed once more, not twice: `Fixes.write` reads the new text back
under the read's own settings (`AbstractSyntaxTree.again`) for its safety check, which prints that tree again and
compares (`check_it_reads_back`), and the read goes on with that tree (`Fixes.read_back_of`). `keep_the_read_back`
keeps it as the new text's file entry, under the key the next build asks with, when that parse raised nothing and
fixed nothing, as `tree_of` would; nothing is read from disk after saving. The safety check writes the singleton
marks of the fixed tree on the read-back tree to print it in the same order, and takes them off again, so the read
goes on with the plain parse of the saved text, as a hit would give it (mortaro/spite#967).

The file checks ask other classes, so they run after the entry on every build. The declaration index of
mortaro/spite#872 (the classes, parents, shapes, attributes and signatures a file declares) will be the file
entry's next part, read without the tree: it goes ahead of the tree with its length, and the format's version goes
up, so a build that needs only the index (which classes a walk or a `Class.instances` filter can reach, D4580's static
reach of the generic copies made before start) reads it and skips the rest of the entry.

## The desugared entry

`FileReading.desugared` keeps the tree after `Symbols.Desugaring` (the markup lowered, the singleton marks, the
generated members), which `symbols/symbol_table.spite` asks for once the fixes have run. Desugaring asks other
classes four kinds of question, and records each with its answer in `Desugaring.asked` (a `Record`):
`singleton <class>` (is the attribute's class a singleton, seen from this file and the folders it loads),
`node <class>` (does the written node name the library's `Spite.Node`), `children <tag>` (does the tag's class take
children) and `library <name>` (`Taking` or `Spite.Taking`, as the namespace sees it).

- Its early key is the stage `desugared`, its format's version, the file entry's key of the text the tree was read
  from, and the live settings the plan gives markup (`LiveSettings.key_text()`, all on in a `--hot-reload` or `--repl` build). The record under it
  lists the questions the first desugaring asked.
- A build asks those questions again (`Desugaring.answers_now`) and looks for the entry under the early key and
  every question with today's answer. When it is there, it is the tree desugaring would make now: the same tree,
  asked the same questions with the same answers, asks the next question the same way. When it is not, desugaring
  runs and writes its entry under the questions it asked; a record is written only when there is none.
- The entry holds the tree and the lines desugaring held in `Diagnostics.GeneratedLines` for the file (where a
  generated line or name was written, `GeneratedLines.rows_of`), which a hit holds again. An attribute whose value
  desugaring replaced keeps the one its author wrote too (`AttributeDeclaration.written`), which a fix saves. The live lists that point
  into the tree (`live_keys`, `live_passed`, which `symbols/live/watches.spite` changes in place) are written as the
  place of the node they point at, so they point into the read tree too.
- Desugaring tells one thing besides the tree: the notes of a brace whose read the compiler cannot follow
  (`LiveRead.Validator.check`, from the tree's `live_unfollowed`). A hit tells them again from the read tree
  (`Desugaring.tell_again`), so a cached build prints what a fresh one does.
- As for the file entry, it is written only when desugaring raised nothing.

## The checked entry

`CheckedFiles.checked` keeps that a desugared file met every file rule (`Validators.AbstractSyntaxTree.EveryRule.check`)
with nothing to tell, so a build that reads the file again does not run them (mortaro/spite#868 box 1, D4888). The
rules ask other classes and the file's place only through `Symbols.FileQuestions`, which records each question with
its answer: `singleton <class> <namespace>`, `find <class> <namespace>` (the class a name finds, by namespace and
name), `fixes later` and `regroups` (whether the compiler may rewrite or regroup this file), `final classes` (whether
the file sits in a folder marked `.final-classes`), `stored <class> <member> <namespace>` (whether a class's member is
an attribute or a getter answering a private attribute as it is) and `scalar <class>` (whether a union member is a number class).

- Its early key is the stage `checked`, its format's version, the desugared entry's key (the tree and every answer
  desugaring was given), the class name the rules check it as, and four facts of the file's place that the rules read
  from `Mapping`: whether the library holds it, whether the compiler wrote it, whether it is typed lines, and whether
  the standard library holds it. No path is in a key.
- A build asks the record's questions again (`FileQuestions.answers_now`) and looks for the entry under the early key
  and every question with today's answer. When it is there, only the comment rule runs: its answers are files on disk
  that no key names, so it runs on every read.
- The entry is written only when every rule but the comment rule answered fine with no note and no rename waits
  (`EveryRule.is_clean`); a file with a mistake, a fix or a note runs its rules on every build, as before.

## The fixed entry

`FixedFiles.fixed` keeps that the fixes asking other classes (`Fixes.AbstractSyntaxTree.EveryFix.fixed_with_the_answers`)
left a file as written, so a build that reads it again does not run them (D4890). They ask through the same
`Symbols.FileQuestions` as the rules, which adds: `singleton <class>` (the mark of an attribute holding a singleton,
looked up in the folders the file's own loads name too), `conversion <class> <namespace>` (whether a constructor
passed as the only argument may be a conversion), `indexed <class> <namespace>` (whether a class may declare the
`get_at` or `set_at` its `[ ]` calls) and `load rewrites <folder> <keyword>` (whether an absolute `load`
is rewritten relative to the file; its answer depends on the working folder, which no key names).

- Its early key is the stage `fixed`, its format's version, the file's text, the class name it is fixed as, and the
  same four facts of the file's place as the checked entry. No path is in a key.
- It is used only when the tree is the parse of that text: a file the path fixes (`doubled_path`, `own_namespace`)
  or the token fixes changed runs every fix.
- The entry is written only when those fixes found nothing. On a hit the singleton marks are written on the tree from
  today's answers to the record's `singleton <class>` questions (`FileQuestions.mark_from_the_answers`): the printer
  orders the attributes by them when it compares the file with its printed form, and the record holds a question for
  every attribute that holds a class, since the text is in the key.
- A file the read rewrote (formatted, or fixed by the tag fixes) goes on with the tree read back from the written
  text (above); when the first fixes found nothing and that tree was kept as the file entry, the same read runs those
  fixes on a copy of it (written to an entry's bytes in memory and read back), so the build's own tree is left as parsed
  (`keep_the_formatted`), and keeps the fixed entry of the written text, so the next build adds no entry
  (the spec test `a_formatted_file_is_cached_as_written`).
- The tag fixes (`fixed_with_the_tags`: `same_tag_branches`, `default_prop`) read the tag's class and run on every
  read.
