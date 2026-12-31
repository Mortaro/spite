# `DynamicLibrary`

Calls functions of a library that was written in another language: a `.dll` on Windows, a `.so` on Linux.

```gdscript title=text_length_in_c/text_length_in_c.spite entry system=windows
uses console = Console()

var c_runtime = DynamicLibrary()

func TextLengthInC() {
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

This page lists the classes. How to declare a function, what may cross to C, how to write a class around a library and what to watch out for is in
[foreign_libraries.md](../../documentation/foreign_libraries.md) of the language.

| Write | It does |
|---|---|
| `library.load_file("ucrtbase.dll")` | opens the file and answers whether that worked. One that was open is closed first |
| `library.declarations["length_of"] = …` | says what a function takes and returns. The name in `[ ]` is the one you use |

| Write | You get |
|---|---|
| `library.declarations` | what you have declared, by name |
| `library.file_name` | what you gave to `load_file` |
| `library.exports()` | the functions in the file, a list of `DynamicLibrary.Export`. Empty if no file is open |

On Linux, a name without a `/` is looked for in the folder the program runs in and then where the system keeps its libraries. The library is
closed when the last one who holds the object lets go.

If you call a function that the library doesn't have, or one of a library that didn't open, **the program stops** and names both.

# `DynamicLibrary.FunctionDeclaration`, `DynamicLibrary.Argument`

| Write | You get |
|---|---|
| `DynamicLibrary.FunctionDeclaration("strlen", arguments, DynamicLibrary.CSize)` | what a function is called, what it takes and what it returns. `Nothing` for nothing |
| `DynamicLibrary.Argument("text", DynamicLibrary.CString)` | an argument, with a name of your choice and its type |

An `Export` in place of the function's name calls what is at that address.

| Read | It is |
|---|---|
| `declared.name`, `declared.arguments`, `declared.returns` | what you gave it |
| `declared.address` | the address, if it was declared with one, and otherwise 0 |
| `argument.name`, `argument.kind` | the name and the type of an argument |

# `DynamicLibrary.Call`

| Write | It does |
|---|---|
| `DynamicLibrary.Call(library.declarations["length_of"])` | prepares a call |
| `call.arguments["text"] = text` | gives it an argument. All of them have to be there |
| `call.call()` | calls the function and answers what it returned |
| `call.declaration` | what is called |

# `DynamicLibrary.Export`

A function that a library has. `library.exports().find_by_name("strlen")` finds one.

| Read | It is |
|---|---|
| `found.name` | its name |
| `found.address` | where it is. 0 if you made it yourself from a name |

# `DynamicLibrary.CInt`, `DynamicLibrary.CLong`, `DynamicLibrary.CSize`, `DynamicLibrary.CBool`, `DynamicLibrary.CPointer`, `DynamicLibrary.CString`, `DynamicLibrary.CWideString`, `DynamicLibrary.CValue`

These name C's types in a declaration. You give and get ordinary values, and they are converted on the way.

| Class | In C | You use |
|---|---|---|
| `DynamicLibrary.CInt` | `int` | `Integer` |
| `DynamicLibrary.CLong` | `long`, with 32 bits on Windows and 64 on Linux | `Long`, on every system. On Windows one that doesn't fit 4 bytes **stops the program** |
| `DynamicLibrary.CSize` | `size_t` | `Long`. One below 0 **stops the program** |
| `DynamicLibrary.CBool` | `BOOL`, 4 bytes | `Boolean` |
| `DynamicLibrary.CPointer` | any pointer or handle | `Long` |
| `DynamicLibrary.CString` | `const char*` | `String` |
| `DynamicLibrary.CWideString` | `const wchar_t*`, with 2 bytes a character on Windows and 4 on Linux | `String` |
| `DynamicLibrary.CValue<Point>` | a struct, passed as a value | your `type` `Point` |

# `DynamicLibrary.CBuffer`, `DynamicLibrary.CWideBuffer`

Room for C to write into. `CWideBuffer` is for a text in wide characters ([what they are](../../documentation/foreign_libraries.md#wide-text)).

| Write | You get |
|---|---|
| `DynamicLibrary.CBuffer(256)` | room for that many bytes. Below 0, it **stops the program** |
| `DynamicLibrary.CWideBuffer(256)` | room for that many characters |
| `room.size` | how large it is |
| `room.count = written` | only on `CBuffer`: says how many bytes C has written |
| `var bytes: Buffer? = room`, `var text: String? = room` | what C wrote. From a `CBuffer`, `null` if `room.count` can't be right. From a `CWideBuffer`, `null` if it isn't a text |

```gdscript title=room_for_a_text/room_for_a_text.spite entry
uses console = Console()
uses build = Build()

var c_runtime = DynamicLibrary()

func RoomForAText() {
    var file_name = "libc.so.6"
    if build.target_operating_system == "windows" {
        file_name = "ucrtbase.dll"
    }
    crash c_runtime.load_file(file_name)
    c_runtime.declarations["copy"] = DynamicLibrary.FunctionDeclaration(
        "strcpy",
        [
            DynamicLibrary.Argument("target", DynamicLibrary.CBuffer)
            DynamicLibrary.Argument("text", DynamicLibrary.CString)
        ],
        Nothing,
    )
    var room = DynamicLibrary.CBuffer(16)
    var call = DynamicLibrary.Call(c_runtime.declarations["copy"])
    call.arguments["target"] = room
    call.arguments["text"] = "spite"
    call.call()
    room.count = 5
    var text: String? = room
    console.print(room.size, text)
}
```
```output
16 spite
```

# `DynamicLibrary.CMemory`

Memory that belongs to C, such as that of a graphics card.

| Write | You get |
|---|---|
| `DynamicLibrary.CMemory(size)` | a place for C to write the address into |
| `var memory: DynamicLibrary.CMemory = pointer` | the memory at an address you have as a `CPointer`. Set `memory.size` next |
| `memory.size` | how large it is. C doesn't say, so you have to be right |
| `var bytes: Buffer? = memory` | a [`Buffer`](bytes.md) that reads and writes right there, or `null` if C gave none |

# `ForeignCallback`

A function of yours that C may keep and call later.

| Write | You get |
|---|---|
| `ForeignCallback(report, 'context_last')` | one that C can call. The second part says where C passes the value that you gave it along with the function |
| `callback.address` | what you give to C |
| `callback.context` | the value to give along with it |

That place is a `ForeignCallback.ContextPlace`:

| Value | C calls |
|---|---|
| `'context_first'` | your function with that value first |
| `'context_last'` | your function with that value last |
| `'no_context'` | your function without one. Then it has to belong to a singleton |

**Keep the object as long as C may call.** A call after that stops the program. More about it in
[foreign_libraries.md](../../documentation/foreign_libraries.md#calling-back-into-spite).

```gdscript title=sorted_by_c/reading.spite
singleton

func smaller_first(left: Long, right: Long): Integer {
    return number_at(left) - number_at(right)
}

func number_at(address: Long): Integer {
    var pointer: DynamicLibrary.CPointer = address
    var memory: DynamicLibrary.CMemory = pointer
    memory.size = 4
    var bytes: Buffer? = memory
    crash bytes != null
    var number = bytes.read_integer_little_endian_at(0)
    crash number != null
    return number
}
```
```gdscript title=sorted_by_c/sorted_by_c.spite entry
uses console = Console()
uses build = Build()
uses reading = Reading()

var c_runtime = DynamicLibrary()

func SortedByC() {
    var file_name = "libc.so.6"
    if build.target_operating_system == "windows" {
        file_name = "ucrtbase.dll"
    }
    crash c_runtime.load_file(file_name)
    c_runtime.declarations["sort"] = DynamicLibrary.FunctionDeclaration(
        "qsort",
        [
            DynamicLibrary.Argument("numbers", Buffer)
            DynamicLibrary.Argument("count", DynamicLibrary.CSize)
            DynamicLibrary.Argument("size", DynamicLibrary.CSize)
            DynamicLibrary.Argument("compare", Long)
        ],
        Nothing,
    )
    var sorting = c_runtime.exports().find_by_name("qsort")
    crash sorting
    console.print(c_runtime.file_name == file_name, sorting.name, sorting.address != 0)
    var numbers = Buffer()
    numbers.append_integer_little_endian(30)
    numbers.append_integer_little_endian(10)
    numbers.append_integer_little_endian(20)
    sort(numbers, 3)
    var first = numbers.read_integer_little_endian_at(0)
    var last = numbers.read_integer_little_endian_at(8)
    console.print(first, last)
}

func sort(numbers: Buffer, count: Long) {
    var size: Long = 4
    var comparing = ForeignCallback(reading.smaller_first, 'no_context')
    var call = DynamicLibrary.Call(c_runtime.declarations["sort"])
    call.arguments["numbers"] = numbers
    call.arguments["count"] = count
    call.arguments["size"] = size
    call.arguments["compare"] = comparing.address
    call.call()
}
```
```output
true qsort true
10 30
```
