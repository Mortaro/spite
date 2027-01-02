"""Turns a walk that reads through HighOptimizationPasses.Rewriting into one that reads through the visitor.

Run it from the repository's top folder. It changes the files of proofs/, outputs/ and
high_intermediary_representation/ whose rule only answers the value it was handed:
    python3 compiler/scripts/readers_of_the_visitor.py
Rerun on a newer base: the files it already changed are left as they are. See mortaro/spite#2088.
"""
import re
import subprocess
import sys

FOLDERS = ["proofs", "outputs", "high_intermediary_representation"]
MADE = re.compile(r"^[ ]+var (\w+) = HighOptimizationPasses\.Rewriting\(this\)\n", re.M)


def files():
    listed = subprocess.run(
        ["git", "grep", "-l", "HighOptimizationPasses.Rewriting(this)", "--"] + FOLDERS,
        cwd="compiler/compiler", capture_output=True, text=True,
    ).stdout.split()
    return ["compiler/compiler/" + name for name in listed]


def the_rule(text, path):
    start = text.index("func rewritten(value: Compiler.Value): Compiler.Value {\n")
    end = text.index("\n}\n", start) + 3
    body = text[start:end]
    if not body.endswith("    return value\n}\n"):
        sys.exit(f"{path}: the rule does not end by answering its value")
    inside = body[:-len("    return value\n}\n")]
    if re.search(r"return (?!value\n)", inside):
        sys.exit(f"{path}: the rule answers something else than its value")
    inside = inside.replace("func rewritten(value: Compiler.Value): Compiler.Value {\n",
                            "func shown_a_value(value: Compiler.Value) {\n")
    inside = re.sub(r"return value\n", "return\n", inside)
    made = inside + "}\n\nfunc shown_a_statement(_statement: Compiler.Statement) { }\n"
    return text[:start] + made + text[end:]


def the_attribute(text):
    first = re.search(r"^(# [^\n]*\n)?func ", text, re.M).start()
    head = text[:first].rstrip("\n")
    last = [line for line in head.split("\n") if line.startswith("var ")]
    line = "var _visitor = HighIntermediaryRepresentation.Visitor()"
    if not last:
        return head + "\n\n" + line + "\n\n" + text[first:] if head else line + "\n\n" + text[first:]
    joined = "\n" if last[-1].startswith("var _") else "\n\n"
    return head + joined + line + "\n\n" + text[first:]


def changed(text, path):
    names = MADE.findall(text)
    text = MADE.sub("", text)
    needs_one_by_one = False
    for name in set(names):
        text = re.sub(rf"\b{name}\.rewrite_(block|statement)\(([^\n]*)\)\n", r"_visitor.read(\2, this)\n", text)
        text = re.sub(rf"^(\s*)[\w.]+ = {name}\.rewritten_value\(([^\n]*)\)\n",
                      r"\1_visitor.read_the_value(\2, this)\n", text, flags=re.M)
        if f"({name}.rewrite_statement)" in text:
            text = text.replace(f"({name}.rewrite_statement)", "(_read_a_statement)")
            needs_one_by_one = True
        if re.search(rf"\b{name}\.", text):
            sys.exit(f"{path}: '{name}' is still used in a way this script does not know")
    text = the_rule(text, path)
    text = the_attribute(text)
    if needs_one_by_one:
        text = text.rstrip("\n") + "\n\nfunc _read_a_statement(statement: Compiler.Statement) {\n    _visitor.read(statement, this)\n}\n"
    return text


for path in files():
    with open(path) as source:
        text = source.read()
    with open(path, "w") as source:
        source.write(changed(text, path))
    print(path)
