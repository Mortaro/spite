Make programs quicker where a loop fills or reads a list, a text or a `Buffer`, in the repository `Mortaro/spite`. Your five issues, in this order: 1358 85 161 118 128

- 1358 and 85 belong together (D5427): a loop says how much it fills, so the room is set aside once before it, and the writes need no test of their own. Look first at what is built: `documentation/optimizations.md` and the newest comments of 1358.
- 161: reads at `index * width + offset` are proven by one check before the loop. 118: the proven read of a nullable, union or function value item. 128: a `while` loop that calls one singleton tests its lock once.
- First a measurement for each: the smallest program, its loop in `--low-ir`, and how often the shape stands in the compiler's own source. If a shape is rare and the change is large, write that down and go on with the next one.
- Each result is the same as before in every build. A test reads the printed loop, never a time.
- `threads.md`, `speed_of_programs.md` and `what_grew.md` belong to other sessions and touch the same passes: keep your changes in as few files as you can.
