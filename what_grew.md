Programs that became bigger or slower by accident, in the repository `Mortaro/spite`. Each of these was measured once, on an older version, and never looked at again. In this order; skip to the next one when an issue needs a decision or more than about three hours:
1. #1219 a list used as a queue takes a minute in a development build and no time in a release build.
2. #873 reading the settings costs 22 KB in every program instead of 150 bytes.
3. #550 every function of a loaded package gets a wrapper that nobody calls.
4. #736 one program grew by 21.5 MB, and not for the reason first thought. The program isn't in this repository: find the shape with the compiler itself or with a small program, as the issue describes it.
5. #493 copies of functions for counting and for bands make the compiler's executable a fifth bigger.
6. #922 reading a decimal number out of a text allocates. The JSON readers the issue names are gone (D5011): measure `Float` and `Double` cast from a text, and `Json` cast from a text, and leave the rest of the issue.
7. #909 a loop in bands inside an outer loop costs about four times as much.
8. #561 a deep copy pays for a table even where every object is new.
9. #523 a foreign call costs eight calls to find its thread's place.
10. #423 freeing a list whose items' class is known looks the class up for each item.
11. #629 freeing pairs that hold each other, and deep structures, costs about 5% of a build.
12. #981 a queue with a key that isn't a number (NaN) becomes slow.

**First measure whether it is still so.** If not, add the test that shows it, say so in the pull request, and go on. If it is, find the cause and repair it there. For each: size of the executable, allocations and time before and after, for the small program and for the compiler itself. No program may get slower or bigger for another one's gain. A wrong answer or an early free is worse than any gain.
