# Prompt cards

One card per generated shot. The movement comes from a Blender motion reference (MOTION-REF: grey blockout video + the real reference image) whenever one exists; the text-only prompts are the fallback: SAFE first, BOLD only for key shots that look static. Nothing paid runs before the credit estimate is approved.

## S1-IMG_016.jpg  ·  00:00:00

**Purpose:** postcard of the place · role hero_place · at 00:00:00

**Motion reference (Blender):** MR01: no subject (camera only); camera whip pan (fast, toward), wide framing, 4 s @ 24 fps, 9:16 → seedance_omni

**Image prompt (start frame / still)**
```
Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. Time and weather: day light, weather as in the reference photo. Light: natural daylight exactly as in the photo; colour temperature as in the photo (grade target 4800K); shadows as in the reference. Composition: detail shot, camera angle as in the reference photo, rule of thirds, clear foreground, midground subject, background as in the reference. Camera: modern smartphone main camera, 24mm-equivalent lens, f/1.8, ISO 50, 1/1000 s (assumed: no EXIF in the photo); shallow depth of field, soft round bokeh in the background. Colour: analog Kodak emulation; grain fine. Imperfections: slight sensor noise in the shadows, natural lens vignetting, small real-world irregularities. Aspect ratio 9:16. Consistency: Location: as in the reference photo: Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (MOTION-REF)**: use first: the movement comes from the Blender blockout MR01 (seedance_omni); see motion_refs/motion_refs.md
```
Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop.
```
**Video prompt (SAFE)**: text-only fallback (if the motion route is unavailable or fails the gate): use first: slow, lowest risk of drift; matches the real footage
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the scene holds its moment; 2-3s: dappled sunlight and leaf shadows drift slowly across the painted plate and canvases; 3-4s: settles into a calm frame close to the start composition. Camera: gentle parallax dolly, slow speed. Lens: focus locked on the subject, natural slight focus breathing. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: leaves and light shift gently in the breeze. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (BOLD)**: text-only fallback (if the motion route is unavailable or fails the gate): the direction's move (whip pan): use if SAFE feels static and the gate score stays ≥ 9
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the scene holds its moment; 2-3s: dappled sunlight and leaf shadows drift slowly across the painted plate and canvases; 3-4s: settles into a calm frame close to the start composition. Camera: fast whip pan, fast speed. Lens: focus locked on the subject, natural slight focus breathing. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: leaves and light shift gently in the breeze. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: Top-down view of a round hand-painted plate with a swirling green, orange, yellow and blue design around a stylised face, lying on a table among small painted canvases in dappled shade. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Negative prompt**
```
plastic skin, warped hands, extra fingers, melting hair, face drift, flicker, text artifacts, cartoon, CGI look, oversaturated, HDR halos, duplicated people
```
**Settings:** tool: Higgsfield seedance_2_5 · aspect: 9:16 · resolution: 1080p · duration: 4s · seed/reference: no seed on this model; reference: IMG_016.jpg
**Expected result:** the reference moment continues for a few seconds with natural motion; identity, light and grade unchanged
**Quality-check points:** start frame matches the reference exactly; identity / shapes stable at start, middle, end; no flicker, no warping hands or structures; light direction unchanged; gate score ≥ 9
**Fallback:** use the real photo (IMG_016.jpg) with a 2.5D parallax move (Blender) or a push-in

**Fix list:**
- If buildings or plants warp: add: 'all structures keep fixed geometry; only the camera moves'
- If leaves move too much: add: 'leaves move gently in a light breeze, 1-2 cm sway'
- If invented landmarks or signs: add: 'only the elements visible in the reference photo; no signs, no text'

**Tool adaptation:**
- **Higgsfield:** Use the photo as start_image (models: Seedance 2.5 scenes, Hailuo faces, MAGI-2 when a seed is needed). No separate negative field: keep the 'Avoid:' sentence at the end. Keep the prompt under ~1,500 characters (check the model with models_explore get). Show the credit estimate first.
- **Kling:** Image-to-video: upload the start frame; paste the video prompt; put the negative list in the negative-prompt field. Use 'Professional' quality for faces. Check the current prompt limit in the app.
- **Runway:** Image-to-video (start frame) + text. Describe camera and motion first, in plain present tense; no negative field, so write the realism block positively ('hands relaxed, five fingers').
- **Luma:** Upload the start frame (and an end frame if you have one); short, concrete camera language works best; add the negatives as 'no …' phrases sparingly.
- **Midjourney:** Image prompt only: paste the image prompt, then parameters: `--ar <ratio> --style raw --no text, logo, watermark, extra fingers`; add your reference photo URL with the character/omni reference parameter your version supports (e.g. --cref in v6, --oref in v7). Long prompts get diluted: front-load subject + light.
- **Stable Diffusion / ComfyUI:** Positive field = image prompt; negative field = negative prompt. CLIP reads ~75 tokens per chunk: subject, light and camera first; weight key terms (term:1.2). For identity use IP-Adapter / InstantID with your photo; for video use Wan or LTX-Video image-to-video with the start frame.

## S3-IMG_006.jpg  ·  00:03:23

**Purpose:** a moment of wonder · role hero_ocean · at 00:03:23

**Motion reference (Blender):** MR02: no subject (camera only); camera FPV dive (fast, toward), wide framing, 4 s @ 24 fps, 9:16 → seedance_omni

**Image prompt (start frame / still)**
```
A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. Action and pose: the turtle slowly lifts its head and makes one gentle flipper stroke. Time and weather: day light, weather as in the reference photo. Light: underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth; colour temperature as in the photo (grade target 4800K); shadows as in the reference. Composition: wide shot, camera angle as in the reference photo, rule of thirds, clear foreground, midground subject, background as in the reference. Camera: action camera in an underwater housing, 16mm-equivalent wide lens, f/1.8, ISO 200, 1/1000 s (assumed: no EXIF in the photo); shallow depth of field, soft round bokeh in the background. Colour: analog Kodak emulation; grain fine. Imperfections: slight sensor noise in the shadows, natural lens vignetting, small real-world irregularities. Aspect ratio 9:16. Consistency: Location: as in the reference photo: A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (MOTION-REF)**: use first: the movement comes from the Blender blockout MR02 (seedance_omni); see motion_refs/motion_refs.md
```
Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop.
```
**Video prompt (SAFE)**: text-only fallback (if the motion route is unavailable or fails the gate): use first: slow, lowest risk of drift; matches the real footage
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the turtle slowly lifts its head and makes one gentle flipper stroke; 2-3s: slow natural turtle movement, sand particles drifting, soft caustic light rippling on the shell; 3-4s: settles into a calm frame close to the start composition. Camera: slow push-in, slow speed. Lens: focus locked on the subject, natural slight focus breathing. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (BOLD)**: text-only fallback (if the motion route is unavailable or fails the gate): the direction's move (FPV dive): use if SAFE feels static and the gate score stays ≥ 9
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the turtle slowly lifts its head and makes one gentle flipper stroke; 2-3s: slow natural turtle movement, sand particles drifting, soft caustic light rippling on the shell; 3-4s: settles into a calm frame close to the start composition. Camera: FPV dive into the scene, fast speed. Lens: focus locked on the subject, natural slight focus breathing. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: A green sea turtle resting under a coral overhang on the sandy reef floor, seen from above. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Negative prompt**
```
plastic skin, warped hands, extra fingers, melting hair, face drift, flicker, text artifacts, cartoon, CGI look, oversaturated, HDR halos, duplicated people
```
**Settings:** tool: Higgsfield seedance_2_5 · aspect: 9:16 · resolution: 1080p · duration: 4s · seed/reference: no seed on this model; reference: IMG_006.jpg
**Expected result:** the reference moment continues for a few seconds with natural motion; identity, light and grade unchanged
**Quality-check points:** start frame matches the reference exactly; identity / shapes stable at start, middle, end; no flicker, no warping hands or structures; light direction unchanged; gate score ≥ 9
**Fallback:** use the real photo (IMG_006.jpg) with a 2.5D parallax move (Blender) or a push-in

**Fix list:**
- If fish or coral morph into shapes: add: 'every fish keeps its body shape and fin count; coral is rigid and does not move'
- If water looks like smoke: add: 'clear water with suspended particles, caustic light on the seabed, blue-green falloff with depth'
- If camera floats unrealistically fast: add: 'slow diver-speed camera, 0.3 m per second'

**Tool adaptation:**
- **Higgsfield:** Use the photo as start_image (models: Seedance 2.5 scenes, Hailuo faces, MAGI-2 when a seed is needed). No separate negative field: keep the 'Avoid:' sentence at the end. Keep the prompt under ~1,500 characters (check the model with models_explore get). Show the credit estimate first.
- **Kling:** Image-to-video: upload the start frame; paste the video prompt; put the negative list in the negative-prompt field. Use 'Professional' quality for faces. Check the current prompt limit in the app.
- **Runway:** Image-to-video (start frame) + text. Describe camera and motion first, in plain present tense; no negative field, so write the realism block positively ('hands relaxed, five fingers').
- **Luma:** Upload the start frame (and an end frame if you have one); short, concrete camera language works best; add the negatives as 'no …' phrases sparingly.
- **Midjourney:** Image prompt only: paste the image prompt, then parameters: `--ar <ratio> --style raw --no text, logo, watermark, extra fingers`; add your reference photo URL with the character/omni reference parameter your version supports (e.g. --cref in v6, --oref in v7). Long prompts get diluted: front-load subject + light.
- **Stable Diffusion / ComfyUI:** Positive field = image prompt; negative field = negative prompt. CLIP reads ~75 tokens per chunk: subject, light and camera first; weight key terms (term:1.2). For identity use IP-Adapter / InstantID with your photo; for video use Wan or LTX-Video image-to-video with the start frame.

## S5-IMG_005.jpg  ·  00:05:29

**Purpose:** release the build · role drop · at 00:05:29

**Motion reference (Blender):** MR03: no subject (camera only); camera rack focus (slow, toward), wide framing, 4 s @ 24 fps, 9:16 → seedance_omni

**Image prompt (start frame / still)**
```
A dense school of blue-and-yellow tropical fish filling the whole frame underwater. Time and weather: day light, weather as in the reference photo. Light: underwater light: sun rays from the surface, moving caustics, blue-green falloff with depth; colour temperature as in the photo (grade target 4800K); shadows as in the reference. Composition: wide shot, camera angle as in the reference photo, rule of thirds, clear foreground, midground subject, background as in the reference. Camera: action camera in an underwater housing, 16mm-equivalent wide lens, f/1.8, ISO 200, 1/1000 s (assumed: no EXIF in the photo); shallow depth of field, soft round bokeh in the background. Colour: analog Kodak emulation; grain fine. Imperfections: slight sensor noise in the shadows, natural lens vignetting, small real-world irregularities. Aspect ratio 9:16. Consistency: Location: as in the reference photo: A dense school of blue-and-yellow tropical fish filling the whole frame underwater. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (MOTION-REF)**: use first: the movement comes from the Blender blockout MR03 (seedance_omni); see motion_refs/motion_refs.md
```
Photorealistic travel footage, one continuous 4-second shot, 9:16, 1080p, 24 fps, natural motion blur. The first frame is exactly the provided start photo. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photo: A dense school of blue-and-yellow tropical fish filling the whole frame underwater. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop.
```
**Video prompt (SAFE)**: text-only fallback (if the motion route is unavailable or fails the gate): use first: slow, lowest risk of drift; matches the real footage
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the scene holds its moment; 2-3s: the whole school flows diagonally in unison and parts slightly, scales glinting; 3-4s: settles into a calm frame close to the start composition. Camera: slow push-in, slow speed. Lens: rack focus from the foreground to the subject at 2s. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: A dense school of blue-and-yellow tropical fish filling the whole frame underwater. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (BOLD)**: text-only fallback (if the motion route is unavailable or fails the gate): the direction's move (rack focus): use if SAFE feels static and the gate score stays ≥ 9
```
Start frame: the provided reference photo, exactly. Timeline: 0-2s: the scene holds its moment; 2-3s: the whole school flows diagonally in unison and parts slightly, scales glinting; 3-4s: settles into a calm frame close to the start composition. Camera: rack focus from foreground to background, slow speed. Lens: rack focus from the foreground to the subject at 2s. Light: constant day light, no relighting; light direction and colour temperature as in the start frame. Environment: suspended particles drift slowly, small bubbles rise, sun rays shimmer through the water. Physics: real gravity, mass and inertia; no morphing between frames. Format: 4s, 24 fps, 9:16, 180-degree shutter natural motion blur. End frame: settles into a calm frame close to the start composition. Consistency: Location: as in the reference photo: A dense school of blue-and-yellow tropical fish filling the whole frame underwater. Grade: kodak-warm. Same seed and reference for every clip of this scene. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Negative prompt**
```
plastic skin, warped hands, extra fingers, melting hair, face drift, flicker, text artifacts, cartoon, CGI look, oversaturated, HDR halos, duplicated people
```
**Settings:** tool: Higgsfield seedance_2_5 · aspect: 9:16 · resolution: 1080p · duration: 4s · seed/reference: no seed on this model; reference: IMG_005.jpg
**Expected result:** the reference moment continues for a few seconds with natural motion; identity, light and grade unchanged
**Quality-check points:** start frame matches the reference exactly; identity / shapes stable at start, middle, end; no flicker, no warping hands or structures; light direction unchanged; gate score ≥ 9
**Fallback:** use the real photo (IMG_005.jpg) with a 2.5D parallax move (Blender) or a push-in

**Fix list:**
- If fish or coral morph into shapes: add: 'every fish keeps its body shape and fin count; coral is rigid and does not move'
- If water looks like smoke: add: 'clear water with suspended particles, caustic light on the seabed, blue-green falloff with depth'
- If camera floats unrealistically fast: add: 'slow diver-speed camera, 0.3 m per second'

**Tool adaptation:**
- **Higgsfield:** Use the photo as start_image (models: Seedance 2.5 scenes, Hailuo faces, MAGI-2 when a seed is needed). No separate negative field: keep the 'Avoid:' sentence at the end. Keep the prompt under ~1,500 characters (check the model with models_explore get). Show the credit estimate first.
- **Kling:** Image-to-video: upload the start frame; paste the video prompt; put the negative list in the negative-prompt field. Use 'Professional' quality for faces. Check the current prompt limit in the app.
- **Runway:** Image-to-video (start frame) + text. Describe camera and motion first, in plain present tense; no negative field, so write the realism block positively ('hands relaxed, five fingers').
- **Luma:** Upload the start frame (and an end frame if you have one); short, concrete camera language works best; add the negatives as 'no …' phrases sparingly.
- **Midjourney:** Image prompt only: paste the image prompt, then parameters: `--ar <ratio> --style raw --no text, logo, watermark, extra fingers`; add your reference photo URL with the character/omni reference parameter your version supports (e.g. --cref in v6, --oref in v7). Long prompts get diluted: front-load subject + light.
- **Stable Diffusion / ComfyUI:** Positive field = image prompt; negative field = negative prompt. CLIP reads ~75 tokens per chunk: subject, light and camera first; weight key terms (term:1.2). For identity use IP-Adapter / InstantID with your photo; for video use Wan or LTX-Video image-to-video with the start frame.

## G1-b-roll texture  ·  missing shot

**Purpose:** show where we are (missing from the gallery)

**Motion reference (Blender):** MR04: no subject (camera only); camera slider move (slow, toward), wide framing, 5 s @ 24 fps, 9:16 → seedance_omni

**Image prompt (start frame / still)**
```
Photorealistic documentary travel footage, one continuous 5 second shot: a close, moving texture shot of the same water/vegetation (detail B-roll for transitions), of the SAME sea and shoreline shown in the reference photos (Close-up selfie of a man with long wet dark hair and a beard, shirtless, chest-deep in turquoise shallow sea, an orange kayak edge on the right; A man lying relaxed in a rope hammock strung over clear turquoise shallow water beside a wooden boat mast, an island with trees on the left). Use only elements visible in the references. Composition: wide shot, rule of thirds. Camera: modern smartphone or drone, 24mm-equivalent, f/2.8, ISO 50, 1/1000 s; deep focus. Colour: kodak-warm. Aspect ratio 9:16. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (MOTION-REF)**: use first: the movement comes from the Blender blockout MR04 (seedance_omni); see motion_refs/motion_refs.md
```
Photorealistic travel footage, one continuous 5-second shot, 9:16, 1080p, 24 fps, natural motion blur. The reference video is a grey clay Blender blockout used ONLY as a movement guide: copy the camera movement exactly (path, timing, speed, framing changes). Copy nothing else from it: no grey clay surfaces, no checkerboard floor, no grey posts or blocks, no studio lighting, no dark background. Place, light and colour: exactly as in the reference photos: the same location as the reference photos. No new landmarks, signs, text or logos. Avoid: morphing, warped structures, flicker, new people or objects, text, scene cuts, CGI look, grey clay skin, mannequin look, checkerboard floor, grey blockout shapes, studio backdrop.
```
**Video prompt (SAFE)**: text-only fallback (if the motion route is unavailable or fails the gate): use first
```
Start frame: the approved generated still. Timeline: 0-2s: the camera begins a slow lateral slide close to the surface; 2-4s: the movement continues at constant speed; 4-5s: it settles. Lens: deep focus. Light: constant. Physics: real. Format: 5s, 24 fps, 9:16, natural motion blur. End frame: the wide view held. Consistency: same location, light and colour as reference photos IMG_007.jpg, IMG_011.jpg. Grade: kodak-warm. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Video prompt (BOLD)**: text-only fallback (if the motion route is unavailable or fails the gate): use as the opener if SAFE is too calm
```
Start frame: the approved generated still. Timeline: 0-2s: a faster drone-style rise; 2-4s: reveal of the wider place; 4-5s: hold. Lens: deep focus. Light: constant. Physics: real. Format: 5s, 24 fps, 9:16, natural motion blur. End frame: the widest view. Consistency: same location, light and colour as reference photos IMG_007.jpg, IMG_011.jpg. Grade: kodak-warm. Realism: real material textures (stone, wood, water, foliage) with natural wear, physically correct light and shadows, true scale, no text or logos.
```
**Negative prompt**
```
plastic skin, warped hands, extra fingers, melting hair, face drift, flicker, text artifacts, cartoon, CGI look, oversaturated, HDR halos, duplicated people
```
**Settings:** tool: Higgsfield seedance_2_5 · aspect: 9:16 · resolution: 1080p · duration: 5s · seed/reference: no seed on this model; reference: IMG_007.jpg, IMG_011.jpg
**Expected result:** the reference moment continues for a few seconds with natural motion; identity, light and grade unchanged
**Quality-check points:** start frame matches the reference exactly; identity / shapes stable at start, middle, end; no flicker, no warping hands or structures; light direction unchanged; gate score ≥ 9
**Fallback:** use the real photo (IMG_007.jpg, IMG_011.jpg) with a 2.5D parallax move (Blender) or a push-in

**Fix list:**
- If water moves like jelly: add: 'water obeys real physics: small waves, droplets fall with gravity, foam dissolves'
- If horizon bends: add: 'horizon stays perfectly straight and level'
- If boats or people appear from nowhere: add: 'no new objects or people enter the frame'

**Tool adaptation:**
- **Higgsfield:** Use the photo as start_image (models: Seedance 2.5 scenes, Hailuo faces, MAGI-2 when a seed is needed). No separate negative field: keep the 'Avoid:' sentence at the end. Keep the prompt under ~1,500 characters (check the model with models_explore get). Show the credit estimate first.
- **Kling:** Image-to-video: upload the start frame; paste the video prompt; put the negative list in the negative-prompt field. Use 'Professional' quality for faces. Check the current prompt limit in the app.
- **Runway:** Image-to-video (start frame) + text. Describe camera and motion first, in plain present tense; no negative field, so write the realism block positively ('hands relaxed, five fingers').
- **Luma:** Upload the start frame (and an end frame if you have one); short, concrete camera language works best; add the negatives as 'no …' phrases sparingly.
- **Midjourney:** Image prompt only: paste the image prompt, then parameters: `--ar <ratio> --style raw --no text, logo, watermark, extra fingers`; add your reference photo URL with the character/omni reference parameter your version supports (e.g. --cref in v6, --oref in v7). Long prompts get diluted: front-load subject + light.
- **Stable Diffusion / ComfyUI:** Positive field = image prompt; negative field = negative prompt. CLIP reads ~75 tokens per chunk: subject, light and camera first; weight key terms (term:1.2). For identity use IP-Adapter / InstantID with your photo; for video use Wan or LTX-Video image-to-video with the start frame.

