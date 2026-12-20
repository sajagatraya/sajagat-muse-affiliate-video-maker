#!/usr/bin/env python3
"""SAJAGAT-VIDEO-MAKER local project-packaging engine.

This engine creates project scaffolds, enforces the writing/Tier-0/storyboard/prompt
order, and packages the production brief ZIP. It NEVER calls image or video generators.
Creative image generation (Tier-0 sheets and storyboard cards) is performed by the
receiving agent with authorized media tools. Owner review gates the video workflow.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, re, sys, tempfile, zipfile
from affiliate import BRIEF, SIZES, compile_affiliate, read_brief
from render import FRAMES, OUTPUT, PLAN, compile_render, image_asset
from pathlib import Path

VERSION = "2.1.0"
KIT_ROOT = Path(__file__).resolve().parents[1]
FOLDERS = [
    "00_BRIEF", "01_TIER0/SOURCES", "01_TIER0/MASTERS", "01_TIER0/CHARACTER_SHEETS",
    "02_STORYBOARD/IMAGES", "02_STORYBOARD/SCENES", "03_PROMPTS/SCENES",
    "03_PROMPTS/TRANSITIONS", "04_DIALOGUE", "05_CONTINUITY", "06_HANDOFF"
]
SCENE_RE = re.compile(r"^SC(\d{3})$")
VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".avi", ".m4v"}


def fail(message: str, code: int = 2) -> None:
    print(f"SAJAGAT ERROR: {message}", file=sys.stderr)
    raise SystemExit(code)


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def safe_rel(project: Path, rel: str) -> Path:
    candidate = (project / rel).resolve()
    root = project.resolve()
    if candidate != root and root not in candidate.parents:
        fail(f"Path keluar dari folder proyek ditolak: {rel}")
    return candidate


def write_text(path: Path, value: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not path.exists():
        path.write_text(value, encoding="utf-8")


def csv_write(path: Path, headers: list[str], rows: list[list[str]] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(headers)
        for row in rows or []:
            w.writerow(row)


def rel_files(path: Path):
    for p in sorted(path.rglob("*")):
        if p.is_file() and p.name != "SHA256SUMS.txt" and "__pycache__" not in p.parts:
            yield p


def load_csv(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    if not path.is_file():
        fail(f"File wajib belum ada: {path.relative_to(path.parents[1]) if len(path.parents)>1 else path}")
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        headers = reader.fieldnames or []
        rows = list(reader)
    return headers, rows


def image_in(folder: Path, stem: str) -> Path | None:
    for ext in (".png", ".jpg", ".jpeg", ".webp"):
        p = folder / f"{stem}{ext}"
        if p.is_file() and p.stat().st_size > 0:
            return p
    return None


def read_config(project: Path) -> dict:
    p = project / "PROJECT_CONFIG.json"
    if not p.is_file():
        fail("PROJECT_CONFIG.json tidak ditemukan; jalankan perintah init terlebih dahulu.")
    try:
        cfg = json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        fail(f"PROJECT_CONFIG.json tidak valid: {e}")
    duration = float(cfg.get("target_duration_seconds", 0))
    if not math.isfinite(duration) or duration <= 0:
        fail("target_duration_seconds harus lebih besar dari nol.")
    fps = cfg.get("fps_target", 24)
    if not isinstance(fps, (int, float)) or isinstance(fps, bool) or not 1 <= fps <= 120:
        fail("fps_target harus antara 1 dan 120.")
    cfg["fps_target"] = fps
    return cfg


def init_project(args) -> None:
    pid = re.sub(r"[^A-Za-z0-9_-]+", "_", args.project_id).strip("_")
    if not pid:
        fail("project-id harus memiliki karakter yang valid.")
    duration = float(args.duration)
    if not 5 <= duration <= 86400:
        fail("Durasi harus minimal 5 detik dan maksimal 86400 detik.")
    if not 1 <= args.fps <= 120:
        fail("FPS harus antara 1 dan 120.")
    root = Path(args.root).expanduser().resolve()
    root.mkdir(parents=True, exist_ok=True)
    project = root / pid
    if project.exists():
        fail(f"Folder proyek sudah ada; tidak ditimpa: {project}")
    project.mkdir()
    for folder in FOLDERS:
        (project / folder).mkdir(parents=True, exist_ok=True)

    cfg = {
        "kit": "SAJAGAT-AFFILIATE-VIDEO-MAKER", "kit_version": VERSION,
        "production_review_required": True,
        "project_id": pid, "title": args.title, "genre": args.genre or "unspecified",
        "target_duration_seconds": duration, "duration_preset": args.preset or (str(int(duration)) if duration in (20, 30) else "custom"),
        "aspect_ratio": None, "resolution_target": None,
        "fps_target": args.fps, "language": None, "visual_style": args.visual_style,
        "scene_count": None, "video_generation_requested": False,
        "purpose": "SCRIPT_AND_VIDEO_PROMPT_PACKAGE_ONLY"
    }
    (project / "PROJECT_CONFIG.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_text(project / BRIEF, (KIT_ROOT / "TEMPLATES/AFFILIATE_BRIEF.example.json").read_text(encoding="utf-8"))
    write_text(project / "00_BRIEF" / "CREATIVE_BRIEF.md", "# Creative Brief\n\n<<FILL>> Tujuan, penonton, tema, genre, tone, latar, batasan dan referensi.\n")
    write_text(project / "00_BRIEF" / "SCRIPT.md", "# Naskah Lengkap\n\n<<FILL>> Naskah final dari pembuka hingga penutup, termasuk dialog per karakter dan narasi.\n")
    write_text(project / "01_TIER0" / "CHARACTER_BIBLE.md", "# Character Bible\n\n<<FILL>> Satu subbagian per karakter Tier-0.\n")
    csv_write(project / "01_TIER0" / "CHARACTER_REGISTER.csv", ["character_id","name","role","identity_source","master_image","character_sheet","wardrobe_lock","signature_traits","voice_profile","sha256_master","sha256_sheet","sha256_source"])
    csv_write(project / "02_STORYBOARD" / "SCENE_TIMELINE.csv", ["scene_id","timeline_in_seconds","timeline_out_seconds","duration_seconds","story_beat"])
    csv_write(project / "04_DIALOGUE" / "DIALOGUE_LEDGER.csv", ["scene_id","line_id","speaker_id","exact_dialogue","start_seconds","end_seconds","non_speaker_mouth_state","complete_before_cut","post_line_mouth_closed"])
    csv_write(project / "05_CONTINUITY" / "CONTINUITY_LEDGER.csv", ["scene_id","visible_character_ids","screen_position","facing_gaze_pose","wardrobe_state","props_and_hand_occupancy","location_time_weather","lighting","camera_axis_screen_direction","start_state","end_state","next_scene_inherits"])
    write_text(project / "PRODUCTION_CONTRACT.md", (KIT_ROOT / "PRODUCTION_CONTRACT.md").read_text(encoding="utf-8"))
    write_text(project / "AGENTS.md", (KIT_ROOT / "TEMPLATES" / "PROJECT_AGENTS.md").read_text(encoding="utf-8"))
    write_text(project / "HANDOFF.md", f"# HANDOFF — {pid}\n\nSource workflow: script → Tier-0 → storyboard → editorial prompts → ledgers and render plan.\n\nBuka WORKFLOW/AFFILIATE.md dari engine. Gunakan next-video setelah penilaian Owner.\n")
    print(project)


def affiliate_brief(project: Path) -> dict:
    return read_brief(project, fail=fail, safe_rel=safe_rel, digest=digest)


def tier0_ready(project: Path, *, pin: bool = False) -> dict:
    reg = project / "01_TIER0" / "CHARACTER_REGISTER.csv"
    headers, rows = load_csv(reg)
    required = {"character_id", "name", "master_image", "character_sheet", "sha256_master", "sha256_sheet"}
    missing = required - set(headers)
    if missing:
        fail("Kolom CHARACTER_REGISTER.csv hilang: " + ", ".join(sorted(missing)))
    selected = set(affiliate_brief(project)["cast"])
    if {row.get("character_id", "").strip() for row in rows} != selected:
        fail("Daftar karakter harus sesuai pilihan Owner.")
    if not selected:
        return {}
    if "sha256_source" not in headers:
        headers.append("sha256_source")
    characters = {}
    owners_by_hash = {}
    changed = False
    for idx, row in enumerate(rows, 1):
        cid = (row.get("character_id") or "").strip()
        if not re.fullmatch(r"CHAR_\d{3}", cid):
            fail(f"ID karakter baris {idx} harus CHAR_001, CHAR_002, dan seterusnya.")
        if cid in characters:
            fail(f"ID karakter duplikat: {cid}")
        characters[cid] = row
        for col in ("name", "master_image", "character_sheet"):
            if not (row.get(col) or "").strip():
                fail(f"{cid}: kolom {col} kosong.")
        for path_col, hash_col in (("master_image", "sha256_master"),
                                   ("character_sheet", "sha256_sheet"),
                                   ("identity_source", "sha256_source")):
            ref = (row.get(path_col) or "").strip()
            expected = (row.get(hash_col) or "").strip()
            if not ref and path_col == "identity_source":
                if expected:
                    fail(f"{cid}: identity_source hilang tetapi hash masih tercatat.")
                continue
            asset = safe_rel(project, ref)
            if not image_asset(asset, strict_extension=False):
                fail(f"{cid}: asset {path_col} belum tersedia: {ref}")
            actual = digest(asset)
            if expected and expected.lower() != actual:
                fail(f"{cid}: Tier-0 hash mismatch pada {path_col}; pulihkan referensi yang disetujui.")
            if not expected and not pin:
                fail(f"{cid}: {hash_col} kosong. Verifikasi aset lalu jalankan scaffold-scenes.")
            if not expected:
                changed = True
            row[path_col] = asset.relative_to(project).as_posix()
            row[hash_col] = actual
            owner = owners_by_hash.setdefault(actual, cid)
            if owner != cid:
                fail(f"{cid}: Tier-0 asset identik dengan karakter {owner}: {ref}")
    bible = project / "01_TIER0" / "CHARACTER_BIBLE.md"
    if not bible.is_file() or len(bible.read_text(encoding="utf-8").strip()) < 20 or "<<FILL>>" in bible.read_text(encoding="utf-8"):
        fail("01_TIER0/CHARACTER_BIBLE.md belum diisi.")
    if changed:
        tmp = reg.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=headers)
            writer.writeheader()
            writer.writerows(rows)
        tmp.replace(reg)
    return characters


def validate_brief(project: Path) -> None:
    p = project / "00_BRIEF" / "CREATIVE_BRIEF.md"
    if not p.is_file() or len(p.read_text(encoding="utf-8").strip()) < 30 or "<<FILL>>" in p.read_text(encoding="utf-8"):
        fail("Creative brief belum diisi lengkap di 00_BRIEF/CREATIVE_BRIEF.md.")


def validate_script(project: Path) -> None:
    p = project / "00_BRIEF" / "SCRIPT.md"
    if not p.is_file() or len(p.read_text(encoding="utf-8").strip()) < 40 or "<<FILL>>" in p.read_text(encoding="utf-8"):
        fail("Naskah belum ditulis lengkap di 00_BRIEF/SCRIPT.md.")


def get_timeline(project: Path, target: float) -> list[dict]:
    p = project / "02_STORYBOARD" / "SCENE_TIMELINE.csv"
    headers, rows = load_csv(p)
    needed = {"scene_id", "timeline_in_seconds", "timeline_out_seconds", "duration_seconds"}
    if needed - set(headers):
        fail("SCENE_TIMELINE.csv memerlukan kolom: " + ", ".join(sorted(needed)))
    if not rows:
        fail("SCENE_TIMELINE.csv belum berisi adegan.")
    if "story_beat" not in headers:
        fail("SCENE_TIMELINE.csv harus memiliki kolom story_beat.")
    cursor = 0.0
    for i, row in enumerate(rows, 1):
        sid = row.get("scene_id", "").strip()
        if sid != f"SC{i:03d}":
            fail(f"Urutan scene_id harus berurutan. Baris {i} seharusnya SC{i:03d}.")
        start, end, dur = (float(row[k]) for k in ("timeline_in_seconds", "timeline_out_seconds", "duration_seconds"))
        if not all(map(math.isfinite, (start, end, dur))):
            fail(f"Timeline {sid} memerlukan waktu finite.")
        if abs(start - cursor) > 0.001 or end <= start or abs((end-start)-dur) > 0.001:
            fail(f"Timeline {sid} memiliki gap/overlap atau durasi tidak cocok.")
        if not (row.get("story_beat") or "").strip():
            fail(f"Story beat untuk {sid} belum diisi.")
        cursor = end
    if abs(cursor-target) > 0.001:
        fail(f"Jumlah timeline {cursor:.3f}s tidak sama dengan target {target:.3f}s.")
    return rows


def scaffold_scenes(args) -> None:
    project = Path(args.project).expanduser().resolve()
    cfg = read_config(project)
    validate_brief(project)
    validate_script(project)
    rows = get_timeline(project, float(cfg["target_duration_seconds"]))
    if args.count is not None and int(args.count) != len(rows):
        fail(f"SCENE_TIMELINE memiliki {len(rows)} adegan, bukan {args.count}.")
    character_count = len(tier0_ready(project, pin=True))
    scene_tpl = (KIT_ROOT / "TEMPLATES" / "STORYBOARD_SCENE.md").read_text(encoding="utf-8")
    for row in rows:
        sid = row["scene_id"].strip()
        (project / "02_STORYBOARD" / "IMAGES").mkdir(parents=True, exist_ok=True)
        (project / "02_STORYBOARD" / "SCENES").mkdir(parents=True, exist_ok=True)
        write_text(project / "02_STORYBOARD" / "SCENES" / f"{sid}.md", scene_tpl.replace("{{SCENE_ID}}", sid))
    cfg["scene_count"] = len(rows)
    cfg["workflow_stage"] = "STORYBOARD_PENDING"
    (project / "PROJECT_CONFIG.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"project":str(project),"tier0_characters":character_count,"scenes":len(rows),"next":"Generate one storyboard image and complete one written breakdown for every scene. Only then run scaffold-prompts."},ensure_ascii=False,indent=2))


def scaffold_prompts(args) -> None:
    project = Path(args.project).expanduser().resolve()
    cfg = read_config(project)
    validate_brief(project)
    validate_script(project)
    tier0_ready(project)
    rows = get_timeline(project, float(cfg["target_duration_seconds"]))
    missing=[]
    for row in rows:
        sid=row["scene_id"].strip()
        image=image_in(project/"02_STORYBOARD"/"IMAGES",sid)
        scene_doc=project/"02_STORYBOARD"/"SCENES"/f"{sid}.md"
        if image is None:
            missing.append(f"02_STORYBOARD/IMAGES/{sid}.[png|jpg|webp]")
        if not scene_doc.is_file() or len(scene_doc.read_text(encoding="utf-8").strip()) < 50 or "<<FILL>>" in scene_doc.read_text(encoding="utf-8"):
            missing.append(f"02_STORYBOARD/SCENES/{sid}.md")
    if missing:
        fail("Storyboard belum lengkap. Prompt belum boleh dibuat. Lengkapi dahulu:\n- " + "\n- ".join(missing))
    prompt_tpl=(KIT_ROOT/"TEMPLATES"/"SCENE_PROMPT.txt").read_text(encoding="utf-8")
    transition_tpl=(KIT_ROOT/"TEMPLATES"/"TRANSITION_PROMPT.txt").read_text(encoding="utf-8")
    for row in rows:
        sid=row["scene_id"].strip()
        (project/"03_PROMPTS"/"SCENES").mkdir(parents=True,exist_ok=True)
        write_text(project/"03_PROMPTS"/"SCENES"/f"{sid}.txt",prompt_tpl.replace("{{SCENE_ID}}",sid))
    for i in range(len(rows)-1):
        a,b=rows[i]["scene_id"].strip(),rows[i+1]["scene_id"].strip()
        (project/"03_PROMPTS"/"TRANSITIONS").mkdir(parents=True,exist_ok=True)
        write_text(project/"03_PROMPTS"/"TRANSITIONS"/f"{a}_TO_{b}.txt",transition_tpl.replace("{{PREVIOUS_SCENE}}",a).replace("{{NEXT_SCENE}}",b))
    (project / FRAMES).mkdir(parents=True, exist_ok=True)
    plan = {
        row["scene_id"].strip(): {"start_frame": f"{FRAMES}/{row['scene_id'].strip()}.png",
                                 "sha256": "<<FILL>>", "audio_mode": "<<FILL>>",
                                 "visual_direction": "<<FILL>>", "cast": {}}
        for row in rows
    }
    write_text(project / PLAN, json.dumps(plan, ensure_ascii=False, indent=2) + "\n")
    cfg["workflow_stage"]="PROMPTS_PENDING"
    (project/"PROJECT_CONFIG.json").write_text(json.dumps(cfg,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({"project":str(project),"scene_prompts":len(rows),"transition_prompts":max(0,len(rows)-1),"next":"Lengkapi prompt editorial, ledger, START_FRAMES dan RENDER_PLAN.json lalu jalankan package."},ensure_ascii=False,indent=2))

def validate_package(project):
    cfg = read_config(project)
    validate_brief(project)
    validate_script(project)
    characters = tier0_ready(project)
    rows = get_timeline(project, float(cfg["target_duration_seconds"]))
    missing=[]
    for row in rows:
        sid=row["scene_id"].strip()
        required=[
            project/"02_STORYBOARD"/"SCENES"/f"{sid}.md",
            project/"03_PROMPTS"/"SCENES"/f"{sid}.txt"
        ]
        if not image_in(project/"02_STORYBOARD"/"IMAGES",sid):
            missing.append(f"02_STORYBOARD/IMAGES/{sid}.[png|jpg|webp]")
        for p in required:
            if not p.is_file() or len(p.read_text(encoding="utf-8").strip()) < 30 or "<<FILL>>" in p.read_text(encoding="utf-8"):
                missing.append(str(p.relative_to(project)))
    for i in range(len(rows)-1):
        a,b=rows[i]["scene_id"].strip(),rows[i+1]["scene_id"].strip()
        p=project/"03_PROMPTS"/"TRANSITIONS"/f"{a}_TO_{b}.txt"
        if not p.is_file() or len(p.read_text(encoding="utf-8").strip()) < 30 or "<<FILL>>" in p.read_text(encoding="utf-8"):
            missing.append(str(p.relative_to(project)))
    dialogue=project/"04_DIALOGUE"/"DIALOGUE_LEDGER.csv"
    dh,dr=load_csv(dialogue)
    dneed={"scene_id","line_id","speaker_id","exact_dialogue","start_seconds","end_seconds","non_speaker_mouth_state","complete_before_cut","post_line_mouth_closed"}
    if dneed-set(dh): missing.append("04_DIALOGUE/DIALOGUE_LEDGER.csv (kolom governance dialog kurang)")
    else:
        timeline_by_scene={x["scene_id"].strip():x for x in rows}
        for n,d in enumerate(dr,1):
            sid=(d.get("scene_id") or "").strip()
            speaker=(d.get("speaker_id") or "").strip()
            if not all((d.get(k) or "").strip() for k in ("scene_id","line_id","speaker_id","exact_dialogue")):
                missing.append(f"dialogue row {n}: speaker/text/scene kosong")
            if sid not in timeline_by_scene:
                missing.append(f"dialogue row {n}: scene_id tidak ada di timeline")
            if speaker not in characters and speaker.upper() not in {"NARRATOR","VOICEOVER","VO"}:
                missing.append(f"dialogue row {n}: speaker_id belum terdaftar sebagai Tier-0/voice-over")
            try:
                t0=float(d.get("start_seconds") or "")
                t1=float(d.get("end_seconds") or "")
                if t1 <= t0:
                    missing.append(f"dialogue row {n}: end_seconds harus setelah start_seconds")
                if sid in timeline_by_scene:
                    scene_in=float(timeline_by_scene[sid]["timeline_in_seconds"])
                    scene_out=float(timeline_by_scene[sid]["timeline_out_seconds"])
                    if t0 < scene_in or t1 > scene_out-0.7:
                        missing.append(f"dialogue row {n}: dialog harus selesai setidaknya 0.7s sebelum cut scene")
            except ValueError:
                missing.append(f"dialogue row {n}: start_seconds/end_seconds harus numerik")
            if (d.get("non_speaker_mouth_state") or "").strip().upper() not in {"CLOSED","LIPS_CLOSED","CLOSED_JAW_STILL"}:
                missing.append(f"dialogue row {n}: non-speaker mouth must be CLOSED")
            if (d.get("complete_before_cut") or "").strip().upper() not in {"TRUE","YES","1"}:
                missing.append(f"dialogue row {n}: line must complete before cut")
            if (d.get("post_line_mouth_closed") or "").strip().upper() not in {"TRUE","YES","1"}:
                missing.append(f"dialogue row {n}: speaker mouth must close after line")
    continuity=project/"05_CONTINUITY"/"CONTINUITY_LEDGER.csv"
    ch,cr=load_csv(continuity)
    cneed={"scene_id","visible_character_ids","start_state","end_state","next_scene_inherits"}
    if cneed-set(ch): missing.append("05_CONTINUITY/CONTINUITY_LEDGER.csv (kolom continuity kurang)")
    else:
        seen={(x.get("scene_id") or "").strip() for x in cr}
        row_by_scene={(x.get("scene_id") or "").strip():x for x in cr}
        for row in rows:
            sid=row["scene_id"].strip()
            if sid not in seen: missing.append(f"continuity row missing: {sid}")
            else:
                current=row_by_scene[sid]
                for field in ("start_state","end_state","next_scene_inherits"):
                    if not (current.get(field) or "").strip(): missing.append(f"continuity {sid}: {field} kosong")
    if missing:
        fail("Paket belum lengkap; lengkapi file berikut (tanpa membuat video/pilot):\n- " + "\n- ".join(missing))
    generated = compile_render(project, rows, characters, dr, cr, fail=fail,
                               safe_rel=safe_rel, digest=digest)
    brief = affiliate_brief(project)
    size = SIZES[brief["orientation"]]
    cfg.update(aspect_ratio="9:16" if brief["orientation"] == "portrait" else "16:9",
               resolution_target=size, language=brief["language"])
    return cfg, rows, characters, dr, compile_affiliate(brief, generated, dr, fail=fail)


def package_project(args) -> None:
    project = Path(args.project).expanduser().resolve()
    cfg, rows, characters, dialogue, generated = validate_package(project)
    # Refuse video artifacts: this engine's deliverable is script/storyboard/prompt ZIP only.
    video_files=[p for p in project.rglob("*") if p.is_file()
                 and p.suffix.lower() in VIDEO_EXTS and p.relative_to(project).parts[0] != "07_VIDEO"]
    if video_files:
        fail("Engine SAJAGAT hanya membuat ZIP naskah/storyboard/prompt; video render tidak boleh dimasukkan: " + ", ".join(str(p.relative_to(project)) for p in video_files))
    out = Path(args.out).expanduser().resolve()
    if project == out or project in out.parents:
        fail("Lokasi ZIP output harus di luar folder proyek agar paket tidak memasukkan dirinya sendiri.")
    if out.exists() and not args.overwrite:
        fail(f"Output sudah ada; gunakan --overwrite bila memang ingin mengganti: {out}")
    # Actual render inputs are released only by next-video.
    generated = {}
    cfg["scene_count"] = len(rows)
    cfg["render_contract_version"] = VERSION
    cfg["package_status"] = "SCRIPT_STORYBOARD_PROMPT_PACKAGE_READY"
    guide = "AFFILIATE.md"
    generated[f"{OUTPUT}/GUIDE.md"] = (KIT_ROOT / "WORKFLOW" / guide).read_text(encoding="utf-8")
    generated["PROJECT_CONFIG.json"] = json.dumps(cfg, ensure_ascii=False, indent=2) + "\n"
    if not (project / "HANDOFF.md").is_file():
        generated["HANDOFF.md"] = "# HANDOFF\n\nGunakan next-video untuk input potongan yang sudah boleh dikerjakan.\n"
    # Render outputs are derived at packaging time. Ignore earlier copies on repackage.
    sources = {}
    for p in rel_files(project):
        if p.relative_to(project).parts[0] in {"07_VIDEO", ".sajagat-review"}:
            continue
        if p.is_symlink():
            fail(f"ZIP project source must be a regular file: {p.relative_to(project)}")
        rel = p.relative_to(project).as_posix()
        if rel not in generated and not rel.startswith(OUTPUT + "/"):
            sources[rel] = p
    entries = {rel: digest(p) for rel, p in sources.items()}
    entries.update({rel: hashlib.sha256(value.encode("utf-8")).hexdigest()
                    for rel, value in generated.items()})
    manifest = "".join(f"{entries[rel]}  {rel}\n" for rel in sorted(entries))
    out.parent.mkdir(parents=True, exist_ok=True)
    prefix = cfg["project_id"] + "/"
    with tempfile.TemporaryDirectory(prefix=".sajagat-", dir=out.parent) as temp:
        tmp = Path(temp) / "project.zip"
        with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, 9) as z:
            for rel, p in sources.items():
                z.write(p, prefix + rel)
            for rel, value in generated.items():
                z.writestr(prefix + rel, value.encode("utf-8"))
            z.writestr(prefix + "SHA256SUMS.txt", manifest)
        with zipfile.ZipFile(tmp) as z:
            for rel, expected in entries.items():
                with z.open(prefix + rel) as stream:
                    actual = hashlib.sha256()
                    for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                        actual.update(chunk)
                if actual.hexdigest() != expected:
                    fail(f"Sumber berubah saat packaging: {rel}. Ulangi dari snapshot yang stabil.")
        tmp.replace(out)
    print(json.dumps({"package":str(out),"project_id":cfg["project_id"],"duration_seconds":cfg["target_duration_seconds"],"scenes":len(rows),"transitions":max(0,len(rows)-1),"files_hashed":len(entries),"sha256":digest(out),"video_generated":False,"status":"SCRIPT_STORYBOARD_PROMPT_PACKAGE_READY"},ensure_ascii=False,indent=2))


def status(args) -> None:
    project=Path(args.project).expanduser().resolve()
    cfg=read_config(project)
    checks={
        "script":(project/"00_BRIEF"/"SCRIPT.md").is_file(),
        "character_register":(project/"01_TIER0"/"CHARACTER_REGISTER.csv").is_file(),
        "character_bible":(project/"01_TIER0"/"CHARACTER_BIBLE.md").is_file(),
        "scene_timeline":(project/"02_STORYBOARD"/"SCENE_TIMELINE.csv").is_file(),
        "dialogue_ledger":(project/"04_DIALOGUE"/"DIALOGUE_LEDGER.csv").is_file(),
        "continuity_ledger":(project/"05_CONTINUITY"/"CONTINUITY_LEDGER.csv").is_file(),
        "render_plan":(project / PLAN).is_file()
    }
    print(json.dumps({"project_id":cfg["project_id"],"duration_seconds":cfg["target_duration_seconds"],"required_files_present":checks,"next":"Ikuti AGENTS.md. Gunakan next-video untuk melihat adegan yang boleh dikerjakan."},ensure_ascii=False,indent=2))


def main() -> None:
    ap=argparse.ArgumentParser(prog="sajagat",description="SAJAGAT-AFFILIATE-VIDEO-MAKER — engine pembuat ZIP naskah/storyboard/prompt; tanpa generate video.")
    sub=ap.add_subparsers(dest="command",required=True)
    p=sub.add_parser("init",help="buat struktur proyek fleksibel berdasarkan durasi")
    p.add_argument("--project-id",required=True); p.add_argument("--title",required=True); p.add_argument("--duration",default=30,type=float,help="durasi target detik; bawaan 30 (hemat kuota generator), 20 untuk yang ringkas")
    p.add_argument("--root",default="."); p.add_argument("--genre"); p.add_argument("--preset")
    p.add_argument("--fps",default=24,type=float); p.add_argument("--visual-style",default="photorealistic")
    p.set_defaults(func=init_project)
    p=sub.add_parser("scaffold-scenes",help="buat template breakdown scene setelah naskah, Tier-0 dan timeline siap")
    p.add_argument("--project",required=True); p.add_argument("--count",type=int); p.set_defaults(func=scaffold_scenes)
    p=sub.add_parser("scaffold-prompts",help="buat prompt scene/transisi setelah storyboard lengkap")
    p.add_argument("--project",required=True); p.set_defaults(func=scaffold_prompts)
    p=sub.add_parser("status",help="lihat kelengkapan berkas proyek secara lokal")
    p.add_argument("--project",required=True); p.set_defaults(func=status)
    p=sub.add_parser("package",help="buat ZIP produksi naskah/storyboard/prompt tanpa video")
    p.add_argument("--project",required=True); p.add_argument("--out",required=True); p.add_argument("--overwrite",action="store_true"); p.set_defaults(func=package_project)
    from owner import add_commands
    add_commands(sub, fail=fail, safe_rel=safe_rel, digest=digest, tier0_ready=tier0_ready,
                 validate_package=validate_package, image_in=image_in, load_csv=load_csv,
                 affiliate_brief=affiliate_brief, read_config=read_config)
    p = sub.add_parser("affiliate-check", help="cek pilihan Owner dan foto produk sebelum produksi")
    p.add_argument("--project", required=True)
    p.set_defaults(func=lambda args: print(json.dumps(affiliate_brief(Path(args.project).resolve()),
                                                      ensure_ascii=False, indent=2)))
    args=ap.parse_args(); args.func(args)

if __name__=="__main__": main()
