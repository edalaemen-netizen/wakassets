"""Prompt cards: every image + video prompt the skill writes, complete, self-contained, English, ready to paste.

One card per generated shot (animated photos + missing shots): Shot ID, purpose, image prompt (template), video prompt
(template, time-ordered), negative prompt, settings (tool, aspect, resolution, duration, seed / reference), expected
result, quality-check points, fallback (the real photo with a parallax move). Key shots get 2 variants: SAFE and BOLD.
Every prompt carries a consistency block (copied word for word), a realism block, the negative prompt, a tool adaptation
note and a fix list. Vague words are refused (lint). Then a master prompt sheet in timeline order.
"""
import re
import animation_guard as AG
import editing
import grading
import story_director as SD

VAGUE = re.compile(r"\b(beautiful|amazing|stunning|gorgeous|breathtaking|awesome|incredible|nice|cool|perfect|epic|"
                   r"magical|wonderful|best|pretty|lovely|great|fantastic|insane|dreamy)\b", re.I)
REALISM = ("Realism: real skin texture with pores and natural asymmetry, accurate anatomy and hands, physically correct "
           "light and shadows, no text or logos.")
REALISM_SCENE = ("Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct "
                 "light and shadows, true scale, no text or logos.")


def realism(people):
    return REALISM if people else REALISM_SCENE
NEGATIVE = ("plastic skin, warped hands, extra fingers, melting hair, face drift, flicker, text artifacts, cartoon, "
            "CGI look, oversaturated, HDR halos, duplicated people")
KEY_ROLES = {"hook", "opener", "drop", "finale", "outro", "hero_people", "hero_place", "hero_ocean", "establishing"}
TOOLS = {
    "Higgsfield": "Use the photo as start_image (models: Seedance 2.5 scenes, Hailuo faces, MAGI-2 when a seed is needed). "
                  "No separate negative field: keep the 'Avoid:' sentence at the end. Keep the prompt under ~1,500 "
                  "characters (check the model with models_explore get). Show the credit estimate first.",
    "Kling": "Image-to-video: upload the start frame; paste the video prompt; put the negative list in the negative-prompt "
             "field. Use 'Professional' quality for faces. Check the current prompt limit in the app.",
    "Runway": "Image-to-video (start frame) + text. Describe camera and motion first, in plain present tense; no "
              "negative field, so write the realism block positively ('hands relaxed, five fingers').",
    "Luma": "Upload the start frame (and an end frame if you have one); short, concrete camera language works best; add "
            "the negatives as 'no …' phrases sparingly.",
    "Midjourney": "Image prompt only: paste the image prompt, then parameters: `--ar <ratio> --style raw --no text, logo, "
                  "watermark, extra fingers`; add your reference photo URL with the character/omni reference parameter "
                  "your version supports (e.g. --cref in v6, --oref in v7). Long prompts get diluted: front-load subject + light.",
    "Stable Diffusion / ComfyUI": "Positive field = image prompt; negative field = negative prompt. CLIP reads ~75 tokens "
                                  "per chunk: subject, light and camera first; weight key terms (term:1.2). For identity "
                                  "use IP-Adapter / InstantID with your photo; for video use Wan or LTX-Video "
                                  "image-to-video with the start frame.",
}
FIX = {
    "people": [("face drifts from the photo", "add: 'the face stays identical to the start frame in every frame: same "
                "jawline, same eye shape, same nose, same hairline'"),
               ("hands warp or gain fingers", "add: 'hands relaxed and partly out of frame, five fingers each, no hand "
                "crossing the face'"),
               ("plastic, smoothed skin", "add: 'visible pores, uneven natural skin texture, small natural blemishes kept, "
                "no smoothing'")],
    "underwater": [("fish or coral morph into shapes", "add: 'every fish keeps its body shape and fin count; coral is "
                    "rigid and does not move'"),
                   ("water looks like smoke", "add: 'clear water with suspended particles, caustic light on the "
                    "seabed, blue-green falloff with depth'"),
                   ("camera floats unrealistically fast", "add: 'slow diver-speed camera, 0.3 m per second'")],
    "ocean": [("water moves like jelly", "add: 'water obeys real physics: small waves, droplets fall with gravity, foam "
               "dissolves'"),
              ("horizon bends", "add: 'horizon stays perfectly straight and level'"),
              ("boats or people appear from nowhere", "add: 'no new objects or people enter the frame'")],
    "land": [("buildings or plants warp", "add: 'all structures keep fixed geometry; only the camera moves'"),
             ("leaves move too much", "add: 'leaves move gently in a light breeze, 1-2 cm sway'"),
             ("invented landmarks or signs", "add: 'only the elements visible in the reference photo; no signs, no "
              "text'")],
}


def lint(text):
    bad = sorted({m.group(0).lower() for m in VAGUE.finditer(text)})
    return bad


def setting_of(item, note):
    st = (note or {}).get("setting") or SD.guess_setting(set(item.get("tags", [])))
    return {"sea_surface": "ocean", "beach": "ocean", "aerial": "ocean", "indoor": "land"}.get(st, st)


def camera_spec(ex, setting):
    assumed = not ex.get("camera")
    body = ex.get("camera") or ("action camera in an underwater housing" if setting == "underwater" else
                                "modern smartphone main camera")
    lens = (f"{ex['focal_35mm']}mm-equivalent" if ex.get("focal_35mm") else f"{ex['focal_mm']}mm" if ex.get("focal_mm")
            else "16mm-equivalent wide" if setting == "underwater" else "24mm-equivalent")
    ap = f"f/{ex['aperture']}" if ex.get("aperture") else "f/1.8"
    iso = f"ISO {ex['iso']}" if ex.get("iso") else ("ISO 200" if setting == "underwater" else "ISO 50")
    sh = f"{ex['shutter']} s" if ex.get("shutter") else "1/1000 s"
    fnum = float(ap.split("/")[1]) if "/" in ap else 1.8
    dof = ("shallow depth of field, soft round bokeh in the background" if fnum <= 2.8 else
           "moderate depth of field" if fnum <= 5.6 else "deep focus, everything sharp")
    return f"{body}, {lens} lens, {ap}, {iso}, {sh}" + (" (assumed: no EXIF in the photo)" if assumed else ""), dof


def image_prompt(item, note, ex, tod, look, size, aspect, consistency, people=False):
    setting = setting_of(item, note)
    cam, dof = camera_spec(ex, setting)
    L = grading.LOOKS.get(look, {})
    light = SD.SETTINGS.get(note.get("setting") or "", {}).get("light") or SD.LIGHT.get(tod, SD.LIGHT["day"])
    wardrobe = note.get("wardrobe") if SD.filled(note.get("wardrobe")) else None
    parts = [
        f"{SD.sentence(note['subject'])}.",
        f"Action and pose: {SD.sentence(note['action'])}." if SD.filled(note.get("action")) else None,
        f"Expression and gaze: {SD.sentence(note['expression'])}." if SD.filled(note.get("expression")) else None,
        f"Wardrobe: {SD.sentence(wardrobe)}." if wardrobe else None,
        f"Location: {SD.sentence(note['location_detail'])}." if SD.filled(note.get("location_detail")) else None,
        f"Time and weather: {tod} light, {SD.sentence(note['weather']) if SD.filled(note.get('weather')) else 'weather as in the reference photo'}.",
        f"Light: {light}; colour temperature as in the photo (grade target {L.get('kelvin', 'neutral')}); shadows as in "
        f"the reference.",
        f"Composition: {size} shot, {SD.sentence(note['angle']) if SD.filled(note.get('angle')) else 'camera angle as in the reference photo'}, "
        f"rule of thirds, clear foreground, midground subject, background as in the reference.",
        f"Camera: {cam}; {dof}.",
        f"Colour: {L.get('desc', 'natural colours matching the reference').split(':')[0]}; grain {L.get('grain', 'fine')}.",
        "Imperfections: slight sensor noise in the shadows, natural lens vignetting, small real-world irregularities.",
        f"Aspect ratio {aspect}.",
        consistency, realism(people)]
    return " ".join(p for p in parts if p)


def video_prompt(item, note, move, speed, tod, duration, aspect, consistency, persons, bold=False):
    setting = setting_of(item, note)
    tl = note.get("timeline") if isinstance(note.get("timeline"), list) and len(note["timeline"]) == 3 else None
    act = SD.sentence(note["action"]) if SD.filled(note.get("action")) else "the scene holds its moment"
    mot = SD.sentence(note["motion"]) if SD.filled(note.get("motion")) else "subtle natural motion"
    end = SD.sentence(note["end_frame"]) if SD.filled(note.get("end_frame")) else "settles into a calm frame close to the start composition"
    d = int(duration)
    t1, t2 = max(1, round(d * 0.4)), max(2, round(d * 0.8))
    steps = tl or [f"0-{t1}s: {act}", f"{t1}-{t2}s: {mot}", f"{t2}-{d}s: {end}"]
    # SAFE = the lowest-risk move; BOLD = the direction's planned move (face-safe for people)
    if not bold:
        cam, speed = ("slow push-in" if persons or setting != "land" else "gentle parallax dolly"), "slow"
    else:
        cam = SD.CAMERA_PROMPT.get(move, "slow push-in")
        if persons and move not in SD.FACE_SAFE:
            cam = "push-in that accelerates on the last second"
        elif cam in ("slow push-in", "gentle parallax dolly"):
            cam = {"slow push-in": "push-in that accelerates on the last second",
                   "gentle parallax dolly": "faster parallax dolly"}[cam]
    focus = ("rack focus from the foreground to the subject at 2s" if move == "rack focus" else
             "focus locked on the subject, natural slight focus breathing")
    env = SD.SETTINGS.get(note.get("setting") or ("underwater" if setting == "underwater" else "land"), {}).get("env", "")
    parts = [f"Start frame: the provided reference photo, exactly. Timeline: {'; '.join(steps)}.",
             f"Camera: {cam}, {speed} speed. Lens: {focus}.",
             f"Light: constant {tod} light, no relighting; light direction and colour temperature as in the start frame.",
             f"Environment: {env}." if env else None,
             "Physics: real gravity, mass and inertia; no morphing between frames.",
             f"Format: {d}s, 24 fps, {aspect}, 180-degree shutter natural motion blur.",
             f"End frame: {end}.",
             consistency,
             (AG.POSITIVE[0].upper() + AG.POSITIVE[1:] + ".") if persons else None,
             realism(bool(persons) or (note.get("people") or 0) > 0)]
    return " ".join(p for p in parts if p)


def consistency_block(persons, note, look):
    chars = " ".join(f"Character {AG.bible_block(p)}" for p in persons)
    loc = f"Location: {SD.sentence(note['location_detail'])}." if SD.filled(note.get("location_detail")) else \
        f"Location: as in the reference photo: {SD.sentence(note['subject'])}."  # copied word for word
    return f"Consistency: {chars + ' ' if chars else ''}{loc} Grade: {look}. Same seed and reference for every clip of this scene."


def cards(items, plan_shots, notes, requests, missing, camera_plan, look, aspect, bible, anim_log, motion=None):
    """Build cards in timeline order. Returns (cards, problems). motion: {source file or missing id: motion ref}
    from motion_reference.build; when present the Blender blockout drives the movement and the text-only
    prompts become the fallback."""
    motion = motion or {}
    by = {r["file"]: r for r in items}
    note_by = {n["file"]: n for n in notes}
    cam_by = {}
    for c in camera_plan or []:
        cam_by.setdefault(c["file"], c)
    first_t = {}
    for s in plan_shots:
        for c in s.get("clips", []):
            first_t.setdefault(c, s)
    out, probs = [], []
    for q in requests:
        src = (anim_log.get(str(q["index"])) or {}).get("file")  # the log records which photo each request animates
        if not src or src not in by or src not in note_by:
            continue
        r, n = by[src], note_by[src]
        ex = SD.exif_facts(r["path"])
        tod = SD.time_of_day(r, ex)
        persons = [bible[p] for p in n.get("who") or [] if p in bible]
        sh = first_t.get(src)
        c = cam_by.get(src, {})
        move, speed = c.get("move", "push-in"), c.get("speed", "slow")
        size = editing.shot_size(r)
        cons = consistency_block(persons, n, look)
        dur = q["params"].get("duration", 5)
        key = r["role"] in KEY_ROLES
        people = bool(persons) or (n.get("people") or 0) > 0
        img = image_prompt(r, n, ex, tod, look, size, aspect, cons, people)
        vids = [("SAFE", video_prompt(r, n, move, speed, tod, dur, aspect, cons, persons),
                 "use first: slow, lowest risk of drift; matches the real footage")]
        if key:
            vids.append(("BOLD", video_prompt(r, n, move, speed, tod, dur, aspect, cons, persons, bold=True),
                         f"the direction's move ({move}): use if SAFE feels static and the gate score stays ≥ 9"))
        kind = "people" if persons or (n.get("people") or 0) > 0 else setting_of(r, n)
        vids = with_motion(vids, motion.get(src))
        out.append(make_card(f"S{sh['n'] if sh else '?'}-{src}", sh, r, img, vids, q, kind, key, src, dur, aspect,
                             mref=motion.get(src)))
    for m in missing:
        n = {"subject": m["prompt"].split(": ", 1)[1].split(", of the SAME")[0], "action": "none",
             "motion": "slow camera move only", "setting": m.get("setting")}
        img = (f"{m['prompt'].split(' Use only')[0]} Use only elements visible in the references. Composition: wide shot, "
               f"rule of thirds. Camera: modern smartphone or drone, 24mm-equivalent, f/2.8, ISO 50, 1/1000 s; deep focus. "
               f"Colour: {look}. Aspect ratio {aspect}. {REALISM_SCENE}")
        cons = f"Consistency: same location, light and colour as reference photos {', '.join(m['refs'])}. Grade: {look}."
        vids = [("SAFE", f"Start frame: the approved generated still. Timeline: 0-2s: the camera begins a "
                         f"{m['prompt'].split('Camera: ')[1].split(';')[0]}; 2-4s: the movement continues at constant "
                         f"speed; 4-5s: it settles. Lens: deep focus. Light: constant. Physics: real. Format: 5s, 24 fps, "
                         f"{aspect}, natural motion blur. End frame: the wide view held. {cons} {REALISM_SCENE}",
                 "use first"),
                ("BOLD", f"Start frame: the approved generated still. Timeline: 0-2s: a faster drone-style rise; 2-4s: "
                         f"reveal of the wider place; 4-5s: hold. Lens: deep focus. Light: constant. Physics: real. Format: "
                         f"5s, 24 fps, {aspect}, natural motion blur. End frame: the widest view. {cons} {REALISM_SCENE}",
                 "use as the opener if SAFE is too calm")]
        q = {"params": dict(m["paid"]["params"], model=m["paid"]["model"])}
        vids = with_motion(vids, motion.get(m["id"]))
        out.append(make_card(f"{m['id']}-{m['kind']}", None, {"role": "establishing"}, img, vids, q,
                             m.get("setting", "land"), True, ", ".join(m["refs"]), 5, aspect, refs=m["refs"],
                             mref=motion.get(m["id"])))
    for c in out:
        for field in ("image_prompt",) + tuple(f"video_{v[0]}" for v in c["videos"]):
            text = c["image_prompt"] if field == "image_prompt" else next(v[1] for v in c["videos"] if f"video_{v[0]}" == field)
            bad = lint(text)
            if bad:
                probs.append(f"{c['id']} {field}: vague words {bad}: rewrite the vision note concretely")
    return out, probs


def with_motion(vids, mr):
    """The Blender motion reference goes first; the text-only prompts stay as the fallback."""
    if not mr or mr.get("blocked") or not mr.get("request"):
        return vids
    body = mr["request"]["body"]
    text = body.get("prompt") or (f"(no prompt: {mr['request']['model']} takes the reference image + "
                                  f"{mr['id']}_motion.mp4 only; scene from the image)")
    return [("MOTION-REF", text, f"use first: the movement comes from the Blender blockout {mr['id']} "
                                 f"({mr['spec']['route']}); see motion_refs/motion_refs.md")] + \
        [(n, t, "text-only fallback (if the motion route is unavailable or fails the gate): " + w) for n, t, w in vids]


def make_card(cid, sh, r, img, vids, q, kind, key, src, dur, aspect, refs=None, mref=None):
    p = q["params"]
    fixes = FIX.get(kind, FIX["land"])
    return {"id": cid, "t": sh["t"] if sh else 0.0, "tc": editing.tc(sh["t"]) if sh else "missing shot",
            "purpose": ({"hook": "stop the scroll", "opener": "say where we are", "drop": "release the build",
                         "finale": "the payoff", "outro": "strong last frame", "hero_place": "postcard of the place",
                         "hero_ocean": "a moment of wonder", "hero_people": "the emotional peak",
                         "establishing": "show where we are (missing from the gallery)"}.get(r.get("role"), "keep the rhythm")
                        + (f" · role {r.get('role')} · at {editing.tc(sh['t'])}" if sh else "")),
            "image_prompt": img, "videos": vids, "negative": NEGATIVE,
            "settings": {"tool": "Higgsfield " + p.get("model", "?"), "aspect": aspect, "resolution": p.get("resolution", "1080p"),
                         "duration": f"{dur}s", "seed/reference": (f"seed {p['seed']}" if "seed" in p else "no seed on this model")
                         + f"; reference: {src}"},
            "expected": "the reference moment continues for a few seconds with natural motion; identity, light and grade "
                        "unchanged",
            "qc": ["start frame matches the reference exactly", "identity / shapes stable at start, middle, end",
                   "no flicker, no warping hands or structures", "light direction unchanged", "gate score ≥ 9"],
            "fallback": f"use the real photo ({src}) with a 2.5D parallax move (Blender) or a push-in", "fixes": fixes,
            "key": key, "motion_ref": (f"{mref['id']}: {mref['summary']} → {mref['spec']['route']}"
                                       + (" (BLOCKED: " + mref["blocked"][0] + ")" if mref.get("blocked") else "")
                                       if mref else None)}


def render_cards(cs, probs):
    L = ["# Prompt cards", "", "One card per generated shot. The movement comes from a Blender motion reference (MOTION-REF: "
         "grey blockout video + the real reference image) whenever one exists; the text-only prompts are the fallback: "
         "SAFE first, BOLD only for key shots that look static. Nothing paid runs before the credit estimate is "
         "approved.", ""]
    if probs:
        L += ["**Lint problems (fix before use):**"] + [f"- {p}" for p in probs] + [""]
    for c in cs:
        L += [f"## {c['id']}  ·  {c['tc']}", "", f"**Purpose:** {c['purpose']}", ""]
        if c.get("motion_ref"):
            L += [f"**Motion reference (Blender):** {c['motion_ref']}", ""]
        L += [
              "**Image prompt (start frame / still)**", "```", c["image_prompt"], "```"]
        for name, text, when in c["videos"]:
            L += [f"**Video prompt ({name})**: {when}", "```", text, "```"]
        L += ["**Negative prompt**", "```", c["negative"], "```", "**Settings:** " +
              " · ".join(f"{k}: {v}" for k, v in c["settings"].items()), f"**Expected result:** {c['expected']}",
              "**Quality-check points:** " + "; ".join(c["qc"]), f"**Fallback:** {c['fallback']}", "", "**Fix list:**"]
        L += [f"- If {a}: {b}" for a, b in c["fixes"]]
        L += ["", "**Tool adaptation:**"] + [f"- **{k}:** {v}" for k, v in TOOLS.items()] + [""]
    return "\n".join(L) + "\n"


def master_sheet(cs):
    L = ["# Master prompt sheet (timeline order)", "", "| Timecode | Shot | Tool | Variant | Prompt to paste |",
         "|---|---|---|---|---|"]
    for c in sorted(cs, key=lambda c: c["t"]):
        for name, text, _ in c["videos"]:
            L.append(f"| {c['tc']} | {c['id']} | {c['settings']['tool']} | {name} | {text.replace('|', '/')} |")
    L += ["", f"Negative prompt for every row: `{NEGATIVE}`"]
    return "\n".join(L) + "\n"
