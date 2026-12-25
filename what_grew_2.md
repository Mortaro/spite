# What a class says about itself stands in the data

Read `how_to_work.md` first. One issue: **mortaro/spite#1437** (bug, hot reload, urgency: high).

A development build of 12 lines that asks for `Class.instances` is 54 MB, 69 MB with hot reload; the release build is 475 KB. What reflection says about a class is code today, one function `Spite.Class._fill_<class>` each (`building/fills.spite`). It is the same for every run, so it belongs into the executable's data. mortaro/spite#1419 already removes the second copy of each function; this is the rest.

**Where to start:** your finished branch of mortaro/spite#1419 with the newest `next` merged in. Open a new branch and a new pull request, and leave #1419 as it is: it is read and lands without anything more.

**Look at first**
- how objects that nothing changes are laid out as data already ("Class objects reachable from a drop are static data", mortaro/spite#632, and the deep constants in `compiler/documentation/optimizations.md`). One way to do it, not a second one beside it.
- D5258: a reload that needs reflection the running program never described builds it with the changed code. D5402: a class that stores its values itself describes no attributes. Search `decisions/DECISIONS.md` for newer rows before you start.

**Hold to this**
- A program can keep a `Class` it was given. After a reload that changes the class, it must see the new answer.
- What a program can change must not lie in memory that is only for reading, and a counted object in the data must never be freed.
- The same program answers the same in a release build, a development build and one with hot reload.
- An executable that grows too large ends with an error that says so (`portable_executable.spite:406`), not with a stop inside the compiler.

**Measure:** the size of the program in the issue in all three builds, its start time, and the time and memory a development build of the compiler itself takes, before and after. The compiler on Linux carries reflection too, so your own builds get faster if this works.
