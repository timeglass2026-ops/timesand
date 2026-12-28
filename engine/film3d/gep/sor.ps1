# sor.ps1 : a whole film without a break: all previews, then all full shots. Every drawing runs under orzo.py (vontat.py starts it).
#   sor.ps1 -Name film6 -Scenes film3d_6 -Shots 's601:3-273;s602:3-43' -Preview el7 -Final v7 -Version '1798456609-5e4f' [-After OTHERLOG] [-Order 's602;s601']
# -Shots    shot:first-last, or shot:first-last:from = draw again from picture "from" on; the old pictures and pieces go to regi\ first
# -Preview  '' = no previews;  -Final '' = previews only;  -After  log of the queue to wait for
# Progress in oldal\sor_NAME.txt: "DONE el sNN", "DONE sNN", "FAILED sNN", "SKIPPED sNN", at the end "QUEUE READY" or "QUEUE STOPPED ...".
# oldal\kihagy_NAME.txt : shots to leave out, one per line; read before every full shot, so it can be written while the queue runs.
# oldal\kozbe_NAME.ps1  : a small job to run once before the next shot.
param([Parameter(Mandatory)][string]$Name, [Parameter(Mandatory)][string]$Scenes, [Parameter(Mandatory)][string]$Shots, [string]$Preview = '', [string]$Final = '', [Parameter(Mandatory)][string]$Version, [string]$Order = '', [string]$After = '')
$k = 'E:\Claude App\motor'; $f = "$k\ki\film3d"; $log = "$f\oldal\sor_$Name.txt"; $skip = "$f\oldal\kihagy_$Name.txt"; $job = "$f\oldal\kozbe_$Name.ps1"
function Write-Sor($x) { foreach ($l in @($x)) { [IO.File]::AppendAllText($log, "$l`r`n"); $l } }
function Stop-Sor($why) { Write-Sor "QUEUE STOPPED $why"; exit 1 }
function Invoke-Kozbe { if (Test-Path $job) { $run = "$f\oldal\kesz_$Name`_$(Get-Date -Format HHmmss).ps1"; Move-Item $job $run; Write-Sor '=== KOZBE'; Write-Sor (& $run); Write-Sor 'DONE KOZBE' } }
[IO.File]::WriteAllText($log, '')
$list = @(foreach ($x in $Shots.Split(';')) { if ($x -notmatch '^(s\d+):(\d+)-(\d+)(?::(\d+))?$') { Stop-Sor "bad shot '$x'" }; [pscustomobject]@{ s = $Matches[1]; a = [int]$Matches[2]; b = [int]$Matches[3]; from = $(if ($Matches[4]) { [int]$Matches[4] } else { -1 }) } })
foreach ($x in $list) { if (-not (Test-Path "$k\$Scenes\$($x.s).py")) { Stop-Sor "no scene file $Scenes\$($x.s).py" } }
if ($After) {
  while (-not (Select-String -Path $After -Pattern '^QUEUE (READY|STOPPED)' -Quiet -ErrorAction SilentlyContinue)) { Start-Sleep -Seconds 5 }
  if (Select-String -Path $After -Pattern '^QUEUE STOPPED' -Quiet) { Stop-Sor 'the queue before did not finish' }
}
if ($Preview) {
  foreach ($x in $list) {
    Invoke-Kozbe; Write-Sor "=== $($x.s) el"; $r = & "$k\test\el.ps1" "$($x.s):$($x.a)-$($x.b)" $Preview "$k\$Scenes\$($x.s).py"; Write-Sor $r
    if ($r -match '^EL READY') { Write-Sor "DONE el $($x.s)" } elseif ($r -match 'FAILED, exit 9[01]') { Stop-Sor "by the guard at preview $($x.s)" } else { Write-Sor "FAILED el $($x.s)" }
  }
  Write-Sor 'PREVIEWS READY'
}
if ($Final) {
  $todo = if ($Order) { foreach ($o in $Order.Split(';')) { $list | Where-Object { $_.s -eq $o } } } else { $list }
  foreach ($x in $todo) {
    Invoke-Kozbe
    if ((Test-Path $skip) -and ((Get-Content $skip) -contains $x.s)) { Write-Sor "SKIPPED $($x.s)"; continue }
    if ($x.from -ge 0) {
      $old = "$k\regi\$($x.s)_$(Get-Date -Format yyyyMMdd_HHmmss)"; New-Item -ItemType Directory -Force "$old\kepek", "$old\darabok" | Out-Null
      for ($i = $x.from; $i -le $x.b; $i++) { $p = "$f\$Final\$($x.s)\{0:d5}.jpg" -f $i; if (Test-Path $p) { Move-Item $p "$old\kepek" } }
      Get-ChildItem "$f\oldal\$Final\$($x.s)[_.]*" -ErrorAction SilentlyContinue | Move-Item -Destination "$old\darabok"; Write-Sor "old $($x.s) from picture $($x.from) on is in $old"
    }
    $r = & "$k\test\egesz.ps1" $x.s $x.a $x.b 1 $Final $Version 0 "$k\$Scenes\$($x.s).py"; Write-Sor $r
    if ($r -match '^=== s\d+ exit 9[01]') { Stop-Sor "by the guard at $($x.s)" }
    if (-not ($r -match '^brightness:')) { Write-Sor "FAILED $($x.s)"; continue }
    Write-Sor (& "$k\test\ugras.ps1" $x.s .5 $Final); Write-Sor "DONE $($x.s)"
  }
}
Write-Sor 'QUEUE READY'
