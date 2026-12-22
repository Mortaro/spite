# Game maths

```gdscript
var position = Vector3(0.0, 1.5, 0.0)
var velocity = Vector3(2.0, 0.0, 0.0)
position = position + velocity.scaled(delta)
```

This page is about the classes that a game or anything with 3D graphics needs: vectors, matrices, rotations, angles, boxes and rays, colours, curves and
random numbers. They are ordinary classes, written in Spite and part of the standard library. A program that doesn't use them carries nothing of them.

## Vectors

`Vector2`, `Vector3` and `Vector4` have the parts `x`, `y`, `z` and `w`. The operators work part by part and make a new vector:

```gdscript title=game_vectors_basics/game_vectors_basics.spite entry
var console = Console()

func GameVectorsBasics() {
    var position = Vector3(1.0, 2.0, 2.0)
    var velocity = Vector3(0.5, 0.0, -1.0)
    var moved = velocity.scaled(2.0)
    var next = position + moved
    console.print("{next} {position.length} {position.normalized}")
    var up = Vector3(0.0, 1.0, 0.0)
    console.print("{position.dot(up)} {position.cross(up)} {position.distance_to(next)}")
    console.print("{position.linear_interpolate(next, 0.5)} {next.minimum(position)} {velocity.absolute}")
}
```
```output
(2, 2, 0) 3 (0.33333334, 0.6666667, 0.6666667)
2 (-2, 0, 1) 2.236068
(1.5, 2, 1) (1, 2, 0) (0.5, 0, 1)
```

| To | Write |
|---|---|
| add, subtract, multiply, divide, negate | `+`, `-`, `*`, `/`, `-vector` |
| scale by a number | `scaled(factor)` |
| measure | `length`, `length_squared`, `distance_squared_to(other)` |
| make it one long | `normalized`. The zero vector stays zero |
| multiply | `dot(other)`, `cross(other)`. For a `Vector2`, `cross` is a number |
| blend | `linear_interpolate(target, amount)`: 0 is this one, 1 is the target, and beyond that it goes on |
| turn a `Vector2` | `rotated(angle)`, `perpendicular()`, both counterclockwise |
| find the nearest point of a line | `point.closest_point_on_segment(start, end)` |
| compare part by part | `minimum(other)`, `maximum(other)` |
| take a part by its number | `position[1]` is `y`, a `T?` |
| find the largest or smallest part of a `Vector3` | `largest_component()`, `smallest_component()` |

A vector takes the kind of number that you make it with. `Vector2(5, 1)` holds `Integer`s, so for a grid you need no other class:

```gdscript title=game_grid_vectors/game_grid_vectors.spite entry
var console = Console()

func GameGridVectors() {
    var step = Vector2(5, 1)
    var diagonal = Vector2(1, 1)
    var direction = step.normalized
    var step_length = step.length
    var diagonal_length = diagonal.length
    var diagonal_squared = diagonal.length_squared
    console.print(direction, step_length, diagonal_length, diagonal_squared)
    var precise = Vector3<Double>(1.0, 2.0, 2.0)
    var unit = precise.normalized
    console.print(unit)
}
```
```output
(1, 0) 5 1 2
(0.3333333333333333, 0.6666666666666666, 0.6666666666666666)
```

With whole numbers, `length` is cut off to a whole number. Compare `length_squared`, which is exact.

To name the type, write `Vector3<Float>`.

## Matrices

`Matrix4<Float>()` changes nothing until you set it:

```gdscript title=game_matrices_basics/game_matrices_basics.spite entry
var console = Console()

func GameMatricesBasics() {
    var model = Matrix4<Float>()
    var place = Vector3(1.0, 2.0, 3.0)
    var turn = Quaternion<Float>()
    var size = Vector3(2.0, 2.0, 2.0)
    model.set_transform(place, turn, size)
    var corner = Vector3(1.0, 1.0, 1.0)
    console.print("{model.transform_point(corner)} {model.transform_direction(corner)} {model.determinant}")
    var inverse = model.inverse
    crash inverse
    var back = inverse.transform_point(corner)
    console.print("{back} {model.translation_part} {model.scale_part}")
    var projection = Matrix4<Float>()
    projection.set_orthographic(-2.0, 2.0, -1.0, 1.0, 1.0, 3.0)
    var seen = Vector3(2.0, 1.0, -1.0)
    var projected = projection.project_point(seen)
    console.print(projected)
}
```
```output
(3, 4, 5) (2, 2, 2) 8
(0, -0.5, -1) (1, 2, 3) (2, 2, 2)
(1, -1, 0)
```

| To set | Write |
|---|---|
| one part of a transform | `matrix.translation = offset`, `matrix.scale = factor`, `matrix.rotation = rotation` |
| all three | `set_transform(translation, rotation, scale)`. Scaling comes first, then the rotation, then the translation |
| a camera | `set_look_at(eye, target, up)`. It looks along its own -z |
| a projection | `set_perspective(field_of_view, aspect, near, far)`, `set_orthographic(left, right, bottom, top, near, far)` |
| nothing | `set_identity()` |
| one number | `set_at(column, row, value)` |

| To use it | Write |
|---|---|
| on a point | `transform_point(point)`, `project_point(point)`, which also divides by `w` |
| on a `Vector4` | `transform(vector)` |
| after another one | `a * b` does `b` first, then `a` |
| backwards | `inverse`, which is `null` when there is none |
| for normals | `normal_matrix`, a `Matrix3?` |
| to take it apart | `translation_part`, `rotation_part`, `scale_part` |
| rows for columns | `transposed` |

- The parts are named `column_0_row_0` to `column_3_row_3`, and those of a column are next to each other in memory, as graphics cards expect.
- `field_of_view` is the vertical angle in radians.
- A projection is made for Vulkan: y points down, and the depth goes from 0 at `near` to 1 at `far`.

Matrices and rotations are for `Float` or `Double`. A world so large that a `Float` gets rough takes `Double`:

```gdscript title=double_precision/double_precision.spite entry
var console = Console()

func DoublePrecision() {
    var world = Matrix4<Double>()
    var far_away = Vector3<Double>(1000000.0, 0.0, 0.0)
    world.translation = far_away
    var millimetre = Vector3<Double>(0.001, 0.0, 0.0)
    var placed = world.transform_point(millimetre)
    var kept = placed.x - 1000000.0
    console.print("kept {kept > 0.0009 and kept < 0.0011}")
}
```
```output
kept true
```

## Angles

An angle is `Radians` or `Degrees`, so nobody has to guess what a number means. Each is converted to the other when needed:

```gdscript title=game_angles/game_angles.spite entry
var console = Console()

func GameAngles() {
    var right = Degrees(90.0)
    var turned: Radians? = right
    crash turned
    var flat = Degrees(0.0)
    var level = flat.cosine
    console.print("{turned} {level}")
    var ratio = 1.0
    var arc = ratio.arc_tangent
    var arc_degrees: Degrees? = arc
    crash arc_degrees
    var slope_degrees = Degrees(30.0)
    var slope: Radians? = slope_degrees
    crash slope
    var height = height_of(slope, 2.0)
    console.print("{arc_degrees} {height}")
}

func height_of(angle: Radians, length: Float): Float {
    var sine = angle.sine
    return sine * length
}
```
```output
1.5707964 1
45 1
```

- `sine`, `cosine` and `tangent` belong to the angle.
- A `Float` has `arc_sine`, `arc_cosine`, `arc_tangent` and `rise.arc_tangent_over(run)`, which make `Radians`.
- Angles of one kind can be added, scaled and compared. `angle.amount` is the number.
- Vectors, matrices and rotations take plain numbers, always in radians. Pass `angle.amount`.

## Rotations

A `Quaternion<Float>()` doesn't turn anything until you set it:

```gdscript title=game_rotations_basics/game_rotations_basics.spite entry
var console = Console()

func GameRotationsBasics() {
    var turn = Quaternion<Float>()
    var axis = Vector3(0.0, 0.0, 1.0)
    var quarter_turn = Float.Pi() * 0.5
    turn.set_axis_angle(axis, quarter_turn)
    var along = Vector3(1.0, 0.0, 0.0)
    var turned = turn.rotate(along)
    console.print("{turned.x.absolute < 0.001} {turned.y > 0.999}")
    var still = Quaternion<Float>()
    var halfway = still.spherical_interpolate(turn, 0.5)
    var diagonal = halfway.rotate(along)
    console.print("{diagonal.x > 0.707} {diagonal.y > 0.707} {still}")
}
```
```output
true true
true true (0, 0, 0, 1)
```

| To | Write |
|---|---|
| set it | `set_axis_angle(axis, angle)`, `set_euler(angles, order)`, `set_parts(x, y, z, w)`, `set_identity()` |
| turn a vector | `rotate(vector)` |
| put two together | `a * b` turns by `b` first, then by `a` |
| blend | `spherical_interpolate(target, amount)`, or the quicker `normalized_interpolate(target, amount)`. Both take the shorter way |
| turn back | `inverse`, `conjugate` |
| make a matrix | `to_matrix()` |

The order for `set_euler` is `'xyz'` for x first, then y, then z, and so on for the other five.

## Boxes, frustums and rays

With these you find out what a camera sees and what the mouse points at:

```gdscript title=game_picking_basics/game_picking_basics.spite entry
var console = Console()

func GamePickingBasics() {
    var low = Vector3(-1.0, -1.0, -1.0)
    var high = Vector3(1.0, 1.0, 1.0)
    var box = AxisAlignedBox(low, high)
    var origin = Vector3(0.0, 0.0, 5.0)
    var forward = Vector3(0.0, 0.0, -1.0)
    var ray = Ray(origin, forward)
    var hit = ray.hit_box(box)
    if hit {
        console.print("hit {hit.along} away, at {ray.point_at(hit.along)}, facing {hit.normal}")
    }
    var backward = Vector3(0.0, 0.0, 1.0)
    var away = Ray(origin, backward)
    var missed = away.hit_box(box)
    if missed {
        console.print("hit behind")
    } else {
        console.print("nothing behind")
    }
}
```
```output
hit 4 away, at (0, 0, 1), facing (0, 0, 1)
nothing behind
```

**`AxisAlignedBox(lowest, highest)`** is a box that isn't turned. It has `contains(point)`, `intersects(other)`, `united(other)`, `including(point)`,
`expanded(margin)`, `closest_point(point)`, `center`, `size`, and `transformed(matrix)`, the box around the turned one. `AxisAlignedBox.Empty()` holds
nothing, so you can start from it and add points. A list of points can be converted to the box around them.

**`Plane()`** is set with `set_point_normal(point, normal)`. `signed_distance_to(point)` says how far in front of it a point is, or behind it when
negative. A new one is the floor, facing up.

**`Frustum()`** is what a camera sees. Set `frustum.from_view_projection = matrix`, then ask `contains_point`, `intersects_sphere(center, radius)` or
`intersects_box(box)`. It may keep a box that is just outside of a corner, but it never drops one that can be seen.

**`Ray(origin, direction)`** has a function for each thing it may hit:

- `hit_plane(plane)` and `hit_triangle(first, second, third)` return how far away the hit is.
- `hit_box(box)` and `hit_sphere(center, radius)` return a `RayHit` with `along`, the distance, and `normal`, which way the surface faces there.
- All of them are `null` when the ray misses.
- `point_at(distance)` is the point there. The distance is counted in lengths of `direction`.

These four use `Float`.

## Colours

A `Color` has `red`, `green`, `blue` and `alpha`, from 0 to 1. Usually you write it as text, the way the web does:

```gdscript
var console = Console()

func GameColorsBasics() {
    var tomato: Color = "tomato"
    console.print("{tomato} {tomato.to_rgb_string()} {tomato.to_hsl_string()}")
    var faded: Color = "hsl(210, 50%, 40%, 0.25)"
    console.print("{faded} {faded.to_rgb_string()}")
    var written = "#12"
    var wrong: Color? = written
    if wrong {
        console.print("read")
    } else {
        console.print("not a colour")
    }
    var linear = tomato.to_linear()
    var back = linear.to_standard_rgb()
    console.print("{linear} back to {back}")
}
```

- It reads names such as `tomato`, `#rgb`, `#rrggbb`, both also with alpha, `rgb()` and `hsl()`. Any other text is `null`.
- As text it is `#ff6347`, or `#ff634740` when it isn't solid. There are also `to_rgb_string()` and `to_hsl_string()`.
- `to_linear()` turns what a colour picker shows into light that can be added up, as a shader needs it. `to_standard_rgb()` goes back.
- `scaled(factor)` makes it brighter or darker, `a * b` tints, `linear_interpolate` blends, and `luminance()` is how bright it looks.
- `named_hex("tomato")` is `#ff6347`, and `""` for a name that isn't a colour.
- Values below 0 or above 1 are kept as they are, and cut off when it is written as text.
- `Color(0.2, 0.5, 0.9, 1.0)` makes one from numbers. All four are needed.

## Curves, easing and noise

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

- **`CubicBezier(start, first_handle, second_handle, end)`** is a curve through two points with two handles. `point_at(amount)` walks along it.
  `y_at_x(x)` is its height at `x`, as in the curve of an animation.
- **`Easing()`** has the usual curves to start and stop softly, each for an amount from 0 to 1: `smooth_step`, `smoother_step`, `in_quadratic`,
  `out_quadratic`, `in_out_quadratic`, the same for `cubic` and `sine`, `in_exponential`, `out_exponential`, `in_back`, `out_back`, `out_elastic` and
  `out_bounce`. The two `smooth` ones hold an amount outside of 0 to 1 at the nearest end, and the others go on beyond it.
- **`Noise(seed)`** makes smooth random patterns, for clouds or hills: `value_2d`, `value_3d`, and the finer `gradient_2d` and `gradient_3d`. The same
  seed gives the same pattern everywhere. `interleaved_gradient(pixel_x, pixel_y)` is for dithering.

## Half precision

Graphics cards often take numbers of 16 bits. `value.to_half_precision()` makes one from a `Float`, and `bits.half_precision_to_float()` goes back:

```gdscript title=half_precision_basics/half_precision_basics.spite entry
var console = Console()

func HalfPrecisionBasics() {
    var tenth = 0.1
    var packed = tenth.to_half_precision()
    var unpacked = packed.half_precision_to_float()
    var huge = 100000.0
    var one = 1.0
    console.print("{packed} {unpacked} {huge.to_half_precision()} {one.bits}")
}
```
```output
11878 0.099975586 31744 1065353216
```

The largest is 65504. Anything above becomes infinity.

## Random numbers

`Random(seed)` rolls the dice of a game. The same seed gives the same numbers, on every machine and in every version of Spite. So a level looks the same
each time, and a replay plays back:

```gdscript title=game_random_basics/game_random_basics.spite entry
var console = Console()

func GameRandomBasics() {
    var dice = Random(42)
    var side = dice.integer_between(1, 6)
    var shade = dice.float_between(0.1, 0.95)
    var hit = dice.chance(0.25)
    console.print("{side} {shade} {hit}")
    var crates = ["wood", "iron", "gold"]
    var last = crates.count - 1
    var place = dice.integer_between(0, last)
    var weights = [1.0, 0.0, 3.0]
    var heavy = dice.weighted_index(weights)
    var count = crates.count
    var two = dice.distinct_indices(2, count)
    var shuffled = dice.order(count)
    console.print("{crates[place]} {heavy} {two} {shuffled}")
    var saved = dice.state
    var next = dice.float()
    dice.state = saved
    var again = dice.float()
    var target = dice.child()
    var flash = Random.Unpredictable()
    console.print("{next == again} {dice.seed} {target.seed != flash.seed}")
}
```
```output
1 0.42213318 false
gold 2 [0, 1] [0, 1, 2]
true 42 true
```

| To get | Write |
|---|---|
| a number | `float()` from 0 up to 1, `float_between(low, high)`, `integer_between(low, high)` with both ends included |
| yes or no | `chance(probability)` |
| a number near another | `normal(mean, deviation)` |
| an item of a list | `random_list_item(items)`: `null` for an empty list |
| a place in a list | `weighted_index(weights)`, `distinct_indices(count, total)`, `order(count)` for all of them shuffled |
| a direction or a point | `direction_2d()`, `direction_3d()`, `point_in_circle(radius)`, `point_in_sphere(radius)` |
| a rotation | `rotation()` |
| a second generator | `child()`, so that one part of the game doesn't change the numbers of another |

- `Random.Unpredictable()` starts differently each time.
- `state` can be saved with a game and set again. Writing `seed` starts over.
- It isn't for passwords or keys, since its numbers can be worked out. Use
  [`Cryptography.SecureRandom`](standard_library.md#bytes-base64-compression-hashes-and-passwords) for those.

### A bag draws each item once

`Random.Bag` gives out every item once, in a random order, and then starts again. Nothing comes twice in a row and nothing is missing for long:

```gdscript title=game_random_bag/game_random_bag.spite entry
var console = Console()

func GameRandomBag() {
    var pieces = Random.Bag<String>()
    pieces.items = ["I", "O", "T", "S", "Z", "J", "L"]
    pieces.random = Random(7)
    var first = pieces.draw()
    var second = pieces.draw()
    console.print("{first} {second} {pieces.left}")
}
```
```output
I S 5
```

## What they cost

Each result is a new object, and in most code that costs nothing. An object that stays in its function is kept in registers or on the stack, so
`position = position + velocity.scaled(delta)` in a loop asks for no memory
([optimizations.md](optimizations.md#objects-that-never-leave-their-function-live-in-registers-or-the-frame)). One that you store in an attribute or a list is an
object like any other.

---

Next: [Foreign libraries and operating systems](foreign_libraries.md), calling C libraries and reaching the operating system.
