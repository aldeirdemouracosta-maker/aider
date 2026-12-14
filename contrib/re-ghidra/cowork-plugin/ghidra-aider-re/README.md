# ghidra-aider-re

Cowork plugin with three skills for the `contrib/re-ghidra` tools of the aider fork:

| Skill | What it does |
|---|---|
| `run-ghidra-aider-workflow` | Checks prerequisites, runs Ghidra headless on a binary you own, prepares aider chunks |
| `review-renames` | Validates and independently reviews the LLM's `renames.json` before anything is applied |
| `test-re-pipeline` | Runs the unit tests and the compile check, and reports what was not verified |

Use only on software you own or are authorised to analyse.
