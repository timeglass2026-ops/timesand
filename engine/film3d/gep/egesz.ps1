# egesz.ps1 : a shot in full (picture range), then playable pieces.  egesz.ps1 s5 0 250 2 [v1] [script version]
param([string]$s, [int]$a, [int]$b, [int]$step = 1, [string]$ver = 'v1', [string]$scripts = '1798405765-ad0f', [int]$samples = 24, [string]$scene = '')
. 'E:\Claude App\motor\env.ps1'; $k = "$m\ki\film3d"; $o = "$k\$ver\$s"; $page = "$k\oldal\$ver"; $w = "$k\$ver\darab_$s"; $seq = "$k\$ver\sor_$s"
New-Item -ItemType Directory -Force $page, $w, $seq, "$k\lapok" | Out-Null; $t0 = Get-Date
& "$m\venv\Scripts\python.exe" "$m\vontat.py" $(if ($scene) { $scene } else { "$m\film3d\$s.py" }) $a $b $o --fmt jpg --q 96 --step $step @(if ($samples) { '--samples', $samples }) | Out-Null
$code = $LASTEXITCODE; "=== $s exit $code after $([Math]::Round(((Get-Date) - $t0).TotalMinutes,1)) min"
$log = Get-Content "$o\vontat.log"
$sec = $log | ForEach-Object { if ($_ -match 'picture \d+: ([\d.]+) s') { [double]$Matches[1] } }
if ($sec) { $q = $sec | Measure-Object -Average -Maximum; "pictures logged $($q.Count), average $([Math]::Round($q.Average,1)) s, slowest $($q.Maximum) s" }
$log | Select-String -Pattern 'shadow buffer|out of memory|Error|Traceback' | Select-Object -First 5 | ForEach-Object { "!! $($_.Line)" }
if ($code) { $log | Select-Object -Last 30; exit 1 }
Get-ChildItem $seq -File | Remove-Item; $n = 0
for ($i = $a; $i -le $b; $i += $step) { $f = "$o\{0:d5}.jpg" -f $i; if (-not (Test-Path $f)) { "PICTURE $i IS MISSING"; exit 1 }; New-Item -ItemType HardLink -Path ("$seq\{0:d5}.jpg" -f $n) -Target $f | Out-Null; $n++ }
$mp4 = "$k\$ver\$s.mp4"
& ffmpeg -y -v error -framerate 60 -i "$seq\%05d.jpg" -frames:v $n -vf "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p" -c:v libx264 -crf 15 -preset slow -g 30 -keyint_min 30 -sc_threshold 0 -threads 4 -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart $mp4
if ($LASTEXITCODE) { "ENCODER FAILED"; exit 1 }
foreach ($g in 240, 120, 90, 60, 30) {
  Get-ChildItem $w -File | Remove-Item
  $cuts = @(); for ($c = $g; $c -lt $n; $c += $g) { $cuts += $c }
  if ($cuts.Count) { & ffmpeg -y -v error -i $mp4 -c copy -f segment -segment_frames ($cuts -join ',') -reset_timestamps 1 "$w\$s`_%02d.mp4" } else { Copy-Item $mp4 "$w\$s`_00.mp4" }
  $big = (Get-ChildItem "$w\*.mp4" | Measure-Object Length -Maximum).Maximum
  if ($big -lt 3900000) { break }
}
if ($big -ge 3900000) { "A PIECE IS STILL $big BYTES"; exit 1 }
$p = @(Get-ChildItem "$w\$s`_*.mp4" | Sort-Object Name)
[IO.File]::WriteAllLines("$w\lista.txt", [string[]]($p | ForEach-Object { "file '$($_.Name)'" }))
& ffmpeg -y -v error -f concat -safe 0 -i "$w\lista.txt" -c copy "$w\vissza.mp4"
$x1 = & ffmpeg -v error -i $mp4 -f rawvideo -pix_fmt yuv420p -f md5 -; $x2 = & ffmpeg -v error -i "$w\vissza.mp4" -f rawvideo -pix_fmt yuv420p -f md5 -
"whole $x1 | joined $x2"; if ($x1 -ne $x2) { "JOINED PIECES DIFFER"; exit 1 }
$q = foreach ($x in $p) { $f = & ffprobe -v error -count_frames -show_entries stream=nb_read_frames -of csv=p=0 $x.FullName; Copy-Item $x.FullName $page -Force; "{`"name`": `"$($x.Name)`", `"size`": $($x.Length), `"frames`": $f, `"sha256`": `"$((Get-FileHash $x.FullName).Hash.ToLower())`"}" }
[IO.File]::WriteAllText("$page\$s.json", "{`"shot`": `"$s`", `"first`": $a, `"step`": $step, `"frames`": $n, `"fps`": 60, `"scripts`": `"$scripts`", `"pieces`": [$($q -join ', ')]}")
Get-Content "$page\$s.json"
$st = [Math]::Max(1, [int][Math]::Floor($n / 8))
& ffmpeg -y -v error -i $mp4 -vf "select='not(mod(n\,$st))',scale=480:-2,tile=4x2" -frames:v 1 -q:v 3 "$k\lapok\$ver`_$s.jpg"
& ffmpeg -v error -i $mp4 -vf "signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-" -f null - | Select-String 'YAVG=([\d.]+)' | ForEach-Object { [double]$_.Matches[0].Groups[1].Value } | ForEach-Object -Begin { $r = $null; $mx = 0; $i = 0; $at = 0 } -Process { if ($r -ne $null) { $d = [Math]::Abs($_ - $r); if ($d -gt $mx) { $mx = $d; $at = $i } }; $r = $_; $i++ } -End { "brightness: biggest step $([Math]::Round($mx,2)) of 255 at clip picture $at" }
