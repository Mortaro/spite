# What shared code asks of a system

The standard library is written once, in `standard_library/common`. Where it needs something that every system does in its own way, it asks for a function: the class in
`common` declares it without a body, and the file of the same class in `windows/` and in `linux/` has the body. This page lists each of them and says what it answers.
What the compiler asks of a system is [another list](architecture.md#what-each-system-primitive-answers).

A function that is asked for this way does only what stands here:

- **The same on every system.** What it can't do somewhere stands here too.
- **It never reaches a check point.** A development build reloads code and runs typed lines at its check points, and `Program.sleep` is one
  ([why it matters](hot_reload.md#one-reload-waits-at-a-time)). If one system's function called it and the other's didn't, a second reload would begin inside the first
  on that system alone. This happened on Linux (mortaro/spite#1505).
- **It never does what another public question is for.** It may ask one that only reads, such as the folder the program runs in, the clock or a variable. It doesn't open a
  window, start a program or look up a name on the way to something else.
- **It never calls the program.** No function of the program is handed to it.
- **An interrupted call is no answer.** On Linux a signal can end a call that waits before it has done anything. The function makes the call again, so nobody who asks ever sees it.
  `Program.sleep` and `_pause` go on with the time that is left. Only three may come back early with "nothing yet": `_wait_for_event`, `_first_readable` and
  `wait_for_events`. Windows has no such calls.

The test `every_system_does_only_what_shared_code_asks` reads the library's sources, for all systems at once. It names a function that only one system has, one that both have
but `common` doesn't declare, other parameters, a way to a check point or to another public question that does more than read, a function of the program that is handed over, a
call that waits without a look at an interruption, and an entry that is missing here or left over. It follows calls by the types written in the
source. Where no type is written, it takes every function of that name, so it may name one too many, but misses none that is written as a call. A variable or an attribute that is
given a new value may let go of an object, so it follows that object's `drop` too. It doesn't see a `drop` of an object that lies in a list or in another object.

To add a function: declare it in `common` without a body, write it for each system, and add its line here.

Three functions of `DynamicLibrary` (`_open_library`, `_open_a_system_library` and `_close_library`) have a body for Linux only: on Windows the compiler writes them.
`DynamicLibrary.CLong` is made from a `Long` on every system, and Windows, where C's `long` is 4 bytes, halts on one that doesn't fit. `TimeZone.drop` stands on Windows alone: it closes the
calendar of the system, and Linux opens none.

## One program is lowered alike for every system

What a system does in its own way stands in that system's files. So a program built for Windows and for Linux is the same in the [low representation](low_representation.md),
function by function, but for the functions in those files, the constructor of a class that has such a file, and what the compiler writes by itself (`_start`, and the
functions that free an object by its class). Numbers may differ: a class has another number on each system, since each system has classes of its own.

The test `shared_code_is_lowered_alike` builds one program for both systems on one computer and compares every function that both have, about 900 of them. It uses a development
build, in which no function is copied into another. A function of the program or of `standard_library/common` that differs is named. Today only
`DynamicLibrary.drop` is, since on Windows the compiler writes `_close_library`. Two more programs do the same for files and folders
(`files_and_folders_are_lowered_alike`) and for started programs, sockets and waiting (`processes_and_sockets_are_lowered_alike`).

A class with a file for each system has attributes of its own there, and the function the compiler merges to make such an object names every attribute it leaves out
(`IpAddress.made_without$_name$...$defaults`). So a call to it is compared without that list of names.

If the test names another one, a rule of one system has got into shared code: the size of a struct that goes to C by value was one (mortaro/spite#1655). Such a rule
belongs in a system's file, or into the target the compiler reads.

## Each function has a test

Every function of the list below has a test that runs on both systems and expects the same answer, above all at its edges: nothing there, an error, the end of a
file. The test `every_system_answers_alike_at_the_edges` asks most of them; the pull request that wrote it (mortaro/spite#1507) names the test of each other one.

## The list

### Buffer

- `_wide_character_bytes()`: how many bytes one wide character of C (`wchar_t`) takes. 2 on Windows and 4 on Linux.
- `_read_wide_string_at(at, characters)`: the text of that many wide characters, UTF-16 on Windows and UTF-32 on Linux; `null` when they aren't valid or end outside the buffer.

### Clock

- `Clock()`: starts the count. A Windows without a counter crashes.
- `elapsed()`: the time since the system started, never less than before.
- `now()`: the wall clock's time.

### Console

- `is_a_terminal(stream)`: whether a person reads that stream.
- `_read_more()`: adds what the program is given on its input to `_waiting`; `false` at the end of the input or for an error.
- `_turn_on_escape_codes(stream)`: whether the terminal shows colours. Windows switches them on first.
- `_write(stream, text, length)`: writes the first `length` bytes. A stream that takes no more is not an error.

### Cryptography.SecureRandom

- `_fill(room, count)`: fills `count` bytes with random ones; `false` when the system gives none, and nothing may use the room then.

### Directory

- `remove()`: removes an empty folder; `false` when it can't. A link goes, and what it points to stays.
- `name_on_disk()`: the name as the disk writes it. Linux tells capital letters apart, so it is the name that was asked with.
- `_ends_with_a_separator()`: whether the path ends with a separator that may be cut off. `C:/` on Windows and `/` on Linux may not.
- `_hold()`: holds the folder open, so nobody can put another one in its place; `null` when it can't be opened or is a link.
- `_path_while_held(held)`: the path that leads to the held folder, even when it is renamed.
- `_let_go(held)`: ends `_hold`.
- `_exists_on_the_disk()`: whether there is a folder at the path. A file isn't one.
- `_created_on_the_disk()`: makes the folder; `false` when it can't or there is one.
- `_entry_names_on_the_disk(want_folders)`: the names of the folders or of the files inside, without `.` and `..`; `null` when the folder can't be read.
- `_is_a_link()`: whether the path itself is a link.
- `_rename_to(new_path)`: moves the folder; `false` when it can't. It never copies.

### DynamicLibrary

- `_is_a_system_library(path)`: whether the name must come from the system's folder. Always `false` on Linux, where a name is never looked for beside the program.

### Fault

- `code_told(code, address)`: the code a report names. Linux reads the C library's message of an abort, and answers a damaged heap when it's about one.
- `frame_of_the_call(address, frame)`: the frame whose callers a fault in C code names. Linux takes the one noted before the call, Windows gets it with the fault.
- `append_outside_the_program(address)`: adds the library that holds an address outside the program to the report.

### File

- `get_is_executable()`: whether the owner may run it. Always `false` on Windows, which asks the name instead.
- `set_is_executable(value)`: says that the file may be run. Nothing on Windows.
- `_read_into(handle, room, size)`: how many bytes were read into the room, 0 at the end; `null` for an error. It reads again when a signal comes between.
- `_is_ready_to_replace(handle, old_count, new_count)`: whether the file can take the new bytes. When it can't, the old ones are still there.
- `_is_ready_to_append(handle, count)`: false when the system already knows that `count` more bytes don't fit.
- `_is_cut_to(handle, new_count)`: whether the file now ends after the new bytes.
- `_cut_back_to(handle, count)`: takes back what a write left behind before it failed. A file that can't be cut stays as it is.
- `_exists_on_the_disk()`: whether there is something at the path that is no folder.
- `_removed_on_the_disk()`: removes the file; `false` when it can't.
- `_handle_to_lock()`: opens the file, or makes it, to lock it; `null` when it can't.
- `_locks_at_once(handle)`: whether the file could be locked without waiting; `false` when somebody else holds it. It closes the handle, so the lock is gone again.
- `_rename_to(new_path)`: moves the file, in one step on one disk; `false` when it can't. To another disk Windows copies it, and Linux answers `false`.
- `_open_handle(mode)`: the open file for `rb`, `wb` or `ab`, never 0; 0 when it can't be opened. `wb` keeps the old bytes, `ab` writes at the end.
- `_close_handle(handle)`: closes it, and always answers 0.
- `_seek(handle, offset, origin)`: moves the place from the start (0), from here (1) or from the end (2); 0, or something else for an error.
- `_tell(handle)`: the place in the file; less than 0 for an error.
- `_write_from(room, bytes, handle)`: how many bytes were written. Fewer than asked is an error.
- `_write_text(text, handle)`: the same for a text.
- `_modified_nanoseconds_since_1970()`: when the file last changed; `null` when it can't be read.

### FileSystemWatcher

- `drop()`: ends every watch.
- `_separates_folders_at(path, at)`: whether a separator of folders stands there: `/`, and on Windows `\\` too.
- `_watch_named(folder, path, name)`: watches one file of a folder; `false` when it can't.
- `_watch_folder(path)`: watches a folder and everything below; `false` when it can't.
- `_collect()`: puts what the system has told so far into the list of changes. It never waits.
- `_wait_for_event(waiting_at_most)`: waits until something changes, at most that long. It runs nothing of the program meanwhile.

### HotReload

- `_write_a_slot(slot, value)`: writes 8 bytes at an address of the program.
- `_placed_runnable(bytes, address, size)`: puts new code at its place and makes it runnable; an empty text, or what went wrong.
- `_address_of_an_import(library, name)`: where a system function is; 0 when there is none. Always 0 on Linux, whose programs carry what they call.
- `_missing_import_told(library, name)`: the sentence for such a missing function.
- `_settle_the_new_code(address, size)`: makes the processor read the new code. Nothing to do on Linux.
- `_room_start()`: the first address to try for new code, near the program.
- `_reserved_at(wanted, size)`: the address it reserved; anything else than `wanted` means that the place is taken.
- `_pause(milliseconds)`: rests, and does nothing else. It is no check point ([why](hot_reload.md#one-reload-waits-at-a-time)).

### IpAddress

- `_ipv4_family()`: the system's number for IPv4.
- `_ipv6_family()`: the system's number for IPv6.

### LockedFile

- `LockedFile(handle)`: locks the file, waiting as long as somebody else holds it; `_held` says whether it worked.
- `_unlock_natively()`: unlocks the file and closes it.

### Path

- `_share_opening(forward)`: the server and the share that a path on a network folder begins with, as `//server/share`; `null` when it begins with
  none. Always `null` on Linux, where two slashes are one.

### Process

- `run_attached()`: runs the program with this one's input and output, and answers its exit code; `null` when it doesn't start.
- `start()`: starts it without waiting, in a group of its own, with no input and no output unless `keeps_in_touch` asks for a pipe to each;
  `false` when it doesn't start. It keeps what reaches the program later. Linux keeps its number and doesn't wait for it, so the number can't be given to another program, and a shell that runs one program
  is replaced by it (`exec`). Windows keeps its handle and a job object that holds it, and starts it in our console when there is one, so that it
  can be asked to close.
- `get_is_running()`: whether the program that `start()` started still runs. Linux reads its state in `/proc/<number>/stat`, and once it ended,
  its exit code there. Windows asks its handle.
- `stop()`: ends the started program and what it started. Linux stops each program of the tree under it with `SIGSTOP` first, and once
  `/proc` shows it stopped reads `/proc/<number>/task/<thread>/children`, so none of them can wait for a child and give its number away, then ends each with `SIGKILL`, and the group
  too; then it waits for the program. Windows ends the job object, or the program alone where the system refused one.
- `ask_to_close()`: sends `SIGTERM` to the started program's group on Linux, and Ctrl+Break to its group on Windows, which needs a console that both
  share; `false` when it doesn't run or there is none.
- `_rest_a_moment()`: waits a few milliseconds, without a check point.
- `close_its_input()`: closes the end of the pipe that the started program reads, so it reads the end of its input.
- `_is_in_touch()`: whether `start()` kept a pipe to the program's input, which stays open until `close_its_input()`.
- `_write_to_its_input(bytes, count)`: writes to the started program and answers how many bytes it took; -1 when nobody reads them. Linux
  ignores `SIGPIPE` for the moment of the write and then hears it again, so a program that closed its input can't end ours.
- `_read_more_output()`: waits for what the started program prints next and adds it to `_waiting_output`, or notes that its output ended.
- `_needs_quotes_for(character)`: whether the shell would read the character as something else.
- `_parent_environment()`: this program's environment, one `NAME=value` each.
- `_spelled_name(name)`: the name as the system compares it: Windows doesn't tell capital letters apart.
- `_milliseconds_now()`: a count that never goes back.
- `_run_child()`: runs the program, gives it the input and keeps its output; the exit code, or `null` when it doesn't start.
- `_begin_beside()`: starts the other program and goes on; `false` when the system refused.
- `_has_ended_beside()`: whether a program started that way has ended, without waiting for it. It also notes the most memory it held.
- `_megabytes_held()`: how much memory a program started that way and its children hold now; 0 where the system doesn't say.
- `_quoted_argument(argument)`: the argument as the shell must read it, so that nothing in it is run.
- `_console_text(bytes)`: a program's output as text; `null` when it is none. Windows also reads the console's code page.

### Program

- `_end_process(code)`: ends the program, and never answers.
- `_processor_count()`: how many processors the program may use, which says how many tests may run at once.
- `_free_megabytes()`: how much memory is free for the program, so tests that run at once don't fill it. On Linux its memory group counts too.
- `_total_megabytes()`: how much memory the program may use at most, which sets the reserve a test run leaves.
- `_memory_kills()`: how many processes the system has stopped because memory ran out; 0 where it doesn't count them.
- `_claims_folder()`: where [test runs tell each other](settings_and_plan.md#test-runs-share-the-computer) what they run; `null` where they can't.
- `_process_number()`: the number the system knows this program by, which names its file there.
- `_is_running_process(number)`: whether the program of that number still runs, so the file of one that ended is removed.
- `sleep(duration)`: waits; 0 or less doesn't. The compiler makes a check point of it in a development build, so nothing in the library that must only rest calls it.
  Once the program hears asks to close, it ends when one comes (only where the compiler doesn't write a sleep of its own in its place), and doesn't wait once one came. Linux waits in `poll` for a pipe that the handler writes
  one byte into and nobody reads, so a sleep on any thread wakes, also when the signal came just before the wait. Windows waits for its timer or for the
  event the handler sets.
- `_hear_asks_to_close()`: starts hearing that the program is [asked to close](../../documentation/programs.md#asked-to-close). Linux sets a handler for
  `SIGINT`, `SIGTERM` and `SIGHUP` with `SA_RESETHAND`, so the second signal ends the program as it always did. The handler sets a `Boolean` and
  writes a byte it was given beforehand into a pipe that never waits. A signal can come in the middle of an allocation, so the handler may make nothing: in a release build that call makes nothing, and a development build leaves it out, since its sleep doesn't wait for the pipe. Windows sets a console control handler, which runs on a thread of its own: it sets the flag and an event, and answers
  `false` to a second ask, so the system ends the program. After closing the console, logging off or shutting down the system ends the program as soon
  as the handler returns, so there the handler waits until the program ends.
- `working_directory()`: the folder the program runs in, as a `Path` written with `/`; `null` when it is gone.
- `executable_path()`: the program's own file, as a `Path` written with `/`; `null` when the system can't say.
- `_executable_ending()`: what a program's file name ends in: `.exe` on Windows, nothing on Linux.
- `environment(name)`: the variable; `null` when there is none.
- `command_line()`: the line that started the program.

### ReadEvaluatePrintLoop

- `_leave_the_program_no_input()`: gives the program an empty input, since the prompt reads the real one.
- `_start_reading()`: takes the input for the prompt, and gives the program an empty one.
- `_input_waits()`: whether a line, or the end of the input, can be read now. It never waits.
- `_read_some()`: adds what is there to `held`, or notes that the input ended.

### String

- `resolve_ip_addresses()`: the addresses of a name, IPv4 or IPv6; an empty list when nobody knows it, and for an empty name, where Windows would answer the
  computer's own addresses.
- `_to_wide()`: the text in C's wide characters, with a zero character behind it.

### Tcp.Connection

- `_switch_blocking(enabled)`: whether reading and writing wait.
- `_start_sockets()`: makes the system's network ready. Nothing to do on Linux.
- `_open_handle(family, as_ipv6)`: a new socket; less than 0 when there is none.
- `_connect_address(address, length)`: whether the other side answered.
- `_receive_from_the_system(room, bytes)`: answers how many bytes came; 0 when the other side closed, less than 0 for an error or when the time is up. It waits for them unless `_switch_blocking(true)` said otherwise. `_receive_into` calls it on another thread, and `_receive_now` on the same one, since Windows keeps the reason of an error for each thread.
- `_send_from(room, bytes)`: how many bytes went out; less than 0 for an error.
- `_would_wait(received)`: whether what `_receive_from_the_system` just answered only says that nothing is there yet. `false` when it closed or broke.
- `_limit_waits(milliseconds)`: how long reading and writing may wait; 0 means without end.
- `_close_handle()`: closes the socket.

### Tcp.Server

- `_switch_own_blocking(enabled)`: whether accepting waits.
- `_start_sockets()`: makes the system's network ready. Nothing to do on Linux.
- `_open_handle(family, as_ipv6)`: a new socket; less than 0 when there is none.
- `_bind_address(address, length)`: takes the address; `false` when another program has it.
- `_listen_for_clients()`: whether clients may come from now on.
- `_reads_its_address(address, length_slot)`: writes the address it got, which says the port when 0 was asked; `false` for an error.
- `_accept_handle()`: waits for a client and answers its socket; less than 0 for an error.
- `_accept_handle_now()`: the same without waiting; less than 0 when nobody is there.
- `_close_handle()`: closes the socket.
- `_first_readable(handles, patience)`: the index of the first socket that has something to read; -1 when the time is up, -2 when the wait itself failed.

### TimeZones

- `find(identifier)`: the time zone of a name such as `Europe/Berlin`; `null` when the system doesn't know it.
- `system()`: the computer's own time zone; `null` when it isn't set.

### Tls.Certificate

- `_make_self_signed(host_name)`: makes a certificate and its key; `false` when the system can't.
- `_take_private_key()`: reads the key that came with the certificate; `false` when it doesn't fit.
- `_holds_a_private_key()`: whether it can serve.
- `_let_go()`: gives everything back to the system.

### Tls.Connection

- `_start_client(host_name, trusted)`: makes the connection safe and checks who answers; an empty text, or why it is refused.
- `_start_server(certificate)`: the same for the side that was called; `false` when it fails.
- `_receive_plain()`: the next bytes, waiting for them; `null` when the other side ended or broke.
- `_send_plain(bytes)`: whether everything went out.
- `_say_goodbye()`: tells the other side that nothing more comes.
- `_free_the_session()`: gives what the system holds for the connection back to it. `drop()` calls it too.
- `_forget_what_came()`: lets go of what the connection still holds, such as bytes nobody has read yet.

### Udp.Server

- `_start_sockets()`: makes the system's network ready. Nothing to do on Linux.
- `_open_handle(family, as_ipv6)`: a new socket; less than 0 when there is none.
- `_bind(address, length)`: takes the address; `false` when another program has it.
- `_send(address, length, room, count)`: how many bytes went out; less than 0 for an error.
- `_receive_from(room, count, sender)`: waits for a message, writes who sent it, and answers its length; less than 0 for an error.
- `_close_handle()`: closes the socket.
- `_note_the_bound_address(address, length_slot)`: writes the address it got into the first room, and its length into the second; `false` for an error.

### Window

- `Window(title, width, height)`: opens a window. When there can be none, Linux leaves `is_open` at `false` and Windows crashes.
- `get_width()`: the width inside the frame; 0 when it is closed.
- `get_height()`: the height inside the frame; 0 when it is closed.
- `get_scale()`: how many pixels make one unit; 0 when it is closed.
- `show()`: puts it on the screen.
- `minimize()`: puts it away.
- `resize(width, height)`: asks for another size. The system may choose one.
- `events()`: what happened since the last time, without waiting.
- `wait_for_events()`: the same, waiting until something happens.
- `_retitle_natively(title)`: writes the title.
- `_lock_the_pointer_natively()`: keeps the pointer in the window.
- `_unlock_the_pointer_natively()`: lets it go.
- `_close_natively()`: closes the window.
- `_give_back_natively()`: gives the window back to the system. `drop()` calls it.
