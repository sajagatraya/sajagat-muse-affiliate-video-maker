"""Intake and product continuity for the affiliate edition."""
import json
from pathlib import Path
import re

from render import MUSE_VIDEO, OFFSCREEN, OUTPUT, filled, image_asset, unique_object
from professional import commercial_plan

BRIEF = "00_BRIEF/AFFILIATE_BRIEF.json"
PRODUCT_DIR = Path("00_BRIEF/PRODUCT")
SIZES = {"portrait": "1080x1920", "landscape": "1920x1080"}
QUESTIONS = {
    "mode": "Produknya dipakai karakter, dipegang dan diulas, didemokan, atau tampil sendiri?",
    "orientation": "Mau portrait (vertikal) atau landscape (horizontal)?",
    "speech": "Ada yang bicara di depan kamera? Perlu narasi dari luar gambar, keduanya, atau tanpa ucapan?",
    "language": "Bahasa untuk dialog atau narasi apa? Contoh: bahasa Indonesia.",
    "style": "Mau iklan profesional atau video konten HP yang natural, sama-sama Full HD?",
}
MODES = {
    "worn": "Pakaian atau aksesori dipakai oleh karakter yang dipilih. Tampilkan bahan, potongan dan detail nyata.",
    "held_review": "Produk dipegang untuk diulas. Jangan kenakan produk sebagai pakaian.",
    "demo": "Tampilkan cara penggunaan yang diberikan Owner. Jangan mengarang fungsi produk.",
    "product_only": "Tampilkan produk saja. Jangan tambahkan wajah, tangan, atau tubuh.",
}
SPEECH = {"silent", "on_camera", "narration", "both"}


def read_brief(project, *, fail, safe_rel, digest):
    try:
        data = json.loads((project / BRIEF).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError) as error:
        fail(f"Buka {BRIEF}: {error}")
    if not isinstance(data, dict):
        fail("Isian affiliate harus berupa objek.")
    issues = []
    for field, options in (("mode", MODES), ("orientation", SIZES), ("speech", SPEECH),
                           ("style", ("professional", "ugc"))):
        if not isinstance(data.get(field), str) or data[field] not in options:
            issues.append(QUESTIONS[field])
    language = data.get("language")
    if data.get("speech") == "narration":
        data["language"] = "Bahasa Indonesia"
    elif data.get("speech") == "silent":
        if language != "NONE":
            issues.append("Tanpa ucapan: isi bahasa dengan NONE.")
    elif not filled(language) or language.strip().upper() == "NONE":
        issues.append(QUESTIONS["language"])
    for field, message in (
        ("product", "Apa nama produknya?"), ("category", "Jenis produknya apa?"),
        ("platform", "Videonya untuk platform mana?"),
        ("target", "Siapa calon pembelinya?"), ("angle", "Detail atau adegan apa yang perlu ditonjolkan?"),
        ("visual_facts", "Apa ciri produk yang harus sama dengan foto?"),
        ("cta", "Ajakan apa yang ingin ditampilkan? Isi NONE bila tanpa ajakan."),
        ("disclosure", "Kalimat penanda affiliate apa yang dipakai?"),
    ):
        if not filled(data.get(field)):
            issues.append(message)
    cast = data.get("cast")
    if (not isinstance(cast, list)
            or any(not isinstance(cid, str) or not re.fullmatch(r"CHAR_\d{3}", cid) for cid in cast)
            or len(set(cast)) != len(cast)):
        issues.append("Tentukan karakter yang tampil atau isi [] untuk tanpa karakter.")
    elif data.get("mode") in ("worn", "held_review") and not cast:
        issues.append("Pilih karakter yang akan memakai atau memegang produk.")
    elif data.get("mode") == "product_only" and cast:
        issues.append("Mode produk saja memakai daftar karakter kosong.")
    elif not cast and data.get("speech") in ("on_camera", "both"):
        issues.append("Tanpa karakter, pilih narasi dari luar gambar atau tanpa ucapan.")
    claims = data.get("claims")
    if not isinstance(claims, list) or any(
            not isinstance(claim, dict) or not filled(claim.get("text")) or not filled(claim.get("source"))
            for claim in claims):
        issues.append("Isi klaim dengan pernyataan dan bukti dari Owner, atau [] bila tidak ada.")
    refs = data.get("references")
    if not isinstance(refs, list) or not refs:
        issues.append("Kirim minimal satu foto asli produk.")
    if issues:
        fail("Lengkapi pilihan Owner sebelum produksi:\n- " + "\n- ".join(issues))
    provider = data.get("native_generator", MUSE_VIDEO)
    if not isinstance(provider, str) or not re.fullmatch(r"[A-Z][A-Z0-9_]{2,47}", provider):
        fail("native_generator harus berupa identitas alat native sesi agen, misalnya MUSE_VIDEO.")
    data["native_generator"] = provider
    music = data.get("music")
    music_requested = data.get("music_requested", music is not None)
    if type(music_requested) is not bool or music_requested != (music is not None):
        fail("Catat pilihan musik Owner. Jika musik diminta, lengkapi file dan bukti asalnya.")
    if music is not None:
        if (not isinstance(music, dict)
                or not all(filled(music.get(key)) for key in ("path", "sha256"))):
            fail("Musik yang diminta perlu file dan SHA256.")
        origin = music.get("origin")
        if origin == "NATIVE_GENERATED":
            if (not all(filled(music.get(key)) for key in ("generator", "job_ref"))
                    or music.get("original_music") is not True or music.get("usage_allowed") is not True):
                fail("Catat generator, job, musik orisinal, dan izin penggunaan hasil native.")
        elif origin == "LICENSED_FALLBACK":
            if not filled(music.get("native_unavailable_reason")):
                fail("Jelaskan mengapa kemampuan musik native tidak tersedia sebelum memakai track dari luar.")
            if not filled(music.get("source")) or music.get("license") not in ("CC0", "PUBLIC_DOMAIN"):
                fail("Track pengganti perlu sumber dan bukti CC0 atau public domain.")
        else:
            fail("Pilih NATIVE_GENERATED atau, jika native tidak tersedia, LICENSED_FALLBACK.")
        audio = safe_rel(project, music["path"])
        if ((project / "00_BRIEF/MUSIC") not in audio.parents or not audio.is_file()
                or audio.suffix.lower() not in {".wav", ".mp3", ".m4a", ".flac", ".ogg"}
                or digest(audio) != music["sha256"]):
            fail("Musik harus berupa audio terverifikasi di 00_BRIEF/MUSIC.")
    seen = set()
    for ref in refs:
        if not isinstance(ref, dict) or not all(filled(ref.get(key)) for key in ("path", "label", "sha256")):
            fail("Setiap foto asli perlu lokasi, keterangan dan SHA256.")
        path = safe_rel(project, ref["path"])
        folder = project / PRODUCT_DIR
        if folder not in path.parents or not image_asset(path, strict_extension=False):
            fail("Foto asli produk harus berupa gambar di 00_BRIEF/PRODUCT.")
        name = path.relative_to(project).as_posix()
        if name in seen or ref["sha256"].lower() != digest(path):
            fail(f"Foto produk berubah atau tercatat dua kali: {name}")
        seen.add(name)
        ref["path"] = name
    return data


def compile_affiliate(brief, generated, dialogue, *, fail):
    speakers = [line["speaker_id"].strip().upper() for line in dialogue]
    actual = (any(s not in OFFSCREEN for s in speakers), any(s in OFFSCREEN for s in speakers))
    expected = {"silent": (False, False), "on_camera": (True, False),
                "narration": (False, True), "both": (True, True)}[brief["speech"]]
    if actual != expected:
        fail("Isi dialog dan narasi harus sesuai pilihan Owner. Periksa catatan pembicara.")
    key = f"{OUTPUT}/DISPATCH.json"
    dispatch = json.loads(generated[key])
    seen = {cid for shot in dispatch.values() for cid in shot["characters"]}
    if seen != set(brief["cast"]):
        fail("Karakter yang terlihat harus cocok dengan daftar pilihan Owner.")
    for line in dialogue:
        speaker = line["speaker_id"].strip()
        if speaker.upper() not in OFFSCREEN and speaker not in dispatch[line["scene_id"].strip()]["characters"]:
            fail("Pembicara di depan kamera harus terlihat dalam potongan dialognya. Gunakan narasi untuk suara di luar gambar.")
    professional = brief["style"] == "professional"
    style = ("Polished product commercial with lighting, composition and movement motivated by the brief."
             if professional else
             "Natural phone-camera content with realistic lighting and readable product details.")
    ad_plan = commercial_plan(brief, dispatch, fail) if professional else {}
    for sid, shot in dispatch.items():
        mode = shot["audio_mode"]
        native = mode in {"NATIVE_SOLO", "NATIVE_NARRATION"}
        if mode == "POST":
            fail(f"{sid}: narasi yang diminta wajib NATIVE_NARRATION dalam Bahasa Indonesia.")
        shot["generator"] = brief["native_generator"]
        if professional:
            shot["professional"] = ad_plan[sid]
        shot["affiliate"] = {
            "name": brief["product"], "orientation": brief["orientation"],
            "size": SIZES[brief["orientation"]], "speech": brief["speech"],
            "language": brief["language"], "references": brief["references"],
            "creative_direction": brief["angle"],
            "voice_direction": {"NATIVE_SOLO": "Dialog langsung dengan audio native",
                                "NATIVE_NARRATION": "Narasi native Bahasa Indonesia, profesional dan realistis"}.get(mode),
            "affiliate_label_in_post": brief["disclosure"],
        }
        if not professional:
            shot["affiliate"]["cta_in_post"] = brief["cta"]
        if brief["mode"] == "worn":
            main_cast = brief["cast"][0]
            model = shot["characters"].get(main_cast)
            if model and model["wardrobe_change_reason"]:
                fail("Pakaian produk pada karakter pemakai mengikuti foto acuan dan tidak boleh diganti pada potongan.")
            instruction = (f"Hanya {shot['characters'][main_cast]['name']} memakai produk yang persis dari foto asli."
                           if main_cast in shot["characters"] else
                           "Jika produk terlihat pada gambar detail ini, tampilkan produk yang sama dari foto asli.")
        elif brief["mode"] == "held_review" and not shot["characters"]:
            instruction = "Tampilkan detail produk tanpa menambahkan pemegang di luar daftar karakter."
        else:
            instruction = MODES[brief["mode"]]
        language = "Bahasa Indonesia" if mode == "NATIVE_NARRATION" else brief["language"]
        audio = f"Speak the line in {language}. " if native else ""
        shot_style = style
        if mode == "NATIVE_SOLO":
            instruction = "When the product is visible, keep it consistent."
        prompt = shot["prompt"]
        generated[prompt] += (
            f"Product reference: {brief['product']}. {brief['visual_facts']}. "
            "Preserve exact visible shape, color, material, markings and packaging from the supplied photo. "
            f"{instruction} {shot_style} {brief['orientation']} Full HD ({SIZES[brief['orientation']]}). "
            f"{audio}Do not invent product features, prices, claims, results, or extra logos.\n"
        )
        if professional:
            generated[prompt] += ad_plan[sid]["direction"] + "\n"
        generated[prompt] += "Keep music out of the native clip.\n"
        if brief["native_generator"] != MUSE_VIDEO:
            generated[prompt] = generated[prompt].replace("Muse Video native audio", "the native generator's audio")
    generated[key] = json.dumps(dispatch, ensure_ascii=False, indent=2) + "\n"
    return generated
