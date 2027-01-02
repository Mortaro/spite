#!/usr/bin/env python3
# The second step of rewrite.py (mortaro/spite#1587): a list of registers handed to an instruction is a `List<Register>` where it is made.
#
# python3 compiler/scripts/registers/lists.py CHECKED.txt, where CHECKED.txt is what `--validate-unreached` printed in
# compiler/compiler. For each "a List<Integer> cannot be used where a List<...Register> is needed" it finds the list that line
# hands over (the third argument of an instruction, or an argument standing alone on its line) and declares it a list of
# registers where the function makes it: `List<Integer>()`, a literal, or a parameter. For "a Register cannot be used where an
# Integer is needed" it finds the local that line reads, made from an item of a list of registers, and reads the item's number. Run it, check again, and repeat until it
# changes nothing; what it cannot place it prints, and that is written by hand.

import re
import sys

REGISTERS = "List<LowIntermediaryRepresentation.Register>"
WANTED = "error: a List<Integer> cannot be used where a List<Compiler.LowIntermediaryRepresentation.Register> is needed"
ITEM_WANTED = (
    "error: a Compiler.LowIntermediaryRepresentation.Register cannot be used where an Integer is needed",
    "error: this operator on a 'Compiler.LowIntermediaryRepresentation.Register'",
)
LIST_NAMES = "arguments|sources|numbers|limits|accumulators|disjoint_bases"


def arguments_of(text, start):
    depth = 0
    pieces = []
    current = ""
    for letter in text[start:]:
        if letter in "([{":
            depth += 1
            if depth == 1:
                continue
        elif letter in ")]}":
            depth -= 1
            if depth == 0:
                pieces.append(current.strip())
                return pieces
        elif letter == "," and depth == 1:
            pieces.append(current.strip())
            current = ""
            continue
        if depth >= 1:
            current += letter
    return None


def handed_list(lines, index):
    text = lines[index]
    alone = re.fullmatch(r"\s*([a-z_][a-z0-9_]*),?\s*", text)
    if alone:
        return alone.group(1)
    made = re.search(r"Instructions\.[A-Za-z.]+\(", text)
    if made:
        pieces = arguments_of(text, made.end() - 1)
        if pieces and len(pieces) >= 3 and re.fullmatch(r"[a-z_][a-z0-9_]*", pieces[2]):
            return pieces[2]
    written = re.fullmatch(r"\s*[a-z_.]+\.(arguments|sources|numbers|limits|accumulators|disjoint_bases) = ([a-z_][a-z0-9_]*)\s*", text)
    if written:
        return written.group(2)
    return the_one_list_passed(lines, index)


def the_one_list_passed(lines, index):
    # A call that hands over several values: the one among them the function made as a List<Integer>, when it is only one.
    text = lines[index]
    call = re.search(r"[a-z_][A-Za-z0-9_.]*\(", text)
    if not call:
        return None
    pieces = arguments_of(text, call.end() - 1) or []
    names = [piece for piece in pieces if re.fullmatch(r"[a-z_][a-z0-9_]*", piece)]
    lists = [name for name in names if declare(list(lines), index, name)]
    if len(lists) == 1:
        return lists[0]
    return None


def declare(lines, index, name):
    at = index
    while at >= 0:
        text = lines[at]
        for old in (f"var {name} = List<Integer>()", f"var {name}: List<Integer> ="):
            if old in text:
                lines[at] = text.replace("List<Integer>", REGISTERS, 1)
                return True
        if re.search(rf"\bvar {name} = \[", text):
            lines[at] = text.replace(f"var {name} = [", f"var {name}: {REGISTERS} = [", 1)
            return True
        copied = re.fullmatch(rf"\s*var {name} = ([a-z_][a-z0-9_]*)\.copy\(\)\s*", text)
        if copied:
            return declare(lines, at, copied.group(1))
        if text.startswith("func "):
            break
        at -= 1
    signature = at
    while signature >= 0 and signature <= index:
        text = lines[signature]
        if f"{name}: List<Integer>" in text:
            lines[signature] = text.replace(f"{name}: List<Integer>", f"{name}: {REGISTERS}", 1)
            return True
        if text.rstrip().endswith("{"):
            break
        signature += 1
    return False


def number_of_an_item(lines, index):
    # A register read out of a list, where a number is wanted: the read answers the number.
    text = lines[index]
    returned = re.fullmatch(rf"(\s*return [a-z_.]+\.({LIST_NAMES})\[[^\]]+\])\s*", text)
    if returned:
        lines[index] = returned.group(1) + ".number"
        return True
    names = set(re.findall(r"\b[a-z_][a-z0-9_]*\b", text))
    at = index
    while at >= 0:
        line = lines[at]
        read = re.fullmatch(rf"(\s*var ([a-z_][a-z0-9_]*) = [a-z_.]+\.({LIST_NAMES})\[[^\]]+\])\s*", line)
        if read and read.group(2) in names:
            lines[at] = read.group(1) + ".number"
            return True
        if line.startswith("func "):
            break
        at -= 1
    return False


def main():
    places = {}
    items = {}
    with open(sys.argv[1]) as read:
        for line in read:
            if WANTED in line:
                path, number = line.split(":")[:2]
                places.setdefault(path, set()).add(int(number))
            elif any(wanted in line for wanted in ITEM_WANTED):
                path, number = line.split(":")[:2]
                items.setdefault(path, set()).add(int(number))
    changed = 0
    left = []
    for path, numbers in sorted(places.items()):
        with open(path) as read:
            lines = read.read().split("\n")
        for number in sorted(numbers):
            name = handed_list(lines, number - 1)
            if name is None or not declare(lines, number - 1, name):
                left.append(f"{path}:{number}: {lines[number - 1].strip()}")
                continue
            changed += 1
        with open(path, "w") as written:
            written.write("\n".join(lines))
    numbered = 0
    for path, numbers in sorted(items.items()):
        with open(path) as read:
            lines = read.read().split("\n")
        for number in sorted(numbers, reverse=True):
            if number_of_an_item(lines, number - 1):
                numbered += 1
            else:
                left.append(f"{path}:{number}: {lines[number - 1].strip()}")
        with open(path, "w") as written:
            written.write("\n".join(lines))
    print(f"{changed} lists are lists of registers where they are made, {numbered} registers read out of a list answer their number")
    for place in left:
        print(f"by hand: {place}")


main()
