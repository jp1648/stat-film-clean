# Local player film producer

Use this workflow for a completed NBA regular-season player appearance. It asks which individual statistic stands out against that player's earlier games and how the finish compares with the final result. The deliverable is a private review cut. The analyst cannot establish why a game was won or lost.

## Run

Use Python 3.12 on Apple silicon. Install FFmpeg, ffprobe and fontconfig. Provide Georgia and Arial or compatible fontconfig substitutes. Set up an ignored virtual environment and install the project dependencies.

```sh
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

Configure the keys in [.env.example](../.env.example) in the environment or an ignored .env.local. Paths resolve from the project root. Set STAT_FILM_DATABASE to a DuckDB file with the games, player_box, teams and players schema used by [the reader](../tools/evidence.py). Point STAT_FILM_BRAIN at a local mlx-community/Qwen3-1.7B-4bit snapshot and STAT_FILM_VOICE at mlx-community/Qwen3-TTS-12Hz-1.7B-VoiceDesign-bf16 including its speech_tokenizer directory. Keep weights and the ignored media directory on your media volume. No hosted model, API key or tracing is required. The scout needs internet access.

```sh
python tools/producer.py sample --research
python tools/producer.py first-cut --reuse sample
python tools/producer.py different-cut --seed another
python tools/producer.py selected --game "$GAME_ID" --player "$PLAYER_ID" --research
FILM_TEST_RUN=first-cut python -m unittest discover -s tests -v
```

Every run needs a fresh lowercase slug. The default seeded example draws from January through June appearances with at least 25 points in the 2025-26 regular season. Override --season for another season. Supplying both IDs bypasses those sampling filters. Preserve leading zeros. Research stops after fact checks. Reuse verifies saved file hashes and rechecks the frozen story without querying the database or network. Run fresh research when a source or script template changes.

## Permissions

The producer calls SDK agents as tools in dependency order. The host binds the allowed inputs and registers the capabilities below. The model chooses among bounded options using local next-token scores when there are several candidates. Single choices and operational steps are deterministic. These are application permissions in one trusted program, with a separate voice process. They do not sandbox arbitrary Python plugins.

| Role | Permitted operations |
|---|---|
| Producer | Call the specialists in order and stop on error |
| Analyst | Query one line and earlier appearances read-only, rank seven categories and choose a claim |
| Scout | Request ESPN scoreboard and play data, search YouTube metadata for the official NBA channel, rank moments and match optional clip metadata |
| Editorial | Select a script and chart plan from evidence-bound drafts |
| Fact checker | Compare frozen records, recompute counts and reconcile play totals before rendering |
| Media | Render Qwen narration and create original chart frames |
| Editor | Assemble generated art, audio, timed subtitles and chapters with fixed FFmpeg options |
| Reviewer | Repeat evidence checks, decode the cut, check streams, chapter times, duration and caption text |

No model receives credentials, SQL, arbitrary URLs, shell access, delivery or publishing tools. The scout sends the public game date, event identifier or matchup search to the corresponding service. A failed box or scoring match stops the run. A missing reel leaves the candidate empty. Provider coverage, naming and page formats can change.

## Read the output

Open media/&lt;slug&gt;/review.mp4. Compare story.json with claims.json, snapshot.json and source.json. The first claim is the editorial selection. ranked.json keeps the statistical order. Each score uses the absolute deviation from the earlier mean divided by the larger of one and the population standard deviation, multiplied by the share strictly less extreme with one extra game in the denominator. Ties count in the directional tail. Up to three candidates within 75% or more of the best score are eligible. This is a discovery heuristic. It does not estimate statistical significance or adjust for minutes played.

The scout scores scoring plays involving the player by points, ties, lead changes, dunks and late close situations. It preserves the full scoring log in moments.json and selects up to five plays in shortlist.json. A play clock is game time. It provides no offset inside the reel. catalog.json lists viewing links only. Check coverage and reuse rights separately.

For individually researched NBA clips, set STAT_FILM_CLIPS to a local JSON array and add --clips. Each record needs game_id as a string, numeric player_id, ISO date, quarter, clock, kind matching a play tag, title containing the player name and an NBA watch video URL. Verify those details against the original page first. The scout checks the supplied metadata against unique scoring plays. The editor never downloads or inserts the footage.

The state and manifest record tool scopes, completed stages and file hashes. Captions use recorded durations and nearby pauses with estimated timing between them. Follow [review guidance](../.agents/skills/film-review/SKILL.md) for pronunciation, framing, edit points and phone playback. The generated voice uses the documented direction and seed. It cannot recreate a deleted conditioning take.
