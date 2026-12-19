# Stat Film

A production guide for making short, narrated data stories with Codex. The reference is a 2:37 Knicks film where a tempting explanation for five extra losses leads to a more interesting question.

**Start here.** Open this folder in Codex and give it a question, the intended viewer and a stopping point. For example,

> Make the next Knicks episode. In those four close losses where New York never led in the fourth, when did the deficit first open up? Use the same cutoff as the reference. Show me the evidence, a storyboard and a 15-second voice test before the full cut.

The [project instructions](AGENTS.md) connect the stages. Each skill also works on its own inside the repo.

| Skill | Job | Useful output |
|---|---|---|
| [$film-evidence](.agents/skills/film-evidence/SKILL.md) | Test the claim and alternative explanations | Source ledger and reconciled totals |
| [$film-voice](.agents/skills/film-voice/SKILL.md) | Write an analyst read and direct a voice test | Script, timing and delivery cues |
| [$film-charts](.agents/skills/film-charts/SKILL.md) | Choose a chart for each idea and guide attention | Storyboard and focus plan |
| [$film-review](.agents/skills/film-review/SKILL.md) | Review the actual export and manage handoff | Verification notes and asset log |

## Creative direction

Read [the house style](docs/direction.md), [chart choices](docs/charts.md), [voice settings](docs/voice.md) and [delivery workflow](docs/delivery.md) as needed. The [worked example](examples/knicks/method.md) includes a [timed script](examples/knicks/script.md), [51 game results](examples/knicks/games.csv), [15 fourth-quarter summaries](examples/knicks/fourth.csv), captions and chapter metadata.

## Run the agent team

The [local producer](docs/producer.md) turns one player appearance into a checked research packet or narrated vertical review cut. The data analyst and highlight scout work with separate tools.

## Local tools

Run from this folder with Python 3.11 or newer. Set `CUT_FILE` to the video you want to inspect. The first two commands use the standard library. Media checks require FFmpeg and ffprobe.

```sh
python3 tools/studio.py new early-deficits
python3 tools/studio.py check
python3 tools/studio.py reference
python3 tools/studio.py inspect "$CUT_FILE"
```

- **new** copies the brief, claims ledger and asset log into an ignored folder under `episodes/`. It refuses to replace existing work. Back up episode files separately if you need them preserved.
- **check** tests the included example and local documentation links.
- **reference** checks the original master against its fingerprint, chapters and captions. This requires a local copy of the same MP4.
- **inspect** decodes the audio and video, checks chapter bounds and reports the media format. Visual accuracy still needs human review.
- **Rebuild the historical box-score index** with `python3 tools/knicks.py`. It reads the NBA database without writing to it, checks all margin and opponent splits, and prints CSV. Install DuckDB in your Python environment and supply a compatible database. The fourth-quarter file is a transcription of previously verified results, separate from the box scores.

## Optional local paths

The example checks and episode templates run without private files. For the other commands, pass a file argument, export an environment variable, or copy [.env.example](.env.example) to `.env.local` in the repository root. Earlier options take precedence. Use plain unquoted paths, one per line. Relative configuration paths start at the repository root. Command-line paths start in the current directory.

| Variable | Used by | File |
|---|---|---|
| `STAT_FILM_REFERENCE` | `studio.py reference` | Original reference MP4 |
| `STAT_FILM_DATABASE` | `knicks.py` | Read-only DuckDB file containing games, teams and team_box |

Keep local values out of commits. Before publishing, inspect staged files and history for private information.

## Reuse the focus effect

With Pillow installed, start each frame from a complete, sharp chart. For example, while the narrator discusses the first season, soften only the second row.

```python
from tools.focus import pulse, soften

frame = chart.copy()
soften(frame, (65, 968, 1015, 1340), pulse(scene_seconds, 1.45, 6.12))
```

The original film, voice models, generated takes and rendering environments are outside this repo. This kit preserves direction, evidence and helpers. A future episode still needs its own chart layouts, narration setup and edit.
