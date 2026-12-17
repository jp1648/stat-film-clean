# Worked example • New York Knicks

This is a historical snapshot. The December 16, 2026 game was in progress and excluded. Both windows start on opening night and use completed regular-season games through the December 16 cutoff. The reference film is optional and excluded from the repository. Its SHA-256 is `8b526a7de01e0e68e902e9c030d4cb2e674ffffe4b064bd5fb09b1561ac16111`.

| Opponent at tipoff | 2025–26 close | 2026–27 close | 2025–26 wide | 2026–27 wide |
|---|---:|---:|---:|---:|
| Below .500 | 3–0 | 4–6 | 7–1 | 4–1 |
| Above .500 | 2–4 | 3–3 | 5–1 | 2–1 |
| .500 or 0–0 | 1–1 | 0–1 | 0 games | 1–0 |
| All | 6–5 | 7–10 | 12–2 | 7–2 |

Close means an absolute final margin of 1–10, wide means 11+. Adding the columns yields 18–7 and 14–12. The extra six close games break down into one more win and five more losses. The change in total losses is +6 below .500, −1 above, zero even.

## Test the inference

Start with the end-of-third margin and check every score in the fourth in event order. A strictly positive margin counts once per game. A tie does not. Keep overtime separate. Count the games lost after holding a lead and divide by all close losses. This does **not** measure the chance of losing after holding a lead. That would require wins in the denominator too.

Two of five became four of ten. Both are 40%. Only Orlando and Chicago began the fourth with New York ahead. Against Philadelphia and Miami, the Knicks came from behind and peaked at +1. A ten-point lead over Orlando at 9:20 became a tie at 7:25. The final was a nine-point loss.

The original ESPN running score dropped a New York free throw in Milwaukee. The [official fourth-quarter log](https://statsdmz.nba.com/pdfs/20251028/20251028_NYKMIL_book.pdf#page=17) confirms the lead. Preserve disagreements like this in a correction log. [Orlando’s official play log](https://statsdmz.nba.com/pdfs/20261025/20261025_ORLNYK_book.pdf#page=18) is the reference for the step chart.

The [game index](games.csv) reconstructs the previously checked 51-game list from the episode history. It does not include the original source downloads. Check current sources before publication. The [script](script.md), [captions](approved.srt) and [chapters](chapters.json) were extracted from the master.
