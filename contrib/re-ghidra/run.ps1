<#
.SYNOPSIS
  Decompile a binary with Ghidra (headless) and prepare chunks for aider.
.EXAMPLE
  $env:GHIDRA_HOME = "C:\ghidra_12.0_PUBLIC"
  .\run.ps1 -Binary C:\meus\programa.exe -Out C:\re\programa
#>
param(
    [Parameter(Mandatory = $true)][string]$Binary,
    [string]$Out = "re-out",
    [string]$GhidraDir = $env:GHIDRA_HOME,
    [int]$Timeout = 60,
    [int]$MaxChars = 24000
)

$ErrorActionPreference = "Stop"

if (-not $GhidraDir) { throw "Set GHIDRA_HOME or pass -GhidraDir (the folder that contains 'support')." }
$headless = Join-Path $GhidraDir "support\analyzeHeadless.bat"
if (-not (Test-Path $headless)) { throw "analyzeHeadless.bat not found in $GhidraDir\support" }
if (-not (Test-Path $Binary)) { throw "Binary not found: $Binary" }

# Ghidra runs with its own working directory, so every path must be absolute.
New-Item -ItemType Directory -Force -Path $Out | Out-Null
$Out = (Resolve-Path $Out).Path
$Binary = (Resolve-Path $Binary).Path
$project = Join-Path $Out "ghidra-project"
New-Item -ItemType Directory -Force -Path $project | Out-Null

& $headless $project "re" -import $Binary -overwrite -deleteProject `
    -scriptPath $PSScriptRoot -postScript ExportDecompiled.java $Out $Timeout
if ($LASTEXITCODE -ne 0) { throw "analyzeHeadless failed with exit code $LASTEXITCODE" }

python (Join-Path $PSScriptRoot "ghidra_to_aider.py") $Out --max-chars $MaxChars
