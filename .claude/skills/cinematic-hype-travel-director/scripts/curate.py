#!/usr/bin/env python3
"""Curate a pile of travel photos and videos for a Pulse edit: score, tag, cast, explain.

Usage:
  python3 curate.py MEDIA_DIR --out casting/ [--music song.mp3]

What it does, per photo/video:
  * Technical score: sharpness, exposure (no blown/crushed frames), contrast, colour richness.
  * Vision tags: underwater, ocean, people (faces/skin), place (foliage, streets, land), action (motion
    energy), plus calm/wide.
  * Best moment: the 1.5 s window with the best quality+energy in each video, and the peak-motion moment.
  * Near-duplicate removal (perceptual hash): the weaker twin is rejected.
  * Casting: the editor's logic picks the OPENER, three HERO holds (ocean/people/place), the bars PAUSE
    shot, the DROP shot, the OUTRO, the flash-burst pools and the body pool, and gives a reason for each pick.

Writes casting/casting.json (read by build_edit.py --casting), casting/report.md and
casting/board_*.jpg (a visual casting board that Claude reviews before rendering).
Requires: numpy, opencv-python-headless (<5, for the bundled face detector).
"""
import argparse, json, math, os, sys

import numpy as np

try:
    import cv2
except ImportError:
    raise SystemExit("pip install 'opencv-python-headless<5' numpy")

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".mts")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
SAMPLE_FPS = 4
WORK_W = 320
ENERGY_NORM = 0.25  # residual subject motion that counts as "full action" (calibrated on real reel footage)

_face = None


def face_detector():
    global _face
    if _face is None:
        path = os.path.join(cv2.data.haarcascades, "haarcascade_frontalface_default.xml")
        _face = cv2.CascadeClassifier(path) if os.path.exists(path) else False
    return _face


def resize(img, w=WORK_W):
    h = int(img.shape[0] * w / img.shape[1])
    return cv2.resize(img, (w, max(2, h)), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------- per-frame vision
def frame_metrics(bgr):
    small = resize(bgr)
    gray = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV)
    H, S, V = hsv[..., 0].astype(np.float32), hsv[..., 1].astype(np.float32), hsv[..., 2].astype(np.float32)
    lap = cv2.Laplacian(gray, cv2.CV_64F).var()
    sharp = float(np.clip((math.log10(lap + 1) - 1.0) / 2.0, 0, 1))          # var 10 -> 0, 1000 -> 1
    b = V.mean() / 255
    hi, lo = float((V > 250).mean()), float((V < 12).mean())
    expo = float(np.clip(1 - 2.2 * max(0, abs(b - 0.52) - 0.16) - 2.5 * hi - 2.5 * lo, 0, 1))
    contrast = float(np.clip(gray.std() / 60, 0, 1))
    B, G, R = [small[..., i].astype(np.float32) for i in range(3)]
    rg, yb = R - G, 0.5 * (R + G) - B
    colorful = float(np.clip((math.hypot(rg.std(), yb.std()) + 0.3 * math.hypot(rg.mean(), yb.mean())) / 90, 0, 1))
    sat = S > 60
    water = float((sat & (H >= 80) & (H <= 130)).mean())
    green = float((sat & (H >= 33) & (H < 80)).mean())
    golden = float(((S > 90) & (H >= 5) & (H <= 25) & (V > 110)).mean())  # warm sun, sunset sky, golden skin
    ycc = cv2.cvtColor(small, cv2.COLOR_BGR2YCrCb)
    skin = float(((ycc[..., 1] > 140) & (ycc[..., 1] < 175) & (ycc[..., 2] > 85) & (ycc[..., 2] < 125)
                  & (V > 60) & (S > 45)).mean())
    white = float(((S < 35) & (V > 190)).mean())  # sky, clouds, sand, boats: absent underwater
    rb = float(R.mean() / (B.mean() + 1))
    faces, face_area = 0, 0.0
    fd = face_detector()
    if fd is not False:
        f480 = cv2.cvtColor(resize(bgr, 720), cv2.COLOR_BGR2GRAY)  # 720 px wide: small faces in group shots
        det = fd.detectMultiScale(f480, scaleFactor=1.12, minNeighbors=6, minSize=(22, 22))
        faces = len(det)
        if faces:
            face_area = float(max(w * h for (_, _, w, h) in det) / (f480.shape[0] * f480.shape[1]))
    quality = 0.38 * sharp + 0.27 * expo + 0.18 * colorful + 0.17 * contrast
    # horizon tilt: dominant long near-horizontal line angle (degrees); None if no clear line
    tilt = None
    edges = cv2.Canny(gray, 60, 160)
    lines = cv2.HoughLinesP(edges, 1, np.pi / 360, threshold=80, minLineLength=gray.shape[1] // 2, maxLineGap=6)
    if lines is not None:
        angs = [math.degrees(math.atan2(y2 - y1, x2 - x1)) for x1, y1, x2, y2 in lines[:, 0]]
        angs = [a for a in angs if abs(a) < 20]
        if len(angs) >= 3 and np.std(angs) < 1.5:  # several long lines that agree = a real horizon
            tilt = float(np.median(angs))
    hue = float(np.median(H[S > 60])) if (S > 60).any() else -1.0
    dh = cv2.resize(gray, (9, 8), interpolation=cv2.INTER_AREA)
    dhash = int("".join("1" if x else "0" for x in (dh[:, 1:] > dh[:, :-1]).flatten()), 2)
    return {"tilt": tilt, "hue": hue, "sharp": sharp, "expo": expo, "contrast": contrast, "colorful": colorful, "water": water,
            "green": green, "golden": golden, "skin": skin, "white": white, "rb": rb, "faces": faces, "face_area": face_area,
            "quality": quality, "dhash": dhash, "gray": cv2.GaussianBlur(gray, (5, 5), 0)}


def read_video(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        return None, 0, []
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    dur = n / fps if n else 0
    step = max(1, int(round(fps / SAMPLE_FPS)))
    frames, i = [], 0
    while True:
        ok = cap.grab()
        if not ok:
            break
        if i % step == 0:
            ok, fr = cap.retrieve()
            if ok:
                frames.append((i / fps, fr))
        i += 1
        if len(frames) > 600:  # cap work at ~150 s per clip
            break
    cap.release()
    if not dur:
        dur = i / fps
    return fps, dur, frames


# ---------------------------------------------------------------- per-item analysis
def analyse(path):
    name = os.path.basename(path)
    is_img = name.lower().endswith(IMAGE_EXT)
    if is_img:
        img = cv2.imread(path)
        if img is None:
            return None
        m = frame_metrics(img)
        ms, times, motion, cam, dur, dirs, fps = [m], [0.0], [0.0], [0.0], 0.0, [], 0
        thumb = img
    else:
        fps, dur, frames = read_video(path)
        if not frames:
            return None
        ms = [frame_metrics(f) for _, f in frames]
        times = [t for t, _ in frames]
        motion, cam, dirs = [0.0], [0.0], []
        for a, b in zip(ms, ms[1:]):
            ga, gb = a["gray"].astype(np.float32), b["gray"].astype(np.float32)
            (dx, dy), _ = cv2.phaseCorrelate(ga, gb)
            M = np.float32([[1, 0, dx], [0, 1, dy]])
            al = cv2.warpAffine(ga, M, (ga.shape[1], ga.shape[0]))
            m = int(max(abs(dx), abs(dy))) + 4
            res = np.abs(al[m:-m, m:-m] - gb[m:-m, m:-m]).mean() / 255 if ga.shape[0] > 2 * m + 4 else 0
            motion.append(float(res))
            cam.append(float(math.hypot(dx, dy) / ga.shape[1]))
            dirs.append((dx, dy))
        if len(motion) > 1:
            motion[0], cam[0] = motion[1], cam[1]
    q = np.array([m["quality"] for m in ms])
    mo = np.array(motion)
    energy_frame = np.clip(mo / ENERGY_NORM, 0, 1)   # subject/action motion
    camf = np.clip(np.array(cam) / 0.04, 0, 1)         # camera travel (pans, drone, POV)
    win = max(1, min(len(ms), int(1.5 * SAMPLE_FPS)))
    best_i, best_s = 0, -1
    for i in range(0, len(ms) - win + 1):
        s = q[i:i + win].mean() + 0.25 * energy_frame[i:i + win].mean()
        if s > best_s:
            best_i, best_s = i, s
    seg = ms[best_i:best_i + win]
    avg = lambda k: float(np.mean([m[k] for m in seg]))
    peak_i = int(np.argmax(mo)) if len(mo) else 0
    rec = {
        "file": name, "path": os.path.abspath(path), "type": "photo" if is_img else "video",
        "duration": round(dur, 2),
        "best_t": round(times[best_i], 2), "peak_motion_t": round(times[peak_i], 2),
        "quality": round(float(q[best_i:best_i + win].mean()), 3),
        "sharp": round(avg("sharp"), 3), "exposure": round(avg("expo"), 3), "contrast": round(avg("contrast"), 3),
        "colorful": round(avg("colorful"), 3),
        "energy": round(float(energy_frame.mean()), 3), "peak_energy": round(float(energy_frame.max()), 3),
        "peak_motion": round(float(mo.max() / ENERGY_NORM), 3) if len(mo) else 0.0,  # unclipped, for ranking
        "camera": round(float(camf.mean()), 3),
        "fps": round(float(fps or 0), 2),
        "move_dir": move_dir(dirs),
        "tilt": round(float(np.median([m["tilt"] for m in seg if m["tilt"] is not None])), 1)
                if any(m["tilt"] is not None for m in seg) else None,
        "hue": round(float(np.median([m["hue"] for m in seg])), 1),
        "nat_loud": nat_loudness(path) if not is_img else 0.0,
        "shake": round(float(np.std(np.diff(cam))) / 0.01, 3) if len(cam) > 3 else 0.0,
        "water": round(avg("water"), 3), "green": round(avg("green"), 3), "golden": round(avg("golden"), 3), "skin": round(avg("skin"), 3),
        "white": round(avg("white"), 3),
        "rb": round(avg("rb"), 3), "faces": int(max(m["faces"] for m in seg)),
        "face_area": round(max(m["face_area"] for m in seg), 4),
        "dhash": seg[len(seg) // 2]["dhash"],
    }
    rec["taken"], rec["taken_src"] = capture_time(path)
    rec["tags"] = tags_for(rec)
    rec["_thumb"] = thumb if is_img else frames[min(len(frames) - 1, best_i + win // 2)][1]
    return rec


def move_dir(dirs):
    """Dominant camera/scene travel direction: left/right/up/down/static (for match-on-action ordering).
    phaseCorrelate's shift is the image content moving; the label is the direction the CONTENT moves."""
    if not dirs:
        return "static"
    dx = float(np.mean([d[0] for d in dirs]))
    dy = float(np.mean([d[1] for d in dirs]))
    if math.hypot(dx, dy) < 0.6:
        return "static"
    if abs(dx) >= abs(dy):
        return "right" if dx > 0 else "left"
    return "down" if dy > 0 else "up"


def nat_loudness(path):
    """Loudness of real sound EVENTS in the clip (laughter, splash, cheers), in dB of crest above the mean.
    Steady noise (wind, engine) or already-mixed music has a small crest; events stand out. -99 = no audio."""
    import subprocess
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-vn", "-af", "volumedetect", "-f", "null", "-"],
                       capture_output=True, text=True)
    mean = mx = None
    for line in r.stderr.splitlines():
        try:
            if "mean_volume" in line:
                mean = float(line.split(":")[1].split()[0])
            if "max_volume" in line:
                mx = float(line.split(":")[1].split()[0])
        except ValueError:
            pass
    if mean is None or mx is None or mean < -60:
        return -99.0
    return round(mx - mean, 1)


def capture_time(path):
    """When the shot was taken (for chronological 'day' storytelling): metadata, else file time."""
    import subprocess, datetime
    if path.lower().endswith(IMAGE_EXT):
        try:
            from PIL import Image
            ex = Image.open(path).getexif()
            v = ex.get(36867) or ex.get_ifd(0x8769).get(36867) or ex.get(306)
            if v:
                return datetime.datetime.strptime(str(v)[:19], "%Y:%m:%d %H:%M:%S").timestamp(), "exif"
        except Exception:
            pass
    else:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format_tags=creation_time:stream_tags=creation_time",
                            "-of", "default=nw=1:nk=1", path], capture_output=True, text=True)
        for line in r.stdout.split():
            try:
                return datetime.datetime.fromisoformat(line.strip().replace("Z", "+00:00")).timestamp(), "metadata"
            except ValueError:
                continue
    return os.path.getmtime(path), "file-time"


def tags_for(r):
    t = set()
    if r.get("fps", 0) >= 47:
        t.add("slowmo")  # 50/60/120 fps: speed-ramp and slow-motion material
    if r.get("nat_loud", -99) > 17:  # crest > 17 dB: distinct sound events (mixed music sits ~10-14 dB)
        t.add("natsound")  # real sound worth hearing under the music
    if (r.get("tilt") is not None and 3.5 < abs(r["tilt"]) < 15 and r.get("camera", 0) < 0.3
            and r["water"] > 0.15):  # a crooked SEA horizon is the classic mistake
        t.add("tilted")
    if r["golden"] > 0.15:
        t.add("golden")
    if r["faces"] >= 3:
        t.add("group")
    if r["water"] > 0.45 and r["rb"] < 0.62 and r["white"] < 0.04:
        t.add("underwater")
    if r["water"] > 0.22:
        t.add("ocean")
    if r["faces"] > 0 or r["skin"] > 0.10:
        t.add("people")
    if r["green"] > 0.10 or not (t & {"ocean", "people"}):
        t.add("place")
    if r["type"] == "video" and (r["energy"] > 0.35 or r["peak_energy"] > 0.8):
        t.add("action")
    if r["type"] == "video" and r["energy"] < 0.3 and r["shake"] < 1.0 and r["faces"] == 0:
        t.add("calm")
    return sorted(t)


# ---------------------------------------------------------------- editor logic
def ham(a, b):
    return bin(a ^ b).count("1")


def cast(items):
    for r in items:
        r["role"], r["why"] = None, []
    # 1) rejects: technical failures, then near-duplicates (keep the stronger twin)
    for r in items:
        if r["sharp"] < 0.22:
            r["role"], r["why"] = "reject", ["too blurry (out of focus or motion-smeared)"]
        elif "tilted" in r["tags"] and r["quality"] < 0.6:
            r["role"], r["why"] = "reject", [f"crooked horizon ({r['tilt']}°) and not strong enough to keep"]
        elif r["exposure"] < 0.28:
            r["role"], r["why"] = "reject", ["badly exposed (too dark or blown out)"]
        elif r["type"] == "video" and r["duration"] < 0.25:
            r["role"], r["why"] = "reject", ["too short to use"]
    keep = sorted([r for r in items if r["role"] is None], key=lambda r: -r["quality"])
    for i, a in enumerate(keep):
        if a["role"]:
            continue
        for b in keep[i + 1:]:
            if not b["role"] and ham(a["dhash"], b["dhash"]) <= 6:
                b["role"], b["why"] = "reject", [f"near-duplicate of {a['file']} (kept the better one)"]
    pool = [r for r in items if r["role"] is None]

    def score_hero(r):  # postcard frame: beauty first, calm camera, colour
        return (r["quality"] + 0.25 * r["colorful"] - 0.3 * r["energy"] - 0.2 * r["camera"]
                - 0.2 * min(1, r["shake"]) + (0.1 if r["type"] == "video" else 0))

    def take(cands, key, role, why, min_dur=0.0, fallback=None):
        ok = lambda r: r["role"] is None and (r["type"] == "photo" or r["duration"] >= min_dur)
        cands = [r for r in cands if ok(r)] or [r for r in (fallback or []) if ok(r)]
        if not cands:
            return None
        best = max(cands, key=key)
        best["role"], best["why"] = role, why(best)
        return best

    vids = [r for r in pool if r["type"] == "video"]
    # 2) the DROP: the single most kinetic, still-sharp video moment (a jump, a dive, a splash)
    take([r for r in vids if "action" in r["tags"]] or vids,
         key=lambda r: 0.5 * min(1.6, r["peak_motion"]) + 0.15 * r["energy"] + 0.35 * r["sharp"] + 0.15 * r["quality"]
                       - 0.35 * r["camera"]
                       + (0.1 if r["faces"] or r["skin"] > 0.05 else 0), role="drop",
         why=lambda r: [f"most kinetic usable moment (peak energy {r['peak_energy']:.2f}) and still sharp "
                        f"({r['sharp']:.2f}); it cuts on the downbeat at {r['peak_motion_t']}s"], min_dur=0.5)
    # 3) the OPENER: calm, wide and beautiful, with no faces (establishing shot, drone shot, horizon)
    take([r for r in pool if "people" not in r["tags"]] or pool,
         key=lambda r: score_hero(r) + (0.2 if "calm" in r["tags"] else 0) + 0.1 * r["water"] - 0.3 * r["skin"],
         role="opener", why=lambda r: ["calm, wide and beautiful with no faces: the white-fade establishing shot"],
         min_dur=1.0)
    # 4) HERO holds per theme: the landing shot after each flash burst
    for theme in ("ocean", "people", "place"):
        take([r for r in pool if theme in r["tags"]],
             key=lambda r: score_hero(r) + (0.25 * min(1, r["face_area"] * 20) if theme == "people" else 0)
                           + (0.15 if theme == "ocean" and "underwater" in r["tags"] else 0),
             role=f"hero_{theme}", why=lambda r, th=theme: [
                 f"best '{th}' postcard frame (quality {r['quality']:.2f}, colour {r['colorful']:.2f}); "
                 f"it lands the {th} burst"], min_dur=1.0)
    # 5) PAUSE before the drop: an intimate, human, slower shot (gesture, face, hands)
    take([r for r in pool if "people" in r["tags"]],
         key=lambda r: 0.5 * min(1, r["face_area"] * 15 + r["skin"] * 3) + 0.4 * r["quality"] - 0.2 * r["energy"],
         role="pause", why=lambda r: ["close, human and fairly still: the bars-in breath before the drop"], min_dur=0.8)
    # 6c) FINALE (day story ending): the whole gang in one frame, the group shot that pays off the story
    take([r for r in pool if "group" in r["tags"]] or [r for r in pool if r["faces"] > 0 and r["duration"] >= 1],
         fallback=[r for r in pool if "people" in r["tags"]],
         key=lambda r: min(6, r["faces"]) * 0.3 + r["quality"] + 0.1 * r["golden"] - 0.2 * r["camera"],
         role="finale", why=lambda r: [f"group shot ({r['faces']} faces): the 'whole gang' ending before the fade to black"],
         min_dur=1.0)
    # 6b) HOOK (day story cold open): an expressive face right in the lens, a bit of energy
    take([r for r in pool if r["faces"] > 0], fallback=[r for r in pool if "people" in r["tags"]],
         key=lambda r: min(1, r["face_area"] * 15) + 0.3 * r["energy"] + 0.4 * r["quality"],
         role="hook", why=lambda r: ["expressive face close to the lens: a cold-open hook that stops the scroll"],
         min_dur=0.8)
    # 6) OUTRO: a character moment (a face to camera) to end on
    take([r for r in pool if r["faces"] > 0], fallback=[r for r in pool if "people" in r["tags"]],
         key=lambda r: r["quality"] + 0.5 * min(1, r["face_area"] * 15) - 0.3 * r["camera"] - 0.2 * min(1, r["shake"]),
         role="outro", why=lambda r: ["a face to camera to close on before the fade to white"], min_dur=1.0)
    # 7) flash pools: strongest remaining by theme (photos are ideal here), then body
    rest = sorted([r for r in pool if r["role"] is None], key=lambda r: -r["quality"])
    cut = np.percentile([r["quality"] for r in rest], 15) if len(rest) > 80 else 0.45
    for r in rest:
        if r["quality"] < cut:
            r["role"], r["why"] = "reserve", ["weaker than the rest; used only if the edit runs out of shots"]
        elif r["type"] == "photo" or r["duration"] < 1.0:
            r["role"], r["why"] = "flash", [f"good still or short moment for the {theme_of(r)} flash burst"]
        else:
            r["role"] = "body"
            r["why"] = [("action shot for the post-drop body" if "action" in r["tags"] else
                         f"solid {theme_of(r)} shot for the body") + "; it also feeds the flash bursts"]
    return items


def theme_of(r):
    for t in ("underwater", "ocean", "people", "place"):
        if t in r["tags"]:
            return t
    return "misc"


# ---------------------------------------------------------------- board + report
ROLE_ORDER = ["opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro", "hook", "finale", "char", "body", "flash",
              "reserve", "reject"]
ROLE_COLOR = {"opener": (255, 255, 255), "drop": (0, 0, 255), "pause": (255, 0, 255), "outro": (0, 200, 255),
              "hook": (180, 105, 255), "char": (255, 0, 160), "finale": (0, 140, 255), "hero_ocean": (255, 160, 0), "hero_people": (0, 220, 0), "hero_place": (0, 255, 160),
              "body": (200, 200, 200), "flash": (0, 255, 255), "reserve": (120, 120, 120), "reject": (0, 0, 160)}


def boards(items, out, per_page=40, cols=8, tw=240, th=180):
    order = sorted(items, key=lambda r: (ROLE_ORDER.index(r["role"]) if r["role"] in ROLE_ORDER else 99, -r["quality"]))
    pages = []
    for p in range(0, len(order), per_page):
        chunk = order[p:p + per_page]
        rows = math.ceil(len(chunk) / cols)
        sheet = np.zeros((rows * (th + 34), cols * tw, 3), np.uint8)
        for k, r in enumerate(chunk):
            im = r["_thumb"]
            s = min(tw / im.shape[1], th / im.shape[0])
            im = cv2.resize(im, (max(1, int(im.shape[1] * s)), max(1, int(im.shape[0] * s))))
            y0, x0 = (k // cols) * (th + 34), (k % cols) * tw
            oy, ox = (th - im.shape[0]) // 2, (tw - im.shape[1]) // 2
            sheet[y0 + oy:y0 + oy + im.shape[0], x0 + ox:x0 + ox + im.shape[1]] = im
            col = ROLE_COLOR.get(r["role"], (255, 255, 255))
            cv2.rectangle(sheet, (x0 + 1, y0 + 1), (x0 + tw - 2, y0 + th - 2), col, 3)
            label = f"CHAR {r.get('char_name', '')}" if r["role"] == "char" else r["role"].upper()
            cv2.putText(sheet, f"{label}  q{r['quality']:.2f} e{r['energy']:.2f}", (x0 + 4, y0 + th + 13),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.42, col, 1, cv2.LINE_AA)
            cv2.putText(sheet, f"{r['file'][:22]} {','.join(t[:3] for t in r['tags'])}", (x0 + 4, y0 + th + 28),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.38, (220, 220, 220), 1, cv2.LINE_AA)
        path = os.path.join(out, f"board_{p // per_page + 1:02d}.jpg")
        cv2.imwrite(path, sheet, [cv2.IMWRITE_JPEG_QUALITY, 88])
        pages.append(path)
    return pages


def report(items, out, pages):
    by = lambda role: [r for r in items if r["role"] == role]
    L = ["# Casting report", "",
         f"{len(items)} files analysed: {sum(r['type'] == 'video' for r in items)} videos, "
         f"{sum(r['type'] == 'photo' for r in items)} photos.", "", "## Key roles", ""]
    for role in ROLE_ORDER[:9]:
        for r in by(role):
            L.append(f"- **{role.upper()}**: `{r['file']}` @ {r['best_t'] if role != 'drop' else r['peak_motion_t']}s: {'; '.join(r['why'])}")
        if not by(role):
            L.append(f"- **{role.upper()}**: none found (see gaps)")
    chars = by("char")
    if chars:
        L.append("- **CHARACTERS**: " + ", ".join(f"`{r['file']}` = {r.get('char_name')}" for r in chars))
    counts = {}
    for r in items:
        if r["role"] in ("flash", "body"):
            counts[theme_of(r)] = counts.get(theme_of(r), 0) + 1
    L += ["", "## Pools", "",
          f"- Flash pool: {len(by('flash'))}, body pool: {len(by('body'))}, reserve: {len(by('reserve'))}",
          "- By theme (flash + body): " + ", ".join(f"{k} {v}" for k, v in sorted(counts.items())), "",
          "## Rejected", ""]
    L += [f"- `{r['file']}`: {'; '.join(r['why'])}" for r in by("reject")] or ["- none"]
    gaps = []
    usable = len([r for r in items if r["role"] not in ("reject",)])
    if usable < 25:
        gaps.append(f"Only {usable} usable files; 25–40+ make the flash bursts look varied.")
    if not any("golden" in r["tags"] for r in items):
        gaps.append("No golden-hour/sunset shots: the 'day' story has no evening chapter. Film the sunset.")
    if not any("group" in r["tags"] for r in items):
        gaps.append("No group shot (3+ faces): ask everyone to pose together for the finale.")
    for th in ("ocean", "people", "place"):
        if counts.get(th, 0) + (1 if by(f"hero_{th}") else 0) < 5 and not (th == "ocean" and counts.get("underwater")):
            gaps.append(f"Few '{th}' shots: that burst will borrow from other themes. Shoot or add more {th}.")
    if not by("drop") or by("drop")[0]["peak_energy"] < 0.5:
        gaps.append("No strong action moment for the drop: add a jump, a dive, a splash or a fast pass-by.")
    L += ["", "## Gaps / shoot list", ""] + ([f"- {g}" for g in gaps] or ["- none, the coverage is good"])
    L += ["", "Boards: " + ", ".join(os.path.basename(p) for p in pages),
          "Colours on the boards: white opener, blue heroes, magenta pause, red drop, orange outro, yellow flash, grey body or reserve, dark red reject."]
    open(os.path.join(out, "report.md"), "w").write("\n".join(L) + "\n")
    return "\n".join(L)


UNIQUE_ROLES = {"opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro", "hook", "finale"}
ALL_ROLES = set(ROLE_ORDER)


def thumb_at(r):
    if r["type"] == "photo":
        return cv2.imread(r["path"])
    cap = cv2.VideoCapture(r["path"])
    cap.set(cv2.CAP_PROP_POS_MSEC, (r["peak_motion_t"] if r["role"] == "drop" else r["best_t"]) * 1000 + 300)
    ok, fr = cap.read()
    cap.release()
    return fr if ok else np.zeros((180, 240, 3), np.uint8)


def apply_overrides(out, overrides):
    """Editor's-eye review: FILE=ROLE[:reason] or FILE@SECONDS (moves the best moment)."""
    path = os.path.join(out, "casting.json")
    data = json.load(open(path))
    items = data["items"]
    by_file = {r["file"]: r for r in items}
    for ov in overrides:
        if "@" in ov and "=" not in ov:
            f, t = ov.split("@", 1)
            r = by_file[f]
            r["best_t"] = r["peak_motion_t"] = float(t)
            r["why"].append(f"moment set by review to {t}s")
            continue
        f, rest = ov.split("=", 1)
        role, _, reason = rest.partition(":")
        if f not in by_file:
            raise SystemExit(f"unknown file {f}")
        if role == "char":  # a named person for the 'characters' concept: FILE=char:NAME
            if not reason:
                raise SystemExit("char needs a name: FILE=char:NAME")
            r = by_file[f]
            r["role"], r["char_name"] = "char", reason.strip()
            r["why"] = [f"cast as the character '{reason.strip()}' (name card)"]
            continue
        if role not in ALL_ROLES:
            raise SystemExit(f"unknown role {role}; choose from {sorted(ALL_ROLES)}")
        if role in UNIQUE_ROLES:
            for r in items:
                if r["role"] == role and r["file"] != f:
                    r["role"] = "flash" if r["type"] == "photo" or r["duration"] < 1 else "body"
                    r["why"] = [f"replaced as {role} by the review; kept for the {r['role']} pool"]
        r = by_file[f]
        r["role"] = role
        r["why"] = [f"review: {reason}" if reason else f"chosen as {role} by the editor's review"]
    for r in items:
        r["_thumb"] = thumb_at(r)
    pages = boards(items, out)
    txt = report(items, out, pages)
    for r in items:
        r.pop("_thumb", None)
    json.dump(data, open(path, "w"), indent=1)
    print(txt)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("media", nargs="?")
    ap.add_argument("--out", default="casting")
    ap.add_argument("--set", nargs="+", metavar="FILE=ROLE[:reason]",
                    help="review mode: override roles in an existing casting (also FILE@SECONDS to move the moment)")
    a = ap.parse_args()
    if a.set:
        return apply_overrides(a.out, a.set)
    if not a.media:
        ap.error("MEDIA_DIR is required (or use --set to review an existing casting)")
    os.makedirs(a.out, exist_ok=True)
    files = []
    for root, _, fs in os.walk(a.media):
        for f in sorted(fs):
            if f.lower().endswith(VIDEO_EXT + IMAGE_EXT) and not f.startswith("."):
                files.append(os.path.join(root, f))
    if not files:
        raise SystemExit(f"no photos or videos in {a.media}")
    if any(f.lower().endswith((".heic", ".heif")) for f in os.listdir(a.media)):
        print("note: HEIC photos are skipped; convert them to JPG first")
    items = []
    for k, f in enumerate(files):
        r = analyse(f)
        if r:
            items.append(r)
        if (k + 1) % 10 == 0:
            print(f"  analysed {k + 1}/{len(files)}", flush=True)
    cast(items)
    pages = boards(items, a.out)
    print(report(items, a.out, pages))
    for r in items:
        r.pop("_thumb", None)
    json.dump({"items": items}, open(os.path.join(a.out, "casting.json"), "w"), indent=1)
    print(f"\nwrote {a.out}/casting.json, report.md, {len(pages)} board(s)")


if __name__ == "__main__":
    sys.exit(main())
