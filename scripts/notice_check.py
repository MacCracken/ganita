#!/usr/bin/env python3
"""notice_check.py: Sun's notices stand where they belong (1.6.2).

Usage: python3 -I -B scripts/notice_check.py [repo]

LICENSE-THIRD-PARTY has each notice under a line that names the files it is from and, in brackets, the function that
each became: "In s_tan.c (ganita_f64_tan):". src/math_advanced.cyr and dist/ganita.cyr have to hold the same pairs with
the same text, word for word, each above its function. Exit 1 with a line for each that is missing, changed or below.
"""
import pathlib
import re
import sys

RULE = "=" * 52


def notices(lines):
    """{(file, function): (line number of the closing rule, text)} of every notice in `lines`."""
    found = {}
    at = [i for i, line in enumerate(lines) if line == RULE]
    for first, last in zip(at[::2], at[1::2]):
        lead = " ".join(lines[max(0, first - 3):first])
        for pair in re.findall(r"(\w+\.c) \((\w+)\)", lead[lead.rfind("In "):]):
            found[pair] = (last, "\n".join(lines[first:last + 1]))
    return found


def main():
    root = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ".")
    want = notices((root / "LICENSE-THIRD-PARTY").read_text(encoding="utf-8").split("\n"))
    bad = []
    if not want or any("provided that this notice\nis preserved." not in text for _, text in want.values()):
        bad.append("LICENSE-THIRD-PARTY: no notice, or one that is cut short")
    for name in ("src/math_advanced.cyr", "dist/ganita.cyr"):
        lines = (root / name).read_text(encoding="utf-8").split("\n")
        have = notices([re.sub(r"^# ?", "", line) for line in lines])
        for (file, function) in sorted(want.keys() | have.keys()):
            what = f"{name}: the notice of {file} for {function}"
            if (file, function) not in have:
                bad.append(f"{what} is missing")
            elif (file, function) not in want:
                bad.append(f"{what} is not in LICENSE-THIRD-PARTY")
            elif have[file, function][1] != want[file, function][1]:
                bad.append(f"{what} is not LICENSE-THIRD-PARTY's")
            elif not any(line.startswith(f"fn {function}(") for line in lines[have[file, function][0]:]):
                bad.append(f"{what} does not stand above it")
    for line in bad:
        print(f"::error::{line}")
    if not bad:
        print(f"{len(want)} notices stand above their functions in src/ and dist/, as in LICENSE-THIRD-PARTY")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
