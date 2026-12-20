"""Build the owner's single-image storyboard from the validated panel sources."""

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont, ImageOps

FILENAME = "VIDEOBOARD.png"


def wrap(text, font, width):
    lines = []
    for paragraph in text.splitlines():
        rest = paragraph.strip()
        while font.getlength(rest) > width:
            end = 1
            while font.getlength(rest[:end + 1]) <= width:
                end += 1
            boundary = rest.rfind(" ", 0, end + 1)
            if boundary > 0:
                end = boundary
            lines.append(rest[:end])
            rest = rest[end:].lstrip()
        lines.append(rest)
    return lines or [""]


def compose(brief, aspect, total, panels, *, columns=None, title=None, unit="panel"):
    professional = brief["style"] == "professional"
    accent = "#263742" if professional else "#8b2751"
    background = "#eef2f4" if professional else "#fff1ed"
    title_font, strong, normal = (ImageFont.load_default(size=size) for size in (40, 23, 21))
    columns = columns or min(4 if brief["orientation"] == "portrait" else 3, len(panels))
    width, gap, pad, photo_height = 372, 16, 14, 290
    canvas_width = columns * width + (columns + 1) * gap
    title_lines = wrap(title or f"Videoboard | {brief['product']}", title_font, canvas_width - 2 * gap)
    header_height = 70 + 48 * len(title_lines)
    groups = [panels[i:i + columns] for i in range(0, len(panels), columns)]
    prepared = [
        [(panel, wrap(panel["beat"], strong, width - 2 * pad),
          [line for label, value in panel["details"].items()
           for line in wrap(f"{label}: {value if value != 'NONE' else 'Tidak ada'}", normal, width - 2 * pad)])
         for panel in group]
        for group in groups
    ]
    heights = [photo_height + 65 + max(len(beat) * 28 + len(notes) * 26 for _, beat, notes in group)
               for group in prepared]
    image = Image.new("RGB", (canvas_width, header_height + sum(h + gap for h in heights) + gap), background)
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, canvas_width, header_height), fill=accent)
    for i, line in enumerate(title_lines):
        draw.text((gap, 16 + 48 * i), line, font=title_font, fill="white")
    draw.text((gap, header_height - 45), f"{aspect} | {total:g} detik | {len(panels)} {unit}",
              font=strong, fill="white")
    y = header_height + gap
    for group, height in zip(prepared, heights):
        for index, (panel, beat, notes) in enumerate(group):
            x = gap + index * (width + gap)
            draw.rounded_rectangle((x, y, x + width, y + height), radius=12, fill="white")
            draw.text((x + pad, y + 9), panel["header"], font=strong, fill=accent)
            with Image.open(panel["path"]) as source:
                tile = ImageOps.contain(ImageOps.exif_transpose(source).convert("RGB"),
                                        (width - 2 * pad, photo_height))
            image.paste(tile, (x + (width - tile.width) // 2, y + 43 + (photo_height - tile.height) // 2))
            cursor = y + 47 + photo_height
            for line in beat:
                draw.text((x + pad, cursor), line, font=strong, fill=accent)
                cursor += 28
            for line in notes:
                draw.text((x + pad, cursor), line, font=normal, fill="#29232a")
                cursor += 26
        y += height + gap
    output = BytesIO()
    image.save(output, format="PNG")
    return output.getvalue()
