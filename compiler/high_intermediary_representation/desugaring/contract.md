# desugaring

The typed desugar (D5050, D5140): what a form the user wrote is in plain Spite, where that plain form needs the types
of the copy being built. It runs at the builder's door, per built copy (a generic copy, a copy per argument type),
when the builder reaches the form, and answers new nodes that are never placed in the file's tree, so two copies
never share them and nothing the printer or a fix writes can hold them (D5054). They are syntax-tree shapes only, so
they can be stored like a desugared file entry. Diagnostics about what the user wrote stay on the written form.

## An argument cast is its plain call

`argument_casts.spite`: an argument that its parameter casts to text (`show(index)` with `show(text: String)` and an
`Integer` index) is the call `index.to_string()`, marked as the compiler's, which the builder builds in its place
(`building/arguments.spite`, the argument already built standing for itself, `Context.prebuilt_written`). The
written argument and its plain form are kept for the copy being built (`Context.plain_form_of`), so a rule that reads
call shapes reads the cast: the loop rule (`validators/high_intermediary_representation/template_walk`), asked once
the loop's body is built, sees `show(index.to_string())`, which does more than hand each number over, and leaves the
loop as written (spite_compiler#966). A fix keeps writing the autocast (`show(index)`, D5054): the plain form is
never printed. An argument its parameter's class converts (`paint(text)` with `paint(color: Color)` and
`func Color(from: String): Color?`) is noted the same way as `Color(text)`, built by the fitting as before (its
literal and foreign-class checks stay there), so the loop rule sees that call too. Casts with no Spite spelling (a
whole number widened, a value into a union, a nullable narrowed) stay the high IR's `Conversion` nodes: those are the
plain form.
