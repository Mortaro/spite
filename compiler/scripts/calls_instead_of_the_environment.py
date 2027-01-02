"""Moves a read of the compiler's Environment onto the call that a function is handed.

mortaro/spite#1959: a stage asks the call it belongs to, never Environment. Inside a function that
takes the high or the low program, `environment.x` (or whatever name the file gives Environment())
becomes `high.model.call.x` for the high program and `low.call.x` for the low one. A file that reads Environment nowhere else loses its
`uses environment = Environment()` line. What this cannot move is left for the hand, and printed.

Run it again on a newer base: python3 compiler/scripts/calls_instead_of_the_environment.py
"""

import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "compiler")
HANDED = re.compile(
    r"(\w+): (HighIntermediaryRepresentation\.HighProgram|HighProgram|"
    r"LowIntermediaryRepresentation\.LoweredProgram|LoweredProgram)\b"
)
HOLDER = re.compile(r"^(?:uses|var) (\w+)(?:: *Environment)? = Environment\(\)\s*$")
FUNCTION = re.compile(r"^func \w+\((.*)\)")


def moved(text):
    lines = text.split("\n")
    names = [m.group(1) for m in map(HOLDER.match, lines) if m]
    if not names:
        return text, 0, 0
    handed = None
    header = None
    count = 0
    for index, line in enumerate(lines):
        start = FUNCTION.match(line)
        if start:
            found = HANDED.search(start.group(1))
            handed = found.group(1) if found else None
            holder = ".model" if found and "High" in found.group(2) else ""
            header = index
            continue
        if line and not line[0].isspace():
            handed = None
        if handed is None:
            continue
        read = handed.lstrip("_")
        for name in names:
            pattern = re.compile(r"(?<![\w.])%s\." % re.escape(name))
            line, made = pattern.subn("%s%s.call." % (read, holder), line)
            count += made
            if made and read != handed:
                lines[header] = lines[header].replace("%s:" % handed, "%s:" % read, 1)
        lines[index] = line
    body = "\n".join(line for line in lines if not HOLDER.match(line))
    left = sum(len(re.findall(r"(?<![\w.])%s\b" % re.escape(n), body)) for n in names)
    if left == 0:
        lines = [line for line in lines if not HOLDER.match(line)]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).lstrip("\n")
    return text, count, left


def main():
    total = 0
    for folder, _, files in sorted(os.walk(ROOT)):
        if os.path.relpath(folder, ROOT).split(os.sep)[0] == "command_line":
            continue
        for name in sorted(files):
            if not name.endswith(".spite"):
                continue
            path = os.path.join(folder, name)
            with open(path) as file:
                text = file.read()
            changed, count, left = moved(text)
            if changed != text:
                with open(path, "w") as file:
                    file.write(changed)
            total += count
            if left:
                print("left for the hand: %s (%d)" % (os.path.relpath(path, ROOT), left))
    print("moved %d reads" % total)


if __name__ == "__main__":
    sys.exit(main())
