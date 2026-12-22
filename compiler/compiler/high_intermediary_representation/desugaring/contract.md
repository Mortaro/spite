# desugaring

The typed desugar (D5050, D5140): what a form the user wrote is in plain Spite, where that plain form needs the types
of the copy being built. It runs at the builder's door, per built copy (a generic copy, a copy per argument type),
when the builder reaches the form, and answers new statements that are never placed in the file's tree, so two copies
never share them and nothing the printer or a fix writes can hold them (D5054). They are syntax-tree shapes only, so
they can be stored like a desugared file entry. Diagnostics about what the user wrote stay on the written form.


A node the desugar writes is marked `is_desugared` (a call, a literal, a text): the program did not write it, so the
builder builds a desugared literal as one the compiler made (it spends no literal step budget and notes no decimal
place, `../building/literals.spite`), and nothing that judges what the program wrote reads it.

## A fallback is an if that notes and returns

`fallbacks.spite`: each part of a `fallback` (each side of an `and`, the whole condition in the library) is
`if not part { Spite.Asserts().failed("<site>", <trace>)  return <default> }`. The site is the one `../building/crashes.spite`
names (kind, identity, place, owner, function) and what the fallback answers (`returned=nothing`, `null` or `empty`);
the trace is `--trace-fallbacks`. The library's fallbacks, and a walk copy's whose condition is decided false, note
nothing. The default is `null` for a `T?`, `0`, `0.0`, `false` or `""` for a number, `Boolean` or `String`, and the
answer type made with no arguments for a collection or a class whose constructors take none (the written answer type
as the call). Any other answer type has no plain default: the guard site is noted, the proof `guard_asserts` refuses
it, and the builder returns nothing there. The builder builds the condition and builds this branch with the ordinary
value builder (`../building/statements.spite`, `build_a_failure_branch`).

## A variadic call hands a list

`variadic_calls.spite`: a call of a function whose last parameter is variadic (`...words: List<String>`), the
function's own or through a function value, hands the arguments past the fixed ones as one list literal,
`shout("a", "b")` as `shout(["a", "b"])`, and the variadic parameter is an ordinary `List` parameter from there on:
nothing after the call's arguments knows it was variadic. The argument count is judged on the written call before. The list
has no line of its own, so it is made on the call's line and each value is fitted on its own.

## An argument cast is its plain call

`argument_casts.spite`: an argument that its parameter casts to text (`show(index)` with `show(text: String)` and an
`Integer` index) is the call `String(index)`, `String`'s conversion from the argument's class, marked as the compiler's, which the builder builds in its place
(`../building/arguments.spite`, the argument already built standing for itself, `Context.prebuilt_written`). The
written argument and its plain form are kept for the copy being built (`Context.plain_form_of`), so a rule that reads
call shapes reads the cast: the loop rule (`validators/high_intermediary_representation/template_walk`), asked once
the loop's body is built, sees `show(String(index))`, which does more than hand each number over, and leaves the
loop as written (mortaro/spite#966). A fix keeps writing the autocast (`show(index)`, D5054): the plain form is
never printed. An argument its parameter's class converts (`paint(text)` with `paint(color: Color)` and
`func Color(from: String): Color?`) is noted the same way as `Color(text)`, built by the fitting as before (its
literal and foreign-class checks stay there), so the loop rule sees that call too. Casts with no Spite spelling (a
whole number widened, a value into a union, a nullable narrowed) stay the high IR's `Conversion` nodes: those are the
plain form.
