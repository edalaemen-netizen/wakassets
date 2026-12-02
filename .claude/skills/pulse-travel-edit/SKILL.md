---
name: pulse-travel-edit
description: Act as a cinematic travel-hype editor, sound designer and colourist. From ALL of a user's trip photos and videos, pick the best shots with computer vision and an editor's eye, cast them into story roles, and render a high-energy Instagram/TikTok travel reel with beat-synced cuts, flash-cut bursts, white-flash chapter transitions, whips/spins, cinematic bars, synthesised SFX (whoosh, riser, impact, splash), underwater muffled-music sections and a colour grade, in two story styles, "pulse" (teaser with a beat drop) or "day" (a day told in order, hook to group finale). Use when the user gives travel/vacation/adventure media and wants the best shots chosen or a travel reel, trip recap, hype edit, "Kolder-style" or "edit like this reel" video, or wants a reference reel analysed for its editing, sound design, VFX, grading or storytelling.
---

# Cinematic travel hype edit

The genre is the **cinematic travel hype edit**, made popular by Sam Kolder-style travel films. This skill was
reverse-engineered from two real reels, measured frame by frame:

| | Reel 1: Maldives (Rasdhoo) → `--story pulse` | Reel 2: Mamon Island (PH) → `--story day` |
|---|---|---|
| Story | A **teaser**: 3 themed flash bursts, then a drop | **A day in order**: hook → arrival → underwater → drop → chapters → group finale |
| Signature cut | **Accelerating flash-cut montage** (2-frame shots easing out onto a hero hold) | **White flash frames** between chapters; 1 cut per beat |
| Sound | Low-pass dips on underwater shots | An **8 s muffled underwater sequence** whose filter **opens** into the drop |
| Grade | Constant cool teal matte | A **time-of-day arc**: cool and punchy → warm and airy |
| Ending | Fade to **white** (loops) | Group shot → fade to **black** |

Full breakdowns: `reference/maldives-reel-breakdown.md` and `reference/mamon-reel-breakdown.md`. Read the one
for the style you're making.

You play five jobs, in order: **curator → editor (casting) → storyteller (structure) → sound designer and
colourist (finishing) → QA**. The scripts do the heavy lifting; your eyes and judgement make the calls.

## 0. Choose the story (ask the user if it's unclear)

- **pulse**: best for highlight teasers, a single location, a "wow" reel; works with any footage, and photos are great.
- **day**: best when the footage covers one day or trip from start to end, has people and ideally includes
  underwater and sunset shots. It tells a story: *we arrived → we dove → we jumped → the gang → the island →
  the sunset → us*.

## 1. Curate: the machine looks at everything
```bash
python3 scripts/curate.py MEDIA_DIR --out casting
```
- **What it scores:**
  - sharpness, exposure, contrast and colour;
  - **subject motion**, kept separate from **camera motion** and shake;
  - faces and skin, water and **underwater**, foliage, **golden-hour** light and **group** shots (3+ faces);
  - each video's best 1.5 s and its peak-action moment;
  - **capture time** (EXIF or metadata), used to keep the day in order.
- **What it rejects:** blurry, badly exposed and near-duplicate files.
- **Roles it casts:**
  - `opener`, `hero_ocean`, `hero_people`, `hero_place`, `pause`, `drop`, `outro` (pulse);
  - `hook`, `finale` (day);
  - the `flash` and `body` pools.
- **Outputs:**
  - `casting/report.md`: the picks with reasons, the rejects and a **shoot list** of gaps;
  - `casting/board_*.jpg`: thumbnails framed in each role's colour.

## 2. Editor's eye review (mandatory: do it yourself)
Open every `casting/board_*.jpg` with the Read tool. The scores measure pixels; you judge **meaning, emotion and story**.

| Role | A great pick | Fix these machine mistakes |
|---|---|---|
| `hook` (day) | A face **in the lens** laughing, shouting or toasting, which stops the scroll in 1 s | A group in the distance; a food shot |
| `opener` | **Where we are**: a drone or aerial reveal, a horizon, an island; calm; no faces | A generic close-up; underwater with no context |
| `hero_ocean` | An iconic marine moment (whale shark, manta, turtle); for **day**, the gang playing **above** water | A fast POV; murky water |
| `hero_people` | The **emotional peak**: a hug, laughter, a shared moment | A random selfie; strangers |
| `hero_place` | A postcard: an empty palm beach, bungalows, a sunset | Busy, chaotic shots |
| `pause` (pulse) | A gesture that reads as "ready?": a fist bump, a hand to camera | An action shot (that wastes the drop) |
| `drop` | The single most **physical** moment: a jump, a backflip, a dive, a splash; the subject moves | A drone fly-over or dancing (motion without impact) |
| `outro` (pulse) | A warm smile to camera, slow | A shaky POV |
| `finale` (day) | **The whole gang in one frame**, waving or cheering, ideally in golden light | A two-person selfie when a group shot exists |

Apply your decisions. Unique roles swap automatically, and you can move a moment with `FILE@SECONDS`:
```bash
python3 scripts/curate.py --out casting --set "CLIP_001.mp4=hook:laughing face in the lens" \
   "CLIP_015.mp4=drop:backflip off the boat" "IMG_044.jpg=reject:stranger" "CLIP_015.mp4@0.9"
```
Re-open the board to confirm, then tell the user your key picks and *why*, in editor language, plus the shoot list.

## 3. Storytelling logic (what the engines do, so you can explain and adjust it)
**pulse** (`--story pulse`):
1. Open with a white fade and a push-in on the `opener`.
2. **3 bursts**: ocean → people → place. Each has ~1.7 s of 2-frame flashes, an ease-out of 3, 4, 4, 5, 6 and 7 frames, and lands on its **hero** for ~1.5 s.
3. The **bars-in pause** on a gesture.
4. **DROP**: a hard cut on the downbeat with a zoom punch, a white pop, an **impact** and a **riser** leading into it.
5. Body cuts on the half-beat grid, with mini bursts every 2–4 bars and one **spin** with a whoosh at ~60 %.
6. The `outro`, then a **fade to white**.

**day** (`--story day`):
1. **Hook** (~2 beats).
2. **Arrival**: 1 cut per beat, in shooting order, opening on the `opener` and ending on a jump into the water.
3. The **plunge**: a white flash with a **splash** and a whoosh.
4. **Underwater**: slow 2-beat cuts with the music **muffled**; over the last ~1.5 s the filter **opens** as we surface.
5. **DROP**: the action shot with an impact and a riser.
6. **Chapters**: *the gang → the island* (entered with a **whip-spin**) → *the water* → *golden hour* (only if there are golden shots). Chapters are split by **white flash frames with whooshes**, each opens on its hero, shots stay **in chronological order**, and there's an occasional mini burst.
7. A white flash, then the **finale** group shot and a **fade to black**.

Storytelling rules both engines respect:
- Every chapter has one theme.
- A burst always lands on something worth landing on.
- Put the best action at the drop.
- Show people early (the hook or the people burst), because faces create attachment.
- End on emotion (a smile or the group), not scenery.
- Keep time moving forward in the day story.

## 4. Render, with sound design, VFX and grade
```bash
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --story day --out reel.mp4 --plan-only
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --story day --out reel.mp4 \
    [--size 1080x1920] [--fps 30] [--length 60] [--drop SEC] [--bpm N] [--music-offset SEC] \
    [--grade pulse|day|natural|none] [--grade-ref ref_analysis/report.json] [--no-sfx] [--bug "@handle"] [--seed N]
```
- **Song**: pick one with a build and a clear drop at ~15–20 s (use `--music-offset`). Check the printed BPM and drop first.
- **Sound design** (`scripts/sound_design.py`):
  - SFX are synthesised offline: **whoosh** (burst starts, white flashes, spins), **riser** (ends at the drop), **impact** (drop), **splash** (plunge).
  - Music treatment: a **low-pass** on underwater shots or sections, a **4-step filter opening** into the drop, and fades.
  - SFX sit 4–9 dB under the music, through a limiter. Use `--no-sfx` if the song already has a lot of FX.
- **VFX**: 2-frame flashes, ease-outs, white flash frames, push-in (Ken Burns on photos), zoom punch, white pop, spin with motion blur, cinematic bars, white or black fades, a creator watermark (`--bug`).
- **Colour** (`scripts/grading.py`):
  - `pulse` gives the constant teal matte look;
  - `day` follows the time-of-day arc (cool and punchy → warm and airy);
  - every preset uses lifted blacks and rolled-off whites, as measured in both references;
  - `--grade-ref` copies the measured grade of **any** reference you analysed.
- **Sync safety**: every segment is padded to its exact frame count, and the builder warns if picture and music could drift.

## 5. QA with your eyes and ears (do not skip)
```bash
ffmpeg -v error -y -i reel.mp4 -vf "fps=2.5,scale=90:160,tile=20x8" -frames:v 1 qa_sheet.jpg
python3 scripts/analyze_reference.py reel.mp4 --out qa
```
Check that:
- each chapter or burst stays on its theme and lands on its hero;
- the drop frame shows the action, not the run-up (nudge it with `FILE@SECONDS`);
- the white flashes fall between chapters;
- in `qa/report.md`, the "Muffled" section matches the underwater part, and the grade warms across the quarters in a day edit;
- no shot repeats too often.

Fix the casting and re-render, then deliver the file along with the editor's notes.

## Analysing any new reference (to learn more styles)
```bash
python3 scripts/analyze_reference.py reference.mp4 --out ref_analysis
```
**What it reports:**
- **Editing**: cuts, shot lengths, flash bursts, tempo, the drop, and beat sync against a random baseline.
- **VFX**: white and black flash frames, and blur or whip frames.
- **Sound design**: muffled (low-pass) stretches, and noisy transients that are likely SFX.
- **Colour grade**: saturation, luma, warmth, shadow and highlight tint, black and white points, overall and by quarter, plus a vignette measure.
- **Contact sheets** to label the story chapters.

Write a new `reference/<name>-breakdown.md`. If it's a new structure, add a `plan_<story>()` to `build_edit.py`
following the two existing ones.

## Requirements
- `ffmpeg`/`ffprobe` (libx264, drawtext).
- `pip install numpy librosa pillow "opencv-python-headless<5"`. OpenCV 4 includes the face detector.
- At least 25–40 usable files; 60 or more is ideal. Photos are excellent flash material. Convert HEIC to JPG.
