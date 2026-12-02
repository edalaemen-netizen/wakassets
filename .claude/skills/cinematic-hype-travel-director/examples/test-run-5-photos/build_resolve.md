# Build sheet: DaVinci Resolve (free), preferred for the cinematic grade

*Resolve is not installed in this session: follow these steps on your PC.*

1. **Project settings:** timeline 1080×1920, 30 fps; Rec.709 Gamma 2.4; working folder = your media.
2. **Media:** import the whole gallery folder (and `story/gen/` if generated). Keep original file names.
3. **Timeline:** File → Import → Timeline → `timeline.edl`. Relink to the media folder. White-flash events import as black slugs: replace each with Effects → Generators → Solid Color (white), 2 frames.
4. **Music:** put the song on A1 starting at 00:00:00:00 (trim it first if you used --music-offset). Add markers on the beats (BPM 123.0): the drop at 5.97 s.
5. **Speed ramps:** for each shot with a ramp in `shot_list.md`, Retime Controls → Speed Points: fast 250 % then 50 % with the slow peak on the marked beat; Retime Process = Optical Flow.
6. **Color page (nodes):** Node 1 balance (auto white balance, exposure match); Node 2 base look: Lift master +6 (≈ Offset +2.4), Gain master 0.93, Contrast 1.05, Saturation 60 (50 = neutral), shadows toward blue 7 units, highlights toward warm 2 units; Node 3 per-scene adjustment (see production.md §3); Node 4 film grain (off).
7. **Fusion:** 2.5D parallax shots: drop the Blender PNG sequences on V2 over the photo; light leaks: radial gradient + Merge (Screen) 0.5 s; whip-spin: Transform angle 0.7π → 0 over 8 frames + Motion Blur.
8. **Fairlight:** tracks A1 music, A2 SFX (levels per sound_map.md), A3 natural sound (−12 dB, J-cuts lead 0.25 s), A4 ambience (−20 dB). Bus → Loudness meter target −14 LUFS, true peak −1 dBTP.
9. **Subtitles:** only if there is speech: Whisper → .srt → import, Inter ExtraBold, inside the safe zone.
10. **Deliver:** H.264 or H.265, 1080×1920, 30 fps, 12–16 Mbps, AAC 48 kHz 320 kbps.
