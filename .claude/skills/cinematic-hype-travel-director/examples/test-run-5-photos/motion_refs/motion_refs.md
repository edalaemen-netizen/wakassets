# Motion references (Blender → Higgsfield)

Each generated shot's movement is designed in Blender as a grey clay blockout (motion only), then sent to Higgsfield with the real reference image: the proxy is replaced by the person or object, the look comes from the photo. Nothing paid runs before the credit estimate is approved.

| ID | Motion | Route | QA |
|---|---|---|---|
| MR01 | no subject (camera only); camera whip pan (fast, toward), wide framing, 4 s @ 24 fps, 9:16 | seedance_omni | pass |
| MR02 | no subject (camera only); camera FPV dive (fast, toward), wide framing, 4 s @ 24 fps, 9:16 | seedance_omni | pass |
| MR03 | no subject (camera only); camera rack focus (slow, toward), wide framing, 4 s @ 24 fps, 9:16 | seedance_omni | pass |
| MR04 | no subject (camera only); camera slider move (slow, toward), wide framing, 5 s @ 24 fps, 9:16 | seedance_omni | pass |

## MR01 · animate IMG_016.jpg

**Motion:** no subject (camera only); camera whip pan (fast, toward), wide framing, 4 s @ 24 fps, 9:16
**Route:** seedance_omni (seedance_2_5): start image and/or reference images + the motion video + the prompt below
**Blender:** `blender -b -P MR01_blender.py` → `MR01_motion.mp4` (720x1280, 24 fps, 4 s). Check first with `-- --preview` (3 stills) or `-- --no-render`.
**QA:** pass · camera distance 3.241 m · camera_move_speed_mps 0.0 · camera_view_rot_dps 64.3 · min_camera_distance_m 5.11

**Upload first** (media_upload → media_confirm): MR01_motion.mp4, IMG_016.jpg
**Estimate before running:** `estimate_video_cost` with the same parameters (if the estimator does not cover `generate_video`, say so and show the price from Higgsfield before submitting). Wait for approval.
**Request** (`generate_video`):
```json
{
 "model": "seedance_2_5",
 "mode": "omni_reference",
 "resolution": "1080p",
 "generate_audio": false,
 "aspect_ratio": "9:16",
 "duration": 4,
 "medias": [
  {
   "role": "start_image",
   "value": "{{media:IMG_016.jpg}}"
  },
  {
   "role": "video_references",
   "value": "{{media:MR01_motion.mp4}}"
  }
 ],
 "prompt": "Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop."
}
```

**Result check:** gate vs the approved still (identity ≥ 9) + `motion_reference.py check` (movement follows the blockout); grey or checker patterns in the result = regenerate; 3 failures = the real photo with a Blender 2.5D parallax move.

## MR02 · animate IMG_006.jpg

**Motion:** no subject (camera only); camera FPV dive (fast, toward), wide framing, 4 s @ 24 fps, 9:16
**Route:** seedance_omni (seedance_2_5): start image and/or reference images + the motion video + the prompt below
**Blender:** `blender -b -P MR02_blender.py` → `MR02_motion.mp4` (720x1280, 24 fps, 4 s). Check first with `-- --preview` (3 stills) or `-- --no-render`.
**QA:** pass · camera distance 3.241 m · camera_move_speed_mps 7.76 · camera_view_rot_dps 0.4 · min_camera_distance_m 4.35

**Upload first** (media_upload → media_confirm): MR02_motion.mp4, IMG_006.jpg
**Estimate before running:** `estimate_video_cost` with the same parameters (if the estimator does not cover `generate_video`, say so and show the price from Higgsfield before submitting). Wait for approval.
**Request** (`generate_video`):
```json
{
 "model": "seedance_2_5",
 "mode": "omni_reference",
 "resolution": "1080p",
 "generate_audio": false,
 "aspect_ratio": "9:16",
 "duration": 4,
 "medias": [
  {
   "role": "start_image",
   "value": "{{media:IMG_006.jpg}}"
  },
  {
   "role": "video_references",
   "value": "{{media:MR02_motion.mp4}}"
  }
 ],
 "prompt": "Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop."
}
```

**Result check:** gate vs the approved still (identity ≥ 9) + `motion_reference.py check` (movement follows the blockout); grey or checker patterns in the result = regenerate; 3 failures = the real photo with a Blender 2.5D parallax move.

## MR03 · animate IMG_005.jpg

**Motion:** no subject (camera only); camera rack focus (slow, toward), wide framing, 4 s @ 24 fps, 9:16
**Route:** seedance_omni (seedance_2_5): start image and/or reference images + the motion video + the prompt below
**Blender:** `blender -b -P MR03_blender.py` → `MR03_motion.mp4` (720x1280, 24 fps, 4 s). Check first with `-- --preview` (3 stills) or `-- --no-render`.
**QA:** pass · camera distance 3.241 m · camera_move_speed_mps 0.0 · camera_view_rot_dps 0.0 · min_camera_distance_m 3.24

**Upload first** (media_upload → media_confirm): MR03_motion.mp4, IMG_005.jpg
**Estimate before running:** `estimate_video_cost` with the same parameters (if the estimator does not cover `generate_video`, say so and show the price from Higgsfield before submitting). Wait for approval.
**Request** (`generate_video`):
```json
{
 "model": "seedance_2_5",
 "mode": "omni_reference",
 "resolution": "1080p",
 "generate_audio": false,
 "aspect_ratio": "9:16",
 "duration": 4,
 "medias": [
  {
   "role": "start_image",
   "value": "{{media:IMG_005.jpg}}"
  },
  {
   "role": "video_references",
   "value": "{{media:MR03_motion.mp4}}"
  }
 ],
 "prompt": "Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: A dense school of blue-and-yellow tropical fish filling the whole frame underwater. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop."
}
```

**Result check:** gate vs the approved still (identity ≥ 9) + `motion_reference.py check` (movement follows the blockout); grey or checker patterns in the result = regenerate; 3 failures = the real photo with a Blender 2.5D parallax move.

## MR04 · missing shot G1 (b-roll texture)

**Motion:** no subject (camera only); camera slider move (slow, toward), wide framing, 5 s @ 24 fps, 9:16
**Route:** seedance_omni (seedance_2_5): start image and/or reference images + the motion video + the prompt below
**Blender:** `blender -b -P MR04_blender.py` → `MR04_motion.mp4` (720x1280, 24 fps, 5 s). Check first with `-- --preview` (3 stills) or `-- --no-render`.
**QA:** pass · camera distance 3.241 m · camera_move_speed_mps 0.24 · camera_view_rot_dps 4.2 · min_camera_distance_m 3.24

**Upload first** (media_upload → media_confirm): MR04_motion.mp4, IMG_007.jpg, IMG_011.jpg
**Estimate before running:** `estimate_video_cost` with the same parameters (if the estimator does not cover `generate_video`, say so and show the price from Higgsfield before submitting). Wait for approval.
**Request** (`generate_video`):
```json
{
 "model": "seedance_2_5",
 "mode": "omni_reference",
 "resolution": "1080p",
 "generate_audio": false,
 "aspect_ratio": "9:16",
 "duration": 5,
 "medias": [
  {
   "role": "image_references",
   "value": "{{media:IMG_007.jpg}}"
  },
  {
   "role": "image_references",
   "value": "{{media:IMG_011.jpg}}"
  },
  {
   "role": "video_references",
   "value": "{{media:MR04_motion.mp4}}"
  }
 ],
 "prompt": "Photorealistic travel footage, one continuous 5-second shot, 9:16, 1080p, 24 fps, natural motion blur. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photos: the same location as the reference photos. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop."
}
```

**Result check:** gate vs the approved still (identity ≥ 9) + `motion_reference.py check` (movement follows the blockout); grey or checker patterns in the result = regenerate; 3 failures = the real photo with a Blender 2.5D parallax move.

