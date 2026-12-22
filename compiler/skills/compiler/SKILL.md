---
name: spite-compiler
description: Patterns for changing the Spite compiler itself, in compiler/ of the Spite repository. Use before editing, reviewing or debugging the compiler's source, its scripts or how it is built and proved. For writing ordinary Spite programs use the spite skill instead.
---

# Changing the Spite compiler

The compiler is a Spite program, so [the language skill](../../../skills/spite/SKILL.md) applies to every line of it. This
page adds what only the compiler's source follows. How it works is explained for people in
[compiler/documentation/](../../documentation/architecture.md): read the page of the stage you change.

## Where a change goes

- **One path.** Anything that is only a shorter way to write something becomes plain Spite when it is desugared, and every
  later stage sees the plain form. Never teach a later stage about a surface form (D5050).
- **Desugaring never writes a file** (D5054). The file on disk keeps the short form (a node the compiler
  replaces keeps the author's one in `written`, and `Fixes.text_to_save` prints that), and errors speak about what was written.
- **A validator finds a mistake and writes its words.** It is handed content (tokens, a tree, facts), decides from that
  content, and never reads files or applies fixes. No caller decides a mistake and hands a validator the words.
- **A fixer rewrites.** It is told the fix can be done and assumes the problem is there.
- **A printer writes text.** No other stage does.
- **A generator holds system details only.** Anything true on every system belongs in the low intermediary representation.
- **Whatever goes wrong silently is a bug.** Give a compile error, or a crash that names its cause. Never guess.

## Optimisations

- They live in the intermediary representations: never in the language, a library signature or the shape of a program.
- They are proven again on every compilation from the code as it stands. When the proof fails, the code runs as written.
- They are decided at compile time and never change what a program prints or answers, the order of its errors included.
- They follow shapes, not names. One that knows `List.append` by name is a special case.
- Plain code that is slow or uses too much memory is an issue for the compiler, never a reason to write the program, the
  library or the compiler differently.
- A singleton that blocks parallel work is a compiler bug (D184).
- Development builds do none of this: they translate plainly and quickly, and give the same results (D4530).

## Never do

- Write C, or standard library code, in the compiler.
- Name a library class or member as text where reflection can name it: a rename must break the build.
- Declare a `union` or a `type` whose members another one already holds with the same meaning.
- Refuse plain code for memory reasons, or ask a program to be reshaped.
- Hold a refactor back for a benchmark. The same results are enough; a slowdown is an optimisation issue.
- Fix a renamed library name in programs (D5052).

## Build and prove

1. Build in `compiler/compiler/`: `../.spite/spite.exe --build --executable-path=../.spite/spite_next.exe` is the development
   build, for trying a change. Add `--release` for the optimised one.
2. Run the tests your change touches: in `specification/`, `runner/.spite/build/runner.exe --tests=tests/<name>,conformance/<name>`.
3. When everything for the landing is in, build to a fixed point with `scripts/bootstrap.sh`: the installed compiler builds the
   source, and each result builds it again until two are the same bytes.
4. Run the whole suite once, and `--documentation`. Run again only what failed.

A change to how a development build starts is also held to a big program:
`scripts/development_start_against.sh`.

Land many issues together with one build and one proof (D4651). If one issue breaks the proof or takes much longer, take it out
and land the rest. Windows decides a landing; what Linux finds goes into the next one.
