# Changelog

## 2026-12-02: "Cinematic Hype Travel Film Director" upgrade

### Audit of the previous skill (`pulse-travel-edit`)
**Missing**
1. No intake questions for the trip name, music mood, target length, platform or the people who appear.
2. No logline, no real 3-act structure, no emotional curve. The screenplay was a mechanical list of segments.
3. The shot list had no camera move, transition, speed ramp, VFX layers or intensity, SFX, beat or tool per shot.
4. No per-scene colour adjustment, and no grade translation for Resolve, CapCut or LUTs.
5. Sound: synthesised SFX only. No ambience or foley layers, no per-scene sound map, ducking undocumented.
6. Generation only animated existing photos. Missing shots couldn't be generated with real photos as references.
7. No tool routing (Blender, Adobe, Resolve, CapCut, free tools) and no FREE/PAID tags.
8. No licensing and credits sheet. Music licences were never checked.
9. QA had no subtitles, continuity, colour-match or licensing checks, and didn't flag the weakest shots.
10. No build sheets for editors, no EDL and no Blender instructions.

**Vague**
1. "Tool unavailable" wasn't handled.
2. Upscale rules assumed a vertical crop.
3. Ambience sources were unspecified.

**Contradictory**
1. The pulse engine opened on a 0.7 s fade from white, against "the hook lands in the first 2 s".
2. AI requests were hard-coded to 9:16 even for 16:9 films.
3. "Rewind" could rank first for a gallery with no videos, even though its montage needs videos.
4. The skill name didn't match its purpose.
5. Detector tags (a turtle shell read as "skin") could leak into prompts and sound choices despite the vision review.

### What changed
- Renamed the skill to `cinematic-hype-travel-director`. `SKILL.md` was rewritten around the 9-step pipeline, the tool
  routing, the workflow order, the rules and the QA.
- New `scripts/production_pack.py` writes:
  - `questions.md`, `production.md` (inventory with GPS, time of day, subject, motion, quality, orientation;
    logline; acts and emotional curve; colour recipe and per-scene grade; routing);
  - `shot_list.md` / `.csv` (beat, camera, transition, ramp, VFX, SFX, tool, FREE/PAID);
  - `sound_map.md`, `generation_prompts.md` and `missing_shots.json`;
  - `build_resolve.md` + `timeline.edl`, `build_capcut.md`;
  - `blender/parallax_*.py`, `adobe_prep.md`, `licensing.md`, `qa.md`.
- Missing-shot generation uses real photos as references, from **one coherent setting**, with no people in place
  shots and no invented landmarks. Each shot has a [PAID] Higgsfield route and a [FREE] route (free tiers or ComfyUI).
- Vision notes (the people count and setting Claude saw) now override detector tags across the pack.
- `build_edit.py`: the plan stores beats, size, fps and grade. The white fade-in was shortened to 0.35 s (hook ≤ 2 s).
- `story_director.py`: `--aspect 9:16|16:9`, so prompts follow the platform.
- `concepts.py`: rewind's fit now requires video clips.
- `selftest.py`: a new production-pack section (shot-list completeness and tags, contiguity, EDL events and timecode,
  missing-shot coherence, licence blocker, unique weakest shots, notes override, valid Blender script).

### Known limits
- Blender, Resolve, CapCut, Depth Anything, Upscayl and Whisper aren't installed in the cloud sandbox. Their steps are
  build sheets and scripts to run on the user's PC. The Blender scripts were checked for Python syntax only.
- Ambience and foley beds aren't synthesised: they come from free libraries, with each licence logged.
- No Higgsfield generation has been run yet, so model behaviour on these prompts is unverified until the first approved run.
