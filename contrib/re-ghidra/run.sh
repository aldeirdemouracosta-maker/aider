#!/usr/bin/env bash
# Decompile a binary with Ghidra (headless) and prepare chunks for aider.
# Usage: GHIDRA_HOME=/opt/ghidra ./run.sh BINARY [OUT_DIR] [TIMEOUT_SECONDS] [MAX_CHARS]
set -euo pipefail

binary="${1:?usage: run.sh BINARY [OUT_DIR] [TIMEOUT_SECONDS] [MAX_CHARS]}"
out="${2:-re-out}"
timeout="${3:-60}"
max_chars="${4:-24000}"
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

: "${GHIDRA_HOME:?set GHIDRA_HOME to the folder that contains 'support'}"
headless="$GHIDRA_HOME/support/analyzeHeadless"
[ -x "$headless" ] || { echo "analyzeHeadless not found in $GHIDRA_HOME/support" >&2; exit 1; }
[ -f "$binary" ] || { echo "Binary not found: $binary" >&2; exit 1; }

# Ghidra runs with its own working directory, so every path must be absolute.
mkdir -p "$out"
out="$(cd "$out" && pwd)"
binary="$(cd "$(dirname "$binary")" && pwd)/$(basename "$binary")"
mkdir -p "$out/ghidra-project"

"$headless" "$out/ghidra-project" re -import "$binary" -overwrite -deleteProject \
    -scriptPath "$here" -postScript ExportDecompiled.java "$out" "$timeout"

python3 "$here/ghidra_to_aider.py" "$out" --max-chars "$max_chars"
