"""Turn selected evidence into reviewable scene records."""

from evidence import METRICS
from evidence import nickname as team


def options(line, claims, plays, all_plays):
    p = line["player"]
    who = line["team"]
    own = "home" if who == line["home"] else "away"
    opp = "away" if own == "home" else "home"
    a, b = team(line, own), team(line, opp)
    final = line[own + "_score"] - line[opp + "_score"]
    total = line["pts"]
    name = p.split()[-1]
    lead = f"{p} scored {total} points against the {b}."
    variants = []
    if claims:
        c = claims[0]
        value = c["value"]
        label = c["label"]
        fact = f"{c['tail']} of {c['games']} prior games"
        if c["id"] == "pts" and c["direction"] == "at least":
            script = f"{lead} How often had he scored that many this season? In {c['games']} earlier games, just {c['tail']} times."
        else:
            unit = {"ftm": "free throws", "fg3m": "threes"}.get(c["id"], label)
            unit = unit.removesuffix("s") if value == 1 else unit
            prefix = "made" if c["id"] in ("ftm", "fg3m") else "finished with"
            script = f"{lead} Look closer. He {prefix} {value} {unit}. In {c['tail']} of his {c['games']} earlier games this season, he had {c['direction']} that many."
            if c["id"] == "fg3m" and c["direction"] == "at least":
                script = f"{lead} Take a look at the threes. He hit {value}. In his first {c['games']} games this season, he did that or better just {c['tail']} times."
        intro = dict(
            id=c["id"],
            chart="comparison",
            title=label.capitalize(),
            rows=[("Prior average", c["mean"]), ("This game", value)],
            note=f"{fact} with {c['direction']} {value}.",
            speech=script,
        )
    else:
        intro = dict(
            id="line",
            chart="table",
            title="The stat line",
            rows=[(METRICS[k], line[k]) for k in ["pts", "reb", "ast"]],
            note="Regular season",
            speech=lead,
        )
    qs = [sum(p["points"] for p in all_plays if p["period"] == i) for i in range(1, 5)]
    if any(p["period"] > 4 for p in all_plays):
        qs.append(total - sum(qs))
    period = dict(
        id="period",
        chart="columns",
        title="Points by period",
        rows=list(zip(["Q1", "Q2", "Q3", "Q4", "OT"], qs)),
        note=f"{sum(qs[:3])} through three quarters.",
        speech=f"Through three quarters, {name} had {sum(qs[:3])} points. In the fourth alone, he scored {qs[3]}."
        if qs[3] > sum(qs[:3]) / 3
        else f"Through three quarters, {name} had {sum(qs[:3])} points. He added {qs[3]} more in the fourth."
        if qs[3]
        else f"{name} had {sum(qs[:3])} through three quarters. He went scoreless in the fourth.",
    )
    ending = dict(
        id="final",
        chart="table",
        title="The final score",
        rows=[(a, line[own + "_score"]), (b, line[opp + "_score"])],
        note=f"{a} {'won' if final > 0 else 'lost'} by {abs(final)}.",
        speech=f"The {a} {'won' if final > 0 else 'lost'} by {abs(final)}.",
    )
    for play in plays[:1]:
        q = play["period"]
        if q != 4:
            continue
        margin = play["after"]
        swing = final - margin
        if margin <= 0 or not swing or not play["points"] or abs(swing) < 2:
            continue
        minute, _, sec = play["clock"].rpartition(":")
        time = (
            f"{int(minute)} minutes and {int(float(sec))} seconds"
            if minute and int(minute) > 1
            else f"{int(minute or 0) * 60 + float(sec):g} seconds"
        )
        change = (
            "three"
            if play["points"] == 3
            else "dunk"
            if "dunk" in play["tags"]
            else "basket"
            if play["points"] == 2
            else "free throw"
        )
        ending = dict(
            id=play["id"],
            chart="margin",
            title=f"A {abs(swing)}-point swing",
            rows=[("Q4  ·  " + play["clock"], margin), ("Final", final)],
            note=f"{a} scoring margin",
            speech=f"With {time} left, his {change} put the {a} up {margin}. They {'lost' if final < 0 else 'won'} by {abs(final)}. That's a {abs(swing)} point swing.",
        )
    variants.append([intro, period, ending])
    if (
        len(plays) > 1
        and plays[0]["period"] == 4
        and plays[1]["period"] == 4
        and all(x["points"] >= 2 for x in plays[:2])
    ):
        pair = sorted(
            plays[:2],
            key=lambda x: (
                float(x["clock"].split(":")[0]) * 60 + float(x["clock"].split(":")[1])
                if ":" in x["clock"]
                else float(x["clock"])
            ),
            reverse=True,
        )
        if (
            pair[-1]["after"] > 0
            and final < 0
            and pair[0]["before"] == 0
            and pair[0]["points"] == 3
            and "dunk" in pair[1]["tags"]
        ):
            end = dict(
                id="finish",
                chart="margin",
                title=f"A {pair[1]['after'] - final}-point swing",
                rows=[("Q4  ·  " + x["clock"], x["after"]) for x in pair]
                + [("Final", final)],
                note=f"{a} scoring margin",
                speech=f"His three broke the tie. Then came the dunk. The {a} were up {pair[1]['after']}. And somehow, they lost by {abs(final)}.",
            )
            variants.insert(0, [intro, period, end])
    return variants
