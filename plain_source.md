Make the compiler's own work and source simpler, in the repository `Mortaro/spite`. Your five issues, in this order: 1357 831 596 841 971

- 1357: finding links back to an owner reads callees before callers. 831: `settle_from_what_changed` is a worklist written by hand. For both: measure before and after what the step costs in a release build of the compiler, and show that the compiler makes the same bytes.
- 596: the fixer removes a check that the ranges prove can't fail (D2574 says how far that goes, also when it must leave a check alone). Look at what a newer row says about it before you begin. Run it over the compiler and the library, and look at every place it would change; if one is wrong, the rule is too wide.
- 841: code for one system outside its folder. The systems were divided anew since then (D5058, #969): search again, list what is left, move only that.
- 971: the clean-ups named there. Take those that make the source shorter and leave the rest, with a sentence why. No behaviour changes.
- `speed_of_the_compiler_2.md` belongs to another session: don't touch the allocator, the joined copies or the live values.
