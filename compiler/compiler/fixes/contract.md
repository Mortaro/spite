# fixes

What the compiler changes in a program's own files instead of refusing them, and the restart that follows.

- `fixes.spite`: the writer, `Fixes.Fixes`; its `run` writes each file a fix changed through `printers/spite` and restarts
  the compile on the fixed files. When no file would change and nothing moves, `Validators.CommandLine.FixThatChangesNothing`
  answers each fix as a mistake and the compile stops there once, instead of restarting into the same fixes (#958). It keeps the text the compile first read of each file it may write (`note_the_read`),
  and `save` reads the file again just before writing: a file that no longer holds that text was edited meanwhile, so
  `Validators.CommandLine.UnchangedFile` answers a note, the file is left as it is, its `fixed:` lines are not told, and
  the compile restarts to read it again (D3341); a file with no read text kept is never written, and the compile
  server (`leave_a_changed_file_to_the_next_reload`) leaves the new text to the next reload instead of restarting (#807). `SPITE_EDIT_BEFORE_WRITING` names a file whose text the first compile
  writes over the file just before that read, standing in for an editor in spite_spec's test `a_file_edited_during_the_compile_is_kept`.
- `fixed_text` and `fixed_again` (in `fixes.spite`): a file's reading fixes, and, while one of them waited (a piece
  another fix rewrote in that pass, `AbstractSyntaxTree.Walk.Rewrites`), the same fixes again on the read-back tree of
  the text just written, at most `most_fix_passes` times. A fix waits before it changes or tells anything, so each
  pass writes only whole fixes; at the limit the last pass's text is the file, and the fixes still waiting are made,
  and told, when the compile restarts to read the file again. `write` then checks the read-back file keeps the code
  (`check_it_keeps_the_code`): no fewer conditions of each kind (`AbstractSyntaxTree.Walk.Conditions`: equality
  tests and switch cases, order tests, other tests: a value tested alone or under `not`) and no
  fewer distinct functions called than the tree held before its fixes, unless a fix that removes code on purpose
  (`Diagnostics.Problem.removes_code`) is among them. A kind is kept under its opposite (`==`/`!=`, `<`/`>=`,
  `>`/`<=`, `not x`/`x`, and an `and` turned into an `or` of the opposites), so the fixes that only turn a test
  around pass. It catches a lost test, and a lost test replaced by one of another kind. It does not catch a test
  lost while another of the same kind is added, a test whose operands changed (`a < b` written `a < c`), or a test
  moved to another statement; the pair probes of each new fix and the specs keep those.
- `read_back.spite`: the tree `write` read back from the text it saved, for its safety check (`check_it_reads_back`), with the reading that made it and whether that reading raised and fixed nothing; the read that asked for the rewrite goes on with it (`read_back_of`) instead of parsing the saved file again (mortaro/spite#967).
- `move.spite`: a file or folder `run` renames once every file is written, through a passing name when only the case changes.
- `tokens_written_again` (in `fixes.spite`): before any file is written, by a fix or by the formatter alone, the text it held is read once more and printed without a fix, and every token read must stand in what is printed (`check_a_format` while a file is read, `check_nothing_was_dropped` for a fix after building), so a fault of the reader can never delete an author's code. While a file is read the program still builds: the file stays as it is written, and a note says so. Commas, parentheses, braces, an empty `else`, a closing tag, the `false` of `crash false` and the `: Nothing` of a function that answers nothing are what the formatter leaves out itself. A file already in the one style prints as it was, and nothing is compared; a file nobody writes costs nothing. `SPITE_DROP_WHILE_READING` names a word the reader is taken to have dropped, for the test `a_file_is_never_written_without_what_it_held`.
- `texts_before_the_fixes.spite`: what each file held before the fixes of a program the compiler had accepted, kept in `.spite/before_the_fixes` until the restarted compile accepts it too; when it refuses one of those files, they get their text back ([architecture.md](../../documentation/architecture.md#a-fix-that-breaks-the-program-is-taken-back)). `SPITE_WRITE_INSTEAD_OF_A_FIX` names a file whose text the first compile writes instead of what its fixes made, standing in for a wrong fix in the test `a_fix_the_compiler_refuses_is_taken_back`.
- `whole_program.spite` and `changed_files.spite`: which files a fix may write (`FixedFiles`): every file, or after a reload only the files the reload changed ([repl.md](../../../documentation/repl.md#what-a-reload-can-change)).
- `later_change.spite`, `renaming.spite`: what `fixes.spite` does for a fix found while the proofs still read the blocks, a statement replaced (by statements the fix wrote, then statements moved out of it, which leave their old block) or a name renamed; a rename only changes names, every use of the name included, a path an earlier rename wrote from it too, and the tree it leaves is for printing.
- `tokens`, `abstract_syntax_tree`, `symbols`, `after_building`: the layers, by when their facts exist.

A layer holds one folder per rule, `<rule>/fix.spite` with the class `Fix`, and reaches them through its entry: `tokens/every_fix.spite`, `abstract_syntax_tree/every_fix.spite`, `symbols/every_fix.spite` or `after_building/every_fix.spite`.
A fix changes the representation it is given and answers a `fixed:` problem for each change; it writes no file.
A reading fix asks its walk whether it waits (`waits`, `waits_at`, `waits_inside`) before it changes a statement or
an expression, and marks what it changed (`mark_replaced` with the statements it wrote, `mark_changed`), so no fix of
the pass rewrites what another one already rewrote. A later change says whether it was made (`was_made`: its line was still in its block), and `run` tells only the problems of the changes made, so a fix whose statement another fix moved away waits for the next compile.
Its rule's validator decides whether the fix can be done, and the fix acts on that answer (`answer.is_fixable`) and only rewrites (D2005): no function here answers a `Boolean`, and what a fix needs to rewrite it asks its rule. `compiler_rules_are_validators` refuses a fixer that decides.
The step that asked the rule tells what it answers a mistake (`answer.tell()`, or `Context.tell` after building), right after asking, as it does for every rule; neither a rule nor a fix stops the compile.
