#!/usr/bin/env python3
"""Check a renames.json written by an LLM before anything is applied to Ghidra.

Usage:
    python validate_renames.py renames.json [--index OUT_DIR/index.json]

Exit status is 1 if any ERROR is found; WARN lines never fail the check.
"""

import argparse
import json
import re
import sys
from pathlib import Path

C_KEYWORDS = {
    "auto", "break", "case", "char", "const", "continue", "default", "do", "double",
    "else", "enum", "extern", "float", "for", "goto", "if", "inline", "int", "long",
    "register", "return", "short", "signed", "sizeof", "static", "struct", "switch",
    "typedef", "union", "unsigned", "void", "volatile", "while",
}  # fmt: skip
IDENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
PLACEHOLDER = re.compile(r"^(FUN|DAT|LAB|SUB|PTR|UNK|thunk_FUN)_[0-9a-fA-F]+$")
CONFIDENCE = {"low", "medium", "high"}


def validate(data, known_addresses=None):
    """Return (errors, warnings) as lists of strings."""
    errors, warnings = [], []
    if not isinstance(data, dict) or not isinstance(data.get("functions"), dict):
        return ['top level must be an object with a "functions" object'], []

    seen = {}
    for addr, entry in data["functions"].items():
        where = f"{addr}"
        if known_addresses is not None and addr not in known_addresses:
            errors.append(f"{where}: address is not in index.json")
        if not isinstance(entry, dict):
            errors.append(f"{where}: entry must be an object")
            continue

        name = entry.get("name")
        if name is not None:
            if not isinstance(name, str) or not IDENT.match(name):
                errors.append(f"{where}: {name!r} is not a valid C identifier")
            elif name in C_KEYWORDS:
                errors.append(f"{where}: {name!r} is a C keyword")
            elif PLACEHOLDER.match(name):
                warnings.append(f"{where}: {name!r} is still a Ghidra placeholder name")
            if isinstance(name, str):
                seen.setdefault(name, []).append(addr)

        confidence = entry.get("confidence")
        if confidence is None:
            warnings.append(f"{where}: no confidence given")
        elif confidence not in CONFIDENCE:
            errors.append(f"{where}: confidence must be one of {sorted(CONFIDENCE)}")
        elif confidence == "low":
            warnings.append(f"{where}: low confidence, review by hand")

        if "comment" in entry and not isinstance(entry["comment"], str):
            errors.append(f"{where}: comment must be a string")
        if name is None and "comment" not in entry:
            warnings.append(f"{where}: neither name nor comment")

    for name, addrs in seen.items():
        if len(addrs) > 1:
            errors.append(f"name {name!r} is used for several functions: {', '.join(addrs)}")
    return errors, warnings


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("renames", help="path to renames.json")
    parser.add_argument("--index", help="index.json from ExportDecompiled.java")
    args = parser.parse_args(argv)

    try:
        data = json.loads(Path(args.renames).read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as err:
        print(f"ERROR cannot read {args.renames}: {err}", file=sys.stderr)
        return 1

    known = None
    if args.index:
        index = json.loads(Path(args.index).read_text(encoding="utf-8"))
        known = {f["address"] for f in index["functions"]}

    errors, warnings = validate(data, known)
    for line in errors:
        print(f"ERROR {line}")
    for line in warnings:
        print(f"WARN  {line}")
    count = len(data.get("functions", {})) if isinstance(data, dict) else 0
    print(f"{count} entries, {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
