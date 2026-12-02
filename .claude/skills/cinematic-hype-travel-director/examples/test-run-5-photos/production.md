# Production document: Rasdhoo

**Platform:** 9:16 · **Length:** 20.0 s (target 20) · **Music:** 123.0 BPM, drop at 5.97 s, mood: ? · **Concept:** countdown · **People:** ?

**Logline:** Rasdhoo: five moments that made us skip the resorts and live the island like locals

## 1. Intake inventory

| File | Type | Role | Res | Orientation | Location | Time of day | Subject | Motion | Quality |
|---|---|---|---|---|---|---|---|---|---|
| IMG_005.jpg | photo | drop | 1280x720 | landscape | unknown (no GPS) | day | ocean, underwater | still photo | 0.85 |
| IMG_006.jpg | photo | hero_ocean | 1280x720 | landscape | unknown (no GPS) | day | ocean, underwater | still photo | 0.86 |
| IMG_007.jpg | photo | hook | 1280x720 | landscape | unknown (no GPS) | day | ocean, people | still photo | 0.82 |
| IMG_011.jpg | photo | finale | 1280x720 | landscape | unknown (no GPS) | day | ocean, people | still photo | 0.79 |
| IMG_016.jpg | photo | hero_place | 1280x720 | landscape | unknown (no GPS) | day | place | still photo | 0.96 |

## 2. Story

| Act | Time | Emotion | Intensity |
|---|---|---|---|
| 1. HOOK | 0.00–1.03 s | curiosity: stop the scroll | ●●○○○ |
| 2. JOURNEY | 1.03–5.97 s | anticipation: discovery building to the drop | ●●●○○ |
| 3. CLIMAX | 5.97–17.50 s | euphoria: the drop, peak energy | ●●●●● |
| 4. PAYOFF | 17.50–20.00 s | warmth: land on emotion, loop | ●●○○○ |

**Emotional curve** (cuts per 2 s): `▃▄▄▄▄▆▅▃█▁`

The hook must land inside 2 s: see the QA sheet.

## 3. Colour

**Base look (pulse):** `curves=all='0/0.060 0.25/0.251 0.75/0.721 1/0.930',eq=saturation=1.200:contrast=1.050:gamma=1.000,colorbalance=bs=0.070:bm=0.030:rh=0.020:bh=-0.012`

- **DaVinci Resolve:** Lift master +6 (≈ Offset +2.4), Gain master 0.93, Contrast 1.05, Saturation 60 (50 = neutral), shadows toward blue 7 units, highlights toward warm 2 units
- **CapCut:** Adjust → Brightness 0, Contrast +8, Saturation +20, Temperature -5, Shadows +7, Highlights -10, Grain 0
- **LUT:** Free LUT option: a neutral Rec.709 'film/teal' LUT at 40–60 % strength on top of this recipe (only LUT packs whose licence allows commercial use)

| Scene | Dominant | Per-scene adjustment |
|---|---|---|
| 1. HOOK | people | skin first: hue vs hue qualifier on skin, saturation −5 on skin, no orange push |
| 2. JOURNEY | underwater | warm +8, remove cyan/green cast, lift midtones, cut saturation of blue 10 % |
| 3. CLIMAX | underwater | warm +8, remove cyan/green cast, lift midtones, cut saturation of blue 10 % |
| 4. PAYOFF | people | skin first: hue vs hue qualifier on skin, saturation −5 on skin, no orange push |

## 4. Tool routing

Preference: free before paid, local before cloud, real footage before generated. Paid steps run only after you approve the estimated credits.

- Shots: 34; shots needing a PAID tool: 0; animated photos planned: 5; missing shots to generate: 1; upscales: 5
- Available here: FFmpeg (local), Higgsfield and Adobe (connected). Not installed in this session: Blender, DaVinci Resolve, CapCut, Upscayl, Whisper, ComfyUI. For those, the build sheets give manual steps.

## 5. Workflow order

1. Intake  2. Story + shot list  3. Higgsfield generation (approved only)  4. Blender VFX / parallax  5. Adobe photo prep + grade  6. Resolve or CapCut assembly  7. Sound mix (−14 LUFS)  8. Export  9. Social versions

## 6. Deliverables

- `shot_list.md` / `shot_list.csv`
- `sound_map.md`
- `generation_prompts.md`
- `build_resolve.md` + `timeline.edl` (preferred for a cinematic grade), `build_capcut.md` (quick social)
- `blender/*.py` (2.5D parallax shots)
- `adobe_prep.md`
- `licensing.md`
- `qa.md`
- `questions.md`
