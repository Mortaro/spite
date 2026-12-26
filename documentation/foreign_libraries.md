# Foreign libraries and operating systems

A program can use any library that has functions for C, and that is nearly every library there is. You open its file, say what each function takes and
returns, and call it:

```gdscript title=foreign_call/foreign_call.spite entry system=windows
var console = Console()
var c_runtime = DynamicLibrary()

func ForeignCall() {
    var opened = c_runtime.load_file("ucrtbase.dll")
    crash opened
    c_runtime.declarations["length_of"] = DynamicLibrary.FunctionDeclaration(
        "strlen",
        [DynamicLibrary.Argument("text", DynamicLibrary.CString)],
        DynamicLibrary.CSize,
    )
    var text_length = length_of("spite")
    console.print(text_length)
}

func length_of(text: String): Long {
    var call = DynamicLibrary.Call(c_runtime.declarations["length_of"])
    call.arguments["text"] = text
    return call.call()
}
```
```output
5
```

There is no special keyword, no header to read and no file to generate. `DynamicLibrary` is an ordinary class. The standard library reaches the operating
system in the same way, so before you call the system yourself, look whether `File`, `Process` or another class already does what you need.

The usual way is to give the library a class of its own that opens it and declares its functions. The rest of your program then sees only Spite:

```gdscript title=kernel32/kernel32.spite entry
singleton

var _library = DynamicLibrary()

func Kernel32() {
    var opened = _library.load_file("kernel32.dll")
    crash opened
    _library.declarations["move_file"] = DynamicLibrary.FunctionDeclaration(
        "MoveFileExW",
        [
            DynamicLibrary.Argument("from", DynamicLibrary.CWideString),
            DynamicLibrary.Argument("to", DynamicLibrary.CWideString),
            DynamicLibrary.Argument("flags", DynamicLibrary.CInt),
        ],
        DynamicLibrary.CBool,
    )
}

func move_file(from: String, to: String, flags: Integer): Boolean {
    var call = DynamicLibrary.Call(_library.declarations["move_file"])
    call.arguments["from"] = from
    call.arguments["to"] = to
    call.arguments["flags"] = flags
    return call.call()
}
```

## Opening a library

`load_file(path)` opens a `.dll`, `.so` or `.dylib` and returns whether that worked. The functions that you want to call go into `declarations`. All classes on this
page, with everything they have, are in [the library's page](../standard_library/documentation/foreign_libraries.md).

A file that doesn't open is not an error yet. Decide with `fallback opened` or `crash opened`. If you call into it anyway, the program stops and names the
function and the file. So does a call of a function that the library doesn't have.

A name without a folder is looked for beside the program first, so a library that you bring needs no path. On Windows the system's own libraries, such as `user32.dll`,
`bcrypt.dll`, `d3d11.dll`, `dxgi.dll` and `opengl32.dll`, are always taken from the system's folder, so that a file somebody left beside your program can't take their
place. To open your own copy of one of them, name its path.

`d3dcompiler_47.dll` and `vulkan-1.dll` are the exception: programs often bring them, so the one beside your program comes first. If you don't bring one, a file left there
by somebody else would run in your program.

The library is closed when the object goes. Each function is looked up once, at its first call.

### What a library exports

`exports()` is a list with the `name` and the `address` of each function. To ask whether there is one: `library.exports().find_by_name("strlen")`.

## Declaring a foreign function

```gdscript piece
library.declarations["length_of"] = DynamicLibrary.FunctionDeclaration("strlen", [DynamicLibrary.Argument("text", String)], Long)
```

- **`"length_of"`** is the name that you use. **`"strlen"`** is the name in the library.
- **The arguments** stand in C's order. Each has a name of your choice and a type: a [class for a C type](#c-classes), or a Spite type
  [that C understands](#what-crosses).
- **The last one** is what the function returns, or `Nothing`.

The compiler reads the declarations while compiling. Each value is cast to the type of its argument, and the call is as quick as a call from C.

If you need one C function with different arguments, declare it twice under two names. One name with two different declarations is an error.

### A name in a variable

The name of the C function, or the whole declaration, may stand in a variable first:

```gdscript piece
var _prefix = "Get"

func Kernel() {
    var asking = DynamicLibrary.FunctionDeclaration("{_prefix}CurrentProcessId", [], Integer)
    kernel.declarations["asked"] = asking
}
```

The compiler has to know the name. So the variable or attribute gets its text where it is declared, and nothing gives it another one. A name that is known only
while the program runs is an error: declare the entry of `library.exports()` that has it, as [below](#a-function-at-an-address).

### An entry filled on some paths

A declaration that is written at the top level of the constructor is always there. One that is written elsewhere, for example inside an `if`, may be missing.
Read it into a variable and check it:

```gdscript
var declared = library.declarations["length_of"]
fallback declared
var call = DynamicLibrary.Call(declared)
```

### What cleans up after a call

Most pointers that a C library makes have to be given back: a file is closed, a window destroyed. The last argument of a declaration names the function that does
it, and you never call it yourself. If there is nothing to clean up, write `null`:

```gdscript
var close_handle = DynamicLibrary.FunctionDeclaration(
    "CloseHandle",
    [DynamicLibrary.Argument("handle", DynamicLibrary.CPointer)],
    Nothing,
    null,
)
kernel.declarations["create_file"] = DynamicLibrary.FunctionDeclaration("CreateFileW", [...], DynamicLibrary.CPointer, close_handle)
```

Hand over the declaration itself, kept in a variable or an attribute. A lookup like `kernel.declarations["close_handle"]` is an error here, because it answers `null` for
a name that isn't there.

The cleanup may be in another library. Then the class of that library keeps the declaration as an attribute, and you hand over `kernel.close_handle`. It belongs to the
library whose `declarations` it was written into, and that library stays open until the cleanup has run:

```gdscript
var close_handle = DynamicLibrary.FunctionDeclaration(
    "CloseHandle",
    [DynamicLibrary.Argument("handle", DynamicLibrary.CPointer)],
    DynamicLibrary.CBool,
    null,
)
var _library = DynamicLibrary()

func Kernel() {
    crash _library.load_file("kernel32.dll")
    _library.declarations["close_handle"] = close_handle
}
```

The call answers a `CPointer`. When nothing holds it any more, the cleanup runs, at the same moment a `drop()` would: at the end of the block that made it, or
together with the object that keeps it. To clean up earlier, set what holds it to `null`.

- **A call that failed** cleans nothing up. For a `CPointer` that is 0 or -1 (a call of Linux itself: below 0), for a `CBool` it is false, for a number it is below 0.

A pointer like this can't be kept as a number, because a number doesn't hold it. Storing it in a `Long`, returning it as one or handing it to a parameter of that
type is an error: use `DynamicLibrary.CPointer`. You can still compare it as a number, and hand it to C.

A C function that says "failed" with a positive number isn't covered. Neither is a 32-bit answer of a library function declared as a `CPointer`, nor a
pointer that was turned into a number elsewhere.

#### What the cleanup gets

The arguments are matched by name. Those of the call go to the arguments of the cleanup with the same names and types: a cleanup with `device` and `sampler` gets
the `device` you passed, which stays alive until then. The new pointer goes

- to the argument with the name of the [`CNewPointer`](#a-pointer-that-c-writes),
- or, when the call answers it, to the one argument of the cleanup that the call doesn't have: `CloseHandle` takes a `handle` and `CreateFileW` doesn't, so `handle` is
  the new file.

It is an error if the cleanup never gets the new pointer, if it needs something that is in neither place, or if the types differ.

A call that makes no pointer, like one that locks a file, ties its cleanup to the first pointer it was given that the cleanup takes too. The newest cleanup runs first:
unlock, then close.

### A pointer that C writes

Many C functions answer only whether they worked, and write the new pointer into memory. Declare that argument as a `CNewPointer`. You don't fill it: you read it after
the call, as a `CPointer?` that is null when the call failed.

```gdscript
kernel.declarations["open_token"] = DynamicLibrary.FunctionDeclaration(
    "OpenProcessToken",
    [
        DynamicLibrary.Argument("process", DynamicLibrary.CPointer),
        DynamicLibrary.Argument("access", DynamicLibrary.CInt),
        DynamicLibrary.Argument("handle", DynamicLibrary.CNewPointer),
    ],
    DynamicLibrary.CBool,
    close_handle,
)

var call = DynamicLibrary.Call(kernel.declarations["open_token"])
call.arguments["process"] = process
call.arguments["access"] = 8
var opened = call.call()
var token = call.arguments["handle"]
```

A pointer that nobody reads is cleaned up when `call` goes.

### A function at an address

Sometimes a library gives you the address of a function while the program runs. Declare it with an `Export` in place of the name:

```gdscript title=function_at_an_address/function_at_an_address.spite entry system=windows
var console = Console()
var kernel = DynamicLibrary()

func FunctionAtAnAddress() {
    var opened = kernel.load_file("kernel32.dll")
    crash opened
    var found = kernel.exports().find_by_name("lstrlenA")
    if found {
        kernel.declarations["length_of"] = DynamicLibrary.FunctionDeclaration(
            found,
            [DynamicLibrary.Argument("text", DynamicLibrary.CString)],
            DynamicLibrary.CInt,
        )
    }
    var length = length_of("spite")
    console.print(length)
}

func length_of(text: String): Integer? {
    var declared = kernel.declarations["length_of"]
    fallback declared
    var call = DynamicLibrary.Call(declared)
    call.arguments["text"] = text
    return call.call()
}
```
```output
5
```

## Calling a declared function

Make a `DynamicLibrary.Call`, fill each argument by its name, and run it with `call()`. Every argument has to be filled. If C crashes in there, the
[report](failure.md#what-a-native-fault-reports) names this line.

## What crosses

| Spite | C |
|---|---|
| numbers, `Boolean` | the same number |
| an enum value | its number |
| `String`, as an argument | `const char*`, without copying |
| `String`, as a result | `const char*`, copied. The original stays C's |
| `List` of numbers, `Buffer` | the address of the contents. What C writes there is in your list |
| a `type` that holds only numbers | a struct, [by address or by value](#a-struct-by-value-or-by-address) |
| a [C class](#c-classes) | the C type it is named for |
| a function | a pointer to a function ([below](#calling-back-into-spite)) |
| `Long` | any pointer or handle |
| an object of a class | can't cross. How it looks in memory is up to the compiler |

A constant of C is a value of an enum that you declare, with [its number](values_and_types.md#numbering-an-enums-values).

### Argument widths

A plain Spite number is passed as 64 bits, and C reads as many of them as it declared. So a `0` or a `-1` arrives right whatever the width. Two things are
yours to get right: use a `Float` where C has `float` and a `Double` where it has `double`, and on macOS with ARM, give arguments after the eighth their exact
type.

## C classes

Where it matters exactly which C type is meant, name it:

`DynamicLibrary.CInt` is an `int`, `DynamicLibrary.CString` a `const char*`, `DynamicLibrary.CPointer` any pointer or handle
([all of them](../standard_library/documentation/foreign_libraries.md#dynamiclibrarycint-dynamiclibraryclong-dynamiclibrarycsize-dynamiclibrarycbool-dynamiclibrarycpointer-dynamiclibrarycstring-dynamiclibrarycwidestring-dynamiclibrarycvalue)).

You don't cast anything yourself. Values are cast when you fill an argument and when you use the result:

```gdscript title=c_classes/c_classes.spite entry system=windows
var console = Console()
var kernel = DynamicLibrary()

func CClasses() {
    var opened = kernel.load_file("kernel32.dll")
    crash opened
    kernel.declarations["wide_length"] = DynamicLibrary.FunctionDeclaration(
        "lstrlenW",
        [DynamicLibrary.Argument("text", DynamicLibrary.CWideString)],
        DynamicLibrary.CInt,
    )
    var length = wide_length("héllo")
    console.print(length)
}

func wide_length(text: String): Integer {
    var call = DynamicLibrary.Call(kernel.declarations["wide_length"])
    call.arguments["text"] = text
    return call.call()
}
```
```output
5
```

### A struct by value or by address

A `type` that holds only numbers is a struct with the same fields in the same order. The names don't matter. The order and the widths do.

```gdscript title=pointer/pointer.spite entry
type Point {
    x: Integer
    y: Integer
}

type Rectangle {
    left: Integer
    top: Integer
    right: Integer
    bottom: Integer
}

var user32 = DynamicLibrary()

func Pointer() {
    var opened = user32.load_file("user32.dll")
    crash opened
    user32.declarations["point_in_rectangle"] = DynamicLibrary.FunctionDeclaration(
        "PtInRect",
        [DynamicLibrary.Argument("rectangle", Rectangle), DynamicLibrary.Argument("point", DynamicLibrary.CValue<Point>)],
        DynamicLibrary.CBool,
    )
}
```

In C this is `PtInRect(const RECT *rectangle, POINT point)`:

- **`Rectangle`** is passed as its address. What C writes into it is there after the call. A `Rectangle?` can be `null`, which C sees as `NULL`.
- **`DynamicLibrary.CValue<Point>`** is passed as a value, and can be returned as one.

If C wants to know how large a struct is, `Rectangle.size` is its size in bytes.

### A struct that holds pointers, text and structs

| In the `type` | In the struct |
|---|---|
| a number | the number |
| another `type`, as `stamps: Stamps` | that struct itself |
| another `type` that may be null, as `name: UnicodeText?` | a pointer to it |
| `String`, `DynamicLibrary.CWideString` | a pointer to the text |
| `Buffer`, a list of numbers | a pointer to the contents |

```gdscript piece
type UnicodeText {
    length: UnsignedShort
    room: UnsignedShort
    text: DynamicLibrary.CWideString
}

type ObjectAttributes {
    length: Integer
    root: Long
    name: UnicodeText?
    attributes: Integer
    security: Long
    quality: Long
}
```

The compiler puts each field where C would. What C writes comes back in the numbers and in the structs inside, but not in texts, buffers and lists. Such a
struct is always passed by address.

## Rooms

Many C functions write their result into memory that you give them. That memory is a room: a `DynamicLibrary.CBuffer(size)` for bytes, or a
`DynamicLibrary.CWideBuffer(size)` for a text of Windows. After the call, use it as a `Buffer?` or a `String`
([how](../standard_library/documentation/foreign_libraries.md#dynamiclibrarycbuffer-dynamiclibrarycwidebuffer)). For a `CBuffer`, set `count` first to how many bytes C wrote.

If the room was too small, C says so in its own way, and you call again with a larger one:

```gdscript title=a_room/a_room.spite entry system=windows
var console = Console()
var kernel = DynamicLibrary()

func ARoom() {
    var opened = kernel.load_file("kernel32.dll")
    crash opened
    kernel.declarations["current_directory"] = DynamicLibrary.FunctionDeclaration(
        "GetCurrentDirectoryW",
        [DynamicLibrary.Argument("size", DynamicLibrary.CInt), DynamicLibrary.Argument("room", DynamicLibrary.CWideBuffer)],
        DynamicLibrary.CInt,
    )
    var directory = working_directory()
    var is_read = directory.length > 0
    console.print(is_read)
}

func working_directory(): String {
    var size = 1
    var room = DynamicLibrary.CWideBuffer(size)
    var answered = current_directory(size, room)
    while answered >= size {
        size = answered
        room = DynamicLibrary.CWideBuffer(size)
        answered = current_directory(size, room)
    }
    return room
}

func current_directory(size: Integer, room: DynamicLibrary.CWideBuffer): Integer {
    var call = DynamicLibrary.Call(kernel.declarations["current_directory"])
    call.arguments["size"] = size
    call.arguments["room"] = room
    return call.call()
}
```
```output
true
```

## Memory C hands out

Other C functions give you memory of their own, such as a buffer of a graphics card. `DynamicLibrary.CMemory` stands for it, and becomes a `Buffer` that
reads and writes right there:

```gdscript piece
func fill(device: Long, memory: Long, vertices: List<Float>) {
    var size = vertices.count * 4
    var mapped = DynamicLibrary.CMemory(size)
    var result = map_memory(device, memory, 0, size, 0, mapped)
    crash result == 0
    var bytes: Buffer? = mapped
    crash bytes.class == Buffer
    var index = 0
    while index < vertices.count {
        var vertex = vertices[index]
        crash vertex.class == Float
        bytes.write_float_little_endian_at(index * 4, vertex)
        index = index + 1
    }
}
```

- **If C writes the address into an argument** (`void **data`), make a `CMemory` with the size and pass it, as here.
- **If C returns the address**, declare the result as a `CPointer`, convert it to a `CMemory`, and set its `size`.
- It is `null` if C gave none.
- Spite never frees this memory. Give it back with the library's own function.
- The size is your word for it. Writing past it stops the program, but Spite can't know if C has less.

## Calling back into Spite

Some C functions take a function, to compare two things or to tell you that something has happened.

### For the length of one call

If C only calls it while the call runs, pass it like any other argument:

```gdscript piece
var numbers = DynamicLibrary()
var scale = 3

func MappedByC() {
    var opened = numbers.load_file("numbers.dll")
    crash opened
    numbers.declarations["sum_mapped"] = DynamicLibrary.FunctionDeclaration(
        "sum_mapped",
        [
            DynamicLibrary.Argument("count", DynamicLibrary.CInt),
            DynamicLibrary.Argument("mapping", Function<Integer, Integer>),
        ],
        DynamicLibrary.CInt,
    )
    var call = DynamicLibrary.Call(numbers.declarations["sum_mapped"])
    call.arguments["count"] = 4
    call.arguments["mapping"] = scaled
    var total = call.call()
    console.print(total)
}

func scaled(value: Integer): Integer {
    return value * scale
}
```

If C keeps it and calls it later, or from another thread, the program stops with a message that says so. Then you need the second form.

### For as long as the program keeps it: `ForeignCallback`

`ForeignCallback(function, where_context)` makes a function that C can keep. Give C its `.address`:

```gdscript title=device/device.spite entry
var vulkan = DynamicLibrary()
var _messenger: ForeignCallback? = null

func Device() {
    var vulkan_opened = vulkan.load_file("vulkan-1.dll")
    crash vulkan_opened
    vulkan.declarations["listen"] = DynamicLibrary.FunctionDeclaration(
        "listen",
        [DynamicLibrary.Argument("reporter", Long), DynamicLibrary.Argument("context", Long)],
        Nothing,
    )
    vulkan.declarations["stop_listening"] = DynamicLibrary.FunctionDeclaration("stop_listening", [], Nothing)
    var reporting = ForeignCallback(report, 'context_last')
    _messenger = reporting
    listen(reporting.address, reporting.context)
}

func report(_severity: Integer, _data: Long): Boolean {
    return false
}

func drop() {
    stop_listening()
}

func listen(reporter: Long, context: Long) {
    var call = DynamicLibrary.Call(vulkan.declarations["listen"])
    call.arguments["reporter"] = reporter
    call.arguments["context"] = context
    call.call()
}

func stop_listening() {
    var call = DynamicLibrary.Call(vulkan.declarations["stop_listening"])
    call.call()
}
```

C knows nothing of your object. Most C functions let you pass a value along that they hand back, often called user data. The second argument says where it
comes:

| | C calls | Examples |
|---|---|---|
| `'context_first'` | `function(context, ...)` | the start of a thread |
| `'context_last'` | `function(..., context)` | `EnumWindows`, the messages of Vulkan |
| `'no_context'` | `function(...)` | the messages of a window, a table of functions |

For the first two, give C `.context` as that value. Your function doesn't see it.

**With `'no_context'`, the function has to belong to a singleton**, since nothing says which object is meant. The singleton can tell things apart by what C
passes, for example the handle of the window:

```gdscript
singleton

var user32 = DynamicLibrary()
var windows = Dictionary<Long, Window>()
var procedure: ForeignCallback? = null

func WindowProcedures() {
    var user32_opened = user32.load_file("user32.dll")
    crash user32_opened
    user32.declarations["default_window_procedure"] = DynamicLibrary.FunctionDeclaration(
        "DefWindowProcW",
        [
            DynamicLibrary.Argument("window", Long),
            DynamicLibrary.Argument("message", UnsignedInteger),
            DynamicLibrary.Argument("word", UnsignedLong),
            DynamicLibrary.Argument("long_word", Long),
        ],
        Long,
    )
}

func register(): Long {
    var handling = ForeignCallback(handle_message, 'no_context')
    procedure = handling
    return handling.address
}

func handle_message(window: Long, message: UnsignedInteger, word: UnsignedLong, long_word: Long): Long {
    var found = windows[window]
    if found {
        return found.handle_message(message, word, long_word)
    }
    var call = DynamicLibrary.Call(user32.declarations["default_window_procedure"])
    call.arguments["window"] = window
    call.arguments["message"] = message
    call.arguments["word"] = word
    call.arguments["long_word"] = long_word
    return call.call()
}
```

What to know about it:

- **Keep it as long as C may call.** Hold it in the object that it is for, and tell C to stop in that object's `drop()`, as above. A call after that stops
  the program with a message.
- **It doesn't keep its object alive** when the object itself holds it.
- **C may call from a thread of its own.** Then the function may use only its locals, attributes that hold values, and singletons. The compiler checks
  that, and makes the singletons safe for it.
- **It takes and returns numbers.** A text arrives as its address, a `Long`. A `Boolean` is C's 32-bit one. For a `bool` of one byte, use `Byte`.
- **The types have to match C's.** Nothing can check that for you.
- **An object that holds one can't be copied**, since C knows only the first. Make another object.

## The Windows and Linux namespaces

The functions of the system that the standard library uses are there for you as well, with Spite names and types:

```gdscript title=windows_namespace/windows_namespace.spite entry system=windows
var console = Console()
var kernel = Windows.Kernel32()

func WindowsNamespace() {
    var moved = kernel.move_file("no such file.txt", "nowhere.txt", 0)
    console.print(moved)
}
```
```output
false
```

- Windows: `Windows.Kernel32`, `Ucrt`, `Ws2`, `Bcrypt`, `Icu`, `Secur32`, `Crypt32` and `Ncrypt`.
- Linux: `Linux.Kernel`, `Linux.Ssl` and `Linux.Crypto`.

They hold what the library needs and not everything that the system has. A program that names `Windows.` can only be built for Windows, and one that names
`Linux.` only for Linux.

`Linux.Kernel` opens no file: its system calls are written into the program. So a print, a crash or a `Console` on Linux never
reaches a file, a wait or the system's linker, and a proof about a list holds across them as it does on Windows.

## Each operating system reopens what it changes

The standard library has a folder `common` for all systems and one for each system, which [reopens](packages.md#monkey-patching-mods) the classes that work
differently there. `Program` on Windows, for example, gets this function:

```gdscript
var kernel = Windows.Kernel32()

func working_directory(): String? {
    var size = 260
    var room = DynamicLibrary.CWideBuffer(size)
    var answered = kernel.current_directory(size, room)
    while answered >= size {
        size = answered
        room = DynamicLibrary.CWideBuffer(size)
        answered = kernel.current_directory(size, room)
    }
    fallback answered != 0
    return room
}
```

Only the folder for the system you build for is read. For a program of your own that runs on several systems, do the same: load a folder for each system
under an [`if` on the build](packages.md#load-is-a-bundle-boundary).

### A library that needs the C library

A Spite program on Linux uses no C library, but nearly every other library there does. You don't have to do anything about it. When you open such a
library, Spite has the system's own dynamic linker load it, together with the C library that it needs. Threads, callbacks and the reports of crashes work as
with any other.

A name without a `/` is looked for in the folder in which the program runs, and then where the system looks for its libraries.

## Libraries written in other languages

It doesn't matter in which language a library was written, if its functions can be called from C:

| Language | Mark a function with | Build |
|---|---|---|
| C | nothing | a `.dll`, `.so` or `.dylib` |
| C++ | `extern "C"` | a shared library |
| Rust | `#[no_mangle] pub extern "C" fn` | `crate-type = ["cdylib"]` |
| Zig | `export fn` | `zig build-lib -dynamic` |
| Go | `//export`, with `import "C"` | `go build -buildmode=c-shared` |

This function in Rust

```rust
#[no_mangle]
pub extern "C" fn sum_of(values: *const i32, count: i64) -> i64 {
    let values = unsafe { std::slice::from_raw_parts(values, count as usize) };
    values.iter().map(|value| *value as i64).sum()
}
```

is called like any other:

```gdscript title=measure/measure.spite entry
var measure = DynamicLibrary()

func Measure() {
    var measure_opened = measure.load_file("libmeasure.so")
    crash measure_opened
    measure.declarations["sum_of"] = DynamicLibrary.FunctionDeclaration(
        "sum_of",
        [DynamicLibrary.Argument("values", List<Integer>), DynamicLibrary.Argument("count", Long)],
        Long,
    )
}

func total(values: List<Integer>): Long {
    var values_count: Long = values.count
    var call = DynamicLibrary.Call(measure.declarations["sum_of"])
    call.arguments["values"] = values
    call.arguments["count"] = values_count
    return call.call()
}
```

An object of C++, Rust or Go doesn't cross. The library hands out a handle, a `Long` for you, and functions that take it.

## A binding speaks Spite

The class around a library is called a binding. Nobody who uses it should have to think about C:

- **Spite names**: `open_database` and not `db_open_v2`.
- **An enum for a status**, with a name for each number. A number that you don't know is a `crash`.
- **`null` for what isn't there**, and not `0`.
- **An object for a handle**, which gives it back in its `drop()`.
- **A `String` for text**, and not an address.

This is one for a library that compresses blocks:

```gdscript piece
enum Packing {
    'packed'
    'output_too_small'
    'input_corrupt'
}

var library = DynamicLibrary()
var handle: Long = 0

func Packer(level: Integer) {
    var library_opened = library.load_file("libpack.so")
    crash library_opened
    library.declarations["create"] = DynamicLibrary.FunctionDeclaration("pack_create", [DynamicLibrary.Argument("level", Integer)], Long)
    library.declarations["pack_block"] = DynamicLibrary.FunctionDeclaration(
        "pack_block",
        [
            DynamicLibrary.Argument("packer", Long),
            DynamicLibrary.Argument("input", Buffer),
            DynamicLibrary.Argument("input_count", Integer),
            DynamicLibrary.Argument("output", Buffer),
            DynamicLibrary.Argument("output_count", Integer),
        ],
        Integer,
    )
    library.declarations["destroy"] = DynamicLibrary.FunctionDeclaration("pack_destroy", [DynamicLibrary.Argument("packer", Long)], Nothing)
    handle = _create(level)
    crash handle != 0
}

func pack(input: Buffer, output: Buffer): Packing {
    var input_count = input.count
    var output_count = output.count
    var code = _pack_block(handle, input, input_count, output, output_count)
    return packing_of(code)
}

func packing_of(code: Integer): Packing {
    if code == 0 {
        return 'packed'
    }
    if code == 1 {
        return 'output_too_small'
    }
    if code == 2 {
        return 'input_corrupt'
    }
    crash
}

func drop() {
    _destroy(handle)
}

func _create(level: Integer): Long {
    var call = DynamicLibrary.Call(library.declarations["create"])
    call.arguments["level"] = level
    return call.call()
}

func _pack_block(packer: Long, input: Buffer, input_count: Integer, output: Buffer, output_count: Integer): Integer {
    var call = DynamicLibrary.Call(library.declarations["pack_block"])
    call.arguments["packer"] = packer
    call.arguments["input"] = input
    call.arguments["input_count"] = input_count
    call.arguments["output"] = output
    call.arguments["output_count"] = output_count
    return call.call()
}

func _destroy(packer: Long) {
    var call = DynamicLibrary.Call(library.declarations["destroy"])
    call.arguments["packer"] = packer
    call.call()
}
```

A binding makes sense for a large library that already does the job well. What is small, or what your program is about, is better written in Spite.

## What other languages cannot hand over

- **Exceptions.** The library catches them and returns a status. One that gets out [stops the program](failure.md#a-c-exception-through-a-spite-frame).
- **Generics and templates.** Export one function for each type.
- **Unions, macros and functions with any number of arguments**, such as `printf`. Put a small function around them on the library's side.
- **Memory.** What the library made, the library frees.
- **Languages that need a runtime of their own.** Go brings its own along. C# and Java would have to be started first, which no binding does.
- **Static libraries.** A `.a` or `.lib` can't be opened while a program runs.

## When a foreign call faults

C can read through a bad pointer or write past an array. The program then stops with a report that names the library, the function in it and your line that
called it ([failure.md](failure.md#what-a-native-fault-reports)). A library that [catches its own faults](failure.md#a-fault-a-foreign-library-catches-itself) keeps doing so.

---

Next: [Compiler command line](compiler.md), the `spite` command, its flags and what it builds.
