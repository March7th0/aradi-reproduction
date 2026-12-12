# End-to-end reproduction of the ARADI claim-verifier experiment.
#
#   powershell -File scripts/run.ps1
#   powershell -File scripts/run.ps1 -SkipValidation
#
# Requirements: Python 3.8+ (standard library only) and a C99 compiler. The
# commands below use zig cc (pip install ziglang) because it needs no system
# toolchain; any C99 compiler works if you adjust the build lines.
#
# Model sampling is not automated: results/claims/raw/*.txt are the raw replies
# of the four model arms, results/claims/*.json are the same replies with the
# runtime envelope stripped, and results/claims/manifest.json records the
# session that produced each one. See README.md for the sampling protocol.

param([switch]$SkipValidation)

$root = Split-Path -Parent $PSScriptRoot
$cc = @("-std=c99", "-O3", "-Wall", "-Wextra")

function Step($name) { Write-Host ("=== " + $name) }

Step "generate vectors from the official artifact"
python "$root\tools\gen_vectors.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "build"
foreach ($t in @("selftest", "diffcount", "exactdiff")) {
    python -m ziglang cc @cc "$root\src\$t.c" -o "$root\src\$t.exe" -lm
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Step "self-tests"
& "$root\src\selftest.exe"
if ($LASTEXITCODE -ne 0) { exit 1 }
& "$root\src\exactdiff.exe" --selftest | Select-Object -First 1
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "ground truth (480 single-column exact maxima, 111600 two-column bounds)"
python "$root\tools\run_baseline.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

if (-not $SkipValidation) {
    Step "empirical validation of the exact engine (about 6 minutes)"
    python "$root\tools\validate_empirical.py"
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Step "normalise the stored model replies"
python "$root\tools\normalize_claims.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "check the sampling protocol"
python "$root\tools\check_protocol.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "verify the model claims"
python "$root\tools\verify_claims.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "audit the sampling sessions"
python "$root\tools\audit_sessions.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "aggregate"
python "$root\tools\analyze.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "linear side: build"
foreach ($t in @("exactlin", "linsample")) {
    python -m ziglang cc @cc "$root\src\$t.c" -o "$root\src\$t.exe" -lm
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Step "linear side: self-test (2601 checks)"
& "$root\src\exactlin.exe" --selftest | Select-Object -First 1
if ($LASTEXITCODE -ne 0) { exit 1 }

Step "linear ground truth (480 single-column exact maxima, 111600 two-column bounds)"
python "$root\tools\run_lin_baseline.py"
if ($LASTEXITCODE -ne 0) { exit 1 }

if (-not $SkipValidation) {
    Step "empirical validation of the exact linear engine"
    python "$root\tools\validate_linear.py"
    if ($LASTEXITCODE -ne 0) { exit 1 }
}

Write-Host "done"
