import json
import subprocess
import sys

import numpy as np
from paths import ROOT, local_file
from scipy.io import wavfile


def narrate(folder):
    import mlx.core as mx
    from mlx_audio.tts.utils import load_model

    model = load_model(str(local_file("STAT_FILM_VOICE", directory=True)))
    prompt = (ROOT / "docs/voice.md").read_text().split("\n> ")[1].split("\n")[0]
    for i, scene in enumerate(json.loads((folder / "story.json").read_text())):
        mx.random.seed(316)
        print(scene["speech"], flush=True)
        takes = list(
            model.generate_voice_design(
                text=scene["speech"],
                instruct=prompt,
                language="english",
                temperature=0.65,
                max_tokens=400,
            )
        )
        audio = np.concatenate([np.asarray(t.audio).reshape(-1) for t in takes])
        if not np.isfinite(audio).all() or abs(audio).max() < 0.02:
            raise ValueError("Bad audio")
        wavfile.write(
            folder / f"raw{i}.wav", takes[0].sample_rate, audio.astype("float32")
        )
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-i",
                folder / f"raw{i}.wav",
                "-af",
                "atempo=1.10,apad=pad_dur=0.55",
                "-ar",
                "24000",
                "-ac",
                "1",
                folder / f"{i}.wav",
            ],
            check=True,
        )


if __name__ == "__main__":
    from pathlib import Path

    narrate(Path(sys.argv[1]))
