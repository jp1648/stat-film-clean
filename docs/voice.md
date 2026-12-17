# Brooklyn voice direction

The reference was the second audition, a mature, conversational male analyst with a light Brooklyn accent and a trace of rasp. The audience is one knowledgeable friend. Sound curious at the puzzle, specific about the evidence and settled at the end of a statement.

## Starting settings from the film

| Parameter | Value |
|---|---|
| Local model | Qwen3-TTS-12Hz-1.7B-VoiceDesign, BF16 using MLX Audio |
| Seed and temperature | 316 and 0.65 |
| Input unit | A connected scene with natural punctuation |
| Tempo | 1.10× with pitch preserved |
| Working audio | Mono, 24 kHz |
| Mix | −16 LUFS integrated, −1.5 dBTP ceiling, AAC at 48 kHz |

Original direction prompt

> Native American English. A mature male voice with a subtle Brooklyn accent and a touch of rasp. Fast, connected speech, confiding in a close friend with a hint of disbelief. Dry, clear recording.

Keep the delivery prompt steady across scenes. Changing it changed the speaker. The original pipeline also conditioned on an approved synthetic clip and edited the first line from two takes. Those assets were removed. A seed alone cannot recreate the exact voice. The reference MP4 still contains clean narration. Listen around 0:32 for the approved losing-team passage and 1:49 for the fourth-quarter answer. Keep any new reference clip and model files outside Git.

## Direct the read

“Eleven games last year. Seventeen this year.” gives the numbers. “And how many more wins? Just one.” tells the viewer why to care. Write records as spoken wins and losses when a dash could be read as a score. Write clocks as spoken time and keep the numeric clock in the graphic.

Try one complete thought per generation if a sentence keeps rising at the end. Preserve the last consonant and a short breath before the cut. Tighten long gaps selectively. If a single emphasis misses, replace that phrase at a quiet join and listen again in context. Save the selected audio, text, seed, model revision and content hash while the episode remains active.
