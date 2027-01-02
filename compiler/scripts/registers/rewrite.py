#!/usr/bin/env python3
# Makes every register of a low instruction a `LowIntermediaryRepresentation.Register` (D5639, mortaro/spite#1587).
#
# It runs in three steps, on a clean checkout of the base:
#   1. git worktree add --detach ../spite_report HEAD && cd ../spite_report && git apply compiler/scripts/registers/report.patch
#      build that compiler, and in the base's compiler/compiler run it with --validate-unreached > report.txt
#      (each line REGISTER_READ|path|line|column|attribute|class is one read of an instruction's attribute).
#   2. python3 compiler/scripts/registers/rewrite.py report.txt
#      It turns the declarations below into registers and adds `.number` to every read of one the report names.
#   3. In compiler/compiler, run `spite --validate-unreached > checked.txt`, then lists.py checked.txt and narrowed.py, and again
#      until the check finds nothing; what they print as "by hand" is written by hand. The walks that copy go on top.
#
# A write needs nothing: `Register(from: Integer)` takes the number. A read in a text's hole needs nothing either: `String(from: Register)`
# prints the number (the report gives such a read column 1). A read answers the number through `.number`, so every
# comparison, key and argument is the same number it was.

import os
import re
import sys

REGISTER = "LowIntermediaryRepresentation.Register"

# The class, as the path below `instructions/` names it, and its attributes that are registers.
SCALARS = {
    "Allocate": ["target", "size", "lists"],
    "Arithmetic": ["target", "left", "right"],
    "AtomicAdd": ["target", "address"],
    "Branch": ["condition"],
    "Call": ["target", "presence"],
    "CallAt": ["target", "presence", "address"],
    "Compare": ["target", "left", "right"],
    "CompareExchange": ["target", "address", "expected", "desired"],
    "Constant": ["target"],
    "Copy": ["target", "source"],
    "CopyBytes": ["destination", "source", "count"],
    "DataAddress": ["target"],
    "Exit": ["code"],
    "ForeignAddress": ["target", "library", "holder"],
    "FrameAddress": ["target"],
    "FrameRoom": ["target"],
    "Free": ["pointer", "lists"],
    "FunctionAddress": ["target"],
    "ImportCall": ["target"],
    "Join": ["target", "original"],
    "JoinThread": ["thread"],
    "Load": ["target", "address"],
    "OpenLibrary": ["target", "name"],
    "Resize": ["target", "pointer", "size"],
    "Retain": ["object"],
    "Return": ["source", "presence"],
    "Select": ["target", "condition", "when_true", "when_false"],
    "StartThread": ["target", "block"],
    "Store": ["address", "source"],
    "SystemPrimitive": ["target"],
    "ThreadIdentity": ["target"],
    "VectorLoop": ["counter"],
    "Decimal.Arithmetic": ["target", "left", "right"],
    "Decimal.Compare": ["target", "left", "right"],
    "Decimal.Conversion": ["target", "source", "beside"],
    "Vector.Step": ["base", "source"],
}

# Its attributes that are lists of registers.
LISTS = {
    "Call": ["arguments"],
    "CallAt": ["arguments"],
    "ImportCall": ["arguments"],
    "SystemPrimitive": ["arguments"],
    "Join": ["sources"],
    "Stop": ["numbers"],
    "VectorLoop": ["limits", "accumulators", "disjoint_bases"],
}

FOLDER = "compiler/compiler/low_intermediary_representation"


def file_of(class_name):
    parts = class_name.split(".")
    if parts[0] != "Vector":
        parts = ["Instructions"] + parts
    words = [re.sub(r"(?<!^)(?=[A-Z])", "_", part).lower() for part in parts]
    return os.path.join(FOLDER, *words) + ".spite"


def declare(root):
    changed = 0
    for class_name in sorted(set(SCALARS) | set(LISTS)):
        names = SCALARS.get(class_name, [])
        path = os.path.join(root, file_of(class_name))
        with open(path) as read:
            lines = read.read().split("\n")
        for index, line in enumerate(lines):
            for name in names:
                if line == f"var {name}: Integer":
                    lines[index] = f"var {name}: {REGISTER}"
                    changed += 1
                elif re.fullmatch(rf"var {name} = -?\d+", line):
                    lines[index] = line.replace(f"var {name} =", f"var {name}: {REGISTER} =")
                    changed += 1
        for index, line in enumerate(lines):
            for name in LISTS.get(class_name, []):
                declared = line in (f"var {name}: List<Integer>", f"var {name} = List<Integer>()")
                taken = line.strip() in (f"starting_{name}: List<Integer>,", f"starting_{name}: List<Integer>")
                taken = taken or f"(starting_{name}: List<Integer>" in line or f", starting_{name}: List<Integer>" in line
                if declared or taken:
                    lines[index] = line.replace("List<Integer>", f"List<{REGISTER}>")
                    changed += 1
        with open(path, "w") as written:
            written.write("\n".join(lines))
    return changed


def class_of(type_name):
    name = type_name.rstrip("?")
    for marker in ("LowIntermediaryRepresentation.Instructions.", "LowIntermediaryRepresentation."):
        if marker in name:
            return name.split(marker, 1)[1]
    return None


def reads_of(report):
    found = {}
    with open(report) as read:
        for line in read:
            if not line.startswith("REGISTER_READ|"):
                continue
            _, path, number, column, name, type_name = line.rstrip("\n").split("|")
            class_name = class_of(type_name)
            if class_name not in SCALARS or name not in SCALARS[class_name]:
                continue
            found.setdefault(path, set()).add((int(number), int(column), name))
    return found


def number_each_read(root, found, missed, holes):
    changed = 0
    for path, reads in sorted(found.items()):
        full = path if os.path.isabs(path) else os.path.join(root, "compiler/compiler", path)
        with open(full) as read:
            lines = read.read().split("\n")
        by_line = {}
        for number, column, name in reads:
            by_line.setdefault(number, []).append((column, name))
        for number, places in by_line.items():
            text = lines[number - 1]
            ends = []
            for column, name in places:
                if column == 1 and re.search(rf"\{{[^{{}}]*\.{name}(?![A-Za-z0-9_])[^{{}}]*\}}", text):
                    holes.append(f"{path}:{number} {name}")
                    continue
                end = end_of_the_read(text, column, name)
                if end is None:
                    missed.append(f"{path}:{number}:{column} {name}")
                    continue
                ends.append(end)
            for end in sorted(set(ends), reverse=True):
                text = text[:end] + ".number" + text[end:]
                changed += 1
            lines[number - 1] = text
        with open(full, "w") as written:
            written.write("\n".join(lines))
    return changed


def end_of_the_read(text, column, name):
    # The column is where the read's whole expression starts, so its attribute is the first one at the depth it starts at.
    start = column - 1
    if start < 0 or start >= len(text):
        return None
    depth = 0
    index = start
    pattern = re.compile(rf"\.{name}(?![A-Za-z0-9_])")
    while index < len(text):
        letter = text[index]
        if letter in "([{":
            depth += 1
        elif letter in ")]}":
            if depth == 0:
                return None
            depth -= 1
        elif letter == "." and depth == 0:
            match = pattern.match(text, index)
            if match:
                if text.startswith(".number", match.end()):
                    return None
                return match.end()
        elif depth == 0 and not (letter.isalnum() or letter in "_.?"):
            return None
        index += 1
    return None


def main():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
    found = reads_of(sys.argv[1])
    missed = []
    holes = []
    declared = declare(root)
    numbered = number_each_read(root, found, missed, holes)
    print(f"{declared} attributes are registers, {numbered} reads answer their number, {len(holes)} stand in a text's hole and print the number as they are")
    for place in missed:
        print(f"not found: {place}")


main()
