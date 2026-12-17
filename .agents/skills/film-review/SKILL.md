---
name: film-review
description: Check a finished narrated MP4 against its data, captions and chapter cues, prepare a delivery record and guide scoped cleanup.
---

From the repository root, run `python3 tools/studio.py inspect PATH_TO_MP4` for stream checks, chapter bounds and full audio/video decode. Compare duration, chapter count and subtitle coverage to the actual scene plan. A clean decode says nothing about the truth of a chart.

Review the exported file at normal speed. Pause at the first complete frame, the spoken figure and the final comparison of each chapter. Check all labels against the ledger, verify focus tracks the right row and listen to the first and last word at each join. Check the cold opening, transitions and closing hold on a phone. Flag unresolved discrepancies before calling a cut verified.

Use the [delivery notes](../../../docs/delivery.md) for versioning and Taildrop. Return the final path, review results, outstanding issues, and transfer status if applicable. Track intermediate copies in the [asset log](../../../templates/assets.md). Cleanup is a separate user decision.
