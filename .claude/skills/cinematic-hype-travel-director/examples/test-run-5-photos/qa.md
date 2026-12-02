# Final QA checklist

| Check | Result | Detail |
|---|---|---|
| Hook in the first 2 s | PASS | first cut at 1.07 s, first text at - |
| Pacing 1. HOOK | PASS | 0.9 cuts/s |
| Pacing 2. JOURNEY | PASS | 7.1 cuts/s |
| Pacing 3. CLIMAX | PASS | 2.3 cuts/s |
| Pacing 4. PAYOFF | PASS | 0.5 cuts/s |
| Continuity / repetition | WARN | most reused IMG_011.jpg ×31 |
| Colour match between cuts | PASS | 0 hard cuts with a big hue jump (soften with a transition or the per-scene grade) |
| Audio levels | AFTER RENDER | mix targets −14 LUFS / −1 dBTP; verify with qc_check.py |
| Subtitles | N/A | no dialogue in the edit |
| Platform specs | PASS | 1080x1920 @ 30 fps for 9:16 |
| Licensing sheet | FAIL | 1 blocker(s) |
| Pacing rules (hype 0.3-1.2 s, emotional 2-5 s, no repeated framing/direction/move) | WARN | 1 issue(s): see edit_plan.md |
| VFX rules | PASS | met |
| Prompt lint (no vague words) | PASS | 4 cards |
| Motion references (Blender blockout: in frame, planted feet, real speeds, face-safe camera) | PASS | 4 built: see motion_refs/motion_refs.md |
| Camera variety (≥ 6 moves, no repeats in a row) | PASS | 6 distinct over 19 shots |
| Originality (self-critique) | PASS | 10/10: deliver |

## Weakest shots and proposed fixes

| Shot | File | Why | Fix |
|---|---|---|---|
| #18 | IMG_011.jpg | low resolution, reused ×31, still photo held 2.5 s | upscale (Upscayl [FREE] or Higgsfield [PAID]); swap in a fresh shot; parallax or animate it |
| #22 | IMG_007.jpg | low resolution, reused ×30, still photo held 2.1 s | upscale (Upscayl [FREE] or Higgsfield [PAID]); swap in a fresh shot; parallax or animate it |
| #5 | IMG_005.jpg | low resolution | upscale (Upscayl [FREE] or Higgsfield [PAID]) |
| #3 | IMG_006.jpg | low resolution | upscale (Upscayl [FREE] or Higgsfield [PAID]) |
| #1 | IMG_016.jpg | low resolution | upscale (Upscayl [FREE] or Higgsfield [PAID]) |
