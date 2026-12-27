# `Easing`

Movement that starts and stops softly. Each function takes how much of the time has passed, from 0 to 1, and answers how much of the way is
done. There is one: `uses easing = Easing()`.

```gdscript title=game_curves_basics/game_curves_basics.spite entry
uses console = Console()
uses easing = Easing()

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

```gdscript title=soft_starts/soft_starts.spite entry
uses console = Console()
uses easing = Easing()

func SoftStarts() {
    show("smoother step", easing.smoother_step)
    show("in sine", easing.in_sine)
    show("in quadratic", easing.in_quadratic)
    show("in cubic", easing.in_cubic)
    show("in exponential", easing.in_exponential)
    show("out sine", easing.out_sine)
    show("out quadratic", easing.out_quadratic)
    show("out cubic", easing.out_cubic)
    show("out exponential", easing.out_exponential)
    show("in out sine", easing.in_out_sine)
    show("in out quadratic", easing.in_out_quadratic)
    show("in back", easing.in_back)
    show("out back", easing.out_back)
    show("out elastic", easing.out_elastic)
    show("out bounce", easing.out_bounce)
}

func show(name: String, movement: Function<Float, Float>) {
    var early = movement(0.25)
    var late = movement(0.75)
    var end = movement(1.0)
    console.print("{name}: {rounded(early)} {rounded(late)} {rounded(end)}")
}

func rounded(amount: Float): Float {
    var hundredths = amount * 100.0
    return hundredths.rounded / 100.0
}
```
```output
smoother step: 0.1 0.9 1
in sine: 0.08 0.62 1
in quadratic: 0.06 0.56 1
in cubic: 0.02 0.42 1
in exponential: 0.01 0.18 1
out sine: 0.38 0.92 1
out quadratic: 0.44 0.94 1
out cubic: 0.58 0.98 1
out exponential: 0.82 0.99 1
in out sine: 0.15 0.85 1
in out quadratic: 0.13 0.88 1
in back: -0.06 0.18 1
out back: 0.82 1.06 1
out elastic: 0.91 1.01 1
out bounce: 0.47 0.97 1
```

# `CubicBezier`

A curve between two points, bent by two handles, as drawing programs have it. `CubicBezier(start, first_handle, second_handle, end)` takes four
`Vector2`s.

| Write | You get |
|---|---|
| `curve.point_at(0.5)` | the point at that part of the curve. 0 is the start and 1 the end |
| `curve.y_at_x(0.5)` | how high the curve is at that x. This is what the curve of an animation needs. x has to grow along the whole curve |

The points stay readable and can be moved: `curve.start_x`, `curve.start_y`, `curve.first_handle_x`, `curve.first_handle_y`, `curve.second_handle_x`,
`curve.second_handle_y`, `curve.end_x` and `curve.end_y`.

```gdscript title=bent_path/bent_path.spite entry
uses console = Console()

func BentPath() {
    var start = Vector2(0.0, 0.0)
    var first_handle = Vector2(0.0, 1.0)
    var second_handle = Vector2(1.0, 1.0)
    var end = Vector2(1.0, 0.0)
    var curve = CubicBezier(start, first_handle, second_handle, end)
    var middle = curve.point_at(0.5)
    var last = curve.point_at(1.0)
    console.print(middle, last)
    curve.end_x = 2.0
    var stretched = curve.point_at(1.0)
    console.print(stretched)
}
```
```output
(0.5, 0.75) (1, 0)
(2, 0)
```

# `Noise`

Random numbers that change smoothly from place to place, for hills, clouds and flames. `Noise(7)` always gives the same pattern, on every
machine. Another number gives another one, and `noise.seed` is the number.

| Write | You get |
|---|---|
| `noise.value_2d(x, y)`, `noise.value_3d(x, y, z)` | a number from -1 to 1. The quicker one, with visible squares |
| `noise.gradient_2d(x, y)`, `noise.gradient_3d(x, y, z)` | a number around 0. The natural-looking one. It is 0 at every whole x and y |
| `noise.interleaved_gradient(pixel_x, pixel_y)` | a number from 0 to 1 for a pixel, to hide the bands in a soft shade |

The pattern changes over a distance of about 1, so multiply a position to make it finer. A position beyond the range of an
[`Integer`](numbers.md) **stops the program**. For the third number, use the time, and the clouds move.

```gdscript title=cloudy_sky/cloudy_sky.spite entry
uses console = Console()

func CloudySky() {
    var noise = Noise(7)
    var cloud = noise.value_2d(0.3, 0.8)
    var later = noise.value_3d(0.3, 0.8, 0.1)
    var hill = noise.gradient_3d(1.0, 2.0, 3.0)
    var shade = noise.interleaved_gradient(3.0, 4.0)
    var is_in_reach = cloud.absolute <= 1.0 and later.absolute <= 1.0
    console.print(is_in_reach, shade >= 0.0 and shade <= 1.0, hill)
    var same = Noise(7).value_2d(0.3, 0.8)
    console.print(same == cloud, noise.seed)
}
```
```output
true true 0
true 7
```
