# `Vector2`, `Vector3`, `Vector4`

A vector is a point in space or a direction with a length: two, three or four numbers that belong together. `+`, `*` and the rest work on
each part.

```gdscript title=game_vectors_basics/game_vectors_basics.spite entry
uses console = Console()

func GameVectorsBasics() {
    var position = Vector3(1.0, 2.0, 2.0)
    var velocity = Vector3(0.5, 0.0, -1.0)
    var moved = velocity.scaled(2.0)
    var next = position + moved
    console.print("{next} {position.length} {position.normalized()}")
    var up = Vector3(0.0, 1.0, 0.0)
    console.print("{position.dot(up)} {position.cross(up)} {position.distance_to(next)}")
    console.print("{position.linear_interpolate(next, 0.5)} {next.minimum(position)} {velocity.absolute()}")
}
```
```output
(2, 2, 0) 3 (0.33333334, 0.6666667, 0.6666667)
2 (-2, 0, 1) 2.236068
(1.5, 2, 1) (1, 2, 0) (0.5, 0, 1)
```

Make one with its parts, `Vector3(0.0, 1.5, 0.0)`, and read or set `position.x`, `position.y`, `position.z` and, for a `Vector4`,
`position.w`.

Every result is a new vector. In a loop that costs nothing, as long as you don't keep all of them.

## Calculate

| Write | You get |
|---|---|
| `a + b`, `a - b`, `a * b`, `a / b` | part by part: the first with the first, the second with the second |
| `-a`, `a.negated` | the opposite direction |
| `a.scaled(2.0)` | twice as long |
| `a.normalized()` | the same direction with length 1. A vector of zeros stays as it is |
| `a.linear_interpolate(b, 0.5)` | the point halfway from `a` to `b`. 0 is `a`, 1 is `b`, and beyond that it goes on |
| `a.minimum(b)`, `a.maximum(b)` | the smaller one of each part, the larger one of each part |
| `a.absolute()` | each part without its sign |
| `a == b` | whether all parts are the same |

```gdscript title=two_steps/two_steps.spite entry
uses console = Console()

func TwoSteps() {
    var step = Vector2(3.0, -4.0)
    var other = Vector2(1.0, 2.0)
    console.print(step + other, step - other, step * other, step / other)
    var lowest = step.minimum(other)
    var highest = step.maximum(other)
    console.print(-step, step.negated == -step, lowest, highest)
}
```
```output
(4, -2) (2, -6) (3, -8) (3, -2)
(-3, 4) true (1, -4) (3, 2)
```

## Measure

| Write | You get |
|---|---|
| `a.length` | how long it is |
| `a.distance_to(b)` | how far it is from point to point |
| `a.length_squared`, `a.distance_squared_to(b)` | the same before the square root. Enough to find out which is longer, and quicker |
| `a.dot(b)` | above 0 when both point roughly the same way, 0 at a right angle, below 0 when they point apart |

```gdscript title=nearest_door/nearest_door.spite entry
uses console = Console()

func NearestDoor() {
    var player = Vector2(0.0, 0.0)
    var front = Vector2(3.0, 4.0)
    var back = Vector2(-6.0, 0.0)
    var is_nearer = player.distance_squared_to(front) < player.distance_squared_to(back)
    var distance = player.distance_to(front)
    console.print(is_nearer, distance, front.length_squared)
    var angle = front.dot(back)
    console.print("behind each other:", angle < 0.0)
}
```
```output
true 5 25
behind each other: true
```

## Only on some of them

| Write | On | You get |
|---|---|---|
| `a.cross(b)` | `Vector3` | a vector that stands at a right angle on both |
| `a.cross(b)` | `Vector2` | a number: above 0 when `b` lies counterclockwise from `a`, below 0 when clockwise |
| `a.perpendicular()` | `Vector2` | the same turned a quarter counterclockwise |
| `a.rotated(angle)` | `Vector2` | the same turned counterclockwise by that many radians |
| `point.closest_point_on_segment(start, end)` | `Vector2`, `Vector3` | the point nearest to `point` on the line from `start` to `end` |
| `a.largest_component`, `a.smallest_component` | `Vector3` | its largest and its smallest part |
| `a[1]` | `Vector3` | a part by its number, here `y`. `null` for any other number than 0, 1 and 2 |

*Counterclockwise* is for y pointing up. On a screen, where y points down, it is the other way around.

```gdscript title=turned_arrow/turned_arrow.spite entry
uses console = Console()

func TurnedArrow() {
    var arrow = Vector2(2.0, 1.0)
    var up = arrow.perpendicular()
    var pi = Float.Pi()
    var half_turn = arrow.rotated(pi).x.rounded
    var side = arrow.cross(up)
    console.print(up, half_turn, side)
    var wall_end = Vector2(4.0, 0.0)
    var ball = Vector2(3.0, 2.0)
    var origin = Vector2(0.0, 0.0)
    var touched = ball.closest_point_on_segment(origin, wall_end)
    console.print(touched)
    var size = Vector3(2.0, 5.0, 1.0)
    console.print(size.largest_component, size.smallest_component, size[1], size[3])
}
```
```output
(-1, 2) -2 5
(3, 0)
5 1 5 null
```

## Which numbers it holds

It takes the kind you make it with. `Vector2(5, 1)` holds `Integer`s, which is right for the squares of a board. To name the type, write
`Vector3<Float>`, and for large worlds `Vector3<Double>(1.0, 2.0, 2.0)`.

```gdscript title=game_grid_vectors/game_grid_vectors.spite entry
uses console = Console()

func GameGridVectors() {
    var step = Vector2(5, 1)
    var diagonal = Vector2(1, 1)
    var direction = step.normalized()
    var step_length = step.length
    var diagonal_length = diagonal.length
    var diagonal_squared = diagonal.length_squared
    console.print(direction, step_length, diagonal_length, diagonal_squared)
    var precise = Vector3<Double>(1.0, 2.0, 2.0)
    var unit = precise.normalized()
    console.print(unit)
}
```
```output
(1, 0) 5 1 2
(0.3333333333333333, 0.6666666666666666, 0.6666666666666666)
```

With whole numbers, `length`, `distance_to` and `normalized()` are cut off to whole numbers too. `length_squared` is exact.

# `Radians`, `Degrees`

An angle that says how it is measured, so nobody has to guess. A whole turn is 360 degrees or about 6.28 radians. Give either one where the
other is wanted, and it is cast.

```gdscript title=game_angles/game_angles.spite entry
uses console = Console()

func GameAngles() {
    var right = Degrees(90.0)
    var turned: Radians? = right
    crash turned
    var flat = Degrees(0.0)
    var level = flat.cosine
    console.print("{turned} {level}")
    var ratio = 1.0
    var arc = ratio.arc_tangent()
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

| Write | You get |
|---|---|
| `Degrees(90.0)`, `Radians(1.5)` | an angle |
| `angle.amount` | the number in it |
| `angle.sine`, `angle.cosine`, `angle.tangent` | what they are called |
| `a + b`, `a - b` | both together, or the difference |
| `angle * 2.0`, `angle / 2.0` | twice as wide, half as wide |
| `-angle`, `angle.negated` | the other way around |
| `a == b`, `a < b`, `a > b` | which is wider |

To get an angle from its sine or from a direction, ask the number: [`arc_sine()` and the others](numbers.md#angles).

Vectors, matrices and rotations take a plain number for an angle, always in radians: give them `angle.amount` of `Radians`.

```gdscript title=clock_hands/clock_hands.spite entry
uses console = Console()

func ClockHands() {
    var quarter = Degrees(90.0)
    var half = quarter * 2.0
    var eighth = quarter / 2.0
    console.print(half, eighth, quarter + eighth, quarter - eighth)
    var back = eighth.negated
    console.print(back.amount, -eighth == back, half > quarter)
    var level = Radians(0.0)
    console.print(level.tangent, level.sine, level.cosine)
}
```
```output
180 45 135 45
-45 true true
0 0 1
```
