# var.ps1 : ends when a shot is done (or the queue stopped) and prints its lines.  var.ps1 FILE s27 [pattern]
param([string]$file, [string]$s, [string]$pattern = "^DONE $s$|^QUEUE STOPPED")
$t = Get-Date
while (-not ((Test-Path $file) -and (Select-String -Path $file -Pattern $pattern -Quiet))) { Start-Sleep -Seconds 3; if (((Get-Date) - $t).TotalMinutes -gt 180) { "$s never finished"; exit 1 } }
$on = $false; Get-Content $file | ForEach-Object { if ($_ -match "^=== $s ") { $on = $true } elseif ($_ -match '^=== ') { $on = $false }; if ($on -or $_ -match 'STOPPED') { $_ } }
