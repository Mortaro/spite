---
name: spite-compiler
description: Patterns for changing the Spite compiler itself, in compiler/ of the Spite repository. Use before editing, reviewing or debugging the compiler's source, its scripts or how it is built and proved. For writing ordinary Spite programs use the spite skill instead.
---

# Changing the Spite compiler

The compiler is a Spite program, so [the language skill](../../../skills/spite/SKILL.md) applies to every line of it. This
page adds what only the compiler's source follows. How it works is explained for people in
[compiler/documentation/](../../documentation/README.md): read the page of the stage you change. Under "Where to look" it names
the files and folders of the code, and the test `compiler_pages_are_true` fails when one of them is gone: a file you move or rename
is changed there too.

Every code block of a page names its language, or GitHub shows it without colours: `gdscript` for Spite (GitHub doesn't know `spite`),
`bash` for commands, `text` for messages and folder trees, and `output` or `diagnostic` for what a tested example prints.

## From an issue to a pull request

Do the steps in this order. Each ends with a **check**. Go on only when it holds, and never skip one because the answer seems clear.
`N` is the number of the issue. The commands are for Git Bash and start in the folder of the repository.

### 1. Read the issue

```bash
gh issue view N -R mortaro/spite --json title,body,comments --jq '.title, .body, (.comments[]|"--- comment", .body)'
git grep -n "spite#N\b" -- decisions
```

The newest comment wins over the text, and a later decision wins over both. A note at the top that a refactor or a newer issue takes
this one over counts too: then there's nothing to do here. "Partly done" means that part of it is on `master`, and the comments say
which. Copy every open box (`- [ ]`) into a file of your own.

#### Is it still wanted, and still missing?

Always ask both before you write anything. An issue keeps the words of the day it was filed, and the language moves on.

**Has a decision made after it changed what it asks for?** Such a decision often names the feature and not the issue. So search for the
words of the feature too, in every spelling you can think of, and read the rows that are newer than the issue:

```bash
since=$(gh issue view N -R mortaro/spite --json createdAt --jq '.createdAt[0:10]')
git grep -h -i -E "typed cop|per class" -- decisions | awk -F'|' -v since="$since" '$2 >= " " since'
```

**Is it built already?** Look for the work under the issue's number and under the feature's words, then try it:

```bash
git log origin/next --oneline --grep="#N\b"
gh pr list -R mortaro/spite --state all --search "N"
git grep -n -i -E "typed cop|per class" -- documentation compiler/documentation tests
```

Run the issue's program with the newest compiler. A page or a commit that says it works isn't enough: see it work.

| You find | You do |
|---|---|
| A later decision asks for something else | Change nothing. Name the decision in a comment on the issue, and stop |
| Every open box works already | Write no second version. Bring the test that shows it, and say so in the pull request |
| Some of the boxes work already | Do the others, and say which ones you left out and why |
| A decision that only seems to touch it | Ask. Name the decision and the sentence of the issue |

Do the same before you file an issue: it may be open, built or decided against.

**Check:** you can say for each box what somebody would see when it's done. When two of the sources disagree, or a box needs new syntax or
a new public name, stop here and ask. Name both sentences.

### 2. Make a place to work

```bash
git fetch origin
git worktree add ../spite_N -b a_name_for_the_change origin/next
mkdir -p ../spite_N/compiler/.spite
cp compiler/.spite/spite.exe compiler/.spite/spite.functions ../spite_N/compiler/.spite/
cd ../spite_N
```

**`next`, not `master`.** `next` holds everything that is finished and lands on `master` together. Your branch starts there and your pull request goes
there. If you were given a branch that starts at `master` and has no work yet, move it first: `git fetch origin && git reset --hard origin/next`.

**Check:** `git status` is clean, `git branch --show-current` answers your new name, and `git merge-base --is-ancestor origin/next HEAD && echo yes` answers `yes`.

### 3. See the fault

Write the issue's program into a folder outside the repository. The folder, the file and the constructor have the same name:
`order_total/order_total.spite` starts with `func OrderTotal()`. Then, in that folder:

```bash
/path/to/spite_N/compiler/.spite/spite.exe --release --hot-reload=false < /dev/null
```

The compiler repairs your file while it reads it, so keep a copy for the next try.

**Check:** you see what the issue describes, word for word. If you don't, you may have a different program: use the issue's own text.
Only when every open box works with the issue's own program has the fault gone. Then go on with step 4, and your test shows it.
"It's repaired already" also needs the other half: the same test must fail with the compiler the issue was reported with. If it passes
there too, it isn't the issue's fault that you tested.

### 4. Write the test, and see it fail

| The test asks | Where it stands |
|---|---|
| what code answers | `tests/<topic>/<name>/<name>.spite`, a function `test_<name>` with `crash` |
| what the compiler refuses or rewrites | the program in `tests/<topic>/.programs/<name>/`, its test in `tests/<topic>/<topic>_tests.spite` with `Compiled` |
| a program from outside: it stops, reads the console, takes flags or reloads | the same two places, with `Started` |

[The page of the tests](../../../tests/README.md) shows each. Then, in `tests/`:

```bash
../compiler/.spite/spite.exe --test=test_<name> --standard-library-path=../standard_library
```

**Check:** it says `fail`, and the reason is the fault of the issue. A mistake in the test or a missing word in your own expected text is a fault
of the test. If it passes, it doesn't test the issue.

Then add the relatives: another type, an attribute as well as a local, a call through a function value. One of them is the case that must **not**
change: a repair that also catches its neighbour is the most common step back here.

What to show for which kind of change, and how to run the tests: [Test the compiler](#test-the-compiler).

**A test shows what its name says.** Ask: what would I have to break in the compiler so that this fails? If nothing comes to mind, the
test shows nothing. Write down what you broke to see it fail.

It runs on Windows and on Linux with one answer. Only a test about something one system has, such as one of its own libraries, begins with
`fallback build.target_operating_system == 'windows'` ([a test about one system](../../../tests/README.md#a-test-about-one-system)).

The folder, the file, the class and the constructor of a program have the same name. Otherwise the compiler renames them for you, and the test
is another one than you wrote.

### 5. Find the cause

Start from what you can see: search for the words of the message with `git grep -n "words" -- compiler`, and read the whole function that
decides. Then read who calls it.

**Check:** write one sentence: "`function` in `file` decides X, but it should decide Y, because Z." If you can't fill in the Z, you have
found the place and not the cause: read on.

A build takes long, so prove the sentence first. Print the value the function decides by, or change the one line, and see that the issue's
program answers differently. A complete repair of a wrong cause has cost a whole night here.

### 6. Repair it there

As little code as it takes, in the style of the file. Look at how the neighbouring case does it. Never do one of these:

- a special case for the test, or the name of a library class in the compiler
- a changed or deleted test, so that it passes
- the same logic written once for Windows and once for Linux
- an `if` for a system in a pass, in the lowering or in the code that prints machine code. A flag or a number that is only set on one
  system is the same `if` ([one layer for each system](#one-layer-for-each-system))
- a second walk over the whole program for one rare case
- a proof or a search that starts again for each function, class or statement it meets: twice the program must not take four times as long

Let the compiler check the source before you build it. This takes a few minutes:

```bash
cd compiler/compiler
../.spite/spite.exe --validate-unreached --hot-reload=false --standard-library-path=../../standard_library < /dev/null
```

**Check:** no line with `error:` and none with `fixed:`. After a `fixed:` line, look at `git diff`, keep what is right, and check again.

### 7. Build the compiler and run your test again

This can take 20 minutes, so start it in the background. Only one such build at a time.
[`SPITE_ONLY_BUILDS`](../../documentation/settings_and_plan.md#a-build-that-is-not-run) keeps the compiler from starting what it built.

```bash
SPITE_ONLY_BUILDS=true ../.spite/spite.exe --hot-reload=false --standard-library-path=../../standard_library < /dev/null
cd ../.spite
mv spite.exe spite_before.exe; mv spite.functions spite_before.functions
cp ../compiler/.spite/build/compiler.exe spite.exe; cp ../compiler/.spite/build/compiler.functions spite.functions
```

On Linux the built file is `compiler`, without an ending. From here on, `spite` typed alone is the wrong compiler: it's the installed one and doesn't
have your change.

Run your test, then the tests of what you touched: `git grep -l "a word of your feature" -- tests` finds them.

Your compiler is a development build and works about eight times slower than the one you started with. "Stopped after 100 seconds" says nothing
about your change then: build it with `--release` and ask again.

**Code that both systems share is tested on both.** On Windows, `--target-operating-system=linux` makes the Linux program, and you run
it on a Linux computer. If you have none, write "Linux: not run". A repair for one system has often shown the same fault on the other.

**Check:** your test passes now. For every other failed test, put `spite_before` back and run it again. Fails there too: name it in
the report. Passes there: your change broke it, so go back to step 5. Only a test that ran out of time is run once more, alone, before you believe it.

### 8. Show that nothing got slower

A pull request that makes the compiler or the programs it builds slower is sent back, however right it is. So you find out first.

| You changed | Measure |
|---|---|
| only words: a page, an error's text, a test | nothing. Write "no code changed that runs" |
| reading, checking, a fix, a proof | how long a **build** takes |
| a pass, the lowering, the machine code, the library | how long a build takes, and how long a **program** runs |

A small program doesn't show everything. If you changed the machine code or how memory is taken and given back, write "second round not measured"
under your doubts: whoever reviews it lets both compilers build the compiler first and compares those. One such change looked free
in its own test and cost 8 % there.

**Both sides are built the same way, by the same compiler, from the same commit.** Your new compiler and the one you started with are not
such a pair: one is a development build and the other a release. So build the commit you started from too:

```bash
git worktree add --detach ../spite_N_before "$(git merge-base HEAD origin/next)"
mkdir -p ../spite_N_before/compiler/.spite
cd ../spite_N_before/compiler/compiler
SPITE_ONLY_BUILDS=true ../../../spite_N/compiler/.spite/spite_before.exe --hot-reload=false --standard-library-path=../../standard_library --executable-path=../.spite/spite.exe < /dev/null
```

Then let the [workbench](../../documentation/workbench.md#compare-the-speed-of-two-compilers) take turns with the two, six times each. It builds
[a program that takes the changed way](#a-program-to-measure-with), which stands outside of the repository, and runs what they built:

```bash
cd compiler/workbench/workbench
../../.spite/spite_before.exe --release < /dev/null
.spite/build/workbench.exe --task=compare_speed --old-compiler=/path/to/spite_N_before/compiler/.spite/spite.exe --new-compiler=/path/to/spite_N/compiler/.spite/spite.exe --folder=/path/to/speed --flags="--items=100000 --rounds=20000"
```

If you changed the machine code, add `--second-round`: each compiler then builds the compiler first, and those two are compared.

**Check:** it says one of three things for the build, and one for the program:

- **no difference shown:** the times overlap. Write that, not "it's faster".
- **slower:** by more than 3 %, there is no pull request yet: go back to step 6. By less, say so with both middles.
- **faster:** it got faster, by the difference of the middles.

**A compiler is timed as it was built by itself**, since only a build of its own runs its loops over all functions in bands. When its processor
time stays the same and the wait grows, a loop has lost its threads: build it again with `SPITE_COMPILER_CHECKS=lone_loops`, and it names each loop
that ran in order and the class it found held twice ([the check](../../documentation/settings_and_plan.md#a-loop-that-runs-in-order-because-an-object-is-held-twice)).

One run of each proves nothing: the same compiler, twice on the same source, has differed by 10 %. Nothing else may run meanwhile, no build
and no test. If you can't have a quiet machine, write "not measured" and why. That's an honest answer, and a guess isn't.

#### A program to measure with

It takes one to five seconds, uses what you changed, and prints its result, or the compiler leaves the work out. Its sizes come from
the command line, or the compiler works the result out while it builds. Two files, `spite/environment.spite` and beside that folder `speed/speed.spite`:

```gdscript title=spite/environment.spite
var items = 0
var rounds = 0
```
```gdscript title=speed/speed.spite entry vars=items:1000,rounds:3
uses console = Console()
uses environment = Environment()

func Speed() {
    load "../spite"
    var numbers = List<Integer>()
    var index = 0
    while index < environment.items {
        numbers.append(index)
        index = index + 1
    }
    var total: Long = 0
    var round = 0
    while round < environment.rounds {
        total = total + sum_above(numbers, round)
        round = round + 1
    }
    console.print("total {total}")
}

func sum_above(numbers: List<Integer>, least: Integer): Long {
    var sum: Long = 0
    var index = 0
    while index < numbers.count {
        var number = numbers[index]
        if number > least {
            sum = sum + number
        }
        index = index + 1
    }
    return sum
}
```
```output
total 1498496
```

Put what you changed into `sum_above`. Then measure this one, too, as it stands: it shows whether programs pay for something they don't use.

### 9. Go through the boxes

**Check:** for each box, you can name the test or the output that shows it. Read every word of the box: "also in a loop", "on both systems", "and says so".
A box without proof stays open, and you say so. Then read `git diff` from top to bottom, and take out everything that the issue doesn't
need. The page that describes the feature must be true now.

### 10. Open the pull request

**The compiler rewrites sources while it reads them**, also those of a test in whose folder you ran it. So look before you commit:

```bash
git status --short
git diff --name-only "$(git merge-base HEAD origin/next)"
```

Every file in both lists is one you meant to change. Put any other back with `git checkout origin/next -- <file>`. For experiments, copy
a test's folder to a place outside of the repository.

```bash
git add <each file by its name>
git commit
git push -u origin a_name_for_the_change
gh pr create -R mortaro/spite --base next --title "🐛 what works now" --body-file ../text_of_the_pull_request.md
```

The title starts with a gitmoji, as a commit does: 🐛 for a repair, ✨ for something new, ⚡ for speed, 📝 for pages. The commit's form stands in [AGENTS.md](../../../AGENTS.md#commits), with the name of the model you really are. The text of the pull request:

```text
Written by <your model>.
Refs mortaro/spite#N

What was wrong: the sentence from step 5.
What changed: in two or three sentences.

| Box | Shown by |
|---|---|
| the words of the box | the test, or "open: why" |

Tests run: which, where, how many failed.
Speed: middle before and after of six runs each, for the build and the program, or "not measured" and why.
Doubts: what you did not run, what you only think, where this may be wrong.

Ready: <the commit>
```

**Check:** `gh pr view --json files` lists only files that belong to the change. Then stop. Don't merge it, don't close the issue and don't
tick its boxes: that comes after the [review](reviewing.md).

### What costs the most tries

| You write | It has to be |
|---|---|
| `for item in items` | a `while` with an index, or `items.each(function)` |
| `console.print(boxes.count_of(1))`, a call inside a call | `var number = boxes.count_of(1)`, then `console.print(number)`. The same inside `[ ]` |
| `items[0].name` | `items[0]` may be missing: `crash items[0]` or `fallback items[0]` first |
| `if size > 255` | a private attribute that names the number: `var _largest_byte = 255` |
| `console.print` or `program.exit` in a class that doesn't have it | `uses console = Console()` at the top of that class's file |
| an attribute or parameter that nothing reads | take it out, or read it. In a test, print it |
| `fallback index >= 0` in a function that answers `-1` for "none" | `fallback` answers 0 there, which is a place in the list. Write `if index < 0 { return -1 }`, or answer `Integer?` |
| `if file_name { … }` where an empty text is a value too | `if file_name != null`: an empty text, list or dictionary counts as false, and so does 0 |
| a comment that explains | a better name. A comment is one link to a page, outside of functions |
| several runs of one test at once | one after the other: they share the test's folder |

### When you get stuck

- **The fault comes and goes:** run the test a hundred times and count. Look for the order of events that makes it happen every time, and
  test that order.
- **Two repairs have failed:** the cause is another one. Go back to step 5 and write a new sentence.
- **The repair grows over many places:** open the pull request as a draft with the failing test and your sentence from step 5, and
  ask for a design. That's a good result.
- **Something stands still:** stop it, find out where it stands, and say so. Don't wait for it.

## Where a change goes

- **One path.** Anything that is only a shorter way to write something becomes plain Spite when it is desugared, and every
  later stage sees the plain form. Never teach a later stage about a surface form (D5050).
- **Can plain Spite say it? Then it's a class in `desugaring/`** (D5643): one class for one form, in `written/` when a file alone tells
  what it means, in `typed/` when its types do. [The page](../../documentation/desugaring.md) shows the three functions it has, and lists
  the forms that have no class yet.
- **Desugaring never writes a file** (D5054). The file on disk keeps the short form (a node the compiler
  replaces keeps the author's one in `written`, and `Fixes.text_to_save` prints that), and errors speak about what was written.
- **A validator finds a mistake and writes its words.** It is handed content (tokens, a tree, facts), decides from that
  content, and never reads files or applies fixes. No caller decides a mistake and hands a validator the words.
- **A fixer rewrites.** It is told the fix can be done and assumes the problem is there.
- **Whatever can be fixed is fixed, never refused** (D1767). Before you write an error, ask what the author can only have meant. If there is one
  answer, the compiler writes it into the file and prints a `fixed:` line. An error is for a real choice, and it names the choices. A
  message like "write X instead" or "delete the ','" is a fix that nobody has built yet.
- **A printer writes text.** No other stage does.
- **A generator holds system details only.** Anything true on every system belongs in the low intermediary representation
  ([one layer for each system](#one-layer-for-each-system)).
- **Whatever goes wrong silently is a bug.** Give a compile error, or a crash that names its cause. Never guess.
- **The defaults are known by their mark.** A stage that treats a class's defaults apart asks the function's
  `defaults` block (`runs_only_its_defaults`, `is_its_defaults`, `rest_after_the_defaults`), never the name
  `_attribute_defaults` ([the defaults](../../documentation/high_representation.md#the-defaults-a-function-runs-first)).
  Every constructor starts with its own block, so a making through a constructor runs no other defaults; what it
  replaces is taken out of that block (`defaults_left_out`).
- **Only `Environment` knows the build's kind.** A stage never tests hot reload, development, check or REPL: a pass asks
  `Environment` in `should_run`, or hand the stage a setting or an implementation
  ([no stage tests the mode](../../documentation/settings_and_plan.md#no-stage-tests-the-mode)). The test
  `compiler_stages_never_test_the_mode` lists the places that still do: never add one.

### One layer for each system

Shared code asks a question, and each system answers it in a folder of its own. So a further system is a further folder, and no
place in shared code has to be found and changed for it.

| What differs | Where the answer stands |
|---|---|
| how a call to C passes its values | `generators/x64/conventions/`, one table for each convention |
| system calls, the start, faults, unwinding, the executable's format | `generators/windows_x64/` and `generators/linux_x64/`, through the contract `X64.SystemEmitting` |
| what the compiler itself needs of the computer | `compiler/systems/windows/` and `compiler/systems/linux/` |
| what a program needs of it | `standard_library/windows/` and `standard_library/linux/` |

- **When you want to write `if` for a system**, add a function to the contract that each system fills, with nothing where there is nothing to do.
- **Look for the hidden ones.** `if words_in_registers > 0`, true on one system only, is such an `if`. Shared code once decided by the size of a struct
  how it goes to C. That was the rule of Windows, and Linux programs got garbage without a word.
- No pass and no code that prints machine code has such an `if` (D5659). Comparing files doesn't find a hidden one. A test that runs on both systems with one expected text does, so general features never get a test
  for one system.

## How the code is laid out

`folder_layout/` refuses a build that breaks this. The whole table is in
[the folders](../../documentation/architecture.md#the-folders).

| You add | Where |
|---|---|
| a flag | one `var` line in `compiler/spite/environment.spite`, read typed (`environment.hot_reload`); when more must be said about it, one line in `command_line/setting_kinds.spite` ([settings](../../documentation/settings_and_plan.md#what-more-is-said-about-some-settings)) |
| a process the compiler starts with its settings | the words of `CommandLine.SettingKinds.flag_words` over `CommandLine.build_constants()` (or `Launch.words_for`); never `--name=value` written again ([a setting as text](../../documentation/settings_and_plan.md#a-setting-as-text)) |
| a check only compiler work needs, that reports and changes nothing | a word in `command_line/asked_checks.spite`, asked with `SPITE_COMPILER_CHECKS` ([checks](../../documentation/settings_and_plan.md#checks-for-whoever-works-on-the-compiler)); never a flag |
| a rule | `validators/<layer>/<rule>/validator.spite`, class `Validator` with a `check...` that returns a `Validators.Answer`. A rule that reads a whole file is found by its folder, `validators/tree_rules/`, and has `must_run_after`, `should_run` and `check` ([how](../../documentation/architecture.md#a-rule-on-the-tree)) |
| a fix | `fixes/<layer>/<rule>/fix.spite`, class `Fix`, which asks its rule and only rewrites; found by its folder, with `must_run_after`, `should_run` and `rewrite` ([how](../../documentation/architecture.md#a-fix-on-the-tree)); one that needs types answers the kinds of place it is for in `at_a_name`, `at_a_value`, `at_a_statement`, `at_a_recorded_site` or `over_the_built_program` ([how](../../documentation/architecture.md#a-fix-after-building)); only `fixes/tokens` lists its own in `every_fix.spite`; a class that only helps a fix stands in `fixes/` |
| a proof | `proofs/<proof>/proof.spite`, class `Proof`, registered in `pass_lists/proof_list.spite` |
| a high pass | `high_optimization_passes/<pass>/pass.spite`, class `Pass`, found by its folder, with `must_run_after`, `should_run` and `optimized`, and `runs_again_after` when it runs more than once ([how](../../documentation/architecture.md#how-a-pass-gets-its-place)). Add it to the order in the test `the_passes_run_in_one_order` |
| a low pass | `low_optimization_passes/<pass>/<pass>.spite` and `pass.spite` beside it, found and placed like a high pass; the low line of the same test |
| something done by hand with a finished compiler (compare two, time one) | a task of the [workbench](../../documentation/workbench.md), `compiler/workbench/`; never a shell or Python script (D5550) |
| a text the compiler prints from its data | `printers/<name>/printer.spite`, class `Printer(input)` with `text()` |

- **A class too big for one file** keeps its fields in one `...State` object, and each concern is a class of its own that takes
  that object. A concern never takes the entry class (a reference cycle) and never holds another concern: it makes the one it
  needs as a local over the same state.
- **Copy with `copy()`**, never field by field. Give a list field you write into its own `copy()`, and write beside it only
  what the copy changes ([copies](../../documentation/architecture.md#a-copy-carries-every-field)).
- **Number per function.** A made-up name or a list of sites never counts across functions, so a function is built the same
  whatever was built before it.
- **A body notes each answer it reads that other functions add** (`context.body_reads.note`), at the `Context` table its
  helpers read. A new such table gets a note, and `SPITE_COMPILER_CHECKS=body_reads` names a body that read without one
  ([records](../../documentation/high_representation.md#a-body-records-what-it-read)).
- **A node the desugar makes** is marked `is_desugared` and never placed in the file's tree.
- **An instruction does one job.** A run-time halt is a `Check` or a `Stop` of its own.
- **A union that holds a number is two words** in the lowering: the value and its class, 0 for a pointer
  ([a number in a union](../../documentation/low_representation.md#a-number-in-a-union-is-two-words)). Never take its word 0
  for a pointer: `is_a_pointer` stops on such a type. In registers, count through `Counting` (it asks
  `TwoWordValues.pointer_test`) and read the class with `TwoWordValues.class_of`; for a place in memory, ask `may_point` and
  store `TwoWordValues.for_a_place`. An attribute of such a union has a class word place
  (`Layout.class_word_offset_of` >= 0): code that loads, stores, clears or lets go of an attribute by its offset must
  load or write that word too ([an attribute of two words](../../documentation/low_representation.md#an-attribute-of-two-words)).
  A list of such a union keeps 16-byte items: take the size from `Meanings.item_size_in`, never a fixed 8
  ([a list item of two words](../../documentation/low_representation.md#a-list-item-of-two-words)).

**A long file is fine when it describes one pass.** A reader follows a pass more easily in one file than through helpers scattered over ten. What goes out is code that
stands in several places: before you write a walk or a small question, look whether another file has it already (D5779).

## Building with the cache

An entry is found by what a file says, never by where it lies ([the cache](../../documentation/cache.md)). So a second
checkout or a git worktree needs only the entries of the files that differ, if it uses the same folder:

- By default each program keeps its own `.spite/cache`, so a new worktree starts empty. Give every worktree of one
  machine the same `--cache-path=<folder>`. Builds may use it at the same moment.
- Compiles that start together on an empty folder each fill it with the same entries (mortaro/spite#1955). Let one build finish first, then start the others.
- Each compiler has a tree of its own inside, so a compiler you are trying out can't spoil another one's entries.
- Three things need a folder of their own: each round of a build that compares a compiler with the one it built, a test
  about the cache itself, and a measurement with an empty cache.
- It keeps what reading a file gives. Names, types, proofs and machine code are worked out on every build, so a full
  cache doesn't make a large build short.
- Never delete the cache to make a fault go away. A result that changes with the cache is a bug: keep the folder and
  file it.

## Spare the disk

An SSD wears out by what is written to it. On 2026-12-25 agents had written 842 GB in 30 hours to a disk that holds one
terabyte. Little of it was Spite: 81 running programs, tests included, wrote about 1 MB a second, and one agent that
counted files wrote 18 to 40.

- **Never walk a large folder tree**: no `du`, `find`, `grep -r`, `ls -R` or `Get-ChildItem -Recurse` over a folder of
  worktrees, tests or caches. Windows notes on the disk when each folder was last read, so looking writes too. Search
  with `git grep` and `git ls-files`, and open files by their path.
- To learn what fills a disk, count once, into a file others can read, and say where it lies.
- Wait for a file you know by its name, never by listing folders again and again.
- Don't copy a checkout. Use one worktree for a piece of work, and the next piece goes into the same one ([Branches and worktrees](#branches-and-worktrees)).
- Give every worktree the same `--cache-path`, and never empty it. An empty cache is written again in full.
- Keep the installed compiler, the one before it and the one you work with. Delete the rest of yours when a landing is through.
- While you work, run the tests your change can reach. The whole suite runs once, for the landing.
- Never save memory by putting it on the disk.
- A change to what the compiler writes is measured like its time: count the files and bytes of a first build, of one
  with nothing changed, and of one with one word changed, before and after.

## Branches and worktrees

A branch lives as long as its work. On 2026-12-26 this repository had 413 branches on one computer and 41 on GitHub.
Most of them had landed long ago, and between them lay forgotten repairs of two faults that every build still had.

- **One branch for one piece of work**, begun from the newest `master` and named after what it changes. The comment on
  its issue names the branch, so nobody takes it for a leftover.
- **Once its content is on `master`, the branch goes**, on your computer and on GitHub, and its worktree goes first.
  Whoever lands the work does it in the same sitting.
- **Ask by content, not by commit.** A landing may give commits new numbers, and then `git branch -d` refuses although
  everything has landed. No line of `git cherry` that begins with `+` means that everything is there:

  ```bash
  git fetch origin
  git cherry origin/master the_branch
  git worktree remove path/of/its/worktree
  git branch -D the_branch
  git push origin --delete the_branch
  ```

  A line with `+` can still be work that was changed on its way in. Compare it with `master` before you decide.
- **Commit before you stop.** Work that ends early, is replaced or has to wait is committed to its branch first, unfinished as it is,
  with a message that says what is missing. A file that lies only in a folder is found by nobody and holds that folder forever.
- **Never `--force` a worktree away.** When git refuses, it holds files that are saved nowhere else: commit them, or ask
  the owner about that folder by its name.
- **A branch is discarded by a judgement, never by its age.** Run its tests with today's compiler first. A test that
  still fails has found a fault, so the repair is brought over instead. When the branch really isn't needed, its issue
  gets a line with its last commit and the reason, its commits go into a `git bundle`, and then it goes.
- **Leave the branches of others alone**: one that an open pull request or an assigned issue names belongs to somebody.
- **Never a bare `git stash` or `git stash pop`.** All worktrees share one stash, so you'd take somebody else's work. Commit to your branch.
- In a script, `cd folder || exit 1`: after a failed `cd`, everything that follows happens in the wrong place. Never delete with a
  variable that may be empty: `"${folder:?}"`.
- A closed pull request keeps no branch: what is still wanted of it moves to a new one, or into its issue.

## Pull requests

Every piece of work arrives as a pull request, also when it was made on the same computer, so that the owner can follow later
how each change came about.

1. **Push early, as a draft.** Open the pull request against `next` with your first commit, and push after each finished step.
   Work that only lies on one computer is lost with it.
   When the test that shows your fault stands only in the branch of a landing, begin from that branch and give it as `--base`. Your pull request
   then shows only your own change.
2. **At most five issues, better one.** Small pull requests land the same day, and the compiler everybody works with stays new.
   Leave out what can't be finished and say so.
3. **Name the issues as `Refs mortaro/spite#N`, never `Closes`.** An issue is closed after its code is on `master` and each box has its
   proof, by whoever lands it. Don't close issues, tick boxes or file new ones yourself: put what you found into the text.
4. **The text says**, for each issue: what was wrong, what changed, why this way and what was tried and dropped, which tests fail
   before and pass after, and which box is left. Then what ran and where (Windows, Linux, Wine), and what nobody has checked.
   Wine is an early warning, never a proof for Windows.
5. **Join the newest `master` before you say that it's ready**, and repair what that breaks. Never rebase or force-push a branch somebody
   may have read. Search for conflict markers afterwards, `|||||||` too.
6. **`Ready: <commit>`** as the last line of the text, and the draft taken off, mean: finished, and nothing more is coming. Then stop. What comes up
   later is a new pull request. If it isn't ready, say which test fails.
7. **Whoever lands it reads the change** ([how](reviewing.md)), joins it with the others that are ready, and builds and tests them as one. A change with a
   step back, a covered symptom or a weakened test stays out, with a comment that says what is missing. The rest lands without it.
8. **Every commit names its author**, the model and version that wrote it, as its last line:

   ```text
   Co-authored-by: Claude Haiku 5.5 <noreply@anthropic.com>
   ```

   Write the name you run as, not the one of this example. The owner wants this line in every commit, also when the tool you work in leaves it
   out by default, and a hook refuses a commit without it. The text of the pull request begins with the same name: `Written by Claude Haiku 5.5`.
   Join with a merge, never a squash, so each commit keeps its author. A repair by somebody else is a commit of its own.

## Changing what the cache keeps

A wrong cache entry gives a wrong build with no message, so ([the cache](../../documentation/cache.md)):

- A shape of the tree that gains an attribute gains a line in `cache/file_entry/tree_writing.spite` and in
  `tree_reading.spite`, and the format's version in `cache/file_reading.spite` goes up.
- A cache entry is outside data: its reader never stops on its bytes. Read counts with `count`, tags and places in a list
  with `index_below(limit)`, and let `is_whole` decide at the end; a broken reading answers `null` and the entry is put aside.
- A file the compiler writes and reads back whole (like the reload manifest) is a class converted to `Json` or `Buffer`,
  not code written by hand.
- A rule or fix of a file asks about another class or the file's place only through `Symbols.FileQuestions`.
- A setting that changes what a cached stage answers goes into that stage's key.
- Nothing kept may hold an absolute path, or name the program or the folder it was made for: a new kind of entry belongs to
  a file, a class or a function, with the answers it asked for in its key. That is what lets a worktree add only its
  difference.

## Optimisations

- They live in the intermediary representations: never in the language, a library signature or the shape of a program.
- They are proven again on every compilation from the code as it stands. When the proof fails, the code runs as written.
- They are decided at compile time and never change what a program prints or answers, the order of its errors included.
- They follow shapes, not names. One that knows `List.append` by name is a special case.
- Each comes with a test that reads the low IR or counts, never only with a measured time (D5557): [how to write
  one](../../../tests/README.md#a-test-that-reads-the-optimised-code).
- Plain code that is slow or uses too much memory is an issue for the compiler, never a reason to write the program, the
  library or the compiler differently.
- How the compiler lays a class out in memory is its [secret shape](../../documentation/secret_shapes.md), what the file declares
  its written shape. Reflection, crash reports and typed lines speak only of the written one.
- A singleton that blocks parallel work is a compiler bug (D184).
- Work the compiler starts in parallel (bands, overlapped work) must write nothing another loop reads: the loop rule
  trusts that. A new place that starts it (`handle_of("Parallel"...)`) proves it and is listed in
  tests/work_started_in_parallel_writes_nothing_the_loop_rule_trusts (D5605).
- Development builds do none of this: they translate plainly and quickly, and give the same results (D4530).

### An optimisation that helps only one case

That is a win (D5644). Don't drop it because it slows down other programs: make the compiler find its case.

The same goes for one that looks useless (D5797). A number measured over the compiler or an ordinary program is only an average.
Before you write "not worth it": name the program it would help most, write it, and measure it. Give the idea up only when
no such program wins clearly, or the compiler can't recognise it. Write down both measurements.

1. **Name the case in one sentence** by what the program does: "a list whose smallest item is taken again and again". If the
   sentence needs the name of a class, it isn't a case yet.
2. **Find it while compiling.** A program without the case gets the same code as before, byte for byte. Nothing asks while the program runs.
3. **Write two tests.** In one the case is there, and the test reads in the low IR (`program.flags = ["--inspect=low-ir"]`) that the technique was
   used. In the other the program looks similar and the case is missing by one detail, and the test reads that it was left alone.
4. **Write a third test if two techniques can meet** at the same list, object or loop: a program with both cases, which shows that both are
   still used, or which one wins and why.
5. **Run every test that reads optimised code**, not only yours. This lists them:

   ```bash
   git grep -nE "low-ir|optimization-report" -- "tests/*_tests.spite"
   ```

   One of them fails: your change took a technique away from another program. Don't change what that test expects. Find out why the
   other case is no longer found, and repair that.
   `--test=CountedTests` says the same about [whole programs](../../../tests/README.md#the-counted-programs): a number that got worse
   is a program that does more work now. Never raise a written number to get the test to pass: that needs a reason in the pull request. A better one is taken over.
6. **Measure both programs of step 3**, as step 8 above says. The one without the case may not get slower.
7. **Add a line to [techniques.md](../../documentation/techniques.md)**: the case, the technique, the two times. If it lost somewhere, write that
   down under "Good in one case, bad in another". A failed try with numbers helps the next one.

## Never do

- Test with the installed `spite`: only the compiler you built has your change ([test the compiler](#test-the-compiler)).
- Write C, or standard library code, in the compiler.
- Name a library class or member as text where reflection can name it: a rename must break the build.
- Declare a `union` or a `type` whose members another one already holds with the same meaning.
- Refuse plain code for memory reasons, or ask a program to be reshaped.
- Hold a refactor back for a benchmark. The same results are enough; a slowdown is an optimisation issue.
- Fix a renamed library name in programs (D5052).

## While you work on the compiler

- **Start long work once, and read its answer once.** Put the build, your tests and the tests of what you touched into one background command that
  ends by printing only the failures. Don't come back between the steps, don't look whether it's still running, and never print a whole log.
- Before every install, and after a change to the library, run `--validate-unreached` alone in `standard_library/`, once as it is and
  once with `--target-operating-system=linux`. Do it in a copy that has `documentation/` beside it, since it rewrites files and
  checks the links in comments.
- When the kinds of builds could differ, run the tests in both: with `--test` and with `--test --release`.
- The whole suite runs once per landing, not once per issue.
- A new fault that only your build has is repaired with the change. It becomes an issue when the compiler in use has it.
- One build of the compiler at a time on a machine with 16 GB or less. A test that depends on time runs alone, and more than once.

**Code that writes out again what the standard library already does is a finding too** (D5440), in any program you read: Slop,
a test, the compiler itself. Report the code as it stands, the library's way, how often you saw it, and where the two would
answer differently: that decides between a fix and an error. Don't build the fix along the way; each pattern becomes its own
issue, as #1403 did for paths written as text.

On Linux the tests run with the same commands.

## Test the compiler

How to write a test at all stands in the [Spite skill](../../../skills/spite/SKILL.md#test-what-you-write). This is what's different for the compiler.

**Choose by what the change does:**

| You changed | Show |
|---|---|
| what a program answers | the value, in a development and a release build |
| an error or a fix | the whole message with file and line, and the rewritten source. Compile the rewritten source again: it has to be clean |
| an optimisation | that it happened: a line of `--inspect=low-ir` or `--optimization-report`. The right answer alone doesn't show it. Then a program where it must **not** happen |
| memory | `--debug-memory`: as many frees as allocations |
| a crash report | the report, in both builds |
| hot reload | a running program, a save, and what it prints after it |
| the cache | the same bytes with an empty cache, a full one, and one filled by another version of the source |
| something about one system | the same program on both systems. A test for one system only is for a feature that only one has |

**Try to break your own change** with what other tests forget: `null`, an empty list, a union, a generic class, a class of a package, a function passed
as a value, a loop that never runs, two threads, a file with an earlier error in it.

**Never test with the installed `spite`.** It doesn't have your change, so its tests pass and say nothing. The installed compiler builds yours, and
yours compiles and runs the tests, with the library of this repository:

```bash
cd compiler/compiler
spite --release --standard-library-path=../../standard_library < /dev/null
cd ../../tests
../compiler/compiler/.spite/build/compiler --test --standard-library-path=../standard_library < /dev/null
../compiler/compiler/.spite/build/compiler --test --release --standard-library-path=../standard_library < /dev/null
```

- Both runs count. The first tests a development build, the second the optimised one, and a fault often shows in only one of them.
- Type the whole path. `spite --test` in `tests/` runs too, but then the installed compiler compiles the tests.
- Built it in step 7 already? Then skip the first two lines. Changed the compiler since? Then build again, or you test the change before.
- `--test=UnionTests` runs one group, `--test=test_union_declared_with_equals` one test.
- The tests that call a compiler use the one at this path, so it's always the one you built.

Where each new test goes stands in [the page of the tests](../../../tests/README.md).

More to know:

- While you work, run your tests and those of the code you touched. All of them run once, for the landing.
- **Leave the cache alone.** All builds share it, so the library is read once. Don't delete it, and give a test a cache of its own
  only when the test is about the cache.
- **All tests at once are one command:** `--test` in `tests/`. The compiler [compiles them in parts](../../documentation/settings_and_plan.md#a-large-test-run-is-compiled-in-parts), as many at once as the free memory allows.
- Each test still writes its program to the disk (mortaro/spite#1691). So don't run a large group again and again to look for one fault: run the one test.
- **A failure is real until you know its cause.** Run the test alone and with the compiler from before your change. "It fails now and then" is a fault too.
- Linux runs before the push, not after it. A listing that only Linux reaches once stopped every hot reload there, while Windows passed all tests.

## Build and prove

1. Build in `compiler/compiler/`: `SPITE_ONLY_BUILDS=true ../.spite/spite.exe --hot-reload=false --executable-path=../.spite/spite_next.exe`
   is the development build, for trying a change. `--release` in place of the variable and `--hot-reload=false` makes the optimised one.
   The first thing a new release compiler does is compile a hello world and its own source.
2. Run the tests your change touches ([test the compiler](#test-the-compiler)).
3. When everything for the landing is in, build to a fixed point with the [workbench](../../documentation/workbench.md)'s task
   `fixed_point`: the installed compiler builds the source, and each result builds it again until two are the same bytes.
4. Run all tests once in each build. Run again only what failed. The workbench's task
   [`prove_a_landing`](../../documentation/workbench.md#prove-a-landing) builds, checks the library and does this with one command.
5. Let the pages and the tests follow the language, before the push: run all tests with the new compiler and `HEAL=true`
   ([how](../../../tests/README.md#the-programs-of-the-tests-follow-too)), repair by hand what it lists, and read `git diff`. Commit what it
   wrote on its own. A second run changes nothing.

A change to how a development build starts is also held to a big program:
the workbench's task [`compare_starts`](../../documentation/workbench.md#hold-a-start-to-an-older-compiler).

Land many issues together with one build and one proof (D4651). If one issue breaks the proof or takes much longer, take it out
and land the rest. The tests run on Windows and on Linux before the push: a fault on one system is
a fault of the landing.
