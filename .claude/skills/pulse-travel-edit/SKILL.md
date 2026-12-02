---
name: pulse-travel-edit
description: A professional, creative cinematic travel-edit studio. Acts as creative director, editor, storyteller, sound designer and colourist. From ALL of a user's trip photos and videos it picks the best shots (computer vision plus an editor's eye), pitches ORIGINAL story concepts tailored to that footage (colour journey, rewind, countdown, film roll, one-take, the crew, plus pulse and day), and renders an Instagram/TikTok reel with beat-synced cuts, flash bursts, speed ramps, reverse/stutter/freeze devices, match cuts by motion or colour, white flashes, light leaks, film texture, kinetic text, synthesised SFX (whoosh, riser, impact, splash, swell, click, heartbeat, tape-stop, rewind), J-cut natural sound, a -14 LUFS master and a colour grade. Reference reels are treated as inspiration, never templates. Also writes the full screenplay and, with Higgsfield, turns photos into realistic identity-preserving video (detailed prompts: subject, skin, motion, light, camera from EXIF, 1080p) and upscales low-res media, always with a cost estimate and the user's consent. Includes delivery QC and a self-test. Use for travel/vacation/adventure reels, trip recaps, hype edits, "make something creative from my trip", "edit like this reel" (learn from it, don't copy it), choosing the best shots, or analysing a reference reel's editing, sound, VFX, grading or storytelling.
---

# Cinematic travel hype studio

**The genre:** the *cinematic travel hype edit*, made popular by Sam Kolder-style films. This skill is built on two
reference reels measured frame by frame and on a researched professional playbook:

**Creativity first.** References that users share are **inspiration, never templates**. Learn the craft from them,
then pitch an *original* idea for each trip. Read `reference/creative-bible.md` before choosing a concept.

| File | What's in it |
|---|---|
| `reference/creative-bible.md` | **Read this first.** The creative process, the concept library, the vocabulary for inventing new concepts, taste rules and an originality check |
| `reference/ai-generation-guide.md` | Photos to realistic video and upscaling with Higgsfield: rules, prompt anatomy, model choice, the exact MCP run, consent |
| `reference/pro-playbook.md` | Story, shot selection, cutting, transitions and VFX, sound design, colour, export, QC, with sources |
| `reference/maldives-reel-breakdown.md` | Reel 1 → `--story pulse`: flash-burst teaser, a drop, a white bookend |
| `reference/mamon-reel-breakdown.md` | Reel 2 → `--story day`: a day in order, an underwater muffle that opens, white-flash chapters, a time-of-day grade, a group finale |

You play five jobs in order: **curator → editor (casting review) → storyteller → finisher (sound, VFX, colour)
→ QC**. The scripts do the heavy lifting; your eyes and judgement make the decisions.

## 0. Brief (ask only what you can't infer)
- **Concept:** don't decide yet. Let the footage speak in step 2b. If the user shared a reference reel, learn its
  craft with `analyze_reference.py`, but pitch something original.
- **Song** with a clear build and drop. Optional: the hook text, a location title and the creator handle.
- **Length:** 30–60 s. Go shorter when the footage is thin (the playbook covers the trade-offs).

## 1. Curate: the machine looks at everything
```bash
python3 scripts/curate.py MEDIA_DIR --out casting
```
**What it measures:**
- **Picture quality:** sharpness, exposure, contrast and colour.
- **Movement:** subject motion, kept separate from camera motion, plus shake and the main **motion direction** (used for match cuts).
- **Content:** faces, skin, water, underwater, foliage, golden-hour light and groups.
- **Horizon tilt**, frame rate (≥47 fps clips are tagged `slowmo`) and real sound events in the clip (`natsound`).
- **Capture time** (EXIF or metadata), so the day story stays in order.

**Rejects:** blurry, badly exposed, near-duplicate and weak crooked-horizon shots.

**Roles it casts:** `opener`, `hero_ocean`, `hero_people`, `hero_place`, `pause`, `drop`, `outro`, `hook`, `finale`, plus the `flash`, `body` and `reserve` pools.

**Outputs:** `casting/report.md` (picks with reasons, rejects and a shoot list) and `casting/board_*.jpg`.

## 2. Editor's eye review (mandatory: you do it)
Open every board with the Read tool. The scores measure pixels; you judge **meaning, emotion and story**.

| Role | A great pick | Fix these machine mistakes |
|---|---|---|
| `hook` | A face **in the lens**: laughing, shouting, toasting | A distant group; food |
| `opener` | *Where we are*: a drone or aerial reveal, a horizon; calm; no faces | A generic close-up; underwater with no context |
| `hero_ocean` | An iconic marine moment (pulse), or the gang playing above water (day) | A fast POV; murky water |
| `hero_people` | The **emotional peak**: a hug, laughter | A random selfie; strangers |
| `hero_place` | A postcard: an empty palm beach, bungalows | Busy, chaotic shots |
| `pause` | A gesture that reads as "ready?": a fist bump, a hand to camera | An action shot (that wastes the drop) |
| `drop` | The single most **physical** moment: a jump, a backflip, a splash | A drone fly-over or dancing |
| `outro` / `finale` | A warm smile / **the whole gang in one frame** | A shaky POV; a two-person selfie |

Apply your decisions (unique roles swap automatically; `FILE@SECONDS` moves a clip's best moment):
```bash
python3 scripts/curate.py --out casting --set "CLIP_001.mp4=hook:laughing face in the lens" \
   "CLIP_015.mp4=drop:backflip off the boat" "IMG_044.jpg=reject:stranger" "CLIP_015.mp4@0.9"
```
Re-open the board to confirm. Then tell the user your key picks and *why*, plus the shoot list.

## 2b. Creative director: pitch an original concept (do this before rendering)
```bash
python3 scripts/concept_pitch.py casting/casting.json --place "Mamon Island" --music song.mp3
```
It scores every concept against the footage (colour bands, photo count, time span, moving-camera clips, faces, cast
characters...) and writes `casting/pitch.md` with the **top 3 pitches**. Each pitch has a logline, why it fits, original hook
lines, a signature move, a sound motif, the grade, creative twists and the exact command. Original concepts get a small edge
over the two reference-derived engines.

**Your job:**
1. Find the trip's **one sentence** ("strangers became family", "every colour of the island").
2. Choose or adapt the concept that serves it, or invent a new one (`creative-bible.md` explains how).
3. Present the 2–3 pitches to the user in a few lines each, with your recommendation, and let them choose.

| `--concept` | Idea | Signature |
|---|---|---|
| `colour` | The trip through the colour wheel | Rainbow palette-sweep hook, colour-gradient match cuts, colour-name chapters |
| `rewind` | Open on the ending, rewind the day, live it forward, full circle | Reverse stutter montage, newest to oldest; tape-stop and rewind SFX |
| `countdown` | 10 → 1; the drop is #1 | Giant accelerating numerals, a heartbeat intro |
| `filmroll` | A 35 mm roll of stills burns out into living footage on the drop | Film rails, frame counter, a shutter click on every beat |
| `onetake` | One continuous camera move | Direction-locked match on action; whip-spins to turn |
| `characters` | Meet the crew | Freeze-frame name cards (cast `FILE=char:NAME` in review) |
| `pulse`, `day` | The engines learned from the two reference reels | See section 3 |

## 2c. Screenplay + AI generation (when photos should move, or media is low-res)
```bash
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --concept X --out reel.mp4 --plan-only
python3 scripts/story_director.py draft --casting casting/casting.json --plan reel.plan.json --out story
#   -> Claude opens EVERY listed photo and fills story/vision_notes.json (subject, wardrobe, action, people count,
#      setting, mood, motion, keep). Describe only what is visible; never invent people or events.
python3 scripts/story_director.py write --casting casting/casting.json --plan reel.plan.json --notes story/vision_notes.json \
   --out story --concept X --place "Mamon Island" --sentence "strangers became family" [--premium] [--bridges]
```
**Outputs:**
- `story/screenplay.md`: the one sentence, acts with time, cuts, sound and text, key shots, AI shots, upscales, post caption and hashtags, and an AI disclosure note.
- `story/prompts.md`: every generation prompt.
- `story/generation_plan.json`: the requests, upscales, models and uploads.

Only photos the **plan** holds (a role, or 0.8 s or more on screen) get animated. A film-roll's stills stay still.

**Then run Higgsfield exactly as in `reference/ai-generation-guide.md`:**
1. `models_explore get` → `media_upload` + curl PUT + `media_confirm` → `story_director.py fill`.
2. `estimate_video_cost` → **show the cost and wait for the user's yes**.
3. `generate_video_batch` → `jobs_wait` → download the results.
4. `story_director.py merge`, which adds the generated clips to the casting with their photo's role.
5. Re-plan, render, QC, and check each generated clip's frame (faces and hands) before delivery.

**Never spend credits without explicit consent. Never present generated footage as real without saying so.**

## 3. Story engines (know them so you can explain and steer)
**pulse:**
1. White fade-in on the opener.
2. **3 themed bursts** (ocean → people → place). Each has 2-frame flashes with one RGB-split glitch, eases out over 3, 4, 4, 5, 6 and 7 frames, and lands on its hero.
3. Bars-in pause.
4. **The gap**: half a beat of silence.
5. **DROP**: punch, shake and white pop, with a riser into an impact.
6. Body on the beat grid, with mini bursts, speed ramps, zoom-throughs and one spin.
7. Outro, then a fade to white.

**day:**
1. **Hook**.
2. **Arrival** in shooting order, ending on a jump into the water.
3. **Plunge**: a white flash with a splash and a reverse swell.
4. **Underwater**: slow cuts with the music muffled; the filter **opens** into the drop.
5. **DROP**.
6. **Chapters**: the gang → the island (entered with a whip-spin) → the water → golden hour (entered with a light leak; only if there are 6 or more golden shots). Chapters are split by white flashes with whooshes.
7. White flash, then the **finale** group shot and a fade to black.

**Rules both engines follow:**
- A burst always lands on a hero.
- One theme per chapter.
- The best action goes at the drop.
- Faces appear early.
- End on emotion.
- Time moves forward.
- Flashier effects are used sparingly: the playbook says restraint beats stacking.

## 4. Render
```bash
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --concept colour --out reel.mp4 --plan-only
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --concept colour --out reel.mp4 \
   [--concept pulse|day|colour|rewind|countdown|filmroll|onetake|characters] [--count 7] [--no-labels] \
   [--hook-text "A whole day with strangers from around the world"] [--title "Mamon Island"] [--bug "@handle"] \
   [--grade pulse|day|teal-orange|natural|none] [--grade-ref ref/report.json] [--film] \
   [--natsound] [--match-cuts] [--simple] [--no-sfx] [--no-gap] \
   [--size 1080x1920] [--fps 30] [--length 60] [--drop SEC] [--bpm N] [--music-offset SEC] [--seed N]
```
Always run `--plan-only` first. Check the BPM, the drop time and `reel.plan.json`: roles, effects and SFX times.

| Area | What you get | Flags |
|---|---|---|
| **Cutting** | Beat and half-beat grid (~80 % sync, like both references); flash bursts with ease-out; **speed ramps** (2.5× into a 0.5× slow-motion peak on the beat, preferring `slowmo` clips); **match on action** (movement keeps flowing the same way across cuts) | `--match-cuts`, `--simple` |
| **VFX** | Push-in/Ken Burns, zoom punch, decaying **shake**, white pop, **zoom-through**, whip-spin with motion blur, **RGB split**, cinematic bars, **white flash frames**, warm **light leak**, white or black fades; storytelling devices **reverse**, **stutter** (8 fps), **freeze-frame**, **mono**, **dim**, **postcard** frame, **film-roll** rails | built in, used by concepts |
| **Film texture** | Halation glow on highlights, grain, vignette | `--film` |
| **Text** | Kinetic **hook text** (first ~2.8 s) and a spaced **location title**, inside the Reels safe zone (centred 1080×1420), Inter ExtraBold | `--hook-text`, `--title`, `--font` |
| **Sound design** | Whoosh (peaks on the cut), **riser → impact** at the drop, splash, **reverse swell** into white flashes and leaks, **shutter click** on photo bursts, **the gap** before the drop, underwater **muffle** and filter opening, **J-cut natural sound** (real laughs and splashes lead their picture by 0.25 s, ducked 12 dB; the hook and finale at −4 dB), a limiter, a **−14 LUFS / −1 dBTP master** | `--natsound`, `--no-sfx`, `--no-gap` |
| **Colour** | `pulse` (teal matte), `day` (time-of-day arc), `teal-orange` (skin-safe), `natural`, or a copy of any analysed reference | `--grade`, `--grade-ref` |
| **Delivery** | H.264 High, CRF 18 capped at 16 Mbps, AAC 48 kHz 192 kbps, frame-exact segments (no drift), gap-free timeline check | built in |

## 5. QC before delivery (do not skip)
```bash
python3 scripts/qc_check.py reel.mp4 --plan reel.plan.json --out qc_report.md
ffmpeg -v error -y -i reel.mp4 -vf "fps=2.5,scale=90:160,tile=20x8" -frames:v 1 qa_sheet.jpg   # then Read it
```
`qc_check.py` checks:
- format, bitrate, picture and audio sync, loudness and true peak;
- unintended black or frozen frames, the first frame, hook pace, a face in the hook and cut rate per quarter;
- shot reuse, back-to-back repeats and timeline gaps.

Exit code 1 means not deliverable. On the contact sheet, check by eye that:
- the bursts land on heroes;
- the drop frame shows the action;
- the white flashes fall between chapters;
- skin looks natural.

## 6. After changing any script
```bash
python3 scripts/selftest.py      # ~670 checks, null outputs only, no rendering; exit 0 = all good
```
It validates every grade, effect and effect stack (a filter chain that would hang a render counts as a failure), every
text style, the full sound graph with all 9 SFX (and that the master lands at −14 LUFS / −1 dBTP), and **all 8
concepts** across seeds and options on a synthetic casting:
- the timeline is gap-free and the exact length;
- the key roles are placed;
- the drop lands on the beat;
- no negative source times;
- every SFX and text sits inside the timeline, and only known effects are used;
- concept-specific checks: countdown numerals 10→1, a name card per character, the rewind montage runs newest → oldest.

## Learning a new style
```bash
python3 scripts/analyze_reference.py reference.mp4 --out ref_analysis
```
It reports cuts and bursts, tempo and drop, beat sync, flash frames, whips, muffled stretches, likely SFX hits, the
colour grade by quarter, and contact sheets. Write `reference/<name>-breakdown.md`: what can we *learn* from it?
Then turn the lesson into something new. Add or extend a concept in `scripts/concepts.py` (`creative-bible.md` explains
how), and add its expected roles to `selftest.py`. Never ship a clone of the reference.

## Requirements
- `ffmpeg`/`ffprobe` (libx264, drawtext, loudnorm, ebur128).
- `pip install numpy librosa pillow "opencv-python-headless<5"`. OpenCV 4 includes the face detector.
- At least 25–40 usable files; 60 or more is ideal. Shoot wide, medium and close of each moment, film the action in 60 fps for ramps, and record real sound. Convert HEIC to JPG.
