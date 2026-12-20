import csv
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

KIT = Path(__file__).resolve().parents[1]
ENGINE = KIT / "ENGINE/sajagat.py"
PHOTO = next((KIT / "EXAMPLES/TIMUN_MAS/TIER0").glob("*FACE*.jpg"))


class AffiliateFlow(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.project = self.root / "AFF"
        self.run_cli("init", "--project-id", "AFF", "--title", "Gelas uji",
                     "--duration", "6", "--root", self.root)

    def run_cli(self, *args, status=0):
        result = subprocess.run([sys.executable, str(ENGINE), *map(str, args)], capture_output=True, text=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result.stdout + result.stderr

    def call(self, command, *args, **kwargs):
        return self.run_cli(command, "--project", self.project, *args, **kwargs)

    def write(self, path, data):
        path = self.project / path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")

    def rows(self, path, rows):
        path = self.project / path
        with path.open() as stream:
            fields = next(csv.reader(stream))
        with path.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=fields)
            writer.writeheader()
            writer.writerows(rows)

    def brief(self, **overrides):
        path = self.project / "00_BRIEF/PRODUCT/GELAS.jpg"
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(PHOTO, path)
        record = dict(product="Gelas uji", category="gelas", platform="TikTok",
                      mode="product_only", cast=[], orientation="portrait",
                      speech="silent", language="NONE", style="ugc",
                      target="Pembeli gelas", angle="Perlihatkan tekstur dan bentuk",
                      visual_facts="Badan bening dan pegangan melengkung",
                      claims=[], cta="Lihat rincian produk", disclosure="Konten affiliate",
                      references=[dict(path="00_BRIEF/PRODUCT/GELAS.jpg",
                                       sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                                       label="Foto asli")])
        record.update(overrides)
        self.write("00_BRIEF/AFFILIATE_BRIEF.json", json.dumps(record))
        return record

    def build_project(self, single_panel=False, first_seconds=4):
        self.write("00_BRIEF/CREATIVE_BRIEF.md", "Rancangan untuk menampilkan detail permukaan dan bentuk produk.")
        self.write("00_BRIEF/SCRIPT.md", "Produk berputar perlahan di atas meja, lalu kamera menunjukkan pegangan.")
        from PIL import Image

        panels = [("SC001", 0, first_seconds, "Bentuk gelas"), ("SC002", first_seconds, 6, "Detail pegangan")]
        if single_panel:
            panels = [("SC001", 0, 6, "Bentuk gelas")]
        self.rows("02_STORYBOARD/SCENE_TIMELINE.csv", [
            dict(scene_id=sid, timeline_in_seconds=start, timeline_out_seconds=end,
                 duration_seconds=end - start, story_beat=beat)
            for sid, start, end, beat in panels
        ])
        self.call("scaffold-scenes")
        for sid, _, _, beat in panels:
            self.write(f"02_STORYBOARD/SCENES/{sid}.md", f"Kamera tetap diam saat memperlihatkan {beat} dari dekat.")
            # Real raster tiles with distinguishable colors for the output test.
            color = "#cc4422" if sid == "SC001" else "#2255cc"
            Image.new("RGB", (240, 320), color).save(self.project / f"02_STORYBOARD/IMAGES/{sid}.jpg")
        self.call("scaffold-prompts")
        plan = {}
        for sid, _, _, beat in panels:
            frame = f"03_PROMPTS/START_FRAMES/{sid}.jpg"
            shutil.copyfile(PHOTO, self.project / frame)
            plan[sid] = dict(start_frame=frame, sha256=hashlib.sha256((self.project / frame).read_bytes()).hexdigest(),
                             cast={}, audio_mode="SILENT", visual_direction=f"Kamera memperlihatkan {beat}.")
            self.write(f"03_PROMPTS/SCENES/{sid}.txt", f"Kamera diam, memperlihatkan {beat} tanpa orang terlihat.")
        self.write("03_PROMPTS/RENDER_PLAN.json", json.dumps(plan))
        if not single_panel:
            self.write("03_PROMPTS/TRANSITIONS/SC001_TO_SC002.txt", "Pindah dari gambar penuh ke detail pegangan gelas.")
        self.rows("05_CONTINUITY/CONTINUITY_LEDGER.csv", [
            dict(scene_id=sid, visible_character_ids="NONE", start_state="meja",
                 end_state="putar", next_scene_inherits="tidak ada")
            for sid in plan
        ])
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps({
            "scene_panels": {"1": self.scene_tiles(1)},
            "scenes": [list(plan)], "boards": {sid: {} for sid in plan},
            "videoboard": {sid: {"camera": "Kamera diam", "overlay": "Lihat gagangnya",
                                 "audio": "Musik pelan"} for sid in plan},
            "product_boards": {sid: {"match": True, "note": "Bentuk badan diperiksa."} for sid in plan},
            "product_first_video": {sid: {"match": True, "note": "Bentuk produk diperiksa."} for sid in plan},
            "first_video": {sid: {"storyboard": "Sesuai urutan.", "mouth": "Tanpa suara.", "characters": {}}
                            for sid in plan}
        }))

    def scene_tiles(self, number):
        from PIL import Image
        rows = []
        for index in range(1, 7):
            rel = f"02_STORYBOARD/PANELS/A{number}-{index}.png"
            path = self.project / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGB", (240, 320), ((44 * index) % 256, 40 * number, 255 - 38 * index)).save(path)
            rows.append(dict(path=rel, note=f"Gerak panel {index}."))
        return rows

    def native_fixture(self, review, *, orientation="portrait", audio=False, static=False, generator="MUSE_VIDEO"):
        plan = json.loads((self.project / "03_PROMPTS/RENDER_PLAN.json").read_text())
        evidence = {}
        for i, (sid, shot) in enumerate(plan.items()):
            raw = self.project / "07_VIDEO/MUSE_RAW" / f"{sid}.mp4"
            raw.parent.mkdir(parents=True, exist_ok=True)
            size = "270x480" if orientation == "portrait" else "480x270"
            source = (f"color=blue:s={size}:r=12" if static else
                      f"testsrc2=s={size}:r=12,hue=h={i * 60}")
            args = ["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", source]
            if audio:
                args += ["-f", "lavfi", "-i", "sine=frequency=440", "-c:a", "aac"]
            subprocess.run([*args, "-t", "6", "-c:v", "libx264", "-threads", "1",
                            "-preset", "ultrafast", str(raw)], check=True)
            evidence[sid] = dict(generator=generator, job_ref=f"synthetic-fixture-{sid}",
                                 source_sha256=hashlib.sha256(raw.read_bytes()).hexdigest(),
                                 image_sha256=shot["sha256"], native_image_to_video=True,
                                 motion_verified=True, music_absent=True)
        review["muse_renders"] = evidence
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(review))
        return evidence

    def approve(self, stage):
        out = self.root / "review.zip"
        result = json.loads(self.call("owner-review", stage, "--out", out))
        self.call("owner-approve", stage, "--code", result["code"])
        return out

    def test_questions_for_missing_owner_choices(self):
        result = self.call("affiliate-check", status=2)
        self.assertIn("portrait", result)
        self.assertIn("narasi", result)
        self.assertIn("Bahasa", result)
        self.assertIn("profesional", result)

    def test_worn_and_held_need_cast(self):
        self.brief(mode="worn")
        self.assertIn("karakter", self.call("affiliate-check", status=2))
        self.brief(mode="held_review")
        self.assertIn("karakter", self.call("affiliate-check", status=2))

    def test_narration_defaults_to_indonesian(self):
        self.brief(speech="narration")
        self.call("affiliate-check")

    def test_product_only_owner_flow_and_source_mutation(self):
        self.brief()
        self.build_project()
        self.assertIn("disetujui", self.call("next-video", status=2).lower())
        product = self.approve("characters")
        with zipfile.ZipFile(product) as archive:
            page = archive.read("Buka Penilaian.html").decode()
            self.assertIn("Foto asli", page)
        self.approve("boards")
        next_video = json.loads(self.call("next-video", "--native-ready"))
        self.assertEqual(next_video["allowed"], ["SC001", "SC002"])
        shot = next_video["shots"][0]
        self.assertIn("Gelas uji", shot["prompt_text"])
        self.assertEqual(shot["input"]["affiliate"]["size"], "1080x1920")
        self.assertEqual(shot["input"]["affiliate"]["references"][0]["label"], "Foto asli")
        path = self.project / "00_BRIEF/PRODUCT/GELAS.jpg"
        path.write_bytes(path.read_bytes() + b"changed")
        self.assertIn("foto", self.call("next-video", status=2).lower())

    def test_videoboard_approved_before_render(self):
        self.brief()
        self.build_project()
        self.approve("characters")
        path = self.project / "06_HANDOFF/PENILAIAN.json"
        record = json.loads(path.read_text())
        cards = record.pop("videoboard")
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(record))
        self.assertIn("videoboard", self.call("owner-review", "boards", "--out", self.root / "review.zip", status=2))
        record["videoboard"] = cards
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(record))
        with zipfile.ZipFile(self.approve("boards")) as archive:
            from io import BytesIO
            from PIL import Image
            png = archive.read("STORYBOARD-ADEGAN-01.png")
            with Image.open(BytesIO(png)) as composite:
                self.assertEqual(composite.format, "PNG")
                colors = composite.getcolors(maxcolors=100000)
                self.assertTrue(any(n > 1000 and r > b * 2 for n, (r, g, b) in colors))
                self.assertTrue(any(n > 1000 and b > r * 2 for n, (r, g, b) in colors))
            page = archive.read("Buka Penilaian.html").decode()
            self.assertIn('src="VIDEOBOARD.png"', page)
            for text in ("Videoboard", "0–4 detik", "Lihat gagangnya", "Musik pelan", "Kamera diam"):
                self.assertIn(text, page)
        cards["SC001"]["overlay"] = "Versi tulisan lain"
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(record))
        self.assertIn("disetujui", self.call("next-video", status=2))

    def test_one_shot_can_use_a_six_panel_scene(self):
        self.brief()
        self.build_project(single_panel=True)
        self.approve("characters")
        out = self.root / "boards.zip"
        result = json.loads(self.call("owner-review", "boards", "--out", out))
        self.assertEqual(result["scene_images_in_zip"], ["STORYBOARD-ADEGAN-01.png"])
        record = json.loads((self.project / "06_HANDOFF/PENILAIAN.json").read_text())
        record["scene_panels"]["1"].pop()
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(record))
        self.assertIn("enam", self.call("owner-review", "boards", "--out", out, status=2))

    def test_worn_sheet_includes_product_but_held_sheet_does_not_wear_it(self):
        for mode in ("worn", "held_review"):
            self.brief(mode=mode, cast=["CHAR_001"], product="Kemeja hijau", category="pakaian")
            self.rows("01_TIER0/CHARACTER_REGISTER.csv", [
                dict(character_id="CHAR_001", name="Asri", master_image="01_TIER0/MASTERS/ASRI.jpg",
                     wardrobe_lock="Baju netral", signature_traits="Alis lurus")
            ])
            result = json.loads(self.call("sheet-plan", "CHAR_001"))
            self.assertEqual([Path(item["path"]).stem for item in result["panels"]],
                             ["depan", "kiri", "kanan", "belakang",
                              "kepala-depan", "kepala-kiri", "kepala-kanan", "kepala-belakang"])
            for item in result["panels"][:4]:
                self.assertIn("puncak kepala sampai telapak kaki", item["prompt"])
            for item in result["panels"][4:]:
                self.assertIn("kepala dan leher", item["prompt"])
            self.write("01_TIER0/SHEET_PLAN.json", json.dumps({"CHAR_001": ["depan", "kiri", "aksesori-jam-tangan", "detail-bekas-luka", "ekspresi-tertawa"]}))
            optional = json.loads(self.call("sheet-plan", "CHAR_001"))
            self.assertEqual(len(optional["panels"]), 11)
            self.assertIn("jam tangan", optional["panels"][-3]["prompt"])
            self.assertIn("bekas luka", optional["panels"][-2]["prompt"])
            self.assertIn("tertawa", optional["panels"][-1]["label"])
            (self.project / "01_TIER0/SHEET_PLAN.json").unlink()
            self.assertEqual(result["product_references"][0]["label"], "Foto asli")
            panel = result["panels"][0]["prompt"]
            self.assertIn("Kenakan Kemeja hijau" if mode == "worn" else "tidak menjadi pakaian", panel)

    def test_ugc_narration_routes_native_without_character(self):
        self.brief(speech="narration", language="Bahasa Indonesia", orientation="landscape", style="ugc")
        self.build_project()
        self.rows("04_DIALOGUE/DIALOGUE_LEDGER.csv", [
            dict(scene_id="SC001", line_id="L1", speaker_id="NARRATOR", exact_dialogue="Perhatikan gagangnya.",
                 start_seconds=1, end_seconds=3, non_speaker_mouth_state="CLOSED",
                 complete_before_cut="TRUE", post_line_mouth_closed="TRUE")
        ])
        rel = "03_PROMPTS/RENDER_PLAN.json"
        plan = json.loads((self.project / rel).read_text())
        plan["SC001"]["audio_mode"] = "NATIVE_NARRATION"
        self.write(rel, json.dumps(plan))
        self.approve("characters")
        self.approve("boards")
        shot = json.loads(self.call("next-video", "--native-ready"))["shots"][0]
        self.assertIn("Perhatikan gagangnya.", shot["prompt_text"])
        self.assertIn("Bahasa Indonesia", shot["prompt_text"])
        self.assertEqual(shot["input"]["native_narration"]["text"], "Perhatikan gagangnya.")
        self.assertEqual(shot["input"]["affiliate"]["size"], "1920x1080")

    def muse_project(self, cast_size=1):
        from PIL import Image, ImageDraw

        self.brief()
        self.build_project()
        cast = [f"CHAR_{i:03}" for i in range(1, cast_size + 1)]
        self.brief(mode="demo", cast=cast, speech="on_camera", language="Bahasa Indonesia")
        register = []
        for number, cid in enumerate(cast):
            master = f"01_TIER0/MASTERS/{cid}.png"
            Image.new("RGB", (180, 240), ("#dcd3c9", "#805c40")[number]).save(self.project / master)
            register.append(dict(character_id=cid, name=("Asri", "Bela")[number],
                                 master_image=master, wardrobe_lock="Baju netral",
                                 signature_traits="Alis lurus", voice_profile="Suara Indonesia alami"))
        self.rows("01_TIER0/CHARACTER_REGISTER.csv", register)
        self.write("01_TIER0/CHARACTER_BIBLE.md", "Karakter sintetis untuk fixture pemeriksaan CLI.")
        for cid in cast:
            panels = json.loads(self.call("sheet-plan", cid))["panels"]
            for index, panel in enumerate(panels):
                path = self.project / panel["path"]
                path.parent.mkdir(parents=True, exist_ok=True)
                image = Image.new("RGB", (180, 240), "#888888")
                ImageDraw.Draw(image).text((20, 20), f"{cid} / {index}", fill="white")
                image.save(path)
            self.call("sheet-build", cid, "--palette", "#bbbbbb", "#aaaaaa", "#999999")
        self.call("scaffold-scenes")
        plan_path = "03_PROMPTS/RENDER_PLAN.json"
        review_path = "06_HANDOFF/PENILAIAN.json"
        plan = json.loads((self.project / plan_path).read_text())
        review = json.loads((self.project / review_path).read_text())
        for sid, cid in zip(plan, cast):
            plan[sid].update(audio_mode="NATIVE_SOLO", visual_direction="Wide shot, cut to audience.",
                             cast={cid: "menghadap kamera"})
            review["boards"][sid][cid] = dict(match=True, face="Wajah uji.", wardrobe="Pakaian uji.",
                                              position="Wajah sendiri.", speaker_closeup=True)
            review["first_video"][sid]["characters"][cid] = dict(
                match=True, face="Wajah uji.", wardrobe="Pakaian uji.", mouth="Observasi fixture.")
        self.write(plan_path, json.dumps(plan))
        self.write(review_path, json.dumps(review))
        self.rows("05_CONTINUITY/CONTINUITY_LEDGER.csv", [
            dict(scene_id=sid, visible_character_ids="|".join(shot["cast"]) or "NONE",
                 start_state="awal", end_state="akhir", next_scene_inherits="tetap")
            for sid, shot in plan.items()
        ])
        self.rows("04_DIALOGUE/DIALOGUE_LEDGER.csv", [
            dict(scene_id=sid, line_id=f"L{index + 1}", speaker_id=cid,
                 exact_dialogue=("Lihat gagangnya.", "Benar.")[index],
                 start_seconds=(1, 4.2)[index], end_seconds=(3, 5.2)[index],
                 non_speaker_mouth_state="CLOSED", complete_before_cut="TRUE", post_line_mouth_closed="TRUE")
            for index, (sid, cid) in enumerate(zip(plan, cast))
        ])
        self.approve("characters")
        return plan, review

    def test_two_character_sheets_are_separate_and_head_views_are_required(self):
        self.muse_project(cast_size=2)
        sheets = self.project / "01_TIER0/CHARACTER_SHEETS"
        self.assertEqual(sorted(p.name for p in sheets.glob("*.png")),
                         ["CHAR_001_SAJAGAT.png", "CHAR_002_SAJAGAT.png"])
        head = self.project / "01_TIER0/PANELS/CHAR_002/kepala-belakang.jpg"
        self.assertTrue(head.is_file())
        head.unlink()
        self.assertIn("kepala-belakang.jpg", self.call("owner-review", "characters",
                      "--out", self.root / "invalid.zip", status=2))
        self.assertIn("kepala-belakang", self.call("sheet-build", "CHAR_002", "--replace",
                      "--palette", "#bbbbbb", "#aaaaaa", "#999999", status=2))

    def test_muse_rejects_dialogue_in_post(self):
        plan, _ = self.muse_project()
        plan["SC001"]["audio_mode"] = "POST"
        self.write("03_PROMPTS/RENDER_PLAN.json", json.dumps(plan))
        result = self.call("owner-review", "boards", "--out", self.root / "boards.zip", status=2)
        self.assertIn("NATIVE_SOLO", result)

    def test_muse_holds_render_until_native_available(self):
        self.muse_project()
        self.approve("boards")
        result = self.call("next-video", status=2)
        self.assertIn("--muse-native-ready", result)

    def test_muse_dispatches_each_turn_as_a_native_speaker_closeup(self):
        self.muse_project(cast_size=2)
        self.approve("boards")
        shots = json.loads(self.call("next-video", "--muse-native-ready"))["shots"]
        self.assertEqual([shot["scene"] for shot in shots], [1, 1])
        for item, cid, line in zip(shots, ("CHAR_001", "CHAR_002"), ("Lihat gagangnya.", "Benar.")):
            shot = item["input"]
            self.assertEqual(shot["generator"], "MUSE_VIDEO")
            self.assertEqual(shot["framing"], "SPEAKER_CLOSEUP")
            self.assertEqual(list(shot["characters"]), [cid])
            self.assertEqual(shot["native_dialogue"]["speaker_id"], cid)
            self.assertEqual(shot["post_dialogue"], [])
            self.assertIn(line, item["prompt_text"])
            self.assertNotIn("Wide shot, cut to audience.", item["prompt_text"])

    def test_muse_speaker_keeps_native_dialogue_with_natural_performance(self):
        plan, _ = self.muse_project()
        move = "Ease the camera closer as Asri turns the glass and smiles."
        plan["SC001"]["performance_direction"] = move
        self.write("03_PROMPTS/RENDER_PLAN.json", json.dumps(plan))
        self.approve("boards")
        shot = json.loads(self.call("next-video", "--muse-native-ready"))["shots"][0]
        prompt = shot["prompt_text"]
        self.assertIn(move, prompt)
        self.assertEqual(shot["input"]["framing"], "SPEAKER_VISIBLE")
        self.assertIn("Lihat gagangnya.", prompt)
        self.assertIn("Muse Video native audio", prompt)
        self.assertNotIn("Wide shot, cut to audience.", prompt)
        self.assertNotIn("locked", prompt.lower())
        self.assertNotIn("jaw still", prompt)
        self.assertNotIn("from 1s to 3s", prompt)
        self.assertEqual(shot["input"]["native_dialogue"]["start_seconds"], 1)
        self.assertEqual(shot["input"]["native_dialogue"]["end_seconds"], 3)
        self.assertEqual(shot["input"]["post_dialogue"], [])

    def test_muse_board_requires_observed_speaker_closeup(self):
        _, review = self.muse_project(cast_size=2)
        review["boards"]["SC001"]["CHAR_001"]["speaker_closeup"] = False
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(review))
        result = self.call("owner-review", "boards", "--out", self.root / "boards.zip", status=2)
        self.assertIn("close-up", result)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_muse_first_video_requires_native_source_and_dialogue_observations(self):
        _, review = self.muse_project()
        self.approve("boards")
        out = self.root / "video.zip"
        self.assertIn("bukti native", self.call("build-preview", status=2))
        proof = self.native_fixture(review, audio=True)
        proof["SC001"].update(audio_source="NATIVE_ORIGINAL", speaker_id="CHAR_001",
                             heard_text="Lihat gagangnya!", speaker_visible=True, lip_sync=True,
                             mouth_still_outside_dialogue=True)
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(review))
        for field, bad in (("generator", "RUNWAY"), ("audio_source", "VOICE_OVER"),
                           ("speaker_id", "CHAR_002"), ("heard_text", "Kata lain."),
                           ("speaker_visible", False), ("lip_sync", False), ("image_sha256", "wrong")):
            with self.subTest(field=field):
                self.write("06_HANDOFF/PENILAIAN.json", json.dumps({
                    **review, "muse_renders": {**proof, "SC001": {**proof["SC001"], field: bad}}
                }))
                self.assertIn("bukti native", self.call("verify-native", status=2))
        self.write("06_HANDOFF/PENILAIAN.json", json.dumps(review))
        self.assertEqual(json.loads(self.call("verify-native"))["checked"], ["SC001", "SC002"])
        self.call("build-preview")
        code = json.loads(self.call("owner-review", "first-video", "--out", out))["code"]
        (self.project / "07_VIDEO/MUSE_RAW/SC001.mp4").write_bytes(b"replaced raw clip")
        self.assertIn("SHA256", self.call("owner-approve", "first-video", "--code", code, status=2))

    def professional_project(self, *, orientation="landscape", speech="silent", audio_mode="NATIVE_NARRATION"):
        self.brief(style="professional", orientation=orientation, speech=speech,
                   language="NONE" if speech == "silent" else "Bahasa Indonesia")
        self.build_project()
        if speech == "narration":
            self.rows("04_DIALOGUE/DIALOGUE_LEDGER.csv", [
                dict(scene_id="SC001", line_id="L1", speaker_id="NARRATOR", exact_dialogue="Perhatikan gagangnya.",
                     start_seconds=1, end_seconds=3, non_speaker_mouth_state="CLOSED",
                     complete_before_cut="TRUE", post_line_mouth_closed="TRUE")
            ])
            rel = "03_PROMPTS/RENDER_PLAN.json"
            plan = json.loads((self.project / rel).read_text())
            plan["SC001"]["audio_mode"] = audio_mode
            self.write(rel, json.dumps(plan))
        self.approve("characters")

    def test_professional_native_narration_and_cta_plan(self):
        self.professional_project(speech="narration")
        self.approve("boards")
        self.assertIn("--muse-native-ready", self.call("next-video", status=2))
        first, last = json.loads(self.call("next-video", "--muse-native-ready"))["shots"]
        self.assertEqual(first["input"]["generator"], "MUSE_VIDEO")
        self.assertEqual(first["input"]["native_narration"]["text"], "Perhatikan gagangnya.")
        self.assertEqual(first["input"]["post_dialogue"], [])
        self.assertIn("Perhatikan gagangnya.", first["prompt_text"])
        self.assertNotIn("No speech, narration or singing", first["prompt_text"])
        self.assertEqual(last["input"]["generator"], "MUSE_VIDEO")
        self.assertEqual(last["input"]["professional"]["cta"]["text"], "Lihat rincian produk")
        self.assertEqual(last["input"]["affiliate"]["size"], "1920x1080")

    def test_professional_rejects_post_narration(self):
        self.professional_project(speech="narration", audio_mode="POST")
        self.assertIn("NATIVE_NARRATION", self.call("owner-review", "boards",
                      "--out", self.root / "review.zip", status=2))

    def test_professional_combines_native_dialogue_and_narration_in_separate_shots(self):
        plan, _ = self.muse_project()
        self.brief(style="professional", speech="both", language="Bahasa Indonesia",
                   mode="demo", cast=["CHAR_001"])
        self.approve("characters")
        plan["SC002"]["audio_mode"] = "NATIVE_NARRATION"
        self.write("03_PROMPTS/RENDER_PLAN.json", json.dumps(plan))
        ledger = self.project / "04_DIALOGUE/DIALOGUE_LEDGER.csv"
        with ledger.open("a", encoding="utf-8") as stream:
            stream.write("SC002,L2,NARRATOR,Lihat detail produk.,4.2,5.2,CLOSED,TRUE,TRUE\n")
        self.approve("boards")
        shots = json.loads(self.call("next-video", "--muse-native-ready"))["shots"]
        self.assertEqual([item["input"]["audio_mode"] for item in shots], ["NATIVE_SOLO", "NATIVE_NARRATION"])
        self.assertEqual(shots[0]["input"]["framing"], "SPEAKER_VISIBLE")
        self.assertFalse(shots[1]["input"]["characters"])

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_professional_finish_animates_cta_after_owner_approval(self):
        from PIL import Image
        from io import BytesIO

        self.professional_project(orientation="portrait")
        self.approve("boards")
        self.assertIn("--muse-native-ready", self.call("next-video", status=2))
        path = "06_HANDOFF/PENILAIAN.json"
        review = json.loads((self.project / path).read_text())
        self.native_fixture(review)
        base = Path(json.loads(self.call("build-preview"))["video"])
        self.assertIn("profesional", self.call("owner-review", "first-video",
                      "--out", self.root / "review.zip", status=2))
        review["professional_first_video"] = dict(match=True, lighting="Kontrol cahaya.",
                                                  framing="Produk terbaca.", pacing="Ritme rapi.",
                                                  audio="Diam sesuai brief.")
        self.write(path, json.dumps(review))
        self.assertIn("disetujui", self.call("finish-pro", status=2))
        self.approve("first-video")
        output = Path(json.loads(self.call("finish-pro"))["video"])

        def frame(path, at):
            return Image.open(BytesIO(subprocess.check_output(
                ["ffmpeg", "-v", "error", "-ss", str(at), "-i", str(path), "-frames:v", "1",
                 "-vf", "scale=270:480", "-f", "image2pipe", "-c:v", "png", "-threads", "1", "-"]))).convert("RGB")

        early, late = frame(output, 4.08), frame(output, 5.5)
        # The CTA card is near the left safe margin and moves upward after entry.
        def card_top(image):
            return min(y for y in range(330, 425)
                       if all(abs(a-b) < 12 for a,b in zip(image.getpixel((34, y)), (16, 27, 41))))
        self.assertGreater(card_top(early), card_top(late))
        self.assertNotEqual(frame(base, 5.5).getpixel((34, 370)), late.getpixel((34, 370)))

    def test_mismatched_speech_is_rejected(self):
        self.brief(speech="narration", language="Bahasa Indonesia")
        self.build_project()
        self.approve("characters")
        self.assertIn("dialog dan narasi", self.call("owner-review", "boards", "--out", self.root / "review.zip", status=2))

    def test_contract_issues_two_scene_boards_and_one_overview(self):
        self.brief()
        self.build_project()
        review_path = "06_HANDOFF/PENILAIAN.json"
        review = json.loads((self.project / review_path).read_text())
        review["scenes"] = [["SC001"], ["SC002"]]
        review["scene_panels"]["2"] = self.scene_tiles(2)
        ref = self.project / "02_STORYBOARD/REFERENCES/owner.jpg"
        ref.parent.mkdir()
        shutil.copyfile(PHOTO, ref)
        review["scene_references"] = {"2": "02_STORYBOARD/REFERENCES/owner.jpg"}
        self.write(review_path, json.dumps(review))
        self.approve("characters")
        with zipfile.ZipFile(self.approve("boards")) as archive:
            self.assertIn("VIDEOBOARD.png", archive.namelist())
            self.assertIn("STORYBOARD-ADEGAN-01.png", archive.namelist())
            self.assertIn("STORYBOARD-ADEGAN-02.png", archive.namelist())
            self.assertIn("Referensi Owner", archive.read("Buka Penilaian.html").decode())
        self.assertIn("native", self.call("next-video", status=2))
        result = json.loads(self.call("next-video", "--native-ready"))
        self.assertGreaterEqual(result["sample_seconds"], 5)
        self.assertEqual(result["allowed"], ["SC001", "SC002"])
        self.assertTrue(all(item["input"]["generator"] == "MUSE_VIDEO" for item in result["shots"]))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_first_video_requires_motion_and_assembled_native_before_approval(self):
        self.brief(native_generator="PLATFORM_NATIVE_VIDEO")
        self.build_project()
        self.approve("characters")
        self.approve("boards")
        review = json.loads((self.project / "06_HANDOFF/PENILAIAN.json").read_text())
        self.native_fixture(review, generator="PLATFORM_NATIVE_VIDEO", static=True)
        self.assertIn("gambar diam", self.call("build-preview", status=2))
        self.native_fixture(review, generator="PLATFORM_NATIVE_VIDEO")
        clip = self.project / "07_VIDEO/Contoh Pembuka.mp4"
        raw = self.project / "07_VIDEO/MUSE_RAW/SC001.mp4"
        shutil.copyfile(raw, clip)
        self.assertIn("1080x1920", self.call("owner-review", "first-video",
                      "--out", self.root / "review.zip", status=2))
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(raw), "-vf",
                        "scale=1080:1920", "-threads", "1", "-preset", "ultrafast",
                        str(clip)], check=True)
        self.assertIn("build-preview", self.call("owner-review", "first-video",
                      "--out", self.root / "review.zip", status=2))
        result = json.loads(self.call("build-preview"))
        self.assertGreaterEqual(result["duration_seconds"], 5)
        self.assertIn("disetujui", self.call("next-video", status=2))
        with zipfile.ZipFile(self.approve("first-video")) as archive:
            page = archive.read("Buka Penilaian.html").decode()
            self.assertIn("Produk dalam video", page)
            self.assertIn("<video", page)
            self.assertIsNone(archive.testzip())
        self.assertEqual(json.loads(self.call("next-video", "--native-ready"))["allowed"], [])
        output = Path(json.loads(self.call("finish-video"))["video"])
        self.assertTrue(output.is_file())
        with clip.open("ab") as f:
            f.write(b"changed")
        self.assertIn("berubah", self.call("finish-video", status=2))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_requested_music_prefers_native_and_mixes_into_sample(self):
        brief = self.brief(music_requested=True)
        self.assertIn("bukti asal", self.call("affiliate-check", status=2))
        track = self.project / "00_BRIEF/MUSIC/fixture.wav"
        track.parent.mkdir()
        subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i",
                        "sine=frequency=780", "-t", "1", str(track)], check=True)
        music = dict(path=track.relative_to(self.project).as_posix(), source="Synthetic test fixture",
                     origin="LICENSED_FALLBACK", license="CC0",
                     sha256=hashlib.sha256(track.read_bytes()).hexdigest())
        brief["music"] = music
        self.write("00_BRIEF/AFFILIATE_BRIEF.json", json.dumps(brief))
        self.assertIn("native", self.call("affiliate-check", status=2))
        music.update(native_unavailable_reason="Fixture platform has no music generation.")
        self.write("00_BRIEF/AFFILIATE_BRIEF.json", json.dumps(brief))
        self.call("affiliate-check")
        music = dict(path=music["path"], sha256=music["sha256"], origin="NATIVE_GENERATED",
                     generator="NATIVE_MUSIC", job_ref="fixture-job", original_music=True,
                     usage_allowed=True)
        brief["music"] = music
        self.write("00_BRIEF/AFFILIATE_BRIEF.json", json.dumps(brief))
        self.build_project()
        self.approve("characters")
        self.approve("boards")
        review = json.loads((self.project / "06_HANDOFF/PENILAIAN.json").read_text())
        self.native_fixture(review)
        preview = json.loads(self.call("build-preview"))["video"]
        audio = subprocess.check_output(["ffmpeg", "-v", "error", "-i", preview, "-vn",
                                         "-f", "s16le", "-"])
        self.assertTrue(any(audio))

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "FFmpeg required")
    def test_exact_five_second_preview_unlocks_only_later_shot(self):
        self.brief()
        self.build_project(first_seconds=5)
        path = "06_HANDOFF/PENILAIAN.json"
        review = json.loads((self.project / path).read_text())
        review["scenes"] = [["SC001"], ["SC002"]]
        review["scene_panels"]["2"] = self.scene_tiles(2)
        review["first_video"].pop("SC002")
        review["product_first_video"].pop("SC002")
        self.write(path, json.dumps(review))
        self.approve("characters")
        self.approve("boards")
        self.assertEqual(json.loads(self.call("next-video", "--native-ready"))["allowed"], ["SC001"])
        self.native_fixture(review)
        result = json.loads(self.call("build-preview"))
        self.assertGreaterEqual(result["duration_seconds"], 5)
        self.assertEqual(result["shots"], ["SC001"])
        self.assertIn("disetujui", self.call("next-video", status=2))
        with zipfile.ZipFile(self.approve("first-video")) as archive:
            self.assertEqual(len([name for name in archive.namelist() if name.endswith(".mp4")]), 1)
        self.assertEqual(json.loads(self.call("next-video", "--native-ready"))["allowed"], ["SC002"])
