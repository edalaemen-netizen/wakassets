#!/usr/bin/env python3
"""Production pack: every deliverable of the Cinematic Hype Travel Film Director, from casting + plan (+ story).

Writes into --out (default production/):
  questions.md        only the brief questions still missing (trip name, music mood, length, platform, people)
  production.md       intake inventory, logline, 3-act structure + emotional curve, colour recipe, tool routing, rules
  shot_list.md/.csv   every shot: time, beat, source, duration, camera move, transition, speed ramp, VFX (effect, layers,
                      intensity), SFX, tool, [FREE]/[PAID]
  sound_map.md        per scene: ambience, foley, whooshes, risers, impacts, music ducking, levels, -14 LUFS
  generation_prompts.md  animate-a-photo prompts (from story_director) + MISSING-shot prompts that use real photos as references
  build_capcut.md     step-by-step CapCut assembly (no connector exists): order, in/out, speed curves, transitions, text, filters,
                      audio levels, export
  build_resolve.md + timeline.edl   DaVinci Resolve: project settings, EDL import, colour nodes, Fusion, Fairlight, deliver
  blender/*.py        Blender scripts for 2.5D photo parallax shots (camera path, lens, fps, resolution, render, export)
  adobe_prep.md       Adobe photo/video prep per asset (auto-tone, look, cleanup, generative expand, resize, speech)
  licensing.md        music / SFX / fonts / generated / stock / people: licence, attribution, status
  qa.md               final QA checklist with automatic checks + the weakest shots and proposed fixes

Usage: python3 production_pack.py --casting casting/casting.json --plan reel.plan.json [--story story]
         [--brief brief.json] [--out production]
Nothing here spends money or calls a cloud service.
"""
import argparse, csv, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grading, sound_design, story_director as SD, creative_engine as CE  # noqa: E402
import editing as ED, vfx_sfx as VS, prompt_cards as PC, motion_reference as MR  # noqa: E402

BRIEF_FIELDS = {
    "trip_name": "What is the trip called (title for the film)?",
    "music_mood": "What music mood do you want (e.g. euphoric house, warm acoustic, epic cinematic)?",
    "target_length": "Target length in seconds (15, 30, 45, 60)?",
    "platform": "Platform / format: 9:16 (Reels, TikTok, Shorts) or 16:9 (YouTube)?",
    "people": "Who appears in the film (names you want used, e.g. you and your friends)?",
}
# tool catalogue: label, cost tag. Preference: free before paid, local before cloud, real before generated.
TOOLS = {
    "assembly": ("build_edit.py + FFmpeg (local)", "FREE"),
    "parallax": ("Blender 2.5D parallax + Depth Anything depth map (local)", "FREE"),
    "pushin": ("FFmpeg push-in (local)", "FREE"),
    "animate_paid": ("Higgsfield image-to-video", "PAID"),
    "animate_free": ("Free AI video tier (Hailuo / Kling / Luma) or ComfyUI Wan / LTX-Video on your PC", "FREE"),
    "generate_paid": ("Higgsfield generation with your photos as references", "PAID"),
    "upscale_free": ("Upscayl / Real-ESRGAN (local)", "FREE"),
    "upscale_paid": ("Higgsfield upscale", "PAID"),
    "adobe_tone": ("Adobe auto-tone / adjustments", "FREE"),
    "adobe_expand": ("Adobe generative expand", "PAID"),
    "sfx_synth": ("sound_design.py synthesised SFX (original)", "FREE"),
}


def tag(key):
    label, cost = TOOLS[key]
    return f"{label} [{cost}]"


def fmt_t(t):
    return f"{t:5.2f}"


# ---------------------------------------------------------------- intake
def gps(path):
    try:
        from PIL import Image
        g = Image.open(path).getexif().get_ifd(0x8825)
        if not g or 2 not in g or 4 not in g:
            return None

        def deg(v, ref):
            d = float(v[0]) + float(v[1]) / 60 + float(v[2]) / 3600
            return -d if ref in ("S", "W") else d
        return round(deg(g[2], g.get(1, "N")), 4), round(deg(g[4], g.get(3, "E")), 4)
    except Exception:
        return None


def inventory(items):
    rows = []
    for r in items:
        if r["type"] == "photo":
            ex = SD.exif_facts(r["path"])
            w, h = ex.get("width"), ex.get("height")
            loc = gps(r["path"])
            motion = "still photo"
        else:
            ex = {}
            w, h = SD.video_size(r["path"])
            loc = None
            motion = f"subject {r.get('energy', 0):.2f}, camera {r.get('camera', 0):.2f}, {r.get('move_dir', 'static')}"
        orient = "?" if not w else ("portrait" if h > w else "landscape" if w > h else "square")
        rows.append({"file": r["file"], "type": r["type"], "role": r["role"], "res": f"{w}x{h}" if w else "?",
                     "orientation": orient, "location": f"GPS {loc[0]}, {loc[1]}" if loc else "unknown (no GPS)",
                     "time": SD.time_of_day(r, ex), "subject": ", ".join(t for t in r["tags"] if t not in ("calm",)),
                     "motion": motion, "quality": r.get("quality", 0), "w": w, "h": h})
    return rows


def apply_notes(items, notes):
    """What Claude SAW (people count, setting) overrides the detector's tags (a turtle shell is not skin)."""
    nb = {n["file"]: n for n in notes}
    for r in items:
        n = nb.get(r["file"])
        if not n:
            continue
        tags = set(r["tags"])
        if n.get("people") == 0:
            tags.discard("people")
            tags.discard("group")
            r["faces"] = 0
        elif isinstance(n.get("people"), int) and n["people"] > 0:
            tags.add("people")
            r["faces"] = max(r.get("faces", 0), n["people"])
        st = n.get("setting")
        if st == "underwater":
            tags |= {"underwater", "ocean"}
        elif st in ("sea_surface", "beach"):
            tags.add("ocean")
            tags.discard("underwater")
        elif st in ("land", "indoor"):
            tags.discard("underwater")
            tags.discard("ocean")
            tags.add("place")
        r["tags"] = sorted(tags)
        r["setting"] = st
    return items


# ---------------------------------------------------------------- shots
FX_INFO = {  # effect -> (name, layers, intensity)
    "pushin": ("push-in", "scale keyframes on the shot", "1.0 → ~1.05 over the shot"),
    "punch": ("punch-in", "scale keyframes", "1.18 → 1.0 in 6 frames"),
    "shake": ("camera shake", "position offset, decaying", "6 % frame, decays in ~0.2 s"),
    "popflash": ("white pop", "brightness +0.35", "2 frames"),
    "spin": ("whip-spin", "rotation + 3-frame motion blur", "0.7π → 0 in 8 frames"),
    "zoomthru": ("zoom-through", "scale 1.35 → 1 + gaussian blur", "5 frames, blur 3 frames"),
    "rgbsplit": ("RGB split", "R/B channel offset", "14 px, 2 frames"),
    "leak": ("light leak", "warm radial gradient, additive", "100 % → 0 over 0.5 s"),
    "bars": ("cinematic bars", "black boxes top/bottom", "12 % each"),
    "fadein_white": ("fade from white", "white solid", "0.35 s"),
    "fadeout_white": ("fade to white", "white solid", "0.7 s"),
    "fadeout_black": ("fade to black", "black solid", "1.0 s"),
    "freeze": ("freeze-frame", "hold frame + slow zoom", "last ~40 % of shot"),
    "reverse": ("reverse", "time reverse", "full shot"),
    "stutter": ("stutter", "8 fps hold-frame", "full shot"),
    "mono": ("black & white", "saturation 0", "full shot"),
    "dim": ("dim for text", "brightness -0.18", "first 18 frames"),
    "postcard": ("postcard frame", "border + 2° tilt on paper", "full shot"),
    "filmroll": ("film-roll rails", "black rails + sprocket holes", "full shot"),
    "rampblur": ("ramp motion blur", "3-frame blend", "fast part only"),
    "glitch": ("glitch", "channel split + noise burst", "18 px, 3 frames"),
    "shutter": ("shutter flash", "brightness +0.5 then -0.35", "2 frames"),
    "colorfade": ("crossfade through a colour", "warm sand solid fade-in", "6 frames"),
}
CAM_FX = {"pushin": "push-in", "punch": "punch-in", "spin": "whip-spin", "zoomthru": "zoom-through",
          "shake": "handheld shake", "freeze": "freeze + creep"}


def shots(plan, items):
    by = {r["file"]: r for r in items}  # noqa: used for camera + tool routing
    fps = plan.get("fps", 30)
    beats = plan.get("beats") or []
    segs = plan["segments"]
    out, i = [], 0
    while i < len(segs):
        s = segs[i]
        if s["kind"] in ("flash", "ease") and s["frames"] <= 8:  # group a burst into one row
            j = i
            while j + 1 < len(segs) and segs[j + 1]["kind"] in ("flash", "ease") and segs[j + 1]["frames"] <= 8:
                j += 1
            grp = segs[i:j + 1]
            out.append({"t": s["t"], "end": grp[-1]["t"] + grp[-1]["frames"] / fps, "kind": "burst",
                        "clips": [g["clip"] for g in grp], "fx": sorted({f for g in grp for f in g["fx"]}),
                        "speed": 1.0, "role": None, "image": any(g.get("image") for g in grp)})
            i = j + 1
            continue
        out.append({"t": s["t"], "end": s["t"] + s["frames"] / fps, "kind": s["kind"], "clips": [s["clip"]],
                    "fx": s["fx"], "speed": s.get("speed", 1.0), "role": s["role"], "image": s.get("image", False),
                    "src": s.get("src", 0)})
        i += 1
    # merge the two halves of a speed ramp into one shot
    merged = []
    for sh in out:
        if merged and sh["kind"] == "body" and merged[-1]["kind"] == "body" and merged[-1]["clips"] == sh["clips"] \
                and merged[-1]["speed"] > 1 and sh["speed"] < 1:
            merged[-1]["end"] = sh["end"]
            merged[-1]["ramp"] = f"{int(merged[-1]['speed'] * 100)}% → {int(sh['speed'] * 100)}% (slow peak on the beat)"
            continue
        merged.append(sh)
    sfx = plan.get("sfx", [])
    for n, sh in enumerate(merged, 1):
        sh["n"] = n
        sh["dur"] = sh["end"] - sh["t"]
        if beats:
            k = min(range(len(beats)), key=lambda b: abs(beats[b] - sh["t"]))
            off = (sh["t"] - beats[k]) * 1000
            sh["beat"] = f"beat {k + 1}" + ("" if abs(off) < 40 else f" {off:+.0f} ms (half-beat)" if abs(
                abs(off) - plan.get("period", 0.5) * 500) < 40 else f" {off:+.0f} ms")
        else:
            sh["beat"] = "-"
        prev = merged[n - 2] if n > 1 else None
        sh["transition"] = ("open" if n == 1 else "white flash (2 frames)" if prev and prev["kind"] == "whiteflash"
                            else "whip-spin" if "spin" in sh["fx"] else "zoom-through" if "zoomthru" in sh["fx"]
                            else "light leak" if "leak" in sh["fx"] else "glitch" if "glitch" in sh["fx"]
                            else "shutter flash" if "shutter" in sh["fx"]
                            else "crossfade through a colour" if "colorfade" in sh["fx"] else "hard cut on the beat")
        cams = [CAM_FX[f] for f in sh["fx"] if f in CAM_FX]
        if sh["kind"] == "whiteflash":
            cams = ["-"]
        elif sh["image"] and sh["kind"] != "burst" and sh["dur"] >= 0.8:
            f0 = by.get(sh["clips"][0], {})
            cams = (["animated photo (image-to-video)"] if f0.get("faces", 0) else ["2.5D parallax dolly"]) + cams
        sh["camera"] = ", ".join(dict.fromkeys(cams)) or ("static frames" if sh["kind"] == "burst" else "as shot")
        sh.setdefault("ramp", "-" if sh["speed"] == 1 else f"{int(sh['speed'] * 100)}%")
        sh["vfx"] = [FX_INFO[f] for f in sh["fx"] if f in FX_INFO]
        sh["sfx"] = sorted({nm for t, nm in sfx if sh["t"] - 0.2 <= t < sh["end"] - 0.01})
        # tool routing (free before paid, local before cloud, real before generated)
        first = by.get(sh["clips"][0]) if sh["clips"] and sh["clips"][0] != "WHITE" else None
        tools = [tag("assembly")]
        if first and "generated" in first.get("tags", []):
            tools.append(tag("generate_paid") + " (already generated)")
        elif sh["image"] and sh["kind"] != "burst" and sh["dur"] >= 0.8:
            faces = first.get("faces", 0) if first else 0
            tools.append((tag("animate_free") + " → upgrade: " + tag("animate_paid")) if faces else
                         (tag("parallax") + " (fallback: " + tag("pushin") + ")"))
        if sh["sfx"]:
            tools.append(tag("sfx_synth"))
        sh["tools"] = tools
        sh["paid"] = any("[PAID]" in t and "→ upgrade" not in t and "already" not in t for t in tools)
    return merged


RENDERED_HERE = {"push-in": "pushin", "whip pan": "spin", "handheld shake": "shake", "slow-motion float": "ramp",
                 "2.5D parallax": "Blender script"}


def camera_plan(sh, by, chosen, act_list):
    """One move per real shot from the direction's camera style: >= 6 distinct, never the same twice in a row,
    people shots only get face-safe moves; speed follows the act, framing and 'why' follow the emotion."""
    moves = list(chosen.get("camera") or [])
    if not moves:
        return []
    use = {m: 0 for m in moves}
    plan, prev = [], None
    for s in sh:
        if s["kind"] in ("burst", "whiteflash"):
            continue
        r = by.get(s["clips"][0], {})
        faces = r.get("faces", 0) > 0
        ok_moves = [m for m in moves if m != prev and (CE.CAMERA[m]["people"] or not faces)]
        if not ok_moves:
            ok_moves = [m for m in CE.CAMERA if CE.CAMERA[m]["people"] and m != prev]
        m = min(ok_moves, key=lambda x: (use.get(x, 0), moves.index(x) if x in moves else 99))
        use[m] = use.get(m, 0) + 1
        prev = m
        act = next((a for a in act_list if a[1] <= s["t"] < a[2]), act_list[-1])
        speed = ("slow" if faces or act[0].endswith("PAYOFF") else
                 "fast" if act[0].endswith("CLIMAX") and CE.CAMERA[m]["pace"] == "fast" else CE.CAMERA[m]["pace"])
        start, _, end = CE.CAMERA[m]["frame"].partition(" → ")
        plan.append({"shot": s["n"], "file": s["clips"][0], "move": m, "speed": speed, "start": start,
                     "end": end or start, "why": f"{act[3].split(':')[0]} in {act[0].split('. ')[1].lower()}: "
                                                 f"{'a face-safe ' if faces else 'a '}{CE.CAMERA[m]['pace']} move",
                     "tool": CE.CAMERA[m]["tool"], "rendered_here": m in RENDERED_HERE})
    return plan


def acts(plan, sh):
    end = plan["length"]
    drop = plan["drop"]
    hook_end = next((s["end"] for s in sh if s["end"] >= 1.0), 2.0)
    hook_end = min(hook_end, 2.5)
    payoff = next((s["t"] for s in sh if s["role"] in ("outro", "finale")), end - 3.0)
    return [("1. HOOK", 0.0, hook_end, "curiosity: stop the scroll", 2),
            ("2. JOURNEY", hook_end, drop, "anticipation: discovery building to the drop", 3),
            ("3. CLIMAX", drop, payoff, "euphoria: the drop, peak energy", 5),
            ("4. PAYOFF", payoff, end, "warmth: land on emotion, loop", 2)]


def curve(plan, sh, step=2.0):
    end = plan["length"]
    vals = []
    t = 0.0
    while t < end:
        n = sum(1 for s in plan["segments"] if t <= s["t"] < t + step)
        vals.append(n / step)
        t += step
    top = max(vals) or 1
    bars = "▁▂▃▄▅▆▇█"
    return "".join(bars[min(7, int(v / top * 7.99))] for v in vals), step


# ---------------------------------------------------------------- colour
def colour_recipe(plan):
    g = plan.get("grade") or "natural"
    f = grading.grade_filter(g if g in ("pulse", "day", "teal-orange", "natural") else "natural", 0.0) or ""
    num = lambda k: float(re.search(rf"{k}=(-?[\d.]+)", f).group(1)) if re.search(rf"{k}=(-?[\d.]+)", f) else None
    curves = re.search(r"curves=all='([^']+)'", f)
    pts = [tuple(map(float, p.split("/"))) for p in curves.group(1).split()] if curves else [(0, 0), (1, 1)]
    lift, white = pts[0][1], pts[-1][1]
    sat, con = num("saturation") or 1.0, num("contrast") or 1.0
    bs, rh = num("bs") or 0.0, num("rh") or 0.0
    return {"preset": g, "ffmpeg": f, "lift": lift, "white": white, "sat": sat, "contrast": con, "bs": bs, "rh": rh,
            "resolve": f"Lift master +{lift * 100:.0f} (≈ Offset +{lift * 40:.1f}), Gain master {white:.2f}, "
                       f"Contrast {con:.2f}, Saturation {sat * 50:.0f} (50 = neutral), shadows toward blue {bs * 100:.0f} "
                       f"units, highlights toward warm {rh * 100:.0f} units",
            "capcut": f"Adjust → Brightness 0, Contrast {round((con - 1) * 150):+d}, Saturation {round((sat - 1) * 100):+d}, "
                      f"Temperature {round(rh * 300 - bs * 150):+d}, Shadows {round(lift * 120):+d}, "
                      f"Highlights {round((white - 1) * 150):+d}, Grain {'+10' if plan.get('film') else '0'}",
            "lut": "Free LUT option: a neutral Rec.709 'film/teal' LUT at 40–60 % strength on top of this recipe "
                   "(only LUT packs whose licence allows commercial use)"}


SCENE_ADJ = {
    "underwater": "warm +8, remove cyan/green cast, lift midtones, cut saturation of blue 10 %",
    "golden": "protect skin hue (orange 30°), soften highlights −10, keep warmth, no extra saturation",
    "ocean": "hold highlights −10 on sparkles, slight cyan in shadows, keep water turquoise not neon",
    "people": "skin first: hue vs hue qualifier on skin, saturation −5 on skin, no orange push",
    "place": "greens −5 saturation, shift toward yellow-green, add 5 % contrast",
}


def dominant(tags_list):
    c = {}
    for tags in tags_list:
        for t in tags:
            c[t] = c.get(t, 0) + 1
    for t in ("underwater", "golden", "people", "ocean", "place"):
        if c.get(t, 0) >= max(1, len(tags_list) * 0.3):
            return t
    return "place"


# ---------------------------------------------------------------- sound map
AMBIENCE = {"underwater": "underwater room tone + slow bubbles", "ocean": "gentle waves lapping + distant surf",
            "place": "tropical birds + breeze in palms", "people": "light group walla/laughter bed",
            "golden": "evening sea + soft wind"}
FOLEY = {"underwater": "bubbles, fin kicks", "ocean": "water splashes, wet footsteps", "place": "footsteps on sand, leaves",
         "people": "claps, laughs, high-fives", "golden": "glasses clink, sand steps"}


def sound_rows(plan, items, act_list):
    by = {r["file"]: r for r in items}
    rows = []
    for name, a, b, emotion, _ in act_list:
        clips = [s["clip"] for s in plan["segments"] if a <= s["t"] < b and s["clip"] in by]
        place_tags = [[t for t in by[c]["tags"] if t != "people"] for c in clips]
        dom = dominant(place_tags) if clips else "place"  # ambience comes from the PLACE, not from people
        crowd = sum(by[c].get("faces", 0) >= 3 for c in clips)
        faces = sum(by[c].get("faces", 0) > 0 for c in clips)
        ev = [n for t, n in plan.get("sfx", []) if a - 0.01 <= t < b]
        cnt = {n: ev.count(n) for n in sorted(set(ev))}
        duck = []
        if plan.get("gap") and a <= plan["gap"][0] < b:
            duck.append(f"music muted {plan['gap'][0]:.2f}–{plan['gap'][1]:.2f} s (the gap)")
        if any(a <= m[0] < b for m in plan.get("muffled", [])):
            duck.append("music low-passed 450 Hz while underwater")
        if any(a <= m[0] < b for m in plan.get("filter_open", [])):
            duck.append("filter opens 600 → 5000 Hz into the drop")
        duck.append("music −6 dB under natural-sound J-cuts (if --natsound)")
        amb = AMBIENCE[dom] + (" + light group walla" if crowd else "")
        fol = FOLEY[dom] + (", laughs and breaths from the people on screen" if faces else "")
        rows.append({"scene": name, "time": f"{a:.2f}–{b:.2f}", "ambience": amb, "foley": fol,
                     "whoosh": cnt.get("whoosh", 0) + cnt.get("swell", 0), "risers": cnt.get("riser", 0),
                     "impacts": cnt.get("impact", 0), "other": ", ".join(f"{k}×{v}" for k, v in cnt.items()
                                                                          if k not in ("whoosh", "swell", "riser", "impact")) or "-",
                     "ducking": "; ".join(duck)})
    return rows


# ---------------------------------------------------------------- missing shots
def missing_shots(items, notes, aspect):
    use = [r for r in items if r["role"] != "reject"]
    note_by = {n["file"]: n for n in notes}
    refs_by_setting = {}
    for r in sorted(use, key=lambda r: (r.get("faces", 0) > 0, -r.get("quality", 0))):  # people-free refs first
        if r["type"] == "photo":
            key = r.get("setting") or ("underwater" if "underwater" in r["tags"] else "ocean" if "ocean" in r["tags"]
                                       else "land")
            key = {"sea_surface": "ocean", "beach": "ocean", "indoor": "land", "aerial": "ocean"}.get(key, key)
            refs_by_setting.setdefault(key, []).append(r)
    gaps = []
    est = [r for r in use if r.get("faces", 0) == 0 and ("place" in r["tags"] or "ocean" in r["tags"])
           and "underwater" not in r["tags"] and r.get("quality", 0) >= 0.6]
    if not est:
        gaps.append(("establishing", "a wide establishing view that shows where we are",
                     "slow forward aerial drift with a gentle rise", ["ocean", "land"]))
    if sum(r["type"] == "video" for r in use) < 4:
        gaps.append(("b-roll texture", "a close, moving texture shot of the same water/vegetation (detail B-roll for "
                     "transitions)", "slow lateral slide close to the surface", ["ocean", "land", "underwater"]))
    if not any("golden" in r["tags"] for r in use) and not any(r["role"] in ("finale", "outro") for r in use):
        gaps.append(("closing", "a calm closing wide of the same place to end on", "slow pull-back", ["ocean", "land"]))
    out = []
    for k, (kind, what, move, pref) in enumerate(gaps):
        # ONE coherent setting: the preferred setting with the most reference photos (never mix underwater and land)
        options = [p for p in pref if refs_by_setting.get(p)]
        if not options:
            continue
        best = max(options, key=lambda p: (len(refs_by_setting[p]), -pref.index(p)))
        refs = refs_by_setting[best][:3]
        no_people = all(r.get("faces", 0) == 0 for r in refs)
        seen = "; ".join(SD.sentence(note_by[r["file"]]["subject"]) for r in refs if r["file"] in note_by) or \
            ", ".join(sorted({t for r in refs for t in r["tags"] if t in ("ocean", "place", "underwater", "golden")}))
        who = "no people in frame (a place shot: the references only define the location, light and colour)"
        _ = no_people
        setting_word = {"underwater": "underwater reef", "ocean": "sea and shoreline", "land": "island land"}[best]
        prompt = (f"Photorealistic documentary travel footage, one continuous 5 second shot: {what}, of the SAME "
                  f"{setting_word} shown in the reference photos ({seen}). Use only elements visible in the references: "
                  f"no new landmarks, buildings, signs or logos; {who}. Camera: {move}; modern smartphone or drone, "
                  f"natural motion blur. Match the references' light direction, colour palette, white balance and "
                  f"grain exactly. 1080p, {aspect}. Avoid: warped hands, plastic skin, text artifacts, morphing, "
                  f"invented landmarks, CGI look.")
        if len(prompt) > SD.PROMPT_LIMIT:  # never cut the Avoid clause: shorten the reference descriptions instead
            seen = ", ".join(s_.split(",")[0] for s_ in seen.split("; "))
            prompt = re.sub(r"\(.*?\)\. Use only", f"({seen}). Use only", prompt, count=1, flags=re.S)
        out.append({"id": f"G{k + 1}", "kind": kind, "setting": best, "prompt": prompt[:SD.PROMPT_LIMIT],
                    "refs": [r["file"] for r in refs],
                    "paid": {"tool": "Higgsfield generate_video", "model": "seedance_2_5",
                             "params": {"mode": "omni_reference", "resolution": "1080p", "duration": 5,
                                        "aspect_ratio": aspect, "generate_audio": False,
                                        "medias": [{"role": "image_references", "value": "{{media:%s}}" % r["file"]}
                                                   for r in refs]}},
                    "free": "Kling / Luma Dream Machine / Hailuo free tier: upload reference 1 as the image, paste the "
                            "prompt, 5 s, 1080p if the tier allows (free tiers often watermark or limit commercial use: "
                            "check the tier's terms). Local: ComfyUI + Wan 2.x / LTX-Video image-to-video with the same prompt."})
    return out


# ---------------------------------------------------------------- EDL (Resolve)
def tc(sec, fps):
    f = int(round(sec * fps))
    return f"{f // (3600 * fps):02d}:{f // (60 * fps) % 60:02d}:{f // fps % 60:02d}:{f % fps:02d}"


def edl(plan, title, fps):
    L = [f"TITLE: {title}", "FCM: NON-DROP FRAME", ""]
    n = 0
    for s in plan["segments"]:
        n += 1
        rec_in, rec_out = s["t"], s["t"] + s["frames"] / fps
        sp = s.get("speed", 1.0)
        src_in = 0.0 if s.get("image") or s["clip"] == "WHITE" else s.get("src", 0.0)
        src_out = src_in + s["frames"] / fps * sp
        reel = "BL" if s["clip"] == "WHITE" else "AX"
        L.append(f"{n:03d}  {reel:<8} V     C        {tc(src_in, fps)} {tc(src_out, fps)} {tc(rec_in, fps)} {tc(rec_out, fps)}")
        if s["clip"] == "WHITE":
            L.append("* WHITE FLASH: replace this black slug with a white solid (Effects > Generators > Solid Color)")
        else:
            L.append(f"* FROM CLIP NAME: {s['clip']}")
        if sp != 1.0:
            L.append(f"M2   AX       {fps * sp:05.1f}                {tc(src_in, fps)}")
        if s["fx"]:
            L.append(f"* EFFECTS: {', '.join(s['fx'])}")
        L.append("")
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- Blender
BLENDER_TEMPLATE = '''# Blender 2.5D photo parallax: {file}  (generated by production_pack.py; run: blender -b -P this_file.py)
# Needs a depth map: {depth}  (Depth Anything V2 or MiDaS, white = near). Tested for syntax only: Blender was not
# available where this was generated, so check the first frames before a full render.
import bpy, os
IMG = r"{image}"
DEPTH = r"{depth}"
FPS, FRAMES = {fps}, {frames}
RES_X, RES_Y = {rx}, {ry}
FOCAL_MM = {focal}
OUT = r"{out}"
DISPLACE = 0.18  # parallax strength: keep subtle (0.1-0.25)

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
scn.render.fps, scn.frame_start, scn.frame_end = FPS, 1, FRAMES
scn.render.resolution_x, scn.render.resolution_y = RES_X, RES_Y
scn.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in [e.identifier for e in
    bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items] else "BLENDER_EEVEE"

img = bpy.data.images.load(IMG)
aspect = img.size[0] / img.size[1]
bpy.ops.mesh.primitive_plane_add(size=2)
plane = bpy.context.active_object
plane.scale = (aspect, 1, 1)
bpy.ops.object.modifier_add(type="SUBSURF")
plane.modifiers["Subdivision"].subdivision_type = "SIMPLE"
plane.modifiers["Subdivision"].levels = plane.modifiers["Subdivision"].render_levels = 6
tex = bpy.data.textures.new("depth", type="IMAGE")
tex.image = bpy.data.images.load(DEPTH)
disp = plane.modifiers.new("Displace", type="DISPLACE")
disp.texture, disp.strength, disp.texture_coords = tex, DISPLACE, "UV"

mat = bpy.data.materials.new("photo")
mat.use_nodes = True
nt = mat.node_tree
nt.nodes.clear()
t = nt.nodes.new("ShaderNodeTexImage"); t.image = img
e = nt.nodes.new("ShaderNodeEmission")
o = nt.nodes.new("ShaderNodeOutputMaterial")
nt.links.new(t.outputs["Color"], e.inputs["Color"]); nt.links.new(e.outputs["Emission"], o.inputs["Surface"])
plane.data.materials.append(mat)

cam_data = bpy.data.cameras.new("cam"); cam_data.lens = FOCAL_MM
cam = bpy.data.objects.new("cam", cam_data); scn.collection.objects.link(cam); scn.camera = cam
# camera path: {move}
cam.location = {start}; cam.keyframe_insert("location", frame=1)
cam.location = {end}; cam.keyframe_insert("location", frame=FRAMES)
for fc in cam.animation_data.action.fcurves:
    for kp in fc.keyframe_points:
        kp.interpolation = "BEZIER"; kp.easing = "EASE_IN_OUT"

scn.render.image_settings.file_format = "PNG"
scn.render.image_settings.color_mode = "RGBA"
scn.render.filepath = os.path.join(OUT, "frame_")
# For ProRes 4444 with alpha instead: scn.render.image_settings.file_format = "FFMPEG";
# scn.render.ffmpeg.format = "QUICKTIME"; scn.render.ffmpeg.codec = "PRORES"; scn.render.ffmpeg.ffmpeg_prores_profile = "4444"
bpy.ops.render.render(animation=True)
'''


def blender_script(sh, file, platform, fps, outdir):
    rx, ry = (1080, 1920) if platform == "9:16" else (1920, 1080)
    frames = max(12, int(round(sh["dur"] * fps)) + 12)  # +12 frames handle
    stem = os.path.splitext(file)[0]
    move = "slow dolly-in with a slight lateral drift (parallax reveals depth)"
    return BLENDER_TEMPLATE.format(file=file, image=f"<path to>/{file}", depth=f"<path to>/depth/{stem}_depth.png",
                                   fps=fps, frames=frames, rx=rx, ry=ry, focal=35, out=f"{outdir}/{stem}/", move=move,
                                   start="(-0.08, 0.0, 3.2)", end="(0.08, 0.02, 2.75)")


# ---------------------------------------------------------------- licensing
def licensing(brief, plan, gens, missing, font):
    music = brief.get("music_file") or "song (not named in the brief)"
    lic = brief.get("music_license")
    rows = [("Music", music, lic or "UNVERIFIED", "per licence" if lic else "unknown",
             "OK" if lic else "BLOCKER: confirm the licence (commercial use, attribution, platform Content ID) before "
                              "publishing; if unclear, swap for Pixabay Music / YouTube Audio Library / Uppbeat and "
                              "record its licence here")]
    rows.append(("SFX", "whoosh, riser, impact, splash, swell, click, heartbeat, tape-stop, rewind",
                 "original, synthesised by sound_design.py", "none", "OK"))
    fname = os.path.basename(font or "")
    flic = ("SIL Open Font License 1.1 (commercial use OK, no attribution needed)" if "Inter" in fname else
            "DejaVu fonts licence (Bitstream Vera derived; free, commercial use OK)" if "DejaVu" in fname else
            "UNVERIFIED: check the font's licence")
    rows.append(("Font", fname or "none", flic, "none", "OK" if "UNVERIFIED" not in flic else "CHECK"))
    if gens or missing:
        rows.append(("AI-generated footage", f"{len(gens)} animated photos, {len(missing)} missing-shot generations",
                     "your Higgsfield / AI-tool plan terms", "label as AI per platform rules",
                     "CHECK: confirm your plan allows commercial use; use the platform's AI label"))
    rows.append(("Your footage", "photos and clips you shot", "yours", "none", "OK"))
    if brief.get("people"):
        rows.append(("People on screen", str(brief["people"]), "consent", "none",
                     "CHECK: everyone recognisable agrees to appear (written release for commercial or sponsored use)"))
    rows.append(("Stock / LUT packs", "none used yet", "Pexels / Pixabay / Coverr licences; LUT pack licence",
                 "usually none", "If added: record source URL + licence here; never use footage of named landmarks "
                                 "you did not visit as if it were yours"))
    return rows


# ---------------------------------------------------------------- QA
def qa(plan, items, sh, ups, gens, lic_rows, brief):
    by = {r["file"]: r for r in items}
    res = []
    first_txt = min([x[0] for x in plan.get("texts", [])] or [99])
    first_cut = sh[1]["t"] if len(sh) > 1 else 99
    hook_ok = first_cut <= 2.0 or first_txt <= 1.0
    res.append(("Hook in the first 2 s", "PASS" if hook_ok else "FAIL",
                f"first cut at {first_cut:.2f} s, first text at {first_txt if first_txt < 99 else '-'}"))
    for name, a, b, _, _ in acts(plan, sh):
        n = sum(1 for s in plan["segments"] if a <= s["t"] < b)
        rate = n / max(b - a, 0.1)
        res.append((f"Pacing {name}", "PASS" if rate >= 0.4 else "WARN", f"{rate:.1f} cuts/s"))
    from collections import Counter
    cnt = Counter(s["clip"] for s in plan["segments"] if s["clip"] != "WHITE")
    top = cnt.most_common(1)[0] if cnt else ("-", 0)
    res.append(("Continuity / repetition", "PASS" if top[1] <= 5 else "WARN", f"most reused {top[0]} ×{top[1]}"))
    jumps = 0
    hard = [s for s in sh if s["kind"] not in ("burst", "whiteflash") and s["clips"][0] in by]
    for x, y in zip(hard, hard[1:]):
        hx, hy = by[x["clips"][0]].get("hue", -1), by[y["clips"][0]].get("hue", -1)
        if hx >= 0 and hy >= 0 and SD_hue(hx, hy) > 60 and y["transition"] == "hard cut on the beat":
            jumps += 1
    res.append(("Colour match between cuts", "PASS" if jumps <= 3 else "WARN",
                f"{jumps} hard cuts with a big hue jump (soften with a transition or the per-scene grade)"))
    res.append(("Audio levels", "AFTER RENDER", "mix targets −14 LUFS / −1 dBTP; verify with qc_check.py"))
    speech = any("natsound" in r["tags"] for r in items)
    res.append(("Subtitles", "CHECK" if speech else "N/A",
                "real speech in clips: transcribe with Whisper, burn captions inside the safe zone" if speech else
                "no dialogue in the edit"))
    size = plan.get("size", "1080x1920")
    plat = brief.get("platform") or "9:16"
    w, h = map(int, size.split("x"))
    ok = (h > w) == (plat == "9:16")
    res.append(("Platform specs", "PASS" if ok else "FAIL", f"{size} @ {plan.get('fps', 30)} fps for {plat}"))
    blockers = [r for r in lic_rows if r[4].startswith("BLOCKER")]
    res.append(("Licensing sheet", "FAIL" if blockers else "PASS", f"{len(blockers)} blocker(s)"))
    # weakest shots
    weak = []
    for s in sh:
        if s["kind"] in ("burst", "whiteflash") or s["clips"][0] not in by:
            continue
        r = by[s["clips"][0]]
        score, why, fix = r.get("quality", 0.5), [], []
        if "tilted" in r["tags"]:
            score -= 0.2; why.append("crooked horizon"); fix.append("rotate/straighten (Adobe auto-straighten [FREE])")
        if any(u["file"] == r["file"] for u in ups):
            score -= 0.15; why.append("low resolution"); fix.append("upscale (Upscayl [FREE] or Higgsfield [PAID])")
        if cnt.get(r["file"], 0) > 4:
            score -= 0.1; why.append(f"reused ×{cnt[r['file']]}"); fix.append("swap in a fresh shot")
        if "generated" in r["tags"]:
            score -= 0.1; why.append("AI-generated"); fix.append("check faces/hands frame by frame")
        if r.get("quality", 1) < 0.6:
            why.append(f"quality {r.get('quality', 0):.2f}"); fix.append("replace, or shorten to < 0.5 s")
        if s["image"] and s["dur"] >= 2.0:
            score -= 0.05; why.append(f"still photo held {s['dur']:.1f} s"); fix.append("parallax or animate it")
        weak.append((score, s["n"], r["file"], ", ".join(why) or "lowest score", "; ".join(fix) or "keep, but watch it"))
    weak.sort()
    seen_f, uniq = set(), []
    for w_ in weak:  # one row per file: the fix applies to the asset, not to each cut
        if w_[2] not in seen_f:
            seen_f.add(w_[2])
            uniq.append(w_)
    return res, uniq[:5]


def SD_hue(a, b):
    d = abs(a - b) % 180
    return min(d, 180 - d)


# ---------------------------------------------------------------- parts 1-3: edit plan, VFX/SFX, prompts
TECHNIQUES = {  # technique -> how to detect it in the plan (or None = editor-only, suggested)
    "beat cuts": lambda p, sh: sum(1 for s in sh if s["transition"] == "hard cut on the beat"),
    "flash cuts": lambda p, sh: sum(1 for s in sh if s["kind"] == "burst"),
    "speed ramps (ease in-out)": lambda p, sh: sum(1 for s in sh if "→" in s["ramp"]),
    "push-in on beat": lambda p, sh: sum(1 for s in sh if "pushin" in s["fx"]),
    "freeze frames": lambda p, sh: sum(1 for s in sh if "freeze" in s["fx"]),
    "reverse": lambda p, sh: sum(1 for s in sh if "reverse" in s["fx"]),
    "stutter": lambda p, sh: sum(1 for s in sh if "stutter" in s["fx"]),
    "smash cut (the drop)": lambda p, sh: sum(1 for s in sh if s.get("role") == "drop"),
    "J / L cuts (natural sound)": lambda p, sh: 0,
    "kinetic typography": lambda p, sh: len(p.get("texts", [])),
    "hold on the best frame": lambda p, sh: sum(1 for s in sh if s["kind"] in ("hold", "breath", "outro") and s["dur"] >= 1.5),
    "match cuts": None, "jump cuts": None, "cut on action": None, "split screen": None, "masking and reveals": None,
    "time remapping (curves)": None, "picture-in-picture": None,
}


def write_parts(out, plan, items, sh, cam, chosen, by, anim_log, notes, gens, miss, platform, fps, bible, motion=None):
    secs = ED.music_sections(plan)
    cam_by = {c["shot"]: c for c in cam}
    texts = plan.get("texts", [])
    rows = []
    for i, s in enumerate(sh):
        r = by.get(s["clips"][0], {}) if s["clips"] and s["clips"][0] != "WHITE" else {}
        sec = ED.section_at(secs, s["t"])
        s["size"] = ED.shot_size(r) if r else "-"
        s["dir"] = r.get("move_dir", "static") if r else "static"
        s["move"] = cam_by.get(s["n"], {}).get("move") or s["camera"].split(",")[0]
        nxt = sh[i + 1] if i + 1 < len(sh) else None
        speed = ("100 %" if s["ramp"] == "-" else f"ramp {s['ramp']}, ease in-out (bezier 0.42/0.58)" if "→" in s["ramp"]
                 else s["ramp"])
        cue = f"{sec['name']} · {s['beat']}" + (" · DROP" if abs(s["t"] - plan["drop"]) < 0.05 else "") + \
              (" · break" if sec["name"] == "breath" and abs(s["t"] - sec["start"]) < 0.05 else "")
        on = [x[2] for x in texts if s["t"] - 0.01 <= x[0] < s["end"]]
        tags = r.get("tags", [])
        dom = next((t for t in ("underwater", "golden", "people", "ocean", "place") if t in tags), "place")
        purpose = {"hook": "stop the scroll", "opener": "say where we are", "drop": "release the build: peak action",
                   "finale": "land on the group: the payoff", "outro": "strong last frame", "pause": "breath before the drop",
                   "hero_people": "emotional peak", "hero_place": "postcard", "hero_ocean": "wonder"}.get(
            s.get("role"), {"burst": "energy burst", "whiteflash": "chapter transition", "breath": "let it breathe"}.get(
                s["kind"], f"{sec['name']} rhythm"))
        rows.append([s["n"], ED.tc(s["t"], fps), ED.tc(s["end"], fps), f"{s['dur']:.2f}",
                     (f"burst ×{len(s['clips'])}" if s["kind"] == "burst" else s["clips"][0]), s["size"], s["camera"], speed,
                     s["transition"], nxt["transition"] if nxt else "end (strong last frame)",
                     ", ".join(v[0] for v in s["vfx"]) or "-", ", ".join(s["sfx"]) or "-", cue, " / ".join(on) or "-",
                     SCENE_ADJ.get(dom, "-") if r else "-", purpose])
    hdr = ["#", "In", "Out", "Dur", "Source", "Shot size", "Camera move", "Speed", "Transition in", "Transition out", "VFX",
           "SFX", "Music cue", "Text on screen", "Colour adjustment", "Purpose"]
    pac = ED.pacing_report([dict(s, move=s["move"]) for s in sh], secs)
    used = {k: (f(plan, sh) if f else 0) for k, f in TECHNIQUES.items()}
    E = ["# Edit plan", "", f"Music: {plan['bpm']} BPM · drop {plan['drop']:.2f} s · length {plan['length']:.2f} s · "
         f"{len(plan.get('energy') or [])} energy points analysed", "", "## Structure", "",
         "| Section | In | Out | Duration | Pace | Music |", "|---|---|---|---|---|---|"]
    E += [f"| {x['name']} | {ED.tc(x['start'], fps)} | {ED.tc(x['end'], fps)} | {x['end'] - x['start']:.2f} s | "
          f"{'hype 0.3-1.2 s cuts' if x['kind'] == 'hype' else 'emotional 2-5 s holds'} | {x['cue']} |" for x in secs]
    E += ["", "## Shot-by-shot", "", "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    E += ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    E += ["", "## Techniques", "", "| Technique | Used | Where / how |", "|---|---|---|"]
    for k, n in used.items():
        how = (f"{n}× in this plan" if n else "editor step: see the build sheets" if TECHNIQUES[k] is None else
               "available: add with --natsound" if "J / L" in k else "not used this time")
        E.append(f"| {k} | {'yes' if n else '-'} | {how} |")
    E += ["", "## Pacing check", ""] + ([f"- {p_}" for p_ in pac[:30]] or ["- all rules met"]) + \
         ([f"- engine note: {n_}" for n_ in plan.get("notes", [])])
    open(os.path.join(out, "edit_plan.md"), "w").write("\n".join(E) + "\n")
    with open(os.path.join(out, "edit_plan.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(hdr)
        w.writerows(rows)
    # titles + subtitles
    T = ["# Titles and subtitles", "", f"Platform {platform}: safe zone {ED.PLATFORMS[platform]['safe']}.", "",
         "| In | Out | Text | Style | Font | Size | Animation | Position |", "|---|---|---|---|---|---|---|---|"]
    T += [f"| {r_['in']} | {r_['out']} | {r_['text']} | {r_['style']} | {r_['font']} | {r_['size_px']} px | {r_['animation']} | "
          f"{r_['position']} |" for r_ in ED.titles_spec(platform, texts, fps)]
    T += ["", "## Subtitles (Whisper)", ""] + [f"{i + 1}. {x}" for i, x in enumerate(ED.SUBTITLE_STEPS)]
    T += ["", "| Platform | Size | Position | Max chars per line |", "|---|---|---|---|"]
    T += [f"| {k} | {v['sub_px']} px | {v['sub_y']} | {v['max_chars']} |" for k, v in ED.PLATFORMS.items()]
    open(os.path.join(out, "titles_subtitles.md"), "w").write("\n".join(T) + "\n")
    # premiere + generic build sheets
    Pm = ["# Build sheet: Adobe Premiere Pro", "", "*Manual steps (no Premiere connector).*", "", "**Track layout:** " +
          "; ".join(ED.PREMIERE_TRACKS), "",
          f"1. New sequence {ED.PLATFORMS[platform]['canvas'][0]}×{ED.PLATFORMS[platform]['canvas'][1]}, {fps} fps. "
          "File → Import → `timeline.edl` (same EDL as Resolve) and relink.",
          f"2. Music on A1. Add markers on the beats ({plan['bpm']} BPM) and on the drop ({plan['drop']:.2f} s).",
          "3. For each row of edit_plan.md:", "   - push-in: Motion → Scale 100 → 105 (linear) across the shot;",
          "   - punch: Scale 118 → 100 in 6 frames (Ease Out);",
          "   - speed ramp: Time Remapping → Speed keyframes 250 % → 50 %, drag the handles to curve (ease in-out), the "
          "slow peak on the beat marker;",
          "   - zoom-through: Transform Scale 135 → 100 in 5 frames + Gaussian Blur 30 → 0 in 3 frames;",
          "   - whip: Transform Rotation 126° → 0 in 8 frames, Shutter Angle 360;",
          "   - light leak: overlay on V2, Blend Mode Screen, Opacity 100 → 0 % in 0.5 s;",
          "   - glitch: VR Digital Glitch (subtle) 3 frames; shutter flash: Lumetri Exposure +2 for 1 frame, −1.5 the next;",
          "   - freeze: Frame Hold on the best frame (Add Frame Hold);",
          "4. Lumetri Color: base look per production.md §3; per-scene adjustments per edit_plan 'Colour adjustment'.",
          "5. Text from titles_subtitles.md (Essential Graphics, Inter ExtraBold), inside the safe zone.",
          "6. Audio from sfx_cues.md: Essential Sound → Music ducking 4-8 dB under Dialogue; Loudness Radar −14 LUFS, "
          "true peak −1.",
          "7. Export: H.264, match the sequence, VBR 2-pass 12-16 Mbps, AAC 48 kHz 320 kbps."]
    open(os.path.join(out, "build_premiere.md"), "w").write("\n".join(Pm) + "\n")
    G = ["# Build sheet: any editor", "", "1. Import the media folder and `timeline.edl` (CMX 3600: Resolve, Premiere, "
         "Final Cut via conversion, Avid, Vegas). If your editor has no EDL import, use `edit_plan.csv` row by row.",
         "2. Each row gives in/out, source, speed curve, transitions, VFX, SFX, text and colour: apply them in order.",
         "3. Audio: music, SFX design, natural sound, ambience, voiceover on separate tracks; levels from sfx_cues.md; "
         "master −14 LUFS / −1 dBTP.", "4. Export per versions.md."]
    open(os.path.join(out, "build_any_editor.md"), "w").write("\n".join(G) + "\n")
    # versions + reframing
    vp = ED.versions_plan(sh, by, plan, fps)
    V = ["# Versions", "", f"- **Main cut:** {plan['length']:.1f} s, {platform} (this plan).",
         f"- **Teaser (15-30 s):** {len(vp['teaser'])} shots, ~{vp['teaser_len']:.1f} s of picture: hook, the peak around "
         "the drop and the last frame. Re-plan it on the same song with `build_edit.py --length 20` (and trim to the "
         "drop), or cut these shots in this order:"]
    V += [f"  - {ED.tc(s['t'], fps)} {s['clips'][0] if s['clips'] else '-'} ({s.get('role') or s['kind']})" for s in vp["teaser"]]
    V += ["", "## Reframing plan (crop centred on the subject; 9:16 · 1:1 · 16:9)", "",
          "| Clip | Source size | Focus (x, y) | 9:16 crop x,y,w,h | 1:1 crop | 16:9 crop |", "|---|---|---|---|---|---|"]
    seen = set()
    for s in sh:
        f = s["clips"][0] if s["clips"] else None
        if not f or f in seen or f not in by:
            continue
        seen.add(f)
        r = by[f]
        if r["type"] == "photo":
            ex = SD.exif_facts(r["path"])
            w_, h_ = ex.get("width"), ex.get("height")
        else:
            w_, h_ = SD.video_size(r["path"])
        if not w_:
            continue
        fx, fy = ED.focus_point(r["path"], r.get("best_t", 0.5), r["type"] == "photo")
        crops = [ED.reframe(w_, h_, fx, fy, t) for t in ("9:16", "1:1", "16:9")]
        V.append(f"| {f} | {w_}×{h_} | {fx:.2f}, {fy:.2f} | " + " | ".join(f"{c[0]},{c[1]},{c[2]},{c[3]}" for c in crops) + " |")
    V += ["", "Apply with FFmpeg `crop=w:h:x:y` per clip, Resolve/Premiere position keyframes, or Adobe `video_resize`. "
          "Re-check titles against each platform's safe zone (titles_subtitles.md)."]
    open(os.path.join(out, "versions.md"), "w").write("\n".join(V) + "\n")
    # VFX + SFX
    vrows, vnotes = VS.vfx_plan(sh, by, plan, chosen, bool(plan.get("film")))
    X = ["# VFX plan", "", "Rules: subtle and motivated; ≤ 2 heavy effects per shot; no effect more than 3 times; no "
         "colour-changing compositing on faces.", "", "| Shot | Timecode | Effect | Tool | Layers | Parameters | Intensity | "
         "Duration | Fallback | Why |", "|---|---|---|---|---|---|---|---|---|---|"]
    X += [f"| {r_['shot']} | {r_['tc']} | {r_['effect']}{' (heavy)' if r_['heavy'] else ''} | {r_['tool']} | {r_['layers']} | "
          f"{r_['params']} | {r_['intensity']}/10 | {r_['duration']} | {r_['fallback']} | {r_['why']} |" for r_ in vrows]
    X += ["", "**Rule check:** " + ("; ".join(vnotes) if vnotes else "all VFX rules met")]
    open(os.path.join(out, "vfx_plan.md"), "w").write("\n".join(X) + "\n")
    cues = VS.sfx_cues(plan, sh, by, secs)
    C = ["# SFX cue map (timecoded)", "", "Mix: voice first · music ducked 4-8 dB under voice / natural sound · SFX peaks "
         "never above music peaks · −14 LUFS integrated, −1 dBTP. Levels are relative to the music (0 dB).", "",
         "| Timecode | Layer | Sound | Source | Level | EQ | Reverb | Syncs with |", "|---|---|---|---|---|---|---|---|"]
    C += [f"| {c_['tc']} | {c_['layer']} | {c_['sound']} | {c_['source']} | {c_['db']} dB | {c_['eq']} | {c_['reverb']} | "
          f"{c_['sync']} |" for c_ in cues]
    mc = VS.mix_check()
    C += ["", "**Mix check:** " + ("; ".join(mc) if mc else "all SFX sit below the music; ducking and loudness built in")]
    open(os.path.join(out, "sfx_cues.md"), "w").write("\n".join(C) + "\n")
    with open(os.path.join(out, "sfx_cues.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["timecode", "layer", "sound", "source", "db", "eq", "reverb", "sync"])
        w.writerows([[c_["tc"], c_["layer"], c_["sound"], c_["source"], c_["db"], c_["eq"], c_["reverb"], c_["sync"]] for c_ in cues])
    # prompt cards
    look = (chosen or {}).get("look") or plan.get("grade") or "natural"
    cs, probs = PC.cards(items, sh, notes, gens, miss, cam, look, platform, bible, anim_log, motion)
    open(os.path.join(out, "prompt_cards.md"), "w").write(PC.render_cards(cs, probs))
    open(os.path.join(out, "master_prompt_sheet.md"), "w").write(PC.master_sheet(cs))
    return {"sections": secs, "pacing": pac, "vfx_notes": vnotes, "cues": len(cues), "cards": len(cs), "lint": probs}


# ---------------------------------------------------------------- writer
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--casting", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--story", help="story_director output dir (vision notes, generation plan)")
    ap.add_argument("--brief", help="brief.json with trip_name, music_mood, target_length, platform, people, "
                                    "music_file, music_license, logline_sentence")
    ap.add_argument("--out", default="production")
    ap.add_argument("--direction", help="chosen.json from creative_engine.py pick")
    ap.add_argument("--log", default=None, help="recipe log (default: the skill's state/recipe_log.json)")
    a = ap.parse_args()
    items = json.load(open(a.casting))["items"]
    plan = json.load(open(a.plan))
    brief = json.load(open(a.brief)) if a.brief and os.path.exists(a.brief) else {}
    notes, gens, ups, anim_log, blocked = [], [], [], {}, []
    if a.story:
        nf = os.path.join(a.story, "vision_notes.json")
        gf = os.path.join(a.story, "generation_plan.json")
        notes = json.load(open(nf))["photos"] if os.path.exists(nf) else []
        if os.path.exists(gf):
            g = json.load(open(gf))
            gens, ups, blocked = g.get("requests", []), g.get("upscales", []), g.get("blocked", [])
        lf = os.path.join(a.story, "animation_log.json")
        anim_log = json.load(open(lf)) if os.path.exists(lf) else {}
    apply_notes(items, notes)
    os.makedirs(os.path.join(a.out, "blender"), exist_ok=True)
    fps = plan.get("fps", 30)
    pw, ph = (int(v) for v in plan.get("size", "1080x1920").split("x"))
    platform = brief.get("platform") or ("9:16" if ph > pw else "16:9")
    title = brief.get("trip_name") or "Untitled trip"

    # questions (ask only what is missing)
    missing_q = [q for k, q in BRIEF_FIELDS.items() if not brief.get(k)]
    open(os.path.join(a.out, "questions.md"), "w").write(
        "# Questions for you\n\n" + ("\n".join(f"- {q}" for q in missing_q) if missing_q else "- none: the brief is complete")
        + "\n")

    inv = inventory(items)
    sh = shots(plan, items)
    act_list = acts(plan, sh)
    spark, step = curve(plan, sh)
    col = colour_recipe(plan)
    by = {r["file"]: r for r in items}
    miss = missing_shots(items, notes, platform)
    chosen = json.load(open(a.direction)) if a.direction else None
    cam = camera_plan(sh, by, chosen, act_list) if chosen else []
    if cam:
        json.dump(cam, open(os.path.join(a.out, "camera_plan.json"), "w"), indent=1)
        cbs = {c["shot"]: c for c in cam}
        for s in sh:
            if s["n"] in cbs:
                c = cbs[s["n"]]
                s["camera"] = f"{c['move']} ({c['speed']}: {c['start']} → {c['end']})" + \
                              ("" if c["rendered_here"] else f" [{c['tool']}]")

    # production.md
    sentence = brief.get("logline_sentence") or "(write the one sentence this trip is about)"
    P = [f"# Production document: {title}", "",
         f"**Platform:** {platform} · **Length:** {plan['length']:.1f} s (target {brief.get('target_length', '?')}) · "
         f"**Music:** {plan['bpm']} BPM, drop at {plan['drop']:.2f} s, mood: {brief.get('music_mood', '?')} · "
         f"**Concept:** {plan.get('story')} · **People:** {brief.get('people', '?')}", "",
         f"**Logline:** {title}: {sentence}", "",
         (f"**Creative direction:** {chosen['title']} ({chosen['story_name']} · {chosen['look']} · {chosen['sound']}). "
          f"Surprise: {chosen['surprise']}. Mood: {', '.join(chosen['keywords'])}." if chosen else
          "**Creative direction:** none chosen (run creative_engine.py propose / pick)"), "",
         "## 1. Intake inventory", "",
         "| File | Type | Role | Res | Orientation | Location | Time of day | Subject | Motion | Quality |",
         "|---|---|---|---|---|---|---|---|---|---|"]
    P += [f"| {r['file']} | {r['type']} | {r['role']} | {r['res']} | {r['orientation']} | {r['location']} | {r['time']} | "
          f"{r['subject']} | {r['motion']} | {r['quality']:.2f} |" for r in inv]
    P += ["", "## 2. Story", "", "| Act | Time | Emotion | Intensity |", "|---|---|---|---|"]
    P += [f"| {n} | {x:.2f}–{y:.2f} s | {e} | {'●' * k}{'○' * (5 - k)} |" for n, x, y, e, k in act_list]
    P += ["", f"**Emotional curve** (cuts per {step:.0f} s): `{spark}`", "",
          "The hook must land inside 2 s: see the QA sheet.", "", "## 3. Colour", "",
          f"**Base look ({col['preset']}):** `{col['ffmpeg']}`", "", f"- **DaVinci Resolve:** {col['resolve']}",
          f"- **CapCut:** {col['capcut']}", f"- **LUT:** {col['lut']}", "", "| Scene | Dominant | Per-scene adjustment |",
          "|---|---|---|"]
    for n, x, y, _, _ in act_list:
        clips = [s["clip"] for s in plan["segments"] if x <= s["t"] < y and s["clip"] in by]
        d = dominant([by[c]["tags"] for c in clips]) if clips else "place"
        P.append(f"| {n} | {d} | {SCENE_ADJ[d]} |")
    paid = [s for s in sh if s["paid"]]
    P += ["", "## 4. Tool routing", "",
          "Preference: free before paid, local before cloud, real footage before generated. Paid steps run only after "
          "you approve the estimated credits.", "",
          f"- Shots: {len(sh)}; shots needing a PAID tool: {len(paid)}; animated photos planned: {len(gens)}; "
          f"missing shots to generate: {len(miss)}; upscales: {len(ups)}",
          "- Available here: FFmpeg (local), Higgsfield and Adobe (connected). Not installed in this session: Blender, "
          "DaVinci Resolve, CapCut, Upscayl, Whisper, ComfyUI. For those, the build sheets give manual steps.", "",
          "## 5. Workflow order", "",
          "1. Intake  2. Story + shot list  3. Higgsfield generation (approved only)  4. Blender VFX / parallax  "
          "5. Adobe photo prep + grade  6. Resolve or CapCut assembly  7. Sound mix (−14 LUFS)  8. Export  9. Social versions", "",
          "## 6. Deliverables", "", "- `shot_list.md` / `shot_list.csv`", "- `sound_map.md`", "- `generation_prompts.md`",
          "- `build_resolve.md` + `timeline.edl` (preferred for a cinematic grade), `build_capcut.md` (quick social)",
          "- `blender/*.py` (2.5D parallax shots)", "- `adobe_prep.md`", "- `licensing.md`", "- `qa.md`", "- `questions.md`"]
    open(os.path.join(a.out, "production.md"), "w").write("\n".join(P) + "\n")

    # shot list
    hdr = ["#", "In", "Out", "Dur", "Beat", "Source", "Camera move", "Transition in", "Speed ramp", "VFX (effect · layers · intensity)",
           "SFX", "Tool", "Cost"]
    S = ["# Shot list", "", "| " + " | ".join(hdr) + " |", "|" + "---|" * len(hdr)]
    rows = []
    for s in sh:
        src = (f"{len(s['clips'])}-shot burst: {', '.join(dict.fromkeys(s['clips']))[:60]}" if s["kind"] == "burst"
               else s["clips"][0])
        vfx = "; ".join(" · ".join(v) for v in s["vfx"]) or "-"
        row = [s["n"], f"{s['t']:.2f}", f"{s['end']:.2f}", f"{s['dur']:.2f}", s["beat"], src, s["camera"], s["transition"],
               s["ramp"], vfx, ", ".join(s["sfx"]) or "-", " + ".join(s["tools"]), "PAID" if s["paid"] else "FREE"]
        rows.append(row)
        S.append("| " + " | ".join(str(x) for x in row) + " |")
    open(os.path.join(a.out, "shot_list.md"), "w").write("\n".join(S) + "\n")
    with open(os.path.join(a.out, "shot_list.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(hdr)
        w.writerows(rows)

    # sound map
    srows = sound_rows(plan, items, act_list)
    M = ["# Sound map", "", "Master: **−14 LUFS integrated, −1 dBTP**, 48 kHz (loudnorm in sound_design.py; verify with "
         "qc_check.py or the Fairlight loudness meter).", "",
         "| Scene | Time | Ambience | Foley | Whooshes/swells | Risers | Impacts | Other SFX | Music ducking |",
         "|---|---|---|---|---|---|---|---|---|"]
    M += [f"| {r['scene']} | {r['time']} | {r['ambience']} | {r['foley']} | {r['whoosh']} | {r['risers']} | {r['impacts']} | "
          f"{r['other']} | {r['ducking']} |" for r in srows]
    M += ["", "**Levels (relative to music):** " + ", ".join(f"{k} {v} dB" for k, v in sound_design.SFX_GAIN.items()),
          "", "**Sources (in preference order):**", "1. Synthesised SFX (sound_design.py, original) [FREE]",
          "2. Your own clips' natural sound (`--natsound` J-cuts) [FREE]",
          "3. Freesound (check each sound's CC licence; CC-BY needs credit), Pixabay, Mixkit, Zapsplat (free tier needs "
          "attribution) [FREE]: record every file in licensing.md",
          "4. Higgsfield sound-effect search (search_sound_effects / download_sound_effect) [PAID/plan: check before use]",
          "", "Ambience and foley beds are not synthesised: pick them from the free sources above and place them at "
          "−18 to −24 dB under the music."]
    open(os.path.join(a.out, "sound_map.md"), "w").write("\n".join(M) + "\n")

    # generation prompts
    G = ["# Generation prompts", "", "Real photos stay the hero. Generated content only fills gaps and must match their "
         "light, colour and grain. **Nothing runs before you approve the estimated credits.**", ""]
    if gens:
        G += ["## A. Animate your photos (image-to-video, the photo is the first frame)", ""]
        for q in gens:
            p = q["params"]
            G += [f"### #{q['index']} {p['medias'][0]['value']} → {p['model']} · {p.get('duration')} s · "
                  f"[PAID] Higgsfield · free alternative: Hailuo/Kling free tier with the same prompt", "", "```", p["prompt"], "```", ""]
    else:
        G += ["## A. Animate your photos", "", "Run `story_director.py draft/write` first if photos should move.", ""]
    if blocked:
        G += ["## Blocked from animation (they use the approved still with parallax / Ken Burns)", ""]
        G += [f"- `{b_['file']}`: " + "; ".join(b_["reasons"]) for b_ in blocked] + [""]
    G += ["## B. Missing shots (generated only because the gallery lacks them; your photos are the references)", ""]
    if not miss:
        G += ["None: the gallery covers establishing, B-roll and closing.", ""]
    for m in miss:
        G += [f"### {m['id']} {m['kind']} · references: {', '.join(m['refs'])}", "", "```", m["prompt"], "```", "",
              f"- [PAID] {m['paid']['tool']} `{m['paid']['model']}` params: `{json.dumps(m['paid']['params'])}`",
              f"- [FREE] {m['free']}", ""]
    open(os.path.join(a.out, "generation_prompts.md"), "w").write("\n".join(G) + "\n")
    json.dump({"missing_shots": miss}, open(os.path.join(a.out, "missing_shots.json"), "w"), indent=1)

    # Resolve
    open(os.path.join(a.out, "timeline.edl"), "w").write(edl(plan, title, fps))
    rx, ry = plan.get("size", "1080x1920").split("x")
    R = ["# Build sheet: DaVinci Resolve (free), preferred for the cinematic grade", "",
         "*Resolve is not installed in this session: follow these steps on your PC.*", "",
         "1. **Project settings:** timeline " + f"{rx}×{ry}, {fps} fps; Rec.709 Gamma 2.4; working folder = your media.",
         "2. **Media:** import the whole gallery folder (and `story/gen/` if generated). Keep original file names.",
         "3. **Timeline:** File → Import → Timeline → `timeline.edl`. Relink to the media folder. White-flash events "
         "import as black slugs: replace each with Effects → Generators → Solid Color (white), 2 frames.",
         "4. **Music:** put the song on A1 starting at 00:00:00:00 (trim it first if you used --music-offset)"
         f". Add markers on the beats (BPM {plan['bpm']}): the drop at {plan['drop']:.2f} s.",
         "5. **Speed ramps:** for each shot with a ramp in `shot_list.md`, Retime Controls → Speed Points: fast 250 % then "
         "50 % with the slow peak on the marked beat; Retime Process = Optical Flow.",
         "6. **Color page (nodes):** Node 1 balance (auto white balance, exposure match); Node 2 base look: "
         f"{col['resolve']}; Node 3 per-scene adjustment (see production.md §3); Node 4 film grain"
         + (" + glow on highlights (halation)" if plan.get("film") else " (off)") + ".",
         "7. **Fusion:** 2.5D parallax shots: drop the Blender PNG sequences on V2 over the photo; light leaks: radial "
         "gradient + Merge (Screen) 0.5 s; whip-spin: Transform angle 0.7π → 0 over 8 frames + Motion Blur.",
         "8. **Fairlight:** tracks A1 music, A2 SFX (levels per sound_map.md), A3 natural sound (−12 dB, J-cuts lead "
         "0.25 s), A4 ambience (−20 dB). Bus → Loudness meter target −14 LUFS, true peak −1 dBTP.",
         "9. **Subtitles:** only if there is speech: Whisper → .srt → import, Inter ExtraBold, inside the safe zone.",
         f"10. **Deliver:** H.264 or H.265, {rx}×{ry}, {fps} fps, 12–16 Mbps, AAC 48 kHz 320 kbps."]
    open(os.path.join(a.out, "build_resolve.md"), "w").write("\n".join(R) + "\n")

    # CapCut
    C = ["# Build sheet: CapCut (quick social versions / final assembly)", "",
         "*No CapCut connector exists: these are manual steps.*", "",
         f"1. New project, ratio {platform}. Import the gallery (+ generated clips) and the song.",
         f"2. Song on the main audio track; Beats → Auto generate (BPM {plan['bpm']}); add a marker at {plan['drop']:.2f} s (drop).",
         "3. Lay the shots in this order (times are timeline in/out; for bursts use the clip list in shot_list.csv, 2 frames each):", "",
         "| # | In | Out | Source | Speed | Transition | Effects | Text |", "|---|---|---|---|---|---|---|---|"]
    texts = plan.get("texts", [])
    for s in sh:
        t_on = [x[2] for x in texts if s["t"] - 0.01 <= x[0] < s["end"]]
        speed = ("Curve → Custom: 250 % then 50 % on the beat" if "→" in s["ramp"] else s["ramp"] if s["ramp"] != "-" else "100 %")
        tr = {"white flash (2 frames)": "white solid 2 frames (or 'Flash' transition, 0.1 s)", "whip-spin": "'Spin' style "
              "transition 0.25 s + motion blur", "zoom-through": "'Pull in' / zoom transition 0.2 s",
              "light leak": "light-leak overlay, Screen, 0.5 s"}.get(s["transition"], "cut")
        src = f"burst ×{len(s['clips'])}" if s["kind"] == "burst" else s["clips"][0]
        C.append(f"| {s['n']} | {s['t']:.2f} | {s['end']:.2f} | {src} | {speed} | {tr} | "
                 f"{', '.join(v[0] for v in s['vfx']) or '-'} | {' / '.join(t_on)[:40] or '-'} |")
    C += ["", f"4. **Filters / Adjust (whole timeline):** {col['capcut']}. Per-scene tweaks from production.md §3.",
          "5. **Text:** font Inter ExtraBold (Google Fonts), white, soft black shadow, centred inside the safe zone "
          "(9:16: keep 250 px clear top and bottom).",
          "6. **Audio levels:** music 0 dB; SFX per sound_map.md (whoosh −9, riser −8, impact −4); natural sound −12; "
          "ambience −20. Turn on 'Normalize loudness'.",
          "7. **Export (as requested):** 4K (2160×3840 for 9:16 / 3840×2160 for 16:9), 60 fps, bitrate Higher, H.264. "
          "Note: from 1080p sources 4K is an upscale; for Reels, 1080p 30 fps uploads look the same and are smaller."]
    open(os.path.join(a.out, "build_capcut.md"), "w").write("\n".join(C) + "\n")

    # Blender scripts for parallax shots
    done = set()
    for s in sh:  # one script per photo, sized for its longest shot
        # same rule as the VFX plan: a people-free photo held >= 0.8 s gets depth (2.5D parallax)
        if (s["image"] and s["kind"] not in ("burst", "whiteflash") and s["dur"] >= 0.8 and s["clips"][0] in by
                and not by[s["clips"][0]].get("faces")):
            f = s["clips"][0]
            longest = max((x for x in sh if x["clips"] == s["clips"]), key=lambda x: x["dur"])
            path = os.path.join(a.out, "blender", f"parallax_{os.path.splitext(f)[0]}.py")
            open(path, "w").write(blender_script(longest, f, platform, fps, "renders"))
            done.add(f)
    nb = len(done)

    # Adobe prep
    A = ["# Adobe prep (connected): photos and videos", "",
         "Non-generative edits are tagged [FREE] (they need your Adobe sign-in; check your plan). Generative AI is [PAID].", "",
         "| Asset | Task | Adobe tool | Cost |", "|---|---|---|---|"]
    used = {c for s in sh for c in s["clips"]}
    for r in inv:
        if r["file"] not in used:
            continue
        if r["type"] == "photo":
            A.append(f"| {r['file']} | auto-tone, then the shared look | image_apply_auto_tone → image_apply_adjustments | FREE |")
            if r["orientation"] != "?" and ((platform == "9:16") != (r["orientation"] == "portrait")):
                A.append(f"| {r['file']} | {r['orientation']} photo in a {platform} film: extend the canvas instead of "
                         f"cropping the subject | image_generative_expand (aspect {platform}) | PAID |")
            if "tilted" in by[r["file"]]["tags"]:
                A.append(f"| {r['file']} | straighten horizon | image_auto_straighten | FREE |")
        else:
            if r["orientation"] != "?" and ((platform == "9:16") != (r["orientation"] == "portrait")):
                A.append(f"| {r['file']} | reframe to {platform} | video_resize | FREE |")
            if "natsound" in by[r["file"]]["tags"]:
                A.append(f"| {r['file']} | clean speech/voices | media_enhance_speech | FREE |")
    A += ["", "Social variations after export: video_resize for 9:16 / 1:1 / 16:9 and video_create_quick_cut for a "
          "6–10 s teaser [FREE]."]
    open(os.path.join(a.out, "adobe_prep.md"), "w").write("\n".join(A) + "\n")

    # licensing
    sys.path.insert(0, HERE)
    import build_edit as B
    lic = licensing(brief, plan, gens, miss, B.font_path())
    Lh = ["# Licensing and credits", "", "| Asset | What | Licence | Attribution | Status |", "|---|---|---|---|---|"]
    Lh += [f"| {a_} | {b_} | {c_} | {d_} | {e_} |" for a_, b_, c_, d_, e_ in lic]
    if anim_log:
        Lh += ["", "## Animated shots log", "", "| # | Photo | Model | Seed | Enhancement | People | Attempts | Last score | Status |",
               "|---|---|---|---|---|---|---|---|---|"]
        for i, e_ in sorted(anim_log.items(), key=lambda kv: int(kv[0])):
            last = e_["attempts"][-1]["score"] if e_["attempts"] else "-"
            Lh.append(f"| {i} | {e_['file']} | {e_['model']} | {e_['seed']} | {e_['level']} | "
                      f"{', '.join(e_['persons']) or '-'} | {len(e_['attempts'])} | {last} | {e_['status']} |")
        Lh += ["", "### Prompts used"]
        for i, e_ in sorted(anim_log.items(), key=lambda kv: int(kv[0])):
            Lh += ["", f"**#{i} {e_['file']}**", "```", e_["prompt"], "```"]
    Lh += ["", "**Credits (for the caption or end card):** " + ", ".join(
        [f"Music: {brief.get('music_credit')}" if brief.get("music_credit") else "Music: (fill in)"] +
        ["Edit, sound design and grade: you"] + (["Some shots AI-animated (Higgsfield)"] if gens or miss else [])),
        "", "Never use recognisable copyrighted characters, logos or branded content. If a licence is unclear, do not "
        "use the asset."]
    open(os.path.join(a.out, "licensing.md"), "w").write("\n".join(Lh) + "\n")

    bible = SD.AG.load_bible(os.path.join(a.story, "character_bible.json")) if a.story else {}
    # Blender motion references: the movement of every generated shot (grey blockout -> Higgsfield)
    apf = os.path.join(a.story, "approvals.json") if a.story else ""
    approvals = json.load(open(apf)) if apf and os.path.exists(apf) else {}
    mdir = os.path.join(a.out, "motion_refs")
    specs = MR.auto_specs(gens, anim_log, notes, cam, miss, platform)
    mrs = [MR.build(s_, mdir, bible, approvals, {n["file"]: n for n in notes}, quiet=True) for s_ in specs]
    if mrs:
        MR.write_cards(mrs, os.path.join(mdir, "motion_refs.md"))
    motion = {}
    for s_, r_ in zip(specs, mrs):
        motion[s_["key"]] = r_
    parts = write_parts(a.out, plan, items, sh, cam, chosen, by, anim_log, notes, gens, miss, platform, fps, bible,
                        motion)
    # QA
    res, weak = qa(plan, items, sh, ups, gens, lic, brief)
    res.append(("Pacing rules (hype 0.3-1.2 s, emotional 2-5 s, no repeated framing/direction/move)",
                "PASS" if not parts["pacing"] else "WARN", f"{len(parts['pacing'])} issue(s): see edit_plan.md"))
    res.append(("VFX rules", "PASS" if not parts["vfx_notes"] else "FAIL", "; ".join(parts["vfx_notes"]) or "met"))
    res.append(("Prompt lint (no vague words)", "PASS" if not parts["lint"] else "FAIL",
                f"{parts['cards']} cards" + (f"; {len(parts['lint'])} problem(s)" if parts["lint"] else "")))
    if mrs:
        bad = [r_["id"] + ": " + r_["problems"][0] for r_ in mrs if r_["problems"]]
        nb_ = sum(1 for r_ in mrs if r_["blocked"])
        res.append(("Motion references (Blender blockout: in frame, planted feet, real speeds, face-safe camera)",
                    "PASS" if not bad else "FAIL",
                    f"{len(mrs)} built" + (f", {nb_} blocked (consent/approval)" if nb_ else "") +
                    (f"; {'; '.join(bad)}" if bad else "") + ": see motion_refs/motion_refs.md"))
    if chosen:
        moves = [c["move"] for c in cam]
        res.append(("Camera variety (≥ 6 moves, no repeats in a row)",
                    "PASS" if len(set(moves)) >= 6 and all(x != y for x, y in zip(moves, moves[1:])) else
                    "WARN" if len(moves) < 6 else "FAIL",
                    f"{len(set(moves))} distinct over {len(moves)} shots"))
        crit = CE.critique(chosen, plan, cam, CE.load_log(a.log or CE.DEFAULT_LOG))
        res.append(("Originality (self-critique)", "PASS" if crit["score"] >= 8 else "FAIL",
                    f"{crit['score']}/10: {crit['verdict']}" + (f" ({'; '.join(crit['notes'])})" if crit["notes"] else "")))
    Q = ["# Final QA checklist", "", "| Check | Result | Detail |", "|---|---|---|"]
    Q += [f"| {a_} | {b_} | {c_} |" for a_, b_, c_ in res]
    Q += ["", "## Weakest shots and proposed fixes", "", "| Shot | File | Why | Fix |", "|---|---|---|---|"]
    Q += [f"| #{n} | {f} | {w_} | {fx} |" for _, n, f, w_, fx in weak]
    open(os.path.join(a.out, "qa.md"), "w").write("\n".join(Q) + "\n")

    print(f"production pack -> {a.out}/: {len(sh)} shots ({len(paid)} need a paid tool), {len(miss)} missing shots, "
          f"{len(gens)} animations, {nb} Blender parallax scripts, {len(missing_q)} open questions")
    for lvl in ("FAIL",):
        for a_, b_, c_ in res:
            if b_ == lvl:
                print(f"  QA {b_}: {a_}: {c_}")


if __name__ == "__main__":
    main()
