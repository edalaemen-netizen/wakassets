"""Look enhancement + animation guard: consent, approval, Character Bible, prompt blocks, quality gate, log.

Universal (works for any person). Rules implemented here:
  1. Enhance before animating: only APPROVED stills (story/approvals.json) can be animated.
  2. Same enhancement level in every frame (the level is written into every prompt).
  3. Mandatory positive / negative blocks in every image-to-video prompt with people (verbatim below).
  4. Flattering motion: slow push-ins, gentle parallax, soft orbit, subtle handheld; no fast zooms near faces.
  5. Consistency: the same reference still, seed (where the model supports one), Character Bible block and level for
     every clip of the same person; last frame of a clip can start the next (lastframe).
  6. Quality gate: start / middle / end frames vs the approved still, automatic stability metrics, a 1-10 score;
     < 9 is regenerated (max 3 attempts), then the approved still with parallax / Ken Burns is used instead.
  7. Consent and cost: only people who agreed, at the level each chose; names never leave this machine (prompts use
     "Person A/B/..."); every animated shot is logged (prompt, seed, level, score) for the credits sheet.
"""
import json, os, subprocess, zlib

POSITIVE = ("same person as the reference, identical face, skin tone, hair and clothing, natural skin texture, "
            "natural blink, subtle micro-movements, realistic motion, consistent lighting, slow motivated camera movement")
NEGATIVE = ("face morphing, identity drift, plastic skin, over-smoothed skin, flickering skin tone, changing eye color, "
            "warped hands, extra fingers, melting hair, cartoon, CGI look, stretched face")

# what each person may choose; nothing ever reshapes a face or body
LEVELS = {
    "none": {"desc": "no retouch at all, original photo",
             "ops": [], "prompt": "no retouching, exactly the original photo's look"},
    "natural": {"desc": "light correction only: exposure, white balance, colour, straighten, noise",
                "ops": ["auto-tone", "white balance", "exposure", "straighten", "denoise"],
                "prompt": "natural light correction only, no skin retouching"},
    "polished": {"desc": "natural + remove temporary blemishes, soften under-eye shadows slightly, tidy stray hairs; "
                         "pores, freckles, lines, moles, scars, skin tone and body shape stay",
                 "ops": ["natural ops", "heal temporary blemishes", "soften under-eye shadows <=20 %", "stray hairs"],
                 "prompt": "lightly polished still, real skin texture and pores kept identical in every frame"},
}

FLATTER = {  # camera moves for shots with people
    "hook": "slow push-in with subtle handheld",
    "drop": "subtle handheld follow of the action, no fast zoom near faces",
    "hero_people": "slow push-in",
    "finale": "soft slow orbit or gentle pull-back keeping everyone in frame",
    "outro": "gentle parallax pull-back",
    "char": "slow push-in ending on a near-still frame",
    "pause": "nearly still frame, barely perceptible push-in",
}
FLATTER_DEFAULT = "gentle parallax with subtle handheld"
PASS_SCORE, MAX_ATTEMPTS = 9, 3


# ---------------------------------------------------------------- Character Bible
def letter(i):
    return "Person " + "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[i % 26] + ("" if i < 26 else str(i // 26))


def bible_init(names, path):
    people = [{"id": f"P{i + 1}", "label": letter(i), "name": n.strip(), "consent_appear": None,
               "consent_animate": None, "consent_enhance": None, "enhancement_level": None, "appearance": "",
               "reference_stills": [], "seed": seed_for(f"P{i + 1}")} for i, n in enumerate(names) if n.strip()]
    json.dump({"instructions": "Fill ONLY from the user's answers (consent, level) and from the approved stills "
                               "(appearance: visible traits, e.g. hair, facial hair, skin tone and undertone as seen, "
                               "build, clothing). Never infer ethnicity or anything not visible. Names stay local: "
                               "prompts use the label.", "people": people}, open(path, "w"), indent=1)
    return people


def load_bible(path):
    if not path or not os.path.exists(path):
        return {}
    return {p["id"]: p for p in json.load(open(path))["people"]}


def seed_for(pid):
    return zlib.crc32(pid.encode()) % 4294967295


def bible_block(p):
    lvl = LEVELS.get(p.get("enhancement_level") or "none", LEVELS["none"])["prompt"]
    return f"{p['label']}: {p['appearance'].strip().rstrip('.')}; {lvl}."


def check_people(note, bible, approvals):
    """Errors that block animating this photo. Empty list = allowed."""
    errs = []
    f = note["file"]
    if not approvals.get(f, {}).get("approved"):
        errs.append(f"{f}: the source still is not approved (enhance → show → approve first)")
    n = note.get("people")
    if isinstance(n, int) and n > 0:
        who = note.get("who") or []
        if len(who) < n:
            errs.append(f"{f}: {n} people visible but only {len(who)} identified in 'who' (ask the user who they are; "
                        f"unknown bystanders cannot be animated)")
        for pid in who:
            p = bible.get(pid)
            if not p:
                errs.append(f"{f}: {pid} is not in the Character Bible")
                continue
            if p.get("consent_animate") is not True:
                errs.append(f"{f}: {p['label']} has not agreed to be animated")
            if not p.get("appearance", "").strip():
                errs.append(f"{f}: {p['label']} has no appearance block (write it from the approved still)")
            lvl = approvals.get(f, {}).get("level")
            if lvl and p.get("enhancement_level") and LEVELS_ORDER.index(lvl) > LEVELS_ORDER.index(p["enhancement_level"]):
                errs.append(f"{f}: still enhanced at '{lvl}' but {p['label']} chose '{p['enhancement_level']}'")
    return errs


LEVELS_ORDER = ["none", "natural", "polished"]


# ---------------------------------------------------------------- quality gate
def _frame(video, t, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{max(0.0, t):.3f}", "-i", video, "-frames:v", "1", out],
                   check=True)
    return out


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def _face_chroma(img, fd):
    import cv2
    g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    det = fd.detectMultiScale(g, 1.12, 6, minSize=(24, 24)) if fd is not None else []
    if len(det) == 0:
        return 0, None
    x, y, w, h = max(det, key=lambda d: d[2] * d[3])
    roi = cv2.cvtColor(img[y + h // 4:y + 3 * h // 4, x + w // 4:x + 3 * w // 4], cv2.COLOR_BGR2YCrCb)
    return len(det), (float(roi[..., 1].mean()), float(roi[..., 2].mean()))


def gate(video, still, outdir, tag):
    """Start / middle / end frames next to the approved still + stability metrics. Claude scores the sheet 1-10."""
    import cv2
    import numpy as np
    os.makedirs(outdir, exist_ok=True)
    d = duration(video)
    frames = [_frame(video, d * f, os.path.join(outdir, f"{tag}_{n}.png"))
              for f, n in ((0.03, "start"), (0.5, "middle"), (0.95, "end"))]
    path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
    fd = cv2.CascadeClassifier(path) if os.path.exists(path) else None
    imgs = [cv2.imread(still)] + [cv2.imread(f) for f in frames]
    if any(i is None for i in imgs):
        raise SystemExit("could not read the still or the extracted frames")
    faces, chroma = zip(*[_face_chroma(i, fd) for i in imgs])
    drift = None
    if chroma[0] is not None and all(c is not None for c in chroma[1:]):
        drift = max(abs(c[0] - chroma[0][0]) + abs(c[1] - chroma[0][1]) for c in chroma[1:])
    cap = cv2.VideoCapture(video)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    lum = []
    for k in range(min(24, max(1, n))):
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(k * max(1, n) / 24))
        ok, fr = cap.read()
        if ok:
            lum.append(float(cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).mean()))
    cap.release()
    flicker = float(np.std(np.diff(lum))) if len(lum) > 2 else 0.0
    flags = []
    if faces[0] and any(f != faces[0] for f in faces[1:]):
        flags.append(f"face count changes {list(faces)} (identity drift, a face lost or an extra face)")
    if drift is not None and drift > 8:
        flags.append(f"skin chroma drifts {drift:.1f} from the approved still (skin tone not stable)")
    if flicker > 3.0:
        flags.append(f"luma flicker {flicker:.2f} (enhancement or exposure pulsing)")
    h = 420
    tiles = []
    for img, label in zip(imgs, ("APPROVED STILL", "START", "MIDDLE", "END")):
        t = cv2.resize(img, (int(img.shape[1] * h / img.shape[0]), h))
        cv2.putText(t, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2, cv2.LINE_AA)
        tiles.append(t)
    sheet = os.path.join(outdir, f"{tag}_gate.jpg")
    cv2.imwrite(sheet, cv2.hconcat(tiles))
    return {"sheet": sheet, "frames": frames, "faces": list(faces), "skin_drift": None if drift is None else round(drift, 2),
            "flicker": round(flicker, 3), "auto_flags": flags}


def decide(score, attempt):
    if score >= PASS_SCORE:
        return "accept"
    if attempt < MAX_ATTEMPTS:
        return "regenerate"
    return "fallback_still"


def last_frame(video, out):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.08", "-i", video, "-frames:v", "1", "-q:v", "2", out],
                   check=True)
    return out
