# Changelog

## 2026-12-02 (f): Depth maps
- `scripts/depth_map.py`: Depth Anything V2 Small (Apache-2.0) writes the `depth/<stem>_depth.png` files the Blender parallax scripts expect; refuses the non-commercial Base/Large weights.
- Tested on CPU with the 5 test photos (face, turtle, painted plate separate cleanly). Needs the Hugging Face hosts allowed in the sandbox.

## 2026-12-02 (e): Blender motion references for Higgsfield
**Audit:**
- Generated shots were steered by text only, so the camera and subject movement was left to the model's guess.
- Higgsfield has motion-transfer routes (Kling 3.0 Motion Control, Genjutsu motion control and object replace, Seedance omni-reference with a video reference), and the skill used none of them.

**Added:**
- **`motion_reference.py`:**
  - builds a grey clay blockout in Blender for any person or object proxy;
  - 13 person actions (forward-kinematics mannequin, planted feet, joint limits), 5 object actions, 22 camera moves;
  - writes a Blender script per shot that keys every frame, renders 720p (Workbench, no textures) and checks itself;
  - picks the Higgsfield route, builds the request and the prompt, and checks the result's camera motion against the blockout.
- **Checks before any upload:** subject in frame on every frame, planted feet, joint limits, plausible speeds, face-safe slow camera for people, duration 4–30 s.
- **Same guard as every animation:** consent, approval, identification, labels instead of names, verbatim positive/negative blocks.
- **`production_pack.py`:** `motion_refs/` folder, a MOTION-REF prompt first on each card (text prompts stay as fallback), a QA row.
- **`selftest.py`:** section 11.

**Fixed during testing:**
- A fixed camera lost a walking person; a diver was lost under the opaque water; a camera sank with a dive or bobbed with a jump.
- A lying person and a boat were unreadable from eye level (now a high angle for horizontal shapes).
- Top-down photos got an eye-level blockout (now elevation 70° from the vision note).
- The roll direction of the Dutch tilt was inverted.
- Two people were placed the wrong way round for some camera angles.
- A person proxy with no approved still was not blocked.

**Known limits:**
- Blender is run on the user's PC; here it was checked with the pip `bpy` module (stills and one 4 s clip).
- The Higgsfield routes were checked with `models_explore` only. No generation has run, so how well each model follows a grey blockout is unverified until the first approved test clip.

## 2026-12-02 (d): Editing, VFX + SFX, prompt generation
**Audit:**
- The skill had a shot list but no section structure, no shot size, purpose, music cue or colour column.
- Pacing was unenforced: 0.24 s cuts, no breath section, repeated framing.
- There were no title or subtitle specs, no Premiere or generic sheet, no versions or reframing, and no voiceover or ducking.
- VFX were only the engine effects, with no catalogue, intensities, fallbacks or rules.
- SFX had no timecoded cues, no foley, UI or text sounds, and no mix check.
- Prompts covered only Higgsfield image-to-video: no image template, no safe/bold variants, no adaptation per tool, no fix list, no lint.

**Added:**
- **`editing.py`:**
  - music sections with energy-based builds and breaks;
  - shot size;
  - focus point and reframing;
  - the pacing report;
  - platform title and subtitle specs;
  - the teaser plan.
- **`build_edit.py`:**
  - the energy curve is saved in the plan;
  - hype cuts are at least 0.3 s, and the last cut absorbs any sliver;
  - `breath_pass`: 2–5 s holds that never outlast their source (photos get a Ken Burns move);
  - `variety_pass`: no repeated framing or direction;
  - a check that reports any segment longer than its clip;
  - `--voiceover`, `--voiceover-at`, `--duck-db`.
- **`sound_design.py`:** ducking (clamped to 4–8 dB), voiceover mixed first, speech detection.
- **`vfx_sfx.py`:** the 33-effect catalogue with rule enforcement, the timecoded SFX cue map, the mix check.
- **`prompt_cards.py`:** image and video templates, consistency and realism blocks, the verbatim negative, SAFE/BOLD variants, notes for 6 tools,
  fix lists, vague-word lint, the master prompt sheet.
- **`production_pack.py`:**
  - new files: `edit_plan.md/.csv`, `titles_subtitles.md`, `build_premiere.md`, `build_any_editor.md`, `versions.md`, `vfx_plan.md`,
    `sfx_cues.md/.csv`, `prompt_cards.md`, `master_prompt_sheet.md`;
  - new QA rows: pacing, VFX rules, prompt lint.
- **`selftest.py`:** section 10.

**Fixed during testing:**
- A breath hold used a 0.4 s clip for 3.2 s and would have frozen.
- Breath holds came out under 2 s.
- Slivers before the drop and chapter ends.
- The breath timings in the documents didn't match the engine.
- "Consecutive" was counted across bursts.
- 0 Blender scripts were written while the VFX plan called for parallax.
- SAFE prompts used a fast whip pan.
- An "eye-level" angle on a top-down photo.
- A skin realism block on scene shots.
- A truncated consistency block.
- Invented camera data.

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
