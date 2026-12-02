# Generation prompts

Real photos stay the hero. Generated content only fills gaps and must match their light, colour and grain. **Nothing runs before you approve the estimated credits.**

## A. Animate your photos (image-to-video, the photo is the first frame)

### #0 {{media:IMG_016.jpg}} → seedance_2_5 · 4 s · [PAID] Higgsfield · free alternative: Hailuo/Kling free tier with the same prompt

```
Photorealistic travel footage, one continuous shot starting exactly on the provided photo. Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. Motion: dappled sunlight and leaf shadows drift slowly across the painted plate and canvases. Camera: slow lateral dolly from left to right with slight parallax between foreground and background; shot on smartphone main camera, 24mm-equivalent lens, same perspective and depth of field as the photo, natural motion blur. Must stay unchanged: the exact painted pattern and colours of the plate. Light: natural daylight exactly as in the photo; keep the photo's light direction, colour temperature and exposure. Environment: leaves and light shift gently in the breeze. Match the photo's colours and grain; 1080p, sharp, real-world physics. Mood: artsy, local, sunny. Avoid: morphing, warped faces or hands, extra limbs, new people or objects, flicker, text, scene cuts, CGI look.
```

### #1 {{media:IMG_006.jpg}} → seedance_2_5 · 4 s · [PAID] Higgsfield · free alternative: Hailuo/Kling free tier with the same prompt

```
Photorealistic travel footage, one continuous shot starting exactly on the provided photo. A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. Action: the turtle slowly lifts its head and makes one gentle flipper stroke, subtle and natural. Motion: slow natural turtle movement, sand particles drifting, soft caustic light rippling on the shell. Camera: very slow push-in, almost still, letting the water do the moving; shot on action camera in an underwater housing, wide lens, same perspective and depth of field as the photo, natural motion blur. Must stay unchanged: the shell pattern and the coral shapes. Light: underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth; keep the photo's light direction, colour temperature and exposure. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Match the photo's colours and grain; 1080p, sharp, real-world physics. Mood: calm, intimate. Avoid: morphing, warped faces or hands, extra limbs, new people or objects, flicker, text, scene cuts, CGI look.
```

### #2 {{media:IMG_005.jpg}} → seedance_2_5 · 4 s · [PAID] Higgsfield · free alternative: Hailuo/Kling free tier with the same prompt

```
Photorealistic travel footage, one continuous shot starting exactly on the provided photo. A dense school of blue-and-yellow tropical fish filling the whole frame underwater. Motion: the whole school flows diagonally in unison and parts slightly, scales glinting. Camera: energetic handheld follow of the action, natural shake, the camera reacting to the movement; shot on action camera in an underwater housing, wide lens, same perspective and depth of field as the photo, natural motion blur. Must stay unchanged: the fish colours and density. Light: underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth; keep the photo's light direction, colour temperature and exposure. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Match the photo's colours and grain; 1080p, sharp, real-world physics. Mood: immersive, electric. Avoid: morphing, warped faces or hands, extra limbs, new people or objects, flicker, text, scene cuts, CGI look.
```

## Blocked from animation (they use the approved still with parallax / Ken Burns)

- `IMG_007.jpg`: IMG_007.jpg: the source still is not approved (enhance → show → approve first); IMG_007.jpg: 1 people visible but only 0 identified in 'who' (ask the user who they are; unknown bystanders cannot be animated)
- `IMG_011.jpg`: IMG_011.jpg: the source still is not approved (enhance → show → approve first); IMG_011.jpg: 1 people visible but only 0 identified in 'who' (ask the user who they are; unknown bystanders cannot be animated)

## B. Missing shots (generated only because the gallery lacks them; your photos are the references)

### G1 b-roll texture · references: IMG_007.jpg, IMG_011.jpg

```
Photorealistic documentary travel footage, one continuous 5 second shot: a close, moving texture shot of the same water/vegetation (detail B-roll for transitions), of the SAME sea and shoreline shown in the reference photos (Close-up selfie of a man with long wet dark hair and a beard, shirtless, chest-deep in turquoise shallow sea, an orange kayak edge on the right; A man lying relaxed in a rope hammock strung over clear turquoise shallow water beside a wooden boat mast, an island with trees on the left). Use only elements visible in the references: no new landmarks, buildings, signs or logos; no people in frame (a place shot: the references only define the location, light and colour). Camera: slow lateral slide close to the surface; modern smartphone or drone, natural motion blur. Match the references' light direction, colour palette, white balance and grain exactly. 1080p, 9:16. Avoid: warped hands, plastic skin, text artifacts, morphing, invented landmarks, CGI look.
```

- [PAID] Higgsfield generate_video `seedance_2_5` params: `{"mode": "omni_reference", "resolution": "1080p", "duration": 5, "aspect_ratio": "9:16", "generate_audio": false, "medias": [{"role": "image_references", "value": "{{media:IMG_007.jpg}}"}, {"role": "image_references", "value": "{{media:IMG_011.jpg}}"}]}`
- [FREE] Kling / Luma Dream Machine / Hailuo free tier: upload reference 1 as the image, paste the prompt, 5 s, 1080p if the tier allows (free tiers often watermark or limit commercial use: check the tier's terms). Local: ComfyUI + Wan 2.x / LTX-Video image-to-video with the same prompt.

