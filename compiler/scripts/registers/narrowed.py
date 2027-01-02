# A register read out of a list is a 'Register?', and its number can only be read once it is narrowed.
# The scripts before this one wrote 'var name = list[index].number' and kept the test that followed,
# 'crash name' or 'fallback name != null'. This one reads the register, tests it, then takes its number:
#
#     var name_register = list[index]
#     crash name_register
#     var name = name_register.number
#
# Run it from compiler/compiler. A read that no test follows is printed, to be looked at by hand.
import os
import re
import sys

READ = re.compile(r"^(\s*)var ([a-z_][a-z_0-9]*) = (.*\])\.number$")


def guard_of(line, name):
    stripped = line.strip()
    for word in ("crash ", "fallback "):
        if stripped.startswith(word) and re.search(r"\b" + name + r"\b", stripped):
            return True
    return False


def narrowed(lines, path, by_hand):
    changed = 0
    index = 0
    while index < len(lines):
        found = READ.match(lines[index])
        if not found:
            index += 1
            continue
        indent, name, read = found.groups()
        held = name + "_register"
        uses = re.compile(r"\b" + name + r"\b")
        at = index + 1
        guard = -1
        while at < len(lines) and at < index + 12:
            line = lines[at]
            if line.strip() and not line.startswith(indent):
                break
            if guard_of(line, name):
                guard = at
                break
            if uses.search(line):
                break
            at += 1
        if guard < 0:
            by_hand.append(f"{path}:{index + 1}: {lines[index].strip()}")
            index += 1
            continue
        test = re.sub(r"\b" + name + r" != null\b", held, lines[guard])
        test = re.sub(r"\b" + name + r"\b", held, test)
        lines[index] = f"{indent}var {held} = {read}"
        lines[guard] = test
        lines.insert(guard + 1, f"{indent}var {name} = {held}.number")
        changed += 1
        index += 1
    return changed


def main():
    changed = 0
    by_hand = []
    for folder, _, names in os.walk("."):
        if "/." in folder:
            continue
        for file_name in names:
            if not file_name.endswith(".spite"):
                continue
            path = os.path.join(folder, file_name)[2:]
            with open(path) as file:
                lines = file.read().split("\n")
            count = narrowed(lines, path, by_hand)
            if count:
                with open(path, "w") as file:
                    file.write("\n".join(lines))
                changed += count
    print(f"{changed} registers read out of a list are tested before their number is read")
    for line in by_hand:
        print("by hand: " + line)


if __name__ == "__main__":
    sys.exit(main())
