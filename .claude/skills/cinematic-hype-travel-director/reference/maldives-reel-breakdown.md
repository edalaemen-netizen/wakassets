# Reference breakdown: "Maldives is just for resorts? Hell nah. We went local" (Rasdhoo)

Source file: 62.2 s, 720x1280, 25 fps, stereo 44.1 kHz.
Measured with `scripts/analyze_reference.py` (ffmpeg scene detection at 0.25, librosa beat tracking).

> Note: the downloaded file's pixels are rotated 90° (people appear sideways). That is a
> download/orientation artifact, not an editing choice; ignore it when copying the style.

## Numbers

| Metric | Value |
|---|---|
| Music tempo | ~123 BPM (beat = 0.49 s, half-beat = 0.24 s) |
| Detected cuts | 165 in 62 s (~2.7 cuts/s on average) |
| Shortest shot | 2 frames (0.08 s), used repeatedly inside the bursts |
| Body shot length after the drop | mostly 0.5–1.5 s (1–3 beats) |
| Cut-to-grid sync | 81 % of isolated cuts are within 0.08 s of a half-beat (random baseline: 64 %): loosely on the beat, not robotic |
| Drop | ~18.6 s (loudness jumps from ~0.3 to ~1.0 RMS) |

## Timeline

| Time | Section | What happens |
|---|---|---|
| 0.0–1.3 | **Open** | Fade in from white "cloud" onto a satellite/drone shot of the island, slow push-in. Quiet music. |
| 1.3–3.9 | **Pulse burst 1: OCEAN** | Underwater flash montage (sharks, rays, turtle, reef, fish) at 2 frames per shot, then the cuts **slow down** (3, 3, 3, 4, 9, 4, 5 frames). |
| 3.9–5.4 | Hero hold | Whale shark, ~1.5 s, the first "breath". |
| 5.4–8.4 | **Pulse burst 2: PEOPLE** | Selfies, locals, the crew, 2 frames each, easing out to 5–8 frames. |
| 8.4–10.1 | Hero hold | Two friends hugging on the beach. |
| 10.1–15.5 | **Pulse burst 3: PLACE** | Palm leaves, starfish in a hand, flowers, street, mural, boats, jet-ski circle, sandbank, then a longer ease-out (6–10 frames). |
| 15.5–17.1 | Build | Longer shots (kayak, drone, sunset swimmer), music still low. |
| 17.1–18.1 | **Bars-in pause** | Fist bump turns into a hand "frame". Cinematic black bars snap in and the audio thins out: the breath before the drop. |
| 18.6 | **DROP** | Hard cut on the jump into the water, exactly on the beat, at full loudness. |
| 18.6–45 | Body | Mantas, dolphins, snorkelling, jet ski, boats, island life. Cuts every 1–3 beats, with **mini flash bursts** (6–8 shots of 2 frames) at about 24.5, 27.9 and 33.3 s, i.e. every 2–4 bars. |
| ~37 | **Underwater audio dip** | The music's highs drop out (low-pass "muffle") while the shot is underwater: the sound matches the picture. |
| ~50 | **Spin/whip transition** | The camera rolls with heavy motion blur into the treetops, used as a transition. |
| 55–61 | Outro | Slower, character-driven shots (a smiling guy on the jet ski) while the music winds down. |
| 61.5–62.2 | **Fade to white** | Mirrors the white opening (bookend). |

## Look
- Saturated cyan/teal water, warm skin, bright highlights, a clean "summer" grade.
- Mostly handheld or action-cam (GoPro-style), underwater, drone and close-up macro shots. Lots of POV and selfie footage.
- No on-screen text in the edit itself; the hook is in the caption.

## Why it works
1. **Three-chapter teaser before the drop** (ocean, people, place): each chapter is a flash burst that lands on a hero shot.
2. **Acceleration and release**: 2-frame flashes create overload, the ease-out and the hold let the viewer breathe.
3. **A long build, then a drop**: low music, a pause with bars, then a hard cut on the downbeat with an action shot.
4. **Sound design follows the picture**: the low-pass dip underwater.
5. **Bookended** with white fades, so the loop restarts smoothly on Instagram.
