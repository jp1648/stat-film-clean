"""Bounded database and public metadata tools. No model-supplied SQL or URLs."""

import json
import re
import statistics
import unicodedata
from datetime import date

import duckdb
import requests

METRICS = dict(
    pts="points",
    reb="rebounds",
    ast="assists",
    fg3m="threes made",
    stl="steals",
    blk="blocks",
    ftm="free throws made",
)
ALIAS = dict(
    UTAH="UTA", NY="NYK", GS="GSW", NO="NOP", SA="SAS", WSH="WAS", PHO="PHX", BKN="BKN"
)
API = "https://site.api.espn.com/apis/site/v2/sports/basketball/nba/"
NBA_CHANNEL = "UCWJ2lWNubArHWmf3FIHbfcQ"


def snapshot(path, game=None, player=None, seed="film", season="2025-26"):
    with duckdb.connect(
        str(path), read_only=True, config={"enable_external_access": False}
    ) as db:
        if (game is None) != (player is None):
            raise ValueError("Provide both IDs")
        where, args = (
            ("game_id=? and player_id=?", [game, player])
            if game
            else (
                "season=? and pts>=25 and month(game_date) between 1 and 6 order by md5(game_id||player_id||?) limit 1",
                [season, seed],
            )
        )
        db.execute(
            """select game_id,game_date::varchar as day,season,player_id,full_name as player,
          t.abbreviation as team,h.abbreviation as home,a.abbreviation as away,
          h.name as home_name,a.name as away_name,home_score,away_score,pts,reb,ast,fg3m,stl,blk,ftm,fta,fgm,fga,fg3a
          from player_box b join games using(game_id) join players using(player_id)
          join teams t on b.team_id=t.team_id join teams h on home_team_id=h.team_id join teams a on away_team_id=a.team_id
          where status='Final' and season_type='Regular Season' and b.min>0 and """
            + where,
            args,
        )
        rows = db.fetchall()
        if len(rows) != 1:
            raise ValueError("Need one completed regular-season appearance")
        line = dict(zip([c[0] for c in db.description], rows[0]))
        db.execute(
            f"""select game_id,game_date::varchar as day,{",".join(METRICS)}
        from player_box b join games using(game_id) where status='Final' and season_type='Regular Season'
        and season=? and player_id=? and game_date<? and b.min>0 order by game_date,game_id""",
            [line["season"], line["player_id"], line["day"]],
        )
        prior = [
            dict(zip([c[0] for c in db.description], row)) for row in db.fetchall()
        ]
    if len({r["game_id"] for r in prior}) != len(prior) or any(
        r["day"] >= line["day"] for r in prior
    ):
        raise ValueError("Invalid baseline")
    if line["pts"] != 2 * line["fgm"] + line["fg3m"] + line["ftm"]:
        raise ValueError("Scoring mismatch")
    return dict(line=line, prior=prior)


def rank(data):
    out = []
    for k, label in METRICS.items():
        x = data["line"][k]
        h = [g[k] for g in data["prior"]]
        if not h:
            continue
        avg = statistics.mean(h)
        # Smoothed directional tail, with a floor on variance for rare events.
        n = sum(v >= x if x >= avg else v <= x for v in h)
        z = (x - avg) / max(1, statistics.pstdev(h))
        out.append(
            dict(
                id=k,
                label=label,
                value=x,
                mean=round(avg, 1),
                games=len(h),
                tail=n,
                direction="at least" if x >= avg else "at most",
                score=round(abs(z) * (len(h) - n) / (len(h) + 1), 3),
            )
        )
    return sorted(out, key=lambda x: -x["score"])


def get(url, **params):
    with requests.get(url, params=params, timeout=18, allow_redirects=False) as r:
        if r.status_code != 200:
            raise ValueError(f"Source HTTP {r.status_code}")
        return r.text


def norm(s):
    return re.sub("[^a-z0-9]", "", unicodedata.normalize("NFKD", s).lower())


def match(event, l):
    c = event["competitions"][0]
    return (
        c["status"]["type"]["completed"]
        and len(c["competitors"]) == 2
        and all(
            ALIAS.get(t["team"]["abbreviation"], t["team"]["abbreviation"])
            == l[t["homeAway"]]
            and int(t["score"]) == l[t["homeAway"] + "_score"]
            for t in c["competitors"]
        )
    )


def fetch(l):
    board = json.loads(get(API + "scoreboard", dates=l["day"].replace("-", "")))
    (event,) = [e for e in board["events"] if match(e, l)]
    eid = event["id"]
    summary = json.loads(get(API + "summary", event=eid))
    if summary["header"]["id"] != eid or not match(summary["header"], l):
        raise ValueError("Event mismatch")
    entries = []
    for t in summary["boxscore"]["players"]:
        ab = t["team"]["abbreviation"]
        if ALIAS.get(ab, ab) != l["team"]:
            continue
        for g in t["statistics"]:
            for a in g["athletes"]:
                if norm(a["athlete"]["displayName"]) == norm(l["player"]):
                    entries.append(
                        (a["athlete"]["id"], dict(zip(g["labels"], a["stats"])))
                    )
    pid, stats = entries[0] if len(entries) == 1 else (None, {})
    plays = [
        {
            k: p.get(k)
            for k in (
                "id",
                "text",
                "period",
                "clock",
                "awayScore",
                "homeScore",
                "participants",
                "scoreValue",
                "scoringPlay",
            )
        }
        for p in summary["plays"]
    ]
    return dict(
        event=eid,
        athlete=pid,
        stats=stats,
        plays=plays,
        url="https://www.espn.com/nba/playbyplay/_/gameId/" + eid,
    )


def verify(l, s):
    for k, stat in [
        ("pts", "PTS"),
        ("reb", "REB"),
        ("ast", "AST"),
        ("stl", "STL"),
        ("blk", "BLK"),
        ("fg3m", "3PT"),
        ("ftm", "FT"),
        ("fgm", "FG"),
    ]:
        if int(s["stats"][stat].split("-")[0]) != l[k]:
            raise ValueError("Box disagreement " + k)
    if any(s["plays"][-1][k + "Score"] != l[k + "_score"] for k in ("away", "home")):
        raise ValueError("Missing final")
    if len(set(p["id"] for p in s["plays"])) != len(s["plays"]):
        raise ValueError("Duplicate plays")


def moments(l, s):
    verify(l, s)
    home = l["team"] == l["home"]
    prev = 0
    out = []
    last = (0, 0)
    for p in s["plays"]:
        q = p["period"]["number"]
        clock = p["clock"]["displayValue"]
        m, _, sec = clock.rpartition(":")
        left = int(m or 0) * 60 + float(sec)
        if (q, -left) < last:
            raise ValueError("Clock order")
        last = (q, -left)
        margin = (p["homeScore"] - p["awayScore"]) * (1 if home else -1)
        actors = [
            a["athlete"]["id"] for a in p["participants"] or [] if a.get("athlete")
        ]
        if s["athlete"] in actors and p["scoringPlay"] and margin > prev:
            pts = p["scoreValue"] if actors[0] == s["athlete"] else 0
            if margin - prev != p["scoreValue"]:
                raise ValueError("Score correction")
            tags = []
            if prev <= 0 < margin:
                tags.append("go-ahead")
            if margin == 0:
                tags.append("tie")
            if q >= 4 and left <= 300 and abs(prev) <= 5:
                tags.append("late and close")
            if "dunk" in p["text"].lower():
                tags.append("dunk")
            weight = (
                4 * len(tags)
                + pts
                + int(q >= 4)
                - 3 * ("free throw" in p["text"].lower())
            )
            out.append(
                dict(
                    id=p["id"],
                    period=q,
                    clock=clock,
                    text=p["text"],
                    before=prev,
                    after=margin,
                    points=pts,
                    tags=tags,
                    score=weight,
                )
            )
        prev = margin
    if sum(p["points"] for p in out) != l["pts"]:
        raise ValueError("Scoring plays disagree")
    return sorted(out, key=lambda p: -p["score"])


def nickname(l, side):
    name = l[side + "_name"]
    return "Trail Blazers" if name.endswith("Trail Blazers") else name.split()[-1]


def catalog(l):
    day = date.fromisoformat(l["day"]).strftime("%B %-d, %Y")
    title = (
        f"{nickname(l, 'away')} at {nickname(l, 'home')} | FULL GAME HIGHLIGHTS | {day}"
    )
    page = get(
        "https://www.youtube.com/results", search_query=title.replace("| ", "") + " NBA"
    )
    data = json.JSONDecoder().raw_decode(page.split("var ytInitialData = ", 1)[1])[0]
    sections = data["contents"]["twoColumnSearchResultsRenderer"]["primaryContents"][
        "sectionListRenderer"
    ]["contents"]
    for section in sections:
        for row in section.get("itemSectionRenderer", {}).get("contents", []):
            v = row.get("videoRenderer")
            if not v:
                continue
            name = v["title"]["runs"][0]["text"]
            channel = v["ownerText"]["runs"][0]["navigationEndpoint"]["browseEndpoint"][
                "browseId"
            ]
            if (
                channel == NBA_CHANNEL
                and norm(name) == norm(title)
                and re.fullmatch(r"[\w-]{11}", v["videoId"])
            ):
                return dict(
                    title=name,
                    url="https://www.youtube.com/watch?v=" + v["videoId"],
                    duration=v.get("lengthText", {}).get("simpleText"),
                    match="NBA channel, teams and date",
                    rights="unknown",
                    in_cut=False,
                    play_offsets=None,
                )
    return None


def match_clips(entries, line, plays):
    """Resolve curated NBA metadata against unique play IDs. Never open a supplied URL."""
    out = []
    for row in entries:
        if (row.get("game_id"), row.get("player_id"), row.get("date")) != (
            line["game_id"],
            line["player_id"],
            line["day"],
        ):
            continue
        if not re.fullmatch(
            r"https://www\.nba\.com/watch/video/[a-z0-9-]+", row["url"]
        ):
            raise ValueError("Clip host or slug")
        if norm(line["player"]) not in norm(row["title"]):
            raise ValueError("Clip player")
        candidates = [
            p
            for p in plays
            if p["points"]
            and p["period"] == row["quarter"]
            and p["clock"] == row["clock"]
            and row["kind"] in p["tags"]
        ]
        if len(candidates) != 1:
            raise ValueError("Ambiguous clip")
        p = candidates[0]
        out.append(
            dict(
                url=row["url"],
                title=row["title"],
                play=p["id"],
                score=p["score"],
                period=p["period"],
                clock=p["clock"],
                match="curated game, player, clock and play type",
                rights="unknown",
                in_cut=False,
                play_offsets=None,
            )
        )
    return sorted(out, key=lambda c: -c["score"])
