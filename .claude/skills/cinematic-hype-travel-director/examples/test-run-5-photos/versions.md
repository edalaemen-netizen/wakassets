# Versions

- **Main cut:** 20.0 s, 9:16 (this plan).
- **Teaser (15-30 s):** 9 shots, ~7.5 s of picture: hook, the peak around the drop and the last frame. Re-plan it on the same song with `build_edit.py --length 20` (and trim to the drop), or cut these shots in this order:
  - 00:00:00 IMG_016.jpg (opener)
  - 00:03:23 IMG_006.jpg (hero_ocean)
  - 00:06:28 IMG_007.jpg (body)
  - 00:07:12 IMG_011.jpg (body)
  - 00:08:04 IMG_007.jpg (body)
  - 00:08:19 IMG_011.jpg (body)
  - 00:09:03 IMG_007.jpg (body)
  - 00:09:18 IMG_011.jpg (body)
  - 00:17:27 IMG_007.jpg (outro)

## Reframing plan (crop centred on the subject; 9:16 · 1:1 · 16:9)

| Clip | Source size | Focus (x, y) | 9:16 crop x,y,w,h | 1:1 crop | 16:9 crop |
|---|---|---|---|---|---|
| IMG_016.jpg | 1280×720 | 0.51, 0.51 | 452,0,404,720 | 294,0,720,720 | 0,0,1280,720 |
| IMG_011.jpg | 1280×720 | 0.43, 0.44 | 344,0,404,720 | 186,0,720,720 | 0,0,1280,720 |
| IMG_006.jpg | 1280×720 | 0.47, 0.73 | 394,0,404,720 | 236,0,720,720 | 0,0,1280,720 |
| IMG_005.jpg | 1280×720 | 0.50, 0.51 | 434,0,404,720 | 276,0,720,720 | 0,0,1280,720 |
| IMG_007.jpg | 1280×720 | 0.51, 0.39 | 453,0,404,720 | 295,0,720,720 | 0,0,1280,720 |

Apply with FFmpeg `crop=w:h:x:y` per clip, Resolve/Premiere position keyframes, or Adobe `video_resize`. Re-check titles against each platform's safe zone (titles_subtitles.md).
