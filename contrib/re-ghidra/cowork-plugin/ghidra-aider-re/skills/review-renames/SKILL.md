---
name: review-renames
description: >
  This skill should be used when the user asks to "review the renames", "check
  renames.json", "validate the suggested function names", "are these Ghidra renames
  good", or before applying LLM-suggested names and comments back to a Ghidra project.
metadata:
  version: "0.1.0"
---

# Review suggested renames

`renames.json` is written by a language model and is a set of hypotheses. Review it
independently before anything is applied to a Ghidra project. Never apply renames
automatically.

## Steps

1. Locate `renames.json` and the matching `index.json` (same output directory).
2. Run the mechanical check first:
   `python validate_renames.py renames.json --index index.json` from `contrib/re-ghidra`.
   Report every ERROR (invalid identifier, C keyword, duplicate name, unknown address,
   bad confidence). Errors must be fixed before anything else.
3. For each remaining entry, compare the suggestion with the decompiled source in
   `functions/<address>_*.c`. Judge independently of the model's own explanation:
   - Is the name supported by evidence in the code (strings, constants, called
     functions, data flow), or is it a guess that sounds plausible?
   - Does the comment claim behaviour the code does not show?
   - Is the confidence honest? Downgrade overconfident entries.
   - Does the name conflict with what callers and callees suggest?
4. Sort the entries into three groups: accept, accept with changes (give the corrected
   name or comment), and reject (give the reason).
5. Present the report grouped that way. Quote the line of code that supports or
   contradicts each non-obvious judgement.
6. Ask the user which group to keep before writing any file. If they approve, write a
   reviewed copy as `renames.reviewed.json` and leave the original untouched.

## Rules

- Separate what the code shows from what is inferred, and say which is which.
- If the source file for an entry is missing or empty, mark the entry "not reviewable"
  instead of guessing.
- Do not apply names to Ghidra; the apply step is outside this plugin.
