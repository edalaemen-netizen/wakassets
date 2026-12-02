# Test run: 5 sample photos → "Rasdhoo" (countdown, 20 s, 9:16)

**Input:** 5 photos (720p frames from the user's Maldives reel), the reel's audio as stand-in music, and a partial
brief (`brief.json`: trip name, platform, length, logline). **Nothing paid ran. No video was rendered.**

| Step | Result |
|---|---|
| 1. Intake | 5 photos inventoried (no GPS, landscape 1280×720). Open questions: **music mood, people** (`questions.md`) |
| Editor's review | Fixed 2 machine mistakes: the turtle had been cast as "pause" and the painted plate as "establishing". Recast: hook = laughing man in the sea, drop = fish school, finale = hammock at the end of the day |
| 2. Story | Pitch ranking with 5 photos: countdown 0.25 > colour 0.24 > film roll 0.21 (rewind dropped to 0.06 once it required videos). Concept: **countdown 5 → 1**, where the drop is #1. Logline: "five moments that made us skip the resorts and live the island like locals". Acts: hook 0–1.0 s → journey 1.0–6.0 s → climax 6.0–17.5 s → payoff 17.5–20 s |
| 3. Shot list | 34 shots, each with beat, camera move, transition, speed, VFX (effect · layers · intensity), SFX, tool, FREE/PAID |
| 4–5. Rhythm and colour | 123 BPM grid, the gap before the drop; base look `pulse` + Resolve and CapCut values; per-scene adjustments (people → sea → underwater → sea) |
| 6. VFX | Push-ins, dim for numerals, zoom-throughs, punch + shake + white pop on the drop, fade to black |
| 7. Sound | Sea ambience → underwater room tone → sea; heartbeat intro, whooshes per number, riser → impact; −14 LUFS |
| 8. Generation | 5 animate-the-photo prompts (faces → Hailuo, scenes → Seedance; free route first) + **1 missing shot** (B-roll texture, references = the 2 sea-surface photos, no people, no invented landmarks) |
| 9. Deliverables | All files in this folder, plus 2 Blender parallax scripts (plate and turtle; faces are animated instead) |
| QA | Hook ✔, pacing ✔, colour match ✔, platform ✔. **Repetition WARN** (5 photos fill 20 s, ×21 reuse). **Licensing FAIL**: the music licence is unverified, so swap it or confirm it. Weakest shots: all 5 are 720p (upscale), the hammock photo is held 2.5 s (animate it) |

## Look enhancement + animation guard (added in the second upgrade)
| Step | Result |
|---|---|
| Consent and identification | The 2 photos with people (IMG_007, IMG_011) show **strangers from the reel**: nobody is identified and no consent is recorded, so both are **BLOCKED** with reasons. They use the still with a parallax or Ken Burns move instead |
| Approval | The 3 people-free stills (plate, turtle, fish) were approved at level `none`. Their approval is marked **"SIMULATED FOR THIS TEST - not a real user approval"**, because only the user can approve |
| Plan | 3 image-to-video requests built from the approved stills; test clip first = #0; seeds logged as "n/a" (Seedance has no seed) |
| Quality gate demo | Fed a deliberately **wrong** real clip (a manta ray, `VID_012`) for the turtle still → sheet `gate_IMG_006_try1.jpg`; Claude's score **1/10** → "regenerate, attempt 2 of 3". Re-scoring without a new clip was refused. The face-count flag was a false alarm (the turtle shell was read as a face): flags support the visual score, they don't replace it |
| Log | `animation_log.json`, plus the "Animated shots log" in `licensing.md` (model, seed, level, attempts, score, status, prompts) |
| People prompt | `illustration_people_prompt.md`: what a prompt with the verbatim positive and negative blocks and "Person A" (never a name) looks like. **Illustration only** |

**What a real run needs from the user:** the music mood and track (with its licence), the people's names and consent,
and more assets (25+). Or approve the paid animations and the missing B-roll after seeing the credit estimate.

## Creative Direction Engine (third upgrade)
`creative_directions.md`: 3 directions for these 5 photos, each with a different story, look family, sound, transitions, light arc and VFX:
- **A:** "I Didn't Expect Rasdhoo": a reveal story, Kodak warm look, tropical house.
- **B:** "Dear Rasdhoo": a letter, pastel dream look, orchestral.
- **C:** "Rasdhoo Diary": a voiceover diary, vintage 16mm look, ambient field recording.

My pick is A, because it needs nothing extra from the user. The first version of the engine returned **no directions at all** for 5 photos, silently. This is fixed with realistic minimums and labelled STRETCH fallbacks.

## Editing, VFX + SFX, prompt cards (fourth upgrade)
Direction A ("I Didn't Expect Rasdhoo": reveal story, kodak-warm, tropical house) was picked and re-planned at 20 s.

| File | What it shows |
|---|---|
| `edit_plan.md` / `.csv` | Sections (hook / build / peak / climax / breath / outro) with mm:ss:ff timecodes; a 15-column shot-by-shot table; techniques used; the pacing check |
| `titles_subtitles.md` | Hook text and title: font, size, animation, timing, safe zone; Whisper subtitle steps and per-platform style |
| `build_premiere.md`, `build_any_editor.md` | Track layout, effect names and keyframe values; EDL / CSV route for any editor |
| `versions.md` | Main cut, teaser shot list, focus point and 9:16 / 1:1 / 16:9 crops for each clip |
| `vfx_plan.md` | Every effect with tool, layers, parameters, intensity, duration, fallback and why; rule check |
| `sfx_cues.md` | Timecoded ambience, foley, design, UI/text, music transitions and silence, with source, dB, EQ and reverb |
| `prompt_cards.md`, `master_prompt_sheet.md` | 4 cards (3 animated photos and 1 missing establishing shot): image and video prompts, SAFE/BOLD, negative, settings, QC, fallback, fix list, tool adaptation |

The breath section is held 2–5 s on a photo with a Ken Burns move (no clip in this tiny gallery is long enough). The people photos stay blocked, so there are no people cards. **No video was rendered and nothing paid ran.**

## Blender motion references (fifth upgrade)
`motion_refs/`: 4 motion references (3 animated photos + 1 missing shot), each a Blender script for a grey blockout video that carries only the camera movement, plus `motion_refs.md` with the Higgsfield request (Seedance omni-reference: start photo + motion video + prompt). The two photos with people are still blocked, so no mannequin shot exists here. `prompt_cards.md` now lists the MOTION-REF prompt first and keeps the text-only prompts as fallback. **No generation ran, nothing paid.** `selftest.py` section 11 plans 182 person specs (every action × move × aspect), the object proxies and every camera move, and checks consent, labels and prompt limits.
