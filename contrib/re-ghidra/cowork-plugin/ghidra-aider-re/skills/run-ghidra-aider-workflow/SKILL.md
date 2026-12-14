---
name: run-ghidra-aider-workflow
description: >
  This skill should be used when the user asks to "decompile a binary with Ghidra",
  "run the Ghidra aider workflow", "prepare chunks for aider", "analyse this binary
  with aider", or wants to start reverse-engineering software they own or are
  authorised to analyse using the contrib/re-ghidra tools.
metadata:
  version: "0.1.0"
---

# Run the Ghidra -> aider workflow

Drive the scripts in `contrib/re-ghidra` of the user's aider checkout. Never run them
against software the user has not said they own or are authorised to analyse (own code,
authorised security research, CTF, interoperability). If authorisation is unclear, ask
before running anything.

## Steps

1. Locate `contrib/re-ghidra` (search for `ExportDecompiled.java`). If it is missing,
   tell the user which branch contains it (`feature/re-ghidra` of their fork) and stop.
2. Check the prerequisites and report any that are missing instead of guessing:
   - `GHIDRA_HOME` points at a folder containing `support/analyzeHeadless`
     (`analyzeHeadless.bat` on Windows).
   - JDK 21 (`java -version`) and Python 3.10+.
   - `aider` is installed.
3. Confirm the binary path and an output directory with the user.
4. Run `run.sh BINARY OUT_DIR` (Linux/macOS) or `run.ps1 -Binary ... -Out ...`
   (Windows). Pass a larger `-Timeout` for big binaries.
5. Read the last lines of the output. Report the counts (functions in the index,
   selected, chunks). If Ghidra failed, show the first real error and the exit code;
   do not retry blindly.
6. Give the user the exact aider command the script printed, in a code block.
   Explain that `PROMPT.md` and the chunk are read-only and `renames.json` is the
   editable file.

## Rules

- Do not claim the analysis is correct. Chunks are ordered callees-first, but function
  names come from a language model and are hypotheses.
- The export script has only been compiled against the Ghidra 12.3 API, never run
  against a real install by the author. If it fails inside Ghidra, say so and show the
  error rather than editing the script to hide it.
- Keep generated output (`functions/`, `chunks/`, the Ghidra project) out of git.
