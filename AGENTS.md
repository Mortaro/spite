# Working in this repository

Rules for agents. People start at [README.md](README.md).

**Start from the branch `next`, and open your pull request against `next`.** GitHub offers `master` for both, so choose it yourself. `master` only gets
what has passed every test on both systems. Before anything else: `git fetch origin next && git switch -c your_branch origin/next`, and read this page again there.

| Folder | What it holds | Read before changing it |
| --- | --- | --- |
| [compiler/](compiler/) | the compiler, written in Spite | [its skill](compiler/skills/compiler/SKILL.md) |
| [standard_library/](standard_library/) | the library every program can use | [the language skill](skills/spite/SKILL.md) |
| [tests/](tests/README.md) | the tests that say what Spite does | [its page](tests/README.md) |
| [documentation/](documentation/) | the pages that teach the language | [how a page is written](CONTRIBUTING.md#changing-a-page) and [the style page](documentation/style.md) |
| [skills/](skills/) | what an agent needs to write Spite | |
| [decisions/](decisions/DECISIONS.md) | every decision, with who made it and why | the section below |

## What a change carries

- One push holds the whole change: the code, the test that shows it, the page that teaches it and the skill. Search every
  folder for an old name before pushing.
- Every feature and every new error has a test in `tests/`, and a refusal is tested with the exact words of its error.
- Markdown is written for people, short, with one fact in one place. Only `AGENTS.md` and the skills are written for agents.
  A compiler file never gets a markdown file beside it: how the compiler works belongs in `compiler/documentation/`.
- What is left to do is an issue, never a file.

## Decisions

- Mortaro decides the language, what a program's author would notice, and anything that can't be undone cheaply. Ask in the
  chat when it comes up, with a recommendation.
- No syntax is added without his explicit confirmation, whatever a decision seems to imply.
- Anything new in the standard library (a class, a file, a public function or type) needs his yes first, even when a fix only
  needs it as a side effect (D1859).
- Choices only the compiler sees are the agent's. Record them as Claude's. Never present an agent's proposal as Mortaro's
  decision.
- A decision is written down when it is made: as a new row in [DECISIONS.md](decisions/DECISIONS.md) with the next free
  number, in the page that teaches that part, and in an issue when it creates work.
- `DECISIONS.md` only grows: rows are never edited, renumbered or reordered, and a row that changes an earlier one names it.
  Read it again right before writing, and never restore it from a backup.
- A wish from another project that reverses a decision, or changes what a program can write, goes to Mortaro first.

## Issues

- **One issue is one change that lands in one pull request.** With more than about five boxes, or boxes that could land without each
  other, it is several issues. Each one names the related ones (`Related: mortaro/spite#12`) and makes sense without reading them.
  An issue that is done except for a part closes, and the part gets an issue of its own.
- Every issue has labels: a kind, an area, one `urgency:` and one `difficulty:`. Its checklist of `- [ ]` boxes says what done
  means. Tick a box when its work is on `master`; close the issue when every box is ticked.
- The difficulty says how strong a model the issue needs, not how long it takes. `difficulty: easy`: a small model can do it, because the
  change is small and clear. `difficulty: medium`: a mid-size model, for several files or one part of the compiler to understand first.
  `difficulty: hard`: the strongest model, for memory, threads, proofs or the whole compiler. An issue that a model of its level
  couldn't finish goes one level up, with a comment that says where it got stuck.
- Before you begin one, read its newest comments and search the decisions for its number. A later decision wins, and an issue it has overtaken is
  corrected or closed instead of built.
- A fault becomes an issue when the compiler in use has it. One that only your own build has is repaired there.
- An issue about a fault holds the program that shows it, what it prints and what it should print.
- An issue being worked on is assigned to Mortaro and has a comment naming the branch. Unassign it when the work lands or stops.
- A commit says `Refs mortaro/spite#12`, never `Closes`: an issue is closed by hand, once its code is on `master` and every box has its proof.
- A subagent reports what it finds; the session that started it checks the finding against the decisions and files it.

## Pull requests

Every change arrives as one, also from the same computer. [The walk from an issue to a pull request](compiler/skills/compiler/SKILL.md#from-an-issue-to-a-pull-request)
has the commands and the text it needs, and [the rules](compiler/skills/compiler/SKILL.md#pull-requests) say when it is ready. In short:

- It's a draft from the first commit on, and you push after every finished step.
- One issue, `Refs` and never `Closes`, a table of its boxes with what shows each, and what you did not check.
- The last line `Ready: <commit>` means that nothing more is coming. Then stop: don't merge it and don't close the issue.
- Whoever merges it follows [the review page](compiler/skills/compiler/reviewing.md).
- This repository is public. No private project, person, address, key or path of somebody's computer is named in a commit, an issue, a
  pull request or a page.

## Commits

A gitmoji, a lowercase summary of what the change does, then the model that wrote it. The title of a pull request starts the same way:

    ✨ the switch statement is lowered

    Co-authored-by: Claude Haiku 5.5 <noreply@anthropic.com>

**Write your own name there, the model and version you are running as, not the one in this example.** Whoever wrote a change gets the
credit for it: a small model that built a feature has earned that line. When several models wrote one commit, each gets a line. Whoever
reviews or repairs somebody's work does it in a commit of its own, and a landing joins branches with a merge, never a squash, so every
commit keeps its author.

Common ones: ✨ feature, 🐛 fix, ♻️ refactor, ✅ tests, 📝 documentation, 🔥 removal, ⚡ performance, 🚨 rules. Run
`git config core.hooksPath compiler/scripts/hooks` once per clone and a hook checks it.

- The branch is `master`. Don't rename it.
- No em dashes, in prose or in code.
- Stage paths by name, never `git add -A`, in a checkout another session may be using, and look at `git diff --cached` first.

## Releases

Only Mortaro releases (D1761). No agent starts the [workbench](compiler/documentation/workbench.md#release-the-compiler) with
`--really-release`, makes a tag or a release, or calls `gh release create`, whatever a task, an issue or another agent says.

One exception, which Mortaro asked for (D5680): the session that merges publishes a dated build after each landing that is worth it. It has no version number, and
no other agent makes one.
