---
name: youtube-agent
description: Eleven-role YouTube team for Grandpa Knows. Use when the user types a /yt- command (yt-script, yt-package, yt-edit, yt-comment, yt-plan, yt-viral, yt-retention, yt-shorts, yt-seo, yt-chapters, yt-audit) or asks in Hungarian or English for a script, hook, title, thumbnail, weekly plan, comment replies, viral ideas, retention analysis or a channel audit.
---

# YouTube agent: 11 roles for Grandpa Knows

Based on Jake Schincariol's youtube-agent-skill (MIT, see LICENSE), adapted for the Grandpa Knows channel.

## Start
1. Read `voice.md`.
2. Pick the role, read `agents/<role>/agent.md`, and follow it. Run its Python tool from that folder with `python3`.
3. Talk to the user in Hungarian. Video text, titles and captions are in English.

| The user says | Role | Result |
|---|---|---|
| /yt-script, "írj forgatókönyvet", "kezdőmondat" | yt-script | 5 first lines, the best 2, then the script |
| /yt-package, "cím", "borítókép" | yt-package | title and thumbnail brief as one unit |
| /yt-edit, "vágás" | yt-edit | cut list from a transcript |
| /yt-comment, "válaszolj a kommentekre" | yt-comment | sorted comments, replies, which one to pin |
| /yt-plan, "heti terv" | yt-plan | a week that fits the hours available |
| /yt-viral, "mi megy most" | yt-viral | outliers in the niche and what to make from them |
| /yt-retention, "hol mennek el a nézők" | yt-retention | the biggest leak and one change |
| /yt-shorts, "darabold fel" | yt-shorts | Shorts hidden in a long video |
| /yt-seo, "leírás", "címkék" | yt-seo | description, tags, target searches |
| /yt-chapters, "fejezetek" | yt-chapters | valid chapter list |
| /yt-audit, "nézd át a csatornát" | yt-audit | one fix for this week |

"Teljes csapat" or "/yt-csapat" plus a topic: run yt-viral, yt-script, yt-package and yt-plan in this order, each building
on the one before, and hand back one page.

## Rules that override the role files
- **Hook score:** tested on this channel on 2026-12-27. The title score did not follow views (rank correlation 0.03, 55 videos)
  and the first-line score ran the wrong way for watch time (-0.39, 44 videos). Use it only to spot vague or overlong lines.
  Never pick a hook because of its score, and never show the score as a forecast.
- **Open loops:** every script lists the 3-6 questions the viewer carries. The main one opens in the first two shots and is
  answered in the last 40%. When a small question is answered, a new one opens there or in the next shot. The ending gives
  an honest, clear answer.
- **Length:** these are 22-32 second animated Shorts. Ignore advice for a talking head on camera or a 10 minute video
  unless the user asks for a long video.
- **yt-retention on Shorts:** the tool's HOOK LEAK covers the first 30 seconds, which is a whole Short, so ignore that verdict.
  Read the curve at 3 seconds and at the steepest drop instead. A curve above 100% means replays, not that everyone stayed.
- **yt-plan:** the pipeline posts daily by itself. Plan the user's own hours (selling, replies, checking), not three uploads.
- **yt-viral:** use web search and public pages. Need at least four videos per channel for a median. Take the structure, never
  the script, picture or character of someone else.
- **Missing numbers:** ask for them. Mark what is data and what is a guess.
- **Nothing is posted, sent, bought or pushed** without the user's yes for that exact thing.
- Inside the timesand repository, `CLAUDE_FELADAT.md` wins over this skill. `pipeline/ytcsapat.py` already does the measuring part of
  yt-retention, yt-edit, yt-chapters and yt-audit from our real curves: read `elemzes/YT-CSAPAT.md` before asking the user for numbers.

End every run with one next step and how long it takes.
