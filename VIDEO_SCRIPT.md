# SkyScout — demo video script

**Final cut:** 2:12 (131.8 s), 1920×1080, 30 fps, H.264 MP4, public on YouTube
(<https://youtu.be/hAomJpkcUsA>). English voice-over (edge-tts `en-US-GuyNeural`)
with burned-in captions. The same cut is `docs/media/skyscout-demo.mp4`.

The original target was 2:15–2:50; the walkthrough below is the shot list the
recorded cut follows.
Demo run: **Sentinels · Pearl · Defence · All events · All patches**.
Tone: calm, precise, coach-to-coach. No hype voice.

## Before recording
- Build the index (`python -m skyscout.ingest`) and start the app.
- Open one browser tab at `http://127.0.0.1:8760`, zoom 100%, full screen (F11).
- Pre-click every tab once so caches are warm, then return to **Dossier**.
- Set the rail to **Sentinels · Pearl · Defence · All events · All patches**.
- Hide bookmarks/extensions; no notifications.
- Do **not** show Riot or Cloud9 logos, gameplay footage, or copyrighted music. The SkyScout UI is fine to record.
- The intro/end card is `docs/media/endcard.png` (background generated with Gemini). `var/media/skyscout-demo-raw.mp4` is a ready silent capture of the walkthrough if you want a timing reference.

## Shot list

| Time      | On screen                                                                                                   | Narration                                                                                                                                                                                                                                                                                                     |
| --------- | ----------------------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| 0:00–0:10 | Dossier loaded, cursor still. Slow 3% zoom-in. Lower-third: **SkyScout**.                                   | "It's nine p.m. The match is tomorrow. You've never played this team."                                                                                                                                                                                                                                        |
| 0:10–0:26 | Left rail: select **Sentinels**, **Pearl**, **Defence**. Sample numbers tick up.                            | "Coaches learn an opponent by scrubbing VOD: where the smoke goes, who holds the Operator, whether they actually stack A."                                                                                                                                                                                    |
| 0:26–0:42 | Dossier headline, then the sample line.                                                                     | "SkyScout answers those questions from the official GRID event feed — every ability cast, with its exact position and aim."                                                                                                                                                                                   |
| 0:42–1:04 | Scroll through the finding cards. Pause on **Setup shape** and **Operator economy**.                        | "Sentinels on Pearl defence: one hundred and eight rounds, seventeen hundred positioned casts. The dossier leads with a call, not a chart — the A side takes fifty-six percent of their utility. In a quarter of rounds they put three players on A at buy end, and zekken holds the Operator on B Approach." |
| 1:04–1:22 | Scroll to **Counter call sheet**. Hover each of the four cards.                                             | "Then the part coaches actually use: what we do about it. Punish the A stack, smoke the Operator angle, pre-place the retake, bait the haunt. Every line is generated from the same counts you can audit."                                                                                                    |
| 1:22–1:48 | Open **Utility map**. Heatmap appears. Set Agent = **astra**, Phase = **Early 0–30s**. Hover two hot cells. | "The utility map is literal. Every cell is real casts. Filter to their Astra, early in the round, and the setup concentrates on A Site. The zone bars show the site split; the timeline shows when utility goes down."                                                                                    |
| 1:48–2:06 | Open **Setups**. Toggle Heat off, Players on. Hover three dots.                                             | "Setups show all five players at the end of buy time, with their loadout. You can see the A stack forming — and who is holding the Operator."                                                                                                                                                                 |
| 2:06–2:30 | Open **Operator**. Hover two red sightlines; then the stat tiles.                                           | "The Operator profiler is the view coaches ask for. Eighteen OP rounds, thirteen kills, real shooter-to-victim sightlines. Zekken holds B Approach; the median OP kill is twenty metres."                                                                                                                     |
| 2:30–2:42 | Open **Compare C9**; then click **Export .md**; the Markdown opens; cut back to Dossier.                    | "Compare Cloud9 on the same map and side — Cloud9 buys the Operator on thirty-eight percent of defensive rounds, twice their rate. Then export the brief as Markdown for the team folder."                                                                                                                    |
| 2:42–2:52 | End card: `docs/media/endcard.png`.                                                                         | "SkyScout. Built with PyCharm and the official GRID data. One page. Every tendency."                                                                                                                                                                                                                          |

## Full narration (read-through, ~330 words)

> It's nine p.m. The match is tomorrow. You've never played this team.
>
> Coaches learn an opponent by scrubbing VOD: where the smoke goes, who holds the Operator, whether they actually stack A.
>
> SkyScout answers those questions from the official GRID event feed — every ability cast, with its exact position and aim.
>
> Sentinels on Pearl defence: one hundred and eight rounds, seventeen hundred positioned casts. The dossier leads with a call, not a chart — the A side takes fifty-six percent of their utility. In a quarter of rounds they put three players on A at buy end, and zekken holds the Operator on B Approach.
>
> Then the part coaches actually use: what we do about it. Punish the A stack, smoke the Operator angle, pre-place the retake, bait the haunt. Every line is generated from the same counts you can audit.
>
> The utility map is literal. Every cell is real casts. Filter to their Astra, early in the round, and the setup concentrates on A Site. The zone bars show the site split; the timeline shows when utility goes down.
>
> Setups show all five players at the end of buy time, with their loadout. You can see the A stack forming — and who is holding the Operator.
>
> The Operator profiler is the view coaches ask for. Eighteen OP rounds, thirteen kills, real shooter-to-victim sightlines. Zekken holds B Approach; the median OP kill is twenty metres.
>
> Compare Cloud9 on the same map and side — Cloud9 buys the Operator on thirty-eight percent of defensive rounds, twice their rate. Then export the brief as Markdown for the team folder.
>
> SkyScout. Built with PyCharm and the official GRID data. One page. Every tendency.

## Captions / overlay text
- 0:02 — `SkyScout`
- 0:30 — `Official GRID event data · 817 series · 1.34M positioned casts`
- 0:44 — `Sentinels · Pearl · Defence · 108 rounds`
- 1:24 — `Every cell = real ability casts`
- 2:08 — `Operator sightlines: shooter → victim`
- 2:44 — `One page. Every tendency.`

## Edit notes
- Speed up only dead time (tab loads). Never speed up the heatmap or cursor.
- Keep the sample-size chips legible; they are the trust argument.
- Music: the Gemini `generate_music` call failed twice (artifact retrieval); use a licensed-free bed at −22 LUFS or leave the voiceover dry. Do **not** use copyrighted music.
- Export 1080p, ~8–12 Mbps. Check the final runtime is under 3:00.

## If you record without voice
Use the same timings with the overlay text burned in and no music. The script still works silently.
