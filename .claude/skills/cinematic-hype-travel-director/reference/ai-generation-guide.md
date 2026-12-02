# AI generation guide: photos to realistic video, upscaling (Higgsfield)

Goal: when a gallery has great **photos** where the edit needs **motion**, turn them into footage that is
indistinguishable from the real trip. That means the same people, the same place and the same light, only moving.
`scripts/story_director.py` writes the prompts and requests; Claude runs them with the Higgsfield MCP tools.

## Golden rules
1. **The photo is the first frame** (`start_image`). Never "re-imagine" a scene. Continue the exact moment for 4–10 s.
2. **Describe only what you see.** Claude opens every photo (Read tool) and fills `vision_notes.json`. Never invent
   people, names, actions or places. The `people` count and `setting` you saw override the automatic tags.
3. **Identity lock for people:** same face, identity, body, hair, clothes, accessories and tattoos; true skin tone and texture;
   natural blinking and micro-expressions; no beautification.
4. **Physics from the real setting:**
   - underwater: particles, bubbles, caustics, no waves;
   - sea surface: small waves, reflections;
   - beach: lapping waves, light breeze;
   - land: leaves and light shift;
   - indoor: still;
   - aerial: parallax.
5. **Camera that matches the photo:** the EXIF camera, lens (35 mm equivalent) and aperture; the same perspective and depth of field;
   natural motion blur; a camera move chosen by the shot's role (see `ROLE_CAMERA`).
6. **Light that matches the photo:** keep its direction, colour temperature and exposure. Time of day comes from EXIF.
7. **Every prompt ends with an Avoid clause.** With people, it is the user's negative block verbatim, plus no new people, no text and no cuts.
   Without people: no morphing, no warped hands, no extra limbs, no flicker, no CGI look. The composer refuses (never silently
   truncates) a prompt whose essentials run over 1,500 characters. Re-check each model's prompt limit with `models_explore get`.
8. **1080p, 9:16, no generated audio.** The edit has its own sound design.
9. **Spend only with consent.** Show the cost estimate, the number of clips and the total, and wait for the user's yes.
10. **Be transparent.** Generated clips are tagged `generated` and the screenplay lists them. Suggest the platform's AI label
    for photorealistic generated footage.

## People: look enhancement and animation guard (mandatory)
Follow `SKILL.md` → LOOK ENHANCEMENT and ANIMATED PART:
- consent, and the level each person chose;
- enhance, show and **approve** the still before animating;
- Character Bible labels instead of names;
- the verbatim positive and negative blocks;
- the same level in every frame, and flattering slow moves;
- a test clip first;
- the quality gate (a score of 9 or more, up to 3 attempts, otherwise the still with parallax);
- every clip logged.

`story_director.py write` enforces consent, approval and identification, and builds the blocks automatically
(`scripts/animation_guard.py`).

## Prompt anatomy (what `compose_prompt` builds, in priority order)
| # | Block | Example |
|---|---|---|
| 1 | Opening | Photorealistic travel footage, one continuous shot starting exactly on the provided photo. |
| 2 | Subject + wardrobe | A man in a white shirt and light-blue shorts lying in a rope hammock over turquoise water… |
| 3 | Action (subtle, or energetic for drop and hook) | Action: he turns toward the lens and smiles, subtle and natural. |
| 4 | Motion | Motion: the hammock sways gently… |
| 5 | Identity and skin (if people) | Keep the same person, identical face… true-to-photo skin tone and texture with pores… |
| 6 | Camera | Camera: slow pull-back…; shot on iPhone 15 Pro, 24mm-equivalent lens, f/1.8, same perspective… |
| 7 | Keep (optional) | Must stay unchanged: the hammock ropes and the mast. |
| 8 | Light (optional) | Light: warm low golden-hour sun…; keep the photo's light direction… |
| 9 | Environment (optional) | Environment: realistic water motion with small waves… |
| 10 | Look and quality (optional) | Match the photo's colours and grain; 1080p, sharp, real-world physics. |
| 11 | Mood (optional) | Mood: slow, satisfied, end of the day. |
| — | Avoid (always) | Avoid: morphing, warped faces or hands… |

Blocks 7–11 are added only while the prompt stays under 1,150 characters.

## Model choice (re-check `models_explore` before every run: catalogs change)
| Situation | Model | Why |
|---|---|---|
| People and faces, emotion | `minimax_hailuo` (variant minimax-2.3, 1080, 6 or 10 s) | Natural physics and facial emotion |
| Scenes, water, landscapes, camera moves | `seedance_2_5` (mode omni_reference, 1080p, 4–30 s, `generate_audio` false) | Default, strong scene motion, start and end frames |
| Hero shots, premium (`--premium`) | `cinematic_studio_3_0` (1080p, 4–15 s) | Cinema grade |
| True 4K only when asked | `seedance_2_0` | Native 4K |
| Photo → photo transition (`--bridges`) | `seedance_2_5` with `start_image` + `end_image` | A camera move that joins two key photos |

## The Higgsfield run (Claude executes; the script never spends)
1. `models_explore` (`action: get`, `model_id`) for each model in `generation_plan.json → models`. Confirm the roles and params still exist.
2. `media_upload` with `files[]` (up to 20) for `generation_plan.json → uploads`. PUT each file with curl to its `upload_url`, then `media_confirm`.
   Save `{filename: media_id}` to `story/media_ids.json`.
3. `story_director.py fill`, which writes `requests_ready.json`.
4. `estimate_video_cost` for each request (or one per model and duration). Present to the user: the clips, the models, the durations and the **total credits**.
   **Wait for an explicit yes.** If the response offers `unlim_choice`, ask the user which balance to use.
5. `generate_video_batch` with the requests (up to 12 per call, keep the indices). Then `jobs_wait` in groups of 12 until all are terminal,
   then one `show_generation_by_ids`.
6. Download each result URL with curl to `story/gen/<index>.mp4`. Write `story/results.json` as `{"<index>": "story/gen/<index>.mp4"}`.
7. `story_director.py merge`: the clips join the casting as `gen<index>_<photo>.mp4`, inheriting the photo's role.
8. Re-run `build_edit.py --plan-only`, check the generated shots are placed, then render and run QC.
9. **Quality gate:** look at a frame from each generated clip. If a face or a hand is wrong, reject it (role `reject` in review) and
   tell the user rather than shipping it.

### Upscales (`generation_plan.json → upscales`, capped by `--max-upscales`)
- Photos with a short side under 1440 px that are on screen 0.5 s or more: `upscale_image` (`resolution: 2k`, pass the width and height; `get_cost: true` first).
- Videos below 1080p: `upscale_video` with `provider: topaz`, `resolution: 1080p` (no cost preflight, so tell the user before running).
- Upscale **before** generating when a photo is small. A sharper first frame gives a more faithful video.

## When a gallery is mostly photos
- Concepts that love stills: `filmroll` (photos stay still on purpose: 0 animations), `colour` (flash sweeps), `countdown`.
- For a *moving* story from photos: run the plan, and every photo the plan holds for 0.8 s or more is animated. Raise
  `--max` (cost!) or prefer bridges between the key photos for a continuous feel.
