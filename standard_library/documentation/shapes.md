# `Ray`, `RayHit`

A ray starts at a point and goes in one direction. With it you find out what the mouse points at, or what stands in the way of a shot.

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

# `AxisAlignedBox`

A box whose sides aren't turned. It is quick to test, so games put one around everything.

```gdscript title=crate_box/crate_box.spite entry
var console = Console()

func CrateBox() {
    var low = Vector3(0.0, 0.0, 0.0)
    var high = Vector3(2.0, 1.0, 1.0)
    var crate = AxisAlignedBox(low, high)
    var player = Vector3(3.0, 0.5, 0.5)
    var near_crate = crate.expanded(1.0)
    console.print("{crate.contains(player)} {near_crate.contains(player)}")
    var touched = crate.closest_point(player)
    var center = crate.center()
    var size = crate.size()
    console.print(touched, center, size)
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

# `Frustum`

What a camera can see: the space between six planes. Ask it before you draw something.

```gdscript title=seen_crates/seen_crates.spite entry
var console = Console()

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
| `seen.left`, `seen.right`, `seen.bottom`, `seen.top`, `seen.near`, `seen.far` | the six planes, all facing inward |

A box just outside of a corner may count as seen. One that is seen always does.

These classes use `Float`.
