---
name: pulse-travel-edit
description: Act as a cinematic travel-hype editor. From ALL of a user's trip photos and videos, pick the best shots with computer vision and an editor's eye, cast them into roles (opener, hero holds, pause, drop, outro, flash bursts) and render a "Pulse edit", the high-energy Instagram/TikTok reel style with 2-frame flash-cut bursts that ease out onto hero shots, a hard cut on the beat drop, beat-synced cuts, cinematic bars, a spin transition, an underwater audio dip and white-fade bookends. Use when the user gives a pile of travel/vacation/adventure media and wants the best shots chosen or a travel reel, trip recap, hype edit, "Kolder-style" or "edit like this reel" video made, or wants a reference reel analysed.
---

# Pulse travel edit: the curator, the editor and the renderer

**What this style is called:** a *cinematic travel hype edit*, the genre made popular by Sam Kolder-style
travel films. Its signature move is the **accelerating flash-cut montage**: bursts of 2-frame shots that
slow down (ease out) and land on a "hero" hold. This skill calls the recipe a **Pulse edit**.
The full measured breakdown of the reference reel (Maldives, Rasdhoo) is in `reference/maldives-reel-breakdown.md`.

You play three jobs, in order: **curator** (find the best media), **editor** (cast it with taste) and
**finisher** (render, then QA it with your own eyes). Never skip the editor's review: the scores are a
first draft, and your vision makes the final call.

## The recipe the edit follows (measured from the reference, 123 BPM)

| Section | Rule | Casting role |
|---|---|---|
| Open (~1.3 s) | Fade from **white**, slow push-in on an establishing shot | `opener` |
| 3 Pulse bursts | One theme each: **ocean → people → place**. About 1.7 s of **2-frame flashes**, an ease-out of 3, 4, 4, 5, 6 and 7 frames, then a **~1.5 s hero hold** | `flash` pool, then `hero_ocean`, `hero_people`, `hero_place` |
| Bars-in pause (~1 s) | Black cinema bars snap in on an intimate gesture shot; the music thins out | `pause` |
| **DROP** | A hard cut **on the downbeat** to peak action, with a zoom punch and a white pop | `drop` (cut at its peak-motion moment) |
| Body | Cuts on the half-beat grid, mostly 1 beat; a mini flash burst every 2–4 bars; one spin transition at ~60 %; a low-pass audio dip on underwater shots | `body` pool (+ `flash`) |
| Outro | A face-to-camera character moment, the music fades, a **fade to white** (it loops) | `outro` |
| Look | Teal water, warm skin, a slight contrast lift; no on-screen text | automatic grade |

## Workflow

### 1. Curate: let the machine look at everything
```bash
python3 scripts/curate.py MEDIA_DIR --out casting
```
- It accepts every photo and video in the folder, including sub-folders (convert HEIC to JPG first).
- For each file it measures:
  - **sharpness**, **exposure** (blown or crushed), **contrast** and **colour richness**;
  - **subject motion**, kept separate from **camera motion** (pans, drone, POV) and **shake**;
  - **faces**, **skin**, **water**, **foliage**, and an **underwater** signature (blue cast with no white sky or sand).
- It finds each video's **best 1.5 s moment** and its **peak-action moment**.
- It **rejects** blurry, badly exposed and near-duplicate files, keeping the better twin.
- It **casts** every file into a role and explains each choice.
- Outputs:
  - `casting/report.md`: the picks, the reasons, the rejects and the gaps (a shoot list);
  - `casting/board_*.jpg`: thumbnails framed in each role's colour;
  - `casting/casting.json`.

### 2. Editor's eye review (mandatory, do it yourself)
Open **every** `casting/board_*.jpg` with the Read tool and judge them like a pro travel editor.
The scores can't see meaning. You can. Check each key role against this rubric:

| Role | What a great pick looks like | Common machine mistakes to fix |
|---|---|---|
| `opener` | A sense of place at a glance: an aerial or drone reveal, a horizon, an island from the sky; calm; no faces | A pretty but generic close-up; an underwater shot that says nothing about *where* |
| `hero_ocean` | An iconic marine moment: a whale shark, a manta, a turtle, a reef wide shot; calm camera; a moving video beats a still | A POV with fast camera travel; murky water |
| `hero_people` | The **emotional peak**: a hug, laughter, a shared moment; readable faces | A random selfie; strangers |
| `hero_place` | A postcard: palm canopy, a colourful street, bungalows, a sunset | Busy, chaotic or oversaturated art |
| `pause` | A **gesture** that reads as "ready?": a fist bump, a hand to camera, a look back, a deep breath; fairly still | An action shot (that wastes the drop) |
| `drop` | The single most **physical** moment: a jump, a dive, a splash, a flip, a fast pass-by; the subject moves, not just the camera | A drone fly-over (camera motion only); blur that hides the action |
| `outro` | A warm face to camera, or a smile; a slower shot | A shaky POV; the back of a head |
| flash/body | Variety of subject, colour and scale; motion inside the frame | Many near-identical frames from one moment |

Apply your decisions (unique roles swap automatically; the old holder goes back to a pool):
```bash
python3 scripts/curate.py --out casting --set \
  "VID_001.mp4=opener:aerial reveal of the island through cloud" \
  "VID_006.mp4=pause:fist bump reads as 'ready?'" \
  "IMG_044.jpg=reject:a stranger's face" \
  "VID_007.mp4@1.1"            # move the best/peak moment to 1.1 s
```
Re-open the regenerated board to confirm. Tell the user your key picks and *why*, in editor language,
plus anything from the "Gaps / shoot list" section.

### 3. Render from the casting
```bash
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --out reel.mp4 --plan-only
python3 scripts/build_edit.py --casting casting/casting.json --music song.mp3 --out reel.mp4 \
    [--size 1080x1920] [--fps 30] [--length 60] [--seed 2] [--no-grade] [--drop SEC] [--bpm N] [--music-offset SEC]
```
- **Song:** pick one with a clear build and drop. Use `--music-offset` so the drop lands at about 15–20 s. Check the printed BPM and drop time first; correct them with `--drop` or `--bpm` if needed.
- **Placement:** each role goes in its slot. The drop cuts at its peak-motion moment, and holds and body shots start at their best moment. Photos get a slow Ken Burns zoom, except in flashes.
- **Bursts stay on theme:** the ocean burst takes underwater shots first, the people burst takes faces, the place burst takes land without people.
- **Plan file:** `reel.plan.json` lists every segment (time, frames, role, effect, source, start point).

### 4. QA with your eyes
```bash
ffmpeg -v error -y -t 20 -i reel.mp4 -vf "fps=5,scale=96:170,tile=14x7" -frames:v 1 qa_intro.jpg
python3 scripts/analyze_reference.py reel.mp4 --out qa      # bursts, drop, beat sync
```
Read the sheet and check:
- each burst stays on one theme and lands on its hero;
- the bars appear just before the drop;
- the drop frame shows the action and not the run-up (otherwise nudge it with `FILE@SECONDS`);
- no shot appears too often.

Fix what's wrong in the casting, re-render, then deliver.

## Analysing a new reference reel
```bash
python3 scripts/analyze_reference.py reference.mp4 --out ref_analysis
```
This reports cuts per second, shot lengths, flash bursts, tempo, the drop, and beat sync compared with a random baseline, plus contact sheets.
Label the burst themes and transitions from the sheets, then adapt the recipe or the constants in `build_edit.py`.

## Requirements
- `ffmpeg`/`ffprobe` (libx264, drawtext).
- `pip install numpy librosa "opencv-python-headless<5"`. OpenCV 4 includes the face detector.
- At least 25–40 usable files for varied bursts; 60 or more is ideal. Photos are excellent flash material.

## Pro notes
- The machine is reliable on technical quality and motion; **meaning and emotion are your job** in step 2.
- One best shot belongs at the drop. Don't spend the second-best action shot on the pause or the opener.
- If a theme is thin (the report says so), the burst borrows from other themes. Tell the user what to shoot.
- When hand-editing in CapCut or Premiere, use the same numbers: 2-frame flashes, an ease-out of 3, 4, 4, 5, 6 and 7 frames, a 1.5 s hold, bars before the drop, a cut on the downbeat, a low-pass underwater and white in and out.
