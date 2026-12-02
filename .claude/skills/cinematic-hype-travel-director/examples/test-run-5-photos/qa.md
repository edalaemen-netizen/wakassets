# Final QA checklist

| Check | Result | Detail |
|---|---|---|
| Hook in the first 2 s | PASS | first cut at 1.03 s, first text at 0.1 |
| Pacing 1. HOOK | PASS | 1.9 cuts/s |
| Pacing 2. JOURNEY | PASS | 2.0 cuts/s |
| Pacing 3. CLIMAX | PASS | 2.9 cuts/s |
| Pacing 4. PAYOFF | PASS | 0.4 cuts/s |
| Continuity / repetition | WARN | most reused IMG_016.jpg ×21 |
| Colour match between cuts | PASS | 0 hard cuts with a big hue jump (soften with a transition or the per-scene grade) |
| Audio levels | AFTER RENDER | mix targets −14 LUFS / −1 dBTP; verify with qc_check.py |
| Subtitles | N/A | no dialogue in the edit |
| Platform specs | PASS | 1080x1920 @ 30 fps for 9:16 |
| Licensing sheet | FAIL | 1 blocker(s) |

## Weakest shots and proposed fixes

| Shot | File | Why | Fix |
|---|---|---|---|
| #34 | IMG_011.jpg | low resolution, still photo held 2.5 s | upscale (Upscayl [FREE] or Higgsfield [PAID]); parallax or animate it |
| #3 | IMG_006.jpg | low resolution, reused ×21 | upscale (Upscayl [FREE] or Higgsfield [PAID]); swap in a fresh shot |
| #1 | IMG_007.jpg | low resolution | upscale (Upscayl [FREE] or Higgsfield [PAID]) |
| #5 | IMG_005.jpg | low resolution | upscale (Upscayl [FREE] or Higgsfield [PAID]) |
| #2 | IMG_016.jpg | low resolution, reused ×21 | upscale (Upscayl [FREE] or Higgsfield [PAID]); swap in a fresh shot |
