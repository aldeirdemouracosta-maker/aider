#!/usr/bin/env python3
"""Turn the output of ExportDecompiled.java into chunks that fit an LLM context.

Functions are ordered bottom-up over the call graph (callees before callers), so
that by the time a caller is analysed, the functions it uses have already been
looked at. They are then packed into chunk files of bounded size.

Usage:
    python ghidra_to_aider.py OUT_DIR [--max-chars 24000] [--min-lines 3]

Writes OUT_DIR/chunks/chunk_NNN.c, OUT_DIR/chunks/manifest.json and
OUT_DIR/PROMPT.md.
"""

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class Func:
    name: str
    address: str
    file: str | None
    lines: int
    thunk: bool = False
    external: bool = False
    callees: list = field(default_factory=list)
    callers: list = field(default_factory=list)
    code: str = ""


def load_functions(out_dir):
    """Read index.json and attach the decompiled source to each function."""
    out_dir = Path(out_dir)
    index = json.loads((out_dir / "index.json").read_text(encoding="utf-8"))
    funcs = {}
    for entry in index["functions"]:
        func = Func(
            name=entry["name"],
            address=entry["address"],
            file=entry.get("file"),
            lines=entry.get("lines", 0),
            thunk=entry.get("thunk", False),
            external=entry.get("external", False),
            callees=entry.get("callees", []),
            callers=entry.get("callers", []),
        )
        if func.file:
            func.code = (out_dir / func.file).read_text(encoding="utf-8", errors="replace")
        funcs[func.address] = func
    return funcs


def order_bottom_up(funcs):
    """Return addresses with callees before callers. Cycles are broken arbitrarily."""
    visited = set()
    order = []

    def visit(root):
        # Iterative DFS post-order, so deep call chains don't hit the recursion limit.
        stack = [(root, iter(sorted(funcs[root].callees)))]
        visited.add(root)
        while stack:
            addr, children = stack[-1]
            for child in children:
                if child in funcs and child not in visited:
                    visited.add(child)
                    stack.append((child, iter(sorted(funcs[child].callees))))
                    break
            else:
                order.append(addr)
                stack.pop()

    # Start from functions nobody calls (entry points), then pick up whatever is left.
    roots = sorted(a for a, f in funcs.items() if not f.callers)
    for addr in roots + sorted(funcs):
        if addr not in visited:
            visit(addr)
    return order


def select(funcs, order, min_lines=3, keep_thunks=False):
    """Keep functions that have source and are worth analysing."""
    selected = []
    for addr in order:
        f = funcs[addr]
        if not f.code or f.external:
            continue
        if f.thunk and not keep_thunks:
            continue
        if f.lines < min_lines:
            continue
        selected.append(f)
    return selected


def render(func):
    callees = ", ".join(func.callees) if func.callees else "-"
    callers = ", ".join(func.callers) if func.callers else "-"
    header = (
        f"/* ==== {func.address} {func.name}\n"
        f"   callers: {callers}\n"
        f"   callees: {callees} ==== */\n"
    )
    return header + func.code.rstrip("\n") + "\n\n"


def build_chunks(funcs, max_chars=24000):
    """Pack functions, in the given order, into chunks of at most max_chars.

    A function larger than max_chars gets a chunk of its own rather than being cut.
    """
    chunks = []
    current, size = [], 0
    for func in funcs:
        text = render(func)
        if current and size + len(text) > max_chars:
            chunks.append(current)
            current, size = [], 0
        current.append((func, text))
        size += len(text)
    if current:
        chunks.append(current)
    return chunks


PROMPT = """\
You are helping with reverse engineering of software that I own or am authorised to
analyse. The attached files are decompiled C produced by Ghidra. Names such as
FUN_00401a30 or local_18 are placeholders, not real names.

Work through the chunk files in order. Functions are ordered callees-first, so earlier
functions are the building blocks of later ones.

For each function:
1. Say what it does in one or two sentences.
2. Suggest a better name, better names for its parameters and key local variables, and
   a short comment. Base every suggestion on evidence in the code (strings, constants,
   calls, data flow).
3. Say how confident you are (low / medium / high) and why. If you are guessing, say
   so. Do not invent behaviour that the code does not show.

Write the suggestions to `renames.json` in this shape, using the function addresses as
keys. These are suggestions to be reviewed by a human, not facts:

{
  "functions": {
    "00401a30": {
      "name": "parse_header",
      "comment": "Validates the magic bytes and reads the length field.",
      "confidence": "medium"
    }
  }
}
"""


def write_outputs(out_dir, chunks):
    out_dir = Path(out_dir)
    chunk_dir = out_dir / "chunks"
    chunk_dir.mkdir(exist_ok=True)
    # Remove stale chunks from a previous run with different settings.
    for old in chunk_dir.glob("chunk_*.c"):
        old.unlink()

    manifest = []
    for i, chunk in enumerate(chunks, start=1):
        name = f"chunk_{i:03d}.c"
        (chunk_dir / name).write_text("".join(text for _, text in chunk), encoding="utf-8")
        manifest.append(
            {
                "file": name,
                "functions": [f.address for f, _ in chunk],
                "chars": sum(len(text) for _, text in chunk),
            }
        )
    (chunk_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (out_dir / "PROMPT.md").write_text(PROMPT, encoding="utf-8")
    return manifest


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("out_dir", help="directory written by ExportDecompiled.java")
    parser.add_argument("--max-chars", type=int, default=24000, help="max size of a chunk")
    parser.add_argument("--min-lines", type=int, default=3, help="skip tiny functions")
    parser.add_argument("--keep-thunks", action="store_true", help="include thunk functions")
    args = parser.parse_args(argv)

    if not (Path(args.out_dir) / "index.json").is_file():
        print(f"error: {args.out_dir}/index.json not found", file=sys.stderr)
        return 1

    funcs = load_functions(args.out_dir)
    order = order_bottom_up(funcs)
    selected = select(funcs, order, args.min_lines, args.keep_thunks)
    manifest = write_outputs(args.out_dir, build_chunks(selected, args.max_chars))

    print(f"{len(funcs)} functions in index, {len(selected)} selected, {len(manifest)} chunks")
    if manifest:
        print(
            f"Next: cd {args.out_dir} && "
            f"aider --read PROMPT.md --read chunks/{manifest[0]['file']} renames.json"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
