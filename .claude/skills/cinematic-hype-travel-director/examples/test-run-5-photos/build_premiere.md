# Build sheet: Adobe Premiere Pro

*Manual steps (no Premiere connector).*

**Track layout:** V1 main shots; V2 overlays: light leaks, flashes, Blender parallax renders; V3 text and titles; A1 music; A2 SFX design (whooshes, risers, impacts); A3 natural sound / J-L cuts; A4 ambience beds; A5 voiceover (if any)

1. New sequence 1080×1920, 30 fps. File → Import → `timeline.edl` (same EDL as Resolve) and relink.
2. Music on A1. Add markers on the beats (123.0 BPM) and on the drop (5.97 s).
3. For each row of edit_plan.md:
   - push-in: Motion → Scale 100 → 105 (linear) across the shot;
   - punch: Scale 118 → 100 in 6 frames (Ease Out);
   - speed ramp: Time Remapping → Speed keyframes 250 % → 50 %, drag the handles to curve (ease in-out), the slow peak on the beat marker;
   - zoom-through: Transform Scale 135 → 100 in 5 frames + Gaussian Blur 30 → 0 in 3 frames;
   - whip: Transform Rotation 126° → 0 in 8 frames, Shutter Angle 360;
   - light leak: overlay on V2, Blend Mode Screen, Opacity 100 → 0 % in 0.5 s;
   - glitch: VR Digital Glitch (subtle) 3 frames; shutter flash: Lumetri Exposure +2 for 1 frame, −1.5 the next;
   - freeze: Frame Hold on the best frame (Add Frame Hold);
4. Lumetri Color: base look per production.md §3; per-scene adjustments per edit_plan 'Colour adjustment'.
5. Text from titles_subtitles.md (Essential Graphics, Inter ExtraBold), inside the safe zone.
6. Audio from sfx_cues.md: Essential Sound → Music ducking 4-8 dB under Dialogue; Loudness Radar −14 LUFS, true peak −1.
7. Export: H.264, match the sequence, VBR 2-pass 12-16 Mbps, AAC 48 kHz 320 kbps.
