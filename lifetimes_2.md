What a frame loop still answers wrong, in the repository `Mortaro/spite`. One session has this list: the one that repaired #1319. In this order; skip to the next one when an issue needs a decision or more than about three hours:

1. #1421 two calls next to each other overlap although the second reads what the first changes. Your own finding; it does the same on Windows. D4444 decides it: where the compiler can't prove it safe, the program runs correctly and only less in parallel. Two calls that share nothing must still overlap.
2. #1420 the line after a frame loop doesn't see what the loop's calls change. Also yours, and the same decision holds.
3. The question behind both: where else does a line run before an earlier line's change is there? Write ten small programs around started calls (a `drop()`, a subscriber, a singleton's constructor, a `crash` in a started call, a list walked while a call appends to it, a call started in a `while` inside the frame loop, and what else comes to mind), say what a reader expects from top to bottom, and run them. Each wrong answer goes under "Found" with its program, and is repaired here when it has the cause of one of the two above.

Measure the time to compile for your program with 800 functions again at the end: it must not grow.
