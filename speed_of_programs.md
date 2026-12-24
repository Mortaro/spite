Make programs that the Spite compiler builds faster and smaller in memory, in the repository `Mortaro/spite`. The compiler is written in its own language, so each of these makes the compiler itself faster too. Half of them are written and never landed. In this order; skip to the next one when an issue needs a decision or more than about three hours:
1. #1244 a stored function value makes unrelated classes pay for cycle counting: branch `written/function_values`.
2. #1277 and #468 a list or table of constant values is copied into every object, or built each time: branch `written/constant_tables`.
3. #1192 a list taken from the front becomes slow for the whole program when a loop in bands reaches it: branch `written/lists_of_own_objects`.
4. #1365 an object that keeps a helper made with `this` is freed at once, not when rings are searched. Nothing may be added at run time, and nothing may be freed too early: test that first.
5. #1296 reading a singleton costs a count, or waits for other readers, although nothing changes it.

Each needs a measurement before and after: a small program of its own, plus the compiler building itself (time, processor time, peak memory). No program may get slower. A wrong answer or an early free is worse than any gain: where a proof isn't certain, the program keeps the form it has today. Results are the same with one thread and with many.
