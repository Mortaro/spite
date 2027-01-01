# Reading the program

Reading turns a folder of files into one tree per class. It starts at the entry file and follows names: a class that
nothing names is never read.

    shop/shop.spite      the entry: names Item, List, Console
    shop/item.spite      read because shop.spite names Item
    shop/old_item.spite  never opened by a release build

Three stages share the work. `mapping/` knows which file a name would be in, `abstract_syntax_tree/` turns one file into a
tree, and `symbols/` goes from name to name and keeps the trees.

## The map of folders

The map lists the folders of the program and of everything it loads, before any file is opened. A path says what a file
is: `shop/parts/wheel.spite` is the class `Parts.Wheel` of the program `Shop`. So the map can answer "which file holds
`Parts.Wheel`?" without reading one.

It also knows the places that behave differently:

- **The standard library.** Its classes belong to the class `Spite`, so a program names them plainly.
- **A folder named `spite`** beside the program, or inside a loaded package, reopens the library: a `string.spite` in it
  adds to `String` instead of making a second one.
- **A loaded folder named like a class loaded before it** reopens that class, which is how a mod changes a program.
- **A package pinned to a commit** is read from a copy of that commit.

A file with a wrong name is not refused here. The map notes it under its right name and goes on, and a fix renames it when
everything has been read. In the same way it only notes a settings file or a `spite` folder that sits in the wrong place.

A crash report names a file by its root and its place inside it (`shown_paths.spite`), so a program built in two folders
is the same bytes.

### A source file that is a link

A program can hold a link to a file of the person compiling it, so a file reached through a link that leads outside the
program's folder is never rewritten, regrouped, renamed or moved. `Mapping.LinkedSources` notes every folder and file the map reads and
asks about all of them when the first fix wants to know. A file of the `spite` folder beside the program, or of a loaded folder, may end anywhere inside the folder it shares with the program.
`FolderMap.is_past_the_root` answers `true` for such a file, so its fixes are told as errors, the way they are for a package.

## From text to tree

One file goes through these steps, all before the next file is opened:

1. **The lexer** cuts the text into tokens. Something that starts no token is kept as an `Unreadable`, and it reads on.
2. **The parser** makes a tree of them. What does not fit the grammar is kept as an `Unfit`, and it reads on at the next
   safe point. So one file can tell several mistakes at once.
3. **The fixes** change what has one right form. A file that changed is printed, written and read again. When one fix has to wait for another, they run again on
   what was read back.
4. **The desugar** replaces every tag with the statements it stands for, so no later stage knows that tags exist.
5. **The rules** look for mistakes.

The tree says what was written and where, and nothing else: it decides no error and prints no text. A file over
[the content budget](../../documentation/style.md#the-file-content-budget) is told right after parsing, and is read no
further.

### A long text is taken as it stands

The lexer walks over a text once to find its end, and then takes everything between the quotes in one slice. The parser does the same
for each piece between two holes. Adding letter after letter to what was read so far would copy the beginning of the text again for every
letter: the notes a test run writes for [the tests nobody asked for](settings_and_plan.md#a-test-run-starts-the-program-itself) are one text
of 400 KB, and reading them took twelve seconds that way.

### What desugaring a tag keeps in mind

A tag becomes ordinary statements ([markup.md](../../documentation/markup.md) shows them), but three things about the
written tag must survive:

- **Where it was.** `Diagnostics.GeneratedLines` keeps the source line of every generated line, so an error in one points
  at the tag.
- **What a brace reads.** A `{value}` in a constructor runs again when what it reads changes. `LivePieces` follows those
  reads, into the functions a brace calls as well. A read of a local is followed through what the local holds.
- **What it took.** A tag made while a piece runs again replaces the one made before, which `TakenSites` arranges.

`symbols/live/` ends the work once every class has been read: only then is it known which attributes some brace
reads, and those get a hidden observer.

## From name to name

`Symbols` reads the entry class, then every class its text mentions, then every class those mention. A class half way
through its mentions waits on a list (`mention_reading.spite`), so a long chain of classes needs no deep stack. Reflection
can name a class later still, while the program is being built, and it is read then.

A check reads every file instead, named or not, and [`Environment`](settings_and_plan.md#no-stage-tests-the-mode) is what
chooses between the two.

When everything has been read:

- fixes that need several files run: a misnamed file is renamed, a `load` nothing needs goes, a `union` two classes
  repeat moves to where both see it. Links and `load`s that name a moved file follow it, in markdown pages too (`mapping/markdown_pages.spite`);
- classes with several files (a library class and its reopenings) are merged into one.

Before a `load` is removed, `loaded_mentions.spite` looks through every file of every loaded folder for a use of it, also
through files this build does not read.

**A folder can change while it is being read.** A file that another program moved or removed after the map was made is left
out instead of stopping the compile (`files_on_disk.spite`).

## The copy of a pinned commit

A `load` with a commit reads from a copy under `.spite/git/<repository>_<number>/<commit>/`. Before anything is read from it the copy is
compared with the record beside it, `<commit>.files`, whose last line is an HMAC-SHA256 of the rest under the user's key
(`mapping/machine_seal.spite`, `seal.key` in the user's own folder: `LOCALAPPDATA`, `XDG_CACHE_HOME` or `HOME/.cache`, then `spite`). A copy
whose record carries that seal is read with no git at all; any other is fetched again. A build does this once for each commit, however many of its
folders are loaded: `mapping/pinned_copies.spite` keeps the copies the build has met.

A mirror made from a shallow clone holds a shallow boundary: its tips are already there, so a plain fetch brings nothing older, and a commit
behind the boundary stays missing. When a commit is missing, the fetch therefore asks for the history too (`--unshallow`, only if the mirror is
shallow), and a commit that is really missing is still refused after that one fetch (mortaro/spite#1508).

git only ever works in a bare repository the compiler made itself, `<user folder>/git/<repository>_<number>/repository`: a program can't
ship one, since a program's folders are never read for it. A repository on the disk is found by its `.git` with no git run inside it, and
cloned or fetched from with `--no-local`, so only git's `upload-pack` reads it, which runs none of its settings' commands. That side is started
with `GIT_ALLOW_PROTOCOL=none`: a repository that says it lacks objects and names a remote to ask could otherwise name a command. Every git
starts in the user's folder, so neither the settings of a repository around the program nor a `git.exe` or `git.cmd` in it is found. The record's
seal covers the copy's own path, so a sealed record moved beside another copy isn't believed, and a link found where a copy belongs is removed,
never followed. The program's own
markdown pages are found by walking its repository's folders, not by asking git (`mapping/markdown_pages.spite`). The walk enters no folder with a
`.git` of its own, and nothing the top `.gitignore` names without a pattern.

Only the folder a `load` names is written. Before a `load` or `preload` inside a copy is looked at, `bring` writes what it names too, and refuses one that leaves the
copy. `copy_links.spite` adds the files that comments of the written files link to. Once any file outside the library reads
`source_file`, `source_files` or `source_directories`, every copy is made whole: the program may then open a neighbour while it
runs, and a file missing there would show no error.

`copy_record.spite` is the record: the folders asked for, and each written file with its size and its SHA-256. A file that differs
or is gone, or a `.spite` file that isn't listed, is an error. The record is removed before anything is written and saved last, so a compile
stopped in between leaves none, and the next one starts the copy afresh. Files are checked out of an index of the whole
commit, because the line endings come from `.gitattributes` files that may lie above the folder. The repository's hooks are turned off for it, though the repository is the compiler's own.

**No symbolic link is written as one** (`core.symlinks=false`), so inside a copy the text of a path, with its `..` taken out, is its
real place on every system. A `load` or `preload` through a name that is a link in the commit is refused by git's own list of names.

A pin written inside a copy names its repository from where that file stood in the repository, and that folder may be gone from the
repository's files of today. So the `..` are taken out of the text before the folder is looked for (`PinnedCopy.absolute_of`): Linux walks a
path folder by folder and would find nothing (tests/packages/merged_versions).

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| the map | `mapping/folder_map.spite`, `mapping/names.spite`, `mapping/packages.spite` |
| the library | `mapping/standard_library.spite` |
| a pinned commit | `mapping/pinned_copies.spite`, `mapping/pinned_copy.spite`, `mapping/copy_record.spite`, `mapping/copy_links.spite` |
| one file, all steps | `abstract_syntax_tree/abstract_syntax_tree.spite`, `symbols/symbol_table.spite` (`read_class`) |
| the lexer and parser | `abstract_syntax_tree/lexer/`, `abstract_syntax_tree/parser/` |
| the words of a text, counted to compare a fixed file with the file it was | `abstract_syntax_tree/words.spite` |
| the shapes of the tree | `abstract_syntax_tree/shapes/` |
| walking a tree | `abstract_syntax_tree/walk/` |
| tags | `abstract_syntax_tree/markup/`, `desugaring/written/tags/`, `symbols/desugared_files.spite`, `symbols/live/` |
| the library members the compiler names | `symbols/library_members.spite`, `symbols/library_names.spite` |
| cast constructors that [wait for the class they take](architecture.md#a-cast-constructor-waits-for-the-class-it-takes) | `symbols/waiting_conversions/` |
| the digest of each file read, for the next start | `symbols/read_digests.spite` |
| the rules and fixes of a file | `validators/reading/`, `validators/tree_rules/`, `validators/abstract_syntax_tree/`, `fixes/tokens/`, `fixes/abstract_syntax_tree/` |

---

Next: [the cache](cache.md), which skips all of this for a file that has not changed.
