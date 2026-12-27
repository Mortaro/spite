# Help build Spite

You don't have to be a compiler expert. A program that came out slow, an error that made no sense or a page that lost you is already worth an issue.

## Why this research matters

With AI, every moron can build their dumb idea now. That's great, and there will be millions of them. But most will be built in a way nobody optimised, because
you can't ask an AI for what you don't know is missing. That waste is paid for twice:

1. **In tokens, while it is built.** Agents guess at vague errors, write checks nobody needs, and rewrite slow code again and again until it is fast enough.
2. **In energy, for as long as it runs.** The slow version ships, and every machine that runs it does the same useless work, every day.

Teaching every moron and every model to optimise won't happen. One compiler that does it for all of them can. So Spite is research into one question: how
much of that waste can a compiler take away, while the dumb idea stays written the plain and obvious way
([Cheaper code](documentation/WHY.md#cheaper-code-in-tokens-in-energy-for-everyone))?

### The bet: say less, not more

Now that agents write code, the usual answer is a stricter and wordier language. The writer spells out more, about ownership, effects or proofs, so that a
machine can check it. Spite bets on the other way around: an expressive language, where a program says what it wants and never how.

A compiler has to respect what a program spells out. What the program leaves open, it can optimise. Spite programs don't say which thread runs something, how
memory is laid out, what needs a lock or how long a value lives. So the compiler is free to pick the fastest way that it can prove, and the moron never has to
know that there was a choice. It also takes fewer tokens to write, and fewer to read.

The bet can be lost. The compiler has to find by itself what other languages ask the writer for, and where it can't, the plain program is slow. Those
places are what this research looks for.

### What a finding is worth

What you find here counts for more than one program:

- **One improvement, every program.** In a normal codebase an optimisation helps the one function somebody tuned. Here it lives in the compiler, so it makes
  every Spite program that has the pattern faster the next time it is compiled, with no change to any source.
- **What models get wrong becomes a rule.** Spite is built almost entirely by AI agents, and the mistakes they make while building it become compile errors, so no
  later writer can make them again. That record of what goes wrong when models write code is useful far beyond this language.
- **It is written down for others.** Every [optimisation](documentation/optimizations.md) has an example program, [one page](compiler/documentation/techniques.md) says what helped which program and what didn't, and every [proof](documentation/proofs.md) says what
  it needs, so another compiler can be built from them. Decisions stand in the [decision log](decisions/DECISIONS.md) with who made them and why, and measurements and
  failed attempts stand in the issues, so nobody tries a wrong idea again blind.

## What you can do

- **Write a program and say where Spite got in your way.** A confusing error, a rule that was hard to follow or a plain program that came out slow means that
  Spite isn't simple enough yet.
- **Close the gap to expert C.** Write one program three times: plainly in Spite, plainly in C, and in C tuned by hand. Where Spite is slower than the expert,
  compare what each does function by function, apply one difference at a time and time it. Then name the optimisation, and what the compiler would have to prove to
  make it on its own.
- **Take an [easy issue](https://github.com/mortaro/spite/issues?q=is%3Aissue+is%3Aopen+label%3A%22difficulty%3A+easy%22).** It is a small, clear change, and you
  need not know the compiler. The difficulty of an issue also says what kind of model it needs: easy a small one, medium
  a mid-size one, hard the strongest.
- **Take an open question** from the [optimisation issues](https://github.com/mortaro/spite/issues?q=is%3Aissue+is%3Aopen+label%3Aoptimisation).
- **Bring Spite to another system or processor**, as [described below](#add-a-system-or-a-processor).
- **Improve a page**, as [described below](#changing-a-page).

## Add a system or a processor

Spite runs on Windows and Linux on x64. The compiler writes machine code itself, and nearly all of it is shared: every optimisation works on a form of the
program that knows no system. So a new one gets every optimisation for free.

- **Another system on x64**, such as macOS, is one folder like
  [`linux_x64`](compiler/compiler/generators/linux_x64): how the system calls functions, its system calls, the form of its
  executables, and what happens at a crash. [What a target's folder holds](compiler/documentation/architecture.md#what-a-targets-folder-holds) lists each file. The library
  has a folder for each system too, such as [`standard_library/linux`](standard_library/linux).
- **Another processor**, such as ARM64, also needs its own instructions, in a folder like [`x64`](compiler/compiler/generators/x64). That is the larger piece of work.

You are done when [the specification](specification/README.md) passes: the same programs, with the same output, as on Windows and Linux.

## How a change is judged

- **The result stays the same.** Any method counts, but the program prints what it printed before.
- **Nothing goes wrong silently.** Say what the compiler must prove, and what it does when it can't.
- **Nothing ships beside the program**: no scheduler, collector, interpreter or registry.
- **The program is never rewritten to go faster.** "Write it this way instead" is a finding about a proof the compiler is missing.

The language itself is one person's taste. Mortaro decides what it has and what it refuses, so open an issue before you build new syntax, a new rule or anything new
in the standard library ([Written by AI, decided by a person](documentation/WHY.md#written-by-ai-decided-by-a-person)).

## Sending a change

1. [Install the compiler](documentation/getting_started.md#install-the-compiler) and build it from its source.
2. Change it. How the compiler works inside is described in [its own pages](compiler/documentation/README.md). If an agent writes the change, give it
   [AGENTS.md](AGENTS.md), which has the rules every change follows.
3. Add a program that shows the change to [the specification](specification/README.md), and run the tests as that page describes. A repair needs
   a test that failed before it.
4. Open a pull request. Say in two lines what you found and how sure you are. Then say what you measured and how, or that you only read the code. A finding that
   turned out wrong is worth writing down too, with why.

Commits and the titles of pull requests start with a gitmoji, such as 🐛 for a repair. If a model wrote one, it ends with a `Co-authored-by:` line that names the model.

## Changing a page

- **Write for someone learning Spite.** Start with what the page is for and a small example. Say what is built, never what is planned, and leave out decision numbers
  and how things used to be. End with a link to the next page.
- **Teach the language, not the repairs.** Show how a thing is written. What the compiler does with a file that says it another way stands only in
  [self_healing.md](documentation/self_healing.md). What helps a language model write Spite belongs in [the skill](skills/spite/SKILL.md).
- **Titled programs are tests.** They are [compiled and run](specification/README.md#the-documentations-programs), and must print what stands under them.
- **Never name a third-party package**, even one the author maintains. Write examples in Spite's own terms.
- **No em dashes**, and no two hyphens between spaces standing in for one.

---

Next: [Why Spite](documentation/WHY.md), what the language is for and what it refuses.
