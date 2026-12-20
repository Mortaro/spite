# desugaring

The typed desugar (D5050, D5140): what a form the user wrote is in plain Spite, where that plain form needs the types
of the copy being built. It runs at the builder's door, per built copy (a generic copy, a copy per argument type),
when the builder reaches the form, and answers new nodes that are never placed in the file's tree, so two copies
never share them and nothing the printer or a fix writes can hold them (D5054). They are syntax-tree shapes only, so
they can be stored like a desugared file entry. Diagnostics about what the user wrote stay on the written form.

## A variadic call hands a list

`variadic_calls.spite`: a call of a function whose last parameter is variadic (`...words: List<String>`), the
function's own or through a function value, hands the arguments past the fixed ones as one list literal,
`shout("a", "b")` as `shout(["a", "b"])`, and the variadic parameter is an ordinary `List` parameter from there on:
nothing after the call's arguments knows it was variadic. The argument count is judged on the written call before. The list
has no line of its own, so it is made on the call's line and each value is fitted on its own.
