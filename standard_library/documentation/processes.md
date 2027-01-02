# `Process`

Runs another program and gives you what it printed.

```gdscript title=run_echo/run_echo.spite entry
uses console = Console()

func RunEcho() {
    var process = Process("echo", ["build", "finished"])
    var code = process.run()
    var output = process.read_output_as_string()
    crash output != null
    console.print("code", code, "output", output.trimmed)
}
```
```output
code 0 output build finished
```

The first text is the program. The list holds what you give to it. Each text in the list arrives as one argument, exactly as you wrote
it, also with spaces or quotes in it, and never starts a second command. So texts from strangers are safe there. What the program
does with them is another matter: a text that starts with `-` may be an option for it.

**The program itself always has to be yours.** It can be a whole command, `Process("git --version", [])`, and then the shell reads it.
So never put a text from outside into it, such as a name someone typed: in the command that text could start anything. It goes into the list.

A program is found the way your terminal finds it. What your terminal knows by itself, such as `echo`, works too. A path with a `/` in
it, such as `tools/build.exe`, is a file.

The shell itself is always the system's own: `/bin/sh` on Linux, and on Windows the `cmd.exe` in the folder Windows names as its system
folder. Another `cmd.exe`, in the folder your program was started in or the one the child runs in, is never taken for it.

## Run it

| Write | It does |
|---|---|
| `process.run()` | runs it, waits until it is done and answers its exit code. 0 usually means that all went well. `null` if it couldn't be started or took too long |
| `process.run_attached()` | the same, but it uses your terminal: people see what it prints and can type into it. There is nothing to read afterwards. `null` only if it couldn't be started |
| `process.start()` | starts it and goes on at once. It keeps running when your program ends, and you can [stop it or ask it to close](#a-process-you-started). `false` if it couldn't be started |

It also couldn't be started if:

- `working_directory` doesn't exist,
- the program is an empty text,
- a text has a zero byte in it,
- a variable has no name, or one with a `=` in it. On Linux its name may only have letters, digits and `_`, and no digit first,
- on Windows, a text for a `.bat` or `.cmd` file has a `"` or a `%` in it, or one for these or for something like `echo` has a line end,
- on Windows, `working_directory` is longer than 258 letters (the path of the program itself may be longer if it is on a drive),
- on Windows, beside a `.bat`, a `.cmd` or something like `echo`, a variable's name starts with a space or a `^`, or the path of the `.bat` has two `%` in it.

A program that doesn't exist isn't a `null`: the shell answers with a code of its own, 1 on Windows and 127 on Linux. On Linux a
program that was ended by a signal answers 128 and the number of the signal.

Whatever way you start it, the program gets none of the files and connections your program has open. A port you listen on is free
once your program ends, also while the other one still runs.

`run` and `run_attached` hold up the whole thread. In a game or a server nothing else happens until the program is done.

```gdscript title=shared_terminal/shared_terminal.spite entry
uses console = Console()

func SharedTerminal() {
    var attached = Process("echo", ["ready"])
    var code = attached.run_attached()
    console.print("it ended with", code)
    var lost = Process("echo", ["never seen"])
    lost.working_directory = ".spite/no_such_folder"
    var is_started = lost.start()
    var missing = lost.run()
    console.print(is_started, missing)
}
```
```output
ready
it ended with 0
false null
```

## A process you started

After `start()` you can still reach the program:

| Write | It does |
|---|---|
| `process.is_running` | whether it still runs |
| `process.wait_for_its_end(Duration(5, 'seconds'))` | waits until it ends, at most that long, and answers its exit code. `null` if it still runs, or nothing was started |
| `process.ask_to_close()` | asks it to end by itself, as Ctrl+C does. A Spite program sees it as [`program.is_asked_to_close`](../../documentation/programs.md#asked-to-close). `false` if it doesn't run |
| `process.stop()` | ends it at once, with everything it started. It answers whether it is gone. `false` if nothing was started |

`ask_to_close()` is `SIGTERM` on Linux and Ctrl+Break on Windows. On Windows it needs a console: a program you start shares yours, so it
also ends when somebody closes that console, and in a program without a console `ask_to_close()` is `false`.

A program ended by `stop()` answers 137 on Linux and 1 on Windows. `stop()` never reaches another program: the number of the one
you started stays its own until you stop it or start the next one. It takes along what the program started itself, also with
`start()`, and what that one started in turn.

Each `Process` answers for the last program it started. Starting again lets go of the one before, which goes on running.

```gdscript title=waited_for/waited_for.spite entry
uses console = Console()

func WaitedFor() {
    var process = Process("echo", ["done"])
    crash process.start()
    var a_minute = Duration(1, 'minutes')
    var code = process.wait_for_its_end(a_minute)
    var is_gone = process.stop()
    console.print(code, process.is_running, is_gone)
}
```
```output
0 false true
```

## Talk to it while it runs

Set `process.keeps_in_touch = true` before `start()`, and the program reads what you write and prints to you:

| Write | It does |
|---|---|
| `process.write_string("yes\n")` | gives it text to read. `false` if it doesn't read any more, or you didn't keep in touch |
| `process.close_its_input()` | tells it that nothing more comes: it reads the end of its input |
| `process.read_line()` | the next line it printed, without its end. It waits until the line is whole. `null` once it printed nothing more and its output is closed, and for a line that isn't text |

Such a program ends when your program ends, since nobody reads it any more. With `with_errors` its errors come into the lines too; otherwise they
go where your own program's errors go. `read_line` and `write_string` hold up the thread until they are done, as `run` does.

```gdscript title=in_touch/in_touch.spite entry
uses console = Console()

func InTouch() {
    var process = Process("echo", ["ready"])
    process.keeps_in_touch = true
    crash process.start()
    var first = process.read_line()
    var second = process.read_line()
    console.print(first, second)
}
```
```output
ready null
```

## Say how

Set these before you run it.

| Write | It does |
|---|---|
| `process.working_directory = "tools"` | the folder it runs in, and where it looks for a program such as `tools/build.exe`. `null`, as it starts out, is yours |
| `process.environment_variables["LOG"] = "1"` | gives it a variable, on top of those your program has. On Windows, `path` and `PATH` are the same one |
| `process.time_limit = Duration(30, 'seconds')` | how long `run` waits. After that, the program and all it started are ended. `null`, as it starts out, waits forever |
| `process.with_errors = true` | puts what it prints as errors into the output |
| `process.keeps_errors_apart = true` | keeps the errors for you to read on their own |

`run_attached` and `start` don't look at `time_limit`. If you set neither of the last two, errors go to where your own program's
errors go. `process.command` and `process.arguments` are what you made it with, and you may change them.

```gdscript title=told_process/told_process.spite entry
uses console = Console()

func ToldProcess() {
    var process = Process("echo", ["one"])
    process.arguments.append("two")
    process.working_directory = "."
    process.environment_variables["LOG"] = "1"
    process.time_limit = Duration(30, 'seconds')
    process.keeps_errors_apart = true
    var code = process.run()
    var output = process.read_output_as_string()
    var errors = process.read_errors_as_string()
    crash output != null
    console.print(process.command, code, output.trimmed, process.was_stopped)
    crash errors != null
    console.print("errors:", errors.length)
}
```
```output
echo 0 one two false
errors: 0
```

```gdscript title=told_as_errors/told_as_errors.spite entry
uses console = Console()

func ToldAsErrors() {
    var process = Process("echo one two 1>&2", [])
    process.keeps_errors_apart = true
    crash process.run() == 0
    var errors = process.read_errors_as_buffer()
    crash errors != null
    var text = errors.read_as_string()
    crash text != null
    var output = process.read_output_as_string()
    crash output != null
    console.print("errors:", text.trimmed, "output:", output.length)
}
```
```output
errors: one two output: 0
```

## Read what it printed

| Write | You get |
|---|---|
| `process.read_output_as_string()` | what it printed, or `null` if it didn't run or that isn't text (see [the console's text](#the-consoles-text)) |
| `process.read_output_as_buffer()` | the same as bytes. `null` only if it didn't run |
| `process.read_errors_as_string()`, `process.read_errors_as_buffer()` | what it printed as errors. `null` if you didn't set `keeps_errors_apart` |
| `process.was_stopped` | whether the last `run` took longer than `time_limit`. What it had printed until then can still be read |

The text ends as the program ended it, usually with a new line: `output.trimmed` takes that away. On Windows a line ends with two
characters, `\r\n`. All of the output is kept in memory, with no limit.

### The console's text

What a program prints is read as UTF-8. On Windows many programs, `cmd`, `net` and `ipconfig` among them, print in the
console's code page instead (850 on a Portuguese Windows, 437 on an English one), so a text that isn't UTF-8 is read in that
code page. The whole of what it printed is read one way, so a letter that came in two pieces is still one letter. Bytes that
are neither, or that hold a zero, give `null`; `read_output_as_buffer()` still has them. On Linux the text is UTF-8 or `null`.

```gdscript title=not_run_yet/not_run_yet.spite entry
uses console = Console()

func NotRunYet() {
    var process = Process("echo", ["hello"])
    var before = process.read_output_as_string()
    console.print(before)
    crash process.run() == 0
    var bytes = process.read_output_as_buffer()
    crash bytes
    var errors = process.read_errors_as_string()
    console.print(bytes[0], errors)
}
```
```output
null
104 null
```
