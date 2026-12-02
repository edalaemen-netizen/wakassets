# Changelog

## 2026-12-02 (c): Creative Direction Engine
**Audit:**
- The skill proposed concepts, but they weren't the full A/B/C directions: no camera style, light arc, rhythm, VFX or sound identity, and no 5-line summary or keywords.
- It had no memory of past projects, so recipes could repeat.
- Variety wasn't enforced. The day story could use 8 white flashes, and the same move could follow itself.
- Only 4 looks existed.
- There was no originality self-critique.

**Added:**
- `scripts/creative_engine.py` with the menus as data: 13 stories, 19 camera moves, 13 cuts, 12 transitions, 15 VFX, 7 sound identities and 8 surprises.
  - `propose`: 3 distinct directions, footage-aware.
  - `--exclude`: 3 new ones.
  - `pick` / `--blend`: logs the recipe.
  - `critique`: originality score, with hard rules capping it at 7.
- `grading.py`: 12 new look recipes, all ffmpeg-validated, including a warm-to-cool arc.
- `build_edit.py`:
  - `--direction`: sets the engine, look, film texture and transition palette;
  - new transitions: glitch, shutter flash, crossfade through a colour;
  - `enforce_transitions()`: ≤ 3 per type, never 3 in a row, a gap-free timeline, and a plain cut once the palette is used up.
- `production_pack.py`:
  - `camera_plan.json`: ≥ 6 moves, no back-to-back repeats, face-safe moves on faces, speed, framing, why and tool for each shot;
  - the direction shown in the production doc;
  - camera-variety and originality checks in QA.
- `story_director.py --camera-plan`: the planned moves go into prompts (face-safe only for people).
- `state/recipe_log.json` (starts empty).
- `selftest.py`: a new section 9.

**Fixed during testing:**
- The three looks were too similar. Directions now use different look families.
- Cuts were random. They now fit the story's energy.
- A surprise could duplicate another direction's story.
- Transitions, light arcs and VFX repeated across directions.
- The variety pass gave up when the palette was exhausted. It now falls back to plain cuts.
- The critique said "deliver" despite a broken rule.
- A 5-photo gallery got **zero** directions silently. Minimums are now realistic, and weak fits are labelled STRETCH with a fix.

## 2026-12-02 (b): Look enhancement + animated part
**Audit:**
- The "ANIMATED PART" depended on a LOOK ENHANCEMENT section and a Character Bible, and neither existed.
- Stills could be animated without any approval.
- There was no consent per person and no enhancement levels.
- Prompts with people used generic identity text, not the required verbatim positive and negative blocks.
- The hook and drop camera moves ("quick push-in toward the face", "energetic handheld") contradicted "no fast zooms near faces".
- There was no seed handling, no clip chaining, no frame-by-frame gate and no animation log.

**Added:**
- `scripts/animation_guard.py`:
  - the verbatim positive and negative blocks;
  - enhancement levels `none` / `natural` / `polished`, which never reshape anyone;
  - flattering camera moves;
  - a Character Bible with neutral labels, so names never go into prompts;
  - consent, approval and identification checks;
  - the quality gate: approved still vs start, middle and end frames, plus face count, skin-chroma drift and flicker flags, and a 1–10 score;
  - the 9 or more / 3 attempts / still-fallback rule;
  - last-frame chaining.
- `story_director.py`:
  - new commands `bible-init`, `approve`, `gate`, `score` and `lastframe`;
  - `write` blocks unapproved, unconsented or unidentified people, uploads the **approved** still, marks the test clip to run first and starts `animation_log.json`;
  - `--seed-lock` routes people to `magi_2`, the one model here with a seed;
  - `merge` only accepts clips that passed the gate, and uses their best frame;
  - the prompt limit is now 1,500 characters, because of the mandatory blocks.
- `production_pack.py`: blocked shots and their reasons, plus an animated-shots log (model, seed, level, attempts, score, status, full prompts) in the
  licensing and credits sheet.
- `selftest.py`: a new section 8 covering consent, approval and identification blocks, the verbatim blocks, no names in prompts, the
  enhancement-consistency line, flattering camera moves, seeds only where supported, gate decisions, the gate sheet and the last frame.

**Known limits:**
- The face detector can raise false flags (a turtle shell read as a face). Flags support Claude's visual score; they don't replace it.
- Seedance, Hailuo and Cinema Studio have no seed in the catalog, so their consistency relies on the same still, the same block and chaining.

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
