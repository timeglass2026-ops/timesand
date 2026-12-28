# sor5.ps1 : waits for film 4, installs the film 5 scripts, previews into el5, full shots into v6. Progress in oldal\sor5.txt
$k = 'E:\Claude App\motor'; $f = "$k\ki\film3d"; $log = "$f\oldal\sor5.txt"; $ver = '1798454334-0d9c'; $skip = "$f\oldal\kihagy.txt"
function Write-Sor($x) { foreach ($l in @($x)) { [IO.File]::AppendAllText($log, "$l`r`n"); $l } }
function Invoke-Kozbe { $q = "$f\oldal\kozbe.ps1"; if (Test-Path $q) { $run = "$f\oldal\kozbe_$(Get-Date -Format HHmmss).ps1"; Move-Item $q $run; Write-Sor '=== KOZBE'; Write-Sor (& $run); Write-Sor 'DONE KOZBE' } }
[IO.File]::WriteAllText($log, '')
while (-not (Select-String -Path "$f\oldal\sor4.txt" -Pattern '^QUEUE (READY|STOPPED)' -Quiet)) { Start-Sleep -Seconds 5 }
if (Select-String -Path "$f\oldal\sor4.txt" -Pattern '^QUEUE STOPPED' -Quiet) { Write-Sor 'QUEUE STOPPED: film 4 did not finish'; exit 1 }
$r = & "$k\test\telepit.ps1" ([IO.File]::ReadAllText("$k\test\film5_sums.txt")); Write-Sor $r
if (-not ($r -match '^installed')) { Write-Sor 'QUEUE STOPPED at install'; exit 1 }
$shots = @(@('s51', 0, 161), @('s54', 3, 182), @('s57', 3, 200), @('s52', 3, 128), @('s53', 3, 116), @('s55', 3, 173), @('s56', 3, 221), @('s58', 3, 248))
foreach ($x in $shots | Sort-Object { $_[0] }) {
  Invoke-Kozbe; Write-Sor "=== $($x[0]) el5"; $r = & "$k\test\el.ps1" "$($x[0]):$($x[1])-$($x[2])" el5; Write-Sor $r
  if ($r -match '^EL READY') { Write-Sor "DONE el5 $($x[0])" } else { Write-Sor "PREVIEW FAILED $($x[0])" }
}
foreach ($x in $shots) {
  Invoke-Kozbe
  if ((Test-Path $skip) -and ((Get-Content $skip) -contains $x[0])) { Write-Sor "SKIPPED $($x[0])"; continue }
  $r = & "$k\test\egesz.ps1" $x[0] $x[1] $x[2] 1 v6 $ver 0; Write-Sor $r
  if (-not ($r -match '^brightness:')) { Write-Sor "QUEUE STOPPED at $($x[0])"; exit 1 }
  Write-Sor (& "$k\test\ugras.ps1" $x[0] .5 v6); Write-Sor "DONE $($x[0])"
}
Write-Sor 'QUEUE READY'