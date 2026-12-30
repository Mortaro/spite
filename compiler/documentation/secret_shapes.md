# Secret shapes

A class has two shapes:

- **The written shape** is the class as its file declares it: these attributes, in this order, each a value of its own.
- **The secret shape** is how the compiler really lays its objects out in memory. The moron never sees it.

```gdscript piece
var across: Integer
var down: Integer

func Point(new_across: Integer, new_down: Integer) {
    across = new_across
    down = new_down
}
```

A program that keeps a million points in a list and only ever reads one attribute at a time needs no `Point` objects in memory.
The list keeps one array of all `across` and one of all `down`, and a loop that adds up `down` reads only that one.

**A secret shape may change how fast a program is and how much memory it takes, and nothing else.** Reflection, crash
reports and a line typed while the program runs all speak of the written shape.

## What a secret shape can be

| Secret shape | Section |
|---|---|
| an attribute nothing reads or writes has no place | [untouched attributes](optimizations.md#untouched-attributes-have-no-slot) |
| the word that names the class takes two bytes | [two bytes](optimizations.md#a-class-word-takes-two-bytes) |
| that word is left out where nothing reads it | [left out](optimizations.md#a-class-word-nothing-reads-is-left-out) |
| objects lie inside the storage of their list | [inside the list](optimizations.md#a-lists-objects-sit-inside-its-storage) |
| a list keeps one array for each attribute | [one array per attribute](optimizations.md#a-lists-objects-sit-in-one-array-per-attribute) |
| a class becomes several, one for each value of an attribute that never changes | [split classes](optimizations.md#a-class-is-split-where-a-constant-attribute-decides-its-branches) |

`Layout` holds the place of each attribute, and the passes that choose a shape write their choice there. The
[build](settings_and_plan.md#no-stage-tests-the-mode) hands it one of two ways to place attributes.

## In a build that swaps code

There a class may get new attributes while objects of it exist. So each object of a class outside the standard
library is made with spare room, and an attribute that stays never moves ([new attributes](hot_reload.md#a-reload-moves-objects-to-new-attributes)).

## Where to look

| What | In `compiler/compiler/high_intermediary_representation/layout/` |
|---|---|
| where each attribute lies | `layout.spite` |
| as tight as possible | `packed.spite` |
| with room to change | `movable.spite` |

---

Back to [the compiler](README.md).
