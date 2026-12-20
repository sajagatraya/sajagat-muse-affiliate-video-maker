"""Compile the renderer handoff from validated project records."""

from collections import defaultdict
import json
import math
from pathlib import Path

PLAN = "03_PROMPTS/RENDER_PLAN.json"
FRAMES = Path("03_PROMPTS/START_FRAMES")
OUTPUT = "03_PROMPTS/RENDER"
OFFSCREEN = {"NARRATOR", "VOICEOVER", "VO"}
MUSE_VIDEO = "MUSE_VIDEO"
SPEAKER_CLOSEUP = "SPEAKER_CLOSEUP"
SPEAKER_VISIBLE = "SPEAKER_VISIBLE"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate key: {key}")
        result[key] = value
    return result


def image_asset(path, *, strict_extension=True):
    if not path.is_file():
        return False
    with path.open("rb") as stream:
        header = stream.read(16)
    signatures = {
        ".png": header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR",
        ".jpg": header.startswith(b"\xff\xd8\xff"),
        ".jpeg": header.startswith(b"\xff\xd8\xff"),
        ".webp": header[:4] == b"RIFF" and header[8:12] == b"WEBP",
    }
    if strict_extension:
        return signatures.get(path.suffix.lower(), False)
    return any(signatures.values())


def compile_render(project, timeline, characters, dialogue, continuity, *, fail, safe_rel, digest):
    try:
        plan = json.loads((project / PLAN).read_text(encoding="utf-8"), object_pairs_hook=unique_object)
    except (OSError, ValueError) as error:
        fail(f"{PLAN}: {error}. Jalankan scaffold-prompts lalu lengkapi plan.")
    scene_ids = {row["scene_id"].strip() for row in timeline}
    if not isinstance(plan, dict) or plan.keys() != scene_ids:
        fail(f"{PLAN}: wajib tepat satu entri per scene pada timeline.")

    by_scene = defaultdict(list)
    line_keys = set()
    for row in dialogue:
        sid, lid, speaker = (row[key].strip() for key in ("scene_id", "line_id", "speaker_id"))
        key = (sid, lid)
        if key in line_keys:
            fail(f"{sid}: line_id duplikat: {lid}")
        line_keys.add(key)
        start, end = (float(row[key]) for key in ("start_seconds", "end_seconds"))
        if not (math.isfinite(start) and math.isfinite(end)):
            fail(f"{sid}/{lid}: waktu dialog harus finite.")
        by_scene[sid].append((start, end, lid, speaker, row["exact_dialogue"].strip()))

    continuity_cast = {}
    for row in continuity:
        sid = (row.get("scene_id") or "").strip()
        if sid in continuity_cast or sid not in scene_ids:
            fail(f"Continuity scene_id duplikat atau tidak terdaftar: {sid}")
        value = (row.get("visible_character_ids") or "").strip()
        ids = [] if value == "NONE" else [cid.strip() for cid in value.split("|")]
        if len(ids) != len(set(ids)) or set(ids) - characters.keys():
            fail(f"{sid}: continuity cast harus ID Tier-0 unik, dipisah |, atau NONE.")
        continuity_cast[sid] = set(ids)

    outputs = {}
    dispatch = {}
    for scene in timeline:
        sid = scene["scene_id"].strip()
        shot = plan[sid]
        if not isinstance(shot, dict):
            fail(f"{sid}: entri {PLAN} harus object.")
        cast = shot.get("cast")
        if not isinstance(cast, dict) or cast.keys() != continuity_cast[sid]:
            fail(f"{sid}: render cast harus sama dengan visible_character_ids di continuity ledger.")
        if any(not filled(position) for position in cast.values()):
            fail(f"{sid}: posisi layar/facing setiap karakter wajib diisi.")
        if len({position.strip().casefold() for position in cast.values()}) != len(cast):
            fail(f"{sid}: cast memiliki posisi layar ambigu; bedakan kiri/kanan atau depth.")
        direction = shot.get("visual_direction")
        if not filled(direction):
            fail(f"{sid}: visual_direction wajib diisi.")
        frame_ref = shot.get("start_frame")
        if not filled(frame_ref):
            fail(f"{sid}: start_frame wajib menunjuk ke {FRAMES}/{sid}.jpg atau format gambar lain.")
        frame = safe_rel(project, frame_ref)
        if (frame.parent != project / FRAMES or frame.stem != sid
                or not image_asset(frame)):
            fail(f"{sid}: start_frame harus satu file gambar bernama {sid} di {FRAMES}.")
        if shot.get("sha256") != digest(frame):
            fail(f"{sid}: start frame hash mismatch. Pulihkan frame yang disetujui.")

        mode = shot.get("audio_mode")
        lines = sorted(by_scene[sid])
        for left, right in zip(lines, lines[1:]):
            if right[0] - left[1] < 0.2 - 1e-9:
                fail(f"{sid}: speech windows overlap atau tanpa jeda penutupan mulut 0.2s.")
        if mode not in ("NATIVE_SOLO", "NATIVE_NARRATION", "POST", "SILENT"):
            fail(f"{sid}: audio_mode wajib NATIVE_SOLO, NATIVE_NARRATION, POST atau SILENT.")
        if mode == "NATIVE_NARRATION" and (len(lines) != 1 or cast or lines[0][3].upper() not in OFFSCREEN):
            fail(f"{sid}: NATIVE_NARRATION memerlukan satu baris NARRATOR pada potongan produk tanpa karakter.")
        if mode == "NATIVE_SOLO" and (
                len(lines) != 1 or len(cast) != 1 or lines[0][3] not in cast):
            fail(f"{sid}: NATIVE_SOLO memerlukan satu baris dan hanya pembicara yang terlihat. "
                 "Bagi adegan menjadi satu potongan untuk setiap giliran.")
        if mode == "POST" and any(speaker.upper() not in OFFSCREEN for _, _, _, speaker, _ in lines):
            fail(f"{sid}: dialog karakter wajib NATIVE_SOLO dengan Muse Video. POST hanya untuk narasi di luar gambar.")
        if (mode == "SILENT" and lines) or (mode == "POST" and not lines):
            fail(f"{sid}: SILENT memerlukan ledger tanpa dialog; POST memerlukan dialog/VO.")

        shot_in = float(scene["timeline_in_seconds"])
        duration = float(scene["duration_seconds"])
        overrides = shot.get("wardrobe_overrides", {})
        if not isinstance(overrides, dict) or overrides.keys() - cast.keys():
            fail(f"{sid}: wardrobe_overrides hanya untuk cast yang terlihat.")
        for cid, override in overrides.items():
            if not isinstance(override, dict) or not all(filled(override.get(key)) for key in ("wardrobe", "reason")):
                fail(f"{sid}/{cid}: perubahan pakaian memerlukan wardrobe dan reason.")
        role_map = {}
        visual = [
            f"Make a {duration:g}-second shot from the supplied opening image.",
        ]
        for cid, position in cast.items():
            char = characters[cid]
            for field in ("signature_traits", "wardrobe_lock", "voice_profile"):
                if not filled(char.get(field)):
                    fail(f"{cid}: isi {field} di CHARACTER_REGISTER.csv.")
            override = overrides.get(cid, {})
            wardrobe = override.get("wardrobe", char["wardrobe_lock"])
            role_map[cid] = {
                "name": char["name"], "screen_position": position,
                "face_master": {"path": char["master_image"], "sha256": char["sha256_master"]},
                "costume_sheet": {"path": char["character_sheet"], "sha256": char["sha256_sheet"]},
                "wardrobe": wardrobe, "wardrobe_change_reason": override.get("reason"),
                "voice": char["voice_profile"],
            }
            visual.append(f'{char["name"]} starts at {position}. Preserve {char["signature_traits"]} '
                          f"and this wardrobe: {wardrobe}.")
        if mode != "NATIVE_SOLO":
            visual.append(f"Camera, action and setting: {direction.strip()}")
        if cast and mode != "NATIVE_SOLO":
            visual.append("Use only the listed cast. Preserve their identities and screen continuity.")
        elif not cast:
            visual.append("Keep the entire frame free of people.")

        cues = []
        for start, end, lid, speaker, words in lines:
            voice = characters[speaker]["voice_profile"] if speaker in characters else "off-screen narration"
            if mode == "NATIVE_NARRATION":
                voice = "realistic professional Indonesian narration with natural emphasis and pacing"
            if not filled(voice):
                fail(f"{sid}/{lid}: voice_profile wajib diisi.")
            cues.append({"line_id": lid, "speaker_id": speaker, "text": words, "voice": voice,
                         "start_seconds": round(start - shot_in, 6), "end_seconds": round(end - shot_in, 6),
                         "visible_speaker": speaker in cast})
        if mode == "NATIVE_SOLO":
            cue = cues[0]
            performance = shot.get("performance_direction")
            if "performance_direction" in shot and not filled(performance):
                fail(f"{sid}: isi performance_direction dengan arahan akting atau kamera, atau hapus kolom opsional itu.")
            if performance:
                visual.append(f"Performance direction: {performance.strip()}")
            visual.extend([
                "Keep only the speaker in frame and keep the face and lips clear while they speak. "
                "Use natural eye movement, breathing, gestures and motivated camera movement.",
                f'{role_map[cue["speaker_id"]]["name"]} says exactly '
                f'{json.dumps(cue["text"], ensure_ascii=False)} on camera, voice: {cue["voice"]}.',
                "Generate the synchronized visible performance and line together with Muse Video native audio. "
                "Let the line land naturally before the cut. Keep other speech, voice-over and dubbing out.",
            ])
        elif mode == "NATIVE_NARRATION":
            cue = cues[0]
            visual.extend([
                f'An off-screen narrator says exactly {json.dumps(cue["text"], ensure_ascii=False)} '
                "with a natural cadence that fits the shot.",
                f'Voice direction: {cue["voice"]}. Generate this narration together with the footage '
                "using Muse Video native audio. Keep the narrator entirely out of frame. "
                "No other voices, added voice track, singing or subtitles.",
            ])
        else:
            visual.append("Use natural silent reactions and movement, with no speech or mouthing. "
                          "Use ambience only or mute output.")

        prompt = f"{OUTPUT}/{sid}.txt"
        outputs[prompt] = "\n".join(visual) + "\n"
        dispatch[sid] = {
            "prompt": prompt, "duration_seconds": duration, "audio_mode": mode,
            "start_frame": {"path": frame.relative_to(project).as_posix(), "sha256": shot["sha256"]},
            "characters": role_map,
            "post_dialogue": cues if mode == "POST" else [],
            "post_action": ("Use only the scripted off-screen narrator. Keep every visible mouth still."
                            if mode == "POST" else None),
        }
        if mode == "NATIVE_SOLO":
            dispatch[sid].update(framing=SPEAKER_VISIBLE, native_dialogue=cue)
        if mode == "NATIVE_NARRATION":
            dispatch[sid]["native_narration"] = cue
    outputs[f"{OUTPUT}/DISPATCH.json"] = json.dumps(dispatch, ensure_ascii=False, indent=2) + "\n"
    return outputs


def filled(value):
    return isinstance(value, str) and bool(value.strip()) and "<<FILL" not in value
