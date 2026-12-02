"""VFX plan + timecoded SFX cue map for a film plan (universal: any trip, any tool).

VFX: every effect gets where (shot, timecode), tool, layers, parameters, intensity 1-10, duration and a fallback.
Rules enforced: subtle and motivated; at most 2 HEAVY effects in a shot; no effect more than 3 times in a film
(film-wide looks count once); colour-changing effects never on faces (skin stays natural).

SFX: ambience, foley, design, UI/text, music transitions, silence/breath moments, each with timecode, description,
source (generated here, or free-library search keywords), level (dB relative to the music), EQ + reverb notes and the
visual it syncs with. Mix rules: voice first, music ducked 4-8 dB under voice/natural sound, SFX peaks never above music
peaks, -14 LUFS integrated, -1 dBTP.
"""
import sound_design
import editing

# name: family, tool, layers, params, heavy, intensity (1-10), duration, fallback
VFX_CATALOG = {
    # photo animation
    "2.5D parallax": ("photo animation", "Blender script (blender/*.py) + Depth Anything depth map",
                      "photo plane displaced by depth, camera dolly", "displace 0.18, dolly 0.45 units, 35 mm", True, 5,
                      "shot length", "FFmpeg push-in 1.0 → 1.05 (built in)"),
    "camera projection": ("photo animation", "Blender (project photo on proxy geometry) / Resolve Fusion 3D",
                          "photo projected on ground + wall cards", "camera move ≤ 10 % of frame to avoid stretching", True,
                          6, "shot length", "2.5D parallax"),
    "animated sky/water": ("photo animation", "Higgsfield image-to-video (scene, no people) / Resolve Fusion displacement",
                           "masked sky or water region animated", "motion amplitude low, loop 4 s", False, 4, "shot length",
                           "cinemagraph"),
    "cinemagraph": ("photo animation", "Resolve / CapCut mask + freeze frame", "frozen frame + one masked moving region",
                    "mask feather 20 px", False, 4, "3-5 s", "still with push-in"),
    # transitions
    "light leak": ("transition", "built in (leak) / free light-leak overlays", "warm radial gradient, Screen/Add",
                   "peak 100 % → 0 in 0.5 s", False, 5, "0.5 s", "white flash 2 frames"),
    "zoom through": ("transition", "built in (zoomthru)", "scale 1.35 → 1 + gaussian blur", "5 frames, blur σ 10", False, 5,
                     "5 frames", "hard cut on the beat"),
    "whip with motion blur": ("transition", "built in (spin) / Resolve Transform + Motion Blur",
                              "rotation 0.7π → 0 + 3-frame blend", "8 frames", False, 6, "8 frames", "zoom through"),
    "glitch": ("transition", "built in (glitch)", "RGB channel split + noise burst", "18 px, noise 40, 3 frames", False, 5,
               "3 frames", "shutter flash"),
    "ink/smoke wipe": ("transition", "Resolve Fusion / CapCut 'ink' transition + free ink-wipe overlays (licence logged)",
                       "luma-matte overlay", "0.6 s ease in-out", True, 6, "0.6 s", "crossfade through a colour"),
    "object mask reveal": ("transition", "Resolve Magic Mask / CapCut mask keyframes", "foreground object mask wipes to next shot",
                           "feather 12 px, 0.5 s", True, 7, "0.5 s", "whip with motion blur"),
    "shutter flash": ("transition", "built in (shutter)", "brightness +0.5 / -0.35", "2 frames", False, 4, "2 frames",
                      "white flash"),
    # atmosphere
    "dust/particles": ("atmosphere", "Resolve Fusion particles / free dust overlays / Blender particles",
                       "particle layer, Screen, depth-blurred", "density low, drift 2 px/frame", False, 3, "shot length", "none"),
    "sun rays": ("atmosphere", "Resolve 'Light Rays' OFX / Fusion", "rays from the real sun position", "opacity 20-30 %",
                 False, 3, "shot length", "soft warm vignette"),
    "haze": ("atmosphere", "Resolve (lift + glow) / CapCut 'fog' low", "lifted far planes", "contrast −8 % in the distance", False,
             2, "shot length", "none"),
    "rain": ("atmosphere", "only if the place had rain: free rain overlay", "overlay, Screen", "opacity 30 %", False, 3,
             "shot length", "none (never invent weather)"),
    "snow": ("atmosphere", "only if the place had snow: free snow overlay", "overlay, Screen", "opacity 30 %", False, 3,
             "shot length", "none (never invent weather)"),
    "lens flare": ("atmosphere", "Resolve 'Lens Flare' OFX at the real sun position", "flare element, Add", "intensity 25 %",
                   False, 3, "≤ 1.5 s", "sun rays"),
    "film grain": ("stylization", "built in (--film) / Resolve Film Grain", "grain layer", "35 mm fine, opacity 10 %", False, 2,
                   "whole film", "none"),
    "halation": ("stylization", "built in (--film) / Resolve Halation", "red-orange glow around highlights", "15-22 %", False, 3,
                 "whole film", "bloom"),
    "bloom": ("stylization", "Resolve Glow", "highlight glow", "threshold 0.8, gain 0.3", False, 3, "shot length", "none"),
    "vignette": ("stylization", "built in (--film) / Resolve Vignette", "radial darkening", "≈ 15 % corners", False, 2,
                 "whole film", "none"),
    # compositing
    "sky replacement": ("compositing", "Resolve Magic Mask + sky plate (ONLY on request, sun direction matched)",
                        "sky mask + new sky + relight", "edge feather 6 px, light wrap 20 %", True, 7, "shot length",
                        "grade the real sky (gradient filter)"),
    "double exposure": ("compositing", "Resolve / CapCut blend Screen", "portrait + landscape, Screen 60 %",
                        "landscape inside the silhouette", True, 7, "2-3 s", "crossfade through a colour"),
    "ghost trail": ("compositing", "Resolve (Fusion 'Trails') / CapCut 'echo'", "3-6 echo frames, 40 % decay",
                    "only on moving subjects", False, 5, "≤ 1 s", "speed ramp"),
    "screen replacement": ("compositing", "Resolve planar tracker", "tracked corner pin", "track 4 points", True, 6, "shot length",
                           "cut to the phone footage itself"),
    "text behind subject": ("compositing", "Resolve Magic Mask / CapCut cutout", "text layer between bg and subject mask",
                            "mask refine, feather 4 px", True, 6, "2-3 s", "text in the safe zone above the subject"),
    "colour pop": ("compositing", "Resolve qualifier (one hue kept, rest desaturated)", "HSL qualifier + saturation 0 outside",
                   "never on skin tones", False, 6, "1-2 s", "a normal grade"),
    "time blend": ("compositing", "Resolve dissolve of day + night plates (locked-off shots only)", "two aligned plates",
                   "gradient wipe left→right 2 s", True, 7, "2-3 s", "hard cut day → night"),
    # stylization
    "LUT / grade": ("stylization", "built in (--grade) / Resolve node 2", "look recipe", "see production.md §3", False, 4,
                    "whole film", "natural grade"),
    "film emulation": ("stylization", "Resolve Film Look Creator / built in look", "film curve + grain + halation",
                       "subtle", False, 3, "whole film", "LUT / grade"),
    "aspect-ratio change": ("stylization", "built in (bars)", "black bars top/bottom", "12 % each", False, 3, "the pause",
                            "none"),
    "camera shake": ("stylization", "built in (shake)", "decaying offset", "6 % → 0 in 0.2 s", False, 4, "0.2 s", "none"),
    "rolling shutter": ("stylization", "Resolve (Fusion skew) on whips only", "skew 4°", "2-3 frames", False, 3, "3 frames",
                        "none"),
}
ENGINE_FX = {"zoomthru": "zoom through", "spin": "whip with motion blur", "leak": "light leak", "glitch": "glitch",
             "shutter": "shutter flash", "rgbsplit": "glitch", "shake": "camera shake", "bars": "aspect-ratio change"}
COLOUR_CHANGING = {"colour pop", "double exposure", "sky replacement", "time blend"}


def vfx_plan(shots, by, plan, chosen=None, film=False):
    """Every effect actually used (engine fx) + motivated atmosphere/compositing proposals, with the rules applied."""
    rows, per_shot, count, notes = [], {}, {}, []

    def add(shot, name, why, intensity=None, motivated=True):
        fam, tool, layers, params, heavy, inten, dur, fb = VFX_CATALOG[name]
        if count.get(name, 0) >= 3:
            return False
        heavy_here = [r for r in per_shot.get(shot["n"], []) if VFX_CATALOG[r][4]]
        if heavy and len(heavy_here) >= 2:
            return False
        faces = by.get(shot["clips"][0], {}).get("faces", 0) if shot.get("clips") else 0
        if name in COLOUR_CHANGING and faces:
            return False  # skin stays natural: no colour-changing compositing on faces
        rows.append({"shot": shot["n"], "tc": f"{editing.tc(shot['t'])}–{editing.tc(shot['end'])}", "effect": name,
                     "family": fam, "tool": tool, "layers": layers, "params": params, "intensity": intensity or inten,
                     "duration": dur, "fallback": fb, "why": why, "heavy": heavy})
        per_shot.setdefault(shot["n"], []).append(name)
        count[name] = count.get(name, 0) + 1
        return True

    for s in shots:
        for f in s.get("fx", []):
            if f in ENGINE_FX:
                add(s, ENGINE_FX[f], "built into the edit (transition / accent)")
        if s.get("image") and s["kind"] not in ("burst", "whiteflash") and s["dur"] >= 0.8:
            if not by.get(s["clips"][0], {}).get("faces"):
                add(s, "2.5D parallax", "a still photo held on screen needs depth, not a flat zoom")
    # motivated proposals (atmosphere / compositing), never defaults: from what the shot shows
    ideas = set((chosen or {}).get("vfx", []))
    for s in shots:
        if s["kind"] in ("burst", "whiteflash") or not s.get("clips"):
            continue
        r = by.get(s["clips"][0], {})
        tags = set(r.get("tags", []))
        if "golden" in tags and s["dur"] >= 1.0:
            add(s, "sun rays", "the real low sun is in frame: rays make the warmth tangible", 3)
        elif "place" in tags and not r.get("faces") and s["dur"] >= 1.5 and any("particles" in i for i in ideas):
            add(s, "dust/particles", "slow particles add air to a still landscape", 2)
        if s.get("role") == "opener" and any("text" in i for i in ideas):
            add(s, "text behind subject", "the place name sits behind the landscape: a signature opening", 6)
        if s.get("role") in ("hero_place",) and any("colour pop" in i for i in ideas):
            add(s, "colour pop", "one object keeps its colour: the eye goes exactly there", 5)
        if s["kind"] == "breath" and any("double exposure" in i for i in ideas) and not r.get("faces"):
            add(s, "double exposure", "the breath section merges place and memory", 6)
    if film:
        for name in ("film grain", "halation", "vignette"):
            rows.append({"shot": "all", "tc": "whole film", "effect": name, "family": VFX_CATALOG[name][0],
                         "tool": VFX_CATALOG[name][1], "layers": VFX_CATALOG[name][2], "params": VFX_CATALOG[name][3],
                         "intensity": VFX_CATALOG[name][5], "duration": "whole film", "fallback": VFX_CATALOG[name][7],
                         "why": "film texture (--film): one consistent layer", "heavy": False})
    over = [n for n, c in count.items() if c > 3]
    heavy2 = [k for k, v in per_shot.items() if sum(VFX_CATALOG[x][4] for x in v) > 2]
    if over:
        notes.append(f"effects over 3 uses: {over}")
    if heavy2:
        notes.append(f"shots with more than 2 heavy effects: {heavy2}")
    return rows, notes


# ---------------------------------------------------------------- SFX cues
LIB = {  # free-library search keywords (record each file's licence in licensing.md)
    "ocean": "Freesound / Pixabay: 'gentle ocean waves shore close'", "underwater": "Freesound: 'underwater ambience bubbles'",
    "place": "Freesound: 'tropical birds morning ambience', Pixabay: 'island wind palms'",
    "golden": "Freesound: 'evening beach ambience calm'", "people": "Freesound: 'crowd laughter small group outdoor walla'",
}
FOLEY_RULES = [
    ({"underwater"}, "bubbles + muffled movement", "Freesound: 'underwater bubbles diver'", -20),
    ({"action", "ocean"}, "splash / body into water", "Freesound: 'water splash jump'", -12),
    ({"people", "ocean"}, "water movement around the body", "Freesound: 'wading water movement'", -20),
    ({"people", "place"}, "footsteps on sand + cloth rustle", "Freesound: 'footsteps sand barefoot', 'cloth rustle'", -22),
    ({"place"}, "leaves / wind detail", "Freesound: 'palm leaves rustle wind'", -24),
]
DESIGN = {
    "whoosh": ("whoosh peaking on the cut", "generated (sound_design.py)", "HPF 300 Hz, LPF 7 kHz", "short plate, 10 % wet"),
    "riser": ("riser ending exactly on the drop", "generated", "HPF 200 Hz", "none (dry)"),
    "impact": ("impact + sub on the drop", "generated", "boost 50-60 Hz +2 dB, LPF 8 kHz", "short room 15 %"),
    "splash": ("splash into water", "generated", "HPF 250 Hz", "none"),
    "swell": ("reverse swell into the transition", "generated", "LPF 9 kHz", "long hall 20 %"),
    "click": ("camera shutter click", "generated", "HPF 1.5 kHz", "none"),
    "heartbeat": ("heartbeat (lub-dub)", "generated", "LPF 180 Hz", "none"),
    "tapestop": ("tape stop on the freeze", "generated", "none", "none"),
    "rewind": ("tape-rewind chatter", "generated", "band-pass 400 Hz–4 kHz", "none"),
}


def sfx_cues(plan, shots, by, sections):
    cues = []
    tcf = editing.tc
    for sec in sections:  # ambience per section, from the place
        clips = [s["clip"] for s in plan["segments"] if sec["start"] <= s["t"] < sec["end"] and s["clip"] in by]
        tags = {}
        for c in clips:
            for t in by[c]["tags"]:
                tags[t] = tags.get(t, 0) + 1
        dom = next((t for t in ("underwater", "golden", "ocean", "place") if tags.get(t, 0) >= max(1, len(clips) * 0.3)),
                   "place")
        cues.append({"tc": f"{tcf(sec['start'])}–{tcf(sec['end'])}", "t": sec["start"], "layer": "ambience",
                     "sound": f"{dom} ambience bed ({sec['name']})", "source": LIB[dom],
                     "db": -22 if sec["kind"] == "hype" else -18, "eq": "HPF 120 Hz, gentle high shelf −2 dB",
                     "reverb": "none", "sync": f"{sec['name']} section"})
    for s in shots:  # foley per real shot
        if s["kind"] in ("burst", "whiteflash") or not s.get("clips") or s["clips"][0] not in by or s["dur"] < 0.6:
            continue
        tags = set(by[s["clips"][0]]["tags"])
        for need, sound, src, db in FOLEY_RULES:
            if need <= tags:
                cues.append({"tc": tcf(s["t"]), "t": s["t"], "layer": "foley", "sound": sound, "source": src, "db": db,
                             "eq": "HPF 100 Hz", "reverb": "match the space (outdoor: none)", "sync": f"shot {s['n']}"})
                break
    for t, name in plan.get("sfx", []):  # design, generated here
        d = DESIGN.get(name)
        if d:
            cues.append({"tc": tcf(t), "t": t, "layer": "design", "sound": d[0], "source": d[1],
                         "db": sound_design.SFX_GAIN.get(name, -10), "eq": d[2], "reverb": d[3], "sync": f"event at {t:.2f} s"})
    drop = plan["drop"]
    cues.append({"tc": tcf(max(0, drop - 2 * (plan.get("period") or 0.5))), "t": max(0, drop - 1), "layer": "design",
                 "sound": "reverse cymbal into the drop", "source": "Freesound: 'reverse cymbal' (or generated swell)",
                 "db": -12, "eq": "HPF 500 Hz", "reverb": "none", "sync": "1 bar before the drop"})
    for a, b, text, style in plan.get("texts", []):  # UI / text sounds
        if style in ("counter",):
            continue
        cues.append({"tc": tcf(a), "t": a, "layer": "UI/text", "sound": f"soft pop as '{text[:24]}' appears",
                     "source": "Pixabay: 'ui pop soft' / generated click", "db": -22, "eq": "HPF 800 Hz", "reverb": "none",
                     "sync": f"text in ({style})"})
    if plan.get("gap"):
        cues.append({"tc": f"{tcf(plan['gap'][0])}–{tcf(plan['gap'][1])}", "t": plan["gap"][0], "layer": "silence",
                     "sound": "the gap: music muted half a beat", "source": "edit", "db": "−∞", "eq": "-", "reverb": "-",
                     "sync": "right before the drop"})
    for sec in sections:
        if sec["name"] in ("peak", "breath"):
            cues.append({"tc": tcf(sec["start"]), "t": sec["start"], "layer": "music transition",
                         "sound": "DROP: full mix in" if sec["name"] == "peak" else "breath: music −4 dB, room for ambience",
                         "source": "music", "db": 0 if sec["name"] == "peak" else -4, "eq": "-", "reverb": "-",
                         "sync": sec["cue"]})
    for a, b in plan.get("muffled", []):
        cues.append({"tc": f"{tcf(a)}–{tcf(b)}", "t": a, "layer": "music transition", "sound": "underwater low-pass 450 Hz",
                     "source": "edit", "db": 0, "eq": "LPF 450 Hz", "reverb": "-", "sync": "underwater shots"})
    return sorted(cues, key=lambda c: c["t"])


def mix_check():
    """SFX peaks never above music peaks: every design gain is below the music (0 dB reference)."""
    over = {k: v for k, v in sound_design.SFX_GAIN.items() if v > -3}
    return ["SFX louder than −3 dB vs music: " + str(over)] if over else []
