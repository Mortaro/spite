# The tests

Every test of Spite stands in this folder. They say what the language is: when a page and a test disagree, the page is wrong.

## Run them

Build the compiler of this repository, and let that one run the tests:

```bash
$ cd compiler/compiler
$ spite --release --standard-library-path=../../standard_library
$ cd ../../tests
$ ../compiler/compiler/.spite/build/compiler --test --standard-library-path=../standard_library
```

The `spite` in the second line is the installed one, and it only builds the new compiler. The new compiler then compiles and runs every test, with
the library of this repository. A plain `spite --test` in this folder would test the installed compiler instead.

That is a development build. The optimised build is another program, so before a pull request the tests run once more as a release:

```bash
$ ../compiler/compiler/.spite/build/compiler --test --release --standard-library-path=../standard_library
```

`--test=UnionTests` runs one group, and `--test=test_union_declared_with_equals` one test
([testing](../documentation/testing.md#run-some-of-the-tests)).

### With a cache of your own

The programs that the tests build keep what they read in `.spite/cache_of_the_programs`. With `--cache-path=<folder>` the whole run uses that folder instead, these programs
too, so the library is read once for everything ([how the run tells them](../compiler/documentation/settings_and_plan.md#a-test-run-tells-its-cache)).

### On a small computer

It is the same command. The compiler [splits the tests into parts](../compiler/documentation/settings_and_plan.md#a-large-test-run-is-compiled-in-parts) and compiles as many at once as the processors
and the free memory allow, one after the other if it has to, and the tests [run the same way](../documentation/testing.md#each-test-runs-on-its-own).

## Where things stand

```text
tests/
    tests.spite                 the program the tests belong to
    compiled.spite              what a test asks a compiled program
    unions/
        union_tests.spite       the tests about unions
        .programs/              the small programs they compile
    constructors/
        classes_implicit_constructor/
            classes_implicit_constructor.spite    one test
            member.spite                          the class it needs
```

The dot in `.programs` keeps the compiler from reading them as a part of the tests: many of them are wrong on purpose.

## A test that compiles a program

```gdscript piece
func test_union_declared_with_equals() {
    var program = Compiled("unions", "union_declared_with_equals")
    crash program.is_refused(["union_declared_with_equals.spite:1: error: expected an opening brace and found '='"])
}
```

`is_refused` compiles the program and is true if the compiler refuses it with exactly these lines, in any order, and
`is_refused_in_order` wants them in this order too. `is_healed` is for a program that compiles once the compiler has fixed it. `...` in a line stands for anything. When the answer is another one, the test shows it.

A test works on a copy, so the program itself is never changed.

## A test that runs a program

Most tests ask from inside. Some can't: the program has to stop, reads the console, takes flags, reloads itself, or is asked about its own optimised code. A test that
meets every class of the program, with `Class.instances` or a `Class` read from bytes, belongs there too: among the other tests it would compile
something for each of their classes. Such a program stands in `.programs/`, and its test starts it:

```gdscript piece
func test_a_basket_takes_no_negative_count() {
    var program = Started("numbers", "a_basket_takes_no_negative_count")
    program.flags = ["--debug-memory"]
    program.arguments = ["--count=-3"]
    crash program.stops(["spite: a count can't be negative, at a_basket_takes_no_negative_count/basket.spite:4 in Basket.add"])
}
```

`answers` wants a program that runs to its end, `stops` one that doesn't. Both compare what it prints, line by line, and `...` stands for any text. A line number of the library is written `...` too, since it moves with every change there. A line `allocations: A frees: A` wants as many
objects freed as made, whatever the number. The program must compile without a word,
or with exactly the lines in `program.fixes`.

A program without flags is built like the tests themselves: optimised with `--test --release`, and for hot reload without it. So both builds have to give the same answer. A program that is about one of
them says so with `--release` or `--hot-reload=false`.
What it reads from the console stands in its `input.txt`. It runs in its own folder, so a path in it starts there.

Two tests may start the same program. Tests run at the same time, so the second one takes a copy of its own with `program.copies_in = ".copies/second"`. The test
`style/two_tests_never_share_a_copy` names two that forgot it.

## A test that reads the optimised code

A program can read what the compiler wrote for it. With `--inspect=low-ir,machine-code` two text files stand beside the executable, and the class
`WrittenCode` finds one function in them:

```gdscript piece
uses code = WrittenCode()

func Meadow() {
    load "../../../.shared/written_code"
    var grazing = code.loop("Meadow.graze")
    code.tell("counts taken in the loop", grazing, "retain ")
}
```

| Call | What it gives |
| --- | --- |
| `low(name)` | the lines of one function in the low representation |
| `machine(name)` | the same function as bytes, each instruction beside the line it came from |
| `loop(name)` | the longest loop of the machine code |
| `how_many(lines, mark)` | how many of the lines hold a text |
| `tell(words, lines, mark)` | prints the words and that number |
| `bytes_of_functions(start)` | how many bytes of code the functions take whose names begin so |
| `unknown(number)` | the number, in a way the compiler can't work out beforehand |
| `bands_of(name)` | how many loops of one function run in bands: each has a function `_parallel_<name>$band...` of its own |
| `walk_bands_of(function)` | the same for a walk of a list given that function, like `items.each_weigh()` |
| `bands_naming(part)` | how many loops run in bands in functions whose names hold the text, such as the program's name |
| `in_order(names)` | how many of these functions run none of their loops in bands |
| `tell_bands(words, name)`, `tell_walk_bands(words, function)`, `tell_bands_naming(words, part)` | prints the words, `in bands:` and that number |
| `checks_in(file)` | each overflow check the code keeps in one file of the program, as `line: \`what is computed\``, in the order of the lines |
| `tell_checks(file)` | prints each of them, with `keeps its overflow check`, then how many there are, so a check kept besides them shows |
| `unbounded(number)`, `unbounded_text(text)` | the value, in a way of which the compiler knows neither the value nor its range |
| `goes_on(name)`, `tell_frames(words, name)` | whether a call of that function lets the frame go on while it waits: it has a function `<name>$step` of its own |
| `functions_naming(part)` | how many functions have names that hold the text, such as `.find_first_parent_over_` |
| `stores(function, field)` | how many times one function writes the field, named like `Program.Class.field` |
| `texts_made_in(function)` | how many texts one function makes while it runs, on the heap or in its frame, instead of reading them from the program |
| `counts_the_link(field)` | whether a write of the field counts what it holds: a `retain` comes right before it |
| `takes_a_lock(class)`, `lock_of(function)` | whether functions of a singleton wait for a lock, and which one a function waits for, as `data <label>` |
| `mentions(text)` | how many lines of the low representation hold the text |
| `made_on_the_heap(class)` | how many places in the program make an object of the class on the heap |
| `drop_notes(function, name)`, `tell_drop_notes(function, name)`, `drop_lines(function, name)` | what the low representation notes at each drop of one name, or where it leaves one out, and on which lines. `tell_drop_notes` prints them by their line |

Ask for what matters: "no call is left in the loop", never a whole line. The program also needs something that isn't optimised, or the test may pass
because it read the wrong function. Build it with `--hot-reload=false`, where no optimisation runs: each answer that is about one must turn around.

A small function disappears into the one that calls it. Three functions of one shape in a list, called through the list, each stay a function.

`programs_keep_to_their_size` compares how much code three small programs take with numbers written in it: what each took, and two in a hundred
more. When it fails, find out what writes the additional code. Raise a number only when the code is worth its room, and lower it when less is enough.

## The counted programs

A change can make some other program slower while every answer stays right. The seven programs in `counting/.programs/` show that without a clock: each is built
with [counters in it](../compiler/documentation/settings_and_plan.md#the-work-a-program-does-is-counted), and tells how many blocks, instructions, calls,
allocations, counts and locks each of its functions did. Two runs must tell the same, and the numbers are compared with `counting/.numbers/`:

| The program did | The test |
| --- | --- |
| as much as is written | passes |
| less | fails until the gain is taken over, so it can't be lost again |
| more | fails, and names the program, the number and the functions that grew |

A gain, or a new program, is taken over with one command:

```bash
TAKE_OVER=true ../compiler/compiler/.spite/build/compiler --test=CountedTests --standard-library-path=../standard_library
```

It never writes a worse number. Find out what does more, and repair it. Only when the change is worth it, write the new number into the first line of the
file by hand and give the reason in the pull request. Then the same command brings the lines of the functions up to date.

A counted program starts no threads, asks the system for nothing, and compares its own answers. It gets its one number from a setting, so the compiler can't
work the answer out beforehand. Each of its functions stands in a list and is called through it, so that it stays a function with a line of its own.

## What a test leaves behind

Each program is compiled in a copy under `.copies/`, never where it stands. As soon as a test has its answer it deletes what was built there, which is several MB for each program. The copy's
source stays, so you can see what the compiler corrected. The next run replaces it.

A program a test runs must not leave anything running. On Linux, once it has ended, the test looks for every program that still carries its
`SPITE_TEST_PORT`, such as a compile server it started. The test waits up to 30 seconds for them to end by themselves. Those still running then are named,
ended, and the test fails.

A folder that a program loads is healed when it belongs to the same repository and refused when it is a package of someone else's. With `program.is_a_repository = true` the copy is a repository of
its own, so whatever it loads from outside is a package.

## A test of the language or the library

Most tests need no program of their own. A test is a function whose name begins with `test_`, and it crashes when an answer is wrong:

```gdscript piece
func test_classes_implicit_constructor() {
    var member = Member()
    crash member.name == "guest"
    crash member.level == 1
    crash member.active
}
```

It stands in `tests/TOPIC/NAME/NAME.spite`, with the classes it needs beside it. No test prints what it found, and none compares a text file.

Make the expected value wrong once and run the test. If it still passes, it tests nothing.

### A test of an open bug

A bug can have its test before it's repaired. The test asks `still_misses` with the issue and what the program should answer. It passes while the bug
is there and prints `known bug: mortaro/spite#1614 is open`. When the bug is repaired the test fails and says so: ask `answers`
instead, and close the issue.

A bug that shows only in some runs can't be asked this way. Its test leaves out the system where it happens, as below.

### A test about one system

Everything general runs on both systems, as one test with one answer. Only the count in `allocations: 12 frees: 12` may differ: on Linux any two equal
numbers will do, since the library makes other objects there. A program of a page that needs one system says so in its first line: `entry system=windows`, and a piece the same way: `piece system=windows`. A test of something only one system has, such as one of its libraries, begins with
`fallback build.target_operating_system == 'windows'` (or `"linux"`) and is told as skipped on the other. Its C functions are declared in a class of
their own. `style/a_test_for_one_system_says_why` lists each such test with what only its system has.

### What a system shows through

A test that expects one thing on Linux and another on Windows stands here with the reason, and has a link to this section above it. Only what the system itself
answers may differ: the file of its C library, what its C types hold, its shell, a mark its files have. Anything else is a fault of the library. The test
`a_test_that_expects_otherwise_on_one_system_says_why` names a test that asks for the system in an `if` and has no such link.

| Test | What differs, and why |
| --- | --- |
| `test_byte_holders` | `echo` ends its line with `\r\n` on Windows, so the output holds one byte more. |
| `test_a_cache_another_user_sealed_is_made_again` | Only Linux marks a file readable by its user alone, so only there is that asked. |
| `test_outside_text_never_stops` | Only a Linux variable can hold bytes that are no UTF-8: Windows keeps its environment in UTF-16. |
| `test_a_foreign_call_filled_in_every_branch_gets_its_argument` | The C library is `ucrtbase.dll` on Windows and `libc.so.6` on Linux. |
| `test_a_number_in_a_union_goes_into_c` | The same. |
| `test_a_declaration_in_an_attribute_is_called` | It asks a function of each system's own library. |
| `test_a_fault_on_a_thread_c_made_names_no_c_call` | The report names the library's file, `fixture.dll` or `fixture.so`. |
| `test_a_fault_in_c_inside_a_callback_names_every_caller` | The same. |
| `test_routine_fault_in_a_callback` | The library breaks the heap. On Windows it makes the system's function for memory fault, in C; on Linux it takes a page away, and the program's own heap faults. |
| `test_native_fault_in_a_routine_from_a_resumable_function` | The same. |
| `test_foreign_exception_through_a_callback` | Windows reports a C++ exception with its code. On Linux the C++ runtime ends the program with an abort and a sentence of its own. |
| `test_foreign_wide_c_classes` | Windows adds the functions only it has for wide text. |
| `test_foreign_wide_rooms` | The same. |
| `test_wide_text_on_every_system` | C's `wchar_t` is UTF-16 on Windows, so an emoji takes two of them there and one on Linux. |
| `test_one_source_calls_a_c_long` | C's `long` holds 4 bytes on Windows and 8 on Linux, so only Windows refuses the large number. |
| `test_process_arguments_arrive_whole` | Windows starts a command through `cmd`, which runs batch files and keeps a line end; Linux starts it through `sh`, which carries no variable whose name it can't read. |
| `test_process_edges` | `cmd` ends its lines with `\r\n`, answers 1 for an unknown command where `sh` answers 127, keeps the quotes that `echo` is given, and a program's output is read in the console's code page. |
| `test_process_settings` | `cmd`'s `echo` prints the command line, and `sh` is made to print each argument. |
| `test_executable_file_name_ends_in_its_ending` | A program's file ends in `.exe` on Windows only. |
| `test_file_is_executable` | Windows has no mark that lets a file run. |
| `test_a_windows_program_can_bring_the_compilers_own_heap` | Only a Windows program is asked to bring that heap, so only there is it started. |
| `test_a_program_in_a_long_folder_starts` | Windows starts no program whose working directory is longer than 260 characters. |
| `test_a_test_run_takes_only_code_of_its_own_system` | One of its two tests is about Windows, so Linux passes it over. |

### A line written as an object goes

A `dispose_foreign_resources()` may only give back to C, so it can't print. A program that shows when its objects go loads the one class that writes through C:

```gdscript piece
uses witness = Witness()

func Shelf() {
    load "../../../.shared/witness"
}

func dispose_foreign_resources() {
    witness.tell("a shelf goes")
}
```

It stands in `tests/.shared/witness/`, and what each system does in its own way in `tests/.shared/linux/witness/` and
`tests/.shared/windows/witness/`. The path is the same from `.programs/` and from the copy that a test compiles. What more than one program
needs goes into `.shared/` too, never into a copy beside each. A program that a test writes
and starts itself loads it from its own place, with more `../`.

### A file written at another time

A file system remembers when a file was last written. A test about that gives the file the moment it needs, and waits for nothing:

```gdscript piece
uses written_time = WrittenTime()

func Cellar() {
    load "../../../.shared/written_time"
    var wine: Path = ".spite/wine.txt"
    var long_ago: Instant? = "2026-01-02T03:04:05Z"
    crash long_ago
    written_time.give(wine, long_ago)
}
```

### No clock decides whether something works

A test asks what happened, not how long it took. A busy computer makes a right program late, and a fast one hides a wrong one.

| What you want to know | Ask |
| --- | --- |
| an optimisation was applied | [the optimised code](#a-test-that-reads-the-optimised-code) |
| a list isn't walked | a count of reads, steps or allocations |
| a reload compiled only what changed | the server's log |
| a compile does no more than it must | [what the compiler counted](#what-the-compiler-had-to-do) |
| something ends | wait for its end. A limit only keeps a stuck test from hanging, so it is minutes away |

The same goes for the compiler and the library: code that waits a fixed time for another process guesses. Wait for its lock, its end or its answer.
How fast something is belongs to the [speed comparison](../compiler/documentation/workbench.md). `style/only_time_is_timed` lists the tests that read a clock by
why they do, so a new one says why it does.

### What the compiler had to do

`CompileWork` compiles the program of a folder and reads what
[the compiler counted](../compiler/documentation/settings_and_plan.md#what-a-compile-had-to-do) meanwhile:

```gdscript piece
uses console = Console()

func Orchard() {
    load "../../../.shared/compile_work"
    var small = CompileWork("small_orchard")
    small.run()
    crash small.code == 0 and small.compiles == 1
    console.print(small.how_many("functions built"))
}
```

Compare a program with one twice as large: about twice the number is right, four times isn't.

### No script of one system

The repository holds no `.sh`, `.ps1`, `.bat`, `.cmd` or `.py` file: a shell script needs another shell on each system. What a test, a check or a
build needs is written in Spite, so it runs the same everywhere (mortaro/spite#1489). The two git hooks in `compiler/scripts/hooks` stay, since git
starts them. The test `the_repository_holds_no_script_for_one_system` looks through all folders, and fails when such a file comes back.

### A test that listens

Listen on `127.0.0.1` or `::1`. When a new program listens on every address, Windows asks the person at the computer whether it may, so a
test about that runs only on Linux.

### A test names no port

No file of the tests holds a port number, since two runs of the tests on one computer, such as the release and the development run of one commit,
would meet at it. A program that listens asks for a free port: `uses ports = FreePort()`, `load "../../../.shared/free_port"` in its
first function, and `ports.take()` for a port of its own or `ports.take_for("name")` for a port that several of its classes share. A program that the test
starts with `--repl-port` gets its port from the test: `Started` takes a free one for each program, so the test writes
`program.flags = ["--repl-port={program.port}"]`, and the program reads it with `ports.of_this_run()`. A child that the program starts itself gets the
port in an environment variable. What a program prints about a port says whether it is the one asked for, not its number.

The test `no_test_names_a_fixed_port` looks through every file and fails at a line that names a number of a port in a file that listens. A test about the
number itself is on its list, with the reason.

### What the compiler says

These lines don't count: how many errors there are, what was formatted or fetched, and an error that a later fix took back.

The compiler doesn't name the class and the function any more, since the file and the line say them. A test that still writes
` (in Shop.sell)` or ` (as above)` at the end of a line is right without it.

### A program the compiler rewrites

```gdscript piece
crash program.is_changed("shop.spite", ["- var first = ages.get_at(\"ann\")", "+ var first = ages[\"ann\"]"])
```

`-` is a line that went and `+` one that came. Every change has to be named, and `[]` says that nothing changed.

### A fixed program is compiled again

What the compiler wrote has to compile as it stands: a second round may fix nothing more and find no new mistake. `is_refused` and
`is_healed` check that by themselves.

### A program that loads a commit

A load with a commit, as `load "../engine@6c7dca9/core"`, needs a repository with that commit. The program brings it along: `.commits/1/` holds the files of the first commit,
`.commits/2/` what the second one changes or adds, and so on. The copy gets a repository made from them, `.repository`, before the compiler starts:

```gdscript piece
func PinnedWidgets() {
    load "./.repository@2aab8d4/package"
}
```

Author and date are always the same, so the commits have the same numbers on every computer. A changed file gives new ones: run the test, and
`git log --oneline` in `.copies/TOPIC/NAME/.repository` shows them.

No test loads a commit of this repository. It would fail wherever the history is missing, in a shallow clone or a downloaded ZIP.

### A program beside its `spite` folder

A program that changes the library stands one folder deeper, `.programs/shop/shop/shop.spite`, with `.programs/shop/spite` beside it.

## The programs of the pages

Many code blocks of the documentation, the library's pages and the skills are programs. The tests in `pages/` build and run them, so that no
page shows code that doesn't work. A block takes part when it has a title:

- `title=<program>/<file>` makes the block a file of that program. The one marked `entry` is where the program starts, and the blocks after it
  with the same program name are its other files. Two programs may not have the same name.
- A block titled `spite/<file>` belongs to the `spite` folder beside the next program on the page.
- An `output` block right after the program's last file is what it prints. A `diagnostic` block there is what the compiler says.
- On the `entry` block, `error` means that the program must be refused, `build=key:value` gives the compiler `--key=value`, and
  `vars=key:value` sets a variable for the program. `network` means that it listens on every address: it is built everywhere and runs only on
  Linux, since Windows asks the person at the screen about each such program.

When the language changes, the pages follow. With the variable `HEAL` set to `true`, the page tests write the form the compiler heals a program
to back into its block:

```bash
HEAL=true ../compiler/compiler/.spite/build/compiler --test=PageTests --standard-library-path=../standard_library
```

They write only the same program spelled differently: a renamed getter and its calls, call parentheses, `var` that became `uses`, `== null`,
`!= null`, spacing and blank lines. A repair that removes, adds, replaces or moves a statement, a condition, a loop or a branch is listed for a
person instead, with the line and both forms, since a page often has that form on purpose. Read `git diff` afterwards.

### The programs of the tests follow too

The same variable makes every test that compiles a program write the healed form back into `.programs/`, by the same rule. Run it with the
whole suite:

```bash
HEAL=true ../compiler/compiler/.spite/build/compiler --test --standard-library-path=../standard_library
```

Only a program that must compile without a word is written, with `is_built` or `Started` without `fixes`, and only when the compiler fixed
it. A program that must be refused, one whose fixes are the answer, with `is_healed` or `fixes`, and one the compiler only formatted keep their
form, since a test may ask about that form with `formats` or `is_changed`. Each file that is written says `healed: PATH`. A program is
written whole or not at all: when one of its files would change more than its spelling, or the compiler made a file it doesn't have, it says
`for a person:` with the file and line, the test fails, and nothing of it is written.

### Every block is a program or says what it is

A Spite block without a title says after its language what it is. None of these words shows on GitHub, and a block that says nothing fails the
test `every_block_says_what_it_is`:

- `piece`: not a whole program. It is compiled, not run: its statements are put in a constructor, or in a function when one of them may leave
  (`fallback`, `return`), and any error fails it, except the few that say only that the rest of the program is missing.
- `inside`: what the compiler writes for a program, or a line that only its library may write. It has to fail as a piece, so nothing that a
  program can say is left unchecked behind this word.
- `error`: it shows something wrong.
