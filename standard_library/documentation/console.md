# `Console`

The console is where your program writes to and where you type. There is one, so make it once with `var console = Console()`.

```gdscript title=greeting_line/greeting_line.spite entry
var console = Console()

func GreetingLine() {
    console.write('output', "", "What is your name? ")
    var name = console.read_line()
    if name.class == String {
        console.print("Hello,", name)
    } else {
        console.print("Nobody there.")
    }
}
```
```output
What is your name? Nobody there.
```

## Write

| Write | It does |
|---|---|
| `console.print(name, 3)` | writes the values with a space between them, then ends the line |
| `console.error("no such file")` | the same, to the stream for errors |
| `console.write('output', "", "name? ")` | writes the values and then only what you give as the second argument, here nothing. The first is the stream, a `Console.Stream`: `'output'` or `'error'` |
| `console.debug(player)` | writes a value the way you want it when you look for a mistake |

You can print everything that has a text: numbers, texts, dates, enum values, lists of these. For a class of your own, say how it is written
([values_and_types.md](../../documentation/values_and_types.md#a-hole-shows-a-value-through-stringfrom)), or use `debug`, which takes
anything and shows what is in it:

```gdscript title=shown_ship/ship.spite
var crew = ["Bo", "Cy"]
var name: String

func Ship(starting_name: String) {
    name = starting_name
}
```
```gdscript title=shown_ship/shown_ship.spite entry
var console = Console()

func ShownShip() {
    var ship = Ship("Gull")
    console.debug(ship, "1", 1)
}
```
```output
Ship { crew: ["Bo", "Cy"], name: "Gull" } "1" 1
```

A function value shows the name of its function, so a list holding `tell` shows `[tell]`.

A line is never mixed with one that another thread writes at the same time. You never have to push it out: it is there when the line
ends, before the program waits for input, and before it ends. A line ends with `\n` on every system. If nobody can receive it any
more, it is lost and the program goes on.

## Read

| Write | You get |
|---|---|
| `console.read_line()` | the next line that is typed, without its end. It waits for it. `null` when the input is over, and for a line that isn't text. On Windows a file or another program's output is also over at a byte 26 (Ctrl+Z), and Linux reads on |
| `console.is_a_terminal('output')` | whether that stream goes to a person's terminal. `false` for a file and for another program. Windows says `true` for `nul`, which throws everything away, and Linux `false` for `/dev/null` |

```gdscript title=no_terminal/no_terminal.spite entry
var console = Console()

func NoTerminal() {
    if not console.is_a_terminal('output') {
        console.print("this goes to a file or another program")
    }
    console.error("and this to the stream for errors")
}
```
```output
this goes to a file or another program
and this to the stream for errors
```

# `Console.Styled`

A value with a colour. `Console.Styled("careful", look)` is written like the value itself, but in that look.

```gdscript title=careful_step/careful_step.spite entry
var console = Console()

func CarefulStep() {
    var warning = Console.Look()
    warning.color = "#ff8000"
    warning.bold = true
    var word = Console.Styled("careful", warning)
    console.print("be", word, "here")
}
```
```output
be careful here
```

Only a terminal gets the look. A file or another program gets the plain text, as here.

`styled.value` is the value and `styled.look` its look. The value can be a `Styled` too. It then keeps the look around it and changes only
what its own look sets.

```gdscript title=nested_look/nested_look.spite entry
var console = Console()

func NestedLook() {
    var underlined = Console.Look()
    underlined.underline = true
    var red = Console.Look()
    red.background = "red"
    var inner = Console.Styled("very", underlined)
    var outer = Console.Styled(inner, red)
    console.print(outer, inner.value, outer.look.bold, inner.look.underline)
}
```
```output
very very false true
```

# `Console.Look`

`Console.Look()` changes nothing until you set something.

| Attribute | At first | What it does |
|---|---|---|
| `look.color` | `null` | the [colour](color.md) of the letters |
| `look.background` | `null` | the colour behind them |
| `look.bold` | `false` | makes them thick |
| `look.underline` | `false` | draws a line under them |
