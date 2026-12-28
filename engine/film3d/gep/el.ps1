# el.ps1 : motion check, every 4th picture at 50 %, a 15 fps mp4 per shot.  el.ps1 's25:0-101;s28:12-116' [folder]
param([string]$list, [string]$ver = 'el', [string]$scene = '')
. 'E:\Claude App\motor\env.ps1'; $k = "$m\ki\film3d"; $page = "$k\oldal\$ver"; New-Item -ItemType Directory -Force $page, "$k\lapok" | Out-Null
foreach ($x in $list.Split(';')) {
  $s, $r = $x.Split(':'); $a, $b = $r.Split('-') | ForEach-Object { [int]$_ }; $o = "$k\$ver\$s"; $seq = "$k\$ver\sor_$s"; New-Item -ItemType Directory -Force $o, $seq | Out-Null; $t = Get-Date
  & "$m\venv\Scripts\python.exe" "$m\vontat.py" $(if ($scene) { $scene } else { "$m\film3d\$s.py" }) $a $b $o --fmt jpg --q 94 --percent 50 --step 4 | Out-Null; $code = $LASTEXITCODE
  $bad = @(Select-String "$o\vontat.log" -Pattern 'Shadow buffer full|Error:|Traceback|out of memory').Count
  if ($code) { "$s FAILED, exit $code"; Get-Content "$o\vontat.log" -Tail 25; exit 1 }
  Get-ChildItem $seq -File | Remove-Item; $n = 0; Get-ChildItem "$o\0*.jpg" | Sort-Object Name | ForEach-Object { Copy-Item $_.FullName "$seq\$('{0:d5}' -f $n).jpg"; $n++ }
  & ffmpeg -y -v error -framerate 15 -i "$seq\%05d.jpg" -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -crf 23 -preset slow -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart "$page\$s.mp4"
  $st = [Math]::Max(1, [int][Math]::Floor($n / 8)); & ffmpeg -y -v error -i "$page\$s.mp4" -vf "select='not(mod(n\,$st))',scale=360:-2,tile=8x1" -frames:v 1 -q:v 3 "$k\lapok\${ver}_$s.jpg"
  $l = Get-Content "$o\vontat.log" | ForEach-Object { if ($_ -match 'picture \d+: ([\d.]+) s') { [double]$Matches[1] } }
  "$s $a-$b`: $n pictures, last $(@($l)[-1]) s/picture, first $(@($l)[0]) s, whole $([Math]::Round(((Get-Date) - $t).TotalSeconds)) s, warnings $bad, $((Get-Item "$page\$s.mp4").Length) bytes"
}
"EL READY"
