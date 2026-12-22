"""migrate_presence.py LOG FOLDER [--library LIBRARY] [--apply]: moves code written before D5010 to 'x.class == T' (D4940, D5032, D5074).

Before D5010 a condition on a T? asked only whether the value was there; now it asks the value's cast too, so `if count`
on an Integer? is false for 0. To keep the old meaning, check the program once with the setting SPITE_MIGRATE_PRESENCE:

    SPITE_MIGRATE_PRESENCE=1 spite --validate-unreached > presence.log 2>&1
    python migrate_presence.py presence.log . --apply

With the setting, the compiler builds each such condition as the presence test it was and prints
`path:line: migrate presence: [x] is [T] (plain|copy Class)`; this script rewrites that `x` into `x.class == T` on that line.
FOLDER is where relative paths are read from, LIBRARY where the standard library's are. A site in a file declaring a
generic type ($...), in a copy, with types that disagree, or whose text is not on its line is listed for a hand edit.
Without --apply it only counts.
"""
import os
import re
import sys

REPORT = re.compile(r"^(?P<path>.+?):(?P<line>\d+): migrate presence: \[(?P<expression>.*)\] is \[(?P<type>[^\[\]]*)\] \((?P<copied>plain|copy) (?P<owner>.*)\)$")
# a condition starts after a condition keyword or a 'not', 'and' or 'or', and ends the line, opens a block or meets 'and', 'or' or ')';
# after '=', '(' or 'return' it is one only when an 'and' or an 'or' follows it
BEFORE = r"(?:(?<=\bif )|(?<=\bwhile )|(?<=\bfallback )|(?<=\bcrash )|(?<=\bnot )|(?<=\band )|(?<=\bor ))"
AFTER = r"(?=\s*(?:$|\{|\band\b|\bor\b|\)))"
JOINED_BEFORE = r"(?:(?<=\()|(?<== )|(?<=\breturn ))"
JOINED_AFTER = r"(?= (?:and|or)\b)"


def resolved(path, root, library):
    if path.startswith("standard_library://"):
        return os.path.join(library, path[len("standard_library://"):]) if library else None
    if os.path.isabs(path):
        return path
    return os.path.join(root, path)


def main():
    arguments = sys.argv[1:]
    apply = "--apply" in arguments
    library = None
    if "--library" in arguments:
        library = arguments[arguments.index("--library") + 1]
    log, root = [a for a in arguments if not a.startswith("--") and a != library][:2]
    sites = {}
    for line in open(log, encoding="utf-8", errors="surrogateescape"):
        found = REPORT.match(line.rstrip("\n"))
        if not found:
            continue
        path = resolved(found["path"], root, library)
        if not path:
            continue
        key = (path, int(found["line"]), found["expression"])
        kind = found["type"] if found["copied"] == "plain" else found["type"] + " (in a copy)"
        sites.setdefault(key, set()).add(kind)
    by_file = {}
    for (path, number, expression), types in sites.items():
        by_file.setdefault(path, []).append((number, expression, types))
    by_hand = []
    rewritten = 0
    for path, wanted in sorted(by_file.items()):
        if not os.path.isfile(path):
            # a file the compiler wrote while building, such as .spite/build/...: its source is elsewhere
            by_hand.extend(f"{path}:{number}: [{expression}] is {sorted(types)} (written by the compiler)" for number, expression, types in sorted(wanted))
            continue
        text = open(path, encoding="utf-8", newline="", errors="surrogateescape").read()
        lines = text.split("\n")
        generic = re.search(r"(?::\s*|<|,\s*)\$[a-z]\w*", text) is not None
        changed = False
        for number, expression, types in sorted(wanted):
            if len(types) != 1 or generic or any("(in a copy)" in kind for kind in types):
                by_hand.append(f"{path}:{number}: [{expression}] is {sorted(types)}{' (generic file)' if generic else ''}")
                continue
            kind = next(iter(types))
            pattern = re.compile("(?:" + BEFORE + r"(?<![\w.$])" + re.escape(expression) + r"(?![\w(\[.])(?!\.class == )" + AFTER + "|" + JOINED_BEFORE + r"(?<![\w.$])" + re.escape(expression) + r"(?![\w(\[.])(?!\.class == )" + JOINED_AFTER + ")")
            done = False
            for index in [number - 1]:
                if index < 0 or index >= len(lines):
                    continue
                written, count = pattern.subn(expression + ".class == " + kind, lines[index])
                if count:
                    lines[index] = written
                    done = True
                    changed = True
                    rewritten += count
                    break
            if not done:
                by_hand.append(f"{path}:{number}: [{expression}] is {kind} (not found)")
        if changed and apply:
            open(path, "w", encoding="utf-8", newline="", errors="surrogateescape").write("\n".join(lines))
    print(f"{len(sites)} sites, {rewritten} rewritten{'' if apply else ' (dry run)'}, {len(by_hand)} by hand")
    for line in by_hand:
        print(line)


main()
