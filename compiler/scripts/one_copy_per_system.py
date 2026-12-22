#!/usr/bin/env python3
# scripts/one_copy_per_system.py [--list]: fails when code is written twice across the systems (D5058, mortaro/spite#969).
# The commit hook (hooks/pre-commit) runs it before every commit.
#
# It compares the folders that hold one system each: the compiler's generators/windows_x64 and generators/linux_x64,
# and the standard library's windows/ and linux/. Code both of a pair would hold belongs once, in generators/x64 or in
# the library's common/, with only the real system detail left in each folder
# (compiler/documentation/architecture.md, "What a target's folder holds").
#
# - A file of one folder that is the same as a file of the other, or nearly so (most of its lines in shared runs), fails.
# - Every run of at least `run` lines both folders write the same, by file, counts its lines. A pair may keep at most
#   the count written below it; past it the script fails and names every shared run of the pair, both files and their
#   lines. Below it, the script writes the lower count into this file, so the most only goes down.
#   Comments (the doc links among them) and lines with no letter (braces, list brackets) are left out, so a run is code.
# --list prints every shared run.
import difflib
import os
import re
import sys

run = 4
nearly = 0.6

here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Each pair, with the most shared lines it may keep:
# - the generators keep the executable writers' empty defaults and constructor, which name no system;
# - the library keeps what moving would make public or new (a public name needs Mortaro's yes, D1859): Window's
#   getters, File's and Directory's exists, HotReload's two entries, LockedFile, Tls.Certificate.drop, the key tables of
#   Windows.WindowMessages and Linux.WaylandKeys and the `_zeroed` buffers; and the lines a system writes the same
#   around a different call (a C function declared alike, a loop over a C list).
pairs = [
    ("compiler/compiler/generators/windows_x64", "compiler/compiler/generators/linux_x64", 15),
    ("standard_library/windows", "standard_library/linux", 232),
]


def code_lines(path):
    lines = []
    numbers = []
    with open(path, encoding="utf-8") as read:
        for number, line in enumerate(read, 1):
            text = line.strip()
            if text.startswith("#") or not any(letter.isalpha() for letter in text) or text == "} else {":
                continue
            lines.append(text)
            numbers.append(number)
    return lines, numbers


def files_of(folder):
    found = []
    for root, _folders, names in os.walk(folder):
        for name in names:
            if name.endswith(".spite"):
                found.append(os.path.join(root, name))
    return sorted(found)


def shared_runs(left, right):
    matcher = difflib.SequenceMatcher(None, left, right, autojunk=False)
    return [block for block in matcher.get_matching_blocks() if block.size >= run]


def lower_the_most(left_folder, right_folder, count):
    script = os.path.abspath(__file__)
    with open(script, encoding="utf-8") as read:
        text = read.read()
    pattern = re.compile(r'(\("' + re.escape(left_folder) + r'", "' + re.escape(right_folder) + r'", )\d+(\))')
    text = pattern.sub(lambda found: f"{found.group(1)}{count}{found.group(2)}", text, count=1)
    with open(script, "w", encoding="utf-8", newline="\n") as write:
        write.write(text)


listing = "--list" in sys.argv
failed = False
twins = []
for left_folder, right_folder, most in pairs:
    count = 0
    runs_found = []
    left_files = files_of(os.path.join(here, left_folder))
    right_files = files_of(os.path.join(here, right_folder))
    right_code = {path: code_lines(path) for path in right_files}
    for left_path in left_files:
        left, left_numbers = code_lines(left_path)
        for right_path in right_files:
            right, right_numbers = right_code[right_path]
            runs = shared_runs(left, right)
            if not runs:
                continue
            shared = sum(block.size for block in runs)
            count += shared
            left_name = os.path.relpath(left_path, here).replace(os.sep, "/")
            right_name = os.path.relpath(right_path, here).replace(os.sep, "/")
            if shared >= nearly * min(len(left), len(right)):
                twins.append(f"{left_name} and {right_name}: {shared} of {min(len(left), len(right))} lines the same")
            for block in runs:
                left_lines = f"{left_numbers[block.a]}-{left_numbers[block.a + block.size - 1]}"
                right_lines = f"{right_numbers[block.b]}-{right_numbers[block.b + block.size - 1]}"
                runs_found.append(f"{left_name}:{left_lines} and {right_name}:{right_lines}: {block.size} lines")
    if listing and runs_found:
        print("\n".join(runs_found))
    print(f"lines {left_folder} and {right_folder} both write: {count} (at most {most})")
    if count > most:
        failed = True
        if not listing:
            print("\n".join(runs_found))
        print("code is written for both systems: move it to generators/x64 or the library's common/")
    elif count < most:
        lower_the_most(left_folder, right_folder, count)
        print(f"the most is now {count}, written into scripts/one_copy_per_system.py")
for twin in twins:
    print(f"written twice: {twin}; it belongs once, in generators/x64 or the library's common/")
if failed or twins:
    sys.exit(1)
