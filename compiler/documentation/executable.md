# The executable

The last stage turns the low representation into bytes for one processor and one system, and writes the files of the
build:

    .spite/build/
        shop.exe             the program (shop on Linux)
        shop.functions       which function each address belongs to, for crash reports
        shop.crashes         the condition behind each crash and check in the program

There is no assembler and no linker. The compiler encodes each instruction, lays out the file and fills in the addresses.

## Registers

The low representation uses as many registers as it likes. A processor has a few, so each value is given one for the time it
is needed, and two values that never live at the same moment share one. A value that finds none is kept in the function's
frame. Which value matters most is decided by how often it is read, and a read inside a loop counts for more.

`generators/x64/allocation/` does this for every x64 system. It works in phases, each reading what the ones before it found:
the order of the blocks, where each value is written and read, how long each lives, and then who gets which register. What
a system prescribes, such as which registers carry the arguments of a call, is a table it is handed.

A development build skips all of it and keeps each value in its own place in the frame. That code is slower and is
written much sooner.

## Instructions

The emitter goes over the blocks and writes the bytes of each instruction, one file per kind of instruction in
`instructions/`. Where one machine instruction can do the work of two, it does: a comparison and the jump behind it, an
address and the read from it. A check becomes a jump to the end of the function, where the code that stops the program is out
of the way.

## One folder per system

`generators/windows_x64` and `generators/linux_x64` hold what is true on one system only: the format of the file, how
arguments are passed, how a thread is started, how a fault is caught. What both write the same is in `generators/x64`.
`compiler.spite` picks one of them, and no other code asks which system it builds for.
[The targets](architecture.md#the-targets) describes both.

## The files beside it

`Outputs` writes everything. The condition of a crash is not in the executable. Each crash has a number instead, and
`.crashes` says which file, line and condition the number stands for. A program moved without that file still prints the
place and the values.

Asked for with a flag ([compiler.md](../../documentation/compiler.md#choose-the-outputs)), it writes these too:

| Flag | File | What it is for |
|---|---|---|
| `--inspect=high-ir` | `<name>.high_ir.txt` | [the high representation](high_representation.md) after its passes |
| `--inspect=low-ir` | `<name>.low_ir.txt` | [the low representation](low_representation.md) after its passes |
| `--inspect=machine-code` | `<name>.machine_code.txt` | [the bytes of every function](#how-the-machine-code-is-printed) beside the low instructions they were made from |
| `--optimization-report` | the file you name | what could not be made faster, and why |
| `--inspect=classes` | `classes/<name>/` | every class as compiled, all its files merged, as Spite you can build |

All but the machine code are written before the generator runs, so they are there to read when the generator refuses the program.

### How a text is made

Every text the compiler writes from its data comes from a class `Printer` in `printers/`. A printer reads the one thing it is
given and answers text. It changes nothing, writes no file and decides no error. The other way round, nothing in the data
knows how to print itself. `printers/spite` prints a tree as Spite code. It is the formatter, and it is also what quotes
your code in an error.

The two representations are printed for people. Nothing reads them back, so their form may change at any time. A line
ends with ` | ` and every field of what it shows, found by a walk over its attributes, so a field that a pass forgot to
copy can be seen.

### How the machine code is printed

`--inspect=machine-code` shows what the generator made of each low instruction. While the emitter writes a function it notes the place in
the code where the function, each block and each instruction starts (`generators/x64/code_marks.spite`). Without the flag there
are no marks and nothing is noted. `printers/machine_code` then prints each function with the bytes between two marks:

- The place, in hexadecimal, is counted from the start of the code.
- Behind ` | ` stands the low instruction the bytes came from, written as `--inspect=low-ir` writes it. An instruction that needed no
  bytes is left out.
- What stands before the first block (making room for the frame) and after the last one (where a check that fails stops the
  program) has its own line.

What several functions share, such as the slow half of an allocation, stands after them in the code and is not printed.

It prints the bytes after the addresses are filled in, so they are the bytes of the executable. It prints no names of machine
instructions: a disassembler does that, and the places tell it where to look.

## Where to look

| What | In `compiler/compiler/` |
|---|---|
| one system | `generators/windows_x64/`, `generators/linux_x64/` |
| the walk over functions and blocks | `generators/x64/emitter.spite` |
| the file format | `generators/windows_x64/portable_executable.spite`, `generators/linux_x64/executable_and_linkable_format.spite` |
| shared encoding, registers, vectors | `generators/x64/` |
| the files of a build | `outputs/outputs.spite` |
| a report written a piece at a time, so that no text holds all of it | `outputs/written_in_pieces.spite` |
| the texts | `printers/` |

---

Next: [development builds](development_builds.md), a program that starts at once and changes while it runs.
