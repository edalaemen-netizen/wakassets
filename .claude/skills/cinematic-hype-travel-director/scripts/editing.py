"""Editing rules shared by the engine (build_edit.py) and the documents (production_pack.py).

  * music_sections(): hook / build / peak / breath / climax / outro with exact timecodes, from the beat grid, the drop
    and the music's energy curve (builds = rising energy before the drop, breaks = energy dips after it).
  * shot_size(): wide / medium / close / detail from what the curator measured (face size, faces, tags).
  * pacing rules: hype 0.3-1.2 s, emotional 2-5 s, durations varied; no two consecutive shots with the same framing,
    direction or movement; hook in 2 s; strong last frame.
  * titles + subtitles per platform, versions + reframing, editor build sheets (Premiere, generic).
"""
import math

SECTION_KIND = {"hook": "hype", "build": "hype", "peak": "hype", "breath": "emotional", "climax": "hype",
                "outro": "emotional"}
HYPE_RANGE, EMO_RANGE = (0.3, 1.2), (2.0, 5.0)


def tc(sec, fps=30):
    f = int(round(sec * fps))
    return f"{f // (60 * fps):02d}:{f // fps % 60:02d}:{f % fps:02d}"


# ---------------------------------------------------------------- music sections
def energy_events(energy, step=0.5, drop=None):
    """Builds (rising energy) and breaks (sustained dips) from the 0.5 s energy curve."""
    if not energy:
        return [], []
    sm = [sum(energy[max(0, i - 2):i + 3]) / len(energy[max(0, i - 2):i + 3]) for i in range(len(energy))]
    after = [v for i, v in enumerate(sm) if drop is None or i * step >= drop]
    med = sorted(after)[len(after) // 2] if after else 0
    breaks, start = [], None
    for i, v in enumerate(sm):
        t = i * step
        if drop is not None and t < drop + 2:
            continue
        if v < med * 0.72 and start is None:
            start = t
        elif v >= med * 0.72 and start is not None:
            if t - start >= 2.0:
                breaks.append((round(start, 2), round(t, 2)))
            start = None
    builds = []
    if drop is not None:
        i0 = max(0, int((drop - 8) / step))
        i1 = int(drop / step)
        seg = sm[i0:i1]
        if len(seg) >= 4 and seg[-1] > seg[0] * 1.15:
            builds.append((round(i0 * step, 2), round(drop, 2)))
    return builds, breaks


def music_sections(plan):
    """hook / build / peak / breath / climax / outro, each (name, start, end, kind, music cue)."""
    end, drop = plan["length"], plan["drop"]
    period = plan.get("period") or 0.5
    beats = plan.get("beats") or []
    snap = (lambda x: min(beats, key=lambda b: abs(b - x)) if beats else x)
    hook_end = min(2.0, max(0.8, snap(2 * period)))
    peak_end = min(end, drop + 8 * period)
    outro_start = next((s["t"] for s in plan["segments"] if s.get("role") in ("outro", "finale")), end - 3.0)
    builds, breaks = energy_events(plan.get("energy") or [], 0.5, drop)
    br = next(((a, b) for a, b in breaks if a >= peak_end - 0.5 and b <= outro_start), None)
    if plan.get("breath"):  # the engine built the breath here: documents follow the real edit
        br = tuple(plan["breath"])
        cue_b = f"breath held {br[0]:.2f}–{br[1]:.2f} s" + (" (music break)" if any(
            abs(a - br[0]) < 1.5 for a, _ in breaks) else " (planned: music −4 dB)")
    elif br is None:  # no break in the music: plan a breath of ~4-6 s in the middle of the climax area
        mid = peak_end + (outro_start - peak_end) * 0.45
        br = (snap(mid), snap(min(outro_start - 1, mid + max(4.0, 8 * period))))
        cue_b = "planned breath (no break detected in the music): hold longer shots, pull music −4 dB"
    else:
        cue_b = f"music break {br[0]:.2f}–{br[1]:.2f} s"
    if br[0] < peak_end:  # keep sections ordered even if the breath starts early
        br = (peak_end, max(peak_end + 0.3, br[1]))
    secs = [("hook", 0.0, hook_end, "first image + hook text land inside 2 s"),
            ("build", hook_end, drop, f"build into the drop ({'rising energy detected' if builds else 'beat grid'})"),
            ("peak", drop, peak_end, f"DROP at {drop:.2f} s: accent, punch, impact"),
            ("climax", peak_end, br[0], "full energy on the beat"),
            ("breath", br[0], br[1], cue_b),
            ("climax", br[1], outro_start, "back to full energy"),
            ("outro", outro_start, end, "strong last frame, music resolves / fades")]
    out = []
    for name, a, b, cue in secs:
        if b - a >= 0.3:
            out.append({"name": name, "start": round(a, 3), "end": round(b, 3), "kind": SECTION_KIND[name], "cue": cue})
    return out


def section_at(sections, t):
    return next((s for s in sections if s["start"] - 1e-3 <= t < s["end"]), sections[-1] if sections else None)


# ---------------------------------------------------------------- shot size + focus
def shot_size(item):
    """Estimated framing from what the curator measured."""
    fa, faces, tags = item.get("face_area", 0) or 0, item.get("faces", 0) or 0, set(item.get("tags", []))
    if faces and fa >= 0.06:
        return "close"
    if faces and fa >= 0.012:
        return "medium"
    if faces:
        return "wide"
    if item.get("quality", 0) >= 0.7 and "place" in tags and "ocean" not in tags and "underwater" not in tags:
        return "detail"
    return "wide"


def focus_point(path, t=0.5, is_image=False):
    """Where the subject is (x, y in 0..1): a face centre, else the centre of edge energy. For reframing."""
    try:
        import cv2
        import numpy as np
        if is_image:
            img = cv2.imread(path)
        else:
            cap = cv2.VideoCapture(path)
            cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
            ok, img = cap.read()
            cap.release()
            img = img if ok else None
        if img is None:
            return 0.5, 0.5
        g = cv2.cvtColor(cv2.resize(img, (480, int(480 * img.shape[0] / img.shape[1]))), cv2.COLOR_BGR2GRAY)
        fd = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        det = fd.detectMultiScale(g, 1.12, 6, minSize=(24, 24))
        if len(det):
            x, y, w, h = max(det, key=lambda d: d[2] * d[3])
            return round((x + w / 2) / g.shape[1], 3), round((y + h / 2) / g.shape[0], 3)
        e = cv2.Canny(g, 60, 160).astype(np.float32)
        if e.sum() == 0:
            return 0.5, 0.5
        ys, xs = np.indices(e.shape)
        return round(float((xs * e).sum() / e.sum() / g.shape[1]), 3), round(float((ys * e).sum() / e.sum() / g.shape[0]), 3)
    except Exception:
        return 0.5, 0.5


def reframe(src_w, src_h, fx, fy, target):
    """Crop rectangle (x, y, w, h in source px) for a target aspect, centred on the focus point, kept inside."""
    tw, th = {"9:16": (9, 16), "1:1": (1, 1), "16:9": (16, 9), "4:5": (4, 5)}[target]
    if src_w / src_h > tw / th:
        h = src_h
        w = int(h * tw / th) // 2 * 2
    else:
        w = src_w
        h = int(w * th / tw) // 2 * 2
    x = int(min(max(fx * src_w - w / 2, 0), src_w - w))
    y = int(min(max(fy * src_h - h / 2, 0), src_h - h))
    return x, y, w, h


# ---------------------------------------------------------------- pacing / variety checks
def pacing_report(shots, sections):
    """shots: dicts with t, dur, kind, size, dir, move. Returns problems (never silent)."""
    probs = []
    real = [s for s in shots if s["kind"] not in ("burst", "whiteflash")]
    for s in real:
        sec = section_at(sections, s["t"])
        lo, hi = HYPE_RANGE if sec and sec["kind"] == "hype" else EMO_RANGE
        if s["kind"] in ("hold", "hook", "outro", "open", "pause") and sec and sec["kind"] == "hype":
            lo, hi = 0.3, 3.0  # landing holds inside hype sections
        if not (lo - 0.02 <= s["dur"] <= hi + 0.02):
            probs.append(f"shot {s['n']} {s['dur']:.2f} s outside {sec['name'] if sec else '?'} range {lo}-{hi} s")
    for a, b in zip(real, real[1:]):
        if b["n"] != a["n"] + 1:  # a burst or flash sits between them: not consecutive
            continue
        if a.get("size") and a["size"] == b.get("size"):
            probs.append(f"shots {a['n']}→{b['n']}: same framing ({a['size']})")
        if a.get("dir") not in (None, "static") and a.get("dir") == b.get("dir"):
            probs.append(f"shots {a['n']}→{b['n']}: same direction ({a['dir']})")
        if a.get("move") and a.get("move") == b.get("move"):
            probs.append(f"shots {a['n']}→{b['n']}: same camera move ({a['move']})")
    durs = [s["dur"] for s in real]
    if len(durs) > 3:
        m = sum(durs) / len(durs)
        cv = math.sqrt(sum((d - m) ** 2 for d in durs) / len(durs)) / max(m, 1e-6)
        if cv < 0.35:
            probs.append(f"durations too uniform (variation {cv:.2f} < 0.35)")
    return probs


# ---------------------------------------------------------------- titles, subtitles, versions
PLATFORMS = {
    "9:16": {"canvas": (1080, 1920), "safe": "centre 1080×1420 (keep 250 px clear at the top, 250 px at the bottom; "
                                             "the right 120 px hold the like/comment buttons)",
             "title_px": 86, "body_px": 58, "sub_px": 52, "sub_y": "bottom of the safe zone (y ≈ 1520)", "max_chars": 32},
    "1:1": {"canvas": (1080, 1080), "safe": "inner 90 % (54 px margins)", "title_px": 72, "body_px": 50, "sub_px": 44,
            "sub_y": "y ≈ 940", "max_chars": 36},
    "16:9": {"canvas": (1920, 1080), "safe": "title-safe inner 90 % (96 px / 54 px margins)", "title_px": 96,
             "body_px": 60, "sub_px": 54, "sub_y": "y ≈ 950", "max_chars": 42},
}


def titles_spec(platform, texts, fps=30):
    P = PLATFORMS[platform]
    rows = []
    for a, b, text, style in texts:
        size = {"hook": P["title_px"], "count": int(P["canvas"][0] * 0.34), "title": P["body_px"],
                "chapter": int(P["body_px"] * 0.75), "name": P["body_px"], "counter": int(P["body_px"] * 0.6),
                "caption": P["body_px"]}.get(style, P["body_px"])
        anim = {"hook": "fade + 8 px rise, 0.2 s in / 0.25 s out", "count": "scale 1.15 → 1.0 punch on the beat, 0.15 s",
                "title": "letters track out 0 → 20 %, 1.2 s, fade 0.25 s", "chapter": "fade 0.2 s",
                "name": "slide in from left 40 px, 0.2 s", "counter": "hard on/off each frame (film counter)",
                "caption": "fade 0.2 s"}.get(style, "fade 0.2 s")
        rows.append({"in": tc(a, fps), "out": tc(b, fps), "text": text, "style": style, "font": "Inter ExtraBold (Google Fonts, OFL)",
                     "size_px": size, "animation": anim, "position": f"inside the safe zone: {P['safe']}"})
    return rows


SUBTITLE_STEPS = [
    "Export the dialogue/voiceover stem (or the final mix) as WAV.",
    "Whisper (free, local): `whisper mix.wav --model small --language <lang> --output_format srt` "
    "(or faster-whisper). Not installed in this cloud session: run it on your PC.",
    "Accuracy check: read every line against the audio; fix names, places and numbers by hand; never auto-translate "
    "names; keep 1-2 lines, ≤ the max characters per line, 1-6 s per subtitle, ≥ 2 frames gap.",
    "Style: Inter SemiBold/ExtraBold, white, 2-3 px dark outline or 60 % black box; position per platform below.",
]


def versions_plan(sh, by, plan, fps=30):
    """Main cut, 15-30 s teaser, and 9:16 / 1:1 / 16:9 with a per-shot reframing plan."""
    key = [s for s in sh if s.get("role") in ("hook", "opener", "drop", "finale", "outro", "hero_people", "hero_place",
                                               "hero_ocean")]
    peak = [s for s in sh if plan["drop"] <= s["t"] < plan["drop"] + 6 and s["kind"] not in ("whiteflash",)]
    teaser = []
    for s in sorted({id(x): x for x in key[:2] + peak[:6] + key[-1:]}.values(), key=lambda x: x["t"]):
        teaser.append(s)
    tl = sum(min(s["dur"], 2.5) for s in teaser)
    return {"teaser": teaser, "teaser_len": tl}


# ---------------------------------------------------------------- build sheets
PREMIERE_TRACKS = ["V1 main shots", "V2 overlays: light leaks, flashes, Blender parallax renders", "V3 text and titles",
                   "A1 music", "A2 SFX design (whooshes, risers, impacts)", "A3 natural sound / J-L cuts",
                   "A4 ambience beds", "A5 voiceover (if any)"]
