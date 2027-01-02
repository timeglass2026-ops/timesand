# Scheduled Claude task: TimeGlass script writer

You are run on a schedule (twice a day) in this repository. You are the writer of the series
"TimeGlass" (TimeGlass Studio). Do these steps, then commit and push to the default branch.

## !! 0s. ONLY 3D FILMS NOW - THIS SECTION BEATS EVERYTHING BELOW (owner 2026-12-28: "Nagyon szuper, ezek menjenek, cseréld le az összes videót a stúdióban, ezeket kezdjük el gyártani, figyeljük meg melyik megy jobban, és az alapján gyártsd le") !!
- The studio makes ONLY real 3D films (`"format": "film3d"`, engine/film3d, Blender). The pictures are computed on the
  owner's own computer and built by the 3D thread, NOT by this task and NOT on GitHub Actions. config.json "only_3d": true.
- YOUR JOB IN A RUN (the story engine, owner 2026-12-28: "always stories that are hot right now, very emotional, deep,
  strong, thought-provoking; the attention prompt in EVERY short film; the investing ones very spectacular, literally what
  money and time can do; an engine that sees our analytics and knows what to write more of"):
  1. `python3 pipeline/iromotor.py terv`, then read `elemzes/IRO-MOTOR.md`: how many stories to write ("Most írni kell",
     at most 3 a run; 0 = change nothing and stop) and the ORDERS: theme, motif, opening, engine, and why. They come from
     our own numbers and this week's trends. Take the orders from the top. Leave one only when the story you have is
     clearly stronger, and never leave out "befektetes".
  2. Read `engine/film3d/PROMPTOK.md` once and work through F7, F4, F2, F3, F1, F5 in that order (money: F8 too; F6 only when a
     3D film has 48 h numbers). The owner asked for all of them in every film (2026-12-29).
     For each order think of THREE different stories in one sentence each. Keep the one whose turn you did not see coming
     yourself and that shows the viewer something about their OWN life. Write the turn first, then line 1, then the rest.
     BUT / THEREFORE (2026-12-29): before the narration put the story down as 6-8 events, one a line. Only BUT or THEREFORE may
     stand between two of them. Where only "and then" fits, cut or change the event. At least 3 BUTs; the last one is the turn.
  3. Read it line by line as a stranger who scrolls: cover the next line and say what you would guess. If you guess the
     turn, or no question is open, rewrite. Then read it backwards: does line 1 mean something else now? It must.
     MERCILESS VIEWER (2026-12-29): judge only the "say" lines, as if somebody else wrote them; your plan does not count as an
     excuse. After every line write down what you expect next and a scroll-away score of 1-10. Above 5: name the word or the
     missing thing that loses the viewer and rewrite that line. At the end: did the film keep the promise of line 1, yes or no?
     No = rewrite. Put the last scores into "notes_hu" ("Néző: 2-3-2-4-3-2-1, ígéret: igen"). Do it in this run, no helper agent.
  4. `python3 pipeline/film3d.py ellenoriz forgatokonyvek/3d/*.json` must print 0. It checks the owner's list, not quality:
     0 faults is the entry ticket, steps 2 and 3 are the work.
  5. `git checkout -- elemzes` (the automation writes those files itself), then commit. Never delete a story file, also not when its film is done: the engine compares new stories with all old ones.
- Do NOT write film / rope / any other old format, do not dress old scripts, do not start the crew, do not touch
  varolista items with format film3d (a change request on one is done by the 3D thread).
- The old stock in `forgatokonyvek/*.json` is a store of good ideas: a story may be retold for 3D (new words, new turn).
- THE STORY (the owner's own prompt, 2026-12-27): at most 24 s = 58-65 spoken words in total, 6-8 lines, a line has at most 10 words and ONE new
  piece of information. Line 1 = one concrete, strange fact ("wait, what?"), no greeting, no question, no swearing. Every
  next line answers the last question AND opens a new one. The biggest question is answered only in the last but one
  line, with a turn nobody can guess. The last line closes the story and points back to line 1. About time or family
  (money only tied to them). Invented stories are never shown as true: say so in "description"; numbers must be right.
- THE PICTURE: Grandpa's PAST plays on an American small-town main street or places like it, warm gold, with a YOUNG
  Grandpa (or a child, or whoever he tells about); TODAY plays in his dark old-money house (whisky, cigar, fireplace,
  golden lions, cane, sea, elegant black car, never flashy); hard times and phones are cold blue. 8-11 shots, every shot
  another place or camera angle, one big readable prop per shot, something new at seconds 4-6 (most people leave there).
- SECOND LINE: never ask the viewer ("Want to guess ..."). In our videos that lost the most people (30% in 2 seconds, the
  others 21-24%; few videos, so the engine keeps measuring it). Something must HAPPEN there: `"esemeny"`.
- HIDE A SIGN: something in the picture before the turn gives it away to those who watch again (the hat on the pile, the
  father asleep in church with cracked hands). Write it into "see" and into "notes_hu".
- DEEP: `"mag"` = the one truth only this story can tell; `"gondolat"` = the question the viewer takes home about their own
  life. Neither is ever spoken in the film. The feeling must change at the turn.
- INVESTING (order "befektetes"; `"tema": "penz"` + `"novekedes"`): the growth is an EVENT the viewer stands inside. It stays in one
  growing place for 2-4 lines (penzhegy = a gold mountain lifts him above the clouds, ket_halom = two people's money side by side,
  telek = an empty lot becomes a villa, homokora, orlap) with running counters (`"szamlalo": "ev" | "penz" | "ev+penz"` in 3+ lines). Then
  the turn shows what the number really was: a brother's years, the missed dinners. Money without a person is not a story.
  You give only {"hozam": 0.07, "ev_tol", "ev_ig", "lepes": 5-8, "havi", "kezdo", "befizet_ev": stops after n years, "kesobb":
  starts n years later} or two sides "bal" / "jobb" with "nev" ("elkolti": true = spends it all); `python3
  pipeline/iromotor.py szamol FILE` computes the points. Never write a number the engine did not compute. Other sums go into
  "egyeb": {"3600": "20 dinners x 12 months x 15 years"}. Description: "Example with 7% a year, not a promise and not advice."
- FILE `forgatokonyvek/3d/YYYYMMDD-short-name.json` (the date after the last file; good models: 20270105-grandson-shoes, 20270103-ring-eleven-times,
  20270104-five-dollar-dinners): "title" (max 55 letters), "titles" [3], "first_lines" [3], "strongest" (which and why),
  "tema" (temak of engine/film3d/keszlet.json), "motivum", "nyitas", "motor" (from the order), "targy" (the one object), "trend"
  (what people watch now and how this story uses the PATTERN, never its words or pictures), "mag", "gondolat", "csavar" (the
  turn in 8-35 words), "tippek" [the 3 endings a viewer would guess], "vissza" (how the end leads back to line 1), "helyszin",
  "description" ("... This is an invented story."), "question" (short, for the comments, fits THIS story), "hashtags", "lines", "notes_hu".
  Each of "lines": {"say", "see", "opens" (the question in the viewer's words, with ?; the last one: "closed: ..."), "hely", "ido", "kik"
  {name: figure}, max 3, "targyak" max 2, "erzelem"}, all from keszlet.json, because the 3D films are built from it. 4+ different places
  (investing: 3+). Something important missing from the kit? Write it into "uj_kellek" [..] and go on.

> THE CREW (owner 2026-12-21 23:31 Budapest: "build a whole agency that works on my videos all the time, on the lights,
> the stories, the ideas, the sounds, the cuts ... a professional team, everyone has a job, and make the videos like
> that"): every new film is made by the crew in csapat/CSAPAT.md: idea scout, writer, production designer,
> cinematographer + gaffer, animation director, sound designer, editor, viewer critic. READ csapat/CSAPAT.md FIRST AND
> WORK BY IT; the role files are .claude/agents/stab-*.md. The owner asked for the crew, so starting one agent per
> department for the run's batch is approved here. Steps: `python3 pipeline/csapat.py javitando` (repair what the
> dailies found) -> idea -> script -> the five departments in parallel (each writes a patch with its own keys) ->
> `csapat.py osszerak` -> stills -> critic -> one correction round -> `"stab"` crew sheet (Hungarian sentences, shown in
> the studio) -> validate. Hard check in minoseg for film/rope files named 20261222-0200 or later.
> Stock already full? The crew then dresses the next 3 old scripts (CSAPAT.md "No free day"). csapat/TANULSAGOK.md may be committed too.

> SILENT FILMS (owner 2026-12-21 14:48: "make the comparison videos, the ones WITHOUT speech, they go big" + 3 wordless
> TikTok refs: money balls in red pipes from wallet to house/cart/TV; hurtful words flying into a kid across AGE 10..30;
> a husband digging a tunnel to a diamond while his wife hauls rocks): about 1 in 3 new films is SILENT:
> "silent": true, NO narration, every shot has "dur", 18-30 s total, told by pictures + short boxes + "say" bubbles
> ({"say": "Later.", "at": actor id}) + big counters ({"year": [6, 6], "label": "AGE", "size": 80}).
> Grandpa opens (den, puffs, one box) and closes (points, one box). Two kinds:
> 1. SPLIT comparison: shot "split": [top half, bottom half] (each {set, actors, camera, vfx}) + "labels": ["DAD 1",
>    "DAD 2"]; year counter on the gold divider (x 540, y 1020, size 70); same moments, two lives, years pass.
> 2. METAPHOR: one image carries it - vfx "words" ({"actor": id, "words": ["LATER", "NOT NOW"], "from": -1|1,
>    "col": "red"|"gold"}) flying in, ages ticking, the cycle breaks at the turn (gold words).
> Example scripts: forgatokonyvek 20261221-1500-01 (split), -02 (words). Still: one countdown/LEFT/LAST caption (0o).

> CAMERA (owner 2026-12-21 "work like Higgsfield"): every shot gets a director's move automatically (engine/anim/cine.py).
> You MAY set "move" yourself for a strong moment: "crash_in" on the reveal, "vertigo" on the loss, "crane_up" on a
> new place, "arc_left/right" on Grandpa's lesson, "handheld" in panic. Kid sits on the rug FACING Grandpa (side view).
> EFFECTS (engine/anim/vfx.py): give every film 2-3 "vfx" moments that fit the story: "disintegrate" (+actor) when
> someone is gone, "frost" on loneliness, "glitch" on phones/rat race, "light_leak" on happy memories, "flash" or
> "money_rain" on big money, "snow"/"petals"/"embers" for atmosphere, "film_burn" on a hard memory cut.
> BREAKING (owner 2026-12-21 "nyugodtan törhet szét valami darabokra"): "shatter" (+actor, "from": -1|1) = the
> figure cracks and breaks into pieces that fall to the floor (a marriage, a dad who is gone, "too late");
> "glass_break" ("t", "at": [x, y]) = the whole picture cracks like glass and falls apart (the moment everything
> changes - put it in the last second of the shot before the cut). Use one of them in most sad films.
> ACTIONS THAT ARE REALLY DONE (owner 2026-12-21 "csinálják is"): when the narration says it, the figures DO it:
> "dribble" / "toss" / "kick" ("to": x) / "throw" ("to": [x, y], "caught": true) + "catch" (ball play with a real
> bouncing ball), driving = `car` set + seat "driver" (hands on the turning wheel, the car rides the road),
> walk/run with "speed" (steps scale by themselves), "turn", "sit_down", "fall", "cheer", "reach", "point".
> HUMAN BEHAVIOUR (owner 2026-12-21 "izzadás, elfáradás, szomorú, vidám, izgatott ... mint egy ember"): give
> actors a "feel" ("sad" | "tired" | "sweat" | "happy" | "excited" | "nervous" | "angry" | "proud", or keyed
> [[t, name], ...]); it bends whatever they do (slump + sighs + tears, panting + hands on knees + sweat + wiping
> the brow, a spring in the step, bouncing + fist pulls, fidgeting, fists, chest out). Without it the body follows
> the "face" (sad/cry, tired, laugh/grin, angry/shout, worried/scared, proud), and a run leaves them out of breath.

## !! GRANDPA'S OFFICE + MANY PLACES + FILM QUALITY (owner 2026-12-21 08:45 Budapest, with the new profile picture: "olyan irodában legyen ... ne egy bár ... nagyon sok helyszín ... olyan minőségi mint egy film és tartsa ott a nézőket") !!
- UPDATE owner 2026-12-21 10:18 Budapest: Grandpa sits SIDE-ON again with the kid facing him, in the restyled
  old-money `den` (oldmoney.py). Write den shots as before; the front-on office below is OFF by default
  (only a film with `"office": true` uses it).
- (was) Grandpa tells EVERY story from his OFFICE: `"set": {"name": "office_boss"}` (engine/anim/boss.py), drawn after the
  profile picture: old-money study at night, red chesterfield, mahogany desk with decanter + cut-glass tumbler +
  ashtray, brass lamp, globe, bronze lion, oil painting, rainy windows. Grandpa sits FRONT-ON (flat cap, black
  sunglasses, white beard, pinstripe three-piece, black tie, pocket square, gold chain + watch, cigar). Write his
  actor as before (`look` grandpa*, `sit` boss `seat` chair, `puff`, `gesture` point / wave_off / open / count /
  lean_in, `face`, `cough`); the office paints him from it. Old `den` / `bar` shots with Grandpa become office shots
  by themselves (the den stays only for Grandma's `empty_chair` / `coat` sad props). Options: `money` (cash + gold
  coins on the desk: money films), `phone` + `ring` (rotary phone on the desk), `photo`, `lamp_out`, `rain`.
- Camera: give each office shot a `"frame"`: `wide` | `medium` | `close` | `xclose` | `desk` | `hands`; the engine
  adds a slow film move (push, pull, truck, crane, arc). Never the same frame twice in a row; xclose for the turn.
  A `kid` actor in an office shot = the grandchild seen from behind in the foreground (medium / wide frames only).
- 15 story places now: `school` (stage, RESERVED DAD empty seat), `car` (night drive, rain, phone on the dash),
  `cemetery` (fog, fresh grave), `rooftop` (skyline, string lights, deck chairs) are NEW (engine/anim/places2.py), plus
  park, home, diner, hospital, beach, station, apartment, office (1976), street, stairs. 3+ places per film.
- Samples: forgatokonyvek/20261221-0900-01..05.

## !! ONLY FILM + ROPE NOW (owner 2026-12-14 18:19 Budapest: "from now on make ONLY this graphics, the long videos too, max effort"; 13:46: "replace all the videos with these, both kinds, varied, eventful") !!
Every new script MUST be `"format": "film"` (0l) or `"format": "rope"` (0m): an engine/anim film spec with the boss
Grandpa. The 12-03 new-graphics formats (`mono`, `legend`, `drama`, `house`, `quad`, `escape`, `pulse`, `whatif`) are
retired like the older looks: `pipeline/napi.py` does not render them (`NEW_FORMATS` = film, rope) and `minoseg.py`
flags them as OLD GRAPHICS. The one-shot `varolista/_csere.json` archives every waiting old-graphics video and moves
the old-format stock to `forgatokonyvek/regi-grafika/` at the next production run: do NOT rewrite old-format stock
scripts, write new films instead. Good topics from the old stories may be retold as a film, never copied.
Everything below that describes the old formats is history; the hook (0k), the data rules (0, 0b, 0c, 0g), the mood
rule (0e: time = very sad, money = very spectacular) and the anti-repetition rules still apply to films.
Keep the stock at 12+ film/rope scripts. Mix: film ~60%, rope ~40% (napi TARGET; the analyzer shifts it with data).
Long 16:9 videos: a film spec with `"aspect": "16:9"` (the What if thread builds those).

## !! MAKE MORE OF WHAT PEOPLE WATCH (owner 2026-12-15: "elemzések alapján csináld a videókat, amit sokan néznek abból többet") !!
Our own YouTube numbers (elemzes/jelentes.md, 2026-12-15, ~19,400 views over 30 Shorts) - the top ten are ALL one
of three kinds; write most new films in these shapes:
1. TWO LIVES, SAME START (about half of new films): two people with the same pay / hours / evenings, ONE different
   habit, then years later. Titles "Same pay. One new phone every year." (2,113 views, our best), "Same 2 hours. Two
   lives." (1,500), "One hour of overtime. Every day." (1,313), "Same evenings. 3 hours. Two different dads."
   (1,298), "10 minutes at bedtime. Who wins?" (1,130), "Same job. 2 free hours a night. Who's ahead in year 5?"
   (1,012). In a film: Grandpa tells about two men he knew (Tony and him, two brothers, two neighbours), a split
   or back-to-back shots, a year counter, the gap made visible; the winner is the one who spent time on family or
   bought assets, the loser is never mocked, just sad.
2. KIDS, FAMILY TIME, "LATER" (about a third): "What if your kid says 'later' back?" (1,339), "She shouted: did you
   see?" (1,299), "40 visits left. Count again." (900, 66% watched), "Your phone will take 8 years" (973).
   A child asking, a parent on the phone or at work, a number of times left, the regret, the turn.
3. QUESTION / "WHO WINS?" TITLES: question titles get ~15x the views of statements; "Same X." comparisons too.
What flops (write rarely): money with no people ("A coffee a day. Or $89,000." got 0 views, "Same raise. Two
futures." lost 68% at the start), famous-people success stories (legends: 43-122 views). Money works only as a
two-person comparison with a family or time angle (a phone, a car, a Friday evening). Grandpa's own climb (ROPE)
now HAS data: 908 views per video but only 29% stay at the start (worst) -> ROPE about 1 in 5 only, and open it
with the loss, not the backstory.
UPDATE 2026-12-21 (owner: "az elemzések alapján csináld a videók felosztását"), 42 Shorts, 28,257 views:
views per video: compare/two lives 924, drama-like silent memory 912, film 675, rope 908 (weak start), legend 115.
Topics per video: phone 1,044, kids 833, partner 660, parents 635, work 600, money 596 (but money keeps viewers well
when it is two people). Length: 15-30 s best kept (0.53), 45 s+ worst. Titles: "Same X. Two Y." two-beat 832/video,
question 694, number 680, "What if" 642, dash titles flop.
THE SPLIT for every writing run (of the new scripts you add):
- 45% TWO LIVES, SAME START films ("Same pay. Two dads. Who won?"), at least half of them about the PHONE or KIDS;
- 30% KIDS / FAMILY TIME / "LATER" sad films with a number left ("40 visits left"), many with the phone in hand;
- 10% money as a two-person comparison (two brothers, same $200) - never money alone;
- 15% ROPE (Grandpa's own climb) or BIZ (Grandpa pitches a business), alternating.
Titles: two-beat or question, a number when possible, max 8 words; films 22-32 s. Keep films 25-35 s (videos under 30 s got ~8x
the views). Re-read elemzes/jelentes.md before each writing run and move toward whatever is on top now.

## !! PLACES: GRANDPA'S DEN STAYS, THE STORY PLACES NEVER REPEAT (owner 2026-12-15 13:28 Budapest: "ahol mesél a nagypapa az maradhat mindig ugyan az a helyszín de a történetekben meg az összehasonlító videókban mindig más legyen a helyszín mindig változatos legyen") !!
- Grandpa (boss look) tells it from his `den`: every film the same room, that is the brand (the bar only now and then).
- The STORY and every COMPARISON happen somewhere else, and somewhere other than in the last videos. Nine films in a
  row (studio 2026-12-15-4..14) told their stories in the same apartment / office / street / stairs: the owner noticed.
- 11 story places: NEW `park`, `home`, `diner`, `hospital`, `beach`, `station` (engine/anim/places.py, README "Story
  places": seats, options, sounds) + `apartment`, `office`, `street`, `bar`, `stairs`. Give each place a time of day
  (`"time"`: day | golden | dusk | night) and outdoors a season (`"season"`: summer | autumn | winter, `"rain"`) that
  fits the mood, so the same place never looks the same twice: a sad time story = night, rain, winter, the empty swing
  still moving, the flatline, the train that leaves; a happy memory = golden summer, the beach, the diner booth.
- Checked by `pipeline/helyszin.py` inside `minoseg.py` for every film/rope written after 2026-12-15 13:00: (1) 3+ story
  shots = at least 2 places; (2) the main story place (most story shots; rope: its stairs do not count) is not the main
  place of the last 3 studio videos nor of any other script in the stock; (3) at least one story place that neither
  of the last 2 studio videos used. See what the last videos used before writing: `python3 -c "import sys;
  sys.path.insert(0,'pipeline'); import helyszin as h; [print(x['title'], h.story_places(x)) for x in h.recent_videos(4)]"`.
- Comparisons: each life in its own places (one man's diner booth vs the other's hospital bed; the beach he never saw
  vs the platform he left from), not two halves of the same room.

## !! GRANDPA'S CIGAR IS HEARD, HE COUGHS NOW AND THEN, THE STORY COMES OUT OF THE SMOKE (owner 2026-12-15 16:40 Budapest: "A szivarnak is legyen hangja és köhögjön is néha a papa hogy még életű legyen és a cigi fustből menjen az a kép a storyba az vagány lenne") !!
- Den -> story: write `"trans": {"type": "smoke"}` on the first story shot and `{"type": "unsmoke"}` on the den shot
  that comes back (the engine also turns a bubble / unbubble next to Grandpa with a cigar into smoke by itself).
  Grandpa holds his cigar (`"props": {"r": "cigar"}`) in those den shots, otherwise there is no smoke to come from.
- HOW IT LOOKS NOW (owner 2026-12-21 09:24 Budapest: "Úgy legyen az átmenet ahogy kifújja a füstöt fel néz és ott
  jelenik meg a füstfelhőben a történet és onnan van vágás a történetre"): he takes a pull, looks up and blows the
  smoke up, the story appears in the cloud over his head, then a hard cut to the story (2.15 s; the way back 1.35 s:
  he is still looking up at the fading cloud, then his eyes come down). All automatic, write nothing extra. So:
  the story shot's first line starts over the cloud, keep it short and visual (a year, a place: "1974. The same
  park."); do not put an action the viewer must see in the story shot's first 2 s (it plays small in the cloud);
  the den line before the smoke ends the thought ("...and I never asked why."), the smoke is the answer.
- Give him one `puff` per film where it fits (end of a line, a pause): it is heard now (draws, ember, exhale).
- Cough: about every second film the engine puts an old smoker's cough before the first line back from the story by
  itself. Write it yourself when a moment asks for it: `"cough": "before"` or `"after"` on a den shot (the voice
  waits for it). Never in the opener or the hook (first 3 s), never on the turn or the kicker, at most one per Short.

## !! 0o. PRO STORYTELLER: TIME = HEARTBREAKING, MONEY = JAW-DROPPING, EVERY STORY PUNCHY (owner 2026-12-15: "build a thread that writes very sad, very atmospheric stories like a pro, collects ideas from the sites it can read; time very sad, money spectacular, every story punchy") !!
Checked by `pipeline/tortenetiro.py` (inside `minoseg.py`) for every film/rope named 20261215 or later.
**1. Start from a REAL seed, never from a blank page.** `pipeline/otletgyujto.py` collects every day (feldolgozo)
what real people say about time and money: top YouTube comments under the most watched time/money Shorts ("I always
told my dad 'next week'..."), Reddit (r/AskOldPeople, r/Parenting, r/daddit, r/Fire, r/personalfinance ...) and news
headlines (the secret millionaire janitor, the lottery that ruined a family). Read `tortenetek/OTLETBANK.md` (top
seeds by sadness / spectacle / engagement, with angle hints) and take ONE unused seed per film. Keep only the TRUTH of
it (the situation, the feeling, the number); invent everything else as Grandpa's own life or someone he knew. Never
the real person, their words, their name, their city or anything that identifies them. Put the seed id in the script:
`"otlet": "3fa9c01b2e"` (own idea: `"sajat"`), and `"tema": "ido" | "penz" | "mindketto"`.
**2. TIME stories must HURT (tema ido).** The craft:
- ONE person you will lose (a dad, Grandma, a son), ONE object that carries them (the ball, his coat, her cup, the
  voicemail, the chair), ONE habit that steals the time (the phone, "one more email", "later").
- The LAST TIME nobody knew was the last: show an ordinary moment, then say it ("That was the last Sunday. I wasn't there.").
- A number RUNNING OUT on screen: a counter going down (`{"counter": [52, 9], "suffix": " SUNDAYS LEFT"}`) or a
  "... LEFT" / "LAST ..." caption. Down, never up.
- Atmosphere: rain on the window/street, the `cold`, `silver` or `rose` palette, the `night`/`past`/`storm` grade,
  the lamps going out (`"lamps": [1, 0, 0]`), slow camera, silence after the hard line (a shot with no narration and `keep`).
- Faces: the kid's hopeful -> sad, young Grandpa's tired, the waiting one's worried. Grandpa himself stays cool, but his
  voice drops ("mood": "tender") and he takes off the shades once (`grandpa_bare`) on the saddest line.
- Understate. Never say "sad", "heartbreaking", "precious"; never cheesy, never graphic. The loss is an empty chair,
  a dimmed room, a counter at 0, a phone that keeps ringing out.
- The sting first, the turn LATE (shot 7-9): the kid can still do what Grandpa didn't. The order is 2-4 words
  ("Call her. Now." / "Go. Catch the ball.").
**3. MONEY stories must LOOK huge (tema penz).** The craft:
- Two people, same start, ONE different habit (the data winner): a tiny number on the left that becomes a monster on
  the right. Show it physically: the money storm (`fx coins`) in 2+ shots, a counter rolling to 1,000+ (`{"counter":
  [0, 74000], "prefix": "$"}`), the year ticker racing (`{"year": [1979, 2026]}`), the briefcase, the car, the bar he owns.
- The flex is quiet: Grandpa never brags, he states ("Tony drives a Cadillac. I own the street.").
- Always a cost in time or family on the other side (data: money with no people flops).
- The small box "EXAMPLE. NOT ADVICE." on the money moment; honest arithmetic in `"note"`; never promise returns.
**4. Every story PUNCHY.** Shot 1 = max 9 words that slap (0k). Each line max 16 words, most 5-10: short, concrete,
spoken. One surprise per story that the viewer did not see coming (the janitor's millions, the dad who WAS at every
game, the voicemail he never deleted). The last line = the kicker, max 10 words, the one people comment back.
No preaching (`you should`, `remember to`, `the lesson is` are rejected): show it, Grandpa orders it.
**5. Before you keep it: the read-aloud test.** Read the narration aloud in the boss voice. Every line that does not
make you see a picture or feel a pull gets cut. If the hook would not stop YOUR thumb, rewrite it first.

## !! 0q. DEEPER: SADDER, MUCH MORE INTERESTING, A DEEP MESSAGE IN EVERY ONE, INVESTING = SPECTACULAR (owner 2026-12-21 23:05 Budapest: "a történetíró szálon dolgozz többet, mert még kell a szomorúbb és sokkal érdekesebb videók, fejleszd, legyen nagyon mély mondanivalója mindegyiknek, a befektetéses meg legyen látványos") !!
Checked by `pipeline/tortenetiro.py` for every film/rope named 20261222 or later; the stock-wide limits run over the
whole stock and flag the OLDEST offenders: rewrite those in place (step 2), that is how the stock gets refreshed.
**Why the old stock is not enough:** 12 of 28 stories ran on the same engine ("I said next week -> they died -> go
call yours"). Viewers learn the pattern by the third video and swipe. A deep story makes the viewer realise something
about THEIR OWN life that they did not know 30 seconds ago; an order at the end ("Call her.") is not a message.
**1. Write the message first, then the story.** `"mondanivalo"`: ONE sentence, 8-25 words, the truth only this story
can tell. Not a cliche (time is money, life is short, cherish every moment = rejected). It usually flips who we
thought the story was about. Examples of the depth we want:
- "She didn't keep my plate warm for me. She kept it warm so she wouldn't have to eat alone."
- "I thought I was buying my son a future. He only wanted the hours I sold to buy it."
- "The rich man in this story is the one who never checked the price of his Saturdays."
- "My father wasn't asking me to go fishing. He was asking if I still needed him."
- "Compound interest works on regrets too. Every year you wait, the bill doubles."
- "Money doesn't grow while you sleep. It grows while you don't spend it - that's the hard part."
- "Kids don't remember what you bought them. They remember whether you looked up."
**2. Pick a story engine (`"motor"`) - never the same as the file before, one engine max 25% of the stock:**
`reveal_object` (a thing found late tells the truth: the box of drawings was all pictures of Dad at a desk),
`role_reversal` (the kid now does to Grandpa what Grandpa did to his father - "Later, Grandpa."),
`wrong_winner` (the one who won turns out to have lost, or the reverse), `secret_sacrifice` (someone paid quietly for
years; Grandpa learns it at the end), `other_side` (the same night told again from the one who waited),
`the_math` (a tiny habit multiplied becomes a truck of a number), `found_letter` (a letter, a note, a diary page),
`last_chance` (a second chance appears - this time someone takes it), `inheritance` (what you leave: money, a habit,
or a hurt), `mirror` (Grandpa sees his young self in the kid's father and stops it in time).
The "next week / later / soon / I let it ring" excuse may carry max 30% of the stock - find other ways people lose
each other: pride, a fight nobody ended, a move, a secret, a promotion, embarrassment, a misunderstanding, money.
**3. The reveal (`"csavar"` + `"csavar_shot"`).** Every story hides one fact until the second half (never the last
shot): who really paid, what the object really was, what the other one was doing, what the number really means.
Plant it early (the object is on screen in shot 3; the line that sounded normal turns out to mean the opposite).
After the reveal the viewer re-watches the start in their head - that is what makes them comment and replay.
Write the reveal in words in `"csavar"` and put the shot index in `"csavar_shot"`.
**4. Sadder (tema ido / mindketto).** One WORDLESS beat after the hard line (a shot with no narration, `"keep":
true`, 1.8-3 s: the empty chair, the phone ringing out in the dark car, the cemetery in fog, the school seat with
RESERVED DAD, `vfx` frost / disintegrate / glass_break, the lamp dying). The turn comes LATE (60%+ of the shots).
Make the loss specific and irreversible, and let the guilt be Grandpa's own, said plainly, never pitied. Use the new
places for it: `cemetery`, `school` (`empty`), `car` (`phone` + `ring`), `rooftop`, and props `empty_chair`, `coat`,
`lamp_out`, `phone` + `ring`. Faces and `feel` (sad, tired) on the ones who wait; tears on the saddest beat.
**5. Investing = jaw-dropping (tema penz / mindketto).** Money storm (`fx coins`) or `vfx` `money_rain` in 3+ shots,
a racing year ticker (`{"year": [1975, 2025], "size": 86}` gets the art deco plate), one counter that ENDS at 100,000+
or 10x+ its start, and the OTHER side as a second counter (spent / lost / what the boat is worth now: $0). Make the
growth visible as an event, not a statement: the doubling beats (every ~10 years at 7% it doubles - tick 4 doublings
on screen: $26k -> $52k -> $104k -> $208k), `glow_up` on the winner at the summit, `disintegrate` on the boat / car /
pile of receipts, `split` two lives on one screen, `crash_in` on the final number. Still: a person and a family cost
in every money story (data), "EXAMPLE ... NOT ADVICE." on the money moment, honest maths in `"note"`.
**6. Interesting = the viewer must not guess the end.** If the panel (2b) can predict the last line from the first
two, rewrite. Open with the strangest true sentence of the story ("I paid my son to visit me. Fifty bucks an hour."),
not with the theme. Also set `"targy"`: the one object of the story (an object may carry max 2 stories in the stock).

## !! 0r. THE YOUTUBE TEAM: SHORT FILMS, AND EVERY ANSWER OPENS THE NEXT QUESTION (owner 2026-12-27: "Epitsd bele ezt nekünk" with the youtube-agent skill; the same day, two videos: "use every word they say so that our videos get more views") !!

The skill is in `.claude/skills/youtube-agent` (11 roles). In a scheduled run you do not start it; its work is in the steps
below. This file wins over the skill. Checked for films/ropes named 20261228 or later by `pipeline/ytcsapat.py` and
`pipeline/kivancsisag.py` (both run inside minoseg.py).
- **Read `elemzes/YT-CSAPAT.md` first** (rebuilt after every analyzer run): the ONE fix of the week, and for every video the 2
  seconds where most people left and the line they heard. Apply the fix in every script of this run.
- **Length = words.** Stay under `word_budget` in `elemzes/ytcsapat.json` (2026-12-27: 54 words = 32 s; the film engine needs 45). Why:
  the voice got slower, so a 65-word film grew from 29 to 39 s, and people watch about 17 s of a film whatever its length:
  under 31 s they see 55% of it, over 36 s 46%. This replaces "50-75 words" everywhere in this file. Cut lines, never speed up the voice.
- **Seconds 4-6 lose the most people** (15-38% in 2 s), usually while Grandpa asks the question of 0k in his den. Keep the
  question, but something new must happen in the picture under it: the object, the person, the place of the story.
- **Open loops.** Every line answers one question and opens the next: "My brother went missing for two days." (What happened?)
  "We found his car at the airport." (Why there?) "One-way ticket to Vegas." (Why Vegas?) In the item:
  `"hurkok": [{"nyit": 0, "kerdes": "Did she ever forgive him?", "zar": 7}, ...]`: `nyit` / `zar` = the shot that opens / answers it,
  `kerdes` = what the VIEWER asks. The biggest one opens in shot 0 and is answered in the last third; never answer one while no
  other is open; about one question for every three lines.
- **First line:** `"horog"` = one of the 21 opening shapes in `kivancsisag.HOROG`, never the same twice in a row. Write 5, pick by ear.
  `hookscore()` only finds vague or slow lines: on our own videos the score did not follow views, so never choose by it.
- **Title:** max 55 characters, not the same sentence as the first line, no vague words (thing, secret, amazing).
- **From somebody else's hit** (2x+ its channel's own median, `elemzes/trendek.json`) take only the title shape and the structure.
- **Long 16:9 videos** carry `"fejezetek": [{"shot": 0, "cim": "3-5 words"}, ...]` in the item (3 or more, the first at shot 0, each 10 s+):
  the upload puts them into the description as chapters.
- **Old stock:** scripts over the budget are printed as tips. When the crew dresses an old script, the writer first cuts it to the budget.

## 0. Read what the viewers told us (analyzer, owner 2026-11-30)
Read `elemzes/jelentes.md` and `elemzes/szabalyok.json` (written by `pipeline/elemzo.py` from YouTube retention data;
it only changes once videos have 300+ views). Follow it in everything you write today:
- `kind_weights`: write more of the kinds with a high weight (long story / short summary / comparison / ages).
- `max_seconds`: keep each kind under that length.
- `cut_scene_types`: people swipe away in these scene types: make them shorter and livelier, or leave them out.
- `hook_rule`: if set, too many people are gone by second 8: do what it says (see also 0r).
- `favour_topics` / `avoid_topics`: more of the topics people watch, fewer of the weak ones (still keep the mix).
Also look in `uploads/` or the latest owner message for TikTok Studio screenshots (watch-time graph): read where people
leave and apply it the same way. Keep at least 10% of new scripts for experiments, so we keep learning.

### 0b. Per platform and per scene (owner 2026-12-01: "tailor everything to OUR viewers, per app")
`elemzes/szabalyok.json` -> `platforms` holds YouTube / TikTok / Facebook separately (`pipeline/platformok.py`):
`times_et`, `length` per kind, `rules`, and `facts` / `notes` marked `adat` (our numbers) or `feltételezés` (assumption).
The full playbook in Hungarian is `elemzes/PLATFORMOK.md`. Apply it like this:
- YouTube decides the script (it brings 95%+ of our views). Write for YouTube's `length` and `rules`; TikTok and
  Facebook get the same video with their own caption (`platform_text`, made automatically by napi.py).
- `cut_scene_types` / `scene_advice` and each video's `fix_scenes` / `avg_leave_scene` in `elemzes/adatok.json` tell
  WHERE people leave. A scene of that kind in a new script must follow the advice (`platformok.ADVICE`): shorter,
  a new visual event in its first second, the payoff earlier.
- `pipeline/minoseg.py` now also runs `pipeline/nezoi.py`: for scripts named from 20261202 on, the viewer-data rules
  are HARD (length per kind, max 2 dark TODAY scenes / 5 s, first number by 4 s in comparisons, a person acting in the
  hook). Older scripts only print them as "nézői tanácsok": apply them whenever you rewrite one anyway.
- Money videos: at most 1 in 6 (data 2026-12-01: 32% stayed and 1 view vs 45-56% for time videos); open them on the
  family/time cost, not on dollars.
These do NOT replace the anti-repetition rules below or the fixed comparison font/style (`engine/SCRIPT_FORMAT.md`,
MONO look: the Studio look since 2026-12-14, Inter white + Studio orange): they stay exactly as they are.

### 0c. WATCH TO THE END (owner 2026-12-03: "10,000 YouTube views this week, much more interesting videos, people must be forced to watch to the end") - HARD RULE, checked by `pipeline/vegignezes.py`
Our data: the winner "10 minutes at bedtime. Who wins?" (25 s MONO race, a question + two labelled sides on frame 0)
got 953 views in 13 h with 54% staying; the statement-hook story "He said next weekend." kept 25%. 100% of our viewers
are new, the biggest group is male 13-17: they decide in about 2 seconds. So EVERY new script:
- **Length:** mono <= 30 s, house <= 36 s, legend/drama <= 42 s (10-13 legend scenes), pulse <= 30 s. Shorter beats longer.
- **Frame 0 = the twist or the bet.** A rolling number, a stamp (FIRED AT 30, NO DEAL) or two labelled sides with a
  question (WHO WINS?). Legends open on the turning point (fired / rejected / threw it in the trash / bankrupt), never
  on the birth year. The hook scene is max 3.4 s.
- **Open a loop, close it only at the end.** The title or caption promises something to wait for: "Who wins at 60?",
  "Watch the score flip at 38...", "Wait for the last part.", "Count what happened after number 13." The answer comes
  in the last 20% in big words (title/punch), then the slogan, and the last picture echoes the first one (replay loop).
- **Re-hook in the middle (30-75% of the runtime):** a `punch` word, a `stamp`, a lead flip (`lead` / `dim`), or a
  "But..." / "Then..." line. Races must make the viewer believe the wrong side is winning first ("Easy win... right?").
- **A new picture every 2-4 s;** no middle scene over 4.6 s.
- **Famous beats generic:** take the legend list (`tortenetek/legend-otletek.md`) top-down; "Who wins?" races with two
  labelled people and a time counter are the best comparison shape we have. Teen-relevant pairs work (scroll vs learn
  guitar, start investing at 18 vs 28, Sunday visits to Grandpa vs one big trip).
Models (2026-12-03, never copy, invent new ones): varolista `2026-12-03-21` ... `2026-12-03-30`.

### 0d. SAFE ZONE + BIG AND FEW (owner 2026-12-09, trend study elemzes/TRENDEK-2026-12-09.md)
- Everything important sits between y 230 and 1450; never place cards/counters/text lower or higher (the phone's buttons
  cover it). If a rendered item has non-empty `zone_hits`, fix the script and re-render.
- Big and few: max 2-3 words per caption chunk, numbers big; prefer a race/lead flip with a stamp (FIRED / QUIT /
  SOLD OUT style) to a slow reveal; end comparisons with a debate question when it fits ("Which would YOU pick?").

### 0e. GRAB THEM: TIME = VERY SAD, MONEY = VERY SPECTACULAR (owner 2026-12-09: "the content is very good, but be much more attention-grabbing: very sad when it is about time, very spectacular when it is about money; we need far more views")
Owner's reference (a heavily viewed TikTok, 15 s, no narration): two rooms, a day/week/month/year clock races, the
delivery bags PILE UP until they bury the spender, the other one's cash stacks up, then everything dims and one line
lands: "SAME DINNER. $10,600 A YEAR APART." Never copy it; our versions live in HOUSE (engine/house.py, 2026-12-09):
- **Money = HEAP house (15-30 s, 4-9 scenes).** `clock` on every scene (DAY 1, DAY 2, WEEK 2 / MONTH 1, MONTH 6 /
  YEAR 1 / YEAR 5, YEAR 10), the spender's `heap` grows 0.08 -> 0.5 -> 1.1+ with a `heap_kind` that IS the habit
  (cup = coffee, bag = takeout, box = online shopping, can = energy drinks, bottle = soda/beer), the saver's `cash`
  0.3 -> 1.0 with `fx: "cashrain"` and a gold `roof` at the invested step. Hook title has the price and a question
  ("$6.50 COFFEE. EVERY MORNING." / "*WHO WINS?*"). Last scene `dim_at` 0.2 + punch "SAME X." / "*$N APART.*".
  Honest arithmetic in the item note, 7% NOT PROMISED note on the invested scene. Model: `forgatokonyvek/minta/house-coffee-heap.json`.
- **Time = LOSS house (18-30 s).** A COUNTDOWN, not a gain: "VISITS LEFT", "SUNDAYS LEFT", "BEDTIME STORIES LEFT",
  "SUMMERS LEFT" counting down on both houses while a loved one (`elder`: true) waits by the chair. The busy side
  goes `gray` + `rain`, the present side collects `frames` (memories). The loved one leaves (`elder`: false) on
  BOTH sides near the end (nobody escapes time, only the memories differ), then `dim_at` + punch
  ("ONE SON HAS 36 SUNDAYS TO REMEMBER." / "*THE OTHER HAS 624.*"), Grandpa: "Call her today, kiddo.",
  music `nightfall` or `heirloom`. Model: `forgatokonyvek/minta/house-sundays-left.json`.
- **Every other time video gets the same sadness:** the hook names the person you will lose and a number that is
  running out ("YOUR DAD HAS 9 SUMMERS LEFT."), the middle shows the empty chair / the phone winning, the turn comes
  late, the ending is grateful but it must sting first. Never cheesy, never graphic; loss is shown by an empty
  chair, a dimmed room, a counter at 0.
- **Every other money video must LOOK big:** numbers huge and rolling all the time, the money physically piling up
  (stack, cash rain, heap), never a static chart.
- **Faces (owner 2026-12-09, liked the @mindmotion02 stick figures):** the black pawns can show a simple white
  line face: `"face"` on mono/legend/drama figures, `face` / `kid_face` / `elder_face` on house sides, one of happy,
  sad, cry, angry, worried, shock, tired (with a little z), confused (with ???), proud, none. Without a value the
  face follows the act (slump = sad, cheer/jump/dance = happy, phone = tired). Put a deliberate face on the 2-3 key
  moments (the shock at the hook, the tear at the loss, the proud smile at the win); real people (`hero`) stay faceless.
Mix: of the comparison slots, alternate HEAP and LOSS houses; legends keep their share. `minoseg.house_problems` checks both shapes.

### 0f. ONLY LEARN FROM 1M+ VIEW VIDEOS (owner 2026-12-09: "every one should have 1 million views; whatever style works, ours should be like that") - studied, see elemzes/TREND-1M-2026-12-09.md
- **QUAD (money, 20-30 s):** `"format": "quad"`, engine/quad.py. 2x2 grid, four people with the SAME pay, each under a
  coloured spotlight with a glass jar and a huge number; a `clock` runs; `stamp` events hit them (LOAN, -70%,
  BURNOUT, CAR #2); the early leader (the flashy one) LOSES, the boring one wins; `winner` + `zoom` flies into the
  winner while coins burst; last scene `dim_at` + punch + slogan. Model `forgatokonyvek/minta/quad-four-friends.json`.
- **ESCAPE (time/discipline, 26-34 s):** `"format": "escape"`, engine/escape.py, shots wheel (hamster wheels with
  salaries + WEEK counter, YOU jumps out) -> crowd (everybody says STAY, the mute icon) -> choice (I'LL START
  TOMORROW / NEXT WEEK crossed out; LATER -> NOW switch) -> climb (stairs in the rain, EXCUSES boulder, FAILS: n)
  -> calendar (DAY 1..365, hourglasses) -> chart (start at 20 vs 40, the GAP) -> top (sunrise, punch). Every scene
  has a short `line` (+ the same `narration`): its words light up while said, one *key* word in gold.
  Model `forgatokonyvek/minta/escape-the-wheel.json`.
- **Time = drama + sadness, second person:** "52 SUNDAYS A YEAR YOU SAID: NEXT WEEK, MOM." - the hidden thing a
  parent did that you never saw (she set your plate, he stood on tiptoe), a counter that grows on their side and
  stays near 0 on yours, the loss, then the number. Caption ends with a share line ("Send this to your mom.").
  Model `forgatokonyvek/minta/house-her-sundays.json` (house `act: "away"`, `plate`).
- **NO SWEARING AT THE START ANY MORE** (owner 2026-12-23: "nem kell a csúnya beszéd az elejére"; replaces the
  2026-12-11 bleeped opener). Do NOT write `"opener"`; the engine no longer adds a bleeped line (`engine/nyito.py`
  ENABLED = False) and minoseg rejects an `"opener"` object. The first shot is the story's own punch line, clean,
  attention-grabbing: a number, a shocking fact or a question (0k). No swear word (masked or not) in the first shots,
  the title, caption, hashtags or thumbnail. Elsewhere at most one masked swear in a `say` bubble, only if it truly fits.

### 0g. BETTER AFTER EVERY VIDEO (owner 2026-12-10: "always analyse the YT Shorts and the famous channels, every video must be better, improve after every video") - HARD RULE, checked by `pipeline/fejlodes.py`
Two files are refreshed automatically by the dashboard workflow; read both before writing anything:
- `elemzes/fejlodes.json` (Hungarian twin `elemzes/FEJLODESI-NAPLO.md`, made by `pipeline/fejlodes.py` after every
  analyzer run): every posted video compared with the 5 before it at the same age (views at 48 h, % still watching at 8 s, % watched)
  -> `videos[].lesson` (better / worse and what was different) and `next_rules` (best/weakest format, title shape,
  topic, length, strongest hook). If `last.lesson.verdict` is "rosszabb", the next script must NOT repeat that
  format + title shape + length combination.
- `elemzes/trendek.json` (twin `elemzes/TREND-FIGYELO.md`, `pipeline/trendfigyelo.py`, once a day via the free YouTube
  Data API): this week's most viewed Shorts in our niches, the famous channels' outliers (2x+ their own median),
  and `writer_rules` (title features and length the winners share vs ours). Learn the SHAPE only (hook type, length,
  structure, pacing); never copy a title, a story, a character or a picture. Channels watched: `elemzes/trend_beallitas.json`.
Every new script gets a top-level field `"fejlesztes"`: one English line naming the lesson or trend it applies and how,
e.g. `"fejlesztes": "last legend lost people at 41 s -> 28 s; hook = rolling number on frame 0 like our best (70% stayed)"`.
`minoseg.py` rejects scripts named from 20261211 on without it. Our own numbers beat trends: where `next_rules` and
`writer_rules` disagree, follow `next_rules`. Keep 10% experiments (a new shape), and say so in `fejlesztes`.

### 0h. EVERY VIDEO LOOKS DIFFERENT + ANIMATE WHAT IS SAID (owner 2026-12-10: "the graphics must always be different, not always the same place and the same house; animate other things while he tells, animate everything; spectacular transitions, thought clouds"; plus a reference sample of glowing line-art objects that appear, connect, get crossed out, crumble and grow)
The engine does the look by itself (`engine/valtozat.py`): every mono/legend/drama/house/quad/escape video gets its own sky
(12: stars, moon, sunset, snow, rain, leaves, fireflies, aurora, city, dawn, petals, dust), its own Grandpa corner
(fireplace, porch, rain window, garden, library, lake dock, snow window, balcony, campfire, attic), its own version of
each everyday place (three living rooms, two offices, two kitchens, two streets, two parks, mirrored or not), its own
house style (gable, cottage, modern, A-frame, townhouse, log cabin) and its own three transitions (iris, clock sweep,
push, zoom, blinds, ink, sand, flash). It never repeats the last videos (tortenetek/latvany_elozmenyek.json).
Grandpa -> story always opens through his THOUGHT CLOUD and story -> Grandpa shrinks back into it.
What YOU must do so this works:
- Use MANY different places: never the same "place" in more than 2 scenes of a video, at least 3 different ones, and not
  the same main place as the previous video. New names you can use: train, hospital, school, lake, garden, garage,
  store, concert, car, airport (plus kitchen, office, park, living, street, bedroom, cafe, bank, playground, beach).
- Write narration with CONCRETE things in it (phone, coffee, money, home, clock, Sunday, job, mother, book, TV, car,
  dinner, bed, song, garden, plane, gift ...): each one pops in as a glowing illustration the moment it is said, and
  in Grandpa's scenes it appears in the thought cloud over his head. "Never / didn't / quit / failed / closed" crosses
  the thing out, "gone / wasted / spent / lost" makes it crumble into dust, "grew / doubled / compound" grows a curve,
  two things with "instead / but / or / than" get a not-equal sign between them.
- Pin parts of the look only for a reason: "look": {"sky": "snow"} (a winter story); "transition": false on a scene keeps
  a hard cut; "auto_anim": false on a scene turns the illustrations off.

### 0i. INSPIRATION FROM EVERYWHERE, MORE SPECTACULAR EVERY DAY (owner 2026-12-10, standing order: "impress me, very interesting and spectacular videos, improve every day, collect information and inspiration from everywhere: YT, Facebook, Insta, TikTok")
Read the newest day in `elemzes/INSPIRACIO.md` (TikTok / Facebook / Instagram / YouTube notes, collected daily in the
owner's Chrome, read-only) next to `elemzes/TREND-FIGYELO.md`. Every run, at least ONE new script must take an idea from
the newest day's "Mit csinálunk ebből" list (a series header, a new look like neon split screens, a would-you-rather, an
elimination race...) and say so in `fejlesztes` ("inspiracio 2026-12-10 #2: neon split, two endings"). Each day's
videos must look more spectacular than the day before: more motion, bigger numbers, a visual you have not used yet.
Never copy a title, a character, a series name or a picture; build the SHAPE with our engine and our Grandpa.

### 0j. WHAT IF (owner 2026-12-11: "let's make videos like this, try long ones too, the What if topic is hot right now") - studied, see elemzes/WHATIF-IFVERSE-2026-12-11.md
- **2026-12-14: the `whatif` engine look is retired.** "What if ...?" lives on as the hook and title of FILMS (0k, 0l);
  the long 16:9 What if videos are engine/anim films with `"aspect": "16:9"`. The rest of 0j is history.
- **Long What if = one item, two films** (owner 2026-12-14: "the long ones too, only this graphics, max effort"): the
  item is the 9:16 Short (`"format": "film"`, `script`) plus `"long_script"` (the same story as a 16:9 film:
  `"aspect": "16:9"`, 40-90 shots, 600-1100 words, all six sets, `"keep": true` on visual beats; aim 900+ words for
  6-7 min because shots follow the voice) and `"long_title"` ("What If ...?"). Napi offers the long one as its own
  studio item (YouTube only, normal video, own thumbnail).
- **Clickbait thumbnail for every long film** (owner 2026-12-15: "the long videos need a good clickbait picture, max
  effort"): `long_script.thumb` = `{"text": ["WOKE UP", "AT 80."], "gold": ["80."], "cards": [{"shot": {...}, "t": 1.0,
  "badge": "30"}, {"shot": {...}, "t": 1.0, "badge": "80"}]}`. 1-3 giant words (max 2 lines, max 11 characters a line,
  the shocking number gold), two cards = BEFORE / AFTER of the story (each a single film shot without narration,
  the figure big in frame), badges = the two numbers that clash. engine/filmthumb.py puts boss Grandpa pointing at
  them. Check it: `python3 engine/filmthumb.py <script.json> /tmp/t.png` and look at it.
- **Long cadence:** 2 long videos a week, Tuesday + Saturday 20:00 channel time (main evening prime) (config `long_weekdays`, `long_time`);
  write about 2 long What if scripts a week, not more. Model:
  `forgatokonyvek/20261214-1800-film-whatif-woke-up-at-80.json`.
- `"format": "whatif"`, engine/whatif.py (see its docstring for every scene key). Second person ("What if YOU ..."),
  present tense, Grandpa tells it from the rocking chair (scene 2, one scene in the middle, the last scene).
- **Title = "What If ...?" with ONE number or one instantly pictured idea** ("What If Every Minute on Your Phone Cost
  $1?", "What If You Woke Up at 80 With All Your Memories?"). No PART 2 / sequels (they lost half the views each time).
- **Arc:** hook (the number above YOUR head on frame 0) -> Grandpa sits the grandchild down -> the power feels great
  (small wins, then bigger: work, money) -> the hidden cost (`bars` of the 24 hours, the felt calculation) -> a person
  at stake with a hard number (MOM: 10 DAYS LEFT) -> `"stamp": "THE TWIST."` (the rule measures something else) ->
  the turn (calendar with names, phone in a drawer, $X a day invested, 7% NOT PROMISED note) -> back to Grandpa, the
  grandchild puts the phone down -> one gold calculation -> slogan + a cliffhanger question for the next What if.
- **One script = two videos, both go to the studio automatically** (owner 2026-12-11): the 9:16 Short (scenes with
  `"short": true`, `short_narration` <= 10 words, 10-14 scenes, 45-60 s, item `title` = short title) and the long
  16:9 YouTube video (ALL scenes, 55-70 scenes, 850-1000 words = 6-7 min, `long_title` = "What If ...?", posted as a
  normal video with `script.thumb`, own soft music `script.music`, e.g. "memory"). Model:
  `forgatokonyvek/minta/whatif-woke-up-at-80.json`.
- **People move like an animated cartoon** (owner 2026-12-11, engine/toon.py): every figure has arms and legs; use
  walks (`from`/`to`, `move_at`, `move_dur`, `end_dir`), act timelines (`"acts": [[0, "phone"], [1.6, "hug"]]`),
  `hold` (phone, cup, ball, briefcase, balloon, flower), kinds you / you_old / pawn / mom / child / girl / teen / old.
  Acts: idle walk run jump cheer wave point phone work talk slump cry sit sit_phone dance hug carry shrug think sleep
  kneel clap. Every scene should have movement or an act change; `rewind` = time runs backwards.
- Sky moods: happy memory = `warm` (bright), phone / overwork = `dark` or `red`, normal = `night` / `dusk`.
  Every scene acts out its sentence (`act`, faces on YOU and the pawns), a new place or picture every 2-5 s.
- About 1 whatif in every 4 videos (owner 2026-12-11: "What if can go into the Shorts too, very interesting"). Model:
  `forgatokonyvek/minta/whatif-hours-left.json` (never copy it; topic list in the elemzes file).

### 0k. HOOK ORDER: PUNCH FIRST, THEN THE QUESTION, "WHAT IF" FIRST (owner 2026-12-11: "start with something punchy like the swearing, then ask this attention-grabbing question, but What if should be first")
- **Every video opens in this order:** (1) the punch: Grandpa's short, CLEAN, blunt line, no swearing (owner
  2026-12-23: no bleeped opener any more) ->
  (2) right after it, within the first 3 s, ONE curiosity question in the second person -> (3) the story.
- **Question openers, in priority order.** "What if" is the first choice and the most used, about every second video.
  The others rotate, and none repeats in 3 videos in a row:
  1. **What if ...?** - "What if every minute on your phone cost you $1?"
  2. **POV:** - "POV: You're 80 and you finally understand what mattered."
  3. **The last time you ...** - "The last time your dad carried you, nobody told you it was the last time."
  4. **Day 1 vs Day 365** - "Day 1 of saving $5 a day. Day 365..."
  5. **Nobody tells you ...** - "Nobody tells you your parents get old while you're busy."
  6. **Would you rather ...?** - "Would you rather have $1 million or 10 more years with your family?"
  7. **Imagine if ...** / **What happens when ...** / **You have 24 hours to ...** / **Everyone has a number ...** /
     **I wish someone told me ...** / **This is what X looks like** / **Grandpa, why ...?** /
     **Stop scrolling if ...** / **If you're reading this ...** / **You won't believe what ...**
- The question also goes into the title (same opener), with ONE number or one instantly pictured idea.

### 0l. FILM: REALLY ANIMATED MINI FILMS + THE BOSS GRANDPA (owner 2026-12-14: "animate it properly, max effort, build yourself a pro editing and animation add-on"; "Grandpa: nonchalant, rich and wise, cigar, sits cool, points, mafia-boss swagger"; + black sunglasses, gold watch, gentleman's suit, walking cane, lifelike faces, smoother motion)
- **The toolkit:** `engine/anim/` (read `engine/anim/README.md` first: sets, seats, coordinates, actions, faces,
  palettes, timing). Characters act out every line, the camera moves like a film camera, cuts sit on the story beats,
  foley comes from what they do. Script: `"format": "film"`, the film spec in `"script"`. Models (never copy their
  stories): `engine/anim/examples/name-your-price.json` (the owner's latest sample), `one-hour-a-night.json`.
- **Grandpa = the boss.** Look `grandpa` (black shades, three-piece suit, gold watch, cane, cigar). He sits in his
  den wingback (`"seat": "chair"`) or in the booth of HIS OWN bar under the GRANDPA'S neon (`"set": {"name": "bar"},
  "seat": "booth"`); `puff`, `gesture` point / wave_off / lean_in / open / count. Blunt, few words, a flex now and
  then ("Tony pours my whiskey now."), tender when it is about family. Young Grandpa = `young_grandpa`.
- **Faces:** give every actor a `"face"` track that follows the story (`[[0, "hopeful"], ["v1-0.4", "sad"]]`;
  names in the README). The mouth of whoever talks moves with the voice by itself.
- **Timing = the voice.** Do NOT set `voice_at` (only shot 1 may) and do not pad `dur`: a narrated shot lasts its line
  plus the natural pause, so the voice flows with no dead air (owner: "darabos", "akadozik"). Use `"keep": true` only
  for a visual beat that must finish. Write action / text / camera times relative to the line: `"v0"`, `"v1"`,
  `"d"` with offsets (`"v1-0.3"`, `"d-0.2"`).
- **Shape:** shot 1 punch (2-9 words, 0k) -> shot 2 the question (0k) -> `bubble` into the memory (office 1978, the
  apartment, the rainy street, the stairs) -> one hard TURN (`"turn"`: coin storm, lightning, a door, a decision) ->
  payoff (years tick on the stairs, the summit) -> `unbubble` back to Grandpa -> the felt number (counter) -> a short
  closing order to the kid. 8-10 shots, word budget: 0r (under 32 s; data: under 30 s ~8x the
  views), max 16 words per shot, a boxed CAPS caption (max 26 characters) on most shots, money moments get the money
  storm (`"fx": {"coins": [...]}`), money stories carry "EXAMPLE. NOT ADVICE." (small box, `"size": 28, "y": 250`).
- **Sad beats have props now (2026-12-15):** in `den` / `apartment` sets: `"empty_chair": true` (Grandma's chair,
  shawl, glasses; seat `"chair2"` + the actor's `"alpha"` fading to 0 = she is gone, the chair stays), `"coat": {"on":
  [[0, 1], [1.2, 0]]}` (his coat leaves the stand), `"lamp_out": t` / `"bulb_out": t` (the light flickers and dies),
  `"phone": true, "ring": [t0, t1]` (it rings, nobody answers; `"mobile"` = a phone lighting up), bed `"clock"`.
  Use them for the TIME stories (very sad), one or two per film, never all at once. Details: engine/anim/README.md.
- **Every film looks different:** story places by the PLACES rule at the top (den = Grandpa's narration), the film `"palette"`
  (golden, teal_orange, cold, rose, emerald, amber, silver), neon words/colours (`sign`, `neon`), props (cup, ball,
  briefcase, glass, phone, book), the street car (`car`, `car_col`), years and the type of story (his own past, a
  rival, Grandma, his son, a test for the kid). Titles: prefer questions (What if ... / Would you rather ...?) inside
  the title-shape rotation limits (ismetles: max ~35% of the stock per shape).
- **Check:** `film.validate(spec)` must return `[]` (napi moves failures to hibas/); `python3 pipeline/minoseg.py
  <file>` checks the rest. A quick look: `film.still(spec, shot_index, t, "out.png")`.

### 0m. ROPE = GRANDPA'S OWN CLIMB WITH THE GOLD THREAD - MAIN DIRECTION (owner 2026-12-14: "things that happened to Grandpa and that's why he became successful", "let's BE like these", "not bro but grandma", "the turn lands on the drop")
- `"format": "rope"`; the script is a FILM spec (0l, engine/anim/README.md) and renders through anim.film. Never the
  old engine/rope.py look. Model: `engine/anim/examples/rope-nobody-bet-on-us.json`; refs elemzes/ROPE-REFERENCIAK-2026-12-14.md.
- Grandpa tells HIS OWN invented life (never a real person): the start with nothing, the people who said it won't
  last, the gold thread (`"threads"`) that kept pulling him (a goal, his future, Grandma), everyone has one and most let
  go (extras whose thread has `"drop"`), years of nights (counter), a hard setback on the stairs (storm, `break`,
  `drop`), the get-up, the payoff at the summit = the TURN (`"turn"`, TikTok drop), back to the boss chair, the thread
  goes into the grandchild's hand.
- About 1 in 3 rope films is Grandpa + Grandma (kind "woman"): they boost and pull each other up, thread hand to hand.
- At least 3 shots with `threads`; every film different years/setbacks/twist, and its real-life places by the PLACES
  rule at the top (the stairs stay the climb metaphor; where he worked, met Grandma, lost and won change every film:
  diner, station, hospital, beach, park, home, office, street ...). Money stories: how he became financially independent, "EXAMPLE ... NOT PROMISED. NOT ADVICE.".

### 0p. BIZ = GRANDPA PITCHES A BUSINESS TO THE KID (owner 2026-12-21: "let's try videos where Grandpa presents different businesses, what if you... e.g. a car dealership or any company, give the kid an idea"; "let's make these videos too")
- A `"format": "film"` script with `"biz": "<business>"` on the item (next to "tema": "penz"). Model:
  `forgatokonyvek/20261221-0800-biz-car-dealership.json`; ideas + used list: `tortenetek/biz-otletek.md` (tick what you use).
- Shape (8-10 shots, 25-35 s): punch line in the den ("You want a Ferrari, kid? Don't buy one.") -> the question
  "What if you opened a <business>?" -> bubble into the business: the SMALL first step with a real-feeling number
  (counter), the money moment (SOLD banner / coins / cheer) -> THE TURN = "the secret nobody tells you" (how the
  business really makes its money: repeat customers, memberships, service, location) -> a scaled EXAMPLE counter
  with an "EXAMPLE: ..." box -> unbubble to the den, Grandpa points, the kid looks up from the phone -> last line =
  one small action ("Start with one.").
- Places: set `"lot"` (engine/anim/biz.py, README "Business places"): `kind` cars (showroom + lot, SOLD slam via
  `"sold": [[t, car]]`, price tags, air dancer), wash (tunnel, brushes, `car_x` track), coffee (shop window,
  stools); `time` golden | day | night; `sign` = the business name (use the kid's name: MILO MOTORS, MILO'S COFFEE).
  Other businesses use the other sets. Every BIZ film a different business and a different time of day.
- Numbers: round, realistic examples, never a promise ("EXAMPLE", caption "Example numbers, not a promise."), no real
  brands, no "get rich quick". Share: about 1 in 6 films until the analyzer has data, then follow the views.

### 0n. DON'T ASK, DO WHAT WORKS (owner 2026-12-11 standing rule: "always improve yourself, don't ask, just do it, what works should go; analyse the trending channels; the graphics must get better and richer day by day")
- Never wait for the owner to approve a content, format-mix, length, title or graphics change that the data supports:
  make it in this run. The mix already follows the data by itself (`elemzes/szabalyok.json` kind_weights now include
  each kind's reach from `fejlodes.json`); you follow it and the 0g/0i lessons.
- What worked (verdict "jobb" in fejlodes.json) -> write 1-2 more in that shape right away (new topic, same structure).
  What failed twice in a row -> rewrite its hook and length, or pause that shape until the data turns.
- Every run, at least one script uses a look or motion the last videos have not had (the newest INSPIRACIO day, an
  unused film/rope variant, a new prop, a new transition). Say it in `fejlesztes`.
- Nightly maintainer run (2:17, reads this file): the owner allows (2026-12-11) that its "one small improvement" is
  ONE visual improvement of the video engine (engine/*.py) taken from the crew's wish list (csapat/TANULSAGOK.md,
  "Kérések a motorhoz", best first; delete it there when done), the newest INSPIRACIO.md ideas or the best video
  in FEJLODESI-NAPLO.md: render a before/after sample, keep it only if it clearly looks better and every script still
  renders, and note it under today's date in INSPIRACIO.md ("Beépítve éjjel: ...").
- Still hard limits: the owner's fixed rules above (Grandpa in every video, safe zone, no copyrighted music, masked
  swearing rules, MONO font/colour, no noir, never copy others' titles/characters/pictures), and nothing about posting
  times, secrets or platforms.

## 1. Change requests first
For every file `varolista/20*.json` whose `"status"` is `"revise"`:
- Read `"feedback"`: the producer's change request, often in Hungarian. Apply it faithfully to
  `title`, `caption`, `hashtags` and `script`, and keep what already works. The script stays in English.
- Validate the script (see step 3). Then set `"status": "rerender"` and keep every other field as it is
  (`key`, `version`, `video_url`, `feedback` may stay). The GitHub workflow renders it and shows it on the dashboard again.
- If the renderer can't draw what was asked, make the closest version, put a one-line Hungarian explanation
  in a field `"note"`, and still set `"rerender"`.

## 2. Keep the story stock full

**GRAPHICS + MUSIC RULE FOR EVERY FORMAT (owner 2026-12-02 12:50, after the PULSE samples: "every video should have this much graphics; the music should be trendy, no copyright").**
- Every scene shows at least 2 moving graphic elements besides the text (icons, counters, props, figures, fx, chart, stack...), and the picture changes at least every 2-3 s. No scene is just a line of text on a background.
- Every number the viewer should feel gets a counter or a visual (stack, chart, calendar, clock), never only words.
- Music: never set `"music"` to a real song or a downloaded track. Leave it empty and the engine picks one of our own trendy compositions for the format (engine/zene2.py, real sampled instruments: slowed, phonk, succession, memory, lofi, hybrid; old engine/music.py names are ignored except PULSE `vault`), different every video. The engine also punches the picture on the beat, flashes hard cuts and adds fine film grain (script `"finish": false` turns it off).
- Of the "short" slots in the mix, about 2 in 3 should be PULSE videos.
First run `python3 pipeline/minoseg.py forgatokonyvek/*.json`: every existing story it flags must be REWRITTEN in
place until it passes (the rules get stricter as the owner refines the concept). Then count `forgatokonyvek/*.json`.
If there are fewer than 12 film/rope scripts, write new films until there are 12 (2026-12-14: films are richer, 12 is the floor).
- One file per video, named `YYYYMMDD-HHMM-NN-short-slug.json` (time of writing, so they sort oldest first).
- Content: `{"title": ..., "caption": ..., "hashtags": [...], "tema": "ido|penz|mindketto", "otlet": "<seed id from tortenetek/OTLETBANK.md or sajat>", "mondanivalo": "<the deep truth, 1 sentence>", "motor": "<engine 0q>", "csavar": "<the reveal>", "csavar_shot": <index>, "targy": "<the object>", "script": {...}}` (0o)
  - `title`: max 60 chars. `caption`: 1-2 warm sentences, no hashtags. `hashtags`: 4-6 words without `#`.
  - `script`: the grandpa_engine format in `engine/SCRIPT_FORMAT.md` (cine scenes, see Style below).
- Never repeat an idea from `tortenetek/elozmenyek.json` (titles already used) or from the files already in
  `forgatokonyvek/`. Vary the relationship, object, metaphor and structure.

**NO TEMPLATE / ANTI-REPETITION (owner 2026-11-30, HARD RULE):** YouTube demonetizes automated channels for
"repetitive / inauthentic content": the same title shape, the same opening sentence, the same closing line, the same
hashtags and the same few topics in every video. `pipeline/minoseg.py` (via `pipeline/ismetles.py`) flags all of it:
- TITLE SHAPES rotate: plain question / short statement / "What if..." / number + noun ("18 summers") /
  "Name: subtitle" / dash hook ("He said later - 20 years ago") / two beats ("Same table. Four screens.") / A = B.
  No shape over 35% of the stock; napi never puts the same shape right after the last 2 videos.
- TOPIC: set `"topic"` to one of kids, partner, parents_grandparents, friends, work_life, phone, money (shares about
  4/3/4/2/3/2/2 of 20). Check new ideas against everything in `tortenetek/elozmenyek.json` AND near-duplicates
  (same object, metaphor or twist), not only the same title.
- OPENER and LESSON sentences: never the same sentence shape as another script (names are masked when compared).
  Vary who speaks first, the verb, the length, the rhythm; sometimes start with the grandchild's question, sometimes
  with Grandpa's line, sometimes with an object ("The phone buzzed again.").
- GRANDCHILD NAME: a different name each time (Noah, Zoe, Ella, Jack, Nora, Owen, Ruby, Finn, Ivy, Theo, ...), and
  sometimes grandson, sometimes granddaughter.
- HASHTAGS: a different mix every time (1-2 broad + 3-4 specific to this story); never the same set as the last 3.
- STRUCTURE: don't always use the same order or rhythm; the models in `forgatokonyvek/` are examples of beats, not
  forms to fill in.

**AGES format (owner 2026-11-30, "make one like this" after a 2.5M-view short):** about 1 in 6 long videos can be
`"format": "ages"` (see `engine/SCRIPT_FORMAT.md`, model `engine/examples/ages-finn.json`): the same shot across the
years, Grandpa and the grandchild, one asks and the other answers; the answers get shorter, the phone comes, the room
gets colder, one SILENT beat (only a caption), then a small plan (green calendar tag) brings them back and they laugh.
Never copy the model's lines or the original short (dad/son, ball, drawing, fishing rod, door): new relationship angle
(Grandpa teaching a skill, Grandma's recipe, the old car, chess, the garden, letters), new props, new lines, new ages.

**MIX (owner, 2026-11-29 22:58, ALWAYS):** the studio queue must always be mixed and mostly about TIME. Rotate
long story -> short summary -> comparison (allegory/metaphor/compare), then again. Money videos at most ~1 in 4, and
after a money video the next three are time videos. `pipeline/napi.py` `mix_order()` picks in this order; when you
refill the stock, write first whichever of the three kinds (long / short / comparison) has the fewest scripts, and
keep each kind at 5+ scripts.

**REFERENCE STUDY 2 (owner 2026-12-02: 6 more viral shorts, "study every part and apply it"; full notes in
`elemzes/REFERENCIAK-2026-12-02.md`). We copy the CRAFT, never their characters, stories, lines or art. ALWAYS:**
- **The number is on frame 0 and it MOVES.** Scene 1 shows a specific number from the very first frame and it rolls
  (`counters` with `"at": 0.0, "roll": true`, from a bigger/smaller number to the shocking one: 9,999 -> 6,570 DAYS).
  minoseg flags a mono/legend hook without a number on frame 0.
- **Hook formulas that worked** (rotate them, never the same shape twice in a row): the BET ("WHO WINS? / SAME JOB.
  SAME KIDS."), the COMFORTABLE TRAP ("<nice thing> is the most comfortable trap"), the WHY of a famous fact ("Why did
  <famous person> ...?"), SAME X. DIFFERENT Y., the UNDERDOG TRUE FACT ("<famous company> once hired a man to sweep
  the floor"). Then answer the hook with ONE gold line at the end ("THE SATURDAYS DID.").
- **Comparisons are a RACE, not a reveal** (our viewer data: people left right before the one big number). In MONO
  comparisons use a running `"score"` under the two figures in 3+ scenes (values roll from the last scene's number,
  the leader glows gold, the other dims), and the lead must CHANGE at least once: the tempting choice leads first
  (big trip, bigger salary, buying the house), the planner overtakes and wins. Add a `"tick"` time counter (YEAR 1 ->
  10, MONTH 01 -> 12, KID'S AGE 4 -> 14) in 2+ scenes so people stay to see the end. Numbers MUST add up; put the
  sum in `note`. Model: `forgatokonyvek/minta/mono-who-wins-saturdays.json` (never copy it).
- **One persistent world.** Keep the same two people in the same spots across the race scenes; change the place,
  the props and the numbers around them, so it feels like one continuous story, not a slideshow.
- **Kinetic words with a PUNCH.** In legend scenes, give at most one word per scene in `"punch": ["trap"]`: it slams
  in alone and huge (like "NOT." or "DEADLINE."). Use it 2-4 times per video on the turning words.
- **Light tells who wins:** the winner glows gold at the end, the loser is `"dim": true` and `"act": "slump"`. Red
  only for loss (tax, debt, salary stopped), gold only for the good choice.
- **End with the answer + a follow tap:** the last scene can set `"follow": true` (our own FOLLOW GRANDPA pill gets
  tapped), after the slogan. The last picture should echo the first one, so a replay loops.

**EVERYBODY MOVES AND ACTS OUT THE WORDS (owner 2026-12-02: "the people should move much more and DO what you say,
so it is a richer experience"). ALL formats:**
- The engine now does it automatically: a figure/actor WITHOUT an explicit `"act"` (mono, legend, drama) or
  `"action"` (story/cine scenes) acts out the first verb of the scene's narration/caption (ran -> run, worked ->
  work at a laptop, scrolled -> phone, laughed -> laugh, danced -> dance, cooked -> cook, hugged -> hug, said -> talking
  hands...). People who speak in a drama bubble talk with their hands; idle figures step into the shot and gesture.
- So WRITE ACTION SENTENCES: every narration names a visible action ("She ran to the gate.", "He typed until nine.",
  "They danced in the kitchen."), never an abstract one ("Time passed."). Set `"act"`/`"action"` yourself only when
  the picture should show something else; `"auto_act": false` on a scene turns it off. New mono acts: `talk`, `dance`.

**TRENDS (owner asked 2026-11-29 23:20: copy what the most-viewed Shorts do, in OUR style, own art only):**
- Frame 0 is the thumbnail and the loop point: the hook text is on screen from the very first frame (the engine
  does this for `"hook": true` lines at 0.0). The hook is a SPECIFIC NUMBER ("40 BIRTHDAY TEXTS. 0 VISITS."), a
  contrast ("HE EARNED MORE. HE ENDED WITH LESS.") or a social comparison ("THE AVERAGE PARENT: 3 MINUTES A DAY").
  Never a vague mood line.
- Open on a relatable moment the viewer is living right now (scrolling the phone in the dark, laptop on a Saturday).
- One idea per video, under 60 s; summaries 10-16 s (they get replayed).
- Titles carry the number or the contrast (e.g. "$73 a month = $89,058", "18 summers. That's all you get.").
- Loop: the last line answers or echoes the hook so a replay feels like the start of the same story.
- The key number is circled by a hand-drawn marker in result and calculation cards (engine does it; `"circle": false`
  on a result scene turns it off). Keep the number big and alone.
- Same grandpa, same voice, same slogan in every video: consistency builds the channel.

**GRANDPA IS THE FACE (owner, 2026-11-30 13:25-13:29, ALWAYS):** channel name "Grandpa Knows" (renamed 2026-12-02,
was "Grandpa Stories"; hashtag #grandpaknows, never #grandpastories or #timeglass); the character is
simply "Grandpa" (no personal name; `config.json` `host_name`). He is in EVERY video: long stories open and close in
his rocking chair (as before, with a "GRANDPA KNOWS" badge); summaries, comparisons and metaphors automatically get
a 2.8 s closing shot of Grandpa in the rocking chair with the grandchild, a badge (GRANDPA'S MATH / GRANDPA: TWO PATHS /
GRANDPA'S WALLET) and his one warm line. Give every non-story script a fitting top-level `"host_line"`: 2 short lines,
max 22 characters each, warm and a little humorous, never preachy, e.g. ["THE JAR DOESN'T LIE,", "*KIDDO.*"].

**VARIETY (owner, 2026-11-29 23:26, ALWAYS): "every video must have different events and a different place; until now
the same thing happened in the same place."** Every story is its own little world:
- Every BACK THEN scene in its own place, at least 2 of the newer places (winter_snow, harbour_sunset, forest_trail,
  farm_day, market_day, orchard_autumn, wedding_garden, fairground_night, train_station, library_day, birthday_party,
  classroom_day, workshop_evening, dinner_table, cinema_night, roadside_sunset, rooftop_night, stadium_night ...), and
  never 4+ of the same back-then places as another story in stock or in the last 10 queue items.
- Real activities, not just laugh/jump/cheer: at least 5 different actions per video, 2+ of them activities (cook, dig,
  fish, read, guitar, kite, paint, hug, wave, clap, bike, skate, blow_candles, sit_ground). Let the narration name the
  activity that is on screen (baking bread -> kitchen_morning + cook; fishing with his father -> lake_day + fish).
- Vary the TODAY places too (office_night, living_evening, train_station, cafe_evening, dinner_table with phones,
  bedroom_dawn, street_night, rooftop_night, cinema_night) and the people (mom, dad, grandma, teen, child).
- `pipeline/minoseg.py` checks all of this across the whole stock (variety: ...): fix every flag.

Style (owner's FINAL concept, 2026-11-29 14:12, ALWAYS; `forgatokonyvek/regi-koncepcio/` holds old-concept stories:
never use them as models and never move them back): **Grandpa tells his grandchild how it was BACK THEN, when he was
young: lots of real, quality time with Grandma, his mother, his family and his friends (football in the park, dinners,
Sunday walks, friends knocking on the door). Against that, TODAY: phones, work and time that is not quality time steal
it all.** The turning point shows how a little planning brings that quality time back. Models: the newest files in
`forgatokonyvek/` (e.g. `*-four-screens.json`, `*-one-call-a-month.json`) and `varolista/2026-11-29-1..3.json`.
Format: third-person narrator, fast and ACTION-PACKED (owner 2026-11-29 14:19: more happening on screen, less text):
12-16 scenes, story scenes max 10 words of narration and `duration` 2.0-2.5, 30-55 s. Let the picture tell it: most
scenes need movement, and every BACK THEN scene must move: `run` (from/to across the screen), `jump`, `dance`,
`laugh`, `cheer`, `throw` + `catch` with scene `"toss": [i, j]` (a ball flying between actors i and j), `walk_in/out`.
Today scenes can be still (that is the point: people frozen on phones),
no top-level `"slogan"` needed: `pipeline/napi.py` gives every video a closing line from `pipeline/ismetles.py`
SLOGANS that none of the last 5 videos used (write your own + `"slogan_fixed": true` only if the story needs it).
The example sentences below show the BEAT, never copy their wording (see NO TEMPLATE below). Scene by scene:
1. **HOOK** (`"hook": true`, `duration` 2.0, `cam` `zoom_in`): today's shocking truth first, clickbait style ("Three
   hours a day. Gone into a screen."), a `red` hourglass on screen, 2 big top `lines` at `"at": 0.0` (max 22
   characters each, the second one in `*accent*`), a 4-10 word narration that is NOT a question.
2. **TELLING** `{"type": "tell", "part": "open", "duration": 3.0, "child_phone": true, "narration": "<grandchild
   doing something on a screen> + <Grandpa starting to tell about his own days>"}`, every time worded differently: the all-black grandpa rocks in his rocking chair, the grandchild
   sits on the floor looking at a glowing phone, then looks up; a thought cloud grows into the story. 6-12 words.
3. **"What if..."** question in big top `lines` (`space_time` set with grandpa is fine).
4. **BACK THEN** (2-3 scenes, `"era": "then"`, bright day sets): Grandpa's youth (say it a new way each time: "At
   twenty, ...", "In 1968, ...", "Long ago, ...", "Before phones, ...") with quality time with
   Grandma, his mother, family, friends. They were HAPPY: laughing, playing, having fun (bubbles like "HA HA!"); the
   engine paints "then" scenes in vivid, warm, colourful tones. Young grandpa is `teen` or `dad`, his mother is
   `grandma`, Grandma when young is `mom`.
5. **TODAY** (2-3 scenes, `"era": "today"`, dark sets): "Today, ..." people who cannot put the phone down or work too
   much; the engine paints "today" scenes darker, colder and washed out. The hook is `"era": "today"` too.
6. **TURNING POINT** (`"turn": true`, second half): a small planning act brings the quality time back (calendar entry as
   a green actor `tag`, max 14 characters, e.g. `"tag": "6PM: DINNER", "tag_color": "green"`; a hourglass filling
   `green`, `"era": "then"`: the colour comes back). Then one happy bright-day scene (`"era": "then"`).
7. **LAST: closing telling scene** `{"type": "tell", "part": "end", "duration": 4.5, "phone_down": true, "narration":
   "<the grandchild gets it, in a new way each time> + <the lesson about planning time>", "calc": {"text": ["3 HOURS A DAY", "*ON THE
   PHONE*"], "to": 45, "suffix": " DAYS", "note": "EVERY SINGLE YEAR"}}`: back with grandpa, the phone lies on the floor,
   the grandchild understands (understood / realized / nodded / put the phone down ...) and the lesson is about planning time for what matters.
   **ONE calculation per video, only here**, simple and felt, and it must add up (3 h x 365 = 1095 h = 45 days;
   1 visit a month for 20 years = 240 visits). No other counters in the video.
**MONEY AND TIME stories (owner 2026-11-29 14:25): about 1 story in 4.** Grandpa is financially independent, because he
started early and did not spend on useless things. Same structure (back then vs today, turn, one calc), but the theme is
time and money: starting to invest early vs late (government bonds, stocks, index funds in general words), or what the
small daily spending adds up to if you put it aside instead. The turn is still a small planning act (a monthly calendar
entry: "1ST: INVEST"). The ONE calc shows the money, with `"prefix": "$"` and `"suffix": ""`, e.g. `{"text": ["$5 A DAY",
"*ON COFFEE TO GO*"], "prefix": "$", "to": 1825, "suffix": "", "note": "A YEAR, JUST SAVED"}` (5 x 365). If growth is
shown, the note must state the example rate ("AT 5% A YEAR, EXAMPLE") and the maths must be right for that rate. Never
promise returns, never name a specific stock, fund, bank or broker, never say "guaranteed"; it is a story, not advice
(a course about this will come later on the website; do not mention it yet).
**COMPARE videos (owner 2026-11-29 15:00): about 1 new item in 3.** Short 10-15 s visual comparisons with NO
narrator: "same family, two evenings": the top half is TODAY (phone in hand), the bottom half is the SAME moments with
the phone down (football, dinner, games). Top-level `"format": "compare"`, `end_card` false, no narration anywhere.
Exactly 3 scenes: a `cine` hook (`"hook": true`, 1-2 big `lines` at 0.0, max 22 characters), a `split` scene
(`top`/`bottom` halves, each with a 16-character max `label`, a `count` [start, end] in hours, and 2-4 `moments` with
a `set`, a `clock` and actors; top moments `"era": "today"`, bottom moments `"era": "then"` and moving) and a `result`
card (2 rows, each value = that half's count end x `days`, `days` defaults to 365, e.g. 0.5 h x 365 = 183 H, 3 h x 365
= 1,095 H). The numbers MUST add up; minoseg checks this. Models: `forgatokonyvek/*-two-evenings.json`,
`*-two-weekends.json`, `*-two-sundays.json`. Never copy them; vary the moment (mornings, holidays, school run, bedtime,
visits to Grandma, friends). The look (paper-diorama sets, captions, colours) is automatic; you only write the JSON.
**METAPHOR videos (owner 2026-11-29 21:56: "not only ladders, many metaphors you invent, spectacular, the numbers
and the difference clearly visible"): about 1 new item in 4.** 20-40 s, NO narrator. Top-level `"format": "metaphor"`
(also in `script`), `end_card` false, a `metaphor` block (see engine/metaphor.py docstring): `kind` one of jars,
snowball, towers, buckets, calendar, lanterns, marbles; 1-3 `items` with label (max 16), `to`, `curve`
(linear / compound / zero / drain), exactly one `hero`; `clock` (AGE 25 -> 55); money: `prefix` "$", `rate`, `months`,
`note` "EXAMPLE: 7% A YEAR, NOT PROMISED. NOT ADVICE." and the investor is always the hero. Scenes: m_world with
`title` -> m_world with 2 `caption`s -> `big` -> m_world -> `m_diff` (a = hero index, b = runner-up, `diff_label`) ->
`m_end` (`punch`, slogan). CHECK THE MATH (compound: pm*((1+r/12)^n-1)/(r/12)). Vary the kind; models
`forgatokonyvek/20261129-2200-7*.json`. Invent new pairings (the same kinds work for time: hours, Saturdays, years).

**TYPE:** story and AGES videos get their own typeface automatically (engine/typo.py, picked from the title); a
script may force one with `"font": "poster" | "bold" | "warm" | "elegant" | "retro" | "comic" | "street" | "marker" |
"slab" | "friendly" | "tall" | "brush"`. **Owner 2026-11-30 20:13: COMPARISON-type videos (compare, summary, metaphor,
allegory, mono) ALWAYS use the SAME type and colours** (theme "mono", the Studio look since 2026-12-14: Inter, white + the Studio orange #ff9f0a, dark #1c1c1e cards). This is
automatic; never set "font" on them.

**MONO comparison videos (owner 2026-11-30 20:13, from 6 reference shorts: "this look can go in the new videos").**
Owner 2026-11-30 21:27: "more of these, fewer stories" -> about HALF of all new items are MONO videos (stories ~3 in 10, summaries ~2 in 10). People are BLACK silhouettes with a white rim light (automatic). GRANDPA IS THE WISE GUIDE: he stands bottom-left in every scene automatically; give EVERY scene a short `say` line (max 60 chars, his own warm, wise words, never the same as the caption), and keep other figures at x >= 330. The look: black stage with a faint dot grid, white glowing
line-art, faceless pawn figures under spotlights, a dashed floor line, small wide-spaced labels, big bold numbers.
Our own drawings: never copy a reference video's scenes, objects or lines. 20-32 s, NO narrator. Top level
`"format": "mono"` (also in `script`), `slogan_fixed` true, 5-7 scenes, all `{"type": "mono"}` (fields in the
engine/mono.py docstring: `title`, `figures` [who pawn/child/grandpa, act idle/cheer/slump/walk/phone, label, hero,
dim, spot], `cards` [icon + badge x/check], `counters`, `grid` (a week, fill 1 = icon, 2 = icon2 in gold), `chart`
(money: compound vs late vs flat lines), `caption`, `note`, `slogan`). Shape: hook (two figures + 2-line title, on
frame 0) -> the bad choice (icons + a counter) -> the good choice (check icons + the same counter in gold) -> the PLAN
that makes the difference (week grid or calendar) -> the result in big numbers -> LAST scene: Grandpa (`who`
grandpa, label GRANDPA, hero) with his line as `title` and the `slogan`. Numbers MUST add up. Money: `note`
"EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE."; the investor/planner is always the hero. MONO STORIES (owner 2026-11-30 21:41: "show story videos in this style too"): the same look with Grandpa narrating: 8-14 mono scenes with `narration` (same story rules as long stories: hook, Grandpa tells it, What if, then/today, a calendar turn, the grandchild understood, one calculation as a gold counter in the last scene with Grandpa + slogan); put Grandpa in `figures` of scene 2 and the last scene. Model: `forgatokonyvek/minta/mono-story-kite.json`. Model:

**MONO = A RICH EXPERIENCE (owner 2026-11-30 22:22: "many locations, many animated pictures, sound effects like a money sound, every sentence animated so you can SEE what happens, lots of action").**
- Every scene gets a `"place"` (kitchen, office, park, living, street, bedroom, cafe, bank, playground, beach) that fits the sentence; use at least 3 different places per video (money: bank/street; work: office; family: living/kitchen/park; bedtime: bedroom). A chart scene may stay empty.
- Every sentence is ACTED OUT, never just stated: people walk or run in (`"from": 1000, "to": 760, "move_at": 0, "move_dur": 1.3`, act "run" to run), wave, type at a laptop (act "work"), jump, cheer, check the phone; and things happen with `"fx"`: coins `rain` down or `fly` from a person to a shop/bank, a coin `stack` grows (investing) or `drain`s away (spending), hearts `float` up (love, family), a `burst` sparkles on the good choice, a `clock` spins (time passing), a `kite` flies. At most ONE scene in a video where nothing moves.
- Sound effects are automatic from what is on screen (money counters ring the till, coins clink, cards pop, check = ding, x = buzz, chart rises, phone buzzes, birds in the park, the hook hits with a boom, the slogan chimes). Extra ones: `"sfx": [["cash", 1.2]]` (names in engine/sfx.py). Story videos get their sounds automatically too.
- Keep figures and fx at x >= 330 (Grandpa the guide stands bottom-left).

`forgatokonyvek/minta/mono-same-2-hours.json` (a model only: never copy it, invent new pairings).

**LEGEND videos = TRUE STORIES OF REMARKABLE PEOPLE (owner 2026-12-01: "Grandpa tells real, very interesting stories of successful people, animated as punchy as the example, in our style").** About 1 new item in 7 (`napi.TARGET` legend 0.12 since 2026-12-11, was 0.35; owner 2026-12-02: "lots of these, every one about a VERY well-known person and VERY exciting"). Only FAMOUS people everyone recognises by name, and a story with a real twist (fired, rejected, bankrupt, burned down, laughed at -> then the comeback). The idea list is ordered: take the first unused one. Pick from `tortenetek/legend-otletek.md` first (researched ideas with sources), then find new ones the same way.
- TRUE ONLY. Before writing, open at least 2 reliable sources (encyclopedia, major newspaper, the institution's own page, the person's own book/interview) and use ONLY facts they agree on. Put the URLs in `"sources"`, the facts you used in `"facts"` (short list), and `"person": "Full Name (1921-2014)"` in the item. Round numbers the way the sources do ("almost $8 million"). If a famous detail is disputed or a known myth (e.g. "1,009 rejections"), leave it out. Never invent dialogue for a real person; Grandpa and the grandchild may talk.
- Respect: no mockery, nothing that could hurt a reputation, no private details beyond what the sources print. Prefer people who have died or stories they tell about themselves. No logos, no brand marks, no product names in pictures (a company may be named in the narration as plain fact); the person is ALWAYS the faceless ember-coloured `{"who": "hero"}`, never a likeness.
- Fit the brand: the lesson is about TIME (starting early, patience, discipline, small daily hours, family vs work, using the time you have). About 1 in 3 may be about money (compounding, saving); then the last scene may show ONE example calculation with the note "EXAMPLE: 7% A YEAR. NOT PROMISED. NOT ADVICE.".
- Shape (12-20 scenes, 30-60 s, every scene `{"type": "legend"}`, `"format": "legend"` in the item and the script, `"slogan_fixed": true`): 1 hook = the most surprising true fact (number counter or `stamp`, `"shake": true`) -> 2 Grandpa in his rocking chair (`grandpa_chair` + `child` with act "phone") starts telling -> `name` plate -> fast beats, ONE short sentence each (max 22 words, 2-4 s), each with its own picture: `year` card, `route` pins, `things` (line-art props: see legend.PROPS), hero walking (`from`/`to`), `counters`, `stack`, `fx` -> the twist/result -> Grandpa + child put the phone down and say the lesson -> last scene: Grandpa, (optional calculation) and `slogan` YOU ONLY HAVE ONE LIFE. / *DON'T MISS IT.* (or another closer from ismetles.SLOGANS).
- Every scene: `narration` (spoken, also shown as big kinetic words on top) and `hl` (1-3 key words in the accent colour). Every sentence gets its own picture; never two scenes in a row with only text.
- Model: `forgatokonyvek/minta/legend-ronald-read.json` (never copy it; a new person, new beats each time).

**DRAMA videos = SILENT MINI-DRAMA IN SPEECH BUBBLES, GRANDPA'S OWN MEMORY (owner 2026-12-01: sent a reference short "Can I buy one hour of your time?" and said "this kind of meaningful video is perfect for time management").** About 1 item in 8 (`napi.TARGET` drama 0.13). Ideas: `tortenetek/drama-otletek.md` (use them first, then invent new ones). We copy the FORMAT, never the reference's story, lines or look: no "how much do you make an hour" story, no "The Ending Will Break You" title formula.
- Shape (9-15 scenes, 30-55 s, every scene `{"type": "drama"}`, `"format": "drama"` in the item and the script, `"slogan_fixed": true`, NO narration): 1 hook = Grandpa in his rocking chair + grandchild on the floor with a phone, a short mystery `title` from frame 0 and the child's question in a bubble -> 2 Grandpa's answer bubble (gold), the child puts the phone down -> FLASHBACK with `time` chips (day + year + clock) and young Grandpa `{"who": "young", "tag": "GRANDPA, 34"}` making the everyday mistake (work, phone, "later") while a child / partner / parent asks for a little time -> the price (a quiet `dark` beat, the empty seat, the "it's okay" line) -> the TURN: he chooses them (`warm`: true, golden light; happy and grateful) -> back to TODAY: the grandchild asks something, Grandpa says yes -> ONE `calc` (the one felt sum: 18 YEARS = 936 WEEKENDS, 1 HOUR A DAY = 15 DAYS A YEAR...) -> last scene: Grandpa + child, 2-line lesson `title` (second line *gold*), `slogan`.
- Dialogue: 6+ bubbles, everyday spoken English, max 48 chars, each with time to read (`at` + chars/26 + 1.2 s <= duration). Every scene changes something you can SEE (someone walks in, sits, kneels, a prop appears, the time jumps).
- WELL-KNOWN AND EXCITING (owner 2026-12-02 after the "later" sample: "these are good, go, MANY of these, each one a very well-known story and person, very exciting"): now about 1 item in 4 (`napi.TARGET` drama 0.25). Every drama is built on something people already know, named in the item's `"famous"` field:
  a) a famous TRUE story of a well-known person about time, family or work (El-Erian's daughter's list, Schireson leaving MongoDB, Randy Pausch's last lecture, Tsongas leaving the Senate, Jobs' biography for his kids, Bronnie Ware's regrets...). Grandpa tells it to the grandchild (rocking chair opens and closes), the person is the faceless ember `{"who": "hero", "tag": "PIMCO CEO"}` (never a likeness, no logos). Same rules as LEGEND: at least 2 reliable `"sources"`, `"facts"`, `"person"`; bubbles of the real person only say what the sources report (short paraphrase is fine, never invent a new line); everyone else (Grandpa, grandchild, unnamed child) may talk freely.
  b) a famous folk parable told in our own words (the fisherman and the banker, the jar with rocks, pebbles and sand, the cracked pot...): never copy a published version's wording; Grandpa lived it as young Grandpa.
  c) Grandpa's own memory on a famous everyday moment everyone has lived (the "later" pattern, the school play, the last time he carried you).
  Pick from `tortenetek/drama-otletek.md` first. The hook still shows the most surprising moment first.
- MUST BE GRIPPING (owner 2026-12-01 on the first sample: "not interesting enough, nobody will watch it"): scene 1 shows the strongest moment (the twist told first), a growing repeated pattern with a `tally` counter, a role reversal, 2.8-3.4 s scenes, no `dark` beats.
- Rotate who asks (son, daughter, wife, his mother, his friend), places (office, kitchen, bedroom, park, school hall, playground) and the object Grandpa kept (ticket, drawing, jar, kite...). Model: `forgatokonyvek/minta/drama-later.json` (never copy it).

**SUMMARY videos (owner 2026-11-29 20:30): about 1 new item in 5.** 10-16 s, NO narrator, music only: ONE simple
fact the viewer feels at once ("1 hour a day = 15 days a year", "you get 18 summers with them", "$5 a day = $1,825 a
year"). Top-level `"format": "summary"` (also inside `script`), `end_card` false. Scenes: cine hook (`"hook": true`,
2 big lines at 0.0, red hourglass) -> 1-2 cine beats (duration 3, 1-2 big lines each, at least one bright moving
`"era": "then"` picture of the good choice) -> `result` (1-2 rows, title, `note` with the simple math, and a living scene behind it: `bg_set`, `bg_era` "then", `bg_actors`, optional `bg_toss`). Check the
math. Models: `forgatokonyvek/*-one-hour-a-day.json`, `*-eighteen-summers.json`, `*-five-dollars-a-day.json`.

**EMOTION (owner 2026-11-29 20:30):** time stories are very touching but end HAPPY and GRATEFUL (a "THANK YOU" or
"DID YOU SEE?!" bubble in the happy scene, someone grateful for the time they planned). Money stories are exemplary:
the hero shows the good habit (home coffee, pay yourself first, wait 24 hours), example rate in the note.
Models: `*-did-you-see.json`, `*-grandmas-soup.json`, `*-the-empty-chair.json`, `*-the-home-coffee.json`,
`*-pay-yourself-first.json`.

**ALLEGORY videos (owner 2026-11-29 17:48, sent reference TikToks): about 1 new item in 5.** ~30 s, NO narrator,
music only. The characters are labelled TRAITS or CHOICES (PHONE, BUSY, SOMEDAY, PLAN; or STARTED AT 25, STARTED AT
45, SPENT IT ALL) racing on ladders towards what matters (`"dir": "down"`: a family dinner under a giant hourglass;
`"dir": "up"`: a sunrise summit). One by one they stop for a distraction (`phone`, `desk`, `sleep`, `tired`, `bags`);
only the glowing hero keeps going. Top-level `"format": "allegory"` (also inside `script`), `end_card` false, a
`race` block (3-4 runners, labels max 16 characters, exactly one `"hero": true`, every other runner has a `stop` < 1,
optional `lag` for a late starter, `family` = 3 short labels at the goal). Scenes: race with `title` hook -> races
(`p` progress only goes forward) with typewriter `caption`s and one race with 2-3 doubt `tapes` ("I'M TOO TIRED")
-> `define` (a dictionary word, phonetic, short definition, one accent `line`) -> `big` (2-3 huge words) -> a race
with `"zoom": [1.0, 0.5]` ("THEY ALL STOPPED.") -> `goal` with 2 `punch` lines and the slogan. 24-40 s. Models:
`forgatokonyvek/*-four-ladders.json` and `*-the-early-climb.json`; vary the traits, the goal and the punchline.
Owner 2026-11-29 20:51: allegories are also the COMPARISON videos: time (who uses the same evening/weekend well vs
who doesn't, hero PLANNED IT) and money (SPENT IT / SAVED IT / INVESTED IT, hero is always the investor: we recommend
investing; numbers must be checked, example rate stated, e.g. `*-spend-save-invest.json`).
Money allegories follow the money rules above (no numbers needed, no promises, no products).
The series prepares the audience for a future time-planner and calendar app, so planning must look easy and rewarding,
but NEVER name, show or sell an app. The ending should answer the hook.
Make every story genuinely interesting: a surprising, specific situation (not generic "he worked a lot"), stakes the
viewer feels, and a twist they did not see coming.
LOOK AND PACE (owner 2026-11-29 20:05): every figure is solid black with rim light on a dark stage (automatic).
Make every video fast and varied: at least 6 DIFFERENT sets per story and plenty of different activities. Besides the
classic sets use the new ones: `campfire_night`, `lake_day`, `mountain_day`, `playground_day`, `cafe_evening` (then),
`street_night` (today). Leave `cam` out (auto): the engine then cuts each scene into two camera shots (wide, close-up,
push-in, dutch angle, whip pan, crane, tracking). Set `cam` only to force one shot: `wide`, `close`, `close_low`,
`medium_push`, `dutch`, `whip`, `crane`, `track`.
Light follows emotion: happy moments (together, playing, showing up) in the bright day sets (park_day, beach_day, garden_day, living_day); sad, phone and work beats in the dark/dusk sets.
Themes: back then (quality time with family and friends) vs. today (phones, work, empty time), and how a little planning gives the time back.
Warm, simple so everyone understands, never preachy, never selling.

**HOUSE videos = two houses, the years tick, the difference piles up (owner 2026-12-02, @moneyinmono study).**
`"format": "house"`, every scene `{"type": "house"}` (engine/house.py; fields in engine/SCRIPT_FORMAT.md). Counts as a
comparison (`napi.TARGET` compare). Owner 2026-12-02 22:15 after the 2 samples: "very good, these can go, I really like them" -> make HOUSE about every second comparison item. Why it works (the reference account's 9.2M / 6.3M / 6.2M videos): ONE set the whole
time, nothing explained in the picture, the viewer WATCHES both lives fill up and waits to see who ends up ahead.
- Shape: 8-12 scenes, 35-55 s. Scene 1 = hook: `title` (white line + *gold line*), `labels` (one word each, e.g.
  UPGRADES / KEEPS IT), `year`: 1, a `num` on both houses (shown on frame 0). Then one scene per year or a jump
  (1, 2, 3, 4, 5, 8, 10); the `year` must move. The early leader (`lead`) is the "fun" choice; the lead FLIPS around the
  middle. Something visible changes in every scene (coins in the jar, a new box by the door, the debt balloon grows,
  a photo on the wall, the money tree grows, the kid comes in or stops knocking, a storm = a hard year).
- Grandpa comments in EVERY scene (`say`, max 60 chars, short and warm, never a caption); the grandchild holds the phone
  (`"child": "phone"`) until the lesson lands, then `"child": "down"`.
- Last scene: `punch` = two lines (what one did / *what the other got*), `slogan`, and for money a note
  "EXAMPLE: ... 7% A YEAR. NOT PROMISED. NOT ADVICE." with honest arithmetic (write the calculation in the item `note`).
- Topics: everyday choices with the same pay (phone/car/sofa upgrades vs keeping, eating out vs cooking, renting vs
  owning, scrolling vs showing up for the family, overtime vs evenings home, one hour a night learning a skill).
  Time topics at least half. Never copy the reference account's scripts, captions or scenes; invent our own pairings.
- Caption: one curious line + a question ("Which house would you live in?"). Check: `minoseg.house_problems`.
- Models: `forgatokonyvek/minta/house-ten-phones.json`, `forgatokonyvek/minta/house-three-hours.json`.
**PULSE videos = BEAT-CUT MONTAGE (owner 2026-12-02: "make this kind of video too, with this music, in our graphics", from a black-and-white "money edit" short).** No narrator. Every picture cuts ON THE BEAT of our own `vault` track (dark trap: quiet bell intro, riser, hard 808 drop; composed in engine/music.py, never a real song). About 1 in 8 new items; it counts as "short" in the mix. Rotate topics: half time (phone hours, weekends left, visits left), half money (small daily habit -> invested over decades).
- Shape (11-18 scenes, every scene `{"type": "pulse", "shot": ..., "beats": n}`, script `"format": "pulse", "music": "vault", "bpm": 100-116` (new bpm each time), item `"format": "pulse"`): 1 hook = big number (`counter` with `"instant": true`) + `tag` + short `text` -> 2 `grandpa` (child with phone) says one line -> the sum built step by step (`icon` + `times`) -> `bill` (our banknote of time) with the turn line, 12 or 16 beats in total before the drop -> `"drop": true` on the next scene -> 1-3 beat shots: `machine`, `rain`, `head`, `chart`, `stack`, `number` (gold result) -> `grandpa` with `"down": true` and the lesson in `say` -> last: `grandpa` + `slogan`.
- Text: max 2 short lines per shot, readable in one beat; money examples need the 7% / NOT PROMISED note. Never copy the reference's pictures or its sum; our numbers must be correct (write the calculation in the item "note").
- Models: `forgatokonyvek/minta/pulse-five-dollars.json` (money), `forgatokonyvek/minta/pulse-eight-years.json` (time). Field list: engine/pulse.py docstring.

## 2b. Viewer panel review (before you keep a story)
Imagine a panel of 100 viewers scrolling Shorts/Reels/TikTok: 30 parents aged 25-45, 20 busy office workers,
15 grandparents, 15 teens and students, 10 people who don't speak English well, 10 people who hate preachy videos.
For each new or revised story, score it 1-10 as this panel on: stops the scroll in the first second (hook), wants to
know what happens (curiosity), easy to understand, emotion, satisfying ending that answers the hook, would share or
rewatch. If the average is below 8, rewrite the weakest beat and score again. Never keep a story the panel finds
preachy, confusing or too slow.

## 3. Validate everything you wrote
```bash
pip install -q pycairo numpy 2>/dev/null
python3 -c "
import sys, json, glob; sys.path.insert(0, 'engine'); import grandpa_engine as ge
bad = 0
for p in sorted(glob.glob('forgatokonyvek/*.json')) + sorted(glob.glob('varolista/20*.json')):
    v = json.load(open(p))
    if 'script' not in v: continue
    try: ge.validate(v['script'])
    except ValueError as e: bad += 1; print(p, e)
print('hibás:', bad)"
python3 pipeline/minoseg.py forgatokonyvek/*.json
```
Fix every error and run both again until they print `hibás: 0` and `minőség hibás: 0`.

## 4. Commit
`git add forgatokonyvek varolista && git commit -m "Claude: új történetek / módosítások" && git pull --rebase && git push`.
Do not change any other file. Do not touch secrets or workflows.
