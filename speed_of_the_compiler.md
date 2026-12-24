Make the Spite compiler itself work less, in the repository `Mortaro/spite`. It is written in its own language, so a general improvement of what it makes also makes the compiler faster; prefer that over tuning the compiler's own code by hand, though a simple repair of a naive place is welcome. In this order; skip to the next one when an issue needs a decision or more than about three hours:
1. #878 SHA-256 runs at 41 MB/s, and hashing the 221 MB compiler costs seconds in every new cache folder. Two questions: how to make the hash itself fast with plain Spite code and the compiler's own vector and register work, and whether the compiler has to hash itself again when nothing about its file changed. The answer to the second must stay safe against a changed file with the same size and time.
2. #1160 compiling one very large function takes far longer than its size explains: 103 s for 32,768 blocks. Find every pass that grows with the square of the size. Finding the best place to split a value (#1370) is repaired elsewhere: leave that one out.
3. #506 a per-type copy is made only where its code would differ: fewer copies, a smaller executable, less to compile.
4. #1287 a number in a union allocates nothing.
5. #1278 an empty or large Buffer carries 48 unused bytes.

Each needs a measurement before and after: a small program of its own, plus the compiler building itself (time, processor time, peak memory, size). No program may get slower, answers stay the same, and memory is never saved by writing to the disk.
