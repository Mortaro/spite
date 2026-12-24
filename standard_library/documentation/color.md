# `Color`

A colour is how much red, green and blue it has, and how solid it is. Usually you write one the way web pages do, as a text: a colour is a
[pseudo literal](../../documentation/values_and_types.md#pseudo-literals).

```gdscript title=tomato_color/tomato_color.spite entry
var console = Console()

func TomatoColor() {
    var tomato: Color = "tomato"
    var faded: Color = "hsl(210, 50%, 40%, 0.25)"
    console.print(tomato, faded, tomato.red)
    var typed = "#12"
    var wrong: Color? = typed
    console.print(wrong)
}
```
```output
#ff6347 #33669940 1
null
```

## Make one

| Write | You get |
|---|---|
| `var color: Color? = typed` | the colour a text names, or `null` if it doesn't name one |
| `Color(0.2, 0.5, 0.9, 1.0)` | the colour with this much red, green, blue and alpha |

It understands names such as `tomato`, `#rgb` and `#rrggbb`, both with alpha as well, `rgb()` and `hsl()`. A text that you write in the code is
checked while compiling, so it needs no `?`.

## Read and set it

`color.red`, `color.green`, `color.blue` and `color.alpha` go from 0 to 1. An alpha of 0 can't be seen, and one of 1 is solid. You may go
above 1, for a light. It is only cut off when the colour is written as a text.

| Write | You get |
|---|---|
| `"{color}"`, `color.to_hexadecimal_string()` | `#ff6347`, or `#ff634740` when it isn't solid |
| `color.to_rgb_string()` | `rgb(255, 99, 71)` |
| `color.to_hsl_string()` | the same as hue, saturation and lightness |
| `color.named_hex("tomato")` | `#ff6347` for a name, and an empty text for one that isn't a colour. It doesn't matter which colour you ask |
| `color.luminance` | how bright it looks, from 0 to 1. Ask it of a linear colour |

## Mix it

| Write | You get |
|---|---|
| `a.linear_interpolate(b, 0.5)` | the colour halfway from `a` to `b` |
| `a * b` | `a` as it looks through the coloured glass `b` |
| `color.scaled(0.5)` | half as bright, just as solid |
| `color.to_linear()` | the amounts of light in it |
| `color.to_standard_rgb()` | back again |
| `a == b` | whether all four numbers are the same |

Screens and web pages count in steps that look even to the eye, not in amounts of light. To add light up, as a shader does, use `to_linear()`
first and `to_standard_rgb()` at the end.
