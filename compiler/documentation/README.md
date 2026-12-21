# The Spite compiler

The Spite compiler, written in Spite. It writes Windows machine code directly: no C anywhere. The language is
taught in the [documentation](../../README.md) and specified by the programs of the
[specification](../../specification/README.md), which are also the compiler's tests; the classes every program has are
in the [standard library](../../standard_library/README.md).

## Build it

Clone the repository:

    gh repo clone mortaro/spite

Put a `spite.exe` and its `spite.functions` in `spite/compiler/.spite/`; that is the installed compiler. There is no
public release yet. Then

    bash spite/compiler/scripts/bootstrap.sh

builds the source with the installed compiler until two builds write the same bytes, and installs that compiler as
`spite/compiler/.spite/spite.exe`, keeping the one before it as `spite.exe.replaced<N>` (`architecture.md`, "How the
compiler is built"). Day to day the compiler builds itself, run in its program's folder, `compiler/compiler/` (the compiler builds the folder it runs in; `spite/` beside
it holds the compiler's settings, which `compiler/compiler.spite` loads with `load "../spite"`):

    cd spite/compiler/compiler
    ../.spite/spite.exe --release --build --executable-path=../.spite/spite_next.exe

The compiler carries every class it adds to a program inside its own executable (`architecture.md`), so a release
is `spite.exe` and its `.functions` file. Only Mortaro publishes one, with `scripts/release.sh` (D1761).

## Run it

    cd <program folder>
    spite
    spite --release --high-ir --low-ir

`spite` is this repository's `compiler/.spite/spite.exe`. A plain `spite` is the development build: it starts in seconds, swaps
in what you save and listens for lines of Spite (`spite --connect --command="..."`); `--release` makes the optimised
build, which the compiler's own build, the suite and every measurement use (D4700). Nothing is given by position: the compiler builds the folder it
runs in, and every value is a named setting. The executable goes to `<program>/.spite/build/<name>.exe`, and its exit code is what the entry constructor
answers. `--high-ir` and `--low-ir` also write the program's representations beside it, `<name>.high_ir.txt` and
`<name>.low_ir.txt`.

Every program has the standard library with no `load` line: the one `spite.exe` carries inside it (the
repository's `standard_library/`, preloaded when the compiler is built), or the folder `--standard-library-path=<folder>` names. There is no launcher:

    func ExitCode(): Integer {

## Test it

From the `specification/` folder:

    (cd runner && ../../compiler/.spite/spite.exe --release --build)
    runner/.spite/build/runner.exe
    runner/.spite/build/runner.exe --tests=tests/sum

## Read next

`architecture.md` (how it is put together), the [issues](https://github.com/mortaro/spite/issues) (what is left), `hot_reload.md`, and each folder's
`contract.md`.
