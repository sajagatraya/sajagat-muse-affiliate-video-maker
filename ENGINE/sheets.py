"""Build one character turnaround sheet from separately inspectable images."""
import csv
import json
from pathlib import Path
import re

from render import filled, unique_object

REGISTER = "01_TIER0/CHARACTER_REGISTER.csv"
PANELS = "01_TIER0/PANELS"
BODY = (("depan", "Depan"), ("kiri", "Samping kiri"),
        ("kanan", "Samping kanan"), ("belakang", "Belakang"))
HEAD = tuple((f"kepala-{key}", label) for key, label in BODY)
BODY_TITLE = "Seluruh badan - kepala sampai kaki"
HEAD_TITLE = "Kepala dan leher - tampak dekat"
SECTIONS = (
    (BODY_TITLE, BODY + (("tiga-perempat", "Tiga perempat"),)),
    (HEAD_TITLE, HEAD),
    ("Ekspresi", (
        ("netral", "Netral"), ("senang", "Senang"), ("sedih", "Sedih"),
        ("khawatir", "Khawatir"), ("terkejut", "Terkejut"), ("marah", "Marah"),
        ("tegas", "Tegas"), ("takut", "Takut"))),
    ("Pose dalam cerita", (("pose-1", "Pose pertama"), ("pose-2", "Pose kedua"))),
    ("Detail ciri khas", (
        ("wajah", "Wajah dekat"), ("mata", "Mata dan alis"), ("mulut", "Mulut dan rahang"),
        ("rambut", "Rambut"), ("pakaian", "Bahan pakaian"), ("aksesori", "Aksesori khas"))),
)


REQUIRED_PANELS = tuple(key for key, _ in BODY + HEAD)
SHEET_PLAN = "01_TIER0/SHEET_PLAN.json"
PANEL_LABELS = {key: (section, label) for section, panels in SECTIONS for key, label in panels}
CUSTOM_PANEL = re.compile(r"(ekspresi|aksesori|detail)-([a-z0-9]+(?:-[a-z0-9]+)*)")


def panel_label(key):
    if key in PANEL_LABELS:
        return PANEL_LABELS[key]
    kind, subject = key.split("-", 1)
    return kind.capitalize(), subject.replace("-", " ")


def selected_panels(project, cid, fail):
    path = project / SHEET_PLAN
    if not path.exists():
        return REQUIRED_PANELS
    try:
        plan = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError):
        fail(f"{SHEET_PLAN}: isi JSON pilihan panel karakter yang valid.")
    keys = plan.get(cid, []) if isinstance(plan, dict) else None
    if (not isinstance(keys, list) or any(not isinstance(key, str) or
            (key not in PANEL_LABELS and (len(key) > 48 or not CUSTOM_PANEL.fullmatch(key)))
            for key in keys) or len(keys) != len(set(keys))):
        fail(f"{cid}: isi daftar panel tambahan dengan ID yang valid dan berbeda.")
    return tuple(dict.fromkeys((*REQUIRED_PANELS, *keys)))


def sheet_paths(cid, keys):
    return {key: f"{PANELS}/{cid}/{key}.jpg" for key in keys}


def sheet_index(cid):
    return f"{PANELS}/{cid}/INDEX.json"


def character_plan(cid, row, keys):
    paths = sheet_paths(cid, keys)
    panels = []
    for key, path in paths.items():
        section, label = panel_label(key)
        if section == BODY_TITLE:
            framing = ("Tampilkan seluruh badan dari puncak kepala sampai telapak kaki, "
                       "dengan kepala, tangan dan kedua kaki utuh di dalam frame.")
        elif section == HEAD_TITLE:
            framing = "Ambil close-up kepala dan leher. Tampilkan seluruh kepala dan rambut hingga pangkal leher."
        else:
            framing = f"Fokuskan gambar pada {label.lower()} sesuai referensi karakter."
        if key in ("kiri", "kanan", "kepala-kiri", "kepala-kanan"):
            framing += " Gunakan profil 90 derajat dari sisi karakter yang disebut."
        if key in ("belakang", "kepala-belakang"):
            framing += " Ambil langsung dari belakang, tanpa memperlihatkan wajah."
        if key.startswith("pose"):
            framing += " Pilih pose dari aksi nyata di naskah."
        panels.append({
            "path": path, "label": f"{section} | {label}",
            "prompt": (f'{row["name"]}, {section.lower()}, {label.lower()}. {framing} '
                       f'Ciri wajah: {row["signature_traits"]}. Pakaian: {row["wardrobe_lock"]}. '
                       "Gunakan referensi wajah, rambut, proporsi, pakaian dan aksesori yang sama. "
                       "Satu gambar bersih, latar tenang, tanpa tulisan."),
        })
    return {
        "name": row["name"], "face_reference": row["master_image"],
        "identity_source": row.get("identity_source"), "wardrobe_reference": row.get("character_sheet"),
        "planning_note": ("Tambahkan detail aksesori dan ciri yang melekat pada karakter di SHEET_PLAN.json. "
                          "Pilih ekspresi yang benar-benar muncul di video."),
        "panels": panels,
    }


def build_sheet(project, cid, palette, replace, *, load_csv, safe_rel, digest, fail):
    try:
        from PIL import Image, ImageDraw, ImageFont, ImageOps
    except ImportError:
        fail("Perakit lembar karakter memerlukan Pillow.")
    headers, rows = load_csv(project / REGISTER)
    matches = [row for row in rows if row.get("character_id") == cid]
    if len(matches) != 1 or not re.fullmatch(r"CHAR_\d{3}", cid):
        fail("Pilih satu karakter yang terdaftar.")
    row = matches[0]
    for field in ("name", "master_image", "signature_traits", "wardrobe_lock"):
        if not filled(row.get(field)):
            fail(f"Lengkapi nama, potret, ciri dan pakaian sebelum merakit lembar karakter ({field}).")
    if not 3 <= len(palette) <= 6 or any(not re.fullmatch(r"#[0-9a-fA-F]{6}", value) for value in palette):
        fail("Palet memerlukan 3 sampai 6 warna dalam bentuk #RRGGBB.")
    target = f"01_TIER0/CHARACTER_SHEETS/{cid}_SAJAGAT.png"
    output = safe_rel(project, target)
    index = safe_rel(project, sheet_index(cid))
    if (output.exists() or index.exists()) and not replace:
        fail("Lembar sudah ada. Pakai --replace hanya untuk revisi yang memang diminta.")
    master = safe_rel(project, row["master_image"])
    if not master.is_file() or (row.get("sha256_master") and digest(master) != row["sha256_master"].lower()):
        fail("Potret utama hilang atau berbeda dari acuan.")
    keys = selected_panels(project, cid, fail)
    files = sheet_paths(cid, keys)
    images = {}
    hashes = {}
    for key, rel in {"potret": master.relative_to(project).as_posix(), **files}.items():
        path = safe_rel(project, rel)
        try:
            with Image.open(path) as source:
                source.load()
                if min(source.size) < 128:
                    fail(f"Gambar {key} terlalu kecil untuk diperiksa.")
                images[key] = ImageOps.exif_transpose(source).convert("RGB")
        except (OSError, ValueError):
            fail(f"Gambar untuk bagian {key} belum tersedia atau rusak: {rel}")
        hashes[rel] = digest(path)
    if len(set(hashes.values())) != len(files) + 1:
        fail("Setiap bagian memerlukan gambar tersendiri. Ada gambar yang dipakai ulang.")

    columns, cell_w, gap = 4, 380, 24
    extras = [("potret", "Potret utama")] + [
        (key, panel_label(key)[1].capitalize())
        for key in keys
        if key not in REQUIRED_PANELS
    ]
    groups = [(BODY_TITLE, BODY, 520), (HEAD_TITLE, HEAD, 360),
              ("Potret acuan dan detail yang dipakai", extras, 340)]
    width = columns * cell_w + (columns + 1) * gap
    footer = 100 + sum(40 + ((len(tiles) + columns - 1) // columns) * (height + gap)
                       for _, tiles, height in groups)
    canvas = Image.new("RGB", (width, footer + 80), "#f4efe6")
    draw = ImageDraw.Draw(canvas)
    title, label = (ImageFont.load_default(size=n) for n in (48, 24))
    caption = f'Lembar Karakter - {row["name"]}'
    while draw.textlength(caption, font=title) > width - 2 * gap and title.size > 20:
        title = ImageFont.load_default(size=title.size - 4)
    draw.text((gap, 24), caption, font=title, fill="#2c221a")
    group_y = 100
    for heading, tiles, height in groups:
        draw.text((gap, group_y), heading, font=label, fill="#2c221a")
        group_y += 40
        for i, (key, caption) in enumerate(tiles):
            x = gap + i % columns * (cell_w + gap)
            y = group_y + i // columns * (height + gap)
            draw.rounded_rectangle((x, y, x + cell_w, y + height), radius=12, fill="#fffaf3")
            fitted = ImageOps.contain(images[key], (cell_w - 16, height - 44))
            canvas.paste(fitted, (x + (cell_w - fitted.width) // 2, y + (height - 36 - fitted.height) // 2))
            draw.text((x + cell_w // 2, y + height - 33), caption, anchor="mt", font=label, fill="#2c221a")
        group_y += ((len(tiles) + columns - 1) // columns) * (height + gap)
    for i, color in enumerate(palette):
        x = gap + i * 185
        draw.rounded_rectangle((x, footer, x + 52, footer + 40), radius=7, fill=color, outline="#5d5448")
        draw.text((x + 62, footer + 6), color, font=label, fill="#2c221a")

    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output)
    index.write_text(json.dumps({"sheet": target, "sha256": digest(output), "inputs": hashes},
                                ensure_ascii=False, indent=2), encoding="utf-8")
    row["character_sheet"], row["sha256_sheet"] = target, digest(output)
    register = project / REGISTER
    tmp = register.with_suffix(".sheet-tmp")
    with tmp.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=headers)
        writer.writeheader()
        writer.writerows(rows)
    tmp.replace(register)
    return {"name": row["name"], "sheet": target}
