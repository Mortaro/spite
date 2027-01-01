"""Rewrites the lines the tests expect from the compiler into the form of mortaro/spite#1601.

A fix says its new code first and its reason after it; the next line of a kind, in the order of the list, is short. It
changes only the expected lines of errors and fixes, never what a test asks. Run it from the repository's folder:

    python3 compiler/scripts/short_messages.py tests

It prints how many lines it changed in each file.
"""

import re
import sys
from pathlib import Path

QUOTE = "'"
WORD = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_")
OPENING = "([{"
LITERAL = re.compile(r'"(?:[^"\\]|\\.)*"')
LINE = re.compile(r"^(?P<place>.*?: )(?P<mark>fixed|error): (?P<text>.*)$")


def ends_in_a_word(piece):
    return piece != "" and piece[-1] in WORD


def starts_with_a_word(piece):
    return piece != "" and piece[0] in WORD


def opens(earlier, later):
    if earlier == "" or earlier.endswith(" "):
        return True
    return earlier[-1] in OPENING and starts_with_a_word(later)


def quotes_after(open_quotes, earlier, later):
    if ends_in_a_word(earlier) and starts_with_a_word(later):
        return open_quotes
    if opens(earlier, later):
        return open_quotes + 1
    if open_quotes == 0:
        return 0
    return open_quotes - 1


def spans(text):
    """The parts of a message, each with whether it is quoted code: Diagnostics.MessageParts."""
    found = []
    pieces = text.split(QUOTE)
    open_quotes = 0
    span = ""
    for index, piece in enumerate(pieces):
        if index > 0:
            after = quotes_after(open_quotes, pieces[index - 1], piece)
            if open_quotes == 0 and after > 0:
                if span:
                    found.append((span, False))
                span = QUOTE
            elif open_quotes > 0 and after == 0:
                found.append((span + QUOTE, True))
                span = ""
            else:
                span += QUOTE
            open_quotes = after
        span += piece
    if span:
        found.append((span, False))
    return found


def kind(text):
    return "".join("''" if quoted else span for span, quoted in spans(text))


def quoted(text):
    names = []
    for span, is_quoted in spans(text):
        if is_quoted and span not in names:
            names.append(span)
    return names


def with_the_new_code_first(text):
    at = -1
    position = 0
    for span, is_quoted in spans(text):
        inside = span.find("; ")
        if not is_quoted and inside >= 0:
            at = position + inside
            break
        position += len(span)
    if at < 0:
        return text
    reason, action = text[:at], text[at + 2:]
    if reason == "" or action == "":
        return text
    return action + ": " + reason


def words_before(text):
    """Diagnostics.Advice.words_before: the text before the first ': ' outside quotes."""
    pieces = text.split(QUOTE)
    open_quotes = 0
    before = ""
    for index, piece in enumerate(pieces):
        if index > 0:
            open_quotes = quotes_after(open_quotes, pieces[index - 1], piece)
            before += QUOTE
        at = piece.find(": ")
        if open_quotes == 0 and at >= 0:
            return before + piece[:at]
        before += piece
    return text


def without_its_place(text):
    """The end a test may still write, ' (as above)' or ' (in Shop.sell)': kept as it is, and tests/answers.spite takes it."""
    if text.endswith(" (as above)"):
        return text[: -len(" (as above)")], " (as above)"
    at = text.rfind(" (in ")
    if at >= 0 and text.endswith(")"):
        return text[:at], text[at:]
    return text, ""


def in_order(mark, text):
    if mark == "fixed":
        return with_the_new_code_first(text)
    return text


def short_of(first_quoted, ordered):
    head = words_before(ordered)
    tail = ordered[len(head):]
    differing = [name for name in quoted(tail) if name not in first_quoted and name not in head]
    if not differing:
        return head
    return head + " (" + ", ".join(differing) + ")"


def rewritten_group(lines):
    told = {}
    changed = []
    for line in lines:
        match = LINE.match(line)
        if not match:
            changed.append(line)
            continue
        text, inside = without_its_place(match["text"])
        ordered = in_order(match["mark"], text)
        head = words_before(ordered)
        tail = ordered[len(head):]
        key = kind(text)
        if key not in told:
            told[key] = quoted(tail)
            shown = ordered
        else:
            shown = short_of(told[key], ordered)
        if shown == text:
            changed.append(line)
        else:
            changed.append(match["place"] + match["mark"] + ": " + shown + inside)
    return changed


def decoded(literal):
    inner = literal[1:-1]
    text = re.sub(r"\\(.)", lambda found: found.group(1), inner)
    return text


def encoded(text):
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"').replace("{", "\\{") + '"'


def rewrite_file(path):
    """Rewrites each list of expected lines, also one written with a line for each string."""
    source = path.read_text()
    source_lines = source.split("\n")
    found_lines = []
    for source_line in source_lines:
        literals = list(LITERAL.finditer(source_line))
        texts = [decoded(found.group(0)) for found in literals]
        kept = [index for index, text in enumerate(texts) if LINE.match(text) and encoded(text) == literals[index].group(0)]
        found_lines.append((literals, texts, kept))
    count = 0
    out_lines = list(source_lines)
    number = 0
    while number < len(source_lines):
        if not found_lines[number][2]:
            number += 1
            continue
        group = [number]
        if "[" not in source_lines[number] or "]" not in source_lines[number][source_lines[number].index("["):]:
            while number + 1 < len(source_lines) and source_lines[number + 1].strip().startswith('"'):
                number += 1
                group.append(number)
        texts = [found_lines[line][1][index] for line in group for index in found_lines[line][2]]
        new_texts = iter(rewritten_group(texts))
        for line in group:
            literals, old_texts, kept = found_lines[line]
            source_line = source_lines[line]
            pieces = []
            last = 0
            for index, found in enumerate(literals):
                pieces.append(source_line[last:found.start()])
                if index in kept:
                    new = next(new_texts)
                    if new != old_texts[index]:
                        count += 1
                    pieces.append(encoded(new))
                else:
                    pieces.append(found.group(0))
                last = found.end()
            pieces.append(source_line[last:])
            out_lines[line] = "".join(pieces)
        number += 1
    if count:
        path.write_text("\n".join(out_lines))
    return count


def main():
    total = 0
    for root in sys.argv[1:]:
        for path in sorted(Path(root).rglob("*.spite")):
            if not path.is_file() or "/." in str(path.relative_to(root)) or path.name == "message_tests.spite":
                continue
            count = rewrite_file(path)
            if count:
                print(f"{count}\t{path}")
                total += count
    print(f"{total}\tlines changed")


if __name__ == "__main__" and sys.argv[1:2] != ["--settle"]:
    main()


def settle(output_path, tests_root):
    """After a run: where the compiler explained a kind again after a restart, or first at another place of a list.

    For each failing test that printed "the compiler said:", every expected line is matched with a printed line at the same
    place and of the same kind, which must be its full form or a short one. Only then the expected line takes the printed one.
    A test where any line doesn't match stays as it is and is named.
    """
    said = {}
    name = None
    for line in Path(output_path).read_text().split("\n"):
        if line.startswith("fail "):
            name = line.split(".")[-1]
            said[name] = []
        elif line.startswith("pass "):
            name = None
        elif name and line.startswith("    ") and LINE.match(line[4:]):
            said[name].append(line[4:])
    for test, printed in said.items():
        if not printed:
            continue
        for path in sorted(Path(tests_root).glob("*/*_tests.spite")):
            source = path.read_text()
            start = source.find("func " + test + "(")
            if start < 0:
                continue
            end = source.index("\n}", start)
            body = source[start:end]
            literals = [found for found in LITERAL.finditer(body) if LINE.match(decoded(found.group(0)))]
            used = set()
            replaced = []
            for found in literals:
                wanted = decoded(found.group(0))
                match = LINE.match(wanted)
                text, inside = without_its_place(match["text"])
                full = text
                head = words_before(full)
                names_at = head.rfind(" ('")
                if names_at >= 0 and head.endswith("')"):
                    head = head[:names_at]
                choice = None
                for index, got in enumerate(printed):
                    if index in used:
                        continue
                    got_match = LINE.match(got)
                    if got_match["place"] != match["place"] or got_match["mark"] != match["mark"]:
                        continue
                    got_text, _ = without_its_place(got_match["text"])
                    is_a_form = got_text == full or got_text == head or got_text.startswith(head + " ('") or got_text.startswith(head + ": ")
                    if is_a_form and (set(quoted(full)) <= set(quoted(got_text)) or set(quoted(got_text)) <= set(quoted(full))):
                        choice = index
                        break
                if choice is None:
                    replaced = None
                    break
                used.add(choice)
                got_text, _ = without_its_place(LINE.match(printed[choice])["text"])
                replaced.append((found, match["place"] + match["mark"] + ": " + got_text + inside))
            if replaced is None:
                print(f"not settled\t{test}")
                break
            changed = body
            for found, new in reversed(replaced):
                changed = changed[: found.start()] + encoded(new) + changed[found.end():]
            if changed != body:
                path.write_text(source[:start] + changed + source[end:])
                print(f"settled\t{test}\t{sum(1 for found, new in replaced if decoded(found.group(0)) != new)} lines")
            break


if __name__ == "__main__" and len(sys.argv) > 2 and sys.argv[1] == "--settle":
    settle(sys.argv[2], sys.argv[3])
