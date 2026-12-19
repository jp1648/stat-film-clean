"""Original art only. Encoder accepts no footage paths or caller-provided command flags."""

import re
import subprocess
import wave
from datetime import date
from functools import lru_cache

from focus import pulse, soften
from PIL import Image, ImageDraw, ImageFont

PAPER = "#FBF7EC"
INK = "#142C44"
BLUE = "#165999"
RUST = "#B4401D"
MUTED = "#516474"
RULE = "#CEC8B8"
SIZE = (1080, 1920)


@lru_cache(None)
def face(name, size):
    path = subprocess.check_output(["fc-match", "-f", "%{file}", name], text=True)
    return ImageFont.truetype(path, size)


def paint(folder, l, scenes):
    output = []
    for i, s in enumerate(scenes):
        img = Image.new("RGB", SIZE, PAPER)
        d = ImageDraw.Draw(img)

        def label(
            x, y, value, size=44, color=INK, font="Arial", anchor="lm", limit=906
        ):
            text = str(value)
            while size > 28 and d.textlength(text, font=face(font, size)) > limit:
                size -= 1
            f = face(font, size)
            box = d.textbbox((x, y), text, font=f, anchor=anchor)
            if box[0] < 40 or box[2] > 1040:
                raise ValueError("Label overflow")
            d.text((x, y), text, fill=color, font=f, anchor=anchor)

        def rule(y):
            d.line((86, y, 994, y), RULE, 3)

        bold = "Arial:style=Bold"
        label(86, 135, "GAME NOTES", 34, BLUE, bold)
        label(994, 135, f"{i + 1:02}   /   {len(scenes):02}", 34, MUTED, bold, "rm")
        rule(197)
        label(86, 307, l["player"], 56, INK, "Georgia:style=Italic")
        label(86, 425, s["title"], 100, INK, "Georgia")
        label(
            86,
            543,
            f"{l['away']}  at  {l['home']}     /     {date.fromisoformat(l['day']):%b %-d, %Y}",
            41,
            MUTED,
        )
        rows = s["rows"]
        peak = max([abs(r[1]) for r in rows] + [1])
        boxes = []
        if s["chart"] == "columns":
            step = 900 / len(rows)
            for j, (key, n) in enumerate(rows):
                x = 90 + step * (j + 0.5)
                top = 1245 - n / peak * 420
                color = BLUE if j == 3 else MUTED
                if n:
                    d.rectangle((x - step * 0.3, top, x + step * 0.3, 1245), color)
                label(x, top - 72, n, 84, color, bold, "mm")
                label(x, 1320, key, 46, color, bold, "mm")
                boxes.append([int(x - step * 0.45), 680, int(x + step * 0.45), 1370])
            rule(1245)
        elif s["chart"] == "margin":
            d.line((540, 708, 540, 1370), RULE, 3)
            for j, (key, n) in enumerate(rows):
                y = 824 + j * (440 / (len(rows) - 1))
                color = BLUE if n >= 0 else RUST
                x = 540 + n / peak * 312
                label(86, y - 84, key, 42, MUTED)
                d.rectangle((min(540, x), y - 31, max(x, 540), y + 31), color)
                label(
                    x + (23 if n >= 0 else -23),
                    y,
                    f"{n:+}",
                    70,
                    color,
                    bold,
                    "lm" if n >= 0 else "rm",
                )
                boxes.append([55, int(y - 148), 1025, int(y + 64)])
        else:
            for j, (key, n) in enumerate(rows):
                y = 806 + j * (415 / (len(rows) - 1))
                color = BLUE if j == 1 and s["chart"] == "comparison" else INK
                label(86, y, key, 53, color, limit=560)
                label(994, y - 5, n, 104, color, "Georgia", "rm", 300)
                if s["chart"] == "comparison":
                    d.rectangle((86, y + 102, 994, y + 160), "#E5DFD0")
                    if n:
                        d.rectangle((86, y + 102, 86 + 908 * n / peak, y + 160), color)
                boxes.append([60, int(y - 95), 1020, int(y + 173)])
        rule(1442)
        label(86, 1544, s["note"], 53, INK, "Georgia")
        label(
            86,
            1674,
            f"{l['pts']} PTS     {l['reb']} REB     {l['ast']} AST",
            39,
            BLUE,
            bold,
        )
        label(
            86, 1775, "Regular season    /    NBA box score + ESPN play log", 33, MUTED
        )
        img.save(folder / f"{i}.png")
        output.append(dict(id=s["id"], boxes=boxes))
    return output


def stamp(t):
    milliseconds = round(t * 1000)
    m, s = divmod(milliseconds, 60000)
    return f"00:{m:02}:{s // 1000:02},{s % 1000:03}"


def edit(folder, scenes, graphics):
    timeline = []
    captions = []
    meta = [";FFMETADATA1"]
    with wave.open(str(folder / "mix.wav"), "wb") as dst:
        dst.setparams((1, 2, 24000, 0, "NONE", ""))
        frames = 0
        for i, scene in enumerate(scenes):
            with wave.open(str(folder / f"{i}.wav"), "rb") as src:
                n = src.getnframes()
                dst.writeframes(src.readframes(n) + bytes(2 * (-n % 800)))
            start = frames / 30
            frames += (n + 799) // 800
            end = frames / 30
            lines = re.split(r"(?<=[.!?]) +", scene["speech"])
            audio = subprocess.run(
                [
                    "ffmpeg",
                    "-i",
                    folder / f"{i}.wav",
                    "-af",
                    "silencedetect=n=-38dB:d=0.14",
                    "-f",
                    "null",
                    "-",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            pauses = [
                (float(a) + float(b)) / 2
                for a, b in re.findall(
                    r"silence_start: ([0-9.]+).*?silence_end: ([0-9.]+)",
                    audio.stderr,
                    re.S,
                )
                if float(b) < end - start - 0.25
            ]
            t = start
            estimate = start
            total = sum(len(x.split()) + 1 for x in lines)
            cues = []
            for line in lines:
                estimate += (end - start - 0.4) * (len(line.split()) + 1) / total
                near = [
                    start + x
                    for x in pauses
                    if start + x > t + 0.35 and abs(start + x - estimate) < 0.75
                ]
                until = (
                    min(near, key=lambda x: abs(x - estimate))
                    if near and len(cues) < len(lines) - 1
                    else estimate
                )
                if until <= t:
                    raise ValueError("Check speech timing")
                captions.append(
                    f"{len(captions) + 1}\n{stamp(t)} --> {stamp(until)}\n{line}\n"
                )
                cues.append(t - start)
                t = until
            timeline.append(
                dict(
                    id=scene["id"],
                    title=scene["title"],
                    start=start,
                    end=end,
                    cues=cues,
                )
            )
            meta.extend(
                [
                    "[CHAPTER]",
                    "TIMEBASE=1/1000",
                    f"START={round(start * 1000)}",
                    f"END={round(end * 1000)}",
                    "title=" + scene["title"],
                ]
            )
    (folder / "captions.srt").write_text("\n".join(captions))
    (folder / "chapters.txt").write_text("\n".join(meta) + "\n")
    cmd = "ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav -i captions.srt -f ffmetadata -i chapters.txt -map 0:v -map 1:a -map 2:s -map_chapters 3 -map_metadata 3 -c:v libx264 -preset veryfast -crf 17 -pix_fmt yuv420p -c:a aac -b:a 160k -af loudnorm=I=-16:TP=-1.5:LRA=8 -ar 48000 -c:s mov_text -metadata:s:s:0 language=eng -movflags +faststart review.mp4"
    paper = Image.new("RGB", SIZE, PAPER)
    with subprocess.Popen(cmd.split(), cwd=folder, stdin=subprocess.PIPE) as proc:
        for i, cue in enumerate(timeline):
            img = Image.open(folder / f"{i}.png").convert("RGB")
            duration = cue["end"] - cue["start"]
            boxes = graphics[i]["boxes"]
            focus = cue["cues"][1] if len(cue["cues"]) > 1 else duration / 2
            if scenes[i]["chart"] == "comparison" and len(cue["cues"]) >= 3:
                focus = cue["cues"][-2]
            for f in range(round(duration * 30)):
                t = f / 30
                frame = img.copy()
                if scenes[i]["chart"] != "table":
                    for j, box in enumerate(boxes):
                        inactive = (
                            j != len(boxes) - 1
                            if scenes[i]["chart"] != "columns"
                            else j != 3
                        )
                        amount = (
                            pulse(t, max(0, focus - 0.33), duration - 0.3)
                            if inactive
                            else pulse(t, 0.25, max(focus + 0.1, 0.35))
                        )
                        soften(frame, box, amount)
                opacity = min(
                    1,
                    t * 8 if i else 1,
                    (duration - t) * 8 if i + 1 < len(scenes) else 1,
                )
                if opacity < 1:
                    frame = Image.blend(paper, frame, opacity)
                proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Encoder failed")
    return timeline
