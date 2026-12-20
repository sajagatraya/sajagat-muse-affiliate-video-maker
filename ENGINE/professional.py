"""Plan professional shots and finish the approved call to action."""
from io import BytesIO
from pathlib import Path
import shutil
import tempfile

CTA_MAX_SECONDS = 2.8
CTA_MIN_SECONDS = 1.5
CTA_IMAGE = "CTA-PREVIEW.png"

SHOT_DIRECTIONS = {
    "HOOK": "Open on an immediately legible product benefit or product-led action.",
    "DEMO": "Show one concrete, substantiated benefit or an authentic product detail. Preserve visual continuity.",
    "CLOSING": "End on a composed product hero image. Hold the composition and leave clear space for graphics.",
}


def commercial_plan(brief, shots, fail):
    plan = {}
    last = next(reversed(shots))
    for index, (sid, shot) in enumerate(shots.items()):
        role = "CLOSING" if sid == last else "HOOK" if index == 0 else "DEMO"
        direction = SHOT_DIRECTIONS[role]
        if shot["audio_mode"] == "NATIVE_SOLO":
            direction = "Convey the commercial beat through the speaker's natural performance."
        entry = {"role": role, "direction": direction}
        if sid == last and brief["cta"].strip().upper() != "NONE":
            duration = shot["duration_seconds"]
            if duration < CTA_MIN_SECONDS:
                fail(f"{sid}: potongan penutup CTA perlu minimal {CTA_MIN_SECONDS:g} detik.")
            if shot["audio_mode"] == "NATIVE_SOLO":
                fail(f"{sid}: gunakan potongan produk tersendiri untuk CTA penutup setelah dialog.")
            entry["cta"] = {"text": brief["cta"].strip(),
                            "start_seconds": round(max(0, duration - CTA_MAX_SECONDS), 6),
                            "end_seconds": duration}
        plan[sid] = entry
    return plan


def cta_card(text, orientation, size, fail):
    from PIL import Image, ImageDraw, ImageFont

    width, height = size
    max_width = round(width * (0.73 if orientation == "portrait" else 0.58))
    pad = round(width * 0.027)
    usable = max_width - 2 * pad
    canvas = Image.new("RGBA", (1, 1))
    draw = ImageDraw.Draw(canvas)
    for font_size in range(round(width * 0.048), round(width * 0.031) - 1, -2):
        font = ImageFont.load_default(size=font_size)
        lines = [""]
        for word in text.split():
            candidate = f"{lines[-1]} {word}".strip()
            if lines[-1] and draw.textlength(candidate, font=font) > usable:
                lines.append(word)
            else:
                lines[-1] = candidate
        lengths = [draw.textlength(line, font=font) for line in lines]
        if len(lines) <= 2 and max(lengths) <= usable:
            break
    else:
        fail("Teks CTA terlalu panjang untuk terbaca. Gunakan ajakan singkat yang disetujui Owner.")

    line_height = round(font_size * 1.22)
    card_width = min(max_width, int(max(lengths) + 2 * pad + 1))
    card_height = line_height * len(lines) + 2 * pad
    canvas = Image.new("RGBA", (card_width, card_height))
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((0, 0, card_width - 1, card_height - 1), radius=pad,
                           fill="#101b29", outline="#70d9cf", width=max(2, width // 540))
    for i, line in enumerate(lines):
        draw.text((pad, pad + i * line_height), line, font=font, fill="#ffffff", anchor="lt")
    preview = BytesIO()
    canvas.save(preview, format="PNG")
    return preview.getvalue()


def finish_master(base, output, *, cta, start, brief, size, media, fail):
    if base == output:
        fail("Simpan master dasar dan hasil iklan di berkas terpisah.")
    with tempfile.TemporaryDirectory(prefix=".sajagat-pro-", dir=output.parent) as work:
        target = Path(work) / "iklan.mp4"
        if cta:
            width, height = size
            portrait = brief["orientation"] == "portrait"
            left, bottom = round(width * 0.08), round(height * (0.20 if portrait else 0.10))
            travel = round(height * 0.028)
            card = Path(work) / CTA_IMAGE
            card.write_bytes(cta_card(cta["text"], brief["orientation"], size, fail))
            # Animate the lower-third into its safe area, then keep the text still.
            slide = rf"main_h-overlay_h-{bottom}+{travel}*max(0\,1-(t-{start:.6f})/0.32)"
            overlay = f"[0:v][1:v]overlay=x={left}:y='{slide}':enable='gte(t,{start:.6f})':shortest=1[out]"
            media(["ffmpeg", "-v", "error", "-i", str(base), "-loop", "1", "-i", str(card),
                   "-filter_complex_threads", "1", "-filter_complex", overlay, "-map", "[out]",
                   "-map", "0:a?", "-c:a", "copy", "-c:v", "libx264", "-preset", "fast",
                   "-threads", "2", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                   str(target)], timeout=300)
        else:
            shutil.copyfile(base, target)
        target.replace(output)
