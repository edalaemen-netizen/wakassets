#!/usr/bin/env python3
"""Self-test for the Pulse edit studio: validates the pipeline WITHOUT rendering any edit.

It checks, with synthetic inputs and ffmpeg's null output (no video files are written):
  1. every colour grade preset parses and runs;
  2. every VFX (each fx alone and stacked, both speeds, with watermark) parses and runs;
  3. the finishing pass (film texture + hook text + title) parses and runs;
  4. the sound-design mix graph (all SFX, gap, muffle, filter opening, J-cut natural sound, loudness) runs;
  5. both story planners (pulse, day) on a synthetic casting: gap-free timeline, exact length, key roles
     placed, no negative source times, ramps/flashes sane, SFX inside the timeline.

Run it after any change:   python3 scripts/selftest.py        (exit code 0 = all good)
"""
import itertools, json, os, random, shutil, subprocess, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_edit as B  # noqa: E402
import grading, sound_design  # noqa: E402

FAIL = []


def ok(name, cond, detail=""):
    print(("  PASS " if cond else "  FAIL ") + name + ("" if cond else f"  -> {detail}"))
    if not cond:
        FAIL.append(name)


def ff_null(args, name, timeout=90):
    """Run a filter test to a null sink. A hang (e.g. a filter that never ends) counts as a FAILURE."""
    try:
        r = subprocess.run(["ffmpeg", "-v", "error", "-y"] + args + ["-f", "null", "-"], capture_output=True, text=True,
                           timeout=timeout)
        ok(name, r.returncode == 0, r.stderr.strip()[-400:])
    except subprocess.TimeoutExpired:
        ok(name, False, f"HUNG for {timeout}s: this filter chain would never finish a render")


SRC = ["-f", "lavfi", "-i", "testsrc2=s=640x360:r=30:d=2"]


def test_grades():
    print("1. colour grades")
    for preset, arc in [("pulse", 0), ("day", 0), ("day", 0.5), ("day", 1), ("teal-orange", 0), ("natural", 0)]:
        ff_null(SRC + ["-vf", grading.grade_filter(preset, arc), "-frames:v", "5"], f"grade {preset} arc={arc}")
    ok("grade none is None", grading.grade_filter("none") is None)


def test_vfx():
    print("2. VFX")
    W, H, fps = 540, 960, 30
    fxs = ["pushin", "punch", "spin", "bars", "popflash", "fadein_white", "fadeout_white", "fadeout_black",
           "shake", "rgbsplit", "leak", "zoomthru", "rampblur", "reverse", "stutter", "freeze", "mono", "dim",
           "postcard", "filmroll"]
    gf = grading.grade_filter("pulse")
    for fx in fxs:
        seg = {"frames": 12, "fx": [fx], "speed": 1.0}
        ff_null(SRC + ["-vf", B.vf_for(seg, W, H, fps, gf, None), "-frames:v", "12"], f"fx {fx}")
    for sp in (2.5, 0.5):
        seg = {"frames": 12, "fx": ["rampblur"] if sp > 1 else [], "speed": sp}
        ff_null(SRC + ["-vf", B.vf_for(seg, W, H, fps, gf, None), "-frames:v", "12"], f"speed {sp}x")
    for combo in [("reverse", "stutter", "rgbsplit"), ("filmroll", "freeze", "fadeout_white"), ("filmroll", "leak"),
                  ("freeze", "mono"), ("postcard", "pushin"), ("dim", "pushin"), ("punch", "popflash", "shake"), ("pushin", "bars"), ("leak", "pushin"), ("zoomthru", "rgbsplit"),
                  ("spin", "fadeout_white"), ("pushin", "fadein_white")]:
        seg = {"frames": 12, "fx": list(combo), "speed": 1.0}
        ff_null(SRC + ["-vf", B.vf_for(seg, W, H, fps, gf, "@my:handle's"), "-frames:v", "12"],
                f"stack {'+'.join(combo)} + watermark")
    seg = {"frames": 40, "fx": [], "speed": 1.0}  # source shorter than the slot: tpad must hold frames
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=30:d=0.5", "-vf",
                        B.vf_for(seg, W, H, fps, None, None), "-frames:v", "40", "-f", "framecrc", "-"],
                       capture_output=True, text=True)
    n = sum(1 for l in r.stdout.splitlines() if l and not l.startswith("#"))
    ok(f"0.5 s source padded to the planned 40 frames (got {n}): no drift", r.returncode == 0 and n == 40,
       r.stderr[-300:])


def fake_args(**kw):
    a = dict(film=True, hook_text="Maldives is just for resorts? Hell nah, we went local", title="Rasdhoo",
             font=None, story="pulse", fps=30, bug="@my:handle's")
    a.update(kw)
    return types.SimpleNamespace(**a)


def test_finishing(tmp):
    print("3. finishing pass (film + text)")
    P = types.SimpleNamespace(texts=[(0.2, 1.0, "10", "count"), (1.0, 2.0, "deep blue", "chapter"),
                                     (2.0, 3.0, "LEA", "name"), (3.0, 3.5, "07A", "counter"),
                                     (3.5, 4.0, "how did we get here?", "caption")],
                              segs=[{"t": 0.0, "role": "opener"}], t=10.0, title_at=None)
    for story in ("pulse", "day"):
        vf = B.finishing_vf(P, fake_args(story=story), 540, 960, tmp)
        ff_null(["-f", "lavfi", "-i", "testsrc2=s=540x960:r=30:d=4", "-vf", ",".join(vf)],
                f"film+hook+title+watermark+all text styles ({story})")
    ok("every text style defined", all(st in B.TEXT_STYLES for st in ("hook", "title", "count", "chapter", "name",
                                                                     "counter", "caption")))
    ok("font found", B.font_path() is not None)
    ok("hook wraps to <=18 chars/line", all(len(l) <= 18 or " " not in l for l in B.wrap("Maldives is just for resorts? Hell nah")))


def test_audio(tmp):
    print("4. sound design mix")
    wav = os.path.join(tmp, "tone.wav")  # tiny synthetic test asset (6 s), not an edit render
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=6", "-ac", "2", wav], check=True)
    af = sound_design.music_filters([(0.5, 1.5)], [(1.5, 2.5)], 5.0, gap=(2.3, 2.5))
    events = [(0.2, "whoosh"), (2.5, "riser"), (2.5, "impact"), (1.0, "splash"), (3.0, "swell"), (3.5, "click"),
              (0.1, "heartbeat"), (1.4, "tapestop"), (1.5, "rewind")]
    nat = [(wav, 0.0, 0.0, 1.0, -4), (wav, 1.2, 3.75, 1.0, -12)]
    cmd = sound_design.mix_cmd(["-f", "lavfi", "-i", "color=c=black:s=64x64:r=30:d=5"], wav, 0.0, 5.0, af, events,
                               tmp, sfx=True, nat=nat)
    r = subprocess.run(cmd + ["-f", "null", "-"], capture_output=True, text=True)
    ok("mix: music + all 9 SFX + gap + muffle + opening + 2 J-cut nat sounds + -14 LUFS master", r.returncode == 0,
       r.stderr[-500:])
    # loudness target: mix a 20 s synthetic "song" (audio only, temp file deleted) and measure it
    song = os.path.join(tmp, "song.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "aevalsrc='0.08*sin(2*PI*110*t)+0.05*sin(2*PI*440*t)*(0.5+0.5*sin(2*PI*2*t))':d=20:s=44100",
                    "-ac", "2", song], check=True)
    af = sound_design.music_filters([], [], 20.0, gap=(9.7, 10.0))
    cmd = sound_design.mix_cmd(["-f", "lavfi", "-i", "color=c=black:s=64x64:r=30:d=20"], song, 0.0, 20.0, af,
                               [(10.0, "riser"), (10.0, "impact"), (4.0, "whoosh")], tmp, sfx=True)
    cmd = [c for i, c in enumerate(cmd) if not (c == "0:v" or (c == "-map" and cmd[i + 1] == "0:v"))]
    mixed = os.path.join(tmp, "mixed.wav")
    subprocess.run(cmd + [mixed], check=True, capture_output=True)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mixed, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True)
    import re
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)[-1])
    TP = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)[-1])
    ok(f"master loudness {I:.1f} LUFS (target -14 +/-1)", abs(I + 14) <= 1.0)
    ok(f"master true peak {TP:.1f} dBTP (target <= -1)", TP <= -0.9)
    for name, (g, d) in sound_design.SFX_SPECS.items():
        ok(f"sfx {name} has a gain", name in sound_design.SFX_GAIN)


def synthetic_casting(tmp):
    rng = random.Random(3)
    items = []
    roles = {"opener": ("place", "calm"), "hero_ocean": ("ocean", "underwater"), "hero_people": ("people",),
             "hero_place": ("place",), "pause": ("people",), "drop": ("action", "people"), "outro": ("people",),
             "hook": ("people",), "finale": ("people", "group")}
    themes = [("underwater", "ocean"), ("ocean",), ("people",), ("place",), ("golden", "people"), ("action", "ocean"),
              ("slowmo", "action"), ("people", "natsound")]
    k = 0
    for role, tags in roles.items():
        k += 1
        items.append((f"V{k:03d}.mp4", role, tags, "video", 4.0))
    for i in range(70):
        k += 1
        typ = "photo" if i % 4 == 0 else "video"
        items.append((f"{'P' if typ == 'photo' else 'V'}{k:03d}.{'jpg' if typ == 'photo' else 'mp4'}",
                      "flash" if typ == "photo" or i % 3 == 0 else "body", themes[i % len(themes)], typ,
                      round(rng.uniform(0.6, 6), 2)))
    out = []
    for name in ("Lea", "Sam", "Kofi"):
        k += 1
        items.append((f"V{k:03d}.mp4", "char", ("people",), "video", 3.0))
    hues = [112, 90, 55, 22, 165, 100, 70]
    for i, (f, role, tags, typ, dur) in enumerate(items):
        p = os.path.join(tmp, f)
        open(p, "w").close()
        out.append({"file": f, "path": p, "type": typ, "duration": dur, "role": role, "tags": list(tags),
                    "best_t": 0.3, "peak_motion_t": 0.8, "taken": rng.uniform(0, 1e5),
                    "move_dir": rng.choice(["left", "right", "up", "static"]), "hue": hues[i % len(hues)],
                    "char_name": {"V080": "Lea", "V081": "Sam", "V082": "Kofi"}.get(f[:4]) if role == "char" else None,
                    "face_area": 0.02})
    path = os.path.join(tmp, "casting.json")
    json.dump({"items": out}, open(path, "w"))
    return path


def test_planners(tmp):
    print("5. story planners (synthetic casting + 125 BPM song, drop at 16 s)")
    casting = synthetic_casting(tmp)
    period = 60 / 125
    music = {"beats": [i * period for i in range(int(62 / period))], "period": period, "drop": 16.32,
             "total": 62.0, "bpm": 125.0}
    must = {"pulse": {"opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro"},
            "day": {"hook", "opener", "drop", "finale"}, "colour": {"opener", "drop"}, "rewind": {"finale", "drop"},
            "countdown": {"hook", "drop", "finale"}, "filmroll": {"drop"}, "onetake": {"drop"},
            "characters": {"hook", "drop", "finale"}}
    opts = {"hook_text": "test hook", "title": "Test", "count": 10, "labels": True}
    for story in must:
        for seed in (1, 2, 3):
            for extras, match in itertools.product((True, False), (True, False)):
                B.Planner.extras, B.Pool.match_cuts = extras, match
                rng = random.Random(seed)
                pool = B.Pool(None, rng, casting=casting, story=story)
                P, drop, end_t = B.run_story(story, music, pool, 30, 60.0, rng, opts)
                tag = f"{story} seed={seed} extras={extras} match={match}"
                t, gaps = 0.0, 0
                for s in P.segs:
                    gaps += abs(s["t"] - t) > 0.5 / 30
                    t = s["t"] + s["frames"] / 30
                placed = {s["role"] for s in P.segs if s["role"] and s["clip"] and s["clip"]["role"] == s["role"]}
                bad_src = [s for s in P.segs if s["src"] < 0]
                zero = [s for s in P.segs if s["frames"] < 1]
                sfx_out = [e for e in P.events if not (0 <= e[0] <= end_t + 0.01)]
                drop_seg = next((s for s in P.segs if s["role"] == "drop"), None)
                ok(f"{tag}: gap-free, ends at {end_t:.2f}s", gaps == 0 and abs(t - end_t) < 0.05, f"gaps={gaps} end={t}")
                ok(f"{tag}: key roles placed", must[story] <= placed, f"missing {must[story] - placed}")
                ok(f"{tag}: drop cut on the beat", drop_seg is not None and abs(drop_seg["t"] - drop) < 0.04,
                   f"{drop_seg and drop_seg['t']} vs {drop}")
                ok(f"{tag}: sane segments/SFX", not bad_src and not zero and not sfx_out,
                   f"neg src {len(bad_src)} zero {len(zero)} sfx {sfx_out[:2]}")
                txt_out = [x for x in P.texts if not (0 <= x[0] < x[1] <= end_t + 0.01)]
                ok(f"{tag}: on-screen text inside the timeline", not txt_out, str(txt_out[:2]))
                fx_known = {f for s in P.segs for f in s["fx"]} <= KNOWN_FX
                ok(f"{tag}: only known effects", fx_known, str({f for s in P.segs for f in s["fx"]} - KNOWN_FX))
                if story == "countdown":
                    nums = [x[2] for x in P.texts if x[3] == "count"]
                    ok(f"{tag}: numerals 10..1 in order", nums == [str(n) for n in range(10, 0, -1)], str(nums))
                if story == "characters":
                    names = [x[2] for x in P.texts if x[3] == "name"]
                    ok(f"{tag}: a name card per character", names == ["LEA", "SAM", "KOFI"], str(names))
                if story == "rewind":
                    # the montage proper = the reversed 3-4 frame shots (the optional last filler is excluded)
                    rev = [s for s in P.segs if "reverse" in s["fx"] and s["kind"] == "flash" and s["frames"] <= 4]
                    takens = [s["clip"]["taken"] for s in rev]
                    ok(f"{tag}: rewind montage runs newest -> oldest ({len(rev)} shots)",
                       len(rev) >= 8 and all(a >= b for a, b in zip(takens, takens[1:])), str(takens[:6]))
    B.Planner.extras, B.Pool.match_cuts = True, False


KNOWN_FX = {"pushin", "punch", "spin", "bars", "popflash", "fadein_white", "fadeout_white", "fadeout_black", "shake",
            "rgbsplit", "leak", "zoomthru", "rampblur", "reverse", "stutter", "freeze", "mono", "dim", "postcard",
            "filmroll"}


def test_story_director(tmp):
    print("6. story director + AI generation prompts")
    import story_director as SD
    item = {"file": "IMG_1.jpg", "role": "hero_people", "tags": ["people", "ocean"], "faces": 1, "quality": 0.9}
    note = {"subject": "A man laughing in turquoise water", "wardrobe": "none", "action": "laughing",
            "motion": "he shakes water from his hair", "mood": "joy", "keep": "his beard", "setting": "sea_surface",
            "people": 1}
    p = SD.compose_prompt(item, note, {}, "midday")
    ok(f"prompt within limit ({len(p)} chars)", len(p) <= SD.PROMPT_LIMIT)
    ok("prompt keeps identity + skin realism for people", "identical face" in p and "skin" in p)
    ok("prompt ends with the Avoid clause", p.rsplit("Avoid:", 1)[-1].endswith("scene cuts.") or p.endswith("CGI look."))
    ok("empty wardrobe ('none') is skipped", "wearing none" not in p)
    turtle = dict(item, file="IMG_2.jpg", role="pause", tags=["people", "ocean"])
    p2 = SD.compose_prompt(turtle, dict(note, subject="A sea turtle under coral", people=0, setting="underwater",
                                        wardrobe="none", action="none"), {}, "day")
    ok("vision 'people: 0' overrides a wrong 'people' tag (no identity clause)", "identical" not in p2)
    ok("underwater setting gives underwater physics, not waves", "caustics" in p2 and "waves" not in p2)
    long_note = dict(note, subject="x " * 300)
    try:
        SD.compose_prompt(item, long_note, {}, "day")
        ok("over-long essentials are refused, never silently cut", False)
    except ValueError:
        ok("over-long essentials are refused, never silently cut", True)
    ex = {"camera": "iPhone 15 Pro", "focal_35mm": 24, "aperture": 1.8}
    ok("EXIF camera and lens go into the prompt", "iPhone 15 Pro, 24mm-equivalent lens, f/1.8" in SD.camera_line(ex, "land"))
    ok("hailuo for faces", SD.choose_model(item, False) == "minimax_hailuo")
    ok("seedance for scenes", SD.choose_model(dict(item, faces=0, tags=["place"]), False) == "seedance_2_5")
    ok("premium heroes use cinema studio", SD.choose_model(item, True) == "cinematic_studio_3_0")
    ok("durations respect model limits", SD.duration_for("minimax_hailuo", 3.0) in (6, 10)
       and 4 <= SD.duration_for("seedance_2_5", 1.0) <= 30)
    plan = {"segments": [{"clip": "P1.jpg", "image": True, "frames": 60, "role": "hero_place"},
                         {"clip": "P2.jpg", "image": True, "frames": 2, "role": None},
                         {"clip": "P3.jpg", "image": True, "frames": 15, "role": None}]}
    photos = [{"file": f, "type": "photo", "role": r, "quality": 0.8, "tags": []} for f, r in
              (("P1.jpg", "hero_place"), ("P2.jpg", "flash"), ("P3.jpg", "hero_ocean"), ("P4.jpg", "flash"))]
    chosen = [r["file"] for r, _ in SD.animate_candidates(photos, plan, 8)]
    ok(f"only photos the plan holds get animated ({chosen})", chosen == ["P1.jpg"])
    req = SD.request_for(0, {"file": "P1.jpg"}, "prompt", "seedance_2_5", 2.0)
    ok("seedance request: omni_reference + start_image + 1080p + 9:16 + no audio",
       req["params"]["mode"] == "omni_reference" and req["params"]["medias"][0]["role"] == "start_image"
       and req["params"]["resolution"] == "1080p" and req["params"]["aspect_ratio"] == "9:16"
       and req["params"]["generate_audio"] is False)


def test_production_pack(tmp):
    print("7. production pack (shot list, routing, EDL, missing shots, QA)")
    import production_pack as PP
    casting = synthetic_casting(tmp)
    items = json.load(open(casting))["items"]
    period = 60 / 125
    music = {"beats": [i * period for i in range(int(32 / period))], "period": period, "drop": 8.16, "total": 31.0,
             "bpm": 125.0}
    rng = random.Random(4)
    pool = B.Pool(None, rng, casting=casting, story="pulse")
    P, drop, end_t = B.run_story("pulse", music, pool, 30, 30.0, rng, {})
    plan = {"story": "pulse", "bpm": 125.0, "drop": drop, "length": end_t, "fps": 30, "size": "1080x1920",
            "grade": "pulse", "film": False, "beats": music["beats"], "period": period, "gap": P.gap,
            "sfx": [[t, n] for t, n in sorted(P.events)], "muffled": P.muffle, "filter_open": P.opening,
            "texts": [list(x) for x in P.texts],
            "segments": [{"t": s["t"], "frames": s["frames"], "kind": s["kind"], "fx": s["fx"], "role": s["role"],
                          "image": bool(s["clip"] and s["clip"]["image"]), "speed": s.get("speed", 1.0),
                          "clip": os.path.basename(s["clip"]["path"]) if s["clip"] else "WHITE", "src": s["src"]}
                         for s in P.segs]}
    sh = PP.shots(plan, items)
    ok(f"shot list built ({len(sh)} shots, bursts grouped)", 5 < len(sh) < len(plan["segments"]))
    ok("every shot has camera, transition, beat, tool and FREE/PAID tag",
       all(s["camera"] and s["transition"] and s["beat"] and s["tools"] and all(
           "[FREE]" in t or "[PAID]" in t for t in s["tools"]) for s in sh))
    ok("shots are contiguous", all(abs(a["end"] - b["t"]) < 0.02 for a, b in zip(sh, sh[1:])))
    e = PP.edl(plan, "t", 30)
    ok("EDL has one event per segment", e.count("* FROM CLIP NAME") + e.count("WHITE FLASH") == len(plan["segments"]))
    ok("EDL timecode math", PP.tc(61.5, 30) == "00:01:01:15")
    items2 = [dict(r) for r in items]
    for r in items2:
        r["faces"] = 0 if "people" not in r["tags"] else 1
    miss = PP.missing_shots(items2, [], "9:16")
    ok("missing-shot references share one setting", all(len({("underwater" if "underwater" in r["tags"] else
        "ocean" if "ocean" in r["tags"] else "land") for r in items2 if r["file"] in m["refs"]}) == 1 for m in miss))
    ok("missing-shot prompts keep the Avoid clause and forbid invented landmarks",
       all("Avoid:" in m["prompt"] and "no new landmarks" in m["prompt"] for m in miss))
    res, weak = PP.qa(plan, items, sh, [], [], [("Music", "x", "UNVERIFIED", "?", "BLOCKER: x")], {"platform": "9:16"})
    ok("unverified music licence blocks delivery", any(r[0] == "Licensing sheet" and r[1] == "FAIL" for r in res))
    ok("weakest shots list each file once", len({w[2] for w in weak}) == len(weak))
    notes = [{"file": items[0]["file"], "people": 0, "setting": "underwater"}]
    fixed = PP.apply_notes([dict(items[0], tags=["people", "ocean"])], notes)[0]
    ok("vision notes override detector tags in the pack", "people" not in fixed["tags"] and "underwater" in fixed["tags"])
    bs = PP.blender_script({"dur": 2.0}, "IMG_1.jpg", "9:16", 30, "renders")
    compile(bs, "blender_script", "exec")
    ok("Blender parallax script is valid Python (1080x1920, 72 frames)", "RES_X, RES_Y = 1080, 1920" in bs and "72" in bs)


def test_animation_guard(tmp):
    print("8. look enhancement + animation guard (consent, approval, prompt blocks, quality gate)")
    import animation_guard as AG
    import story_director as SD
    bpath = os.path.join(tmp, "bible.json")
    people = AG.bible_init(["Lea Example", "Sam Example"], bpath)
    bible = AG.load_bible(bpath)
    ok("bible gives neutral labels", [p["label"] for p in people] == ["Person A", "Person B"])
    note = {"file": "IMG_9.jpg", "people": 1, "who": ["P1"], "subject": "A woman laughing in shallow water",
            "wardrobe": "a yellow swimsuit", "action": "she laughs", "motion": "she turns toward the lens",
            "setting": "sea_surface", "keep": "her necklace"}
    approvals = {}
    errs = AG.check_people(note, bible, approvals)
    ok("unapproved still is blocked", any("not approved" in e for e in errs))
    ok("missing consent is blocked", any("not agreed" in e for e in errs))
    ok("missing appearance block is blocked", any("appearance" in e for e in errs))
    bible["P1"].update(consent_animate=True, enhancement_level="natural",
                       appearance="woman, long dark curly hair, warm medium-brown skin with golden undertone")
    approvals = {"IMG_9.jpg": {"approved": True, "still": "x.jpg", "level": "polished"}}
    ok("still enhanced above the person's chosen level is blocked",
       any("chose 'natural'" in e for e in AG.check_people(note, bible, approvals)))
    approvals["IMG_9.jpg"]["level"] = "natural"
    ok("consented + approved + described = allowed", AG.check_people(note, bible, approvals) == [])
    ok("unidentified extra person is blocked", any("identified" in e for e in AG.check_people(
        dict(note, people=2), bible, approvals)))
    item = {"file": "IMG_9.jpg", "role": "hook", "tags": ["people", "ocean"], "faces": 1, "quality": 0.9}
    p = SD.compose_prompt(item, note, {}, "midday", [bible["P1"]])
    ok("positive block verbatim in the prompt", AG.POSITIVE in p.lower() or AG.POSITIVE[1:] in p)
    ok("negative block verbatim in the prompt", AG.NEGATIVE in p)
    ok("real names never sent in the prompt", "Lea" not in p and "Person A" in p)
    ok("enhancement consistency stated", "Same enhancement level in every frame" in p)
    ok("flattering camera (no fast zoom near faces)", "slow push-in" in p and "no wide-angle distortion" in p)
    ok(f"people prompt within limit ({len(p)} chars)", len(p) <= SD.PROMPT_LIMIT)
    ok("seed only on models that have one", "seed" not in SD.request_for(0, item, p, "minimax_hailuo", 2, seed=5)["params"]
       and SD.request_for(0, item, p, "magi_2", 2, seed=5)["params"]["seed"] == 5)
    ok("gate decisions: 9 accept, 8 regenerate, 8 on 3rd attempt falls back",
       (AG.decide(9, 1), AG.decide(8.5, 1), AG.decide(8, 3)) == ("accept", "regenerate", "fallback_still"))
    vid, still = os.path.join(tmp, "clip.mp4"), os.path.join(tmp, "still.png")  # tiny synthetic test assets
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:r=24:d=1.5",
                    "-pix_fmt", "yuv420p", vid], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "testsrc2=s=320x240:d=0.1", "-frames:v", "1",
                    still], check=True)
    m = AG.gate(vid, still, os.path.join(tmp, "gate"), "t")
    ok("gate writes a still|start|middle|end sheet with metrics",
       os.path.exists(m["sheet"]) and len(m["frames"]) == 3 and "flicker" in m)
    lf = AG.last_frame(vid, os.path.join(tmp, "last.jpg"))
    ok("last frame extracted for clip chaining", os.path.exists(lf))


def test_creative_engine(tmp):
    print("9. creative direction engine (3 distinct directions, no repeats, variety rules, critique)")
    import creative_engine as CE
    import production_pack as PP
    casting = synthetic_casting(tmp)
    items = json.load(open(casting))["items"]
    log = []
    st, dirs, pick = CE.propose(items, log, "Testland", "p1")
    ok("3 directions proposed with a pick", len(dirs) == 3 and pick is not None)
    for k in ("story", "look", "sound"):
        ok(f"directions differ in {k}", len({d[k] for d in dirs}) == 3)
    ok("looks come from 3 different families", len({CE.LOOK_FAMILY[d['look']] for d in dirs}) == 3)
    ok("each direction: 5-line summary, keywords, why, >= 6 camera moves, 5 VFX, a surprise",
       all(len(d["summary"]) == 5 and d["keywords"] and d["why"] and len(set(d["camera"])) >= 6 and len(d["vfx"]) == 5
           and d["surprise"] for d in dirs))
    ok("no VFX idea shared between directions", all(not (set(a["vfx"]) & set(b["vfx"])) for a, b in
                                                   [(dirs[0], dirs[1]), (dirs[0], dirs[2]), (dirs[1], dirs[2])]))
    md = CE.render_md(st, dirs, pick, "Testland")
    ok("proposal format: DIRECTION A/B/C + My pick + the question",
       all(f"DIRECTION {x}" in md for x in "ABC") and "My pick and why" in md and "blend" in md)
    for name in grading.LOOKS:
        ff_null(SRC + ["-vf", grading.grade_filter(name, 0.5), "-frames:v", "3"], f"look {name}")
    log.append({"id": "p1", "story": dirs[0]["story"], "look": dirs[0]["look"], "sound": dirs[0]["sound"],
                "camera": dirs[0]["camera"], "transitions": dirs[0]["rhythm"]["transitions"], "vfx": dirs[0]["vfx"]})
    _, dirs2, _ = CE.propose(items, log, "Testland", "p2")
    ok("next project never reuses the logged story+look+sound combination",
       all((d["story"], d["look"], d["sound"]) != (log[-1]["story"], log[-1]["look"], log[-1]["sound"]) for d in dirs2))
    ex = {"story": {d["story"] for d in dirs2}, "look": {d["look"] for d in dirs2}, "sound": {d["sound"] for d in dirs2}}
    _, dirs3, _ = CE.propose(items, log, "Testland", "p2", ex)
    ok("'3 new ones' share no story, look or sound with the previous 3",
       all(not ({d[k] for d in dirs3} & ex[k]) for k in ex))
    # variety rule in the build
    period = 60 / 125
    music = {"beats": [i * period for i in range(int(62 / period))], "period": period, "drop": 16.32, "total": 62.0,
             "bpm": 125.0}
    for story in ("day", "pulse", "colour"):
        rng = random.Random(7)
        pool = B.Pool(None, rng, casting=casting, story=story)
        P, drop, end_t = B.run_story(story, music, pool, 30, 60.0, rng, {})
        B.enforce_transitions(P, ["zoomthru", "leak"])
        tr = ["whiteflash" if s["kind"] == "whiteflash" else f for s in P.segs for f in
              (["w"] if s["kind"] == "whiteflash" else s["fx"]) if s["kind"] == "whiteflash" or f in B.TRANSITION_FX]
        t, gaps = 0.0, 0
        for s in P.segs:
            gaps += abs(s["t"] - t) > 0.5 / 30
            t = s["t"] + s["frames"] / 30
        ok(f"{story}: no transition > 3 uses, never 3 in a row, timeline still gap-free",
           all(tr.count(x) <= 3 for x in set(tr)) and not any(a == b == c for a, b, c in zip(tr, tr[1:], tr[2:]))
           and gaps == 0 and abs(t - end_t) < 0.05, f"{ {x: tr.count(x) for x in set(tr)} } gaps={gaps}")
    for fx in ("glitch", "shutter", "colorfade"):
        ff_null(SRC + ["-vf", B.vf_for({"frames": 12, "fx": [fx], "speed": 1.0}, 540, 960, 30, None, None),
                       "-frames:v", "12"], f"transition fx {fx}")
    # camera plan + critique
    chosen = dict(dirs[0])
    sh = [{"n": i + 1, "t": i * 1.0, "end": i * 1.0 + 1.0, "kind": "body", "clips": [items[i % len(items)]["file"]],
           "fx": [], "image": False} for i in range(14)]
    by = {r["file"]: r for r in items}
    cam = PP.camera_plan(sh, by, chosen, [("1. HOOK", 0, 2, "curiosity: x", 2), ("3. CLIMAX", 2, 20, "euphoria: x", 5)])
    moves = [c["move"] for c in cam]
    ok(f"camera plan: >= 6 distinct moves, never twice in a row ({len(set(moves))} distinct)",
       len(set(moves)) >= 6 and all(a != b for a, b in zip(moves, moves[1:])))
    ok("face shots only get face-safe moves", all(CE.CAMERA[c["move"]]["people"] for c in cam if by[c["file"]].get("faces")))
    tiny = [dict(items[0], role="flash"), dict(items[1], role="flash")]
    _, dsmall, _ = CE.propose(tiny, [], "Tiny", "t")
    ok("a 2-asset gallery still gets 3 directions, the weak fits labelled STRETCH with a fix",
       len(dsmall) == 3 and any(d.get("stretch", "").startswith("STRETCH") for d in dsmall))
    plan_bad = {"segments": [{"clip": "WHITE", "fx": [], "kind": "whiteflash", "frames": 2}] * 5}
    r = CE.critique(chosen, plan_bad, cam, [])
    ok("critique: a broken variety rule blocks delivery (score capped at 7)", r["score"] <= 7 and "fix rule" in r["verdict"])


def test_three_parts(tmp):
    print("10. editing plan, VFX/SFX, prompt cards")
    import editing as ED
    import vfx_sfx as VS
    import prompt_cards as PC
    casting = synthetic_casting(tmp)
    items = json.load(open(casting))["items"]
    by = {r["file"]: r for r in items}
    period = 60 / 125
    energy = [0.4] * 32 + [1.0] * 40 + [0.35] * 10 + [1.0] * 42  # build, drop at 16 s, a break ~36-41 s
    music = {"beats": [i * period for i in range(int(62 / period))], "period": period, "drop": 16.32, "total": 62.0,
             "bpm": 125.0, "energy": energy}
    builds, breaks = ED.energy_events(energy, 0.5, 16.32)
    ok(f"music analysis finds the break after the drop ({breaks})", any(34 <= a <= 38 for a, b in breaks))
    rng = random.Random(9)
    pool = B.Pool(None, rng, casting=casting, story="pulse")
    P, drop, end_t = B.run_story("pulse", music, pool, 30, 60.0, rng, {})
    br = B.breath_pass(P, pool, music, drop, end_t)
    B.variety_pass(P, pool)
    t, gaps = 0.0, 0
    for sg in P.segs:
        gaps += abs(sg["t"] - t) > 0.5 / 30
        t = sg["t"] + sg["frames"] / 30
    holds = [sg for sg in P.segs if sg["kind"] == "breath" and sg["t"] > drop]
    ok("breath pass builds 2-5 s holds and keeps the timeline gap-free",
       br is not None and holds and all(2.0 - 0.05 <= h_["frames"] / 30 <= 5.05 for h_ in holds) and gaps == 0)
    body = [sg for sg in P.segs if sg["kind"] == "body" and sg.get("speed", 1) == 1]
    ok("hype cuts are never under 0.3 s", all(sg["frames"] / 30 >= 0.3 - 1 / 30 for sg in body),
       str(sorted(sg["frames"] for sg in body)[:3]))
    plan = {"length": end_t, "drop": drop, "period": period, "beats": music["beats"], "energy": energy,
            "breath": P.breath, "segments": [{"t": sg["t"], "role": sg["role"]} for sg in P.segs]}
    secs = ED.music_sections(plan)
    ok("sections are ordered, cover the film, hook <= 2 s, peak starts on the drop",
       secs[0]["start"] == 0 and secs[0]["end"] <= 2.0 and abs(secs[-1]["end"] - end_t) < 0.01
       and all(a["end"] <= b["start"] + 1e-3 for a, b in zip(secs, secs[1:]))
       and any(x["name"] == "peak" and abs(x["start"] - drop) < 0.01 for x in secs))
    shots = [{"n": 1, "t": 0, "dur": 0.5, "kind": "body", "size": "wide", "dir": "left", "move": "push-in"},
             {"n": 2, "t": 0.5, "dur": 0.5, "kind": "body", "size": "wide", "dir": "left", "move": "push-in"}]
    rep = ED.pacing_report(shots, [{"name": "build", "start": 0, "end": 5, "kind": "hype"}])
    ok("pacing check flags same framing, direction and move", sum("same" in r_ for r_ in rep) == 3)
    x, y, w, h = ED.reframe(1920, 1080, 0.9, 0.5, "9:16")
    ok("reframe crop stays inside the frame and keeps the aspect", 0 <= x and x + w <= 1920 and abs(w / h - 9 / 16) < 0.01)
    # VFX rules
    sh = [{"n": i + 1, "t": i * 2.0, "end": i * 2.0 + 2.0, "dur": 2.0, "kind": "body", "clips": [items[i]["file"]],
           "fx": ["zoomthru", "leak"], "image": items[i]["type"] == "photo", "role": None} for i in range(10)]
    rows, notes = VS.vfx_plan(sh, by, {"drop": 4}, {"vfx": ["colour pop on a single object", "double exposure"]}, True)
    cnt = {}
    for r_ in rows:
        if r_["shot"] != "all":
            cnt[r_["effect"]] = cnt.get(r_["effect"], 0) + 1
    ok("no VFX more than 3 times in a film", all(v <= 3 for v in cnt.values()), str(cnt))
    ok("no colour-changing compositing on faces", not any(r_["effect"] in VS.COLOUR_CHANGING and by[sh[r_["shot"] - 1]["clips"][0]]
                                                         .get("faces") for r_ in rows if r_["shot"] != "all"))
    ok("every VFX row has tool, layers, parameters, intensity 1-10, duration, fallback",
       all(r_["tool"] and r_["layers"] and r_["params"] and 1 <= r_["intensity"] <= 10 and r_["duration"] and r_["fallback"]
           for r_ in rows))
    cues = VS.sfx_cues({"drop": drop, "period": period, "sfx": [[drop, "impact"], [drop, "riser"]],
                        "texts": [[0.2, 2, "hello", "hook"]], "gap": [drop - 0.24, drop], "muffled": [],
                        "segments": [{"t": sg["t"], "clip": os.path.basename(sg["clip"]["path"]) if sg["clip"] else "WHITE"}
                                     for sg in P.segs]}, sh, by, secs)
    layers = {c_["layer"] for c_ in cues}
    ok("SFX map has ambience, foley, design, UI/text, silence and music-transition layers",
       {"ambience", "design", "UI/text", "silence", "music transition"} <= layers)
    ok("SFX cues are timecoded and sorted", all(c_["tc"] for c_ in cues) and [c_["t"] for c_ in cues] == sorted(c_["t"] for c_ in cues))
    ok("mix rule: no SFX above the music", VS.mix_check() == [])
    af = sound_design.music_filters([], [], 10.0, duck=[(2, 4)], duck_db=12)
    ok("music ducking clamped to 4-8 dB", "volume=-8.0dB" in af)
    vo = os.path.join(tmp, "vo.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i",
                    "aevalsrc='0.5*sin(2*PI*300*t)*(lt(t,1.5)+gt(t,3))':d=4.5", vo], check=True)
    sp = sound_design.speech_spans(vo, 2.0)
    ok(f"voiceover speech detected and shifted to film time ({sp})", len(sp) == 2 and abs(sp[0][0] - 2.0) < 0.1)
    song = os.path.join(tmp, "song2.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "sine=f=220:d=6", "-ac", "2", song], check=True)
    cmd = sound_design.mix_cmd(["-f", "lavfi", "-i", "color=c=black:s=64x64:r=30:d=6"], song, 0, 6.0,
                               sound_design.music_filters([], [], 6.0, duck=sp), [], tmp, sfx=False, vo=(vo, 2.0))
    r_ = subprocess.run(cmd + ["-f", "null", "-"], capture_output=True, text=True)
    ok("mix with voiceover first + ducked music runs", r_.returncode == 0, r_.stderr[-300:])
    # prompt cards
    ok("lint catches vague words", PC.lint("a beautiful, amazing view") == ["amazing", "beautiful"])
    note = {"file": "IMG_X.jpg", "subject": "A stone pier over turquoise water with a wooden boat moored on the left",
            "action": "none", "motion": "the boat rocks slowly", "setting": "sea_surface", "people": 0}
    item = {"file": "IMG_X.jpg", "role": "hero_place", "tags": ["ocean", "place"], "quality": 0.9}
    safe = PC.video_prompt(item, note, "FPV dive", "fast", "midday", 5, "9:16", PC.consistency_block([], note, "fuji-cool"), [])
    bold = PC.video_prompt(item, note, "FPV dive", "fast", "midday", 5, "9:16", PC.consistency_block([], note, "fuji-cool"), [],
                           bold=True)
    ok("SAFE uses a slow move, BOLD the direction's move", "slow" in safe.split("Camera: ")[1][:30] and "FPV" in bold)
    ok("video prompt is time-ordered 0-2s / 2-4s / 4-5s", "0-2s:" in safe and "2-4s:" in safe and "4-5s:" in safe)
    ok("consistency block copies the location word for word", note["subject"] in safe)
    ok("scene shots get the material realism block", "real material textures" in safe and "pores" not in safe)
    img = PC.image_prompt(item, note, {}, "midday", "fuji-cool", "wide", "9:16", "Consistency: x.", False)
    ok("image prompt follows the template and flags assumed camera data",
       all(k in img for k in ("Light:", "Composition:", "Camera:", "Colour:", "Imperfections:", "Aspect ratio 9:16",
                              "assumed")))
    ok("negative prompt verbatim", PC.NEGATIVE.startswith("plastic skin, warped hands, extra fingers, melting hair, face drift"))


def test_motion_reference(tmp):
    print("\n[11] motion references (Blender blockout -> Higgsfield)")
    import motion_reference as MR
    out = os.path.join(tmp, "mr")
    # every action x camera move x aspect plans cleanly: in frame, plausible, face-safe
    bad, n = [], 0
    for act in MR.ACTIONS:
        for mv in ("push-in", "orbit", "static", "crane up", "gimbal glide", "follow", "tilt reveal"):
            for asp in ("9:16", "16:9"):
                n += 1
                r = MR.build({"id": f"A{n}", "subjects": [{"proxy": "mannequin", "action": act}], "camera": {"move": mv},
                              "aspect": asp, "duration": 5, "subject_images": ["a.jpg"]}, out, quiet=True)
                if r["problems"]:
                    bad.append((act, mv, asp, r["problems"][0]))
    ok(f"{n} person motion specs: subject in frame, planted feet, joint limits, real speeds, face-safe camera",
       not bad, str(bad[:2]))
    bad = []
    for o in MR.OBJECTS:
        for mv in ("push-in", "orbit", "drone-style rise", "FPV dive", "whip pan", "top-down", "dolly zoom"):
            r = MR.build({"id": "O", "subjects": [{"proxy": o}], "camera": {"move": mv}, "duration": 5}, out, quiet=True)
            if r["problems"]:
                bad.append((o, mv, r["problems"][0]))
    ok("object proxies (boat, board, drone, ...) with every non-face camera move", not bad, str(bad[:2]))
    bad = [mv for mv in MR.CAMERA if MR.build({"id": "C", "subjects": [], "camera": {"move": mv}, "duration": 5}, out,
                                               quiet=True)["problems"]]
    ok("camera-only references for all 22+ camera moves", not bad, str(bad))
    # rules
    r = MR.build({"id": "F", "subjects": [{"proxy": "mannequin", "action": "wave"}], "camera": {"move": "whip pan",
                  "speed": "fast"}, "subject_images": ["a.jpg"], "who": []}, out, quiet=True)
    ok("people never get a fast or non-face-safe camera move", r["spec"]["camera"]["move"] == "push-in"
       and r["spec"]["camera"]["speed"] == "slow" and r["notes"])
    ok("a person proxy without a checked approved still is blocked and nothing is requested",
       r["blocked"] and r["request"] is None)
    r = MR.build({"id": "S", "subjects": [{"proxy": "mannequin", "action": "wave"}], "camera": {"move": "push-in"},
                  "duration": 3}, out, quiet=True)
    ok("duration outside 4-30 s is flagged", any("duration" in p for p in r["problems"]))
    r = MR.build({"id": "P", "subjects": [{"proxy": "boat"}], "camera": {"move": "orbit"}, "route": "genjutsu_replace"},
                 out, quiet=True)
    ok("object replace without a plate falls back to seedance_omni", r["spec"]["route"] == "seedance_omni")
    r = MR.build({"id": "Q", "subjects": [{"proxy": "mannequin", "action": "walk", "label": "Chaimae"}],
                  "camera": {"move": "follow"}, "subject_images": ["a.jpg"], "who": ["P1"]}, out,
                 bible={"P1": {"id": "P1", "label": "Person A", "name": "Chaimae", "consent_animate": True,
                               "appearance": "long dark hair, beard", "enhancement_level": "none"}},
                 approvals={"a.jpg": {"approved": True, "level": "none"}},
                 notes_by={"a.jpg": {"file": "a.jpg", "people": 1, "who": ["P1"]}}, quiet=True)
    body = json.dumps(r["request"]) if r["request"] else ""
    ok("consented, approved person: request built with the label, never the name", r["request"] and "Chaimae" not in
       body and "Chaimae" not in open(r["script"]).read() and r["spec"]["route"] == "kling_motion_control")
    r2 = MR.build({"id": "Q2", "subjects": [{"proxy": "mannequin", "action": "walk"}], "camera": {"move": "follow"},
                   "subject_images": ["a.jpg"], "who": ["P1"], "route": "seedance_omni", "start_image": "a.jpg"}, out,
                  bible={"P1": {"id": "P1", "label": "Person A", "name": "Chaimae", "consent_animate": True,
                                "appearance": "long dark hair, beard", "enhancement_level": "none"}},
                  approvals={"a.jpg": {"approved": True, "level": "none"}},
                  notes_by={"a.jpg": {"file": "a.jpg", "people": 1, "who": ["P1"]}}, quiet=True)
    pr = r2["request"]["body"]["prompt"] if r2["request"] else ""
    ok("Seedance people prompt: verbatim positive + negative blocks, blockout-only clause, label not name",
       MR.AG.POSITIVE in pr.lower() and MR.AG.NEGATIVE in pr and "ONLY as a movement guide" in pr
       and "Person A" in pr and "Chaimae" not in pr, pr[:200])
    r = MR.build({"id": "W", "subjects": [{"proxy": "mannequin", "action": "wave"}, {"proxy": "mannequin"}],
                  "camera": {"move": "push-in"}, "subject_images": ["a.jpg", "b.jpg"], "who": ["P1", "P2"],
                  "route": "kling_motion_control"}, out, quiet=True)
    ok("a route that takes fewer subjects than planned is flagged", any("at most" in p for p in r["problems"]))
    q = MR.build({"id": "Z", "subjects": [], "camera": {"move": "slider move"}, "refs": ["x.jpg"], "start_image": "x.jpg"},
                 out, quiet=True)["request"]
    ok("seedance request: start image + video reference, prompt <= 1500", q["body"]["prompt"] and
       len(q["body"]["prompt"]) <= 1500 and any(m["role"] == "video_references" for m in q["body"]["medias"]))
    # the generated Blender script is valid Python and carries per-frame keys
    src = open(os.path.join(out, "A1_blender.py")).read()
    ok("Blender script compiles, uses Workbench, keys every frame, verifies itself",
       compile(src, "x", "exec") and "BLENDER_WORKBENCH" in src and "keyframe_insert" in src and "verify" in src)
    mp4 = os.path.join(tmp, "pan.mp4")
    for nm, vf in (("pan", "color=c=gray:s=320x180:d=2:r=24,drawgrid=w=20:h=20:t=2:c=white,crop=200:180:t*30:0"),
                   ("still", "color=c=gray:s=320x180:d=2:r=24,drawgrid=w=20:h=20:t=2:c=white,crop=200:180:60:0")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", vf, "-pix_fmt", "yuv420p",
                        os.path.join(tmp, nm + ".mp4")], check=True)
    try:
        same = MR.check(os.path.join(tmp, "pan.mp4"), os.path.join(tmp, "pan.mp4"))["motion_match"]
        diff = MR.check(os.path.join(tmp, "pan.mp4"), os.path.join(tmp, "still.mp4"))["motion_match"]
        ok("check(): a pan matches itself and does not match a static clip", same >= 0.9 and diff < 0.7, f"{same} {diff}")
    except ImportError:
        ok("check(): OpenCV missing (aid only, skipped)", True)


def main():
    tmp = tempfile.mkdtemp(prefix="pulse_selftest_")
    try:
        test_grades()
        test_vfx()
        test_finishing(tmp)
        test_audio(tmp)
        test_planners(tmp)
        test_story_director(tmp)
        test_production_pack(tmp)
        test_animation_guard(tmp)
        test_creative_engine(tmp)
        test_three_parts(tmp)
        test_motion_reference(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"\n{'ALL PASSED' if not FAIL else str(len(FAIL)) + ' FAILED: ' + ', '.join(FAIL[:10])}")
    sys.exit(1 if FAIL else 0)


if __name__ == "__main__":
    main()
