Make programs that use several threads right and fast, in the repository `Mortaro/spite`. A programmer writes plain loops and plain singletons; the compiler decides what runs at once. In this order; skip to the next one when an issue needs a decision or more than about three hours:
1. #1303 the wrong answers are repaired. What is left: search the compiler's source for loops of that shape, and prove the first two boxes with tests.
2. #1144 one window, one callback or one walk over attributes switches optimisations off for the whole program. The newest comment says why the rule goes by class: C may call the callback on a thread of its own.
3. #1232 a loop over a list held by its own locked object runs in order again. Find the cause first; the newest comment says the first guess was wrong.
4. #1346 a light loop over very many items runs on one thread.
5. #440 large blocks and the pool wait on shared locks.
6. #441 a singleton takes the cheapest safe form for how it is used.
7. #1130 a program whose threads wait for each other forever stops with an error instead of hanging.
8. #1297, then #1298: more forms of a cache run in bands.

Pull requests 1394 (counting and locking less) and 1408 (started calls) change code near yours. Read their changes before you begin, and don't do again what they do.

The answers are the same with one thread and with many: every test runs with `--jobs=1` in mind and is repeated at least 20 times. A race is worse than any gain: where a proof isn't certain, the program keeps the form it has today. No pass may learn the name of a library class: #1143 is taking those names out. Measure before and after, each with a small program of its own, and the compiler building itself (time, processor time, peak memory). A program with one thread pays nothing.
