# `Matrix4`

A `Matrix4` moves, turns and scales points, all at once, and it is what a graphics card wants. A new one, `Matrix4<Float>()`, changes nothing
until you set it.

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
    var inverse = model.inverse()
    crash inverse
    var back = inverse.transform_point(corner)
    console.print("{back} {model.translation_part()} {model.scale_part()}")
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

## Set it

| Write | It does |
|---|---|
| `matrix.set_transform(translation, rotation, scale)` | scales first, then turns, then moves |
| `matrix.translation = offset` | only moves |
| `matrix.rotation = rotation` | only turns, by a [`Quaternion`](#quaternion) |
| `matrix.scale = factor` | only scales, by a `Vector3` |
| `matrix.set_look_at(eye, target, up)` | sees the world from `eye`, looking at `target` |
| `matrix.set_perspective(field_of_view, aspect, near, far)` | makes distant things small. `field_of_view` is from top to bottom in radians, `aspect` the width divided by the height |
| `matrix.set_orthographic(left, right, bottom, top, near, far)` | shows distant things as large as near ones |
| `matrix.reset_to_identity()` | changes nothing again |
| `matrix.set_at(column, row, value)` | sets one number. **Stops the program** if there is no such place |

**Each of these starts over.** `matrix.scale = factor` after `matrix.translation = offset` only scales. To have both, use `set_transform` or
multiply two matrices.

The two projections are made for Vulkan: y points down, and the depth goes from 0 at `near` to 1 at `far`. A camera looks along its -z.

## Use it

| Write | You get |
|---|---|
| `matrix.transform_point(point)` | the point moved, turned and scaled |
| `matrix.transform_direction(direction)` | only turned and scaled, since a direction isn't anywhere |
| `matrix.project_point(point)` | the point on the screen, after a projection |
| `matrix.transform(vector)` | a `Vector4` multiplied by the matrix, as a graphics card does it |
| `a * b` | a matrix that does `b` first and then `a` |
| `matrix.inverse()` | a matrix that undoes it, or `null` if that can't be done, as after scaling by 0 |
| `matrix.transposed()` | the same with rows and columns exchanged |
| `matrix.determinant` | how much larger a volume becomes. 0 means that it can't be undone |
| `matrix.normal_matrix()` | the `Matrix3` that turns the directions in which surfaces face, or `null` if there is none |
| `matrix.translation_part()`, `matrix.rotation_part()`, `matrix.scale_part()` | what `set_transform` was given |
| `a == b` | whether all numbers are the same |

## The numbers in it

| | column 0 | column 1 | column 2 | column 3 |
|---|---|---|---|---|
| row 0 | `column_0_row_0` | `column_1_row_0` | `column_2_row_0` | `column_3_row_0` |
| row 1 | `column_0_row_1` | `column_1_row_1` | `column_2_row_1` | `column_3_row_1` |
| row 2 | `column_0_row_2` | `column_1_row_2` | `column_2_row_2` | `column_3_row_2` |
| row 3 | `column_0_row_3` | `column_1_row_3` | `column_2_row_3` | `column_3_row_3` |

The numbers of a column lie next to each other in memory, as graphics cards expect.

A `Float` becomes rough some kilometres away from zero. A large world takes `Matrix4<Double>()`:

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

# `Matrix3`

A smaller one that turns and scales but can't move anything: `Matrix3<Float>()`. Graphics cards want it for the directions in which surfaces
face ([`normal_matrix()`](#use-it)).

| Write | It does |
|---|---|
| `matrix.rotation = rotation` | turns by a [`Quaternion`](#quaternion) |
| `matrix.reset_to_identity()` | changes nothing again |

| Write | You get |
|---|---|
| `matrix.transform(vector)` | the `Vector3` turned and scaled |
| `a * b` | a matrix that does `b` first and then `a` |
| `matrix.inverse()` | a matrix that undoes it, or `null` if that can't be done |
| `matrix.transposed()`, `matrix.determinant` | as above |
| `a == b` | whether all numbers are the same |

| | column 0 | column 1 | column 2 |
|---|---|---|---|
| row 0 | `column_0_row_0` | `column_1_row_0` | `column_2_row_0` |
| row 1 | `column_0_row_1` | `column_1_row_1` | `column_2_row_1` |
| row 2 | `column_0_row_2` | `column_1_row_2` | `column_2_row_2` |

# `Quaternion`

A quaternion is a rotation in space. It doesn't suffer from the odd cases of three angles, and you can go smoothly from one to another. A new
one, `Quaternion<Float>()`, doesn't turn anything.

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

| Write | It does |
|---|---|
| `turn.set_axis_angle(axis, angle)` | turns around that direction, by radians |
| `turn.set_single_axis(1, angle)` | turns around x, y or z, which are 0, 1 and 2. Another number **stops the program** |
| `turn.set_euler(angles, 'xyz')` | turns around each axis by one part of a `Vector3`, in the order given: x first, then y, then z |
| `turn.set_rotation_columns(…)` | takes the rotation from the nine numbers of a matrix, column by column |
| `turn.set_parts(x, y, z, w)` | sets the four numbers themselves |
| `turn.reset_to_identity()` | doesn't turn anything again |

The orders, the values of `Quaternion.RotationOrder`, are `'xyz'`, `'xzy'`, `'yxz'`, `'yzx'`, `'zxy'` and `'zyx'`.

| Write | You get |
|---|---|
| `turn.rotate(vector)` | the vector turned |
| `a * b` | a rotation that does `b` first and then `a` |
| `a.spherical_interpolate(b, 0.5)` | the rotation halfway from `a` to `b`, with even speed, the shorter way around |
| `a.normalized_interpolate(b, 0.5)` | nearly the same and quicker. It is a little faster in the middle |
| `turn.inverse()` | the rotation back, or `null` if all four numbers are 0 |
| `turn.conjugate()` | the same for a rotation of length 1, and quicker |
| `turn.normalized()` | the same rotation with length 1. After many multiplications, use it now and then |
| `turn.length` | 1 for a proper rotation |
| `a.dot(b)` | near 1 or -1 when both turn nearly the same way |
| `turn.to_matrix()` | a `Matrix4` that turns the same way |
| `turn.x`, `turn.y`, `turn.z`, `turn.w` | its four numbers |
| `a == b` | whether these are the same |

Matrices and quaternions hold `Float` or `Double` and nothing else.
