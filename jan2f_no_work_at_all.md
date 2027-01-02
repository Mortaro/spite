# Work that needn't be done: mortaro/spite#2140, #2141, #2142

Base: `landing_50` (`git fetch origin landing_50`), compiler: `spite-update` gets the newest release. Read `how_to_work.md` first. Model: sign with your own.

The owner: "nothing can make work faster than noticing oportunities to not work at all" (D5835).

1. **#2140 first, in a pull request of its own.** The place is found: `TypeTests.satisfaction` in `compiler/compiler/high_intermediary_representation/building/type_tests.spite`. A value of one class is answered only where `typed_copy` is set. Look how `.class ==` is decided and removed from the file ("this test was decided while compiling; removed it"), and use the same way, not a second one. Careful: inside a generic class or a copy the question must stay in the file. An object that an address of C handed over, or a value read through a `type` or a union, is not of one class.
2. **#2141**, second pull request. First see which pass writes the constant, and why nothing folds the `if` right after. One general place that folds a condition and then takes out what nobody calls is better than one in each pass. The lowering must not be asked for a function that nothing reaches.
3. **#2142**, third. Count before you change anything. Build the compiler with itself and count there; the small program's numbers stand in the issue. Then take the largest one. A pass that finds nothing for most functions needs a cheap question first.

What may go wrong: a side effect in the dropped branch's condition must still run; `--validate-unreached` still checks what is dropped (D4540); a hot reload save may bring a dropped function back, so development builds must still find it; a mistake in code that is ruled out is not told in an ordinary build, as for a class handed over today.

Measure with `time_it.sh` before you write `Ready:`.
