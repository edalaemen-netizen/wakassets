---
name: pulse-travel-edit
description: Edit travel, adventure or vlog footage into a "Pulse edit", the high-energy Instagram/TikTok reel style with 2-frame flash-cut bursts that ease out onto hero shots, a long build, a hard cut on the beat drop, beat-synced body cuts, cinematic bars, spin transitions, an underwater audio dip and white-fade bookends. Use when the user wants a travel reel, trip recap, hype edit, "Kolder-style" or "edit like this reel" video from their clips and a song, or wants a reference reel analysed for its cuts, beats and structure.
---

# Pulse travel edit

**What this style is called:** a *cinematic travel hype edit*, the genre made popular by Sam Kolder-style
travel films. Its signature move is the **accelerating flash-cut montage**: bursts of 2-frame shots that
slow down (ease out) and land on a "hero" hold. This skill calls the whole recipe a **Pulse edit**.

It was reverse-engineered from a 62 s Maldives reel (Rasdhoo: "Maldives is just for resorts? Hell nah").
The full measured breakdown is in `reference/maldives-reel-breakdown.md`; read it before planning a
custom edit.

## The recipe (measured from the reference, 123 BPM)

| # | Section | Rule |
|---|---|---|
| 1 | **Open** (~1.3 s) | Fade in from **white**, with a slow push-in on a wide/drone/establishing shot. Music is quiet. |
| 2 | **3 Pulse bursts** (before the drop) | Each burst has one theme: **ocean → people → place**. About 1.7 s of **2-frame flashes** (~20–27 shots), an **ease-out** of 6 cuts growing from 3 to about 8 frames, then a **hero hold of ~1.5 s**. |
| 3 | **Bars-in pause** (~1 s before the drop) | Cinematic black bars snap in, with an intimate or gesture shot (handshake, look to camera). The music thins out. |
| 4 | **DROP** | A hard cut **exactly on the downbeat** to an action shot (a jump, a dive, a splash), with a short zoom punch and a 2-frame brightness flash. |
| 5 | **Body** | Cuts on the half-beat grid, mostly 1 beat long (0.5 s), sometimes ½ or 2–3 beats. A **mini flash burst** (6–8 shots of 2 frames) every 2–4 bars. Mostly loose beat sync, not every cut. |
| 6 | **Sound follows the picture** | When the shot goes underwater, apply a **low-pass filter** (~500 Hz) to the music for that shot. |
| 7 | **One spin/whip transition** | About 60 % of the way through the body: the camera rolls with heavy motion blur. |
| 8 | **Outro** | A slower character shot (a smile to camera) while the music fades, then a **fade to white** that mirrors the opening so the reel loops. |
| 9 | **Look** | Saturated teal/cyan water, warm skin, a slight contrast lift. No on-screen text; the hook goes in the caption. |

## Workflow

1. **Gather inputs.** You need a folder of clips and a song. A good song has a clear build and drop; trim it with `--music-offset` so the drop lands at about 15–20 s. You need at least 25–40 clips for the flashes to look varied; with fewer, the same shots repeat.
2. **Tag the clips by filename prefix** so the bursts get the right themes:
   `ocean_`, `underwater_` (also adds the audio dip), `people_`, `place_`, `action_` (used for the drop and the body), `hero_` (used for holds, the open and the outro). Untagged clips are used anywhere.
   If the user hasn't tagged them, look at a frame of each clip (`ffmpeg -ss 1 -i clip -frames:v 1 x.jpg`), then rename or symlink the clips into a tagged folder.
3. **Plan first:**
   ```bash
   python3 scripts/build_edit.py --clips CLIPS --music song.mp3 --out edit.mp4 --plan-only
   ```
   Check the printed BPM and drop time. If the drop is wrong, pass `--drop SECONDS` (and `--bpm N` if the tempo is wrong).
4. **Render:**
   ```bash
   python3 scripts/build_edit.py --clips CLIPS --music song.mp3 --out edit.mp4 \
       [--size 1080x1920] [--fps 30] [--length 60] [--seed 2] [--no-grade]
   ```
   Change `--seed` for a different shuffle. `edit.plan.json` lists every segment (time, frames, effect, source clip).
5. **QA:** run the analyser on the result and compare it with the reference numbers (bursts found, drop time, half-beat sync of about 0.8):
   ```bash
   python3 scripts/analyze_reference.py edit.mp4 --out qa
   ```
   Then look at `qa/sheet_00.jpg` to check that the bursts land on the hero shots.

## Analysing a new reference reel
```bash
python3 scripts/analyze_reference.py reference.mp4 --out ref_analysis
```
This reports cuts per second, shot lengths, flash bursts (start, end, frames per flash), tempo, the drop, and cut/beat sync
compared with a random baseline, plus contact sheets. Read the sheets to label each burst's theme and the transitions, then
update the recipe table (or the constants in `build_edit.py`: `ease_out_frames`, the `pattern` list, the burst timing).

## Requirements
- `ffmpeg`/`ffprobe` with libx264 and drawtext.
- `pip install librosa` for beat and drop detection. Without it, pass `--bpm` and `--drop`.

## Tips for a pro result
- Shoot or choose **motion-rich** clips: the flashes read as energy only if each shot moves.
- Put your single best shot at the **drop**; name it `action_00_drop.mp4` and keep other `action_` clips few.
- For the bars pause, a **gesture** shot works best (a fist bump, a hand reaching to camera, a look over the shoulder).
- Keep the reel 45–60 s. The reference is 62 s, with a 3-act intro of about 18 s.
- When you hand-edit in CapCut or Premiere, the same rules apply: 2-frame flashes, ease out with 3, 4, 4, 5, 6, 7 frames, a 1.5 s hold, bars before the drop, cut on the downbeat, low-pass underwater, and white fade in and out.
