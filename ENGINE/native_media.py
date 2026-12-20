"""Compose already generated video. This module never animates still images."""
from pathlib import Path
import tempfile

MIN_SAMPLE = 5.0


def opening_shots(scenes, dispatch, fail):
    shots = list(scenes[0])
    seconds = sum(dispatch[sid]["duration_seconds"] for sid in shots)
    for sid in (sid for group in scenes[1:] for sid in group):
        if seconds >= MIN_SAMPLE - 0.000001:
            break
        shots.append(sid)
        seconds += dispatch[sid]["duration_seconds"]
    if seconds < MIN_SAMPLE - 0.000001:
        fail("Timeline perlu minimal 5 detik untuk satu video contoh pembuka.")
    return shots


def assemble_native(inputs, output, size, fps, music, media):
    """Normalize ordered MP4 clips and concatenate them at their approved cuts."""
    with tempfile.TemporaryDirectory(prefix=".sajagat-native-", dir=output.parent) as work:
        directory = Path(work)
        entries = []
        for number, (path, seconds, has_audio) in enumerate(inputs):
            filename = f"part-{number:04d}.mp4"
            entries.append(f"file '{filename}'\n")
            args = ["ffmpeg", "-v", "error", "-i", str(path)]
            if not has_audio:
                args += ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo"]
            media([*args, "-map", "0:v:0", "-map", "0:a:0" if has_audio else "1:a:0",
                   "-vf", f"scale={size.replace('x', ':')},setsar=1,fps={fps:g}", "-af", "apad",
                   "-t", f"{seconds:.6f}", "-c:v", "libx264", "-threads", "2",
                   "-preset", "fast", "-crf", "18", "-pix_fmt", "yuv420p",
                   "-c:a", "aac", "-ar", "48000", "-ac", "2", str(directory / filename)],
                  timeout=300)
        manifest = directory / "cuts.txt"
        manifest.write_text("".join(entries), encoding="utf-8")
        joined = directory / "joined.mp4"
        media(["ffmpeg", "-v", "error", "-f", "concat", "-safe", "1", "-i", str(manifest),
               "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-movflags", "+faststart", str(joined)],
              timeout=300)
        if music is not None:
            mixed = directory / "mixed.mp4"
            media(["ffmpeg", "-v", "error", "-i", str(joined), "-stream_loop", "-1", "-i", str(music),
                   "-filter_complex", "[1:a]volume=0.10[bed];[0:a][bed]amix=inputs=2:duration=first:normalize=0[a]",
                   "-map", "0:v:0", "-map", "[a]", "-c:v", "copy", "-c:a", "aac",
                   "-movflags", "+faststart", str(mixed)], timeout=300)
            joined = mixed
        joined.replace(output)
