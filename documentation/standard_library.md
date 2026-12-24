# The standard library

Every program has the standard library without a `load`: you write `List`, `File` or `Console` and it is there. Its classes are written in Spite like yours, so you can
read them, and `--final-classes` prints them as your program uses them.

**The library has [pages of its own](../standard_library/documentation/README.md)**, with everything that each class can do. This is their index.

## Text and numbers

| Class | For | Page |
|---|---|---|
| `String`, `Rune` | text and single letters | [text.md](../standard_library/documentation/text.md) |
| `Integer`, `Long`, `Float`, `Double`, `Boolean` and the other numbers | calculating, rounding, looking at the bits | [numbers.md](../standard_library/documentation/numbers.md) |

## Many things

| Class | For | Page |
|---|---|---|
| `List`, `ListChange` | things in an order | [list.md](../standard_library/documentation/list.md) |
| `Dictionary`, `DictionaryChange` | things found by a key | [dictionary.md](../standard_library/documentation/dictionary.md) |
| `Range` | the numbers from one to another | [range.md](../standard_library/documentation/range.md) |
| `Observer` | telling others that something changed | [observer.md](../standard_library/documentation/observer.md) |
| `TreeNode` | objects that form a tree | [tree.md](../standard_library/documentation/tree.md) |

## Time and chance

| Class | For | Page |
|---|---|---|
| `Clock`, `Instant`, `Duration`, `Date`, `Time`, `DateTime`, `Period`, `TimeZone`, `TimeZones` | moments, dates, how long something takes | [../standard_library/documentation/time.md](../standard_library/documentation/time.md) |
| `Random`, `Random.Bag` | dice, shuffling, anything by chance | [random.md](../standard_library/documentation/random.md) |

## Formats and bytes

| Class | For | Page |
|---|---|---|
| `Json` | reading and writing JSON | [json.md](../standard_library/documentation/json.md) |
| `Buffer`, `Base64` | bytes and the numbers in them | [bytes.md](../standard_library/documentation/bytes.md) |
| `Gzip`, `Zlib`, `Deflate` | making bytes smaller | [compression.md](../standard_library/documentation/compression.md) |
| `Cryptography` | passwords, signatures, secret random bytes | [cryptography.md](../standard_library/documentation/cryptography.md) |

## The program and its surroundings

| Class | For | Page |
|---|---|---|
| `Console` | printing and reading what is typed | [console.md](../standard_library/documentation/console.md) |
| `Program`, `Environment`, `Build`, `Reload` | settings, waiting, ending | [program.md](../standard_library/documentation/program.md) |
| `File`, `Directory`, `Path`, `LockedFile`, `FileSystemWatcher`, `Volume`, `GitPath` | files and folders | [files.md](../standard_library/documentation/files.md) |
| `Process` | running another program | [processes.md](../standard_library/documentation/processes.md) |
| `IpAddress`, `Tcp`, `Udp`, `Tls` | talking to another computer | [network.md](../standard_library/documentation/network.md) |
| `Http`, `WebSocket` | web servers and those who ask them | [web.md](../standard_library/documentation/web.md) |
| `Window` | a window with its keyboard and mouse | [window.md](../standard_library/documentation/window.md) |

## Games and drawings

| Class | For | Page |
|---|---|---|
| `Vector2`, `Vector3`, `Vector4`, `Radians`, `Degrees` | points, directions, angles | [vectors.md](../standard_library/documentation/vectors.md) |
| `Matrix3`, `Matrix4`, `Quaternion` | moving, turning, scaling | [matrices.md](../standard_library/documentation/matrices.md) |
| `Ray`, `RayHit`, `AxisAlignedBox`, `Plane`, `Frustum` | what hits what, what the camera sees | [shapes.md](../standard_library/documentation/shapes.md) |
| `Color` | colours | [color.md](../standard_library/documentation/color.md) |
| `Easing`, `CubicBezier`, `Noise` | smooth movement, natural patterns | [curves_and_noise.md](../standard_library/documentation/curves_and_noise.md) |

## Tools and libraries

| Class | For | Page |
|---|---|---|
| `Test`, `Benchmark` | testing and timing your code | [testing.md](../standard_library/documentation/testing.md) |
| `Class`, `Attribute`, `Function` and the rest of reflection | looking at classes from code | [reflection.md](../standard_library/documentation/reflection.md) |
| `DynamicLibrary`, `ForeignCallback` | calling a library written in C | [foreign_libraries.md](../standard_library/documentation/foreign_libraries.md) |

## Only what you use is in your program

A release build keeps what your program can reach. If it never makes a `Process` or a `Window`, nothing of them is in the executable
([optimizations.md](optimizations.md#tree-shaking)). A development build keeps everything.

## What belongs in the standard library

What no company owns: a protocol, a file format, an algorithm, a piece of maths. So HTTP, TLS, SHA-256 and gzip are in it. A client for one particular product, such as a
database or the service of a company, is a [package](packages.md#loading-a-repository-pinned-to-a-commit), kept by those who look after it.

If a class of the library misses something that you need, [add it in your program](packages.md#monkey-patching-mods) and don't write a second `Color` or `Vector3`.

The library has a folder `common` for every system and one for each system, with what is different there
([foreign_libraries.md](foreign_libraries.md#each-operating-system-reopens-what-it-changes)).
So the command never holds text from outside the program, such as a name someone typed or a line of a downloaded file:
in the command that text could start anything. It goes in `arguments`, where it is only ever text.

A function value shows the name of its function, so a list holding `tell` shows `[tell]`.

---

Next: [Lists, dictionaries and member templates](collections.md), how you write them out, and the loops you don't have to write.
