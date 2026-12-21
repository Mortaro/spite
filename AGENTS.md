# Working on the canon of decisions

This repository holds `DECISIONS.md` for every Spite repository. These rules are for an agent working here or recording a decision from any other repository.

## Asking Mortaro

- Questions go to Mortaro in the chat, when they come up (D5076). There is no inbox and no list of decisions to
  confirm: `mortaros_notes.md` and `mortaros_missing_decisions.md` are no longer written, and go in the move to one
  repository (D5075).

## Never lose a decision

- Every decision goes, when it is made, into the specification page that states that part of the language, into the
  docs page that teaches it where the teaching changes, and into `DECISIONS.md` as a new row. A decision that exists
  only in a conversation is a decision that will be argued again.
- The specification is normative: when anything else disagrees with it, the specification wins.

## Deciding or asking

- Mortaro decides language semantics and anything that cannot be undone cheaply.
- No syntax is added to the language without Mortaro's explicit confirmation, whatever a decision seems to imply.
- An agent decides what can be changed later without losing work, records it as "decided by Claude", and tells
  him in the chat when a program's author would notice it. A proposal not yet decided is marked "(proposed by Claude,
  unconfirmed)". Record who actually decided each thing; never present an agent's proposal as Mortaro's decision.

## Shared files

`DECISIONS.md` is written by every session. Whole-file
overwrites have already lost a day of decisions once (a mirroring restore rolled them back an hour).

- Make targeted edits that match on surrounding text, never on line numbers.
- Re-read a file immediately before writing it.
- `DECISIONS.md` is append-only: rows are never edited, renumbered or reordered. A decision that changes an earlier
  one is a new row naming the one it supersedes.
- Never restore it from a backup, and exclude it from any mirroring or restore.
- Stage explicit paths; never `git add -A` or `git add .` while another session may be working.

## Writing

- Commit messages start with a gitmoji, are lowercase and imperative, and end with `Co-authored-by:` naming the model
  that wrote them.
- No em dashes, in prose or in code, and no two hyphens between spaces standing in for one.
- The default branch is `master`; do not rename it or suggest renaming it.

## Releases

Only Mortaro releases (D1761), with `spite_compiler/scripts/release.sh`. No agent, in any Spite repository, runs that
script, creates a tag or a release, or calls `gh release create`.
