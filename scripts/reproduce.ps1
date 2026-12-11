# reproduce.ps1 - reproduce the upstream MiniMax ARADI artifacts (5R-9R key recovery + algebra audits)
# Usage: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\reproduce.ps1
# Note: this file is intentionally ASCII-only so that Windows PowerShell 5.1 parses it
#       correctly regardless of the file encoding it assumes.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$work = Join-Path $root "Research"
$logs = Join-Path $root "logs"
$shim = Join-Path $PSScriptRoot "aradi_win_shim.h"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
if (-not (Test-Path (Join-Path $work ".git"))) {
  git clone --depth 1 --filter=blob:none --sparse https://github.com/MiniMax-AI/Research.git $work
  git -C $work sparse-checkout set Cryptography/ARADI
}
$art = Join-Path $work "Cryptography/ARADI/artifacts"
if (-not (Test-Path $art)) { $art = Join-Path $work "Cryptography\ARADI\artifacts" }
# Native tools (python / C compiler) legitimately write to stderr - e.g. the
# posix_memalign probe below is EXPECTED to fail on Windows toolchains - so we must
# not let $ErrorActionPreference = "Stop" turn that into a terminating error.
$ErrorActionPreference = "Continue"
$env:PYTHONDONTWRITEBYTECODE = "1"
$env:OMP_NUM_THREADS = "1"
$env:OPENBLAS_NUM_THREADS = "1"
$env:MKL_NUM_THREADS = "1"
$py = "python"
if (-not (Get-Command $py -ErrorAction SilentlyContinue)) { $py = "py" }

$runs = @(
  @{ script = "verify_algebra_and_audit"; log = "01_verify_algebra_and_audit"; args = @() },
  @{ script = "attack_5r_lowdata"; log = "02_attack_5r_lowdata"; args = @("--trials-6cp", "25", "--trials-4cp", "2", "--seed", "20260409") },
  @{ script = "attack_6r_48cp"; log = "03_attack_6r_48cp"; args = @("--trials", "2", "--seed", "20260409") },
  @{ script = "attack_7r_fht"; log = "04_attack_7r_fht"; args = @("--trials", "2", "--seed", "20260409") },
  @{ script = "verify_higher_rounds"; log = "05_verify_higher_rounds"; args = @() }
)
foreach ($r in $runs) {
  $scriptPath = Join-Path $art ($r.script + ".py")
  $log = Join-Path $logs ($r.log + ".log")
  Write-Host ("=== " + $r.log + " ===")
  $argList = $r.args
  $out = & $py $scriptPath @argList 2>&1
  $out | Out-File -FilePath $log -Encoding utf8
  $out | Write-Host
  Write-Host ("exit=" + $LASTEXITCODE + " log=" + $log)
}

# ---------------- C99 stages: 8-round MITM and 9-round nested-WHT kernel ----------------
$ccCmd = $null
foreach ($cand in @(@("gcc"), @("cc"), @("clang"), @("python", "-m", "ziglang", "cc"))) {
  if (Get-Command $cand[0] -ErrorAction SilentlyContinue) { $ccCmd = $cand; break }
}
if (-not $ccCmd) {
  Write-Host "No C compiler found (gcc / cc / clang / python -m ziglang cc); skipping 8R and 9R"
  Write-Host "Install one with: pip install ziglang"
  exit 0
}
$ccExe = $ccCmd[0]
$ccPre = @()
if ($ccCmd.Count -gt 1) { $ccPre = $ccCmd[1..($ccCmd.Count - 1)] }
Write-Host ("C compiler: " + ($ccCmd -join " "))

$scratch = Join-Path $env:TEMP ("aradi-" + [guid]::NewGuid().ToString("N").Substring(0, 8))
New-Item -ItemType Directory -Force -Path $scratch | Out-Null

# Probe whether this toolchain provides POSIX posix_memalign (upstream 8R source relies on it)
$probeC = Join-Path $scratch "probe_posix.c"
@'
#define _POSIX_C_SOURCE 200809L
#include <stdlib.h>
#include <time.h>
int main(void) {
  void *p = 0;
  if (posix_memalign(&p, 64, 64) == 0) free(p);
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return 0;
}
'@ | Set-Content -Path $probeC -Encoding ASCII
$probeExe = Join-Path $scratch "probe_posix.exe"
& $ccExe @ccPre -std=c99 -O2 $probeC -o $probeExe 2>&1 | Out-Null
$needShim = ($LASTEXITCODE -ne 0)
Write-Host ("posix_memalign available: " + (-not $needShim))

# Windows CreateProcess only launches a file that carries the .exe suffix, so the
# build output name must include it there (harmless elsewhere).
$exeSuffix = ""
if ($env:OS -eq "Windows_NT") { $exeSuffix = ".exe" }
$cflags = @("-std=c99", "-O3", "-Wall", "-Wextra", "-march=native")
$stages = @(
  @{ src = "attack_8r_mitm.c"; exe = "attack_8r_mitm"; log = "06_attack_8r_mitm"; args = @("--trials", "10", "--seed", "20260409"); shim = $true },
  @{ src = "attack_9r_nested_fht.c"; exe = "attack_9r_nested_fht"; log = "07_attack_9r_nested_fht"; args = @("--trials", "20", "--kbits", "0", "--cubes", "5", "--shifts", "16"); shim = $false }
)
foreach ($s in $stages) {
  $srcFile = Join-Path $art $s.src
  $exeFile = Join-Path $scratch ($s.exe + $exeSuffix)
  $logFile = Join-Path $logs ($s.log + ".log")
  $build = $cflags
  if ($s.shim -and $needShim) { $build = $cflags + @("-include", $shim) }
  Write-Host ("=== " + $s.log + " (build) ===")
  & $ccExe @ccPre @build $srcFile -o $exeFile -lm 2>&1 | Write-Host
  if ($LASTEXITCODE -ne 0) { Write-Host ("BUILD FAILED, skipping: " + $s.src); continue }
  $a = $s.args
  $out = & $exeFile @a 2>&1
  $out | Out-File -FilePath $logFile -Encoding utf8
  $out | Write-Host
  if (-not $out -or @($out).Count -eq 0) { Write-Host ("WARNING: no output captured from " + $s.exe) }
  Write-Host ("exit=" + $LASTEXITCODE + " log=" + $logFile)
}
try { Remove-Item -LiteralPath $scratch -Recurse -Force -ErrorAction SilentlyContinue } catch {}
Write-Host "DONE: see logs/ directory"
