# The compiler finds names and settles its studies with less work (2026-12-25 07:25)

mortaro/spite#1438 is read and lands with landing 12 or 13; leave its branch as it is. Start a new branch from `next`, get the offered compiler again, and open a draft pull request with your first push. `how_to_work.md` holds as before, and `linux_failures_of_next.txt` names the tests that fail on Linux without you.

In this order. Read each issue whole, with its comments, and look for newer rows in `decisions/DECISIONS.md` that name it: the newest decision wins.

1. **mortaro/spite#1356**: two boxes are done on master (each file is read once, and a written name is looked up once in each folder). Five are left: the answer kept across a folder and dropped when a file comes, goes or changes its name; one table of a class's functions and attributes made from the top level of its file; the same programs, errors and order of errors, byte for byte; the measurement; the tests. Check first which of the five are already true, since several test commits of 24 December name this issue.
2. **mortaro/spite#421**: you wrote down in `proofs.md` what separates the plain loop from a list kept by hand (40.4 s against 70.9 s). Do the boxes that need no trusted law: a memo with one entry is known as a memo, and `Facts.study` and `ExactSums.study` read again only what changed. Both studies stay written plainly: the compiler does it, not the source.
3. **mortaro/spite#244**: `first.attributes.count` through a local, and `Axle.functions.each(...)`, which still checks each name while running.

For each: before and after on a release build of the compiler itself, and the same bytes where no program should change. mortaro/spite#1398 speeds up the same studies and is about to land, so merge its branch into a trial copy before you measure, or you measure work it already saves.

Don't touch: the bands and the allocator (other sessions), `fixes/` and the desugaring in `high_intermediary_representation/building` beyond what these three need (it changes in landing 13).

At most these three in the pull request. When they are done: the whole Linux suite once, results in the pull request, then take it out of draft.
