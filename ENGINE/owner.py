"""Local production review. Approval is a record of Owner's decision, not authentication."""
import hashlib
from html import escape
import re
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from affiliate import BRIEF, MODES, OFFSCREEN, SIZES
from native_media import MIN_SAMPLE, assemble_native, opening_shots
from professional import CTA_IMAGE, cta_card, finish_master
from render import OUTPUT, SPEAKER_CLOSEUP, filled, unique_object
from sheets import REGISTER, build_sheet, character_plan, selected_panels, sheet_index, sheet_paths

STAGES = {"characters": "Foto produk dan lembar karakter", "boards": "Semua papan adegan", "first-video": "Video contoh pembuka"}
RECORD = "06_HANDOFF/PENILAIAN.json"
CLIP = "07_VIDEO/Contoh Pembuka.mp4"
MUSE_RAW = "07_VIDEO/MUSE_RAW"
PRO_MASTER = "07_VIDEO/Iklan Profesional.mp4"
UGC_MASTER = "07_VIDEO/Review Amatir.mp4"
STATE = ".sajagat-review"
HTML = "Buka Penilaian.html"


def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()


def observed(note, fields):
    return (isinstance(note, dict) and note.get("match") is True
            and all(filled(note.get(field)) for field in fields))


def observations(note):
    labels = {"face": "Wajah", "wardrobe": "Pakaian", "position": "Posisi", "mouth": "Mulut"}
    return "".join(f"<p>{label}: {escape(note[key])}</p>"
                   for key, label in labels.items() if filled(note.get(key)))


def asset_link(src, label, kind="image"):
    label = escape(label)
    if kind == "video":
        return f'<figure><figcaption>{label}</figcaption><video src="{src}" controls preload="metadata"></video></figure>'
    return f'<figure><a href="{src}"><img src="{src}" alt="{label}" loading="lazy"></a><figcaption>{label}</figcaption></figure>'


class Review:
    def __init__(self, project, api):
        self.project = project
        self.__dict__.update(api)
        self.assets = {}
        self.parts = {}
        self.sections = []
        self.code = None

    def json_file(self, relative):
        try:
            return json.loads(self.safe_rel(self.project, relative).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
        except (OSError, ValueError) as error:
            self.fail(f"Lengkapi {relative}: {error}")

    def asset(self, rel, label, kind="image"):
        path = self.safe_rel(self.project, rel)
        if not path.is_file():
            self.fail(f"Bukti belum ada: {rel}")
        checksum = self.digest(path)
        self.parts[rel] = checksum
        suffix = path.suffix.lower()
        if kind == "image":
            from PIL import Image
            try:
                with Image.open(path) as image:
                    suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}[image.format]
                    image.verify()
            except (OSError, KeyError, SyntaxError, ValueError):
                self.fail(f"Gambar penilaian rusak atau tidak didukung: {rel}")
        name = f"Gambar dan Video/{checksum}{suffix}"
        self.assets[name] = path
        return asset_link(name, label, kind)

    def finalize(self, stage):
        body = json.dumps({"schema": "sajagat.owner.v1", "stage": stage,
                           "inputs": self.parts, "sections": self.sections},
                          sort_keys=True, ensure_ascii=False).encode()
        self.code = sha_bytes(body)
        return self.code

    def state(self, stage, name):
        return self.safe_rel(self.project, f"{STATE}/{stage}.{name}")

    def require(self, stage, code):
        receipt = self.state(stage, "approved")
        if not receipt.is_file() or receipt.read_text(encoding="utf-8").strip() != code:
            self.fail(f"{STAGES[stage]} perlu ditunjukkan dan disetujui Owner untuk versi ini.")

    def characters(self):
        try:
            import PIL
        except ImportError:
            self.fail("Penilaian gambar memerlukan Pillow.")
        brief = self.affiliate_brief(self.project)
        self.parts[BRIEF] = self.digest(self.project / BRIEF)
        _, candidates = self.load_csv(self.project / REGISTER)
        for char in candidates:
            cid = char.get("character_id", "")
            if not re.fullmatch(r"CHAR_\d{3}", cid) or not (self.project / sheet_index(cid)).is_file():
                self.fail(f'Lembar karakter {char.get("name") or "yang terdaftar"} belum dirakit.')
        characters = self.tier0_ready(self.project)
        self.sections.append(f"<h2>{escape(brief['product'])}</h2>"
                             f"<p>{escape(MODES[brief['mode']])}</p>"
                             f"<p>Ciri dari foto: {escape(brief['visual_facts'])}</p>")
        self.sections.append(self.product_figures(brief))
        if not characters:
            self.sections.append("<p>Video ini tidak menampilkan karakter.</p>")
            return characters, self.finalize("characters")
        self.parts[REGISTER] = self.digest(self.project / REGISTER)
        bible = self.project / "01_TIER0/CHARACTER_BIBLE.md"
        self.parts["character_bible"] = self.digest(bible)
        for cid, char in characters.items():
            name = char["name"]
            index = self.json_file(sheet_index(cid))
            keys = selected_panels(self.project, cid, self.fail)
            required = set(sheet_paths(cid, keys).values()) | {char["master_image"]}
            if (not isinstance(index, dict) or index.get("sheet") != char["character_sheet"]
                    or index.get("sha256") != char["sha256_sheet"]
                    or not isinstance(index.get("inputs"), dict)
                    or index["inputs"].keys() != required):
                self.fail(f"Lembar karakter {name} harus dirakit dari semua gambar wajib.")
            for rel, checksum in index["inputs"].items():
                path = self.safe_rel(self.project, rel)
                if not path.is_file() or self.digest(path) != checksum:
                    self.fail(f"Lembar karakter {name} berubah pada {rel}. Rakit ulang dari gambar yang diperiksa.")
            self.parts[sheet_index(cid)] = self.digest(self.project / sheet_index(cid))
            figures = self.asset(char["master_image"], f"Potret utama {name}")
            figures += self.asset(char["character_sheet"], f"Lembar karakter {name}")
            description = escape(char["wardrobe_lock"])
            self.sections.append(f"<h2>{escape(name)}</h2><p>Pakaian: {description}</p><div class='gallery'>{figures}</div>")
        return characters, self.finalize("characters")

    def product_figures(self, brief):
        return '<div class="gallery">' + "".join(
            self.asset(ref["path"], ref["label"]) for ref in brief["references"]
        ) + "</div>"

    def product_notes(self, record, field, shots):
        checks = record.get(field)
        if (not isinstance(checks, dict) or checks.keys() != set(shots)
                or any(not observed(item, ("note",)) for item in checks.values())):
            self.fail("Periksa produk terhadap foto asli dan catat hasilnya untuk setiap potongan.")
        self.parts[field] = checks
        return checks

    def videoboard(self, timeline, scenes, dialogue, chars, review, brief, dispatch):
        from videoboard import FILENAME as VIDEOBOARD_PNG, compose

        cards = review.get("videoboard")
        ids = {row["scene_id"].strip() for row in timeline}
        fields = ("camera", "overlay", "audio")
        if (not isinstance(cards, dict) or cards.keys() != ids
                or any(not isinstance(card, dict) or not all(filled(card.get(k)) for k in fields)
                       for card in cards.values())):
            self.fail("Lengkapi videoboard untuk setiap potongan: camera, overlay, audio. Isi NONE jika tidak ada.")
        self.parts["videoboard"] = cards
        board_position = len(self.sections)
        by_id = {row["scene_id"].strip(): row for row in timeline}
        aspect = "9:16" if brief["orientation"] == "portrait" else "16:9"
        total = float(timeline[-1]["timeline_out_seconds"])
        self.sections.append(f"<h2>Videoboard — {escape(brief['product'])}</h2>"
                             f"<p>{aspect} · {total:g} detik</p>")
        self.sections.append('<div class="board-grid">')
        for number, group in enumerate(scenes, 1):
            for sid in group:
                row, card = by_id[sid], cards[sid]
                start = float(row["timeline_in_seconds"])
                end = float(row["timeline_out_seconds"])
                board = self.image_in(self.project / "02_STORYBOARD/IMAGES", sid)
                figure = self.asset(board.relative_to(self.project).as_posix(), row["story_beat"])
                voices = []
                for line in dialogue:
                    if line["scene_id"].strip() == sid:
                        speaker = line["speaker_id"].strip()
                        name = "Narasi" if speaker.upper() in OFFSCREEN else chars[speaker]["name"]
                        voices.append(f"{name}: {line['exact_dialogue']}")
                shot = dispatch[sid]
                native = "native_dialogue" in shot
                camera = card["camera"]
                if shot.get("framing") == SPEAKER_CLOSEUP:
                    camera = "Close-up pembicara saat berdialog. " + camera
                audio = "Dialog native." if native else card["audio"]
                if "native_narration" in shot:
                    audio = "Narasi luar gambar native dalam Bahasa Indonesia."
                overlay = card["overlay"]
                professional = shot.get("professional", {})
                cta = professional.get("cta")
                if cta:
                    size = tuple(map(int, SIZES[brief["orientation"]].split("x")))
                    preview = cta_card(cta["text"], brief["orientation"], size, self.fail)
                    self.assets[CTA_IMAGE] = preview
                    self.parts[CTA_IMAGE] = sha_bytes(preview)
                    self.sections.append(asset_link(CTA_IMAGE, "Desain CTA yang akan dianimasikan"))
                    cta_label = f'CTA animasi: {cta["text"]}'
                    overlay = cta_label if overlay == "NONE" else f"{overlay} · {cta_label}"
                values = {"Kamera": camera, "Ucapan": " / ".join(voices) or "Tanpa ucapan",
                          "Teks di layar": overlay, "Audio": audio}
                details = "".join(f"<p><b>{label}</b> {escape(value if value != 'NONE' else 'Tidak ada')}</p>"
                                  for label, value in values.items())
                self.sections.append(f'<div class="board-card"><small>Adegan {number}</small> <strong>{start:g}–{end:g} detik</strong>'
                                     f"{figure}{details}</div>")
                dispatch[sid]["editorial"] = {**card, "camera": camera, "audio": audio, "overlay": overlay,
                                               "story_beat": row["story_beat"]}
        self.sections.append("</div>")
        panels = self.scene_panels(scenes, by_id, review, brief, aspect, compose)
        try:
            png = compose(brief, aspect, total, panels, unit="adegan")
        except (OSError, ValueError) as error:
            self.fail(f"VIDEOBOARD.png gagal dirakit: {error}")
        self.assets[VIDEOBOARD_PNG] = png
        self.parts[VIDEOBOARD_PNG] = sha_bytes(png)
        self.sections.insert(board_position, asset_link(VIDEOBOARD_PNG, "Videoboard lengkap dalam satu gambar PNG"))

    def scene_panels(self, scenes, by_id, review, brief, aspect, compose):
        panels = review.get("scene_panels")
        refs = review.get("scene_references", {})
        numbers = {str(i) for i in range(1, len(scenes) + 1)}
        if not isinstance(panels, dict) or panels.keys() != numbers:
            self.fail("Isi scene_panels dengan enam panel untuk setiap adegan.")
        if not isinstance(refs, dict) or not refs.keys() <= numbers:
            self.fail("Isi scene_references dengan nomor adegan yang menggunakan referensi Owner.")
        overview = []
        for number, group in enumerate(scenes, 1):
            label = f"Adegan {number}"
            rows = panels[str(number)]
            if (not isinstance(rows, list) or len(rows) != 6
                    or any(not isinstance(row, dict) or not all(filled(row.get(key)) for key in ("path", "note"))
                           for row in rows)):
                self.fail(f"{label}: isi tepat enam panel berbeda, masing-masing dengan path dan note.")
            cards, hashes = [], set()
            for i, row in enumerate(rows, 1):
                path = self.safe_rel(self.project, row["path"])
                if (self.project / "02_STORYBOARD/PANELS") not in path.parents:
                    self.fail(f"{label}: simpan enam gambar di 02_STORYBOARD/PANELS.")
                self.asset(row["path"], f"{label}, panel {i}")
                hashes.add(self.parts[row["path"]])
                cards.append({"path": path, "header": f"Panel {i:02d}", "beat": row["note"], "details": {}})
            if len(hashes) != 6:
                self.fail(f"{label}: keenam gambar panel harus berbeda.")
            if str(number) in refs:
                ref = refs[str(number)]
                if (not filled(ref) or (self.project / "02_STORYBOARD/REFERENCES")
                        not in self.safe_rel(self.project, ref).parents):
                    self.fail(f"{label}: simpan referensi Owner di 02_STORYBOARD/REFERENCES.")
                self.sections.append(self.asset(ref, f"Referensi Owner · {label}"))
            start = float(by_id[group[0]]["timeline_in_seconds"])
            end = float(by_id[group[-1]]["timeline_out_seconds"])
            name = f"STORYBOARD-ADEGAN-{number:02d}.png"
            png = compose(brief, aspect, end - start, cards, columns=2, title=label)
            self.assets[name] = png
            self.parts[name] = sha_bytes(png)
            self.sections.append(asset_link(name, f"{label} · enam panel"))
            overview.append({"path": cards[0]["path"], "header": f"{label} | {start:g} - {end:g} detik",
                             "beat": by_id[group[0]]["story_beat"],
                             "details": {"Potongan": ", ".join(group)}})
        self.parts["scene_panels"] = panels
        return overview

    def boards(self, character_code):
        self.assets.clear()
        self.sections.clear()
        self.parts = {"lembar-karakter": character_code}
        _, timeline, chars, dialogue, generated = self.validate_package(self.project)
        dispatch = json.loads(generated[f"{OUTPUT}/DISPATCH.json"])
        review = self.json_file(RECORD)
        if not isinstance(review, dict):
            self.fail("Catatan penilaian harus berbentuk objek.")
        scenes = review.get("scenes")
        expected = [row["scene_id"].strip() for row in timeline]
        if (not isinstance(scenes, list) or not scenes or any(not isinstance(group, list) or not group for group in scenes)
                or [sid for group in scenes for sid in group] != expected):
            self.fail("Kelompok adegan harus berisi semua potongan, tepat sekali sesuai urutan cerita.")
        for group in scenes:
            cast = {cid for sid in group for cid in dispatch[sid]["characters"]}
            if len(cast) > 1:
                for sid in group:
                    shot = dispatch[sid]
                    if "native_dialogue" in shot:
                        shot["framing"] = SPEAKER_CLOSEUP
                        generated[shot["prompt"]] += "During the line, frame only the speaker's face in close-up.\n"
        notes = review.get("boards")
        if not isinstance(notes, dict) or notes.keys() != dispatch.keys():
            self.fail("Lengkapi pemeriksaan papan untuk setiap potongan adegan.")
        opening_shots(scenes, dispatch, self.fail)
        brief = self.affiliate_brief(self.project)
        self.sections.append(f"<h2>{escape(brief['product'])}</h2><p>Foto pembanding</p>"
                             + self.product_figures(brief))
        self.sections.append(f"<p>Format: {escape(brief['orientation'])} Full HD. "
                             f"Bahasa: {escape(brief['language'] if brief['language'] != 'NONE' else 'tanpa ucapan')}.</p>"
                             f"<p>Penanda affiliate: {escape(brief['disclosure'])}. "
                             f"Ajakan: {escape(brief['cta'] if brief['cta'] != 'NONE' else 'tanpa ajakan')}.</p>")
        for claim in brief["claims"]:
            self.sections.append(f"<p>{escape(claim['text'])} — Sumber: {escape(claim['source'])}</p>")
        music = brief.get("music")
        if music and music["origin"] == "NATIVE_GENERATED":
            self.sections.append(f'<p>Musik orisinal native · {escape(music["generator"])} · {escape(music["job_ref"])}</p>')
        elif music:
            self.sections.append(f'<p>Musik pengganti · {escape(music["license"])} · {escape(music["source"])}</p>')
        product_checks = self.product_notes(review, "product_boards", expected)
        self.videoboard(timeline, scenes, dialogue, chars, review, brief, dispatch)
        self.sections.append("<h2>Perbandingan per adegan</h2>")
        self.parts["PROJECT_CONFIG.json"] = self.digest(self.project / "PROJECT_CONFIG.json")
        self.parts["papan-adegan"] = {"scenes": scenes, "notes": notes, "render": generated}
        for folder in ("00_BRIEF", "02_STORYBOARD", "03_PROMPTS", "04_DIALOGUE", "05_CONTINUITY"):
            for path in sorted((self.project / folder).rglob("*")):
                if path.is_file() and OUTPUT not in path.relative_to(self.project).as_posix():
                    self.parts[path.relative_to(self.project).as_posix()] = self.digest(path)

        for number, group in enumerate(scenes, 1):
            self.sections.append(f"<h2>Adegan {number}</h2>")
            for index, sid in enumerate(group, 1):
                shot = dispatch[sid]
                visible = shot["characters"]
                checks = notes[sid]
                if (not isinstance(checks, dict) or checks.keys() != visible.keys()
                        or any(not observed(note, ("face", "wardrobe", "position")) for note in checks.values())):
                    self.fail(f"Adegan {number}, gambar {index}: catat ciri yang terlihat untuk setiap karakter.")
                cue = shot.get("native_dialogue")
                if shot.get("framing") == SPEAKER_CLOSEUP and checks[cue["speaker_id"]].get("speaker_closeup") is not True:
                    self.fail(f"{sid}: periksa close-up tunggal pembicara pada papan dan gambar pembuka.")
                board = self.image_in(self.project / "02_STORYBOARD/IMAGES", sid)
                figures = self.asset(board.relative_to(self.project).as_posix(), "Papan adegan")
                figures += self.asset(shot["start_frame"]["path"], "Gambar pembuka video")
                self.sections.append(f"<h3>Gambar {index}</h3><div class='gallery'>{figures}</div>")
                for cid, note in checks.items():
                    char = chars[cid]
                    name = char["name"]
                    figures = self.asset(char["master_image"], f"Potret utama {name}")
                    figures += self.asset(char["character_sheet"], f"Lembar karakter {name}")
                    role = visible[cid]
                    self.sections.append(f'<h4>{escape(name)}</h4>{observations(note)}'
                                         f'<p>Posisi: {escape(role["screen_position"])}. '
                                         f'Pakaian: {escape(role["wardrobe"])}.</p><div class="gallery">{figures}</div>')
                self.sections.append(f"<p>Produk: {escape(product_checks[sid]['note'])}</p>")
                if not visible:
                    self.sections.append("<p>Adegan ini tidak menampilkan karakter.</p>")
        names = {cid: char["name"] for cid, char in chars.items()}
        return scenes, dispatch, generated, dialogue, review, names, self.finalize("boards")

    def muse_evidence(self, sid, shot, review, *, probe):
        evidence = review.get("muse_renders")
        record = evidence.get(sid) if isinstance(evidence, dict) else None
        if (not isinstance(record, dict) or record.get("generator") != shot["generator"]
                or record.get("image_sha256") != shot["start_frame"]["sha256"]
                or not all(record.get(key) is True for key in
                           ("native_image_to_video", "motion_verified", "music_absent"))
                or not all(filled(record.get(key)) for key in ("job_ref", "source_sha256"))):
            self.fail(f"{sid}: lengkapi bukti native dari gambar pembuka yang disetujui di muse_renders.")
        cue = shot.get("native_dialogue") or shot.get("native_narration")
        if "native_dialogue" in shot:
            checks = ("speaker_visible", "lip_sync", "mouth_still_outside_dialogue")
            if shot["framing"] == SPEAKER_CLOSEUP:
                checks += ("speaker_closeup",)
        else:
            checks = ("narrator_offscreen", "indonesian_narration", "professional_voice")
        if cue and (record.get("audio_source") != "NATIVE_ORIGINAL"
                or record.get("speaker_id") != cue["speaker_id"]
                or not filled(record.get("heard_text"))
                or not all(record.get(key) is True for key in checks)
                or re.findall(r"[^\W_]+", record["heard_text"].casefold()) !=
                   re.findall(r"[^\W_]+", cue["text"].casefold())):
            self.fail(f"{sid}: lengkapi bukti native dan observasi ucapan yang benar di muse_renders.")
        raw = f"{MUSE_RAW}/{sid}.mp4"
        path = self.safe_rel(self.project, raw)
        if not path.is_file():
            self.fail(f"{sid}: bukti Muse mentah belum ada di {raw}.")
        self.parts[raw] = self.digest(path)
        if self.parts[raw] != record["source_sha256"]:
            self.fail(f"{sid}: SHA256 klip Muse asli berbeda dari catatan.")
        if probe:
            duration, tracks, size = self.video_info(path)
            if ("video" not in tracks or (cue and "audio" not in tracks)
                    or duration + 0.001 < shot["duration_seconds"]):
                self.fail(f"{sid}: klip native harus mencakup durasi potongan dan audio asli jika ada ucapan.")
            width, height = map(int, size.split("x"))
            target_w, target_h = map(int, shot["affiliate"]["size"].split("x"))
            if not width or not height or abs(width * target_h / (height * target_w) - 1) > 0.02:
                self.fail(f"{sid}: orientasi klip native tidak sesuai brief.")
            frames = self.media(["ffmpeg", "-v", "error", "-i", str(path), "-map", "0:v:0",
                                 "-vf", "fps=6,scale=32:32,format=gray", "-frames:v", "48",
                                 "-f", "rawvideo", "-threads", "1", "-"])
            samples = {frames[i:i + 1024] for i in range(0, len(frames), 1024)}
            if len(samples) < 2:
                self.fail(f"{sid}: gambar diam terdeteksi. Gunakan video yang bergerak dari job native.")
            if cue and not self.speech_audible(path, cue["start_seconds"], cue["end_seconds"]):
                self.fail(f"{sid}: ucapan tidak terdengar pada jendela dialog sumber native.")
        self.parts[f"muse:{sid}"] = record
        heard = f' · Terdengar: {escape(record["heard_text"])}' if cue else ""
        self.sections.append(f'<p>{escape(sid)} · {escape(shot["generator"])} · '
                             f'{escape(record["job_ref"])}{heard}</p>')
        if probe:
            return path, shot["duration_seconds"], "audio" in tracks

    def verify_muse(self, dispatch, review):
        self.native_inputs(dispatch, review, dispatch)
        return {"checked": list(dispatch), "scope": "NATIVE_SOURCE_AND_RECORDED_OBSERVATIONS"}

    def native_inputs(self, dispatch, review, shots):
        inputs = [self.muse_evidence(sid, dispatch[sid], review, probe=True) for sid in shots]
        if len({self.parts[f"{MUSE_RAW}/{sid}.mp4"] for sid in shots}) != len(inputs):
            self.fail("Gunakan hasil native yang berbeda untuk setiap potongan. Ada klip yang dipakai ulang.")
        return inputs

    def preview_fingerprint(self, board_result):
        scenes, dispatch, _, _, review, _, board_code = board_result
        shots = opening_shots(scenes, dispatch, self.fail)
        for sid in shots:
            self.muse_evidence(sid, dispatch[sid], review, probe=False)
        return sha_bytes(json.dumps({
            "boards": board_code,
            "sources": [self.parts[f"muse:{sid}"] for sid in shots],
        }, sort_keys=True).encode())

    def assemble(self, dispatch, review, shots, target, brief):
        inputs = self.native_inputs(dispatch, review, shots)
        target.parent.mkdir(parents=True, exist_ok=True)
        music = self.safe_rel(self.project, brief["music"]["path"]) if brief.get("music") else None
        fps = self.read_config(self.project)["fps_target"]
        assemble_native(inputs, target, SIZES[brief["orientation"]], fps, music, self.media)

    def build_preview(self, board_result):
        scenes, dispatch, _, _, review, _, _ = board_result
        shots = opening_shots(scenes, dispatch, self.fail)
        brief = self.affiliate_brief(self.project)
        target = self.safe_rel(self.project, CLIP)
        fingerprint = self.preview_fingerprint(board_result)
        self.assemble(dispatch, review, shots, target, brief)
        duration, _, _ = self.video_info(target)
        if duration < MIN_SAMPLE or fingerprint != self.preview_fingerprint(board_result):
            self.fail("Contoh perlu minimal 5 detik dan sumber yang stabil.")
        receipt = self.state("first-video", "native")
        receipt.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=receipt.parent, mode="w", delete=False) as file:
            file.write(f"{fingerprint} {self.digest(target)}\n")
        Path(file.name).replace(receipt)
        return {"video": str(target), "duration_seconds": duration, "shots": shots,
                "status": "REVIEW_REQUIRED"}

    def finish_video(self, board_result, *, professional_only=False):
        brief = self.affiliate_brief(self.project)
        professional = brief["style"] == "professional"
        if professional_only and not professional:
            self.fail("finish-pro hanya berlaku untuk iklan profesional.")
        self.require("first-video", self.video(board_result, collect_samples=False))
        _, dispatch, _, _, review, _, _ = board_result
        size = SIZES[brief["orientation"]]
        planned = sum(shot["duration_seconds"] for shot in dispatch.values())
        last = next(reversed(dispatch.values()))
        cta = last.get("professional", {}).get("cta")
        start = planned - last["duration_seconds"] + cta["start_seconds"] if cta else None
        output = self.safe_rel(self.project, PRO_MASTER if professional else UGC_MASTER)
        with tempfile.TemporaryDirectory(dir=output.parent) as work:
            base = Path(work) / "base.mp4"
            finished = Path(work) / "finished.mp4"
            self.assemble(dispatch, review, dispatch, base, brief)
            finish_master(base, finished, cta=cta, start=start, brief=brief,
                          size=tuple(map(int, size.split("x"))), media=self.media, fail=self.fail)
            duration, tracks, rendered_size = self.video_info(finished)
            if ("video" not in tracks or abs(duration - planned) > 0.25 or rendered_size != size
                    or self.affiliate_brief(self.project) != brief):
                self.fail("Master akhir atau sumber berubah saat diproses.")
            for sid, shot in dispatch.items():
                self.muse_evidence(sid, shot, review, probe=False)
            finished.replace(output)
        return {"video": str(output), "sha256": self.digest(output), "cta_start_seconds": start,
                "status": "REVIEW_REQUIRED"}

    def video_info(self, clip):
        data = self.media(["ffprobe", "-v", "error", "-show_entries",
                           "format=duration:stream=codec_type,width,height,duration", "-of", "json", str(clip)])
        try:
            metadata = json.loads(data)
            duration = float(metadata["format"]["duration"])
            tracks = {row["codec_type"] for row in metadata["streams"]}
            video = next((row for row in metadata["streams"] if row["codec_type"] == "video"), {})
            if video.get("duration") not in (None, "N/A"):
                duration = min(duration, float(video["duration"]))
            if not math.isfinite(duration):
                raise ValueError("invalid duration")
            return duration, tracks, f'{video.get("width")}x{video.get("height")}'
        except (KeyError, TypeError, ValueError):
            self.fail(f"Video {clip.name} belum dapat dibaca.")

    def video(self, board_result, *, collect_samples):
        scenes, dispatch, generated, dialogue, review, names, board_code = board_result
        first = opening_shots(scenes, dispatch, self.fail)
        notes = review.get("first_video")
        if not isinstance(notes, dict) or notes.keys() != set(first):
            self.fail("Video Adegan 1 memerlukan catatan pemeriksaan tiap potongan.")
        clip = self.safe_rel(self.project, CLIP)
        if not clip.is_file():
            self.fail("Video contoh pembuka belum tersedia. Jalankan build-preview.")
        if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
            self.fail("Pemeriksaan video memerlukan FFmpeg dan ffprobe.")
        self.assets.clear()
        self.sections.clear()
        self.parts = {"papan": board_code, "pemeriksaan-video": notes}
        brief = self.affiliate_brief(self.project)
        product_checks = self.product_notes(review, "product_first_video", first)
        self.sections.append(self.asset(CLIP, "Video contoh pembuka", "video"))
        self.sections.append(self.product_figures(brief))
        duration, tracks, size = self.video_info(clip)
        planned = sum(dispatch[sid]["duration_seconds"] for sid in first)
        has_dialogue = any(line["scene_id"].strip() in first for line in dialogue)
        if ("video" not in tracks or duration < MIN_SAMPLE or abs(duration - planned) > 0.25
                or (has_dialogue and "audio" not in tracks)):
            self.fail("Video Adegan 1 harus sesuai durasi dan memiliki suara jika ada dialog.")

        if size != SIZES[brief["orientation"]]:
            self.fail(f"Video Adegan 1 harus Full HD {SIZES[brief['orientation']]} sesuai pilihan Owner.")
        receipt = self.state("first-video", "native")
        if not receipt.is_file():
            self.fail("Gunakan build-preview untuk merakit contoh dari klip native.")
        fingerprint = self.preview_fingerprint(board_result)
        if receipt.read_text(encoding="utf-8").strip() != f"{fingerprint} {self.parts[CLIP]}":
            self.fail("Video contoh atau sumber berubah. Jalankan build-preview kembali.")
        if brief["style"] == "professional":
            quality = review.get("professional_first_video")
            fields = ("lighting", "framing", "pacing", "audio")
            if not observed(quality, fields):
                self.fail("Catat hasil pemeriksaan iklan profesional untuk cahaya, framing, ritme dan audio.")
            self.parts["professional_first_video"] = quality
            self.sections.append("<h2>Kualitas iklan profesional</h2>" + "".join(
                f"<p>{label}: {escape(quality[key])}</p>"
                for key, label in zip(fields, ("Cahaya", "Framing", "Ritme", "Audio"))))
        offset = 0.0
        for i, sid in enumerate(first, 1):
            shot = dispatch[sid]
            shot_duration = shot["duration_seconds"]
            visible = shot["characters"]
            note = notes[sid]
            if (not isinstance(note, dict) or not all(filled(note.get(key)) for key in ("storyboard", "mouth"))
                    or not isinstance(note.get("characters"), dict) or note["characters"].keys() != visible.keys()
                    or any(not observed(value, ("face", "wardrobe", "mouth")) for value in note["characters"].values())):
                self.fail(f"Video Adegan 1, gambar {i}: lengkapi pemeriksaan wajah, pakaian, papan dan mulut.")
            board = self.image_in(self.project / "02_STORYBOARD/IMAGES", sid)
            figures = self.asset(board.relative_to(self.project).as_posix(), "Papan yang disetujui")
            figures += self.asset(shot["start_frame"]["path"], "Gambar pembuka yang disetujui")
            for cid, char in visible.items():
                name = char["name"]
                figures += self.asset(char["face_master"]["path"], f"Potret utama {name}")
                figures += self.asset(char["costume_sheet"]["path"], f"Lembar karakter {name}")
            self.sections.append(f"<h3>Gambar {i}</h3><div class='gallery'>{figures}</div>"
                                 f'<p>Papan adegan: {escape(note["storyboard"])}</p>'
                                 f'<p>Mulut dan dialog: {escape(note["mouth"])}</p>')
            self.sections.append(f"<p>Produk dalam video: {escape(product_checks[sid]['note'])}</p>")
            for cid, text in note["characters"].items():
                self.sections.append(f'<h4>{escape(visible[cid]["name"])}</h4>{observations(text)}')
            margin = min(0.12, shot_duration / 4)
            points = {offset + margin, offset + shot_duration / 2, offset + shot_duration - margin}
            for line in dialogue:
                if line["scene_id"].strip() != sid:
                    continue
                start, end = float(line["start_seconds"]), float(line["end_seconds"])
                name = names.get(line["speaker_id"].strip(), "Narator di luar gambar")
                if collect_samples and not self.speech_audible(clip, start, end):
                    self.fail(f"Video contoh: suara tidak terdengar pada bagian dialog {name}.")
                fmt = lambda t: f"{t:.2f}".replace(".", ",")
                self.sections.append(f'<p>{fmt(start)}–{fmt(end)} detik, {escape(name)}: '
                                     f'{escape(line["exact_dialogue"])}</p>')
                points.update([max(offset, start - margin), (start + end) / 2,
                               min(offset + shot_duration - margin, end + margin)])
            if collect_samples:
                figures = []
                for when in sorted(points):
                    when = min(when, max(0, duration - 0.08))
                    frame = self.media(["ffmpeg", "-v", "error", "-ss", f"{when:.5f}", "-i", str(clip),
                                        "-map", "0:v:0", "-frames:v", "1", "-vf", "scale=960:-2",
                                        "-f", "image2pipe", "-vcodec", "mjpeg", "-threads", "1", "-"])
                    if not frame.startswith(b"\xff\xd8\xff"):
                        self.fail(f"Gambar video pada detik {when:.2f} tidak dapat diperiksa.")
                    path = f"Gambar dan Video/{sha_bytes(frame)}.jpg"
                    self.assets[path] = frame
                    label = f"{when:.2f}".replace(".", ",") + " detik"
                    figures.append(asset_link(path, label))
                self.sections.append("<div class='gallery'>" + "".join(figures) + "</div>")
            offset += shot_duration
        # Samples are reproducible derivatives of the bound clip. Approval binds
        # source bytes and observations so it doesn't require another extraction.
        saved_sections = self.sections
        self.sections = []
        code = self.finalize("first-video")
        self.sections = saved_sections
        return code

    def speech_audible(self, clip, start, end):
        audio = self.media(["ffmpeg", "-hide_banner", "-ss", str(start), "-i", str(clip),
                            "-t", str(end - start), "-vn", "-af", "volumedetect",
                            "-f", "null", "-"], audio_log=True)
        peak = re.search(rb"max_volume:\s*(-?\d+(?:\.\d+)?) dB", audio)
        return bool(peak and float(peak[1]) >= -55)

    def media(self, command, *, audio_log=False, timeout=30):
        try:
            result = subprocess.run(command, check=True, capture_output=True, timeout=timeout)
            return result.stderr if audio_log else result.stdout
        except (OSError, subprocess.SubprocessError):
            self.fail("Media tidak dapat dibaca, diekstrak atau diproses.")

    def packet(self, stage, out):
        if out.suffix.lower() != ".zip" or out == self.project or self.project in out.parents:
            self.fail("Simpan paket penilaian sebagai ZIP di luar folder proyek.")
        body = "".join(self.sections)
        page = f"""<!doctype html><html lang="id"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{STAGES[stage]}</title><style>
body{{max-width:1100px;margin:2rem auto;padding:0 1rem;font:16px/1.55 system-ui;color:#222}}
h1,h2,h3{{line-height:1.2}}.gallery{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,220px),1fr));gap:1rem}}
figure{{margin:0 0 1rem}}img,video{{width:100%;height:auto;max-height:660px;object-fit:contain}}
.board-grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,230px),1fr));gap:1rem}}
.board-card{{border:1px solid #ded8ce;border-radius:12px;padding:.8rem;background:#f9f6f0}}
.board-card strong{{background:#302c2a;color:#fff;border-radius:10px;padding:.15rem .55rem}}
.board-card p{{margin:.35rem 0}}.board-card img{{height:240px;object-fit:contain}}
figcaption{{padding:.35rem 0}}code{{overflow-wrap:anywhere}}section{{background:#f4efe6;padding:1rem}}
</style><main><h1>{STAGES[stage]}</h1>
<section><p>Buka gambar untuk melihat ukuran penuh. Bandingkan wajah, pakaian dan posisi.
Untuk video, putar dengan suara dan perhatikan mulut orang yang sedang diam.</p>
<p>Balas dengan “Setuju” atau sebutkan bagian yang perlu diperbaiki.</p>
<details><summary>Rincian penilaian</summary><code>{self.code}</code></details></section>{body}</main></html>"""
        out.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out.parent) as work:
            temp = Path(work) / "penilaian.zip"
            with zipfile.ZipFile(temp, "w", zipfile.ZIP_DEFLATED) as archive:
                archive.writestr(HTML, page)
                for name, value in self.assets.items():
                    if isinstance(value, bytes):
                        archive.writestr(name, value)
                    else:
                        if self.digest(value) != Path(name).stem:
                            self.fail("Gambar atau video berubah saat paket dibuat.")
                        archive.write(value, name)
            temp.replace(out)


def add_commands(sub, **api):
    def handle(args):
        project = Path(args.project).expanduser().resolve()
        run = Review(project, api)
        command = args.command
        if command in {"sheet-plan", "sheet-build"}:
            brief = run.affiliate_brief(project)
            if args.character not in brief["cast"]:
                run.fail("Pilih karakter yang sudah disepakati Owner. Video tanpa karakter tidak perlu lembar.")
            if command == "sheet-build":
                result = build_sheet(project, args.character, args.palette, args.replace,
                                     **{key: api[key] for key in ("load_csv", "safe_rel", "digest", "fail")})
            else:
                _, rows = api["load_csv"](project / REGISTER)
                row = next((row for row in rows if row.get("character_id") == args.character), None)
                if not row:
                    api["fail"]("Karakter belum terdaftar.")
                result = character_plan(args.character, row,
                                        selected_panels(project, args.character, api["fail"]))
                result["product_references"] = brief["references"]
                if brief["mode"] == "worn" and args.character == brief["cast"][0]:
                    for panel in result["panels"]:
                        panel["prompt"] += (f" Kenakan {brief['product']} dari foto asli. "
                                            f"Pertahankan {brief['visual_facts']}.")
                elif brief["mode"] != "worn":
                    for panel in result["panels"]:
                        panel["prompt"] += " Produk ulasan tidak menjadi pakaian atau aksesori karakter."
        else:
            stage = getattr(args, "stage", "next-video")
            _, code = run.characters()
            if stage != "characters":
                run.require("characters", code)
                board_result = run.boards(code)
                code = board_result[-1]
            if stage not in {"characters", "boards"}:
                run.require("boards", code)
                if command in {"finish-pro", "finish-video"}:
                    result = run.finish_video(board_result, professional_only=command == "finish-pro")
                elif command == "build-preview":
                    result = run.build_preview(board_result)
                elif command in {"verify-muse", "verify-native"}:
                    _, dispatch, _, _, review, _, _ = board_result
                    result = run.verify_muse(dispatch, review)
                elif stage == "first-video":
                    code = run.video(board_result, collect_samples=command == "owner-review")
                else:
                    scenes, dispatch, prompts, *_ = board_result
                    opening = opening_shots(scenes, dispatch, run.fail)
                    if args.preview or not (project / CLIP).is_file():
                        allowed = opening
                    else:
                        if not run.state("first-video", "approved").is_file():
                            run.fail("Video contoh pembuka perlu ditunjukkan dan disetujui Owner sebelum lanjut.")
                        code = run.video(board_result, collect_samples=False)
                        run.require("first-video", code)
                        allowed = list(dispatch)[len(opening):]
                    if allowed and not args.native_ready:
                        run.fail("Render ditahan. Setelah memastikan generator native image-to-video tersedia, "
                                 "jalankan ulang dengan --native-ready atau --muse-native-ready.")
                    result = {"allowed": allowed,
                              "sample_seconds": sum(dispatch[sid]["duration_seconds"] for sid in opening),
                              "shots": [
                        {"scene": next(i for i, group in enumerate(scenes, 1) if sid in group),
                         "input": dispatch[sid], "prompt_text": prompts[dispatch[sid]["prompt"]]}
                        for sid in allowed]}
            if command == "owner-review":
                out = Path(args.out).expanduser().resolve()
                run.packet(stage, out)
                issued = run.state(stage, "shown")
                issued.parent.mkdir(parents=True, exist_ok=True)
                issued.write_text(code + "\n", encoding="utf-8")
                result = {"code": code, "review": str(out)}
                if stage == "boards":
                    result["owner_image_in_zip"] = "VIDEOBOARD.png"
                    result["scene_images_in_zip"] = sorted(name for name in run.assets if name.startswith("STORYBOARD-ADEGAN-"))
            if command == "owner-approve":
                issued = run.state(stage, "shown")
                if args.code != code or not issued.is_file() or issued.read_text(encoding="utf-8").strip() != code:
                    run.fail("Kode penilaian tidak cocok atau paket belum dibuat untuk versi ini.")
                run.state(stage, "approved").write_text(code + "\n", encoding="utf-8")
                result = {"approved": STAGES[stage]}
        print(json.dumps(result, ensure_ascii=False, indent=2))

    for command, description in (
        ("sheet-plan", "buat arahan untuk gambar lembar karakter"),
        ("sheet-build", "rakit lembar karakter dari seluruh gambar wajib"),
        ("owner-review", "buat paket visual untuk diperiksa Owner"),
        ("owner-approve", "catat keputusan Owner untuk paket yang ditunjukkan"),
        ("next-video", "periksa video mana yang boleh dikerjakan"),
        ("build-preview", "rakit contoh pembuka dari potongan native yang disetujui untuk render"),
        ("verify-native", "periksa sumber dan catatan seluruh potongan native"),
        ("verify-muse", "alias verify-native"),
        ("finish-video", "rakit master akhir dari sumber native"),
        ("finish-pro", "rakit master iklan profesional dan CTA"),
    ):
        parser = sub.add_parser(command, help=description)
        parser.add_argument("--project", required=True)
        parser.set_defaults(func=handle)
        if command.startswith("sheet-"):
            parser.add_argument("character")
        if command == "sheet-build":
            parser.add_argument("--palette", nargs="+", required=True)
            parser.add_argument("--replace", action="store_true")
        if command == "next-video":
            parser.add_argument("--native-ready", "--muse-native-ready", action="store_true",
                                help="konfirmasi generator native image-to-video tersedia di sesi aktif")
            parser.add_argument("--preview", action="store_true", help="keluarkan ulang hanya potongan pembuka")
        if command.startswith("owner-"):
            parser.add_argument("stage", choices=STAGES)
        if command == "owner-review":
            parser.add_argument("--out", required=True)
        if command == "owner-approve":
            parser.add_argument("--code", required=True)
