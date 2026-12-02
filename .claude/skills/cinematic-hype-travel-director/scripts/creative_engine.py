#!/usr/bin/env python3
"""Creative Direction Engine: 3 distinct directions every project, never the same recipe twice.

  propose  : read the casting, the recipe log and the brief -> directions.md / directions.json with DIRECTION A / B / C
             (title, story, camera style, light & colour, edit rhythm, VFX + sound, why it fits, 5-line summary, mood
             keywords) + "My pick and why". Use --exclude directions.json to get 3 NEW ones.
  pick     : --choice B  or  --blend "story=A,look=B,sound=C,camera=A,rhythm=B,vfx=C" -> chosen.json + recipe log entry +
             the build command.
  critique : --chosen chosen.json --plan film.plan.json [--camera camera_plan.json] -> originality score 1-10, variety
             checks, and the weakest section to redo bolder when < 8.

Menus are data (STORIES, CAMERA, LOOKS from grading.py, CUTS, TRANSITIONS, VFX, SOUND, SURPRISE). Each story maps to
a build engine in build_edit/concepts plus the manual additions it needs (voiceover, interview, title cards...).
"""
import argparse, datetime, json, os, random, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import grading  # noqa: E402

SKILL_DIR = os.path.dirname(HERE)
DEFAULT_LOG = os.path.join(SKILL_DIR, "state", "recipe_log.json")

# ---------------------------------------------------------------- menus
STORIES = {
    "hero_journey": {"name": "Classic hero's journey", "engine": "pulse", "energy": "hype",
                     "structure": "ordinary world (arrival) → the call (first wonder) → trials (bursts of discovery) → reward (the drop) → return (quiet ending)",
                     "curve": "calm → rising → peak → warm release", "hook": "the reward shown for 1 s, then cut to black-ish arrival",
                     "ending": "the traveller looking back at the place", "text": "two-word chapter titles", "manual": [],
                     "needs": lambda s: (s["usable"] >= 5, "needs 5+ assets")},
    "dawn_to_night": {"name": "One day, dawn to night", "engine": "day", "energy": "build",
                      "structure": "first light → morning plunge → midday peak (drop) → golden hour → night",
                      "curve": "soft → bright → peak → warm → hush", "hook": "a face in the first light, laughing",
                      "ending": "the last light on the water", "text": "time stamps (06:12, 13:40, 19:05)", "manual": [],
                      "needs": lambda s: (s["span_hours"] >= 4 or s["golden"] >= 3, "needs a long day or golden-hour shots")},
    "letter": {"name": "A letter to someone", "engine": "day", "energy": "emotional",
               "structure": "'Dear …' opening → what I saw → what I felt (drop) → what I'll keep → signature",
               "curve": "intimate → open → overwhelming → tender", "hook": "handwritten-style line 'Dear …' over the first image",
               "ending": "the sign-off line over the final still", "text": "letter lines, lowercase, one per scene",
               "manual": ["the user writes 4-6 letter lines (or records them as voiceover)"],
               "needs": lambda s: (s["usable"] >= 4, "needs 4+ assets")},
    "countdown": {"name": "Countdown: places and emotions", "engine": "countdown", "energy": "hype",
                  "structure": "heartbeat → 5 … 2 accelerating moments → #1 is the drop → afterglow",
                  "curve": "tension → acceleration → explosion → glow", "hook": "a heartbeat and a giant '5'",
                  "ending": "the #1 moment frozen", "text": "giant numerals + one emotion word each",
                  "manual": [], "needs": lambda s: (s["themes"] >= 3 or s["usable"] >= 5, "needs 5 moments (assets) or 3+ kinds")},
    "mystery": {"name": "Mystery / treasure hunt", "engine": "pulse", "energy": "build",
                "structure": "a riddle → clues (details, close-ups) → wrong turns → the reveal (wide, on the drop) → the treasure",
                "curve": "curious → teasing → suspense → reveal → delight", "hook": "an extreme close-up nobody can identify",
                "ending": "the wide reveal of where we were", "text": "clue numbers ('clue 1/4')",
                "manual": ["confirm which detail shots are 'clues' in the review"],
                "needs": lambda s: (s["details"] >= 3, "needs 3+ detail / close-up shots")},
    "before_after": {"name": "Before and after", "engine": "rewind", "energy": "contrast",
                     "structure": "'after' (the changed us) → rewind → 'before' (arrival) → the change happening → back to 'after'",
                     "curve": "glow → rewind tension → ordinary → transformation → glow", "hook": "the 'after' face, frozen, 'before this trip…'",
                     "ending": "the same frame as the hook, now earned", "text": "BEFORE / AFTER cards",
                     "manual": [], "needs": lambda s: (s["videos"] >= 6, "needs 6+ video clips for the rewind")},
    "thread": {"name": "One object or colour as the thread", "engine": "colour", "energy": "flow",
               "structure": "the thread appears → it leads us through places → it peaks on the drop → it comes home",
               "curve": "playful → flowing → peak → settled", "hook": "a rainbow sweep of the thread colour",
               "ending": "the thread in the final frame", "text": "colour names as chapters",
               "manual": [], "needs": lambda s: (s["hue_bands"] >= 3, "needs 3+ colour families")},
    "day_vs_night": {"name": "Day versus night split", "engine": "day", "energy": "contrast",
                     "structure": "day world (bright, fast) ↔ night world (moody, slow), alternating, merging at the drop",
                     "curve": "zig-zag energy → merge → resolve", "hook": "the same place, day then night, in 2 cuts",
                     "ending": "the last light switching off", "text": "DAY / NIGHT tags",
                     "manual": [], "needs": lambda s: (s["night"] >= 3, "needs 3+ night or dusk shots")},
    "vo_diary": {"name": "Voiceover diary", "engine": "day", "energy": "emotional",
                 "structure": "Day 1 → small discoveries → the moment it changed (drop) → last day → what I'm taking home",
                 "curve": "intimate → curious → euphoric → reflective", "hook": "the first spoken line over a face",
                 "ending": "a quiet last line over the final image", "text": "subtitles of the voiceover (Whisper)",
                 "manual": ["record a 30-45 s voiceover (phone is fine)", "Whisper subtitles"],
                 "needs": lambda s: (s["usable"] >= 4, "needs 4+ assets + a recorded voiceover")},
    "silent_titles": {"name": "Silent film with title cards", "engine": "filmroll", "energy": "playful",
                      "structure": "title card → act I → card → act II → card → finale card 'FIN'",
                      "curve": "charming → comic → warm", "hook": "an intertitle in the first frame",
                      "ending": "a 'FIN' card", "text": "serif intertitles", "manual": ["write 4 intertitles"],
                      "needs": lambda s: (s["photos"] >= 4, "needs 4+ photos")},
    "interview": {"name": "Documentary interview style", "engine": "characters", "energy": "emotional",
                  "structure": "lower-third introductions → their words over B-roll → the shared moment (drop) → last words",
                  "curve": "human → curious → shared joy → tender", "hook": "a real line of dialogue in the first 2 s",
                  "ending": "a laugh, cut to black", "text": "lower thirds + subtitles",
                  "manual": ["record 2-3 short interviews (who/why/best moment)", "cast people as char:NAME"],
                  "needs": lambda s: (s["natsound"] >= 2 or s["chars"] >= 2, "needs recorded speech or cast people")},
    "loop": {"name": "Loop: the end becomes the start", "engine": "rewind", "energy": "build",
             "structure": "the ending → how we got there → the ending again, seamlessly cut into the opening",
             "curve": "intrigue → journey → peak → seamless restart", "hook": "the final moment, which is also the first",
             "ending": "a match cut back into the first frame", "text": "none, or one line at the loop point",
             "manual": [], "needs": lambda s: (s["videos"] >= 6, "needs 6+ video clips")},
    "unexpected": {"name": "'What I did not expect' reveal", "engine": "pulse", "energy": "hype",
                   "structure": "expectation (calm, ordinary) → small surprises → the big reveal on the drop → new normal",
                   "curve": "flat → raised eyebrow → wow → grin", "hook": "on-screen line 'I didn't expect this…'",
                   "ending": "the reveal shot, held", "text": "one line per surprise", "manual": [],
                   "needs": lambda s: (s["action"] >= 1 or s["usable"] >= 4, "needs one strong reveal shot")},
}

CAMERA = {  # move: tool that can render it here, people_safe, pace, framing
    "push-in": {"tool": "FFmpeg (built in)", "people": True, "pace": "slow", "frame": "wide → medium"},
    "pull-out": {"tool": "FFmpeg zoom / Resolve", "people": True, "pace": "slow", "frame": "detail → context"},
    "dolly zoom": {"tool": "Resolve (Transform + crop) / AI generation", "people": False, "pace": "medium", "frame": "subject locked, background stretches"},
    "orbit": {"tool": "AI generation / Blender", "people": True, "pace": "slow", "frame": "3/4 → profile"},
    "crane up": {"tool": "AI generation / Blender", "people": True, "pace": "slow", "frame": "eye level → high wide"},
    "crane down": {"tool": "AI generation / Blender", "people": True, "pace": "slow", "frame": "high wide → eye level"},
    "whip pan": {"tool": "FFmpeg (built in spin) / Resolve", "people": False, "pace": "fast", "frame": "subject A → blur → subject B"},
    "tilt reveal": {"tool": "Resolve (crop keyframes) / AI generation", "people": True, "pace": "medium", "frame": "ground → horizon"},
    "2.5D parallax": {"tool": "Blender (scripts) / FFmpeg push-in fallback", "people": False, "pace": "slow", "frame": "layered depth"},
    "drone-style rise": {"tool": "AI generation / real drone footage", "people": False, "pace": "slow", "frame": "low → aerial"},
    "low-angle tracking": {"tool": "AI generation", "people": True, "pace": "medium", "frame": "low, subject against sky"},
    "gimbal glide": {"tool": "AI generation / real clip", "people": True, "pace": "slow", "frame": "steady lateral"},
    "handheld shake": {"tool": "FFmpeg (built in shake)", "people": True, "pace": "fast", "frame": "close, reactive"},
    "FPV dive": {"tool": "AI generation", "people": False, "pace": "fast", "frame": "high → plunge into the scene"},
    "slider move": {"tool": "FFmpeg (crop pan) / Resolve", "people": True, "pace": "slow", "frame": "lateral, foreground parallax"},
    "rack focus": {"tool": "Resolve (blur keyframes) / AI generation", "people": True, "pace": "slow", "frame": "foreground → background"},
    "reveal from behind an object": {"tool": "AI generation / Resolve mask", "people": True, "pace": "medium", "frame": "occluded → open"},
    "top-down": {"tool": "real overhead/drone shot / AI generation", "people": False, "pace": "slow", "frame": "overhead geometry"},
    "Dutch tilt": {"tool": "Resolve (rotation 8-12°)", "people": False, "pace": "medium", "frame": "tilted horizon"},
    "slow-motion float": {"tool": "FFmpeg speed ramp / RIFE interpolation", "people": True, "pace": "slow", "frame": "suspended moment"},
}
CUTS = ["beat-synced hard cut", "jump cut", "match cut (shape)", "match cut (motion)", "match cut (colour)", "J cut", "L cut",
        "smash cut", "cut on action", "montage burst", "invisible cut with a wipe", "contrast cut", "speed-ramp cut"]
TRANSITIONS = {  # name -> engine fx that renders it here (None = editor instruction)
    "whip pan": "spin", "zoom through": "zoomthru", "light leak flash": "leak", "glitch": "glitch",
    "shutter flash": "shutter", "crossfade through a colour": "colorfade", "white flash": "whiteflash",
    "object wipe": None, "mask reveal": None, "split screen": None, "time warp": None, "paint/ink wipe": None,
}
VFX = ["2.5D photo depth", "floating text in 3D space", "sky replacement (only on request, sun direction matched)",
       "time-lapse blend", "double exposure", "light streaks", "particles (dust, sand, petals)", "screen replacement",
       "ghost trail", "freeze-frame with sound drop", "map animation between places", "colour pop on a single object",
       "film burn", "lens flare sweep", "speed lines on action"]
SOUND = {
    "cinematic trailer": {"bpm": "90-110", "keys": ["epic", "braams", "taiko"], "music": "Pixabay Music / YouTube Audio Library (trailer)"},
    "lo-fi chill": {"bpm": "70-90", "keys": ["warm", "vinyl", "dusty"], "music": "Pixabay Music / Uppbeat (lo-fi)"},
    "tropical house": {"bpm": "100-115", "keys": ["sunny", "marimba", "bounce"], "music": "Uppbeat / Pixabay Music (tropical house)"},
    "orchestral": {"bpm": "60-100", "keys": ["strings", "swell", "noble"], "music": "YouTube Audio Library (orchestral)"},
    "ambient field recording": {"bpm": "free", "keys": ["raw", "waves", "birds"], "music": "your own clips + Freesound beds"},
    "retro synthwave": {"bpm": "100-118", "keys": ["neon", "analog", "drive"], "music": "Pixabay Music (synthwave)"},
    "percussion-driven": {"bpm": "110-130", "keys": ["drums", "stomp", "tribal"], "music": "Pixabay Music / Uppbeat (percussion)"},
}
SURPRISE = ["a freeze-frame where the music drops to silence for one beat",
            "a single object stays in colour while the frame goes black and white",
            "the last frame is a perfect match cut into the first (seamless loop)",
            "a rack-focus reveal from a foreground detail to the whole place",
            "time-warp: the world speeds up while one person stays real-time",
            "a map line draws the route between the places on the drop",
            "one shot plays backwards exactly on the chorus",
            "a whisper of natural sound in total silence before the drop"]
LOOK_FIT = {  # which footage favours which look (scored, never forced)
    "golden": ["golden-film", "kodak-warm", "warm-earth", "warm-to-cool"],
    "underwater": ["fuji-cool", "scandi-cool", "blue-hour"],
    "ocean": ["fuji-cool", "sun-bleached", "pastel-dream", "kodak-warm"],
    "night": ["neon-night", "blue-hour", "noir"],
    "people": ["kodak-warm", "golden-film", "vintage-16mm"],
    "place": ["warm-earth", "sun-bleached", "pastel-dream", "vintage-16mm"],
}
LOOK_FAMILY = {"golden-film": "warm", "kodak-warm": "warm", "warm-to-cool": "warm", "warm-earth": "earth",
               "vintage-16mm": "earth", "blue-hour": "cool", "fuji-cool": "cool", "scandi-cool": "cool",
               "noir": "mono", "pastel-dream": "pastel", "sun-bleached": "pastel", "neon-night": "night"}
CUTS_BY_ENERGY = {  # cuts that serve the feeling (the first is always the beat-synced hard cut)
    "hype": ["smash cut", "montage burst", "speed-ramp cut", "cut on action", "jump cut"],
    "build": ["cut on action", "speed-ramp cut", "match cut (motion)", "J cut", "montage burst"],
    "emotional": ["J cut", "L cut", "match cut (shape)", "contrast cut", "invisible cut with a wipe"],
    "flow": ["match cut (colour)", "match cut (motion)", "invisible cut with a wipe", "L cut", "cut on action"],
    "contrast": ["contrast cut", "smash cut", "match cut (shape)", "jump cut", "J cut"],
    "playful": ["jump cut", "match cut (shape)", "contrast cut", "cut on action", "L cut"],
}
SURPRISE_CONFLICT = {"the last frame is a perfect match cut into the first (seamless loop)": {"loop", "before_after"},
                     "one shot plays backwards exactly on the chorus": {"before_after", "loop"}}


# ---------------------------------------------------------------- stats + history
def footage_stats(items):
    use = [r for r in items if r["role"] != "reject"]
    tags = {}
    for r in use:
        for t in r["tags"]:
            tags[t] = tags.get(t, 0) + 1
    bands = 0
    for h in (112, 90, 55, 22, 165):
        if sum(1 for r in use if r.get("hue", -1) >= 0 and min(abs(r["hue"] - h) % 180, 180 - abs(r["hue"] - h) % 180) <= 14) >= 3:
            bands += 1
    known = [r for r in use if r.get("taken_src") in ("exif", "metadata")]
    span = (max(r["taken"] for r in known) - min(r["taken"] for r in known)) / 3600 if len(known) >= 2 else 0.0
    night = 0
    for r in known:
        h = datetime.datetime.fromtimestamp(r["taken"]).hour
        night += h >= 19 or h < 5
    return {"usable": len(use), "photos": sum(r["type"] == "photo" for r in use),
            "videos": sum(r["type"] == "video" for r in use), "span_hours": span, "night": night, "hue_bands": bands,
            "golden": tags.get("golden", 0), "underwater": tags.get("underwater", 0), "ocean": tags.get("ocean", 0),
            "people": tags.get("people", 0), "place": tags.get("place", 0), "action": tags.get("action", 0),
            "natsound": tags.get("natsound", 0), "chars": sum(1 for r in use if r["role"] == "char"),
            "details": sum(1 for r in use if r.get("faces", 0) == 0 and r.get("quality", 0) >= 0.7 and "place" in r["tags"]),
            "themes": sum(1 for t in ("place", "ocean", "people", "underwater", "action", "golden") if tags.get(t, 0) >= 2)}


def load_log(path):
    return json.load(open(path)) if path and os.path.exists(path) else []


def used_counts(log, key, last=5):
    c = {}
    for i, r in enumerate(reversed(log[-last:])):  # recent projects weigh more
        for v in (r.get(key) if isinstance(r.get(key), list) else [r.get(key)]):
            if v:
                c[v] = c.get(v, 0) + (1.0 - 0.15 * i)
    return c


# ---------------------------------------------------------------- building directions
STRETCH = {}  # story -> why it only partly fits this footage (filled by pick_story)


def pick_story(st, rng, log, exclude, taken):
    used = used_counts(log, "story")
    cands, stretch = [], []
    for k, s in STORIES.items():
        if k in exclude or k in taken:
            continue
        ok, why = s["needs"](st)
        score = -(used.get(k, 0) * 1.5) + rng.random() * 0.8
        (cands if ok else stretch).append((score, k, why))
    cands.sort(reverse=True)
    if cands:
        return cands[0][1]
    stretch.sort(reverse=True)  # never fail silently: offer the closest story and say what it lacks
    if stretch:
        STRETCH[stretch[0][1]] = stretch[0][2]
        return stretch[0][1]
    return None


def pick_look(st, rng, log, exclude, taken):
    used = used_counts(log, "look")
    fams = {LOOK_FAMILY.get(t) for t in taken}  # each direction gets a different look family
    score = {k: rng.random() * 0.6 - used.get(k, 0) * 1.5 for k in grading.LOOKS
             if k not in exclude and k not in taken and LOOK_FAMILY.get(k) not in fams}
    for trait, looks in LOOK_FIT.items():
        if st.get(trait, 0) >= 3:
            for lk in looks:
                if lk in score:
                    score[lk] += 0.5
    return max(score, key=score.get) if score else None


def pick_sound(story, rng, log, exclude, taken):
    used = used_counts(log, "sound")
    prefer = {"hype": ["percussion-driven", "tropical house", "cinematic trailer", "retro synthwave"],
              "emotional": ["orchestral", "lo-fi chill", "ambient field recording"],
              "build": ["cinematic trailer", "orchestral", "tropical house"], "flow": ["lo-fi chill", "tropical house"],
              "contrast": ["retro synthwave", "cinematic trailer", "ambient field recording"],
              "playful": ["lo-fi chill", "orchestral"]}[STORIES[story]["energy"]]
    score = {k: rng.random() * 0.6 - used.get(k, 0) * 1.5 + (0.7 if k in prefer else 0)
             for k in SOUND if k not in exclude and k not in taken}
    return max(score, key=score.get) if score else None


def pick_camera(story, st, rng, log):
    used = used_counts(log, "camera", last=2)
    energy = STORIES[story]["energy"]
    moves = list(CAMERA)
    rng.shuffle(moves)
    fast = [m for m in moves if CAMERA[m]["pace"] == "fast"]
    slow = [m for m in moves if CAMERA[m]["pace"] != "fast"]
    n_fast = {"hype": 3, "build": 2, "contrast": 2, "flow": 1, "emotional": 1, "playful": 2}[energy]
    pick = sorted(fast, key=lambda m: used.get(m, 0))[:n_fast] + sorted(slow, key=lambda m: used.get(m, 0))[:7 - n_fast]
    if st["people"] >= 2 and not any(CAMERA[m]["people"] for m in pick):
        pick[-1] = "push-in"
    return pick  # 7 distinct moves (rule: at least 6)


LIGHT_ARCS = ["warm start cooling toward blue at the end", "bright journey, deepest contrast on the drop, soft payoff",
              "desaturated journey that blooms into full colour on the drop", "moody opening that opens into sunlight",
              "steady look, only the contrast breathes with the beat", "cool daylight warming into golden payoff"]


def pick_rhythm(story, rng, log, exclude_tr, taken_tr=()):
    used = used_counts(log, "transitions", last=2)
    energy = STORIES[story]["energy"]
    cuts = ["beat-synced hard cut"] + rng.sample(CUTS_BY_ENERGY[energy], 3)
    rendered = [t for t, fx in TRANSITIONS.items() if fx and t not in exclude_tr]
    manual = [t for t, fx in TRANSITIONS.items() if not fx and t not in exclude_tr]
    rendered.sort(key=lambda t: used.get(t, 0) + (1.2 if t in taken_tr else 0) + rng.random())
    manual.sort(key=lambda t: used.get(t, 0) + (1.2 if t in taken_tr else 0) + rng.random())
    trans = rendered[:3] + manual[:1]
    dur = {"hype": "hype 0.25-0.5 s / emotional 1.5-2.5 s", "build": "build 0.5-1 s → peak 0.3 s / holds 2 s",
           "emotional": "mostly 1.5-3 s, one 0.3 s burst at the peak", "flow": "even 0.8-1.2 s glides, never under 0.5 s",
           "contrast": "fast day 0.3-0.6 s vs slow night 1.5-3 s", "playful": "card 1.5 s / shots 0.6-1 s"}[energy]
    return {"cuts": cuts, "transitions": trans, "durations": dur}


def pick_vfx(rng, log, n=5, taken=()):
    used = used_counts(log, "vfx", last=2)
    pool = sorted(VFX, key=lambda v: used.get(v, 0) + (2 if v in taken else 0) + rng.random())
    return pool[:n]


def why_line(story, look, sound, st, place):
    bits = []
    if story in ("thread",):
        bits.append(f"{st['hue_bands']} colour families in your footage make the thread real")
    if story in ("dawn_to_night", "day_vs_night"):
        bits.append(f"your footage spans {st['span_hours']:.0f} h")
    if story in ("countdown",):
        bits.append(f"{st['themes']} kinds of moment give the countdown its variety")
    if story in ("interview", "vo_diary", "letter"):
        bits.append("faces and voices carry the emotion")
    if st["underwater"] >= 3 and look in LOOK_FIT["underwater"]:
        bits.append(f"{st['underwater']} underwater shots suit a cool look")
    if st["golden"] >= 3 and look in LOOK_FIT["golden"]:
        bits.append(f"{st['golden']} golden-hour shots glow in this look")
    if not bits:
        bits.append(f"{st['usable']} assets with {st['people']} people shots and {st['place']} place shots")
    return f"For {place or 'this trip'}: " + "; ".join(bits) + f"; {sound} gives it a different heartbeat."


def build_direction(letter, story, look, sound, camera, rhythm, vfx, surprise, st, place):
    S, L, Snd = STORIES[story], grading.LOOKS[look], SOUND[sound]
    title = {"hero_journey": "The Call of {p}", "dawn_to_night": "{p}, First Light to Last", "letter": "Dear {p}",
             "countdown": "5 Moments in {p}", "mystery": "The {p} Riddle", "before_after": "Before {p}, After {p}",
             "thread": "The Colour of {p}", "day_vs_night": "{p} by Day, {p} by Night", "vo_diary": "{p} Diary",
             "silent_titles": "A Silent Afternoon in {p}", "interview": "The People of {p}", "loop": "{p} on Repeat",
             "unexpected": "I Didn't Expect {p}"}[story].format(p=place or "the Island")
    keywords = list(dict.fromkeys(S["curve"].replace("→", ",").replace(" ", "").split(",")[:2] +
                                  Snd["keys"][:2] + L["desc"].split(":")[0].split()[:2]))[:7]
    d = {"letter": letter, "title": title, "story": story, "story_name": S["name"], "engine": S["engine"],
         "structure": S["structure"], "emotional_curve": S["curve"], "hook": S["hook"] + " (lands within 2 s)",
         "ending": S["ending"], "text_style": S["text"], "manual": S["manual"],
         "camera": camera, "look": look, "look_desc": L["desc"], "light": L.get("light"), "kelvin": L.get("kelvin"),
         "grain": L.get("grain"), "light_arc": "warm → cool by the end" if look == "warm-to-cool" else
         "brighter in the journey, deepest contrast on the drop, softer in the payoff",
         "skin": "skin protected: hue qualifier on skin, highlights warm ≤ +7, no orange push",
         "rhythm": rhythm, "vfx": vfx, "surprise": surprise, "sound": sound, "bpm": Snd["bpm"], "music_source": Snd["music"],
         "sound_layers": "ambience bed (place) · foley (actions) · whooshes on transitions · riser → impact on the drop · "
                         "music ducked −6 dB under natural sound / voice",
         "keywords": keywords, "why": why_line(story, look, sound, st, place),
         "build": {"concept": S["engine"], "grade": look, "film": bool(L.get("film")),
                   "transitions": [TRANSITIONS[t] for t in rhythm["transitions"] if TRANSITIONS[t]]}}
    d["summary"] = [f"Story: {S['name']}: {S['structure'].split(' → ')[0]} … {S['ending']}",
                    f"Camera: {', '.join(camera[:4])} (+{len(camera) - 4} more)",
                    f"Light & colour: {L['desc'].split(':')[0]}; {d['light_arc']}",
                    f"Rhythm: {rhythm['cuts'][1]}, {rhythm['transitions'][0]}; {rhythm['durations']}",
                    f"VFX & sound: {vfx[0]}, {surprise[:40]}…; {sound} ({Snd['bpm']} BPM)"]
    return d


def propose(items, log, place, seed_key, exclude=None):
    st = footage_stats(items)
    STRETCH.clear()
    exclude = exclude or {}
    rng = random.Random(zlib.crc32(f"{seed_key}|{len(log)}".encode()))
    last = log[-1] if log else {}
    dirs, taken = [], {"story": set(), "look": set(), "sound": set(), "tr": set()}
    for letter in "ABC":
        for _ in range(12):  # retry until the combination differs from the last project
            story = pick_story(st, rng, log, exclude.get("story", set()), taken["story"])
            if not story:
                break
            look = pick_look(st, rng, log, exclude.get("look", set()), taken["look"])
            sound = pick_sound(story, rng, log, exclude.get("sound", set()), taken["sound"])
            camera = pick_camera(story, st, rng, log)
            rhythm = pick_rhythm(story, rng, log, exclude.get("tr", set()), taken["tr"])
            same = sum([story == last.get("story"), look == last.get("look"), sound == last.get("sound"),
                        set(camera) == set(last.get("camera", [])), set(rhythm["transitions"]) == set(last.get("transitions", []))])
            if same <= 1:
                break
        if not story:
            break
        vfx = pick_vfx(rng, log, taken=[v for d in dirs for v in d["vfx"]])
        stories_now = {story} | {d["story"] for d in dirs}
        free = [s for s in SURPRISE if s not in [d["surprise"] for d in dirs]
                and not (SURPRISE_CONFLICT.get(s, set()) & stories_now)]
        surprise = rng.choice(free or SURPRISE)
        d = build_direction(letter, story, look, sound, camera, rhythm, vfx, surprise, st, place)
        if story in STRETCH:
            d["stretch"] = (f"STRETCH: this footage {STRETCH[story].replace('needs', 'lacks what it needs:')}. Fix: "
                            "animate photos, generate the missing shots (with approval) or add assets")
        if look != "warm-to-cool":  # every direction gets its own light arc
            arcs = [x for x in LIGHT_ARCS if x not in [dd["light_arc"] for dd in dirs]]
            d["light_arc"] = rng.choice(arcs or LIGHT_ARCS)
            d["summary"][2] = f"Light & colour: {grading.LOOKS[look]['desc'].split(':')[0]}; {d['light_arc']}"
        dirs.append(d)
        taken["tr"] |= set(rhythm["transitions"])
        taken["story"].add(story)
        taken["look"].add(look)
        taken["sound"].add(sound)
    # my pick: best footage fit + most novelty
    def score(d):
        used = used_counts(log, "story").get(d["story"], 0) + used_counts(log, "look").get(d["look"], 0)
        fit = sum(1 for k in ("golden", "underwater", "ocean", "people", "place") if st.get(k, 0) >= 3 and d["look"] in LOOK_FIT.get(k, []))
        return fit - used + (0.5 if not d["manual"] else 0) - (2 if d.get("stretch") else 0)
    pick = max(dirs, key=score) if dirs else None
    return st, dirs, pick


def render_md(st, dirs, pick, place):
    L = [f"# Creative directions: {place or 'this trip'}", "",
         f"Footage: {st['usable']} assets ({st['photos']} photos, {st['videos']} videos), {st['people']} people shots, "
         f"{st['underwater']} underwater, {st['golden']} golden hour, span {st['span_hours']:.1f} h.", ""]
    for d in dirs:
        L += [f"## DIRECTION {d['letter']}: {d['title']}", ""] + ([f"> {d['stretch']}", ""] if d.get("stretch") else []) + \
             ["**In 5 lines**"] + [f"{i + 1}. {x}" for i, x in enumerate(d["summary"])]
        L += ["", f"**Mood keywords:** {', '.join(d['keywords'])}", "",
              f"- **Story:** {d['story_name']}. Structure: {d['structure']}. Emotional curve: {d['emotional_curve']}. "
              f"Hook: {d['hook']}. Ending image: {d['ending']}. Text style: {d['text_style']}." +
              (f" Needs from you: {'; '.join(d['manual'])}." if d["manual"] else ""),
              f"- **Camera style ({len(d['camera'])} moves, never twice in a row):** " +
              "; ".join(f"{m} ({CAMERA[m]['pace']}, {CAMERA[m]['tool']})" for m in d["camera"]),
              f"- **Light & colour:** {d['look_desc']}. Light: {d['light']}, {d['kelvin']}, grain {d['grain']}. Arc: "
              f"{d['light_arc']}. {d['skin']}. Recipe: `--grade {d['look']}`" + (" + `--film`" if d["build"]["film"] else ""),
              f"- **Edit rhythm:** cuts {', '.join(d['rhythm']['cuts'])}; transitions {', '.join(d['rhythm']['transitions'])} "
              f"(each ≤ 3 times, never 3 in a row); durations {d['rhythm']['durations']}",
              f"- **VFX ideas:** {'; '.join(d['vfx'])}. **Surprise:** {d['surprise']}",
              f"- **Sound:** {d['sound']} ({d['bpm']} BPM; music from {d['music_source']}, licence logged). Layers: {d['sound_layers']}",
              f"- **Why this works for your trip:** {d['why']}", ""]
    if pick:
        L += ["## My pick and why", "",
              f"**Direction {pick['letter']}: {pick['title']}**: {pick['why']} It needs "
              f"{'nothing extra from you' if not pick['manual'] else '; '.join(pick['manual'])}.", "",
              "**Which one should I build: A, B or C? Or should I blend them (e.g. story from A, look from B, sound "
              "from C), or propose 3 new ones?**"]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------- critique
def critique(chosen, plan, camera_plan, log):
    notes, pts = [], {}
    prev = [r for r in log if r.get("id") != chosen.get("id")]
    last = prev[-1] if prev else {}
    shared = [k for k in ("story", "look", "sound") if chosen.get(k) == last.get(k)]
    pts["novelty"] = 3 - len(shared)
    if shared:
        notes.append(f"same {', '.join(shared)} as the previous project")
    moves = [c["move"] for c in camera_plan] if camera_plan else []
    distinct = len(set(moves))
    repeats = sum(1 for a, b in zip(moves, moves[1:]) if a == b)
    pts["camera"] = (1 if distinct >= 6 else 0) + (1 if repeats == 0 and moves else 0)
    if distinct < 6:
        notes.append(f"only {distinct} distinct camera moves (need 6+)")
    if repeats:
        notes.append(f"{repeats} back-to-back repeated camera moves")
    tr = []
    for s in plan["segments"]:
        if s["clip"] == "WHITE":
            tr.append("whiteflash")
        for f in s["fx"]:
            if f in ("spin", "zoomthru", "leak", "glitch", "shutter", "colorfade"):
                tr.append(f)
    over = {t: tr.count(t) for t in set(tr) if tr.count(t) > 3}
    three = any(a == b == c for a, b, c in zip(tr, tr[1:], tr[2:]))
    pts["transitions"] = 2 - (1 if over else 0) - (1 if three else 0)
    if over:
        notes.append(f"transitions used more than 3 times: {over}")
    if three:
        notes.append("the same transition 3 times in a row")
    durs = [s["frames"] for s in plan["segments"] if s["kind"] not in ("flash", "ease", "whiteflash")]
    if len(durs) > 2:
        m = sum(durs) / len(durs)
        cv = (sum((d - m) ** 2 for d in durs) / len(durs)) ** 0.5 / max(m, 1)
    else:
        cv = 0
    pts["durations"] = 1 if cv >= 0.35 else 0
    if cv < 0.35:
        notes.append(f"shot durations too uniform (variation {cv:.2f}, aim ≥ 0.35)")
    pts["surprise"] = 1 if chosen.get("surprise") else 0
    pts["vfx"] = 1 if len(set(chosen.get("vfx", [])) - set(last.get("vfx", []))) >= 3 else 0
    if not pts["vfx"]:
        notes.append("VFX ideas overlap the previous project")
    total = sum(pts.values())
    hard = []  # rule violations are not a matter of taste: they block delivery
    if over or three:
        hard.append("transition rule (≤ 3 uses per type, never 3 in a row)")
    if moves and (distinct < 6 or repeats):
        hard.append("camera rule (≥ 6 distinct moves, never the same twice in a row)")
    if hard:
        total = min(total, 7)
    weakest = min(("novelty", 3), ("camera", 2), ("transitions", 2), ("durations", 1), ("vfx", 1),
                  key=lambda kv: pts[kv[0]] / kv[1])[0]
    bolder = {"novelty": "swap the story or look for one never used (see the recipe log)",
              "camera": "re-plan camera moves: add an FPV dive, a rack focus or a reveal from behind an object",
              "transitions": "replace repeated transitions with an object wipe, a mask reveal or a crossfade through a colour",
              "durations": "make the emotional holds longer (2-3 s) and the hype cuts tighter (0.25 s)",
              "vfx": "pick fresh VFX: double exposure, map animation, colour pop on one object"}[weakest]
    verdict = (f"fix rule violations first: {'; '.join(hard)}" if hard else
               "deliver" if total >= 8 else f"redo the weakest section bolder: {bolder}")
    return {"score": total, "points": pts, "notes": notes, "weakest": weakest, "hard_violations": hard,
            "verdict": verdict}


# ---------------------------------------------------------------- CLI
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("propose")
    p.add_argument("--casting", required=True)
    p.add_argument("--place", default="")
    p.add_argument("--project", default="", help="project id (trip name); varies the proposals")
    p.add_argument("--log", default=DEFAULT_LOG)
    p.add_argument("--exclude", help="a previous directions.json: propose 3 NEW ones")
    p.add_argument("--out", default="directions")
    k = sub.add_parser("pick")
    k.add_argument("--dirs", required=True)
    k.add_argument("--choice", help="A, B or C")
    k.add_argument("--blend", help="e.g. story=A,look=B,sound=C,camera=A,rhythm=B,vfx=C")
    k.add_argument("--log", default=DEFAULT_LOG)
    k.add_argument("--out", default=None)
    c = sub.add_parser("critique")
    c.add_argument("--chosen", required=True)
    c.add_argument("--plan", required=True)
    c.add_argument("--camera")
    c.add_argument("--log", default=DEFAULT_LOG)
    a = ap.parse_args()
    if a.cmd == "propose":
        items = json.load(open(a.casting))["items"]
        log = load_log(a.log)
        ex = {}
        if a.exclude:
            old = json.load(open(a.exclude))["directions"]
            ex = {"story": {d["story"] for d in old}, "look": {d["look"] for d in old}, "sound": {d["sound"] for d in old}}
        st, dirs, pick = propose(items, log, a.place, a.project or a.place, ex)
        os.makedirs(a.out, exist_ok=True)
        json.dump({"place": a.place, "project": a.project or a.place, "stats": st, "directions": dirs,
                   "my_pick": pick["letter"] if pick else None}, open(os.path.join(a.out, "directions.json"), "w"), indent=1)
        md = render_md(st, dirs, pick, a.place)
        open(os.path.join(a.out, "directions.md"), "w").write(md)
        print(md)
    elif a.cmd == "pick":
        data = json.load(open(a.dirs))
        by = {d["letter"]: d for d in data["directions"]}
        if a.choice:
            ch = dict(by[a.choice.upper()])
        elif a.blend:
            parts = dict(x.split("=") for x in a.blend.split(","))
            base = dict(by[parts.get("story", "A").upper()])
            src = lambda key: by[parts.get(key, parts.get("story", "A")).upper()]
            for key, fields in {"look": ("look", "look_desc", "light", "kelvin", "grain", "light_arc"),
                                "sound": ("sound", "bpm", "music_source"), "camera": ("camera",),
                                "rhythm": ("rhythm",), "vfx": ("vfx", "surprise")}.items():
                for f in fields:
                    base[f] = src(key)[f]
            base["build"] = dict(base["build"], grade=base["look"], film=bool(grading.LOOKS[base["look"]].get("film")),
                                 transitions=[TRANSITIONS[t] for t in base["rhythm"]["transitions"] if TRANSITIONS[t]])
            base["title"] += " (blend)"
            ch = base
        else:
            raise SystemExit("give --choice or --blend")
        ch["id"] = f"{data['project']}|{datetime.date.today().isoformat()}|{ch['story']}|{ch['look']}"
        out = a.out or os.path.join(os.path.dirname(os.path.abspath(a.dirs)), "chosen.json")
        json.dump(ch, open(out, "w"), indent=1)
        log = load_log(a.log)
        log = [r for r in log if r.get("id") != ch["id"]]
        log.append({"id": ch["id"], "project": data["project"], "date": datetime.date.today().isoformat(),
                    "story": ch["story"], "look": ch["look"], "sound": ch["sound"], "camera": ch["camera"],
                    "transitions": ch["rhythm"]["transitions"], "cuts": ch["rhythm"]["cuts"], "vfx": ch["vfx"],
                    "surprise": ch["surprise"]})
        os.makedirs(os.path.dirname(os.path.abspath(a.log)), exist_ok=True)
        json.dump(log, open(a.log, "w"), indent=1)
        b = ch["build"]
        print(f"chosen: {ch['title']} -> {out}; recipe logged ({len(log)} projects in {a.log})")
        print(f"build: build_edit.py --casting casting/casting.json --music <song> --direction {out} "
              f"[= --concept {b['concept']} --grade {b['grade']}{' --film' if b['film'] else ''}] --plan-only")
    else:
        r = critique(json.load(open(a.chosen)), json.load(open(a.plan)),
                     json.load(open(a.camera)) if a.camera and os.path.exists(a.camera) else [], load_log(a.log))
        print(f"originality {r['score']}/10 {r['points']}")
        for n in r["notes"]:
            print(f"  - {n}")
        print(f"verdict: {r['verdict']}")
        return 0 if r["score"] >= 8 else 1


if __name__ == "__main__":
    sys.exit(main())
