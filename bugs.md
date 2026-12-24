Finish repairs of bugs in the Spite compiler, a compiler written in its own language, in the repository `Mortaro/spite`. Half of them are written and never landed. In this order; skip to the next one when an issue needs a decision or more than about two hours:
1. #1286 compiling somebody else's program can run a command that came with it: branch `written/strangers_settings`. The most important one: it's a security fault. Try each way in yourself, with a command that would write a marker file.
2. #1314 a subscription to a dictionary of texts makes unrelated loops run in order: branch `written/bands_beside_a_subscriber`.
3. #1292 a repaired condition is also told as an error: what's left is the check in the test runner, branch `written/runner_told_errors`. Run a large part of the suite with it, since it may show tests that were wrong all along.
4. #1386 a mistake in the condition of an `if` that asks for `Null` is told a second time at the block's first line.
5. #1227 a class test at the end of a path proves the links before it in `and`, `or`, `not`, `else` and `while` too. The plain check has the same gap: one shared rule for both.
6. #1283 a write that fails has already emptied the file: on every system, through the shared layer.
