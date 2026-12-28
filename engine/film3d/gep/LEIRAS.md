# From film scripts to finished clips

How the PC turns the scene scripts (`film3d/` in the script artifact) into `v5/sNN.mp4` pieces + `sNN.json`.
Everything lives in `E:\Claude App\motor` (called MOTOR below). Windows, PowerShell 5.1, portable programs, no administrator rights.

## 1. What is where

| In MOTOR | What |
|---|---|
| `blender\blender.exe` | Blender 5.3.1, portable |
| `venv\Scripts\python.exe` | Python with psutil; runs the helpers |
| `bin\` | ffmpeg, ffprobe |
| `vontat.py`, `naploz.py` | draws a scene picture by picture, goes on after a stop; keeps the messages |
| `engine\mese\gen\orzo.py` | temperature guard |
| `env.ps1` | sets `$m` (= MOTOR) and the paths |
| `film3d\` | the film scripts, one `sNN.py` per shot |
| `test\` | `telepit.ps1 el.ps1 egesz.ps1 ugras.ps1 var.ps1 sorN.ps1` and the repair scenes `sNN_*.py` |
| `ki\film3d\VER\sNN\` | the pictures `00001.jpg ...`, `vontat.log`, `orzo.log` |
| `ki\film3d\oldal\VER\` | what goes up: pieces + json |
| `ki\film3d\lapok\` | contact sheets for looking |
| `regi\` | old files and pictures; nothing is deleted without a copy here |

In this folder (`gep/`) all files lie side by side; put them back to the places above.

## 2. Heat and safety (orzo.py, always)

- `vontat.py` starts `orzo.py` by itself. Any other heavy job: `python orzo.py --log FILE COMMAND ...`
- 80 C twice in a row: pause until 65 C. 86 C: stop, and a file `STOP` is made beside `orzo.py`; nothing starts while it exists.
- It also stops the job at: temperature unreadable three times, no cooling in 10 minutes, less than 10 GB free disk, less than 0.7 GB free memory for 30 s.
- Exit code 90 = stopped by the guard, 91 = not started. Neither is retried.
- One Blender at a time. Two at once gain 10 % at most.
- Usual values on this card (GTX 1070, 8 GB): 63-66 C at the hottest, 2-3 GB, 1-3.5 s per picture.

## 3. Install the scripts

1. Read the changed files from the script artifact and note each sha256 from its file list.
2. Copy them with a check; the old ones go to `regi\film3d_DATE`:

```powershell
& 'E:\Claude App\motor\test\telepit.ps1' -sums 'theft.py=039d886d;pics/son1.jpg=f1fd3d17' -src 'FOLDER\film3d'
```

The number is the first 8 characters of the sha256. One mismatch and nothing is copied.
While a queue is running, never change `film3d\`. Copy it to `film3d_5\` (or similar), install there with `-dst`, and pass that scene file to `el.ps1` / `egesz.ps1`.

## 4. Preview (every 4th picture, half size, 15 fps)

```powershell
& 'E:\Claude App\motor\test\el.ps1' 's41:3-191;s42:0-185' el4
```

Result: `oldal\el4\s41.mp4` and the sheet `lapok\el4_s41.jpg`. 20-70 s per shot. Third parameter: another scene file (one shot per call).
Old preview pictures are reused, so move `ki\film3d\el4\sNN` away before a preview of a changed scene.

## 5. Full shot and pieces

```powershell
& 'E:\Claude App\motor\test\egesz.ps1' s41 3 191 1 v5 '1798454334-0d9c' 0
```

Shot, first, last, step, folder, script version, samples (always `0` = as look.py sets it), and as 8th parameter another scene file if needed. In order it does this:

1. `vontat.py` draws every picture at 1080x1920 as JPEG quality 96. Pictures already there are kept, so the same command goes on after a stop. **For a changed scene move the old pictures to `regi\` first.**
2. One clip: 60 fps, H.264, crf 15, preset slow, bt709, a key picture every 30 pictures.
3. Cut without re-encoding (`-c copy`) at key pictures: tries pieces of 240, 120, 90, 60, 30 pictures until each is below 3.9 MB. Names: `sNN_00.mp4`, `sNN_01.mp4` ...
4. Proof: the pieces are joined again and the MD5 of all decoded pictures must equal that of the whole clip. Otherwise it stops.
5. `sNN.json`: shot, first, step, frames, fps, scripts, and per piece name, size, frames, sha256.
6. Sheet of 8 stills, and the biggest brightness step.

To join: ffmpeg `-f concat -c copy` over the pieces in order. Clip picture 0 is scene picture `first`.

## 6. Check every clip

1. `egesz.ps1` must print a line starting with `brightness:`; if it does not, the shot is not finished.
2. `& 'E:\Claude App\motor\test\ugras.ps1' s41 .5 v5` lists pictures whose lower third is lighter or darker than both neighbours. Look at each listed place picture by picture: camera movement or a meant flash is fine, a blink is not.
3. Look at the sheet: faces free, one face per figure, hands not through things, text readable, nothing huge right in front of the lens, no empty picture.
4. Thin things (rod, line, letters): do they stand out from what is behind them, and does nothing pass through a head or hat? Is the one thing the story needs really visible?
5. The sheet is only 8 stills. Enlarge the faces, and say plainly that the motion itself was not watched.

Faults met so far and the repair scenes here:
- `s22_feny.py`: a small strong light covered by moving things makes the ground blink. Shadow off for that one light. A larger shadow scale did not help.
- `s46_feny.py`: the same with a light inside flying notes; the wall jumped between 60 and 90 of 255. A light inside flying things gets no shadow.
- `s39_ho.py`: a snowflake right in front of a face. Snow must know the camera path, so it is made after `F.shoot`.
- `s42_arc.py`: stacked figures hidden by name prefix left all three faces visible. Hide everything below the figure (`children_recursive`).

## 7. A whole film without a break: sor.ps1

```powershell
& 'E:\Claude App\motor\test\sor.ps1' -Name film6 -Scenes film3d_6 -Shots 's601:3-273;s602:3-43' -Preview el7 -Final v7 -Version '1798456609-5e4f'
```

| Parameter | Meaning |
|---|---|
| `-Name` | name of the queue; its log is `oldal\sor_NAME.txt` |
| `-Scenes` | folder in MOTOR with the scene files |
| `-Shots` | `shot:first-last`, separated by `;`. `shot:first-last:from` draws again from picture `from` on and first moves the old pictures and pieces to `regi\` |
| `-Preview`, `-Final` | folders for previews and full shots; leave one out to skip that part |
| `-Version` | script version, written into every json |
| `-Order` | other order for the full shots, `s602;s601` |
| `-After` | log of another queue to wait for (it ends with `QUEUE READY`) |

Run it in the background. First all previews, then all full shots, one at a time. Look at the previews while the full shots are already running.
- Hold a faulty shot back: write its name into `oldal\kihagy_NAME.txt` (read before every full shot).
- A repair between two shots: write it as `oldal\kozbe_NAME.ps1`; it runs once before the next shot.
- A shot that fails is written as `FAILED sNN` and the queue goes on. If the temperature guard stopped it (code 90 or 91), the whole queue stops.
- Wait for a shot: `var.ps1 'E:\Claude App\motor\ki\film3d\oldal\sor_film6.txt' s601`

Give every new film its own scene folder (copy of `film3d` plus the new files), so that a running film never changes. `sor5.ps1` is the older script made for film 5 only.
## 8. Upload

There is no upload script and no key. Claude uploads with the artifact tool `publish_files`: the artifact's slug, `base_version` = the version live now, and per file the served path (`v5/s41_00.mp4`) and the path on the disk. Patch mode: files not named stay. Read the new version from the answer and use it for the next upload. If a shot now has fewer pieces than before, remove the left-over ones by name.
