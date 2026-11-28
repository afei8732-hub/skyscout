# SkyScout — demo video script (2:45)

Target: **2:30–2:50**, 1920×1080, 30 fps, H.264 MP4, public on YouTube.
Tone: calm, precise, coach-to-coach. No hype voice.

## Before recording
- Build the index (`python -m skyscout.ingest`) and start the app.
- Open one browser tab at `http://127.0.0.1:8760`, zoom 100%, full screen (F11).
- Pre-click every tab once so caches are warm, then return to **Dossier**.
- Set the rail to **Sentinels · Lotus · Defence · All events · All patches**.
- Hide bookmarks/extensions; no notifications.
- Do **not** show Riot or Cloud9 logos, gameplay footage, or copyrighted music. The SkyScout UI is fine to record.
- Optional: use the Gemini-generated intro/outro card and music (see `MEDIA.md`).

## Shot list

| Time | On screen | Narration |
|---|---|---|
| 0:00–0:10 | Dossier loaded, cursor still. Slow 3% zoom-in. Lower-third: **SkyScout**. | "It's nine p.m. The match is tomorrow. You've never played this team." |
| 0:10–0:26 | Cut to the left rail: select **Sentinels**, **Lotus**, **Defence**. Sample numbers tick up. | "Coaches learn an opponent by scrubbing VOD: where the trapwire goes, who holds the Operator, whether they actually stack B." |
| 0:26–0:40 | Back to Dossier. Highlight the headline, then the sample line. | "SkyScout answers those questions from the official GRID event feed — every ability cast, with its exact position and aim." |
| 0:40–1:02 | Scroll slowly through the finding cards. Pause on the counter call sheet; hover counter 01. | "Pick the opponent, map and side. Sentinels on Lotus defence: one hundred and fifty-seven rounds, nearly three thousand positioned casts. The dossier leads with a call, not a chart — C Site is the anchor. Every sentence carries its sample size, so you know what to trust." |
| 1:02–1:20 | Scroll to **Counter call sheet**. Hover each of the three cards. | "Then the part coaches actually use: what we do about it. If they overload C, force A early. If the Operator is up, smoke the hold. Every line is generated from the same counts you can audit." |
| 1:20–1:46 | Open **Utility map**. Heatmap appears. Set Agent = **cypher**, Phase = **Early 0–30s**. Hover two hot cells. | "The utility map is literal. Every cell is real casts. Filter to their Cypher, early in the round, and the setup concentrates at C Link. The zone bars show the share each site takes; the timeline shows when utility goes down." |
| 1:46–2:04 | Open **Setups**. Toggle **Heat** off, **Players** on. Hover three dots. | "Setups show all five players at the end of buy time, with their loadout. You can see the stack forming — and who is holding the Operator." |
| 2:04–2:28 | Open **Operator**. Hover two red sightlines; then the stat tiles. | "The Operator profiler is the view coaches ask for. Red lines are real sightlines, shooter to victim. Where they hold, where they kill from, how often they convert those rounds." |
| 2:28–2:42 | Open **Compare C9**; then click **Export .md**; the Markdown opens; cut back to Dossier. | "Compare Cloud9 on the same map and side. Then export the whole brief as Markdown for the team folder." |
| 2:42–2:52 | End card: SkyScout mark, "One page. Every tendency." Small line: "Official esports data from GRID." | "SkyScout. Built with PyCharm and the official GRID data. One page. Every tendency." |

## Full narration (read-through, ~330 words)

> It's nine p.m. The match is tomorrow. You've never played this team.
>
> Coaches learn an opponent by scrubbing VOD: where the trapwire goes, who holds the Operator, whether they actually stack B.
>
> SkyScout answers those questions from the official GRID event feed — every ability cast, with its exact position and aim.
>
> Pick the opponent, map and side. Sentinels on Lotus defence: one hundred and fifty-seven rounds, nearly three thousand positioned casts. The dossier leads with a call, not a chart — C Site is the anchor. Every sentence carries its sample size, so you know what to trust.
>
> Then the part coaches actually use: what we do about it. If they overload C, force A early. If the Operator is up, smoke the hold. Every line is generated from the same counts you can audit.
>
> The utility map is literal. Every cell is real casts. Filter to their Cypher, early in the round, and the setup concentrates at C Link. The zone bars show the share each site takes; the timeline shows when utility goes down.
>
> Setups show all five players at the end of buy time, with their loadout. You can see the stack forming — and who is holding the Operator.
>
> The Operator profiler is the view coaches ask for. Red lines are real sightlines, shooter to victim. Where they hold, where they kill from, how often they convert those rounds.
>
> Compare Cloud9 on the same map and side. Then export the whole brief as Markdown for the team folder.
>
> SkyScout. Built with PyCharm and the official GRID data. One page. Every tendency.

## Captions / overlay text
- 0:02 — `SkyScout`
- 0:32 — `Official GRID event data · 857 series · 1.5M positioned casts`
- 0:44 — `Sentinels · Lotus · Defence · 157 rounds`
- 1:24 — `Every cell = real ability casts`
- 2:06 — `Operator sightlines: shooter → victim`
- 2:44 — `One page. Every tendency.`

## Edit notes
- Speed up only dead time (tab loads). Never speed up the heatmap or cursor.
- Keep the sample-size chips legible; they are the trust argument.
- Add a subtle keyboard-click sound? No — keep it clean, music only.
- Export 1080p, ~8–12 Mbps. Check the final runtime is under 3:00.

## If you record without voice
Use the same timings with the overlay text as burned-in captions and the Gemini-generated music bed at −22 LUFS. The script still works silently.
