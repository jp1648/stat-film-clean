"""Local player film producer. All tool inputs are bound by the host."""

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

import crew
import evidence
import story
from paths import ROOT, local_file


def save(folder, key, obj):
    target = folder / (key + ".json")
    tmp = target.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(target)


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def run(args):
    if not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", args.slug):
        raise ValueError("Use a new lowercase slug")
    folder = ROOT / "media" / args.slug
    folder.mkdir(parents=True)
    state = {"completed": [], "tools": {}, "transfers": []}

    def write(k, v):
        save(folder, k, v)
        state["completed"].append(k)
        save(folder, "state", state)
        print(k, flush=True)

    def read(k):
        return json.loads((folder / (k + ".json")).read_text())

    def line():
        return read("snapshot")["line"]

    def query_appearances():
        d = evidence.snapshot(
            local_file("STAT_FILM_DATABASE"),
            args.game,
            args.player,
            args.seed,
            args.season,
        )
        write("snapshot", d)
        ranked = evidence.rank(d)
        write("ranked", ranked)
        return [r for r in ranked[:3] if r["score"] >= 0.75 * ranked[0]["score"]] or [
            {"id": "line"}
        ]

    def select_claim(index):
        ranked = read("ranked")
        write(
            "claims", sorted(ranked, key=lambda x: x != ranked[index]) if ranked else []
        )

    def clips(l, plays):
        if not args.clips:
            return []
        entries = json.loads(local_file("STAT_FILM_CLIPS").read_text())
        return evidence.match_clips(entries, l, plays)

    def find_highlights():
        l = line()
        s = evidence.fetch(l)
        write("source", s)
        plays = evidence.moments(l, s)
        reel = None
        try:
            reel = evidence.catalog(l)
        except (ValueError, KeyError, IndexError, evidence.requests.RequestException):
            pass
        write(
            "catalog",
            dict(
                reel=reel,
                clips=clips(l, plays),
                status="game matched" if reel else "no confirmed reel",
                game="https://www.nba.com/game/" + l["game_id"],
            ),
        )
        write("moments", plays)
        return highlight_pool(plays) or [{"id": "no scoring plays"}]

    def highlight_pool(plays):
        return [
            p
            for p in plays[:3]
            if p["score"] >= plays[0]["score"] - 2
            and (
                "late and close" not in plays[0]["tags"]
                or "late and close" in p["tags"]
            )
        ]

    def shortlist(index):
        plays = read("moments")
        if plays:
            pool = highlight_pool(plays)
            plays.insert(0, plays.pop(plays.index(pool[index])))
        write("shortlist", plays[:5])

    def plan_scenes():
        variants = story.options(
            line(), read("claims"), read("shortlist"), read("moments")
        )
        write("drafts", variants)
        return [[s["speech"] for s in draft] for draft in variants]

    def lock_script(index):
        write("story", read("drafts")[index])

    def check_claims():
        import review

        write("checks", review.check(read))

    def record_voice():
        subprocess.run([sys.executable, ROOT / "tools/narrator.py", folder], check=True)
        write(
            "voice",
            dict(
                seed=316,
                temperature=0.65,
                tempo=1.10,
                prompt=(ROOT / "docs/voice.md")
                .read_text()
                .split("\n> ")[1]
                .split("\n")[0],
            ),
        )
        write("takes", [digest(folder / f"{i}.wav") for i in range(len(read("story")))])

    def illustrate():
        import cut

        write("graphics", cut.paint(folder, line(), read("story")))

    def assemble():
        import cut

        write("timeline", cut.edit(folder, read("story"), read("graphics")))

    def audit_export():
        import review

        write("review", review.inspect(folder, read))

    tasks = [
        (
            "analyst",
            "Pick the most unusual stat for a basketball audience. Prefer the highest score and smallest tail. Only consider the supplied prior games.",
            [query_appearances, select_claim],
        ),
        (
            "scout",
            "Choose the most consequential scoring highlight. Prefer a late go-ahead basket or dunk, high score and close game.",
            [find_highlights, shortlist],
        ),
        (
            "editorial",
            "Choose the most vivid accurate script. Prefer specific plays that explain the score changes.",
            [plan_scenes, lock_script],
        ),
        (
            "fact_checker",
            "Independently reconcile the frozen claims and play log.",
            [check_claims],
        ),
        (
            "media",
            "Voice and illustrate only approved claims.",
            [record_voice, illustrate],
        ),
        (
            "editor",
            "Encode original artwork, narration, captions and chapters.",
            [assemble],
        ),
        (
            "reviewer",
            "Inspect the encoded video and review the evidence.",
            [audit_export],
        ),
    ]
    if args.reuse:
        if not re.fullmatch("[a-z0-9]+(-[a-z0-9]+)*", args.reuse):
            raise ValueError("Invalid source run")
        source = folder.parent / args.reuse
        hashes = json.loads((source / "manifest.json").read_text())
        for k in [
            "snapshot",
            "ranked",
            "claims",
            "source",
            "moments",
            "catalog",
            "shortlist",
            "drafts",
            "story",
        ]:
            f = source / (k + ".json")
            if f.is_symlink() or digest(f) != hashes[f.name]:
                raise ValueError("Changed research file")
            obj = json.loads(f.read_text())
            if k == "catalog" and args.clips:
                obj["clips"] = clips(line(), read("moments"))
            write(k, obj)
        tasks = tasks[3:]
    if args.research:
        tasks = tasks[
            : next(i + 1 for i, t in enumerate(tasks) if t[0] == "fact_checker")
        ]
    team = [crew.specialist(*task, state["tools"]) for task in tasks]
    state["tools"]["producer"] = [t.name for t in team]
    write(
        "brief",
        dict(
            vars(args),
            question="Which stat stands out against earlier appearances this regular season, and what happened late?",
            scope="Local review only",
        ),
    )
    crew.produce(team)
    write(
        "manifest",
        {
            p.name: digest(p)
            for p in folder.iterdir()
            if p.is_file() and p.name != "state.json"
        },
    )
    print(folder)


if __name__ == "__main__":
    os.environ["HF_HUB_OFFLINE"] = "1"
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("slug")
    parser.add_argument("--game")
    parser.add_argument("--player", type=int)
    parser.add_argument("--seed", default="film")
    parser.add_argument("--season", default="2025-26")
    parser.add_argument("--research", action="store_true")
    parser.add_argument("--reuse")
    parser.add_argument("--clips", action="store_true")
    run(parser.parse_args())
