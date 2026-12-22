#!/usr/bin/env python3
# scripts/one_copy_per_system.py [--list]: fails when code is written twice across the systems (D5058, mortaro/spite#969).
#
# It compares the folders that hold one system each: the compiler's generators/windows_x64 and generators/linux_x64,
# and the standard library's windows/ and linux/. Code both of a pair would hold belongs once, in generators/x64 or in
# the library's common/, with only the real system detail left in each folder
# (compiler/documentation/architecture.md, "What a target's folder holds").
#
# - A file of one folder that is the same as a file of the other, or nearly so (most of its lines in shared runs), fails.
# - Every run of at least `run` lines both folders write the same, by file, counts its lines; the total may only go
#   down: a pair fails past the most it keeps, and a step that moves shared code lowers it in the same commit.
#   Comments (the doc links among them) and lines with no letter (braces, list brackets) are left out, so a run is code.
# --list prints each shared run (both files, the first line and its length) before the count.
import difflib
import os
import sys

run = 4
nearly = 0.6

here = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# Each pair, with the most shared lines it may keep:
# - the generators keep the executable writers' empty defaults and constructor, which name no system;
# - the library keeps what moving would make public (a public name needs Mortaro's yes, D1859), the key tables of
#   Window (window_messages.spite and wayland_keys.spite), and the lines a system writes the same around a different
#   call.
pairs = [
    ("compiler/compiler/generators/windows_x64", "compiler/compiler/generators/linux_x64", 15),
    ("standard_library/windows", "standard_library/linux", 272),
]


def code_lines(path):
    lines = []
    with open(path, encoding="utf-8") as read:
        for line in read:
            text = line.strip()
            if text.startswith("#") or not any(letter.isalpha() for letter in text) or text == "} else {":
                continue
            lines.append(text)
    return lines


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


listing = "--list" in sys.argv
failed = False
twins = []
for left_folder, right_folder, most in pairs:
    count = 0
    left_files = files_of(os.path.join(here, left_folder))
    right_files = files_of(os.path.join(here, right_folder))
    right_code = {path: code_lines(path) for path in right_files}
    for left_path in left_files:
        left = code_lines(left_path)
        for right_path in right_files:
            right = right_code[right_path]
            runs = shared_runs(left, right)
            if not runs:
                continue
            shared = sum(block.size for block in runs)
            count += shared
            left_name = os.path.relpath(left_path, here).replace(os.sep, "/")
            right_name = os.path.relpath(right_path, here).replace(os.sep, "/")
            if shared >= nearly * min(len(left), len(right)):
                twins.append(f"{left_name} and {right_name}: {shared} of {min(len(left), len(right))} lines the same")
            if listing:
                for block in runs:
                    print(f"{left_name} and {right_name}: {block.size} lines from '{left[block.a]}'")

    print(f"lines {left_folder} and {right_folder} both write: {count} (at most {most})")
    if count > most:
        failed = True
        print("code is written for both systems: move it to generators/x64 or the library's common/; run with --list")
for twin in twins:
    print(f"written twice: {twin}; it belongs once, in generators/x64 or the library's common/")
if failed or twins:
    sys.exit(1)
