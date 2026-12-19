"""Check records from the frozen inputs independently of model choices."""

import json
import subprocess

import evidence
import story
import studio


def require(ok, issue):
    if not ok:
        raise ValueError(issue)


def check(read):
    data = read("snapshot")
    l = data["line"]
    prior = data["prior"]
    s = read("source")
    evidence.verify(l, s)
    require(
        len(set(g["game_id"] for g in prior)) == len(prior)
        and all(g["day"] < l["day"] for g in prior),
        "Baseline",
    )
    claims = read("claims")
    require(
        sorted(claims, key=lambda c: c["id"])
        == sorted(evidence.rank(data), key=lambda c: c["id"]),
        "Ranking",
    )
    for c in claims:
        k = c["id"]
        v = [r[k] for r in prior]
        x = l[k]
        n = (
            sum(t >= x for t in v)
            if c["direction"] == "at least"
            else sum(t <= x for t in v)
        )
        require(
            c["games"] == len(v)
            and c["value"] == x
            and c["tail"] == n
            and abs(c["mean"] - sum(v) / len(v)) <= 0.050001,
            "Claim",
        )
    moments = read("moments")
    short = read("shortlist")
    require(
        evidence.moments(l, s) == moments and all(x in moments for x in short),
        "Play provenance",
    )
    scenes = read("story")
    rows = scenes[1]["rows"]
    totals = [0] * len(rows)
    for p in s["plays"]:
        if p["scoringPlay"] and evidence.norm(p["text"]).startswith(
            evidence.norm(l["player"]) + "makes"
        ):
            totals[min(5, p["period"]["number"]) - 1] += p["scoreValue"]
    require(
        totals == [r[1] for r in rows] and sum(totals) == l["pts"], "Quarter mismatch"
    )
    require(
        scenes in json.loads(json.dumps(story.options(l, claims, short, moments))),
        "Script or figure drift",
    )
    for clip in read("catalog").get("clips", []):
        require(
            clip["in_cut"] is False
            and clip["play_offsets"] is None
            and any(p["id"] == clip["play"] for p in moments),
            "Invalid clip",
        )
    reel = read("catalog")["reel"]
    require(
        not reel or (reel["in_cut"] is False and reel["play_offsets"] is None),
        "Footage not cleared",
    )
    return dict(
        box="matched",
        prior_games=len(prior),
        points_by_period=totals,
        points=sum(totals),
        clips_used=0,
    )


def inspect(folder, read):
    check(read)
    file = folder / "review.mp4"
    studio.inspect(file)
    meta = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-show_chapters",
                "-of",
                "json",
                file,
            ]
        )
    )
    streams = {s["codec_type"]: s for s in meta["streams"]}
    v = streams["video"]
    require(
        (v["width"], v["height"], v["pix_fmt"], v["codec_name"])
        == (1080, 1920, "yuv420p", "h264"),
        "Video format",
    )
    require(
        streams["audio"]["codec_name"] == "aac" and "subtitle" in streams,
        "Audio or captions",
    )
    timeline = read("timeline")
    require(
        len(meta["chapters"]) == len(timeline) == len(read("story")), "Chapter count"
    )
    for ch, cue in zip(meta["chapters"], timeline):
        require(
            abs(float(ch["start_time"]) - cue["start"]) < 0.05
            and ch["tags"]["title"] == cue["title"],
            "Chapter drift",
        )
    require(abs(float(v["duration"]) - timeline[-1]["end"]) < 0.05, "Length")
    subs = subprocess.check_output(
        ["ffmpeg", "-v", "error", "-i", file, "-map", "0:s:0", "-f", "srt", "-"],
        text=True,
    )
    require(
        subs.strip() == (folder / "captions.srt").read_text().strip(),
        "Caption mismatch",
    )
    return dict(
        status="automated checks passed",
        human_review=[
            "Listen to delivery",
            "Check framing on phone",
            "Review clip rights before any reuse",
        ],
        transfers=[],
    )
