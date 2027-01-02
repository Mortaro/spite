# What a fix does exactly

[The self-healing compiler](../../documentation/self_healing.md) tells a program's author what the compiler repairs. This page is for someone who works on the
fixes: it holds the exact rules of those that need more than a line, and says when each one becomes an error instead. How the fixes are built and who
writes the files is in [architecture.md](architecture.md#fixes).

Two rules hold for all of them. A fix is made only where one answer is right, and otherwise the mistake is an error that says what to write. And a fix is
made only in the program's own files.

## Files and folders

### A misnamed file or folder is renamed

Files and folders are named in `snake_case`. When one isn't, the compiler renames it on the disk, corrects every `load` that names it, and compiles again:

    ToolHelper.spite: fixed: 'ToolHelper.spite' was not named in snake_case, every file is lowercase words joined by '_'; renamed it 'tool_helper.spite'

`toolHelper`, `tool-helper`, `tool helper` and `tool__helper` all become `tool_helper` as well. It is an error instead

- when the name still wouldn't be right, as with `2kit`;
- when something else already has the new name;
- when the file isn't part of the program;
- when a `load` names a path through the folder, as in `load "BadFolder/inner"`.

The program's own folder is never renamed, and neither is its entry file. `x_y.spite` and `xy.spite` side by side both name the class `Xy`, which is an error.

### What a moved file names follows it

When a fix moves or renames a file, it also corrects every path that this changes: links to a page in comments, `load` and `preload` lines, and links in
markdown pages. The line about the move counts them:

    game/BadFolder: fixed: the folder 'BadFolder' was not named in snake_case, every folder is lowercase words joined by '_'; renamed it 'bad_folder'; 3 links and 1 load follow it

It looks at the files of the program, and at the markdown pages in its folder and in the same repository. In the rest of the repository it leaves
out hidden folders, any folder with a `.git` of its own, and every file or folder that the repository's top `.gitignore` names plainly (`output`, `output/`,
`/output/`; a pattern like `out*` isn't followed). Loaded packages and generated files are never changed.

### A file of the program's repository is grouped by its compile

A folder that a program loads from its own git repository belongs to the program's author, so its declarations are put
[in order](../../documentation/style.md#a-file-is-ordered) as well. A small test program can so keep the sources it loads in shape. A file outside of the
repository is never refused because of its order.

What is right in a package doesn't depend on who loads it. So a check that isn't needed in one program stays in the package without an error, and so does a
local made only to be checked, such as `var last = numbers.last`, when a call stands between it and where it is read.

### Files that become a folder

Three files with the same first word become [a folder](../../documentation/classes_and_files.md#a-word-every-name-repeats-is-a-folder), and every place that
names them changes too. Where the new folder hides a class of the standard library, the places that meant the library's say `Spite.Path` from then on. It is an
error when the folder is already there.

## Declarations

### A default the constructor replaces is removed

A default that the constructor overwrites before anything reads it is never seen, so `var values = List<Integer>()` becomes `var values: List<Integer>`. This is
done for numbers, texts, enum values, `null` and empty collections. A default that makes an object of the program, such as `Pet()`, stays, since making it may
do something. So does one that is converted to the written type: `var gate: Gate? = "north"` runs `Gate(from: String)`.

### A default is fixed once

A constructor starts with the [defaults](../../documentation/classes_and_files.md#defaults-run-first-in-every-constructor), so the line of a default is built twice:
in the constructor, and alone. The first build that finds something to fix writes and reports it, and names its own function. The other one reads the line as it is
fixed by then, so what it finds there is left out. The holder of a line is the declaration that starts nearest above it: what the compiler writes for the class
(`copy()`, `==`) stands behind the last declaration, with the line of the first attribute. In a file with tags it is the default that is compared with what is
written, not the constructor it is built in.

### A fix follows the lines another fix moves

Two fixes can meet in one body: the last `if` of a function becomes a `fallback` and its lines move left, and one of those lines holds a local that only
exists to be returned. The fixes run from the last found to the first, so the lines have moved when the other fix looks for its own. A fix waiting for a line
of a body that moved looks for it where the body went (`tests/conditions/an_if_before_the_empty_answer`, `declared_twice`).

### A union declared twice

Two classes of one folder that declare the same `union` or `type`, with the same name and members, get
[one in the folder's class](../../documentation/classes_and_files.md#a-union-or-type-two-classes-declare). Two with the same name and different members stay,
unless they would end up in the same class. That is an error.

### A moved type is followed by its name

When a union or a type moves to the class of its folder, the classes that declared it name it plainly afterwards. Other files may name it through its old class, as in `Tag.Named`. They get
the new name in the same fix, also where it is handed to a function (`is_one(shown, Tag.Named)`). When one of those files can't be rewritten, or the old name stands
where no fix can rename it, the type doesn't move, and the compiler says so.

### A moved union names its classes from where it lands

The declaration that lands in the folder's class names each of its classes so that it is found from there. A name that
means the same class from both places stays as written. Any other is written as the shortest name that reaches that class
from the new place, also one that no name found in the old place, such as the program's `Cat` written bare in a loaded
folder, which becomes `Shop.Cat` when only one class is called `Cat`. It is the same fix, so the new file is written once.

### A union member is written with its name

The fix for an unknown type that stands among a union's members changes the member's name together with its type.

### A union of one class

A union with one member says nothing its member doesn't, so [the union goes](../../documentation/values_and_types.md#unions) and the member is written wherever it was
named, in the file that declares it and in every file that names it from outside. It stays an error when the one member may be `null`, when another file names the union
and the member has type arguments or no class of its own, and when a file that names it can't be rewritten, such as one of a package.

### A map that collects nothing

`dogs.map_bark()` collects what each `bark` returns. When `bark` returns nothing and the call stands on a line of its own, only the calls counted, so it becomes
`dogs.each_bark()`. When something reads the list it is an error, since only the moron knows whether `bark` should have returned a value.

### A passed singleton is taken out

A parameter whose type is a singleton is [taken out](../../documentation/classes_and_files.md#a-singleton-is-never-passed), with its argument at each call, and the
function reads the singleton. It is an error when the singleton takes arguments, the parameter may be `null`, the function is used as a value or assigns the
parameter, or another class has a function of the same name.

### A text setting that is compared becomes an enum

A setting of `Environment` or `Build` whose text the program only compares with texts written in the code is an enum, so the compiler writes one:
`var level = "low"` becomes `enum Level` and `var level: Level = 'low'`. The values are the default and every text the setting is compared with, in an `if`, a
`switch`, a `fallback` or a `crash`. They are found in every file of the program, also through a local or a parameter that holds the setting, and such a
parameter becomes an `Environment.Level`. The comparisons follow as in [every comparison of an enum](../../documentation/self_healing.md).

The setting stays a text when:

- the program does anything else with it than compare, print, write it into a text or set it to a text written in the code
- its default is empty, or one of the texts can't be a value of an enum, as `"3.2"`
- only the default is ever named, since an enum of one value could never be set
- a file that the compile doesn't read uses it in one of these ways

The functions that the compiler writes into a settings class itself, such as its getters and `copy`, say nothing about how the program uses a setting, so they don't
count. A `_:` in a `switch` over the setting goes when every value has a case. Otherwise it stays and is then [refused](../../documentation/control_flow.md#switch-over-values),
as in a `switch` over any enum: only the author knows what the values without a case mean.

When `Level` is taken, the enum is called `LevelKind` (`tests/settings/an_enum_of_a_setting_finds_a_free_name`).

### A getter and a function change places

A function that only answers a value of its object becomes a getter, and a getter that makes something new becomes a function
([the rule](../../documentation/functions_and_operators.md#a-value-worked-out-from-the-object-is-a-getter)), with all their reads and calls,
in every file and in the same compile. A name stays where the
function is passed as a value, wrapped, called by a tag, or asked for by a `type`. It is an error that names both places where the new name is taken, or a `type` reads
the getter as an attribute. A read inside an argument becomes the call there, and the next round takes it out onto a line of
its own, as [every call in an argument](../../documentation/style.md#one-call-per-line) is, or names the line where that would change something.
A function in which another fix of the same compile still waits is judged in the next round, on its changed code: a class test that is decided
while compiling is no change to the object.

### A fix waits for one that changed its name

Each fix judges the program as it was built, so it doesn't see what another fix of the same round wrote. A fix that renames a getter or a function, or removes a
function that only hands on, waits for the next round when a name it changes was written as a read by another fix, or a call it would rewrite is rewritten already.
`get_summed()` is then `summed` in the source before `get_summed` is looked at again, and becomes `summed()` with the rename. Before anything is saved, what the other
fixes of the round wrote is read once more: a bare read of a name that became a function stops the compile, with nothing saved, since it would answer the function itself.

A read that is [compared through](../../documentation/failure.md#a-call-that-may-answer-null-is-held-before-it-is-compared-through) needs a `var` once it is a
call. The `var` goes before the statement, so only where it asks at the same time and as often as before: not for a `while` condition, an `else if`, what
stands right of an `and` or an `or`, after something else that is worked out first, or in a tag. There the getter stays as it is, and the error names the line.

## Statements

### A condition that is always the same

`if 2 > 1` is replaced by the code that runs. A condition on a field of `Build` or on what a generic class is filled with stays, since it is known only in
this build or this copy.

### An `if` that is a guard

An `if` that only returns `null`, `0`, `false` or `""` becomes a `fallback` with the opposite condition. With a comment in the `if`, or in a constructor, it is an
error.

### A loop that adds up a list

A `while` from 0 to `prices.count` that only does `total = total + items[index].price` becomes `var total = items.sum_price()`, which is 0 for an empty
list, as the loop is. The empty `total` and the index may stand in either order above the loop.

A loop that adds up the items themselves, `total = total + prices[index]`, stays. `sum()` answers `null` for an empty list, and [a place that can't be null
refuses it](../../documentation/values_and_types.md#a-value-that-may-be-null-is-refused-where-a-place-cant-be-null), so no line says the same.

The loop stays when

- the index is read after the loop, or anything besides the addition happens in it;
- the total starts at another number, or its type isn't the type of what is added, since the loop would convert each item and the function wouldn't;
- the class is generic, since `var total: Integer` would be right in one copy only.

`sum()` of decimals answers `0`, never `-0`, as adding to `0.0` does.

### A value that is named first

A loop may give the item, or a value it reads from it, a name before using it:

```gdscript piece
while index < heroes.count {
    var hero = heroes[index]
    var age = hero.age
    ages.append(age)
    index = index + 1
}
```

This is `heroes.map_age()`, the same as with `ages.append(heroes[index].age)`. The loop stays when

- the value is used twice, or the name has a written type;
- the value isn't worked out every time and first, as when it is only appended inside an `if`.

### A call moves to a line of its own

A call inside an index or an argument ([one call per line](../../documentation/style.md#one-call-per-line)) goes to a line of its own in front of the statement,
and its name stands where it was, so `ages[following()] = 4` is `var following_index = following()` and `ages[following_index] = 4`. Calls inside calls move
inside out. Who makes a call, and the calls in its own arguments, go with it.

- **The name** is the function's, then `index` or the name of the parameter: `widest()` given to `resize(width: Integer)` is `widest_width`. A `_` in front and
  an `_of` at the end are left out, and an ending that is there already isn't written twice. Where the values are taken as a list, or a function held in a
  value is called, the ending is `value`, and in a range too. A taken name gets a number, `widest_width_2`.
- **Nothing the program does may change.** The call stays, and the error names the free name, in the condition of a `while`, in an `else if`, right of an
  `and` or an `or`, where no line stands in front (an attribute's default, a `case`, a tag's children), and after another call of the statement that stays.
- **What is read before the call** is read after it once the call moved. That is fine when the call has no effect, or when it can't assign any
  attribute that the line reads. An item, a division, or a getter, an operator or a conversion of the program read before it needs a call without an effect.
  Numbers and texts that become part of a text, as in `console.print("{total} made", following())`, are only read, and so is the `count` of a list.
  In `ages[place] = value` the value counts as read before the index. `satisfies_type` and `has_function` have no effect, also where the compiler answers them
  itself and the built program holds no call of them.

The proof `rules_after_building` runs it, since only a built program says what a call may change and which parameter it fills. `AbstractSyntaxTree.InnerCalls` walks a
statement in the order it runs and decides, for the error and the fix alike, and `MovedCalls` asks the study of assignments, which is made only when a call has to
be asked about. The moved calls are written at once and the compile starts again, before a later proof reads the tree. A file that another fix still waits
to write is left to the next round. A line typed into a running program is never rewritten, and its error only asks for a `var`.
The checks after a swap rewrite nothing either, because the compile server holds the trees it read and not the files. Their error says the new line.

A call of a function that `getters_give_what_is_there` may make a getter waits for it, since `Bank(lake.wide())` then only has to become `Bank(lake.wide)`. The
proof `calls_that_wait` comes right after and moves what is still a call.

### A loop over a list another object holds

The list may be reached through attributes, as in `team.ages`, which becomes `team.ages.sum()`. The path holds plain attributes only, none of which can be
`null` or has a getter.

A template takes its list once. So where the loop calls something, a function or a getter, it stays if anything that call can reach assigns an attribute of
that name, since it could put another list in its place. That goes for a list in an attribute of the object itself too. A list in a parameter or a `var` can't
be replaced. What a call reaches is followed by name, so a function of the same name in another class counts, and so does every function the program passes
around as a value.

### A `while` that runs once is an `if`

A `while` whose first round is surely its last becomes an `if`. `AbstractSyntaxTree.Walk.Round` works through the body as it is written and
keeps what each local surely holds. The round is the last one when every path leaves the function, or when the condition is surely false at the end of it.

Only a local is followed, one that is declared once in the function and holds a whole number or a `Boolean` that the text shows. What a branch writes counts when
all branches write the same. So a loop stays when its end depends on an attribute, a call, a field of `Build` or what a generic class is filled with. It
also stays when a call or a getter stands before the part that ends it: in `while is_open() and going`, the second test calls `is_open` again, and an `if`
wouldn't. `while true` stays the error it is.

A loop that sleeps stays too, since each of its rounds is
[a frame](../../documentation/concurrency.md#a-wait-in-a-frame-does-not-hold-the-frame): a call that waits goes on beside it, and in an `if` it would hold
the program. `AbstractSyntaxTree.Walk.Sleeping` looks for `sleep` in the body and in the functions of the same file it calls. A call of a function that stands
in another file of the class counts as one that may sleep.

The new `if` is then treated as any other. One whose condition is known goes away, one inside another `if` joins it, and the last one of a function that asks
whether a value is there becomes a `fallback`.

### What doesn't change in a loop is written before it

A line that does the same in every pass of a `while` is written before the loop, as long as the program surely stays the same, also when the loop never runs:

- a local that nothing assigns, when its value is made of literals and of locals and parameters that the loop doesn't assign. Only comparisons, `and`, `or`,
  `not` and the arithmetic of decimals count. `factor * 2` of whole numbers [stops the program when it doesn't fit](../../documentation/values_and_types.md#arithmetic-that-does-not-fit-halts),
  so it is moved only when the loop surely runs and nothing but moved lines stands before it
- a `fallback` or a `crash` at the top of a loop that surely runs, such as `while index < 3` right after `var index = 0`
- a `fallback` at the top of a loop that ends a function without an answer, since leaving before the loop then does the same as a loop that never runs

An attribute, a call, a getter and a text with a hole stay, because a called function or another thread may change what they give. What moves out of an inner
loop goes on out of the loop around it. What stays is asked in every pass. The machine code only works out some of its values once
([optimizations.md](optimizations.md#what-a-loop-does-not-change-is-computed-before-it)).

### A line in `dispose_foreign_resources()` that only lets go

`owner = null`, `items = List<Item>()` and `items.clear()` go out of a `dispose_foreign_resources()`, and so does an `if` of only such lines whose condition calls nothing. A
`dispose_foreign_resources()` with nothing left in it goes as a whole:

    team.spite: fixed: this 'dispose_foreign_resources' gave nothing back to C, and what an object holds goes by itself; removed it

`items.clear()` stays, and is [an error](proofs.md#a-dispose_foreign_resources-only-gives-things-back-to-c), when another object may hold the same list, since it would find it empty.
So does a line whose attribute has a `set_` function of its own, which runs code.

### A comparison through a value that may be null

`return held.size == 3` with a `held` that may be null becomes `fallback held` and the `return` after it
([the rule](../../documentation/failure.md#comparing-needs-no-narrowing)). That happens only where the function did the same before: nothing after the
line would have run, and it answered what a `fallback` answers. So it is

- a `return` in the body of a function that answers a `Boolean`, or an `if` without an `else` that is the last statement of a function with no answer;
- with `==`, where a missing value means false, and with the comparison first in its condition, so that nothing else ran before it;
- with no getter on the way to the value, since the `fallback` would ask it a second time.

Everywhere else a `==` is written out on its own line: `var is_three = held.size == 3` becomes `var is_three = held and held.size == 3`. A missing `held` never equals
`3`, so there is one right form. It stays an error, which shows the line to write, where the moron has to choose or the compiler can't tell:

- with `!=`, which may or may not hold when nothing is there;
- when the other side may be `null` too, or is a call or a calculation, since two missing values could count as equal;
- in a generic class, whose copies may differ, and through a getter.

A read through a getter waits until it's known [whether the getter becomes a function](#a-getter-and-a-function-change-places). If it does, that fix writes the
comparison out, and otherwise the error is told.

### A comparison no copy builds

`value.class == Named` with a `type` or a union is fixed while the function is built ([the rule](#a-class-compared-with-a-type)). A generic class that nothing fills and a function that nobody calls are
never built. So after building, the compiler looks for such comparisons in the program's files that no copy built, and fixes or refuses them in the same
way.

### A class compared with a type

`==` and `!=` ask which class a value is, so a class is never equal to a `type` or a union (D5793). The fix asks what the compared value *is*, not how
the comparison is written (D5794): when one side is a `Class` and the other names a type, it writes `kind.satisfies_type(Named)`, with `not` in front for `!=`,
in either order. A class reached as `held.class`, as a variable, a parameter, an attribute, an item of a list or the answer of a call is one case, because the
fix builds the value and asks its type. Where the comparison is an argument of a call, it is written there, and the rule that computes a call in an argument
on a line of its own then runs on it as on any other call.

What the fix writes compiles: `satisfies_type` of a class known only while running is [answered while running](../../documentation/reflection.md#a-class-handed-over-is-narrowed-first),
and it narrows where `==` does (D5795). It fixes a comparison in a file that is rewritten. A file of a library or a package is never rewritten, so there the
error names the spelling. A side that names a class in the code on both sides (`$element_type == List`) is no question about a held class and is left alone.

### A function that only hands on

`team.get_count()` with nothing in it but `return names.count` [is no function of its own](../../documentation/style.md#a-function-does-not-only-answer-a-member). The function
goes, and each caller writes what it handed on: `team.count` becomes `team.names.count`, and `team.append(name)` becomes `team.names.append(name)`, in every file of the
program. `func held()`, which only reads an attribute, becomes the getter `get_held` first and goes in the next round.

A function that a `type` the class is given to declares is left alone, with no error: without it the class no longer fits. The type may declare the function, or the
attribute that a getter or a setter stands for.

It stays an error that shows what to write when [some caller can't be rewritten](proofs.md#who-calls-a-function-that-only-hands-on): a union or a member
template calls it, it is passed as a value, a caller is generic or stands in a package, or a function nobody calls names it.

### Bits written with the signs of another language

`&`, `|`, `^`, `~`, `<<` and `>>` are functions of a whole number in Spite. The parser reads the signs in a file that it may repair, and makes the tree of the
call: `flags & mask` is `flags.bits_and(mask)`, marked with the sign (`written_operator`). The fix `fixes/while_reading/bit_operator` tells it right after
the file is read, so it is among the fixes that keep the tree out of the cache, and the printer writes it. So it makes
no difference where the sign stands: in an argument, a condition, a list, a text's hole or over two lines.

- The signs bind as in Python, Rust and Go: `~` closest, then `<<` and `>>`, `&`, `^` and `|`. All of them bind closer than a comparison and looser than `+`. So
  `flags & 4 == 4` asks whether the bit is set. In C it would mean `flags & (4 == 4)`, which has no meaning for numbers here.
- A `&` between comparisons, as in `(age > 3) & (age < 9)`, stays an error: it asks for `and`.
- A value that is computed in place, as in `flags + 1 << 2`, stays an error: only a name [calls a function](../../documentation/style.md#one-call-per-line), so
  the value needs one first. On the right side, as in `flags & index + 1`, it is an argument like any other.
- `&=` and the other signs that write their answer back stay an error.
- `2.0 ** 3.0` becomes `2.0.power(3.0)` after a decimal, since only decimals have `power`.

A sign that isn't one of the program's words is no token: the lexer keeps it aside. `parser/bit_marks.spite` finds the sign that stands before a token. The file
is parsed before its spelling is judged, and a sign the parser had no place for is the error that it was.

### A change written with the signs of another language

`+=`, `-=`, `*=`, `/=`, `%=`, `++` and `--` are read where a statement may stand, and written out as `target = target + value`, whatever the target is:
`ages[0] += 5` becomes `ages[0] = ages[0] + 5`, `++total` becomes `total = total + 1`, and `answer *= 3 + 1` becomes `answer = answer * (3 + 1)`.

It is an error instead where no statement stands, as in a condition, an attribute's default or `{ }` in a tag, and when the target holds a call,
as in `pick().count += 1`, since writing the target twice would call it twice: the call goes on a line of its own first. So is a `+=` whose next line is
indented no deeper, since it has no value.

### A case or a key without its colon

A case of a `switch` and a written key are followed by a `:`. In a file that it may repair, the parser reads on where the colon is left out and the
value stands on the same line, as in `{"tea" 2}`, and notes it in the file's tree (`colons_left_out`). The fix `fixes/while_reading/missing_colon` tells
each one, and the printer writes the colon. It stays an error where nothing follows on the line: before a `,`, before a `}` and at the end of the line.

### A declaration written as elsewhere

In a file that it may repair, the parser reads past a `=` after the name of an `enum`, past the `,` between the entries of an `enum` or a `union`, an enum's
value without its single quotes and a function's answer without its `:`. It notes the words in the file's tree (`declared_otherwise`), the fix
`fixes/while_reading/written_declaration` tells each one, and the printer writes the declaration as Spite has it. Where the
validator of the same name has no one answer, the parser stops as before.

### A form of another language

`load("level")`, `new Creature()`, `this.age` and `self.age` are read past by the parser in a file that it may repair, where the validator `borrowed_form` has
one answer: `this.age` stays where the function declares an `age` of its own. The parser notes what it skipped in the file's tree (`borrowed_forms`), and the fix
`fixes/while_reading/borrowed_form` tells each one. Inside a text's hole they are not read.

### A choice between two values is an `if`

The parser reads `a ? b : c` wherever a value may stand, in a file that it may repair and where the colon belonging to the question mark is there. It keeps it as
a call marked with `is_a_choice`, whose arguments are the condition and the two values. The fix `fixes/while_reading/ternary` writes it out:

| Written | Becomes |
| --- | --- |
| `return a ? b : c` | `return b` inside an `if`, and `return c` after it |
| `size = a ? b : c` | an `if` and an `else` that each assign |
| `var size = a ? b : c` | `var size = c`, and `size = b` inside an `if` |
| `a ? run() : stop()` on its own | an `if` and an `else` that each call |
| `show(a ? b : c)`, or in an index, a condition, a text's hole or a larger value | `var chosen` in front of the line, made like the `var` above |

A choice inside the last value, `a ? b : d ? e : f`, becomes an `else if`, or one more `if` with a `return`.

- **A `var` gets its type from the value it starts with.** So it starts with a number, a text, `true`, `false` or a name, and only when the other value fits that
  type: `var size = ready ? 1 : 2.5` starts with `2.5`. If only the first value can stand there, the condition is turned around. A written type settles it.
- **The order stays.** A choice inside a larger value moves only when no call stands before it, and when nothing was read before a call it holds itself.
- **What is left is an error that says what to write**: in the condition of a `while`, in an `else if`, in a `case`, right of an `and` or an `or`, in an
  attribute's default, in a tag, for two values whose type the file doesn't show, and for enum values where no type is written.

`AbstractSyntaxTree.Choices` holds what the rule asks: `Choice` lists the conditions and values of a chain, `Kinds` tells the type a value shows, and `Order`
what is worked out before it. `NamedChoice` makes the pieces around a choice anew instead of changing them: a parse that changed the attributes of a
piece would undo what the compiler has proven about them across every parse.

### One call gets one fix

`debt.get_negated()` becomes `-debt`, and isn't also read as the getter of `negated`.

### Two fixes of one switch

A `switch` over an enum can have cases that are written as texts and a `_:` that nothing reaches. The texts become values of the enum and the `_:` goes, both in
one round: each fix changes the statement of the file, never a copy that an earlier fix made for the checks. A value that a fix replaces in a line that another
fix removes counts as replaced and then removed.

## In a file with tags

Fixes are made in a file with tags as in any other, also inside a tag. Where one would have to change a statement around a tag, it may be an error instead.

### A fix of one value reaches a tag

A fix of a single value changes only that value. `<Label count={_count.sum(1)} text={'calm'} size={2} />` becomes
`<Label count={_count + 1} text="calm" size={2.0} />`.

### A fix of a statement reaches a tag

A statement inside a block, such as an `if` or a `while` among the tags, is fixed as well. One that stands directly among the tags stays an error. Three `if`s that
each return a tag don't become a `switch`.

A fix that takes several lines away, such as the `if`s that become one chain, takes them all from the file with its tags as written
(`tests/markup/a_chain_of_ifs_beside_a_tag`).

### A local that only returns its tag

`var badge = <Badge text="kept" />` followed by `return badge` becomes `return <Badge text="kept" />`.

### Branches that make the same tag

Two branches that make the same tag with one different prop become
[one tag and a getter](../../documentation/markup.md#branches-that-make-the-same-tag-become-one). The getter's name is made from the tag and the prop.

### A loop a member template replaces is rewritten in a file that holds tags

This goes for a loop that a function of the list does in one line ([style.md](../../documentation/style.md#the-short-form-is-the-only-form)), and for an attribute
that nobody reads. A loop that writes tags stays.

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| who writes the files and starts the compile again | `fixes/fixes.spite` |
| a word or mark from another language | `fixes/tokens/` |
| the shape or order of one file | `fixes/abstract_syntax_tree/` |
| names, files and folders of the whole program | `fixes/after_reading/`, `fixes/after_late_reading/`, `fixes/move.spite` |
| what needs the types or the proofs | `fixes/after_building/`, found by its folder ([how](architecture.md#a-fix-after-building)) |
| whether something can be fixed | the rule of the same name in `validators/` |

---

Back to: [The Spite compiler](README.md).
