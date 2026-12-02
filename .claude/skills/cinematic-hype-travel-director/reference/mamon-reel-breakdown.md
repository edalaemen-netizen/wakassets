# Reference breakdown #2: "Amazing day under the sun in Mamon Island (PH) with the gang from around the world. Cheers"

Source: 57.3 s, 1276x718 (16:9 landscape), 25 fps. Measured with `scripts/analyze_reference.py`.
This is the **"day" story** (`build_edit.py --story day`). Reel #1 (Maldives) is the **"pulse" story**.

## Numbers

| Metric | Value | Compared with the Maldives reel |
|---|---|---|
| Tempo | 129 BPM (beat = 0.46 s) | 123 BPM |
| Cuts | 113 (~2 per second), median shot 0.40 s | more cuts and shorter shots in the Maldives reel |
| Flash bursts | only 3 mini bursts (5–7 shots of 2 frames) at 31, 37 and 45 s | 3 long intro bursts plus 3 mini bursts |
| Beat sync | 78 % of cuts on a half-beat (random baseline: 64 %) | 81 % |
| Drop | ~16.8–18.9 s | ~18.6 s |
| White flash frames | **8** (5.8, 20.0, 23.8, 33.4, 41.2, 44.4, 47.5, 53.8 s) + **black** at the end | 1 (the white ending) |
| Muffled music | **6.9–15.1 s** (~8 s): the whole underwater sequence | short dips |
| Brand watermark | a small creator logo at the middle right, ~60 % white | none |

## The story: a day in order

| Time | Chapter | What happens | Technique |
|---|---|---|---|
| 0–1.0 | **Hook** | A guy in a hat laughs straight into the lens | A cold open on a face: a person stops the scroll faster than a landscape |
| 1.0–5.2 | **Arrival** | Drone over the reef, white beach, boat, girls swimming, a backflip off the boat | One cut per beat, establishing shots |
| 5.2–6.0 | **The plunge** | A jump into the water → a **white flash frame** → underwater | Splash and white flash used as a door into another world |
| 6.0–16.0 | **Underwater** | Reef, freediving, scuba, swimming through a cave | **Slow cuts (1–2 s)**; the music is **low-pass filtered**, like hearing it underwater |
| 16.0–17.5 | **Surfacing** | The camera breaks the surface | The filter **opens**; noisy transients (splash/riser) |
| ~17–19 | **DROP** | Jumps and backflips off the boat into the sky | Full music, action on the downbeat |
| 20–26 | **The gang** | Selfies, hugs, laughter on the boat | White flashes as chapter dividers |
| 26–30 | **Travel** | Drone of the outrigger boat, sandbar, running on the beach | **Whip pan with motion blur** (29.3 s) into the palm grove |
| 30–37 | **The island** | Palms, beach, a shell, a guy laughing | |
| 34–38 | **The feast** | A boodle-fight seafood spread from above, a flash mini burst | Food shown top-down |
| 37–44 | **Water play** | A drone of the group running into the water, splashing | Whip, then a white flash |
| 44–52 | **Golden hour party** | Dancing on the boat, boats at sunset | Light and colour turn warm |
| 52–57 | **Finale** | Girl dancing in golden light, **white flash**, then the **whole gang waving** on the boat → **fade to black** | It ends on the group, which pays off the caption ("the gang") |

## Colour grade (measured)

| Quarter | Saturation | Luma | Warmth (R−B) | Whites (p95) |
|---|---|---|---|---|
| 0–14 s (underwater/morning) | **0.55** | 0.41 | **−0.19** (cool) | 0.73 |
| 14–29 s | 0.43 | 0.47 | −0.13 | 0.85 |
| 29–43 s | 0.36 | 0.50 | **+0.02** | 0.86 |
| 43–57 s (sunset) | **0.30** | **0.54** | −0.03 | **0.90** |

So the colour follows the time of day: **cool and saturated → neutral or warm, bright and airy**, with lifted blacks
(~0.14) the whole way through, a soft "sun-bleached film" look. `grading.py` reproduces this as the `day` preset,
interpolated across the edit.

Maldives for comparison: constant cool teal (R−B −0.14), saturation 0.47, lifted blacks 0.14 and rolled-off
whites 0.75: the `pulse` preset.

## Sound design (measured)

1. **Underwater muffle**: the high frequencies (>4 kHz) disappear for the whole underwater chapter.
2. **Filter opening**: the highs come back over ~1.5 s as the camera surfaces, right before the drop.
3. **Transients on transitions**: broadband hits at the plunge, at the surfacing and drop, and at the white flashes and whips.
4. **No voice-over**: music and SFX tell the story.

## What the skill learned from it
- A second story engine, `--story day`: hook → arrival → plunge → underwater → drop → chapters → finale.
- **White flash frames** (2 frames) with a whoosh as chapter dividers; **fade to black** for a warm, final ending.
- **Chronological ordering** within chapters, using capture time from EXIF or metadata (`curate.py` records `taken`).
- New casting roles: `hook` (a face in the lens) and `finale` (a group shot). New tags: `golden` and `group`.
- The `day` colour arc preset, `--grade-ref` to copy any reference's measured grade, and `--bug` for a creator watermark.
