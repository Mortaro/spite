# desugaring

The typed desugar (D5050, D5140): what a form the user wrote is in plain Spite, where that plain form needs the types
of the copy being built. It runs at the builder's door, per built copy (a generic copy, a copy per argument type),
when the builder reaches the form, and answers new statements that are never placed in the file's tree, so two copies
never share them and nothing the printer or a fix writes can hold them (D5054). They are syntax-tree shapes only, so
they can be stored like a desugared file entry. Diagnostics about what the user wrote stay on the written form.

## A fallback is an if that notes and returns

`fallbacks.spite`: each part of a `fallback` (each side of an `and`, the whole condition in the library) is
`if not part { Spite.Asserts().failed("<site>", <trace>)  return <default> }`. The site is the one `crashes.spite`
names (kind, identity, place, owner, function) and what the fallback answers (`returned=nothing`, `null` or `empty`);
the trace is `--trace-fallbacks`. The library's fallbacks, and a walk copy's whose condition is decided false, note
nothing. The default is `null` for a `T?`, `0`, `0.0`, `false` or `""` for a number, `Boolean` or `String`, and the
answer type made with no arguments for a collection or a class whose constructors take none (the written answer type
as the call). Any other answer type has no plain default: the guard site is noted, the proof `guard_asserts` refuses
it, and the builder returns nothing there. The builder builds the condition and builds this branch with the ordinary
value builder (`building/statements.spite`, `build_a_failure_branch`).

## A variadic call hands a list

`variadic_calls.spite`: a call of a function whose last parameter is variadic (`...words: List<String>`), the
function's own or through a function value, hands the arguments past the fixed ones as one list literal,
`shout("a", "b")` as `shout(["a", "b"])`, and the variadic parameter is an ordinary `List` parameter from there on:
nothing after the call's arguments knows it was variadic. The argument count is judged on the written call before.
