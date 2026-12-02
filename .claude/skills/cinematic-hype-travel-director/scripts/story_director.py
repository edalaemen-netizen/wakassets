#!/usr/bin/env python3
"""Story director + AI generation planner (Higgsfield) for a gallery of trip photos and videos.

It writes the WHOLE story (screenplay, shot list, sound cues, on-screen text, post caption) and, for every photo
that should MOVE in the edit, a photo-to-video generation request with a maximally detailed, identity-preserving
prompt: subject, wardrobe, action, skin, micro-motion, nature physics, light, camera body and lens (from EXIF), shutter,
frame rate, 1080p, look, and what to avoid. It also plans upscales for low-resolution photos and videos.

Claude executes the plan with the Higgsfield MCP tools (this script never spends credits):
  upload -> confirm -> estimate cost -> ASK THE USER -> generate_video_batch -> jobs_wait -> download -> --merge.

Workflow
  1) python3 story_director.py draft  --casting casting/casting.json [--plan reel.plan.json] --out story
        -> story/vision_notes.json   (one entry per photo to animate, with auto facts + EMPTY fields to fill)
  2) Claude LOOKS at every listed photo (Read tool) and fills: subject, wardrobe, action, mood, motion, keep.
  3) python3 story_director.py write  --casting ... [--plan ...] --notes story/vision_notes.json --out story
        [--concept colour] [--place "Mamon Island"] [--sentence "strangers became family"] [--premium] [--bridges]
        -> story/screenplay.md, story/prompts.md, story/generation_plan.json (requests with {{media:FILE}} slots)
  4) python3 story_director.py fill   --out story --media-ids story/media_ids.json
        -> story/requests_ready.json (media ids substituted, validated)  -> generate_video_batch
  5) python3 story_director.py merge  --casting casting/casting.json --results story/results.json
        -> generated clips join the casting (role inherited from their photo, tagged 'generated')
"""
import argparse, datetime, json, os, re, subprocess, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import animation_guard as AG  # noqa: E402

PROMPT_LIMIT = 1500  # people prompts carry the mandatory blocks; re-check each model's limit with models_explore get
NOTE_FIELDS = ("subject", "wardrobe", "action", "mood", "motion", "keep")
EMPTY = re.compile(r"^\s*(none|n/?a|no|-|nothing)\s*\.?\s*$", re.I)


def filled(v):
    return bool(str(v or "").strip()) and not EMPTY.match(str(v))
PEOPLE_FIELDS = ("subject", "wardrobe", "action", "motion")
SCENE_FIELDS = ("subject", "motion")
KEY_ROLES = ("opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro", "hook", "finale", "char")

# models known to take a photo as the exact first frame (re-check with models_explore before running)
MODELS = {
    "seedance_2_5": {"why": "default photo-to-video, 1080p, 4-30 s, start/end frames, strong scene and camera motion",
                     "params": {"mode": "omni_reference", "resolution": "1080p", "generate_audio": False},
                     "start_role": "start_image", "end_role": "end_image", "dur": (4, 30), "seed": False},
    "minimax_hailuo": {"why": "natural physics and facial emotion: best for people and faces",
                       "params": {"variant": "minimax-2.3", "resolution": "1080"},
                       "start_role": "start_image", "end_role": "end_image", "dur_options": (6, 10), "seed": False},
    "cinematic_studio_3_0": {"why": "premium cinema-grade hero shots (--premium)",
                             "params": {"resolution": "1080p", "generate_audio": False},
                             "start_role": "start_image", "end_role": "end_image", "dur": (4, 15), "seed": False},
    "magi_2": {"why": "1080p image-to-video with a SEED: repeatable clips of the same person (--seed-lock)",
               "params": {"resolution": "1080p", "generate_audio": False},
               "start_role": "start_image", "end_role": "end_image", "dur": (4, 30), "seed": True},
}


# ---------------------------------------------------------------- facts from the file itself
def exif_facts(path):
    out = {}
    try:
        from PIL import Image
        im = Image.open(path)
        out["width"], out["height"] = im.size
        ex = im.getexif()
        sub = ex.get_ifd(0x8769) if hasattr(ex, "get_ifd") else {}
        make, model = (ex.get(271) or "").strip(), (ex.get(272) or "").strip()
        if model:
            out["camera"] = model if make and make.split()[0].lower() in model.lower() else f"{make} {model}".strip()
        fl = sub.get(37386) or ex.get(37386)
        fl35 = sub.get(41989)
        if fl35:
            out["focal_35mm"] = int(fl35)
        elif fl:
            out["focal_mm"] = round(float(fl), 1)
        fn = sub.get(33437)
        if fn:
            out["aperture"] = round(float(fn), 1)
        iso = sub.get(34855)
        if iso:
            out["iso"] = int(iso[0] if isinstance(iso, tuple) else iso)
        et = sub.get(33434)
        if et:
            et = float(et)
            out["shutter"] = f"1/{round(1 / et)}" if 0 < et < 1 else f"{et:g}s"
        dt = sub.get(36867) or ex.get(306)
        if dt:
            try:
                out["hour"] = datetime.datetime.strptime(str(dt)[:19], "%Y:%m:%d %H:%M:%S").hour
            except ValueError:
                pass
    except Exception:
        pass
    return out


def video_size(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=width,height",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    try:
        w, h = r.stdout.strip().split("\n")[0].split(",")[:2]
        return int(w), int(h)
    except Exception:
        return None, None


def time_of_day(item, ex):
    h = ex.get("hour")
    if "golden" in item["tags"] and (h is None or h >= 15 or h <= 8):
        return "golden"
    if h is None:
        return "golden" if "golden" in item["tags"] else "day"
    if 5 <= h < 9:
        return "morning"
    if 9 <= h < 15:
        return "midday"
    if 15 <= h < 20:
        return "golden"
    return "night"


# ---------------------------------------------------------------- selection
def animate_candidates(items, plan, max_n):
    """Photos that deserve motion: cast in a key role, or held >= 0.8 s in the plan. Flash-only photos stay still."""
    photos = {r["file"]: r for r in items if r["type"] == "photo" and r["role"] != "reject"}
    slot = {}
    if plan:
        fps = 30.0
        for s in plan["segments"]:
            if s.get("image") and s["clip"] in photos and s["frames"] / fps >= 0.8:
                slot[s["clip"]] = max(slot.get(s["clip"], 0), s["frames"] / fps)
    chosen = []
    if plan:  # the edit decides: only photos that hold a role in THIS plan or stay on screen >= 0.8 s
        plan_roles = {sg["clip"] for sg in plan["segments"] if sg.get("role") and sg.get("image")}
        for f, r in photos.items():
            if f in plan_roles or f in slot:
                chosen.append((0 if f in plan_roles else 1, -r["quality"], f))
    else:
        for f, r in photos.items():
            if r["role"] in KEY_ROLES:
                chosen.append((0, -r["quality"], f))
    if not plan and len(chosen) < max_n:  # no plan: add the strongest remaining photos
        rest = sorted((r for f, r in photos.items() if f not in {c[2] for c in chosen}), key=lambda r: -r["quality"])
        chosen += [(2, -r["quality"], r["file"]) for r in rest[:max_n - len(chosen)]]
    chosen.sort()
    return [(photos[f], slot.get(f)) for _, _, f in chosen[:max_n]]


# ---------------------------------------------------------------- prompt composer
ROLE_CAMERA = {
    "opener": "slow, smooth forward aerial drift with a gentle rise, revealing more of the place",
    "hero_ocean": "very slow push-in, almost still, letting the water do the moving",
    "hero_people": "slow handheld push-in toward the faces, intimate and steady",
    "hero_place": "slow lateral dolly from left to right with slight parallax between foreground and background",
    "pause": "locked-off, nearly still frame with a barely perceptible push-in",
    "drop": "energetic handheld follow of the action, natural shake, the camera reacting to the movement",
    "outro": "slow pull-back that lets the moment breathe",
    "finale": "slow pull-back and slight rise so the whole group stays in frame",
    "hook": "quick, playful handheld push-in toward the face",
    "char": "slow push-in on the person, ending on a near-still frame",
}
LIGHT = {
    "golden": "warm low golden-hour sun, long soft shadows, warm rim light on skin and hair",
    "midday": "bright high tropical sun, crisp hard shadows, sparkling specular highlights on the water",
    "morning": "soft clean morning light, gentle shadows, fresh cool tones",
    "night": "low-light night ambience, practical light sources only, natural noise",
    "day": "natural daylight exactly as in the photo",
    "underwater": "underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth",
}


SETTINGS = {  # what Claude SEES decides the physics, never the automatic tags alone
    "underwater": {"env": "suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water",
                   "light": "underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth",
                   "cam": "action camera in an underwater housing, wide lens"},
    "sea_surface": {"env": "realistic water motion with small waves, moving reflections and droplets",
                    "light": None, "cam": None},
    "beach": {"env": "gentle waves lap the shore, palm leaves sway slightly in the breeze", "light": None, "cam": None},
    "land": {"env": "leaves and light shift gently in the breeze", "light": None, "cam": None},
    "indoor": {"env": "everything stays physically still except the described motion", "light": None, "cam": None},
    "aerial": {"env": "the landscape drifts below with real parallax, waves move along the reef",
               "light": None, "cam": "drone camera, wide lens"},
}


def guess_setting(tags):
    if "underwater" in tags:
        return "underwater"
    if "ocean" in tags:
        return "sea_surface"
    return "land"


def camera_line(ex, setting):
    if ex.get("camera"):
        cam = ex["camera"]
        if ex.get("focal_35mm"):
            cam += f", {ex['focal_35mm']}mm-equivalent lens"
        elif ex.get("focal_mm"):
            cam += f", {ex['focal_mm']}mm lens"
        if ex.get("aperture"):
            cam += f", f/{ex['aperture']}"
    else:
        cam = SETTINGS[setting]["cam"] or "smartphone main camera, 24mm-equivalent lens"
    return f"shot on {cam}, same perspective and depth of field as the photo, natural motion blur"


def sentence(x):
    return x.strip().rstrip(".")


CAMERA_PROMPT = {  # direction camera moves as prompt language (people only ever get the face-safe ones)
    "push-in": "slow push-in", "pull-out": "slow pull-out revealing the surroundings", "orbit": "soft slow orbit",
    "crane up": "slow crane up to a high view", "crane down": "slow crane down to eye level",
    "tilt reveal": "slow tilt up revealing the horizon", "2.5D parallax": "gentle parallax dolly",
    "drone-style rise": "slow drone-style rise", "low-angle tracking": "low-angle tracking shot",
    "gimbal glide": "smooth gimbal glide sideways", "handheld shake": "subtle handheld", "FPV dive": "FPV dive into the scene",
    "slider move": "slow lateral slider move", "rack focus": "rack focus from foreground to background",
    "reveal from behind an object": "reveal from behind a foreground object", "top-down": "top-down overhead drift",
    "Dutch tilt": "slight Dutch tilt drift", "slow-motion float": "slow-motion float", "whip pan": "fast whip pan",
    "dolly zoom": "subtle dolly zoom",
}
FACE_SAFE = {"push-in", "pull-out", "orbit", "crane up", "crane down", "tilt reveal", "low-angle tracking", "gimbal glide",
             "handheld shake", "slider move", "rack focus", "reveal from behind an object", "slow-motion float"}


def compose_prompt(item, note, ex, tod, persons=None, move=None):
    """Priority packing: essentials always fit (subject, action, identity, camera, avoid); extras only while room."""
    tags = set(item["tags"])
    if isinstance(note.get("people"), int):  # what Claude SAW overrides the detector
        n_faces = note["people"]
        people = n_faces > 0
    else:
        n_faces = item.get("faces", 0)
        people = "people" in tags or n_faces > 0
    setting = note.get("setting") if note.get("setting") in SETTINGS else guess_setting(tags)
    role = item["role"] if item["role"] in ROLE_CAMERA else "hero_place"
    energy = "energetic but physically real" if role in ("drop", "hook") else "subtle and natural"
    opening = "Photorealistic travel footage, one continuous shot starting exactly on the provided photo."
    subj = sentence(note["subject"])
    if filled(note.get("wardrobe")):
        subj += f", wearing {sentence(note['wardrobe'])}"
    essentials = [opening, subj + "."]
    if filled(note.get("action")):
        essentials.append(f"Action: {sentence(note['action'])}, {energy}.")
    if filled(note.get("motion")):
        essentials.append(f"Motion: {sentence(note['motion'])}.")
    if people:  # LOOK ENHANCEMENT animation rules: Character Bible + mandatory blocks, same level every frame
        for p in persons or []:
            essentials.append(f"Character {AG.bible_block(p)}")
        essentials.append(AG.POSITIVE[0].upper() + AG.POSITIVE[1:] + ".")
        essentials.append("Same enhancement level in every frame: no flicker, no skin-smoothing pulses, no change in "
                          "eye or teeth brightness; pores, freckles and natural lines stay visible in motion.")
        planned = CAMERA_PROMPT.get(move) if move in FACE_SAFE else None
        move = (planned or AG.FLATTER.get(role, AG.FLATTER_DEFAULT)) + "; no fast zoom near faces, no wide-angle distortion on faces"
    else:
        move = CAMERA_PROMPT.get(move) or ROLE_CAMERA[role].replace("toward the faces", "toward the subject").replace(
            "on the person", "on the subject")
    essentials.append(f"Camera: {move}; {camera_line(ex, setting)}.")
    avoid = (f"Avoid: {AG.NEGATIVE}, new people or objects, text, scene cuts." if people else
             "Avoid: morphing, warped faces or hands, extra limbs, new people or objects, flicker, text, scene cuts, "
             "CGI look.")
    light = SETTINGS[setting]["light"] or LIGHT.get(tod, LIGHT["day"])
    extras = [f"Must stay unchanged: {sentence(note['keep'])}." if filled(note.get("keep")) else None,
              f"Light: {light}; keep the photo's light direction, colour temperature and exposure.",
              f"Environment: {SETTINGS[setting]['env']}.",
              "Match the photo's colours and grain; 1080p, sharp, real-world physics.",
              f"Mood: {sentence(note['mood'])}." if filled(note.get("mood")) else None]
    parts = list(essentials)
    for x in extras:
        if x and len(" ".join(parts + [x, avoid])) <= PROMPT_LIMIT:
            parts.append(x)
    prompt = " ".join(parts + [avoid])
    if len(prompt) > PROMPT_LIMIT:
        raise ValueError(f"{item['file']}: essentials alone are {len(prompt)} chars; shorten the vision notes")
    return prompt


def choose_model(item, premium, note=None, seed_lock=False):
    tags = set(item["tags"])
    if note is not None and isinstance(note.get("people"), int):
        item = dict(item, faces=note["people"])
    if seed_lock and item.get("faces", 0) > 0:
        return "magi_2"
    if premium and item["role"] in ("opener", "hero_ocean", "hero_people", "hero_place", "finale"):
        return "cinematic_studio_3_0"
    if item.get("faces", 0) > 0 and "underwater" not in tags:
        return "minimax_hailuo"
    return "seedance_2_5"


def duration_for(model, slot):
    need = max(4.0, (slot or 4.0) + 1.0)  # +1 s handle to choose the best moment in the edit
    spec = MODELS[model]
    if "dur_options" in spec:
        return min((d for d in spec["dur_options"] if d >= need), default=max(spec["dur_options"]))
    lo, hi = spec["dur"]
    return int(min(hi, max(lo, round(need))))


ASPECT = "9:16"  # set from --aspect (platform): 9:16 or 16:9


def request_for(idx, item, prompt, model, slot, end_file=None, media=None, seed=None):
    spec = MODELS[model]
    p = dict(spec["params"])
    p.update({"model": model, "prompt": prompt, "aspect_ratio": ASPECT, "duration": duration_for(model, slot),
              "medias": [{"role": spec["start_role"], "value": "{{media:%s}}" % (media or item["file"])}]})
    if seed is not None and spec.get("seed"):
        p["seed"] = int(seed)
    if model == "minimax_hailuo":
        p.pop("aspect_ratio")  # the photo's framing drives it; the edit crops to 9:16
    if end_file:
        p["medias"].append({"role": spec["end_role"], "value": "{{media:%s}}" % end_file})
    return {"index": idx, "params": p}


# ---------------------------------------------------------------- screenplay
def screenplay(items, plan, concept, place, sentence, gens, ups):
    L = [f"# Screenplay: {place}", ""]
    L += [f"**One sentence:** {sentence or '(write the one sentence this trip is about)'}",
          f"**Concept:** {concept or (plan or {}).get('story', 'not chosen yet')}",
          f"**Footage:** {sum(r['type'] == 'photo' for r in items)} photos, {sum(r['type'] == 'video' for r in items)} videos; "
          f"{len(gens)} photos will be brought to life with AI; {len(ups)} files will be upscaled.", ""]
    if plan:
        L += [f"**Music:** {plan['bpm']} BPM, the drop at {plan['drop']:.2f} s, length {plan['length']:.1f} s.", "",
              "## Acts", "", "| Time | Beat | What the viewer sees | Sound | Text |", "|---|---|---|---|---|"]
        segs = plan["segments"]
        groups, cur = [], None
        for s in segs:
            key = s["role"] or s["kind"]
            if cur and cur["key"] == key and key in ("flash", "body", "ease"):
                cur["end"] = s["t"] + s["frames"] / 30
                cur["n"] += 1
            else:
                cur = {"key": key, "t": s["t"], "end": s["t"] + s["frames"] / 30, "n": 1, "clip": s["clip"],
                       "fx": s["fx"]}
                groups.append(cur)
        for g in groups:
            sfx = sorted({n for t, n in plan.get("sfx", []) if g["t"] - 0.05 <= t < g["end"]})
            txt = [x[2] for x in plan.get("texts", []) if g["t"] - 0.01 <= x[0] < g["end"] - 0.01]
            if len(txt) > 4:
                txt = [f"{txt[0]} … {txt[-1]} ({len(txt)} cards)"]
            what = (f"{g['n']} cuts" if g["n"] > 1 else g["clip"]) + (f" ({', '.join(g['fx'])})" if g["fx"] else "")
            L.append(f"| {g['t']:.2f}–{g['end']:.2f} | {g['key']} | {what} | {', '.join(sfx) or '-'} | "
                     f"{' / '.join(txt) or '-'} |")
        L.append("")
    L += ["## Key shots", ""]
    used = {(sg["role"], sg["clip"]) for sg in plan["segments"] if sg.get("role")} if plan else None
    for r in items:
        if r["role"] in KEY_ROLES and (used is None or (r["role"], r["file"]) in used):
            L.append(f"- **{r['role']}**: `{r['file']}`: {'; '.join(r.get('why', []))}")
    if gens:
        L += ["", "## AI-generated shots (Higgsfield, photo → video)", ""]
        for g in gens:
            L.append(f"- #{g['index']} `{g['file']}` → {g['model']}, {g['duration']} s: {g['reason']}")
    if ups:
        L += ["", "## Upscales", ""] + [f"- `{u['file']}`: {u['tool']} → {u['target']} ({u['why']})" for u in ups]
    tags = {}
    for r in items:
        for t in r["tags"]:
            tags[t] = tags.get(t, 0) + 1
    hs = ["#travel", "#" + re.sub(r"\W", "", place.lower()) if place else "#trip"] + \
         [h for t, h in (("underwater", "#underwater"), ("ocean", "#ocean"), ("people", "#friends"),
                         ("golden", "#sunset"), ("place", "#islandlife")) if tags.get(t, 0) >= 3]
    L += ["", "## Post", "", f"**Caption idea:** {sentence or place}. Save it for your next trip.", "",
          "**Hashtags:** " + " ".join(hs[:8]), ""]
    if gens:
        L += ["**Disclosure:** this edit contains AI-animated photos. Use the platform's AI label "
              "(e.g. Instagram's 'AI info') for photorealistic generated footage.", ""]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- commands
def load(a):
    items = json.load(open(a.casting))["items"]
    plan = json.load(open(a.plan)) if getattr(a, "plan", None) else None
    return items, plan


def cmd_draft(a):
    items, plan = load(a)
    os.makedirs(a.out, exist_ok=True)
    notes = []
    for r, slot in animate_candidates(items, plan, a.max):
        ex = exif_facts(r["path"])
        tod = time_of_day(r, ex)
        need = PEOPLE_FIELDS if ("people" in r["tags"] or r.get("faces", 0) > 0) else SCENE_FIELDS
        notes.append({"file": r["file"], "path": r["path"], "role": r["role"], "slot_seconds": slot,
                      "auto": {"tags": r["tags"], "faces": r.get("faces", 0), "time_of_day": tod, **ex},
                      "required": list(need), "people": None, "who": [], "setting": "",
                      **{f: "" for f in NOTE_FIELDS}})
    out = os.path.join(a.out, "vision_notes.json")
    json.dump({"instructions": "Open each photo with the Read tool. Describe ONLY what you see, concretely: subject "
                               "(who/what, how many, where in frame), wardrobe (colours, items), action (what they "
                               "are doing, which way they face), people (how many people you SEE; 0 for none), setting (one of underwater, "
                               "sea_surface, beach, land, indoor, aerial), who (Character Bible IDs of the people in the photo, ONLY as "
                               "the user confirmed them), mood, motion (the believable 3-6 s continuation of "
                               "this exact moment), keep (details that must not change: logos, tattoos, a hat...). "
                               "Never invent people, names or events.", "photos": notes}, open(out, "w"), indent=1)
    print(f"{len(notes)} photos to animate -> fill {out}")
    for n in notes:
        print(f"  {n['file']} ({n['role']}, {n['auto']['time_of_day']}, required: {', '.join(n['required'])})")


def upscale_list(items, plan=None, limit=12):
    """Only what the viewer actually sees for 0.5 s or more (a 2-frame flash never needs it)."""
    on_screen = None
    if plan:
        on_screen = {}
        for sg in plan["segments"]:
            on_screen[sg["clip"]] = on_screen.get(sg["clip"], 0) + sg["frames"] / 30
    ups = []
    for r in items:
        if r["role"] == "reject" or (on_screen is not None and on_screen.get(r["file"], 0) < 0.5):
            continue
        if r["type"] == "photo":
            ex = exif_facts(r["path"])
            w, h = ex.get("width"), ex.get("height")
            if w and min(w, h) < 1440:
                ups.append({"file": r["file"], "tool": "upscale_image", "target": "2k", "width": w, "height": h,
                            "why": f"{w}x{h} is too small for a sharp 1080x1920 crop"})
        else:
            w, h = video_size(r["path"])
            if w and min(w, h) < 1080:
                ups.append({"file": r["file"], "tool": "upscale_video", "target": "topaz 1080p", "width": w,
                            "height": h, "why": f"{w}x{h} is below 1080p"})
    # most important first: key roles, then the longest on screen; capped for cost
    rank = {r["file"]: (r["role"] not in KEY_ROLES, -(on_screen or {}).get(r["file"], 0)) for r in items}
    ups.sort(key=lambda u: rank[u["file"]])
    for u in ups:
        u["seconds_on_screen"] = round((on_screen or {}).get(u["file"], 0), 2)
    return ups[:limit]


def cmd_write(a):
    global ASPECT
    ASPECT = a.aspect
    items, plan = load(a)
    notes = json.load(open(a.notes))["photos"]
    by = {r["file"]: r for r in items}
    def need(n):  # if Claude saw no people, only the scene fields are required
        return SCENE_FIELDS if n.get("people") == 0 else n.get("required", SCENE_FIELDS)
    missing = [f"{n['file']}: {f}" for n in notes for f in need(n) if not str(n.get(f, "")).strip()]
    junk = [n["file"] for n in notes for f in NOTE_FIELDS if re.search(r"<<|TODO|\?\?\?", str(n.get(f, "")))]
    if missing or junk:
        raise SystemExit("vision notes incomplete, look at the photos and fill them first:\n  " +
                         "\n  ".join(missing + [f"{j}: placeholder text" for j in junk]))
    os.makedirs(a.out, exist_ok=True)
    bible = AG.load_bible(a.bible or os.path.join(a.out, "character_bible.json"))
    ap_path = a.approvals or os.path.join(a.out, "approvals.json")
    approvals = json.load(open(ap_path)) if os.path.exists(ap_path) else {}
    reqs, gens, md, blocked, uploads, log = [], [], ["# Generation prompts", ""], [], {}, {}
    cam_moves = {}
    if a.camera_plan and os.path.exists(a.camera_plan):  # the chosen direction's planned move per shot
        for c in json.load(open(a.camera_plan)):
            cam_moves.setdefault(c["file"], c["move"])
    k = 0
    for n in notes:
        r = by[n["file"]]
        errs = AG.check_people(n, bible, approvals)
        if errs:  # never animate an unapproved still or a person who did not agree
            blocked.append((n["file"], errs))
            continue
        ex = exif_facts(r["path"])
        tod = time_of_day(r, ex)
        persons = [bible[pid] for pid in n.get("who") or [] if pid in bible]
        model = choose_model(r, a.premium, n, a.seed_lock)
        try:
            prompt = compose_prompt(r, n, ex, tod, persons, cam_moves.get(n["file"]))
        except ValueError as e:
            raise SystemExit(str(e))
        still = approvals[n["file"]].get("still") or r["path"]
        media = os.path.basename(still)
        uploads[media] = os.path.abspath(still)
        seed = persons[0]["seed"] if persons else None
        req = request_for(k, r, prompt, model, n.get("slot_seconds"), media=media, seed=seed)
        reqs.append(req)
        level = approvals[n["file"]].get("level", "none")
        reason = f"{r['role']} shot; {MODELS[model]['why']}"
        gens.append({"index": k, "file": r["file"], "model": model, "duration": req["params"]["duration"],
                     "reason": reason})
        log[str(k)] = {"file": r["file"], "still": still, "model": model, "prompt": prompt, "level": level,
                       "persons": [p["label"] for p in persons],
                       "seed": seed if MODELS[model].get("seed") else "n/a (this model has no seed parameter)",
                       "attempts": [], "status": "planned"}
        md += [f"## #{k} `{r['file']}` (approved still `{media}`, level {level}) → `{model}` "
               f"({req['params']['duration']} s, 1080p)", "", f"_{reason}_", "", "```", prompt, "```",
               f"{len(prompt)} characters", ""]
        k += 1
    if blocked:
        md += ["## Blocked (not animated: they use the approved still with parallax / Ken Burns instead)", ""]
        md += [f"- `{f}`: " + "; ".join(e) for f, e in blocked]
    if a.bridges:  # optional photo-to-photo transitions between consecutive key photos
        keys = [n for n in notes if by[n["file"]]["role"] in KEY_ROLES]
        for x, y in zip(keys, keys[1:]):
            k = len(reqs)
            rx = by[x["file"]]
            p = (f"Photorealistic single continuous camera move that starts exactly on the first photo and ends exactly "
                 f"on the last photo: {x['subject']} transforms through a natural camera movement (no morphing of "
                 f"people) into {y['subject']}. Smooth gimbal motion, consistent light, real physics, 1080p. Avoid: "
                 f"morphing faces, warped bodies, new people, text, scene cuts.")[:PROMPT_LIMIT]
            if x["file"] not in approvals or y["file"] not in approvals:
                continue
            reqs.append(request_for(k, rx, p, "seedance_2_5", 3.0, end_file=y["file"]))
            gens.append({"index": k, "file": f"{x['file']} → {y['file']}", "model": "seedance_2_5",
                         "duration": reqs[-1]["params"]["duration"], "reason": "bridge transition between two key photos"})
            md += [f"## #{k} bridge `{x['file']}` → `{y['file']}`", "", "```", p, "```", ""]
    ups = upscale_list(items, plan, a.max_upscales)
    for q in reqs:  # bridges reference original files
        for m_ in q["params"]["medias"]:
            nm = re.sub(r"^\{\{media:|\}\}$", "", m_["value"])
            uploads.setdefault(nm, by[nm]["path"] if nm in by else nm)
    people_req = [int(i) for i, e in log.items() if e["persons"]]
    test_first = people_req[0] if people_req else (0 if reqs else None)
    json.dump({"requests": reqs, "upscales": ups, "models": {m: MODELS[m]["why"] for m in {g["model"] for g in gens}},
               "uploads": [{"name": k_, "path": v} for k_, v in sorted(uploads.items())],
               "test_first": test_first, "blocked": [{"file": f, "reasons": e} for f, e in blocked]},
              open(os.path.join(a.out, "generation_plan.json"), "w"), indent=1)
    log_path = os.path.join(a.out, "animation_log.json")
    old = json.load(open(log_path)) if os.path.exists(log_path) else {}
    for i, e in log.items():  # keep attempts already made for the same shot
        if i in old and old[i].get("file") == e["file"]:
            e["attempts"], e["status"] = old[i].get("attempts", []), old[i].get("status", "planned")
    json.dump(log, open(log_path, "w"), indent=1)
    open(os.path.join(a.out, "prompts.md"), "w").write("\n".join(md) + "\n")
    open(os.path.join(a.out, "screenplay.md"), "w").write(
        screenplay(items, plan, a.concept, a.place, a.sentence, gens, ups))
    print(f"wrote {a.out}/screenplay.md, prompts.md, generation_plan.json, animation_log.json: {len(reqs)} generation "
          f"requests ({'test first: #' + str(test_first) if test_first is not None else 'none'}), {len(blocked)} blocked, "
          f"{len(ups)} upscales")
    for f, e in blocked:
        print(f"  BLOCKED {f}: " + "; ".join(e))


def cmd_fill(a):
    plan = json.load(open(os.path.join(a.out, "generation_plan.json")))
    ids = json.load(open(a.media_ids))
    uuid = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")
    bad = [f for f, v in ids.items() if not uuid.match(str(v))]
    if bad:
        raise SystemExit(f"not media UUIDs: {bad}")
    out = json.loads(json.dumps(plan["requests"]))
    for q in out:
        for m in q["params"]["medias"]:
            f = re.sub(r"^\{\{media:|\}\}$", "", m["value"])
            if f not in ids:
                raise SystemExit(f"no media id for {f}: upload it first")
            m["value"] = ids[f]
    json.dump({"requests": out}, open(os.path.join(a.out, "requests_ready.json"), "w"), indent=1)
    print(f"{len(out)} requests ready -> {a.out}/requests_ready.json (send in groups of up to 12)")


def cmd_merge(a):
    data = json.load(open(a.casting))
    items = data["items"]
    story = os.path.dirname(os.path.abspath(a.results))
    plan = json.load(open(os.path.join(story, "generation_plan.json")))
    log_path = os.path.join(story, "animation_log.json")
    log = json.load(open(log_path)) if os.path.exists(log_path) else None
    results = json.load(open(a.results))  # {"0": "/path/gen_000.mp4", ...}
    by = {r["file"]: r for r in items}
    added = 0
    for q in plan["requests"]:
        path = results.get(str(q["index"]))
        entry = (log or {}).get(str(q["index"]))
        if entry is not None:  # quality gate decides: only accepted clips enter the edit
            if entry.get("status") != "accepted":
                print(f"skip #{q['index']}: gate status '{entry.get('status')}' (needs a score >= {AG.PASS_SCORE})")
                continue
            path = entry.get("accepted_video") or path
        if not path or not os.path.exists(path):
            continue
        src = (entry or {}).get("file") or re.sub(r"^\{\{media:|\}\}$", "", q["params"]["medias"][0]["value"])
        base = by.get(src)
        if not base:
            continue
        dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                    "default=nw=1:nk=1", path], capture_output=True, text=True).stdout.strip() or 0)
        new = dict(base)
        name = f"gen{q['index']:02d}_{os.path.splitext(src)[0]}.mp4"  # unique, traceable to its photo
        if name in by:
            print(f"skip {name}: already merged")
            continue
        new.update({"file": name, "path": os.path.abspath(path), "type": "video", "duration": round(dur, 2),
                    "best_t": (entry or {}).get("best_t", 0.4), "peak_motion_t": (entry or {}).get("best_t", min(1.0, dur / 2)),
                    "tags": sorted(set(base["tags"]) | {"generated"}),
                    "why": [f"AI-animated from {src} ({q['params']['model']})"] + base.get("why", []),
                    "generated_from": src, "move_dir": base.get("move_dir", "static")})
        if base["role"] in KEY_ROLES and len(q["params"]["medias"]) == 1:
            base["role"], base["why"] = "flash", [f"its animated version {new['file']} takes the {new['role']} role"]
        else:
            new["role"] = "body"
        items.append(new)
        by[name] = new
        added += 1
    json.dump(data, open(a.casting, "w"), indent=1)
    print(f"merged {added} generated clips into {a.casting}")


def cmd_bible_init(a):
    os.makedirs(os.path.dirname(os.path.abspath(a.bible)), exist_ok=True)
    people = AG.bible_init(a.names.split(","), a.bible)
    print(f"{a.bible}: " + ", ".join(f"{p['id']} = {p['label']}" for p in people) +
          " -> fill consent and level ONLY from the user's answers")


def cmd_approve(a):
    """Record the user's approval of an (enhanced) still. Run only after the user said yes in the conversation."""
    if a.level not in AG.LEVELS:
        raise SystemExit(f"level must be one of {list(AG.LEVELS)}")
    if not os.path.exists(a.still):
        raise SystemExit(f"no such still: {a.still}")
    ap_path = os.path.join(a.out, "approvals.json")
    ap = json.load(open(ap_path)) if os.path.exists(ap_path) else {}
    ap[a.file] = {"approved": True, "still": os.path.abspath(a.still), "level": a.level, "how": a.how,
                  "date": datetime.date.today().isoformat()}
    json.dump(ap, open(ap_path, "w"), indent=1)
    print(f"approved {a.file} -> {a.still} ({a.level})")


def cmd_gate(a):
    log_path = os.path.join(a.out, "animation_log.json")
    log = json.load(open(log_path))
    e = log[str(a.index)]
    attempt = len(e["attempts"]) + 1
    if attempt > AG.MAX_ATTEMPTS:
        raise SystemExit(f"#{a.index} already used {AG.MAX_ATTEMPTS} attempts: use the approved still with parallax")
    m = AG.gate(a.video, e["still"], os.path.join(a.out, "gate"), f"{a.index:02d}_try{attempt}")
    e["attempts"].append({"attempt": attempt, "video": os.path.abspath(a.video), **m, "score": None})
    e["status"] = "awaiting_score"
    json.dump(log, open(log_path, "w"), indent=1)
    print(f"#{a.index} attempt {attempt}: open {m['sheet']} and score 1-10 (identity, skin tone, flicker, eyes, teeth, "
          f"hands, hairline, clothing, natural enhancement)")
    for fl in m["auto_flags"]:
        print(f"  AUTO FLAG: {fl}")


def cmd_score(a):
    log_path = os.path.join(a.out, "animation_log.json")
    log = json.load(open(log_path))
    e = log[str(a.index)]
    if not e["attempts"] or e["attempts"][-1]["score"] is not None:
        raise SystemExit("run gate on the new clip first")
    att = e["attempts"][-1]
    if att["auto_flags"] and a.score >= AG.PASS_SCORE and not a.override:
        raise SystemExit("automatic flags are open: " + "; ".join(att["auto_flags"]) +
                         " -> score below 9, or pass --override with a reason after checking the frames yourself")
    att.update({"score": a.score, "notes": a.notes, "best_t": a.best_t, "override": a.override})
    d = AG.decide(a.score, att["attempt"])
    e["status"] = {"accept": "accepted", "regenerate": "regenerate", "fallback_still": "fallback_still"}[d]
    if d == "accept":
        e["accepted_video"], e["best_t"] = att["video"], a.best_t
    json.dump(log, open(log_path, "w"), indent=1)
    msg = {"accept": f"accepted (best frame at {a.best_t}s: use it as the hold / thumbnail)",
           "regenerate": f"regenerate: refine the prompt with what failed ({a.notes or 'say what failed'}), attempt "
                         f"{att['attempt'] + 1} of {AG.MAX_ATTEMPTS}",
           "fallback_still": "failed 3 times: use the approved still with a parallax or Ken Burns move instead"}[d]
    print(f"#{a.index}: score {a.score} -> {msg}")


def cmd_lastframe(a):
    AG.last_frame(a.video, a.out_image)
    print(f"last frame -> {a.out_image} (upload it as the start_image of the next clip of the same person)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("draft")
    w = sub.add_parser("write")
    for p in (d, w):
        p.add_argument("--casting", required=True)
        p.add_argument("--plan")
        p.add_argument("--out", default="story")
        p.add_argument("--max", type=int, default=8, help="max photos to animate (cost control)")
    w.add_argument("--notes", required=True)
    w.add_argument("--concept")
    w.add_argument("--place", default="")
    w.add_argument("--sentence", default="")
    w.add_argument("--premium", action="store_true", help="cinematic_studio_3_0 for hero shots")
    w.add_argument("--bridges", action="store_true", help="add photo-to-photo transition generations")
    w.add_argument("--max-upscales", type=int, default=12, help="cap on planned upscales (cost control)")
    w.add_argument("--aspect", choices=["9:16", "16:9"], default="9:16", help="platform aspect ratio")
    w.add_argument("--bible", help="character_bible.json (default <out>/character_bible.json)")
    w.add_argument("--approvals", help="approvals.json (default <out>/approvals.json)")
    w.add_argument("--seed-lock", action="store_true", help="people clips on a model with a seed (magi_2)")
    w.add_argument("--camera-plan", help="production/camera_plan.json: use the direction's planned move per shot")
    b = sub.add_parser("bible-init")
    b.add_argument("--bible", default="story/character_bible.json")
    b.add_argument("--names", required=True, help="comma-separated names the user gave")
    v = sub.add_parser("approve")
    v.add_argument("--out", default="story")
    v.add_argument("--file", required=True, help="original photo name in the casting")
    v.add_argument("--still", required=True, help="the enhanced (or original) still the user approved")
    v.add_argument("--level", required=True, help="none | natural | polished")
    v.add_argument("--how", default="approved by the user in the conversation")
    g = sub.add_parser("gate")
    g.add_argument("--out", default="story")
    g.add_argument("--index", type=int, required=True)
    g.add_argument("--video", required=True)
    sc = sub.add_parser("score")
    sc.add_argument("--out", default="story")
    sc.add_argument("--index", type=int, required=True)
    sc.add_argument("--score", type=float, required=True)
    sc.add_argument("--best-t", type=float, default=0.4, help="best expression / posture moment (s)")
    sc.add_argument("--notes", default="")
    sc.add_argument("--override", default="", help="reason, if you scored >= 9 despite an automatic flag")
    lf = sub.add_parser("lastframe")
    lf.add_argument("--video", required=True)
    lf.add_argument("--out-image", required=True)
    f = sub.add_parser("fill")
    f.add_argument("--out", default="story")
    f.add_argument("--media-ids", required=True, help='JSON {"IMG_001.jpg": "<media uuid>", ...}')
    m = sub.add_parser("merge")
    m.add_argument("--casting", required=True)
    m.add_argument("--results", required=True, help='JSON {"<index>": "/path/downloaded.mp4", ...} in the story dir')
    a = ap.parse_args()
    {"draft": cmd_draft, "write": cmd_write, "fill": cmd_fill, "merge": cmd_merge, "bible-init": cmd_bible_init,
     "approve": cmd_approve, "gate": cmd_gate, "score": cmd_score, "lastframe": cmd_lastframe}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
