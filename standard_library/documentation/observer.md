# `Observer`

An observer lets an object tell others that something happened, without knowing who they are. The type in it is what it tells:
`Observer<Integer>` tells a number.

```gdscript title=doorbell/doorbell.spite entry
uses console = Console()

var rung = Observer<String>()

func Doorbell() {
    rung.subscribe(bark)
    rung.subscribe(open_the_door)
    rung.notify("the postman")
    rung.unsubscribe(bark)
    rung.notify("Ada")
}

func bark(_visitor: String) {
    console.print("woof")
}

func open_the_door(visitor: String) {
    console.print("hello,", visitor)
}
```
```output
woof
hello, the postman
hello, Ada
```

| Write | It does |
|---|---|
| `rung.subscribe(bark)` | from now on `bark` is called with every value that is told. Subscribing it again changes nothing |
| `rung.unsubscribe(bark)` | stops that. Does nothing if `bark` never subscribed |
| `rung.notify("Ada")` | calls everyone who subscribed, in that order, and goes on when all are done |

The function can belong to another object: `rung.subscribe(dog.bark)`. That doesn't keep the dog alive. When nothing else holds it, it is
gone and is no longer called, so you needn't unsubscribe before you let something go.

While `notify` runs, functions may subscribe and unsubscribe. One that subscribes then is first called the next time, and one that
unsubscribes before its turn isn't called any more.

A copy of an observer starts with nobody listening.

[`List`](list.md#hear-about-changes) and [`Dictionary`](dictionary.md#hear-about-changes) have an observer built in, which tells every
change. If you only want to know what an attribute of yours is set to, give the class a
[setter](../../documentation/functions_and_operators.md) and tell it there:

```gdscript title=warm_room/thermostat.spite
var degrees_changed = Observer<Integer>()

var _degrees = 20

func get_degrees(): Integer {
    return _degrees
}

func set_degrees(new_degrees: Integer) {
    fallback new_degrees != _degrees
    _degrees = new_degrees
    degrees_changed.notify(new_degrees)
}
```
```gdscript title=warm_room/warm_room.spite entry
uses console = Console()

func WarmRoom() {
    var thermostat = Thermostat()
    thermostat.degrees_changed.subscribe(show)
    thermostat.degrees = 21
    thermostat.degrees = 21
}

func show(degrees: Integer) {
    console.print("now", degrees)
}
```
```output
now 21
```
