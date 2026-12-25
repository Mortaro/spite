What once worked and was lost, then smaller data and code, in the repository `Mortaro/spite`. One session has this list: the one that checked the second half of the old optimisation issues. In this order; skip to the next one when an issue needs a decision or more than about three hours:
1. #630 freeing a long chain held through function values overflows the stack (`deep_values`). A program must not stop because it lets go of something. Only this part of the issue.
2. #137 a call on constants, such as `"cactus".plural`, is worked out while compiling. The page says so, and it no longer happens. Find since when and why, repair it, and make the test show it, not only the text.
3. #462 an object that only its holder holds lives inside it. The pass does nothing in any program you tried, also not in the page's own example. Find which rule refuses it, then the boxes of the issue.
4. #202 a loop that can never end and calls something is an error, also through a function value or an attribute. A loop that waits, sleeps, reads input, or can be ended by another thread or by an attribute somebody writes is fine. Never refuse a loop that could end.
5. #1118 only the enums: an enum whose numbers fit a byte takes one byte. It is written: branch `written/small_numbers`, newest commit. Leave out the parts beside the object (e0f336b13).
6. #764 a dictionary known while compiling is data in the program.
7. #1117 the first step is on `next` (a jump back takes the short form). The plan for the rest is in the newest comment.
8. #1119 vector and matrix maths outside loops (D5368).

Your own finding about the report that is silent about loops it leaves in order: repair it in between, where it belongs to a loop you look at.

For each: size of the executable, allocations and time before and after, for a small program and for the compiler building itself. No program may get slower. A wrong answer or an early free is worse than any gain.
