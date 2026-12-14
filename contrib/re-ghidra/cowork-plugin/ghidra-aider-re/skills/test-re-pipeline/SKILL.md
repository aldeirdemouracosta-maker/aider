---
name: test-re-pipeline
description: >
  This skill should be used when the user asks to "test the Ghidra pipeline", "run the
  re-ghidra tests", "check that the export still works", "verify contrib/re-ghidra",
  or after changing ExportDecompiled.java, ghidra_to_aider.py, validate_renames.py or
  the run scripts.
metadata:
  version: "0.1.0"
---

# Test the re-ghidra pipeline

Report exactly what was and was not verified. A green unit-test run does not prove the
Ghidra script works.

## Steps

1. From the aider checkout, run `python -m pytest contrib/re-ghidra/tests -q`.
   Report the pass/fail counts. On failure, show the failing assertion and explain the
   cause before suggesting a fix.
2. If the user changed `ExportDecompiled.java`, check that it still compiles against
   the Ghidra API. This needs a Ghidra source checkout (`NationalSecurityAgency/ghidra`):
   run `javac -proc:none -implicit:none -d OUT -sourcepath <all Ghidra src/main/java
   dirs> ExportDecompiled.java` and read only the errors that mention
   `ExportDecompiled.java`. Errors about missing third-party packages in Ghidra's own
   classes are expected without its dependencies and are not failures of the script.
   To confirm the check is effective, break a method name on a copy and make sure
   javac reports it.
3. If `GHIDRA_HOME` and a small test binary are available, run the full workflow and
   confirm that `index.json`, `functions/*.c` and `chunks/manifest.json` exist and that
   the function counts are plausible. If they are not available, say clearly that the
   end-to-end run was not performed.
4. Syntax-check the shell wrapper with `bash -n run.sh`. State that `run.ps1` is
   untested unless it was actually run on Windows.

## Report format

End with a table of checks: unit tests, Java compile, end-to-end run, run.sh, run.ps1.
Mark each as passed, failed or not run, with the reason for "not run".
