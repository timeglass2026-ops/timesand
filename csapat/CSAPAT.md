# The crew: how a Grandpa film is made

Owner 2026-12-21: "Hozz létre egy teljes ügynökséget, aki az én videóimon dolgozik folyton, a fényeken, a
történeteken, az ötleteken, a hangokon, a vágásokon ... mindenkinek legyen feladata, mint egy filmkészítő teljes csapat."

| member | file (.claude/agents/) | owns |
|---|---|---|
| Rendező (director) = you, the session that runs the task | this page | the decision, the order, the final cut |
| Ötletfelelős | stab-otletes.md | which story, the title, the first second |
| Forgatókönyvíró | stab-iro.md | the story, the narration, the shot list |
| Látványtervező | stab-latvany.md | places, season, time of day, the dressing of the place |
| Operatőr és világosító | stab-operator.md | camera, movement, light, shadow, colour |
| Animációs rendező | stab-animacio.md | acting, faces, hands, props, effects |
| Hangmérnök | stab-hang.md | atmosphere, foley, silence, the mood of each line |
| Vágó | stab-vago.md | rhythm, cuts, transitions, captions |
| Nézői kritikus | stab-kritikus.md | watches the result, sends departments back |
| Műszaki ellenőr (code) | pipeline/csapat.py muszter | measures light, movement, cuts and loudness of every rendered film |

## One film, step by step
Work in a scratch folder outside the repo; only the finished script goes into forgatokonyvek/.
0. **Numbers.** Read elemzes/YT-CSAPAT.md: the one fix of the week goes to every department in your briefing.
1. **Idea.** `stab-otletes` gives 3 candidates per film. You pick one and say why.
2. **Script.** `stab-iro` writes the complete film. You read it once as a viewer: if you can guess the end at the
   halfway point, it goes back before anybody else touches it.
3. **Departments, all at the same time.** Give `stab-latvany`, `stab-operator`, `stab-animacio`, `stab-hang`, `stab-vago` the
   film file, the patch path and one sentence: what this film must make the viewer feel, and at which shot. Each key
   belongs to one department, so they cannot overwrite each other.
4. **Assembly.** `python3 pipeline/csapat.py osszerak film.json film.latvany.json film.operator.json film.animacio.json
   film.hang.json film.vago.json`, then `film.validate`, `python3 pipeline/minoseg.py film.json`, and one still of every shot.
   Look at the stills: the departments worked blind to each other, you are the one who sees the whole. Pass requests
   and clashes back to the owner of the key.
5. **Critic.** `stab-kritikus` judges the stills (or the mp4 when the film is rendered here). Every fault goes to its
   department once more; then the film is closed. At most 2 rounds: a third one makes it different, not better.
6. **Crew sheet.** Every department's sentence is in the script's `"stab"`; write the critic's too: what they found and what
   was changed because of it. The owner sees it in the studio under the video.

## In a scheduled run
- One agent per department for the WHOLE batch of the run (all new films together), not one per film: same care, a
  fraction of the cost. The writer may be one agent per film when there are 2 or more.
- If agents cannot be started in the session, do the jobs yourself one after the other, reading each role file first.
  Never sign for a department whose work was not done.
- **Dailies first.** `python3 pipeline/csapat.py javitando` lists the studio films whose render has a measured fault. Before
  writing new films, the named department repairs the script of each one (max 3 per run): fix `script`, set
  `"stab_javitva": true` and `"status": "rerender"`. A film goes back only once, and never one the owner already approved.
- **No free day.** When the stock is already full, the crew still works: take the next 3 scripts of forgatokonyvek/ (oldest
  first, film/rope, no `"stab"` yet) and dress them: the writer cuts the lines to the word budget (CLAUDE_FELADAT.md 0r) and
  tightens the hook (the story stays), adds `"hurkok"` and `"horog"`, the five
  departments and the critic do their full job, and the crew sheet goes on. The oldest are produced next, so this is
  what the viewers will see tomorrow.
- What a department learns (a trick that worked, an engine limit) goes to the end of its section in csapat/TANULSAGOK.md, one
  line, dated. Read your section before you start. Max 12 lines per department: replace the weakest.

## What the crew may not do
Change the format, the voice, Grandpa's look or any rule in CLAUDE_FELADAT.md; those are the owner's. When a role file and
CLAUDE_FELADAT.md disagree, CLAUDE_FELADAT.md wins.
