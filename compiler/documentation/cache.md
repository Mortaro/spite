# The cache

A program is read again on every build, and most of its files have not changed since the last one. The cache keeps what
a build worked out about each file, so the next build of the same text takes the answer instead of working it out again:

    first build of a program    list.spite is lexed, parsed, checked, and what came out is kept
    second build                list.spite has the same text: its tree is read from the cache

It is used by every kind of build, and it may only ever change how long a build takes. A release build with the cache
writes the same bytes as one without it, and a cache entry that is damaged counts as missing.

## Where it lives

In the program's own `.spite/cache/`, or in the folder `--cache-path` names
([compiler.md](../../documentation/compiler.md#the-content-cache)). Programs that name the same folder share it, so a
library two programs load is read once for both. Inside, each compiler has a tree of its own, so a new compiler never
meets what an old one wrote:

    <cache folder>/<digest of the compiler>/
        packs/<time>-<session>-<n>     the entries one build added, in one file, never changed once written
        used/<pack>                    its time says on which day a build last used an entry of this pack
        temporary/<session>-<n>        files being written
        reading                        locked by the build that makes missing entries right now
        waiting/<session>              locked by a build that waits for that one
        joining/                       a build is joining small packs right now
        last_used                      its time says on which day a build last opened this tree

No entry holds an absolute path or anything else of the machine. A cache folder can be copied to another path or another
computer and used there, and an entry made on Windows is used on Linux
(the test `a_cache_folder_moves_to_another_place` checks a moved folder).

In a program's own folder, or one its `.env` names, a folder in here may have come as a link to somewhere else. A build asks about each
folder right before it first writes or removes something in it (`check_once`), and refuses one that leads outside the program. A start that
writes nothing asks nothing.

Once a day a build sweeps the folder: trees of compilers and packs unused for 30 days go, and past 2 GB the packs whose last use is longest ago go too. A pack's age doesn't
count, because the entries of the library are written first and used every day. A build that loses an entry to the sweep makes it again.

### Only what is new is written

What is written wears an SSD out, so a build writes a file only when its bytes differ from what lies there (`Mapping.WrittenFile`): the program, the files beside it and
`.spite/file_digests`. It compares piece by piece and stops at the first difference, so a changed program costs no second reading. `last_used` is written once a day. A
build with nothing changed therefore writes nothing at all, and `tests/compiling/a_build_writes_only_what_is_new` counts it. What a save writes stands in
[hot reload](hot_reload.md#the-manifest).

#### The last program is moved aside

A build that is refused must not leave an older program that looks like its result. So the program of the last build goes at the start: it is moved to
`<program>.exe.last` beside it (`<program>.last` on Linux), which writes none of its bytes. When the new program has the same bytes it's moved back, and otherwise it is removed
and the new one written. After a refused build it waits there for the next one. A program that runs can't be moved aside: it is removed as far as the system allows it, so on
Windows the build is refused. A program that `--executable-path` puts outside `.spite/` is removed and written anew at each build, so that nothing is left in a folder of yours.

## What a first build spends

The first build in an empty cache folder reads the library from its text, and one that finds the entries of another program doesn't. A
[tried idea](https://github.com/mortaro/spite/issues/1544) was to let the compiler carry those entries, so that every first build finds them. Measured on Linux with a program that
prints one line, on 2026-12-31, middle of five builds each:

| | development, empty | development, filled | release, empty | release, filled |
|---|---|---|---|---|
| reading the program | 258 ms | 137 ms | 251 ms | 138 ms |
| names, building and proofs | 429 ms | 409 ms | 425 ms | 408 ms |
| cleaning and lowering | 228 ms | 223 ms | 682 ms | 667 ms |
| writing the executable | 204 ms | 167 ms | 85 ms | 85 ms |
| the whole build | 1130 ms | 936 ms | 1451 ms | 1298 ms |

So a filled cache saves about a sixth of a first development build, not half. Even a reading that took no time would leave more than two thirds of it,
because everything after reading works on the whole program and is done on every build. A program with an HTTP server gains the same sixth
(1714 ms to 1438 ms), and a plain `spite` a twentieth (1979 ms to 1877 ms until the first line is printed).

The entries of the whole library for both systems take 5.2 MB, where its text takes 1.4 MB. Carrying them pays once they also hold what comes after reading.

## Packs

An entry is often smaller than 1 KB, and a file of its own costs the disk at least 4 KB, a folder entry and a rename. So a build keeps its new entries in memory and writes them
together as one pack. That happens once every file is read, before a compile that starts over or is refused ends, and whenever 4 MB wait. A
[compile server](hot_reload.md#a-compile-server-translates-a-changed-body-alone) doesn't write a pack for each save: it writes when it answers a question and entries have waited for
over two minutes, and when it ends. A build that is killed loses the entries that waited, and the next one makes them again.

A pack holds the sealed entries one after the other, then its index, then the length of the index as 8 bytes. The index has a row of 84 bytes for each entry, in the order of
the names: the name (`objects/<key>` or `records/<key>`), where the entry starts and how long it is. A build reads the index of each pack once and finds a name by halving; the entries
stay on the disk until one is asked for.

The index is data from outside like the entries, so it carries a seal of its own over the name `index/<pack>`, and every place and length in it is checked against the length of the
file. An index that doesn't read makes its pack empty. When a pack disappears under a running build, because another build joined or swept it, this one lists the folder again; an entry
that still isn't found counts as missing.

### Small packs are joined

Each build that adds something leaves a pack, so there would soon be thousands. Packs are joined with others of their size: up to 32 KB, up to 1 MB and up to 32 MB. When 32 of a size lie
there, the build that wrote the last one joins them, at most 64 MB at once. The result usually belongs to the next size, so a byte is written about three more times in its life, and
a build finds at most around a hundred packs. An entry that several of them hold is kept once, and one whose seal is broken is left out.

One build joins at a time. It makes a folder with one file in `temporary/` and renames it to `joining/`, which only one build can do. The others see the folder and go on. A folder left
behind by a killed build is taken away after a minute. The joined pack is in its place before the small ones go, so no entry is ever missing on the way.

## Units

The unit is a file, not a program or a library. A library needs no entry of its own: it is the entries of its files. So a
program that changes one file of a library loses one entry, and the same file loaded by two programs from two folders is
one entry.

A file passes four doors while it is read, and each has an entry:

| Entry | What it holds | What it saves |
|---|---|---|
| file | the tokens and the tree | lexing and parsing |
| fixed | "the fixes had nothing to change" | running the fixes that ask other classes |
| desugared | the tree after its tags were replaced by plain Spite | the desugar |
| checked | "every rule was met" | running the rules on the file |

Everything after reading works on the whole program and is done again on every build. Should one of those stages ever keep something, its key has to say
[whether threads can enter the program](optimizations.md#whether-threads-can-enter-is-asked-before-lowering), since references are then counted differently.

## Keys

An entry is named by a digest of everything that can change it: the stage, the version of the entry's format, and each
input the stage declares, such as the text of the file and its namespace. The same inputs give the same name on any
machine.

Some of a stage's inputs are not known before it runs. Whether an attribute holds a singleton depends on another class,
and which classes a file asks about is only known by reading it. So such an entry is found in two steps:

1. The inputs known beforehand name a **record**: the list of questions the stage asked the first time.
2. The build asks the same questions today. The entry is looked for under those inputs and today's answers.

An edit inside a function body changes that file's own entries and nobody else's, since no other file asked about the
body. Making a class a singleton changes the answer to a question, and only the files that asked it are read again.

### A file's digest comes from its bytes

A digest of a large text takes time, so `.spite/file_digests` keeps the last one of each file. It is taken again only when the bytes just read have the same
length and the same quick 64-bit hash as then. A file's size and time are never trusted: a copy, a backup or a `git checkout` can give other bytes the same ones.
If the kept list is damaged, it is thrown away.

## Many sessions at once

Many builds may write one cache at the same moment, and no writing waits for another. That works because of three rules:

- **An entry never changes.** Two builds that work out the same key write the same bytes.
- **Written aside, then renamed.** A build writes its [pack](#packs) into `temporary/` and renames it into `packs/`, under a name no other
  build uses. Nobody ever reads half a file.
- **Sealed.** Every entry ends with its length and a sum of its bytes. One that is short or changed is
  treated as missing. Which sum depends on who could have written the folder
  ([sealed by this machine](#sealed-by-this-machine)).

The test `two_compiles_at_once_share_one_cache` runs two compiles on one empty cache.

### One build reads what others wait for

mortaro/spite#1955. Builds that start together need the same entries of the library. When each of them made its own, six small programs started at once
left 13.04 MB where one left 2.17 MB. So the builds of one cache read in turns (`cache/turn.spite`):

- A build that doesn't find an entry takes the turn: it locks the file `reading`, which one build can hold at a time. It lists the packs again and looks once more. When
  another build has written the entry meanwhile, it takes that one and gives the turn back. Otherwise it keeps the turn and makes what is missing.
- While it waits for the turn, a build holds a lock on a file of its own in `waiting/`. When the build that has the turn has made 64 entries, it looks there
  before it reads the next file. It never does so in the middle of one, whose record would then be made twice. When somebody waits, it writes its pack and gives
  the turn back. Before it takes the turn again it lets everybody go first who waited, by locking their files too: each is free as soon as its build has the turn.
  When nobody waits, it goes on and writes one pack as ever.
- So only one build at a time makes what is missing in a folder, also when the programs have nothing in common. A build that finds everything takes no turn.
- A build gives its turn back when it has read its files and the classes they mention, and before it waits for anything else, such as
  [another build's fetching of a package](reading.md#the-copy-of-a-pinned-commit).

**A killed build makes nobody wait**, because the system takes its locks away with it. Its file in `waiting/` stays, held by nobody, until [the sweep](#where-it-lives) takes it after a day. What it
hadn't written is made again. Where the folder can't be locked, each build makes what it needs, as before.

Before a build writes a pack it lists the folder again and leaves out the entries that others have written since it began. Only a compile takes turns. A
[compile server](hot_reload.md#a-compile-server-translates-a-changed-body-alone) does while it compiles the program, and never while it waits for a save.

- **Checked by**: tests/compiling/six_compiles_at_once_make_each_entry_once (counts the bytes and the entries made, never the time),
  tests/compiling/a_killed_compile_makes_nobody_wait, tests/testing/the_parts_of_a_test_run_make_each_entry_once,
  tests/reloading/a_reload_writes_into_the_cache_it_was_given.

### A class found later is read in a turn of its own

mortaro/spite#2045. Some classes of the library are only found while names are resolved or the program is built: a test run finds the classes that start and watch the tests,
215 entries. Until landing 48 they were read with no turn, so builds that started together each made them.

- Names are resolved with turns on. Between two such classes a build looks whether somebody waits. If so, it writes its pack and gives the turn back. If not, it goes on, so they usually
  end up in one pack.
- When the names are resolved, the turn is given back. A class that is found after that is read in a turn of its own, which ends with the class, because building goes on for a long time and
  nobody should wait for it.
- Before the program is proven, turns are over.
- **Checked by**: tests/compiling/a_class_found_later_is_read_in_a_turn, which holds the turn itself and sees the compile wait.

## Sealed by this machine

A folder that came with a program may hold entries somebody else wrote. An entry that is only asked whether it exists,
like the one that says every rule of a file was met, would then skip that file's checks. So the sum depends on who could
have written the folder:

- **Inside the program, or named by the program's `.env`** (the default `.spite/cache/` included): each entry ends with
  a 128-bit SipHash-2-4 (`cache/sip_sum.spite`) of its bytes followed by its name (`objects/<key>` or `records/<key>`)
  and the name's length. Its key is 16 bytes worked out from `seal.key` in the user's folder
  (`mapping/machine_seal.spite`: 32 random bytes, readable by its user only, made once under `seal.lock`, and made
  again when missing or not 32 bytes). Without that key nobody can write an entry this machine believes, nor move one to
  another name. These entries live in a tree of their own, `<digest of the compiler>_sealed`. A `.spite` folder copied
  to another person is made again there, with no message.
- **Named by `--cache-path` or the process's `CACHE_PATH`, outside the program**: naming it is the user's own act of
  trust, so each entry ends with a fast unkeyed sum of its bytes. Such a folder can be sent to somebody else and used there.

`.spite/file_digests` always carries an HMAC-SHA256 under the same key on its last line; without it every file is
digested afresh. A machine with no folder for the user (no rooted `LOCALAPPDATA`, `XDG_CACHE_HOME` or `HOME`, or one that
can't be written) has no key: nothing is kept in a sealed cache there, and the build works without it.

## A compiler names its tree by its source

A tree belongs to a compiler's source, not to its executable. While building, the compiler digests every text it reads,
and [writes the digest of them all into the executable](#an-executable-says-its-own-source). A running compiler reads those 32 bytes of
its own file and uses them as the name of its tree, so a Windows and a Linux compiler of the same source share
one. The library's folder for one system is left out of the digest, since only its system calls differ. So is a folder named
`systems/windows` or `systems/linux` that holds the system built for, such as [the compiler's own](architecture.md), for the same reason. So is a class the compiler
writes itself, such as `Spite.ReloadPoint`: it holds the program's folder, and the same source would have another name in
every folder.

Which files of the library's shared folder a build reads depends on its system, since some are reached only from that
system's folder. A compiler is the one program whose digest names a tree, and it is told apart by what it reads: a program
that reads `cache/executable_stamp.spite` reads stamps. Only for such a program is every file of the shared folder
digested, read or not. A build of any other program reads no file for its digest that it didn't read anyway.

A compiler whose executable says nothing names its tree by its executable's bytes. It reads them on every compile, since a file's
size and time prove nothing, and mixes them a word at a time into two 64-bit numbers (`QuickDigest`). That takes well under a
second for 250 MB, where a SHA-256 took more than six. Nobody has to be kept from forging the name, since whoever can write the compiler
needs no cache.

This has one consequence for whoever builds the compiler with itself: the rounds of a build to a fixed point have the
same source, so a later round would take what an earlier one worked out and prove nothing. [The
workbench](workbench.md#each-round-has-its-own-cache) gives each round a cache of its own.

## An executable says its own source

The first 512 bytes of an executable are its headers on every system, and the last 48 of them are free. A build writes two names there
(`cache/executable_stamp.spite`):

| Bytes | What it is | Who reads it |
|---|---|---|
| 464 to 479 | a quick digest of the program's `.functions` file, whose second line says the same: `# build <digest>` | a [crash report](../../documentation/failure.md#where-the-names-come-from) |
| 480 to 511 | the digest of every source text the build read | the compiler, for the name of its tree |

A name in the executable can't be parted from it, but a file beside it can. A `spite.exe` copied without its `.functions` file lies beside
another compiler's. If it believed that file, it would use the other compiler's entries: wrong errors, or old code in the program,
without a word. So no file beside the executable decides which cache it uses, and a crash report compares the two build digests before
it believes the file.

## The file entry

`FileReading.tree_of` is the one place a class's text is read. The entry holds the tree and the tokens as they stand
after parsing, before any question about another class. Its key holds the text, the namespace and what the reading was
asked to do, never the path: the path is written as "this file's own path" and filled in when it is read back.

An entry is written only when the reading told nothing and fixed nothing. So a hit always stands for a silent reading, and
a file with a mistake is read, and tells its mistake, on every build. A file the build rewrote (the formatter, a fix) is
read back once from the new text, to check that it means the same, and that reading becomes the new text's entry, so the
next build finds it.

The tree is written and read attribute by attribute in `cache/file_entry/`. A shape that gains an attribute gains a line in
both `tree_writing.spite` and `tree_reading.spite`, and the format's version in `file_reading.spite` goes up.

It is written by hand and not through `Buffer(from: tree)` and `SourceFile(from: buffer)`, because those keep less than the
tree needs. A conversion copies what an object holds, so a node two places share comes back as two nodes: a desugared
entry holds attributes and binary expressions that are reached from two places and must stay one object (`kept_attribute`,
`kept_binary`). A conversion writes every text in full, where the entry writes a text the second time as the number of
its first, so a name a file says a hundred times is kept once. And a token's kind and a markup child's kind are written
as their place in the enum's list, which is smaller than their names. The manifest of a hot reload is written and
read at each typed line, so it is [lines of text](hot_reload.md#the-manifest), half as large as its JSON.

## A damaged entry counts as missing

An entry comes from a folder that other programs, other compilers of the same source and other machines share, so its
bytes are read as data from outside. The seal finds a short or changed file. Past the seal, `ByteReading` never stops on
what it reads: a count larger than the bytes left, a text that is not UTF-8, a number longer than five bytes or past an
`Integer`, a flag other than 0 or 1, a tag, a kind or an earlier node's place outside its list, and a node more than 10 000 levels inside
others, which would need more stack than a thread has, each mark the reading broken, and from then on every read answers nothing. `entry()` and `desugared_entry()` answer `null` for a broken
reading or one that ends before its bytes do, a record that does not read is `null` as well, and each is passed over, so
the build reads the file itself and keeps the entry again, in a newer pack that is asked first.

## The desugared entry

The desugar of tags asks other classes six things: whether an attribute's class is a singleton, which class the
children of a tag's class have, whether that class has to get them as a new list at each change, which list stands in a brace,
whether an entry of such a list may be a value, and which names of the library a file takes for itself.
The record keeps those questions with their answers. The desugar that needs types is not in it
([the typed desugar](high_representation.md#the-typed-desugar)).

The entry also holds what the desugar tells on the side: which source line each generated line came from, so an error in
one still points at the program, and the notes about a brace whose reads the compiler cannot follow, which a hit prints
again as a fresh build would. Where the desugar replaced an attribute's value, the entry keeps the written one too (`AttributeDeclaration.written`), since
that is what a fix saves.

## The checked entry

The rules of a file ask other classes, and the file's place, only through `Symbols.FileQuestions`, which writes each
question down with its answer. That is what makes the entry safe: a rule that asked in any other way would keep an old
answer without anyone knowing.

One rule stays outside: the one that checks where a comment links to. Its answers are files on disk that no key names, so
it runs on every build. The entry is written only when every other rule had nothing to say.

## The fixed entry

The fixes that ask other classes use the same `FileQuestions`. The entry says that they changed nothing in this text. It is
used only when the tree at hand is the parse of exactly that text: a file that an earlier fix changed runs all of them.

The fixes of tags read the tag's class directly and run on every build.

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| the store: reading, writing, the tree of one compiler | `cache/cache.spite`, `cache/seal.spite` |
| the choice of folder | `command_line/cache_root.spite` |
| keys and records | `cache/key.spite`, `cache/record.spite` (a row for each question, `cache/asked_question.spite`) |
| the four entries | `cache/file_reading.spite`, `cache/file_entry/`, `cache/checked_files.spite`, `cache/fixed_files.spite` |
| the questions of a file | `symbols/file_questions.spite`, `symbols/desugared_files.spite` |
| the digest of a file on disk, kept so an unchanged file is not hashed again | `cache/file_digests.spite` |
| packs: finding, writing, joining | `cache/packs.spite`, `cache/pack.spite`, `cache/pack_writing.spite`, `cache/joining.spite` |
| the sweep | `cache/sweep.spite` |
| whose turn it is to read | `cache/turn.spite` |
| the name of a compiler's tree | `cache/compiler_digest.spite`, `cache/source_digest.spite`, `cache/quick_digest.spite` |

---

Next: [name resolution](name_resolution.md), which gives every name in the trees its meaning.
