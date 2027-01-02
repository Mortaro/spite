# `File`

A file on the disk, or the place where one could be. Making a `File` doesn't open or create anything: each function below opens
the file, does its work and closes it again.

```gdscript title=high_score_file/high_score_file.spite entry
uses console = Console()

func HighScoreFile() {
    var file = File(".spite/documentation_high_scores.txt")
    crash file.write_string("Ada 12\n")
    crash file.append_string("Grace 7\n")
    var text = file.read_as_string()
    crash text != null
    console.print(text.trimmed)
    var removed = file.remove()
    var is_there = file.exists()
    console.print("removed", removed, "still there", is_there)
}
```
```output
Ada 12
Grace 7
removed true still there false
```

A missing file, a full disk or a file somebody else holds never stops your program. What reads answers `null` and what writes
answers `false`, and you decide what that means.

## Read it

| Write | You get |
|---|---|
| `file.read_as_string()` | the whole text, or `null` if the file can't be read or isn't valid UTF-8 text |
| `file.read_as_buffer()` | all its bytes as a [`Buffer`](bytes.md), or `null` if it can't be read. An empty file is an empty buffer |
| `file.read_buffer_at(4096, 100)` | up to 100 bytes from byte 4096 on. Fewer at the end of the file, none behind it, `null` if it can't be read, and for a number below 0 |
| `file.exists()` | whether there is a file. `false` for a folder |
| `file.byte_count()` | how many bytes it has, or `null` if it can't be opened |
| `file.last_written()` | the [`Instant`](time.md) somebody last wrote to it, or `null` if there is no such file |
| `file.path` | its [`Path`](#path), which becomes a text wherever one is wanted. `"{file}"` is that text |
| `file.file_name` | the last part: `first.txt` for `levels/first.txt` |

A file of more than 2 GB doesn't fit into one buffer, and `read_as_buffer` and `read_as_string` answer `null` for it: read it in parts with `read_buffer_at`, a megabyte or more at a time. Each
call opens the file again.

Ask for the size before you read a file that came from somebody else. `read_as_string` and `read_as_buffer` take all of it into
memory.

```gdscript title=look_at_a_file/look_at_a_file.spite entry
uses console = Console()

func LookAtAFile() {
    var file = File(".spite/documentation_letters.txt")
    crash file.write_string("abcdef")
    var is_there = file.exists()
    var size = file.byte_count()
    console.print(file.file_name, is_there, size)
    var bytes = file.read_as_buffer()
    crash bytes
    var part = file.read_buffer_at(4, 100)
    crash part
    var rest = part.read_as_string()
    console.print(bytes.filled_bytes, rest)
    var written = file.last_written()
    console.print(written != null)
    crash file.remove()
    var gone = file.read_as_string()
    console.print(file, gone)
}
```
```output
documentation_letters.txt true 6
6 ef
true
.spite/documentation_letters.txt null
```

### Files the system makes while you read them

Linux has files that aren't on a disk, such as those in `/proc` and `/sys`. The system writes their content while you read it, so it
can't tell their length before, and `byte_count()` answers `null`, 0 or a number that is too big. Reading works all the same: it goes on
until the file ends.

Some of them never end, such as `/dev/zero`. `read_as_string` and `read_as_buffer` answer `null` for a file without a
known length once they have read 256 MB, so take what you need with `read_buffer_at(0, 100)` instead.

## Write it

| Write | It does |
|---|---|
| `file.write_string("hello")` | makes the file, or replaces everything in it. `false` if that failed |
| `file.write_buffer(bytes)` | the same with bytes |
| `file.append_string("more")` | adds to the end, and makes the file if there is none. `false` if that failed |
| `file.append_buffer(bytes)` | the same with bytes. Answers the place in the file where they start, or `null` if that failed |

The folder has to be there already: [`Directory.create()`](#directory) makes one.

```gdscript title=write_some_bytes/write_some_bytes.spite entry
uses console = Console()

func WriteSomeBytes() {
    var file = File(".spite/documentation_bytes.txt")
    var first: Buffer = "one "
    var second: Buffer = "two"
    crash file.write_buffer(first)
    var place = file.append_buffer(second)
    var text = file.read_as_string()
    console.print(place, text)
    crash file.remove()
    var nowhere = File(".spite/no_such_folder/letter.txt")
    var is_written = nowhere.write_string("hello")
    console.print(is_written)
}
```
```output
4 one two
false
```

### A write that is refused changes nothing

If `write_string` or `write_buffer` can't write, because somebody has locked the file or the disk is full, the answer is `false` and the
old content is still there. `append_string` and `append_buffer` add nothing when the disk is full. On Linux the same
holds for a write past the largest file your program may make (`ulimit -f`). Only a write that is cut off in the
middle, when the power fails for example, can leave some of both. Another program that reads at that moment can see that
too. If it matters, write to a new file, then remove the old one and move the new one to its name.

## Move, remove, run

| Write | It does |
|---|---|
| `file.move_to("old/first.txt")` | gives it another name or another folder. `file` then means the new place. It never replaces anything: `false` if something is there already, or if it can't be moved |
| `file.remove()` | deletes it. `false` if there was none or the system refused. It doesn't go to a recycle bin. A read-only file is deleted like any other, on both systems |
| `file.lock()` | waits for its turn and answers a [`LockedFile`](#lockedfile), or `null` |
| `file.is_executable` | Linux: whether it may be run as a program. Write `file.is_executable = true` to allow it. Windows goes by the ending of the name: it is always `false` there, and writing it does nothing |

On Windows a file can be moved to another drive. On Linux `move_to` answers `false` for another disk.

To hand a finished file to another program, write it beside its place and move it there. The other program then finds nothing or the whole file, and it can read it at
once, on both systems.

A Spite program that reads or writes a file keeps nobody from moving or removing it. Other programs may: while one of them has the file open, Windows often refuses, and
you get `false`. Linux does it anyway, and that program goes on with the file it has.

```gdscript title=rename_a_file/rename_a_file.spite entry
uses console = Console()

func RenameAFile() {
    var file = File(".spite/documentation_draft.txt")
    crash file.write_string("a letter")
    var is_moved = file.move_to(".spite/documentation_letter.txt")
    var text = file.read_as_string()
    console.print(is_moved, file, text)
    var is_removed = file.remove()
    var again = file.remove()
    console.print(is_removed, again)
}
```
```output
true .spite/documentation_letter.txt a letter
true false
```

```gdscript title=file_and_folder/file_and_folder.spite entry
uses console = Console()

func FileAndFolder() {
    var folder = Directory("levels/forest")
    var file = File("levels/forest/first.txt")
    console.print(folder.path, file.path, file.is_executable)
}
```
```output
levels/forest levels/forest/first.txt false
```

# `Path`

A place in the file system. You write it as a text where a path is needed, `File("levels/first.txt")`: a path is a
[pseudo literal](../../documentation/values_and_types.md#pseudo-literals).

```gdscript title=path_parts/path_parts.spite entry
uses console = Console()

func PathParts() {
    var level: Path = "levels/forest/first.txt"
    var above = level.parent()
    console.print(level.name, level.extension, above)
    var folder: Path = "levels/./desert/"
    var other: Path = "../sea/map.txt"
    var joined = folder.joined(other)
    console.print(folder, joined)
}
```
```output
first.txt txt levels/forest
levels/desert levels/sea/map.txt
```

| Write | You get |
|---|---|
| `var level: Path? = text` | the path in a text you got while running. `null` if it is empty or has a zero byte in it |
| `level.name` | the last part |
| `level.extension` | what comes after the last dot of the name. Empty if there is none, and for names such as `.gitignore` |
| `level.parent()` | the folder it is in. `.` if the path has only one part |
| `level.name_without_extension()` | the name without what comes after its last dot, such as `goblin` for `monsters/goblin.png`. `.gitignore` stays whole. A function, since it builds a text |
| `level.with_extension(ending)` | the same path with another ending: `monsters/goblin.spite`. The ending may be written with its dot or without, and `""` takes it off. A `.` or `..` path has no name to change, so it stays as it is |
| `level.joined(other)` | `other` seen from this folder. If `other` starts at the root or a drive, it is `other` alone |
| `level.is_rooted` | whether it starts at the root (`/`) or a drive (`C:`) |
| `level.is_on_a_volume` | whether it is in a [`Volume`](#volume), and not on the disk |
| `level.written` | the text as you gave it |

`"{level}"` is the tidied path: `/` everywhere, and no `.`, no empty parts and no `..` that can be worked out. `first == second` asks
whether these are the same. That is about text only: on Windows `Levels` and `levels` are one folder but two paths, and a link isn't
followed.

Every path the library gives you is written with `/`, on Windows too: where the program stands, what is in a folder, what a
`FileSystemWatcher` noticed. Where Windows itself needs a `\`, the library writes it. On Linux a name may hold a `\`, and a file that
a folder lists keeps it: `entry.file_name` of such a file is `old\notes.txt`. A text you write yourself is always tidied to `/`.

You can use paths longer than 260 letters on Windows too.

```gdscript title=typed_paths/typed_paths.spite entry
uses console = Console()

func TypedPaths() {
    var level: Path = "/games/./levels/../first.txt"
    console.print(level, level.written)
    console.print(level.is_rooted, level.is_on_a_volume)
    var nothing = ""
    var missing: Path? = nothing
    console.print(missing)
}
```
```output
/games/first.txt /games/./levels/../first.txt
true false
null
```

## A place is a `Path` all the way

What names a place on the disk is declared as a `Path`, from where it is written to where it is used, and not as a `String` that becomes one at the
end. So nothing on the way has to ask again whether it is a place:

```gdscript title=path_all_the_way/path_all_the_way.spite entry
uses console = Console()

var saves: Path = ".spite/saves"

func PathAllTheWay() {
    describe("ada.txt")
    describe("levels/forest.txt")
}

func describe(name: Path) {
    var place = saves.joined(name)
    console.print(name.name, "is kept as", place)
}
```
```output
ada.txt is kept as .spite/saves/ada.txt
forest.txt is kept as .spite/saves/levels/forest.txt
```

- Paths are put together with `joined`, never as a text with a `/` in it.
- The last part, its ending and the folder are `name`, `extension` and `parent()`, not a text that you split.
- A text from outside, such as a line of a file or an answer somebody typed, is asked once, where it comes in: `var place: Path? = line`.

## Network folders

On Windows a folder of another computer begins with two slashes, its name and the name of the shared folder:
`//server/share`. Those two names belong together. `joined` keeps them, and neither `..` nor `parent()` leaves the shared
folder. On Linux there are no such paths, and two slashes are one.

## File names from other people

A path from somebody else can point anywhere. `joined` doesn't stop that: `uploads` joined with `../../secret.txt` leaves the
folder, and joined with `C:/secret.txt` or `\\server\share\secret.txt` it is just that. On Windows there is more: `notes.txt:hidden`
writes into a hidden part of `notes.txt`, `notes.txt.` is `notes.txt`, and names such as `nul` and `con` are devices.

So allow only letters you know, and put something of your own in front and behind. This keeps every name inside the folder, and even
`nul` becomes an ordinary file, `photo_nul.png`:

```gdscript title=plain_names/plain_names.spite entry
uses console = Console()

var _allowed = "abcdefghijklmnopqrstuvwxyz0123456789_"

func PlainNames() {
    show("holiday")
    show("../../secret")
    show("holiday:hidden")
}

func show(name: String) {
    if is_plain(name) {
        console.print("uploads/photo_{name}.png")
        return
    }
    console.print("refused:", name)
}

func is_plain(name: String): Boolean {
    fallback not name.is_empty
    var index = 0
    while index < name.length {
        var letter = name[index]
        fallback letter
        var written: String = letter
        fallback _allowed.contains(written)
        index = index + 1
    }
    return true
}
```
```output
uploads/photo_holiday.png
refused: ../../secret
refused: holiday:hidden
```

# `Directory`

A folder, or the place where one could be.

```gdscript title=level_folder/level_folder.spite entry
uses console = Console()

func LevelFolder() {
    var folder = Directory(".spite/documentation_levels")
    crash folder.create()
    crash Directory(".spite/documentation_levels/desert").create()
    crash File(".spite/documentation_levels/forest.txt").write_string("trees")
    var entries = folder.entries()
    crash entries != null
    var index = 0
    while index < entries.count {
        var entry = entries[index]
        switch entry {
            Directory: console.print("folder", entry.folder_name)
            File: console.print("file", entry.file_name)
        }
        index = index + 1
    }
    var removed = folder.remove_all()
    console.print("removed", removed)
}
```
```output
folder desert
file forest.txt
removed true
```

| Write | You get |
|---|---|
| `folder.exists()` | whether there is a folder. `false` for a file |
| `folder.entries()` | everything directly inside it, or `null` if the folder isn't there, can't be read, or holds a name that isn't text, which mostly happens on Linux |
| `folder.path` | its [`Path`](#path), which becomes a text wherever one is wanted. `"{folder}"` is that text |
| `folder.folder_name` | the last part: `forest` for `levels/forest` |
| `folder.name_on_disk()` | the last part as the disk spells it. Windows doesn't care about big and small letters, so you may have written `FOREST` for a folder called `forest`. On Linux it is always `folder_name` |

`entries()` answers a list of `Directory.Entry`. Each is either a `Directory` or a `File`, and its `path` starts with the path of the
folder. Folders come first, then files, both by name. If you only want one kind, write
`entries.filter_file()` or `entries.filter_directory()`. To go deeper, call `entries()` on the folders you find.

| Write | It does |
|---|---|
| `folder.create()` | makes the folder. `true` as well if it was there already. The folder it is in has to exist |
| `folder.move_to("old/levels")` | gives it another name or place, with everything inside. It never replaces anything: `false` if something is there already, or if it can't be moved. Not to another disk |
| `folder.remove()` | deletes it if it is empty |
| `folder.remove_all()` | deletes it **with everything inside**. `false` if something couldn't be deleted, and then part of it may be gone |

`remove_all` doesn't follow links, also not when `folder` itself is one: a link to another folder is deleted, and that folder keeps what
it has. When you walk through folders yourself, `entries()` does show such a link as a folder.

```gdscript title=move_a_folder/move_a_folder.spite entry
uses console = Console()

func MoveAFolder() {
    var folder = Directory(".spite/documentation_drafts")
    crash folder.create()
    crash File(".spite/documentation_drafts/letter.txt").write_string("hello")
    var is_moved = folder.move_to(".spite/documentation_sent")
    var entries = folder.entries()
    crash entries
    var files = entries.filter_file()
    var folders = entries.filter_directory()
    console.print(is_moved, folder.folder_name, files, folders.count)
    var on_disk = folder.name_on_disk()
    var is_removed = folder.remove()
    var is_there = folder.exists()
    console.print(on_disk, is_removed, is_there)
    crash folder.remove_all()
}
```
```output
true documentation_sent [.spite/documentation_sent/letter.txt] 0
documentation_sent false true
```

# `LockedFile`

Your turn on a file that several programs use. `file.lock()` waits until no other program holds the lock and gives you one of
these.

```gdscript title=take_turns/take_turns.spite entry
uses console = Console()

func TakeTurns() {
    var turn = File(".spite/documentation_turn.lock")
    var locked = turn.lock()
    crash locked
    console.print("my turn")
    locked.unlock()
}
```
```output
my turn
```

| Write | It does |
|---|---|
| `locked.unlock()` | lets the others go on. A second time it does nothing |

The lock also ends when nothing holds the `LockedFile` any more, and when your program ends. So keep it in a `var` as long as you
need it. `lock()` makes the file if there is none, and answers `null` if it can't be opened. There is no limit on how long it waits.

**Lock a file that is only there for the lock, and not the file with your data.** On Windows nobody can read a locked file, not even
you, and `write_string` and `write_buffer` on it answer `false`. On Linux the lock only holds back those who
also ask for it.

# `FileSystemWatcher`

Tells you which files changed. The system reports it, so nothing has to be read over and over.

```gdscript title=notice_a_save/notice_a_save.spite entry
uses console = Console()

func NoticeASave() {
    var folder = Directory(".spite/documentation_noticed")
    crash folder.create()
    var watcher = FileSystemWatcher()
    crash watcher.watch_for_changes(folder)
    crash File(".spite/documentation_noticed/level.txt").write_string("three goblins")
    watcher.wait_for_changes()
    var changes = watcher.changes()
    console.print(changes)
}
```
```output
[.spite/documentation_noticed/level.txt]
```

| Write | It does |
|---|---|
| `watcher.watch_for_changes(folder)` | watches a `Directory` with everything below it, or a single `File`. `false` if the folder isn't there. A file may still be missing, as long as its folder is there: you hear when somebody makes it. One watcher can watch many |
| `watcher.changes()` | answers the paths that changed since you last asked, each once. Never waits: an empty list if there is nothing |
| `watcher.settled_changes()` | the same, but if something is changing right now, it waits until that is over |
| `watcher.wait_for_changes()` | waits until there is something for `changes()` to answer. Your whole thread stands still |
| `watcher.on_file_change(path, function)` | watches a `Directory` or a `File` like `watch_for_changes`, and remembers `function`. `deliver_changes()` then calls it with the path of each file that changed in it, also in folders below. `false` if it can't watch |
| `watcher.now_and_on_file_change(path, function)` | the same, and calls `function` once at once with the path you gave |
| `watcher.deliver_changes()` | calls the functions of `on_file_change` for what has changed and been quiet, once for a burst of changes. Never waits. Call it where your program is between two lines, in its loop |

What you can watch, a `Directory` or a `File`, is a `FileSystemWatcher.Target`.

```gdscript title=store_on_save/store_on_save.spite entry
uses console = Console()

func StoreOnSave() {
    var folder = Directory(".spite/documentation_store")
    crash folder.create()
    var watcher = FileSystemWatcher()
    crash watcher.on_file_change(folder, store)
    crash File(".spite/documentation_store/mesh.txt").write_string("cube")
    watcher.wait_for_changes()
    watcher.deliver_changes()
}

func store(path: String) {
    console.print("storing", path)
}
```
```output
storing .spite/documentation_store/mesh.txt
```

`changes()` stays for programs that ask in a loop of their own. The functions live as long as the watcher: when nobody holds it any more, none is called.

Programs often save in several steps. So a change is only reported when nothing has changed for a tenth of a second. A folder is
reported when it is made, removed or renamed. When very much changes at once the system may lose count: you then get the path
of what you watch, which means "look at everything again".

A watch keeps the path you gave it. If you rename the folder you watch, or the folder of a watched file, that isn't reported,
and what changes in it afterwards is told under the old path. A folder renamed inside a watched one is told under its new
name, and one moved out of it is not told about any more.

```gdscript title=quiet_folder/quiet_folder.spite entry
uses console = Console()

func QuietFolder() {
    var folder = Directory(".spite/documentation_quiet")
    crash folder.create()
    var watcher = FileSystemWatcher()
    crash watcher.watch_for_changes(folder)
    var before = watcher.changes()
    crash File(".spite/documentation_quiet/note.txt").write_string("hello")
    var after = watcher.settled_changes()
    console.print(before, after)
}
```
```output
[] [.spite/documentation_quiet/note.txt]
```

# `Volume`

Files that are inside your program. `preload "assets"` puts a folder into the executable, and `Volume("assets")` reads it. Then you
can give somebody a single file.

```gdscript piece
uses console = Console()
uses assets = Volume("assets")

func Game() {
    preload "assets"
    var level = assets.file("levels/first.txt")
    var text = level.read_as_string()
    crash text != null
    console.print(text)
}
```

| Write | You get |
|---|---|
| `Volume("assets")` | the volume with that name. It is the name of the folder |
| `assets.file("levels/first.txt")` | a `File` in it |
| `assets.directory("levels")` | a `Directory` in it |
| `assets.name` | its name |

They are the `File` and `Directory` from above, and reading works as on the disk. Everything that writes, moves, removes or locks
answers `false` or `null`. `last_written()` is `null`. Its path is `assets://levels/first.txt`, and you may write that yourself.
What `preload` takes is in [programs.md](../../documentation/programs.md#preloaded-files).

# `GitPath`

A folder in a git repository at one exact commit, such as `github.com/example/engine@a3f2c91/core`. This is for tools that work with
packages. A `load` line takes the text itself.

```gdscript title=pinned_engine/pinned_engine.spite entry
uses console = Console()

func PinnedEngine() {
    var engine: GitPath = "github.com/example/engine@a3f2c91/core"
    console.print(engine.repository, engine.commit, engine.folder)
    var branch = "github.com/example/engine@main"
    var unpinned: GitPath? = branch
    if unpinned == null {
        console.print("a branch is not a commit")
    }
}
```
```output
github.com/example/engine a3f2c91 core
a branch is not a commit
```

| Write | You get |
|---|---|
| `var engine: GitPath? = text` | the parts of the text, or `null` if it has no repository, no commit, or a folder that leaves the repository |
| `engine.repository` | what is before the last `@` |
| `engine.commit` | 7 to 40 of the letters `0` to `9` and `a` to `f` |
| `engine.folder` | the folder in the repository. Empty if there is none |
| `engine.is_local` | whether the repository is on this computer |
| `engine.is_remote` | whether it has to be fetched |
| `engine.is_a_url` | whether it starts with something like `https://` |

If you want to tell somebody what is wrong with their text, start with an empty `GitPath()`:

| Write | It does |
|---|---|
| `engine.read(text)` | takes the text apart without judging it |
| `engine.has_a_repository`, `engine.has_a_commit`, `engine.stays_inside` | answers whether that part is right |

```gdscript title=judged_text/judged_text.spite entry
uses console = Console()

func JudgedText() {
    var engine = GitPath()
    engine.read("https://example.com/engine@main/../secret")
    console.print(engine.has_a_repository, engine.has_a_commit, engine.stays_inside)
    console.print(engine.is_a_url, engine.is_local, engine.is_remote)
}
```
```output
true false false
true false true
```
