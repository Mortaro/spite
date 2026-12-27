# `Matrix4`

A `Matrix4` moves, turns and scales points, all at once, and it is what a graphics card wants. A new one, `Matrix4<Float>()`, changes nothing
until you set it.

```gdscript title=game_matrices_basics/game_matrices_basics.spite entry
uses console = Console()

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

```gdscript title=set_matrices/set_matrices.spite entry
uses console = Console()

var corner = Vector3(1.0, 0.0, 0.0)

func SetMatrices() {
    var matrix = Matrix4<Float>()
    var factor = Vector3(3.0, 3.0, 3.0)
    matrix.scale = factor
    show("three times as large", matrix)
    var turn = Quaternion<Float>()
    turn.set_single_axis(2, 1.0)
    matrix.rotation = turn
    show("turned a little", matrix)
    matrix.reset_to_identity()
    matrix.set_at(3, 1, 5.0)
    show("five up", matrix)
    look_from_behind()
}

func look_from_behind() {
    var camera = Matrix4<Float>()
    var eye = Vector3(0.0, 0.0, 5.0)
    var target = Vector3(0.0, 0.0, 0.0)
    var up = Vector3(0.0, 1.0, 0.0)
    camera.set_look_at(eye, target, up)
    show("seen by a camera", camera)
    var projection = Matrix4<Float>()
    projection.set_perspective(1.0, 1.0, 1.0, 11.0)
    var at_the_end = Vector3(0.0, 0.0, -11.0)
    var projected = projection.project_point(at_the_end)
    console.print("as far as it sees:", projected)
}

func show(what: String, matrix: Matrix4<Float>) {
    var placed = matrix.transform_point(corner)
    console.print("{what}: {placed}")
}
```
```output
three times as large: (3, 0, 0)
turned a little: (0.5403023, 0.841471, 0)
five up: (1, 5, 0)
seen by a camera: (1, 0, -5)
as far as it sees: (0, 0, 1)
```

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

```gdscript title=used_matrices/used_matrices.spite entry
uses console = Console()

func UsedMatrices() {
    var moving = Matrix4<Float>()
    var offset = Vector3(1.0, 2.0, 3.0)
    moving.translation = offset
    var growing = Matrix4<Float>()
    var factor = Vector3(2.0, 2.0, 2.0)
    growing.scale = factor
    var both = moving * growing
    var corner = Vector4(1.0, 1.0, 1.0, 1.0)
    var placed = both.transform(corner)
    console.print(placed, both == growing * moving)
    var flipped = both.transposed()
    console.print(both.column_3_row_0, flipped.column_0_row_3)
    var facing = both.normal_matrix()
    crash facing
    var rotation = both.rotation_part()
    console.print(facing.column_0_row_0, rotation)
    var flat = Matrix4<Float>()
    var nothing = Vector3(1.0, 1.0, 0.0)
    flat.scale = nothing
    var undone = flat.inverse()
    if undone == null {
        console.print("a flat world can't be undone")
    }
}
```
```output
(3, 4, 5, 1) false
1 1
0.5 (0, 0, 0, 1)
a flat world can't be undone
```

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
uses console = Console()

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

```gdscript title=turned_surface/turned_surface.spite entry
uses console = Console()

func TurnedSurface() {
    var turn = Quaternion<Float>()
    var pi = Float.Pi()
    turn.set_single_axis(2, pi)
    var matrix = Matrix3<Float>()
    matrix.rotation = turn
    var facing = Vector3(0.0, 0.0, 1.0)
    var turned = matrix.transform(facing)
    var twice = matrix * matrix
    console.print(turned, matrix.determinant, twice.determinant)
    var back = matrix.inverse()
    crash back
    var flipped = matrix.transposed()
    console.print(back == flipped)
    matrix.reset_to_identity()
    console.print(matrix.column_0_row_0, matrix.column_1_row_0)
}
```
```output
(0, 0, 1) 1 1
true
1 0
```

# `Quaternion`

A quaternion is a rotation in space. It doesn't suffer from the odd cases of three angles, and you can go smoothly from one to another. A new
one, `Quaternion<Float>()`, doesn't turn anything.

```gdscript title=game_rotations_basics/game_rotations_basics.spite entry
uses console = Console()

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

```gdscript title=turned_ship/turned_ship.spite entry
uses console = Console()

func TurnedShip() {
    var turn = Quaternion<Float>()
    var pi = Float.Pi()
    var angles = Vector3(0.0, 0.0, pi)
    turn.set_euler(angles, 'xyz')
    var bow = Vector3(1.0, 0.0, 0.0)
    show("half a turn", turn, bow)
    var back = turn.conjugate()
    show("and back", back * turn, bow)
    var matrix = turn.to_matrix()
    var by_matrix = matrix.transform_direction(bow)
    console.print("the matrix turns it to", by_matrix.x)
    var copied = Quaternion<Float>()
    copied.set_rotation_columns(-1.0, 0.0, 0.0, 0.0, -1.0, 0.0, 0.0, 0.0, 1.0)
    show("from nine numbers", copied, bow)
    turn.set_parts(0.0, 0.0, 0.0, 2.0)
    var proper = turn.normalized()
    var likeness = turn.dot(proper)
    console.print(turn.length, proper.length, proper.z, proper.w, likeness)
    halfway()
}

func halfway() {
    var still = Quaternion<Float>()
    var turn = Quaternion<Float>()
    turn.set_single_axis(1, 1.0)
    var middle = still.normalized_interpolate(turn, 0.5)
    var exact = still.spherical_interpolate(turn, 0.5)
    var is_near = middle.dot(exact) > 0.999
    turn.reset_to_identity()
    console.print(is_near, turn == still)
}

func show(what: String, turn: Quaternion<Float>, bow: Vector3<Float>) {
    var turned = turn.rotate(bow)
    console.print("{what}: {turned.x.rounded}")
}
```
```output
half a turn: -1
and back: 1
the matrix turns it to -1
from nine numbers: -1
2 1 0 1 2
true true
```
