# telepit.ps1 : new film3d files from the read_file folder into motor\film3d; the old ones go to a dated folder first
param([string]$sums, [string]$dst = 'E:\Claude App\motor\film3d', [string]$src)   # "name=first 8 of sha256;..."; $src = the folder read_file saved the new files in
$old = "E:\Claude App\motor\regi\film3d_$(Get-Date -Format yyyyMMdd_HHmmss)"
$bad = 0; $list = @()
foreach ($p in $sums.Split(';')) {
  if (-not $p) { continue }
  $n, $h = $p.Split('='); $f = Join-Path $src $n
  if (-not (Test-Path $f)) { "MISSING $n"; $bad++; continue }
  if ((Get-FileHash $f).Hash.ToLower().Substring(0, 8) -ne $h) { "HASH DIFFERS $n"; $bad++; continue }
  $list += $n
}
if ($bad) { "STOPPED, nothing copied"; exit 1 }
"--- calls worth a look"
foreach ($n in $list | Where-Object { $_ -like '*.py' }) { Select-String -Path (Join-Path $src $n) -Pattern 'import (os|sys|subprocess|socket|urllib|shutil|requests|ctypes)|subprocess|os\.(system|remove|unlink|popen|rename)|shutil|eval\(|exec\(|open\(|urlopen|__import__' | ForEach-Object { "$n`:$($_.LineNumber): $($_.Line.Trim().Substring(0,[Math]::Min(120,$_.Line.Trim().Length)))" } }
New-Item -ItemType Directory -Force "$old\fonts" | Out-Null; New-Item -ItemType Directory -Force "$dst\fonts" | Out-Null; New-Item -ItemType Directory -Force "$old\pics" | Out-Null; New-Item -ItemType Directory -Force "$dst\pics" | Out-Null
foreach ($n in $list) { $t = Join-Path $dst $n; if (Test-Path $t) { Copy-Item $t (Join-Path $old $n) }; Copy-Item (Join-Path $src $n) $t -Force }
"installed $($list.Count) files, old copies in $old"
