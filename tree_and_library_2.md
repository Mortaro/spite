What is left of the tree and the library, in the repository `Mortaro/spite`. One session has this list: the one of pull request 1423. In this order; skip to the next one when an issue needs a decision or more than about three hours:

1. #1425 a loop's condition is called always true although its body changes the name. Your finding; it does the same on Windows. A correct program is refused, so it comes first.
2. #1422 the questions about how a class lies in memory leave the library: `fits_vector()`, `any_attribute_fits_vector(…)` and `is_fixed_size` (D5460, the owner's decision). It touches the reflection page you just wrote.
3. #1427 taking many children out of a tree costs the square of their number.
4. #1426 Linux: `build.operating_system` says windows, and `with_errors` loses errors.
5. #1424 a server and a client in one program's loop never end on Linux. The session of pull request 1408 changes the code under `building/frame/` right now: find the reason first, and when the repair lies there, write it on the issue and leave it.
6. The 16 loops you found that write out what the library already does (D5440): change them, in one commit, where the answer and the machine code stay the same or get smaller.

Two small things about pull request 1423 itself:

- `Pet.functions` lists `equals`, `copy`, `deep_copy` and the `get_` and `set_` of an attribute. Compare that with what `documentation/reflection.md` promises. When the page is right, write it under "Found" with the sentence of the page; don't change it.
- `Tree.Placed`: list the smallest program for each case in which the compiler still falls back to it. D5423 says a tree names the type it takes, so the question is which of those programs should be an error.
