# Name resolution

After reading, the compiler has trees full of names. Name resolution gives each of them its meaning: which class, which
attribute, which parameter it stands for.

```gdscript piece
var items = [Item("rope", 12)]
var total = items.sum_price()
```

`Item` is the class `Shop.Item`. The list holds `Item`s, so its class is `List<Item>`, and that class has to be made: there
is only a template of it. Now `sum_price` has an answer too, because `Item` has a `price`.

The result is the **model** (`model/`): every class of the program with its attributes and functions, each with its type.
Every later stage asks the model and never looks at a name again.

## A generic class is copied for each type

A file with a `generic $name` line is a template. Nothing of it is compiled as it stands. When a type `List<Integer>` or a
call `List<Integer>()` is found, the compiler makes a copy of the template in which `$element_type` is `Integer`, and calls
it `List_of_Integer`. You meet those names in the text of `--inspect=high-ir`.

The same types always give the same copy. A new copy has types of its own, which may ask for more copies: a
`List<List<Integer>>` asks for `List_of_List_of_Integer`, which asks for `List_of_Integer`. So the work is a queue, and it is
done when nothing new was asked for.

Classes are filled in the order they joined the queue, each once and never one inside another. The enums, unions and types
of a class are read when it joins, before any class is filled, so a type that names one never waits.

## Where a plain name is looked for

First in the class itself, then in each class around it from the nearest outwards, then in the library's class `Spite`,
then among the program's classes. A class beside yours is never searched: its enum is named through it, as `Game.Job`.

A type with two parts, `first.second`, is one of two things:

- `Spite.Access`: the first part is a class, so this is the class `Access` inside it.
- `member.class`, `$value_type.element_type`: the first part is a value or a type parameter, so this is something read from
  its type. For the type parameters of the library's collections it is `element_type` (`List`), and `key_type` and
  `value_type` (`Dictionary`).

An attribute with no written type takes the type of its default (`default_types.spite`). Two attributes whose defaults
read each other have none, and the error names the circle.

## Who decides a mistake

The resolver finds what a name reaches, or that it reaches nothing, and hands that to a rule in
`validators/name_resolution/`. The rule decides whether it is a mistake, and its words are there.

## Where to look

| What | In `compiler/compiler/name_resolution/` |
|---|---|
| the stage | `name_resolution.spite` |
| the queue and the copies of generic classes | `instances.spite` |
| a written type to a type of the model | `types.spite` |
| the declarations of a class into the model | `declared_names.spite`, `reading.spite` |
| the type of an attribute that has none written | `default_types.spite`, `inference.spite` |
| whose attribute a template's parameter is | `owners.spite` |
| the state they share | `resolution_state.spite` |

---

Next: [the high representation](high_representation.md), the program as values and calls.
