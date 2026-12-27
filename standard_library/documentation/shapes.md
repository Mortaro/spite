# `Ray`, `RayHit`

A ray starts at a point and goes in one direction. With it you find out what the mouse points at, or what stands in the way of a shot.

```gdscript title=game_picking_basics/game_picking_basics.spite entry
uses console = Console()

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

| Write | You get |
|---|---|
| `Ray(origin, direction)` | a ray from two `Vector3`s |
| `ray.hit_box(box)`, `ray.hit_sphere(center, radius)` | a `RayHit`, or `null` if it misses |
| `ray.hit_plane(plane)`, `ray.hit_triangle(first, second, third)` | how far away the hit is, or `null` if it misses |
| `ray.point_at(4.0)` | the point that far along |
| `ray.origin()`, `ray.direction()` | what it was made with |

| Write | You get |
|---|---|
| `hit.along` | how far away the hit is |
| `hit.normal` | the direction in which the surface faces there |

Distances are counted in lengths of the direction. With a direction of length 1 they are plain distances. A ray that starts inside of a box or
a ball hits its wall from within.

You can also read and set the numbers one by one: `ray.origin_x`, `ray.origin_y`, `ray.origin_z`, `ray.direction_x`, `ray.direction_y` and
`ray.direction_z`. `RayHit(4.0, normal)` makes a hit of your own.

```gdscript title=shot_targets/shot_targets.spite entry
uses console = Console()

func ShotTargets() {
    var origin = Vector3(0.0, 2.0, 0.0)
    var down = Vector3(0.0, -1.0, 0.0)
    var ray = Ray(origin, down)
    var ball = Vector3(0.0, -2.0, 0.0)
    var hit = ray.hit_sphere(ball, 1.0)
    crash hit
    console.print("the ball at", hit.along, "facing", hit.normal)
    var floor = Plane()
    var to_the_floor = ray.hit_plane(floor)
    var first = Vector3(-1.0, 1.0, -1.0)
    var second = Vector3(1.0, 1.0, -1.0)
    var third = Vector3(0.0, 1.0, 2.0)
    var to_the_triangle = ray.hit_triangle(first, second, third)
    console.print("the floor at", to_the_floor, "the triangle at", to_the_triangle)
    var start = ray.origin()
    var direction = ray.direction()
    console.print(start, direction, ray.direction_y)
}
```
```output
the ball at 3 facing (0, 1, 0)
the floor at 2 the triangle at 1
(0, 2, 0) (0, -1, 0) -1
```

# `AxisAlignedBox`

A box whose sides aren't turned. It is quick to test, so games put one around everything.

```gdscript title=crate_box/crate_box.spite entry
uses console = Console()

func CrateBox() {
    var low = Vector3(0.0, 0.0, 0.0)
    var high = Vector3(2.0, 1.0, 1.0)
    var crate = AxisAlignedBox(low, high)
    var player = Vector3(3.0, 0.5, 0.5)
    var near_crate = crate.expanded(1.0)
    console.print("{crate.contains(player)} {near_crate.contains(player)}")
    var touched = crate.closest_point(player)
    var middle = crate.center()
    var sides = crate.size()
    console.print(touched, middle, sides)
}
```
```output
false true
(2, 0.5, 0.5) (1, 0.5, 0.5) (2, 1, 1)
```

| Write | You get |
|---|---|
| `AxisAlignedBox(lowest, highest)` | a box from its lowest and its highest corner |
| `AxisAlignedBox.Empty()` | a box around nothing, to start from and add points to |
| `var box: AxisAlignedBox? = points` | the box around a list of points, or `null` if the list is empty |
| `box.contains(point)` | whether the point is in it or on its side |
| `box.intersects(other)` | whether the two share a point |
| `box.closest_point(point)` | the point of the box that is nearest |
| `box.center()`, `box.size()` | its middle and how long its sides are |
| `box.lowest()`, `box.highest()` | its two corners |
| `box.including(point)` | a box large enough for the point too |
| `box.united(other)` | a box around both |
| `box.expanded(1.0)` | a box with that much more on every side |
| `box.transformed(matrix)` | the box around this one after the matrix moved and turned it |

The corners are also there number by number: `box.lowest_x`, `box.lowest_y`, `box.lowest_z`, `box.highest_x`, `box.highest_y` and
`box.highest_z`.

```gdscript title=two_boxes/two_boxes.spite entry
uses console = Console()

func TwoBoxes() {
    var low = Vector3(0.0, 0.0, 0.0)
    var high = Vector3(1.0, 1.0, 1.0)
    var box = AxisAlignedBox(low, high)
    var far_away = Vector3(5.0, 0.0, 0.0)
    var wide = box.including(far_away)
    var touches = box.intersects(wide)
    var lowest = wide.lowest()
    var highest = wide.highest()
    console.print(touches, lowest, highest)
    var move = Matrix4<Float>()
    move.translation = far_away
    var moved = box.transformed(move)
    var is_apart = not box.intersects(moved)
    var both = box.united(moved).highest()
    console.print(is_apart, moved.lowest_x, both)
    var points = [low, far_away]
    var around: AxisAlignedBox? = points
    crash around
    var size = around.size()
    var empty = AxisAlignedBox.Empty().including(high)
    console.print(size, empty.lowest_x)
}
```
```output
true (0, 0, 0) (5, 1, 1)
true 5 (6, 1, 1)
(5, 0, 0) 1
```

# `Plane`

A flat surface without an end. A new one, `Plane()`, is the floor, facing up.

| Write | It does |
|---|---|
| `plane.set_point_normal(point, normal)` | goes through the point and faces in the direction |
| `plane.set_parts(x, y, z, distance)` | sets its four numbers |
| `plane.normalize()` | makes the direction 1 long, which `signed_distance_to` needs. `set_point_normal` has done it already. **Stops the program** if the direction is all zeros |

| Write | You get |
|---|---|
| `plane.signed_distance_to(point)` | how far the point is in front of it. Below 0, it is behind it |
| `plane.normal()` | the direction in which it faces |

The four numbers are `plane.normal_x`, `plane.normal_y`, `plane.normal_z` and `plane.distance`, which is the distance from the plane to (0, 0, 0),
below 0 when that point is behind it.

```gdscript title=wall_side/wall_side.spite entry
uses console = Console()

func WallSide() {
    var wall = Plane()
    var up = wall.normal()
    console.print("a new one faces", up)
    var point = Vector3(3.0, 0.0, 0.0)
    var facing = Vector3(2.0, 0.0, 0.0)
    wall.set_point_normal(point, facing)
    var player = Vector3(5.0, 1.0, 1.0)
    var origin = Vector3(0.0, 0.0, 0.0)
    var in_front = wall.signed_distance_to(player)
    var behind = wall.signed_distance_to(origin)
    console.print(in_front, behind, wall.normal_x, wall.distance)
    wall.set_parts(0.0, 2.0, 0.0, -4.0)
    wall.normalize()
    var upward = wall.normal()
    console.print(upward, wall.distance)
}
```
```output
a new one faces (0, 1, 0)
2 -3 1 -3
(0, 1, 0) -2
```

# `Frustum`

What a camera can see: the space between six planes. Ask it before you draw something.

```gdscript title=seen_crates/seen_crates.spite entry
uses console = Console()

func SeenCrates() {
    var projection = Matrix4<Float>()
    projection.set_perspective(1.0, 1.0, 0.1, 100.0)
    var seen = Frustum()
    seen.from_view_projection = projection
    var in_front = Vector3(0.0, 0.0, -10.0)
    var behind = Vector3(0.0, 0.0, 10.0)
    console.print("{seen.contains_point(in_front)} {seen.contains_point(behind)}")
}
```
```output
true false
```

| Write | It does |
|---|---|
| `seen.from_view_projection = matrix` | takes the six planes from the camera's projection multiplied by its view |

| Write | You get |
|---|---|
| `seen.contains_point(point)` | whether the point can be seen |
| `seen.intersects_sphere(center, radius)` | whether a part of the ball may be seen |
| `seen.intersects_box(box)` | whether a part of the box may be seen |
| `seen.reaches(plane, box)` | whether a part of the box is in front of that plane |
| `seen.left`, `seen.right`, `seen.bottom`, `seen.top`, `seen.near`, `seen.far` | the six planes, all facing inward. With the projections of `Matrix4`, where y points down, `bottom` is the plane at the upper edge and `top` the one at the lower |

A box just outside of a corner may count as seen. One that is seen always does.

These classes use `Float`.

```gdscript title=seen_parts/seen_parts.spite entry
uses console = Console()

func SeenParts() {
    var projection = Matrix4<Float>()
    projection.set_perspective(1.0, 1.0, 1.0, 100.0)
    var seen = Frustum()
    seen.from_view_projection = projection
    var ahead = Vector3(0.0, 0.0, -10.0)
    var ball = seen.intersects_sphere(ahead, 1.0)
    var low = Vector3(-1.0, -1.0, 5.0)
    var high = Vector3(1.0, 1.0, 6.0)
    var behind = AxisAlignedBox(low, high)
    var box = seen.intersects_box(behind)
    var before_the_end = seen.reaches(seen.far, behind)
    var after_the_start = seen.reaches(seen.near, behind)
    console.print(ball, box, before_the_end, after_the_start)
    var sideways = seen.left.normal_x > 0.0 and seen.right.normal_x < 0.0
    var upright = seen.bottom.normal_y < 0.0 and seen.top.normal_y > 0.0
    console.print("all face inward:", sideways and upright)
}
```
```output
true false true false
all face inward: true
```
