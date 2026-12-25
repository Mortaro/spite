Let programs do less when they run because the compiler already knows the answer, in the repository `Mortaro/spite`. Your five issues, in this order: 466 461 88 38 1129

- 466: a read of a preloaded file folds, and a crash that is proven to fire refuses the build. 461: a list an object fills once with a fixed number of numbers lies inside the object. 88: a local list of objects or texts lives in the frame. 38: chains that still make a list for each step (D1749 on their order). 1129: a default nobody reads isn't made (D5320, D2710).
- First look at what is built for each: `compiler/documentation/optimizations.md`, `decisions/DECISIONS.md` and the newest comments. Much was added after these issues were written; what is there already only needs its test and its row.
- A test reads the allocations or the printed form, never a time. Each program answers the same in every build.
- `lifetimes_2.md` and `speed_of_programs.md` belong to other sessions and touch when objects are let go: keep your changes in as few files as you can.
