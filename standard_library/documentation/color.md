# `Color`

A colour is how much red, green and blue it has, and how solid it is. Usually you write one the way web pages do, as a text: a colour is a
[pseudo literal](../../documentation/values_and_types.md#pseudo-literals).

```gdscript title=tomato_color/tomato_color.spite entry
uses console = Console()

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

```gdscript title=sky_color/sky_color.spite entry
uses console = Console()

func SkyColor() {
    var sky: Color = "skyblue"
    var hexadecimal = sky.to_hexadecimal_string()
    var parts = sky.to_rgb_string()
    var hue = sky.to_hsl_string()
    console.print(hexadecimal, parts, hue)
    sky.alpha = 0.5
    console.print(sky)
    var known = sky.named_hex("tomato")
    var unknown = sky.named_hex("dragon")
    console.print(known, unknown.is_empty)
    var white: Color = "white"
    console.print(white.luminance)
}
```
```output
#87ceeb rgb(135, 206, 235) hsl(197.4, 71.4%, 72.5%)
#87ceeb80
#ff6347 true
1
```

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

```gdscript title=sunset_colors/sunset_colors.spite entry
uses console = Console()

func SunsetColors() {
    var red: Color = "red"
    var blue: Color = "blue"
    var violet = red.linear_interpolate(blue, 0.5)
    var darker = red.scaled(0.5)
    console.print(violet, darker)
    var glass: Color = "yellow"
    console.print(glass * red)
    var gray: Color = "gray"
    var light = gray.to_linear()
    var shown = light.to_standard_rgb()
    console.print(light.red < gray.red, shown)
}
```
```output
#800080 #800000
#ff0000
true #808080
```
