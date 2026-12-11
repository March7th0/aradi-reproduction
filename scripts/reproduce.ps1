# reproduce.ps1 - 复现 MiniMax 官方 ARADI artifact 的 5/6/7 轮密钥恢复
# 用法: pwsh -File scripts/reproduce.ps1
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$work = Join-Path $root "Research"
$logs = Join-Path $root "logs"
New-Item -ItemType Directory -Force -Path $logs | Out-Null
if (-not (Test-Path (Join-Path $work ".git"))) {
  git clone --depth 1 --filter=blob:none --sparse https://github.com/MiniMax-AI/Research.git $work
  git -C $work sparse-checkout set Cryptography/ARADI
}
$art = Join-Path $work "Cryptography/ARADI/artifacts"
if (-not (Test-Path $art)) { $art = Join-Path $work "Cryptography\ARADI\artifacts" }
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
  $script = Join-Path $art ($r.script + ".py")
  $log = Join-Path $logs ($r.log + ".log")
  Write-Host ("=== " + $r.log + " ===")
  $argList = $r.args
  $out = & $py $script @argList 2>&1
  $out | Out-File -FilePath $log -Encoding utf8
  $out | Write-Host
  Write-Host ("exit=" + $LASTEXITCODE + " log=" + $log)
}
Write-Host "完成: 结果见 logs/ 目录"