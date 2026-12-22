# `Easing`

Movement that starts and stops softly. Each function takes how much of the time has passed, from 0 to 1, and answers how much of the way is
done. There is one: `var easing = Easing()`.

```gdscript title=game_curves_basics/game_curves_basics.spite entry
var console = Console()
var easing = Easing()

func GameCurvesBasics() {
    var start = Vector2(0.0, 0.0)
    var first_handle = Vector2(0.5, 0.0)
    var second_handle = Vector2(0.5, 1.0)
    var end = Vector2(1.0, 1.0)
    var curve = CubicBezier(start, first_handle, second_handle, end)
    console.print("{curve.y_at_x(0.5)} {easing.smooth_step(0.25)} {easing.in_out_cubic(0.5)}")
    var noise = Noise(7)
    var sample = noise.gradient_2d(0.5, 0.5)
    console.print("{sample >= -1.5 and sample <= 1.5} {noise.gradient_2d(3.0, 4.0)}")
}
```
```output
0.5 0.15625 0.5
true 0
```

| Write | It moves |
|---|---|
| `easing.smooth_step(amount)`, `easing.smoother_step(amount)` | softly at both ends |
| `easing.in_quadratic(amount)`, `easing.in_cubic(amount)`, `easing.in_sine(amount)`, `easing.in_exponential(amount)` | slowly at first, then faster |
| `easing.out_quadratic(amount)`, `easing.out_cubic(amount)`, `easing.out_sine(amount)`, `easing.out_exponential(amount)` | fast at first, then slower |
| `easing.in_out_quadratic(amount)`, `easing.in_out_cubic(amount)`, `easing.in_out_sine(amount)` | slowly, fast, slowly |
| `easing.in_back(amount)` | a little backwards before it starts |
| `easing.out_back(amount)` | a little too far, and back |
| `easing.out_elastic(amount)` | too far and back several times, like a spring |
| `easing.out_bounce(amount)` | like a ball that is dropped |

Of the ones with the same description, sine is the gentlest, then quadratic, cubic and exponential.

Below 0 and above 1, the two smooth ones stay at the end. Most others go on, so keep `amount` between 0 and 1 yourself.

# `CubicBezier`

A curve between two points, bent by two handles, as drawing programs have it. `CubicBezier(start, first_handle, second_handle, end)` takes four
`Vector2`s.

| Write | You get |
|---|---|
| `curve.point_at(0.5)` | the point at that part of the curve. 0 is the start and 1 the end |
| `curve.y_at_x(0.5)` | how high the curve is at that x. This is what the curve of an animation needs. x has to grow along the whole curve |

The points stay readable and can be moved: `curve.start_x`, `curve.start_y`, `curve.first_handle_x`, `curve.first_handle_y`, `curve.second_handle_x`,
`curve.second_handle_y`, `curve.end_x` and `curve.end_y`.

# `Noise`

Random numbers that change smoothly from place to place, for hills, clouds and flames. `Noise(7)` always gives the same pattern, on every
machine. Another number gives another one, and `noise.seed` is the number.

| Write | You get |
|---|---|
| `noise.value_2d(x, y)`, `noise.value_3d(x, y, z)` | a number from 0 to 1. The quicker one, with visible squares |
| `noise.gradient_2d(x, y)`, `noise.gradient_3d(x, y, z)` | a number around 0. The natural-looking one. It is 0 at every whole x and y |
| `noise.interleaved_gradient(pixel_x, pixel_y)` | a number from 0 to 1 for a pixel, to hide the bands in a soft shade |

The pattern changes over a distance of about 1, so multiply a position to make it finer. A position beyond the range of an
[`Integer`](numbers.md) **stops the program**. For the third number, use the time, and the clouds move.
