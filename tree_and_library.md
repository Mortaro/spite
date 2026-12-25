Finish what is started in the tree of components and in the standard library, in the repository `Mortaro/spite`. Most of it is on `next`; the newest comment of each issue names what is left. In this order; skip to the next one when an issue needs a decision:
1. #1353 a list of components in braces is placed and followed.
2. #1352 a component's place in the tree is called `tree_node`, and only a class that looks around declares it. Decisions D5419 to D5425 are the owner's words; follow them exactly.
3. #1249 a brace that only reads up the tree runs again for every move below it.
   Where #1249 and #1210 write `{node.parent}`, today it is `{tree_node.parent}` (D5419). D5331, D5332 and D5334 say how both were built; what is left is the proof of the boxes.
4. #1210 moving a branch walks all of it to tell readers, in a program whose tree nothing reads.
5. #1355 `attributes_fingerprint`: check each box, add the tests that are missing.
6. #1275 the standard library's own documentation folder: every public member described, for people who learn the language. Keep the words and the order of the pages that are there. Every example is a program the tests run (see `specification/README.md`). Where a page and the code disagree, the code tells you what is true; where the code looks wrong, that goes under "Found".

Pull request 1385 also touches the markup's refusals, and pull request 1414 changes `var console = Console()` and how a missing value is asked for: don't change those forms in the pages, they are rewritten together at the end.

No new public name in the library: those are the owner's decisions. Leave such a point open and name it.
