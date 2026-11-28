"""Rule-based scouting brief.

Every sentence is generated from a computed number and carries its sample size,
so a coach can see how much to trust it. No language model is involved.
"""
from __future__ import annotations

from . import analytics
from .analytics import Filters, attack_sites, heatmap, operator_profile, pace, setups
from .config import map_label


def _confidence(n: int) -> str:
    return "high" if n >= 100 else "medium" if n >= 30 else "low"


def _finding(text: str, n: int, stat: str | None = None) -> dict:
    return {"text": text, "n": n, "confidence": _confidence(n), "stat": stat}


def _team_name(conn, team_id: str) -> str:
    row = conn.execute("SELECT name FROM teams WHERE team_id = ?", (team_id,)).fetchone()
    return row["name"] if row else team_id


def _player_names(conn, ids: list[str]) -> dict[str, str]:
    if not ids:
        return {}
    marks = ",".join("?" * len(ids))
    rows = conn.execute(
        f"SELECT player_id, MAX(player_name) name FROM game_players WHERE player_id IN ({marks}) GROUP BY player_id",
        ids,
    ).fetchall()
    return {r["player_id"]: r["name"] for r in rows}


def build(team_id: str, map_name: str, side: str = "defender",
          event: str | None = None, patch: str | None = None) -> dict:
    conn = analytics.open_db()
    team = _team_name(conn, team_id)
    f = Filters(map=map_name, team_id=team_id, side=side, event=event, patch=patch)
    heat = heatmap(f)
    setup = setups(f, limit=1)
    op = operator_profile(f)
    tempo = pace(f)
    attack = attack_sites(Filters(map=map_name, team_id=team_id, event=event, patch=patch))
    names = _player_names(conn, [p["key"] for p in heat["players"]])
    conn.close()

    label = map_label(map_name)
    side_word = "defence" if side == "defender" else "attack"
    zones = heat["zones"]
    site_totals = heat.get("site_totals", [])
    top_zone = zones[0] if zones else None
    top_site = site_totals[0] if site_totals else None
    zone_ability = (heat.get("zone_abilities", {}).get(top_zone["zone"], [{}])[0]
                    if top_zone else {})
    rounds = heat["rounds"]
    setup_rounds = setup.get("rounds", 0)

    utility: list[dict] = []
    shape: list[dict] = []
    operator: list[dict] = []
    attack_findings: list[dict] = []
    tempo_findings: list[dict] = []

    if top_zone and rounds:
        ability_txt = ""
        if zone_ability.get("ability"):
            ability_txt = (f" The hottest zone is {top_zone['zone']} ({top_zone['pct']}%), where "
                           f"{zone_ability['ability'].replace('-', ' ')} is the most frequent piece "
                           f"({zone_ability['n']}).")
        if top_site:
            per_site = " / ".join(f"{z['site']} {z['pct']}%" for z in site_totals)
            utility.append(_finding(
                f"Across {heat['n']} {side_word} casts on {label}, their utility splits {per_site}. "
                f"The {top_site['site']} side is the anchor.{ability_txt}",
                top_site["n"], f"{top_site['pct']}%",
            ))
        else:
            utility.append(_finding(
                f"{top_zone['pct']}% of their {side_word} utility on {label} lands in {top_zone['zone']} "
                f"({top_zone['n']} casts over {rounds} rounds).{ability_txt}",
                top_zone["n"], f"{top_zone['pct']}%",
            ))

    if setup.get("stacks"):
        stack = setup["stacks"][0]
        shape.append(_finding(
            f"At the end of buy time they put 3+ players in {stack['zone']} in {stack['pct']}% of "
            f"{side_word} rounds ({stack['n']} of {setup_rounds}). That is a repeatable tell.",
            stack["n"], f"{stack['pct']}%",
        ))
        average = next((z for z in setup["zones"] if z["zone"] == stack["zone"]), None)
        if average and setup_rounds:
            shape.append(_finding(
                f"Average bodies in {stack['zone']} at buy end: {round(average['n'] / setup_rounds, 1)} "
                f"across {setup_rounds} {side_word} rounds.",
                average["n"],
            ))

    op_rounds = op["stats"]["op_rounds"]
    if op_rounds:
        holders = op.get("players") or []
        holder = holders[0]["key"] if holders else "their AWPer"
        hold_zone = op.get("hold_zones") or []
        zone_txt = f", most often in {hold_zone[0]['zone']} ({hold_zone[0]['pct']}%)" if hold_zone else ""
        operator.append(_finding(
            f"Operator economy: an Operator is in play on {round(100 * op_rounds / max(setup_rounds, 1))}% "
            f"of their {side_word} rounds ({op_rounds} rounds). {holder} is the main holder{zone_txt}, with "
            f"{op['stats']['op_kills']} OP kills ({op['stats']['kills_per_op_round']} per OP round).",
            op["stats"]["op_kills"], f"{op['stats']['op_kills']} kills",
        ))
        if op["stats"]["win_rate"]:
            wr = op["stats"]["win_rate"]
            if wr["rounds"] < 20:
                verdict = "Small sample — treat the win rate as a hint, not a rule."
            elif wr["pct"] >= 55:
                verdict = "The OP is part of their win condition, not a comfort pick."
            else:
                verdict = "The OP is not automatic for them — denying it hurts."
            operator.append(_finding(
                f"On those Operator rounds they win {wr['pct']}% ({wr['won']}/{wr['rounds']}). {verdict}",
                wr["rounds"],
            ))

    if attack.get("sites"):
        best = attack["sites"][0]
        attack_findings.append(_finding(
            f"On attack they plant {best['site']} in {best['pct']}% of rounds ({best['n']} plants) and "
            f"convert {best['won_pct']}% of those. Full split: "
            + ", ".join(f"{s['site']} {s['pct']}%" for s in attack["sites"]) + ".",
            attack["total"], f"{best['pct']}%",
        ))

    if tempo["first_utility_median_s"] is not None:
        tempo_findings.append(_finding(
            f"Tempo: their median first utility is at {tempo['first_utility_median_s']}s and their first kill at "
            f"{tempo['first_contact_median_s']}s after the buy ends ({tempo['rounds']} rounds).",
            tempo["rounds"],
        ))

    counters: list[dict] = []
    if (top_site and top_site["pct"] >= 45 and len(site_totals) > 1
            and top_site["pct"] - min(z["pct"] for z in site_totals) >= 15):
        weakest = min(site_totals, key=lambda z: z["pct"])
        counters.append({
            "title": f"Make them play {weakest['site']}",
            "text": f"{top_site['pct']}% of their {side_word} utility is invested on the {top_site['site']} side; "
                    f"only {weakest['pct']}% goes to {weakest['site']}. Overload {top_site['site']} early or force "
                    f"{weakest['site']} with a fast hit before the rotate.",
            "n": top_site["n"],
        })
    if setup.get("stacks") and setup["stacks"][0]["pct"] >= 25:
        stack = setup["stacks"][0]
        counters.append({
            "title": "Punish the stack",
            "text": f"They put 3+ players in {stack['zone']} in {stack['pct']}% of rounds. Force the opposite "
                    f"site early and take the 5v4 before the rotate lands.",
            "n": stack["n"],
        })
    if op_rounds and setup_rounds and op_rounds / max(setup_rounds, 1) >= 0.10:
        hold_zone = (op.get("hold_zones") or [{}])[0].get("zone", "their OP angle")
        counters.append({
            "title": "Break the Operator",
            "text": f"Smoke or flash {hold_zone} before crossing; their OP kills come from a median "
                    f"{op['stats']['median_kill_distance_m']} m. Deny the long angle and their eco falls apart.",
            "n": op["stats"]["op_kills"],
        })
    if attack.get("sites"):
        best = attack["sites"][0]
        if best["pct"] >= 50:
            weakest = min(attack["sites"], key=lambda z: z["won_pct"])
            counters.append({
                "title": "Bias the retake",
                "text": f"{best['pct']}% of their plants go {best['site']}. Pre-place the retake and let them "
                        f"have {weakest['site']} ({weakest['won_pct']}% conversion).",
                "n": attack["total"],
            })
    if top_zone and top_zone["pct"] >= 15:
        ability = zone_ability.get("ability", "setup utility").replace("-", " ")
        counters.append({
            "title": f"Bait the {ability}",
            "text": f"{top_zone['pct']}% of their utility funnels into {top_zone['zone']}. Show presence, bait the "
                    f"{ability}, then re-hit the same site once it is spent.",
            "n": top_zone["n"],
        })
    if len(counters) < 3 and heat.get("abilities"):
        ability = heat["abilities"][0]["key"].replace("-", " ")
        counters.append({
            "title": f"Deny {ability}",
            "text": f"{ability} is their most-used piece on this map and side ({heat['abilities'][0]['n']} casts). "
                    f"Break the setup that depends on it and their entries get much slower.",
            "n": heat["abilities"][0]["n"],
        })
    if len(counters) < 3 and top_zone:
        counters.append({
            "title": "Play the data, not the highlight",
            "text": f"The sample on {label} {side_word} is {rounds} rounds. Treat {top_zone['zone']} as a prior, "
                    f"confirm it on film, and keep the first two rounds of the series as a live test.",
            "n": rounds,
        })
    if not counters:
        counters.append({
            "title": "Play the data, not the highlight",
            "text": "Sample is thin on this map and side. Treat the heatmap as a prior and confirm with film.",
            "n": rounds,
        })
    counters = counters[:4]

    if top_site and top_zone:
        headline = (f"{team} on {label} {side_word}: the {top_site['site']} side takes "
                    f"{top_site['pct']}% of their utility.")
    elif top_zone:
        headline = f"{team} on {label} {side_word}: {top_zone['zone']} is the anchor."
    else:
        headline = f"{team} on {label}: not enough {side_word} data yet."
    top_player = heat["players"][0] if heat["players"] else None
    summary = (
        f"{rounds} {side_word} rounds, {heat['n']} ability casts. "
        + (f"Most active: {names.get(top_player['key'], top_player['key'])} ({top_player['n']} casts). "
           if top_player else "")
        + f"Sample confidence: {_confidence(rounds)}."
    )

    sections = [
        {"id": "utility", "title": "Utility signature", "findings": utility},
        {"id": "shape", "title": "Setup shape", "findings": shape},
        {"id": "operator", "title": "Operator economy", "findings": operator},
        {"id": "attack", "title": "Attack plan", "findings": attack_findings},
        {"id": "tempo", "title": "Tempo", "findings": tempo_findings},
    ]
    return {
        "team": {"id": team_id, "name": team},
        "map": map_name, "map_label": label, "side": side,
        "filters": {"event": event, "patch": patch},
        "headline": headline,
        "summary": summary,
        "sample": {"rounds": rounds, "casts": heat["n"], "setup_rounds": setup_rounds,
                   "op_rounds": op_rounds, "op_kills": op["stats"]["op_kills"]},
        "sections": [s for s in sections if s["findings"]],
        "findings": utility + shape + operator + attack_findings + tempo_findings,
        "counters": counters,
        "zones": zones,
        "confidence": _confidence(rounds),
    }
