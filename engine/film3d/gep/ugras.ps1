# ugras.ps1 : pictures whose ground is lighter or darker than both neighbours (a shadow missing for one picture).  ugras.ps1 s1 [limit]
param([string]$s, [double]$limit = .5, [string]$ver = 'v1')
. 'E:\Claude App\motor\env.ps1'; $y = @(& ffmpeg -v error -i "$m\ki\film3d\$ver\$s.mp4" -vf "crop=iw:ih*.35:0:ih*.65,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-" -f null - | Select-String 'YAVG=([\d.]+)' | ForEach-Object { [double]$_.Matches[0].Groups[1].Value })
$r = for ($i = 1; $i -lt $y.Count - 1; $i++) { $d1 = $y[$i] - $y[$i - 1]; $d2 = $y[$i] - $y[$i + 1]; if ($d1 * $d2 -gt 0 -and [Math]::Min([Math]::Abs($d1), [Math]::Abs($d2)) -gt $limit) { "$i`:$([Math]::Round(($d1 + $d2) / 2, 2))" } }
"$s single jumps (clip pictures): $(if ($r) { $r -join '  ' } else { 'none' })"
