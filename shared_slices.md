# What is only read is not copied

You are a fresh session with your own branch; start from `next`. When these four are done: `Ready: <commit>` on the pull request. How to work, test and report: `how_to_work.md`. Don't build on another open pull request, #1440 included: whatever needs it waits until it has landed.

1. **mortaro/spite#1457, appending to a list shown in a brace.** Do it first, it stands alone. The issue has the measurements and names the walk that starts at the list's beginning. Count the work in the test, not the time.

2. **mortaro/spite#1432, a slice of a list points into its list.** The newest rules are D5462 and D5463. The form `names[1..2]` is written in mortaro/spite#1414 and has not landed, so build and test with today's `slice`. Put the proof where it doesn't ask how the slice was written, so that both forms get it.

3. **mortaro/spite#225, the same for a `Buffer`** (`read_buffer_at`, `slice`). Only the slices: files kept as mapped memory stay a box of their own.

4. **mortaro/spite#111, the same for a `String`.** A text can be appended to in place, so the proof has to cover that.

2 to 4 want **one** proof and one secret shape (a place in the source and a count), not three. If one of the three needs something of its own, leave it open and say what is missing.

**What must hold:**
- The source outlives the slice, and nothing changes either of them while the slice is used. A source that may grow may also move: an append to it counts as a change.
- Proven while compiling. No test, no count and no flag while the program runs.
- Whatever leaves the function, is kept in an attribute, reaches a started call, a function value or a C library, or stays alive across a wait is copied as today.
- What a program prints never changes, and neither does the moment a `drop()` is heard.
- A program without a slice gets the same bytes as before.

**Tests:** one for each kind that finds no allocation and fails before the change; and near them the cases that must stay copies: a source changed during the walk, a source dropped first, a slice that is returned, a slice of a slice, an empty one.
