# The Pro Playbook: cinematic travel hype editing

This playbook combines editing practice from courses, tutorials and industry guides (sources at the bottom) with what
we **measured** in two reference reels (`maldives-reel-breakdown.md`, `mamon-reel-breakdown.md`). Each rule
says which tool or flag of this skill applies it. When a source gave a number without evidence, it is marked
*(guideline)*; test it against the user's own results.

---

## 1. Story first (the editor's job #1)

**Structure every reel as hook → body → payoff.**

| Beat | Duration | Rule | Skill |
|---|---|---|---|
| **Hook** | 0–3 s, ideally the first second | Stop the scroll: a face in the lens, a peak action moment, a bold on-screen question or claim, or a striking visual contrast. Many sources put the hook in the first 1–3 s. Question and story hooks reportedly suit the Instagram audience better than shock hooks *(guideline)* | `hook` role, `--hook-text`, day story |
| **Body** | the bulk | One idea per chapter. Give the viewer a **new reason to keep watching every few seconds**: a new location, a new burst, a drop, a reveal. Sources range from "a visual change every 2–3 s" to "an attention spike every 5–7 s" *(guideline)* | chapters, mini bursts every 2–4 bars, white flashes |
| **Payoff** | last 2–4 s | Land on emotion (a smile, the group, a sunset), not on information. Make it loop cleanly into the start | `outro` / `finale`, white or black fade |

**Storytelling rules this skill applies:**
1. **Show people early.** Faces create attachment, so open with a face (day story) or reach the people burst within 10 s (pulse).
2. **Make time move forward.** Morning → night, arrival → departure. Order shots by **capture time** (`taken` in the casting).
3. **Every chapter has one theme.** The two reels used ocean, people, place, food, water play and golden hour.
4. **Contrast drives energy:** quiet then loud, slow then fast, underwater then surface, wide then close.
5. **Spend the best shot once, at the drop.** The second-best goes at the hook, the third-best at the finale.
6. **Length:** Reels between 15 and 60 s, with sources disagreeing on the sweet spot (30–45 s versus up to 60 s). Both references are about 60 s *(guideline)*. Cut shorter (`--length 35`) when the footage is thin.
7. **Use few transitions.** Several 2026 guides warn that stacking effects reduces clarity: one or two signature transitions, used with purpose, beat ten random ones.

## 2. Picking the right shots (logging and selects)

A professional workflow goes **log → selects → stringout → draft**. `curate.py` does the log and selects automatically; Claude's board review is the editor's pass.

- **Technical filter first:** remove anything blurry, badly exposed, accidentally tilted or duplicated (`reject`). Courses agree you eliminate on technical grounds before judging content.
- **Story decides next:** keep what serves the story you're telling, not just pretty shots.
- **Variety:** viewers notice repeated shots and angles. Pros shoot "5×5×5" (5 shots, 5 angles, 5 focal lengths) and want **wide, medium and close** of each moment. The curator flags thin themes in a shoot list.
- **Motion inside the frame** reads as energy in flashes. A static frame in a 2-frame flash reads as a glitch.
- **Horizon:** a tilted horizon looks like a mistake unless the tilt is clearly deliberate (>15° or a moving shot). The curator now measures tilt and flags it.
- **High frame rate clips** (50/60/120 fps) are slow-motion and speed-ramp material. The curator records `fps` and tags them `slowmo`.
- **Natural sound:** clips with loud real sound (laughter, splashes, cheers) are tagged `natsound` and can be mixed under the music.

## 3. Cutting

| Technique | What it is | Rule | Skill |
|---|---|---|---|
| **Cut on the beat, but not every beat** | Cuts land on beats or half-beats | Cutting on every beat is a beginner pattern. Vary between ½, 1 and 2 beats. Both references sit at about 80 % half-beat sync, not 100 % | `grid_cuts` pattern lists |
| **Progressive rhythm** | Cut lengths accelerate, then release | Setup → acceleration → release → pause → payoff | flash bursts with ease-out |
| **Flash cuts** | 1–3 frame shots | Use them in bursts, and land each burst on a hero | `burst()` |
| **Cut on action / match on action** | Cut in the middle of a movement, and let the motion continue in the next shot | Keep the motion direction continuous across the cut. Called the biggest trend among travel creators | `--match-cuts` (curator measures motion direction) |
| **Graphic match cut** | Similar shape, colour or line across two shots | Use a hand on the left of frame, then a palm frond on the left; or blue water, then blue sky | colour-continuity ordering |
| **Speed ramp** | Fast → slow (or slow → fast) inside one shot | Put the slow-motion peak exactly on the beat and the ramp during the beat before it. Best on 60 fps or faster sources; ramping 24/30 fps footage looks stuttery | `ramp` effect, `slowmo` tag |
| **J-cut / L-cut** | The next shot's sound starts before its picture (J), or the last shot's sound carries over (L) | Bring in the next scene's natural sound a few frames early to smooth a transition | `--natsound` (J-cut offset) |

## 4. Transitions and VFX (use sparingly)

| Effect | Where | Skill |
|---|---|---|
| **White flash frame** (2 frames) | Chapter dividers, plunges into water (Mamon reel ×8) | `white_flash()` |
| **Whip pan / spin with motion blur** | Moving between places | `spin` |
| **Zoom-through** | Zoom in to the end of shot A, zoom out of shot B: energy on a beat | `zoomthru` |
| **Punch-in + shake on the drop** | Impact moment | `punch`, `shake` |
| **RGB split / glitch** (1–2 frames) | Inside flash bursts | `rgbsplit` |
| **Cinematic bars** | The breath before the drop | `bars` |
| **Light leak** | A warm, nostalgic transition (golden-hour chapters) | `leak` |
| **Film texture**: grain, halation, vignette | Overall look; grain makes digital footage feel "more human" (2026 creator trend), halation glows highlights warmly | `--film` |
| **Kinetic text** | The hook question in the first 2.5 s; a location title on the opener | `--hook-text`, `--title` |

## 5. Sound design (half of what makes it feel "cinematic")

**Layer it in three tiers:**
1. **Foundation**: the music, plus optional natural sound or ambience from the clips.
2. **Movement**: whooshes on whips, spins and flashes; **reverse swells** into white flashes.
3. **Emotion**: a **riser into an impact** for reveals and the drop. This is the standard combination.

**Rules this skill applies:**
- Time each whoosh to the motion it accompanies. Its peak lands **on** the cut, so it starts slightly before.
- **"The gap"**: mute the music for half a beat just before the drop. The silence makes the drop hit harder (common trailer trick).
- **Underwater**: put a low-pass on the music (~450 Hz). **Surfacing**: open the filter in steps into the drop. Both measured in the Mamon reel.
- **J-cut natural sound**: lead the next clip's real sound (laughter, splash) in 0.25 s early, ducked about 12 dB under the music.
- Use a **shutter click** to start photo-flash bursts.
- **Master to about −14 LUFS integrated, true peak −1 dBTP**, so the platform doesn't turn the volume down. Done with `loudnorm`.
- **Avoid clashes:** keep SFX 4–10 dB under the music, keep low end only on the impact, and put a limiter on the master.

## 6. Colour grading

| Look | Recipe | Skill |
|---|---|---|
| **Teal and orange** | Shadows and cool areas toward teal (sky, water); highlights and **skin toward orange**. It suits travel because nature is cyan/blue and skin is orange. **Caution:** it can turn people too orange, so protect skin | `--grade teal-orange` |
| **Pulse (Maldives)** | Cool teal matte: lifted blacks (~0.14), whites rolled off (~0.75–0.93), saturation +20 % | `--grade pulse` |
| **Day arc (Mamon)** | Cool and punchy in the morning and underwater, warm and airy by sunset | `--grade day` |
| **Film** | Lifted blacks, soft highlights, grain, halation, slight vignette | `--film` (on top of any grade) |
| **Copy a reference** | Measure → match black/white points, saturation and tints | `--grade-ref report.json` |

**Order of operations** (as colourists do it):
1. Balance and correct.
2. Apply the creative look.
3. Add texture (grain, halation).

Never grade until skin looks wrong. Check a people shot, not only a landscape.

## 7. Export (platform delivery)

| Setting | Value |
|---|---|
| Resolution | 1080×1920, 9:16 |
| Frame rate | 30 fps (or the source rate) |
| Codec | H.264 High profile, yuv420p |
| Bitrate | 8–15 Mbps VBR. Low bitrate, not resolution, is usually what makes uploads soft. The skill uses CRF 18, capped at 16 Mbps |
| Audio | AAC stereo, 48 kHz, 192 kbps, −14 LUFS, −1 dBTP |
| Safe zone | Keep text and key action inside the **centred 1080×1420** area. The UI covers the top, the bottom and the right edge |

## 8. QC checklist before delivery (`scripts/qc_check.py` automates most of it)

- [ ] The hook lands in ≤1.5 s, and the first frame is not black or white
- [ ] Loudness is −14 ±1 LUFS and true peak ≤ −1 dBTP
- [ ] Picture and audio durations match (no drift)
- [ ] No shot is reused more than 4–5 times; no two identical shots back to back
- [ ] Cut rate per quarter rises toward the drop and keeps energy after it
- [ ] Text sits inside the safe zone
- [ ] No unintended black frames or stuck frames
- [ ] Skin tones look natural on people shots

---

## Sources
- Travel reel trends 2026 (beat-synced transitions, speed ramps anchored to audio, match cuts, restraint, zoom/wave, paper-tear overlays, length):
  [vidio.ai](https://www.vidio.ai/blog/article/best-travel-video-editing-tools-social-media) ·
  [insideeditors.com](https://insideeditors.com/instagram-video-editing-effects/) ·
  [aaryaedits.com](https://aaryaedits.com/trending-reels-editing-ideas/) ·
  [tripshepherd.com](https://www.tripshepherd.com/blog/how-to-create-viral-travel-videos-for-instagram-and-tiktok) ·
  [domer.io](https://domer.io/blog/trending-transitions-tiktok-instagram-reels) ·
  [donivo.app](https://donivo.app/blog/instagram-reels-trends) ·
  [aaapresets.com](https://aaapresets.com/blogs/video-editing-tips/top-5-video-transitions-to-boost-engagement-in-reels-and-tiktoks-in-2025) ·
  [increditors.com](https://increditors.com/video-editing-for-travel-lifestyle-creators-2026-guide/) ·
  [m4editor.com](https://m4editor.com/instagram-reels-editing-trends-2026-pro-tips-alight-motion-3d-video-editing-hacks-49/) ·
  [rustourismnews.com](https://www.rustourismnews.com/2026/11/23/how-travel-reels-make-people-pick-one-place-over-another/)
- Sam Kolder style (transitions plus cinematic visuals, tight editing, text quiver, music by mood):
  [Musicbed](https://musicbed.com/articles/?p=4855) ·
  [Recapio breakdown](https://recapio.com/digest/how-to-edit-like-sam-kolder-kold-my-year-2016-transitions-text-effects-color-grading-more-by-justin-) ·
  [Glyph](https://glyphtech.com/a/blog/glyph-x-sam-kolder-collab) ·
  [Artlist: editing style](https://artlist.io/blog/video-editing-styles/)
- Sound design (3-tier layering, riser into impact, reversed whooshes, J-cut sound, EQ layers):
  [Artlist: sound design tips](https://artlist.io/blog/tips-that-will-take-your-sound-design-to-the-next-level/) ·
  [Artlist: SFX](https://artlist.io/blog/sound-effects-for-videos-essential-tips-for-dynamic-sound-design/) ·
  [Ableton: impacts](https://www.ableton.com/en/blog/learn-how-to-make-high-impact-sounds-for-movies-and-trailers/) ·
  [Pixflow: layering](https://pixflow.net/blog/sound-effects-layering) ·
  [World Nomads: travel sound](https://worldnomads.com/create/learn/film/using-sound-design) ·
  [Mediarte course](https://mediarte.be/fr/formations/sound-design-for-filmmaking)
- J-cuts and L-cuts: [Adobe](https://www.adobe.com/creativecloud/video/discover/j-cut-and-l-cut) ·
  [Epidemic Sound](https://www.epidemicsound.com/blog/j-cuts-and-l-cuts/) · [Vimeo](https://vimeo.com/blog/post/j-cuts-l-cuts)
- Colour: [Adobe: orange and teal](https://www.adobe.com/creativecloud/video/hub/features/why-use-orange-teal-grading) ·
  [PetaPixel](https://petapixel.com/2017/02/23/orange-teal-look-popular-hollywood/) ·
  [Shotkit](https://shotkit.com/teal-orange-look/) ·
  [Post Village: grading a travel video](https://thepostvillage.squarespace.com/blog/how-to-color-grade-a-travel-video-davinci-resolve-16-tutorial)
- Film look (grain, halation, light leaks): [No Film School](https://nofilmschool.com/make-it-look-worse-on-purpose-the-art-of-stylized-imperfection-in-after-effects) ·
  [CapCut: grain trend 2026](https://www.capcut.com/create/film-grain-overlay-human-digital-videos) ·
  [Digital Production: halation](https://digitalproduction.com/2024/01/30/halation-and-diffusion-on-the-hunt-for-the-ultimate-film-look/) ·
  [PremiumBeat: light leaks and grain](https://www.premiumbeat.com/blog/video-editing-light-leaks-film-grain)
- Speed ramps (slow-motion peak on the beat, high-fps sources): [Motion Array](https://motionarray.com/premiere-pro/premiere-pro-speed-ramping-tutorial/) ·
  [FlexClip](https://www.flexclip.com/learn/speed-ramp.html) · [Kapwing](https://kapwing.com/resources/how-to-use-the-speed-ramp-effect)
- Match cuts and cutting on action: [StudioBinder](https://www.studiobinder.com/blog/match-cut/) ·
  [Videomaker](https://www.videomaker.com/how-to/editing/editing-technique/what-are-match-cuts-and-how-are-they-used/) ·
  [Adorama](https://www.adorama.com/alc/editing-cuts-in-video/) · [Wikipedia](https://en.wikipedia.org/wiki/Match_cut)
- Hooks and retention: [Socialync: hook-body-payoff](https://www.socialync.io/blog/short-form-video-structure-guide-2026) ·
  [Terra Market Group: 30 hooks](https://www.terramarketgroup.com/blog/short-form-video-retention-hooks-2026-30-tested-opening-patterns-for-reels-tiktok-and-shorts) ·
  [yiha.ai: hook timing](https://yiha.ai/blogs/hook-timing-in-short-form-video-first-3-seconds-retention-rules) ·
  [gpt.social: scripting](https://gpt.social/blog/how-to-script-short-form-videos-2026)
- Selecting shots: [O'Reilly, *Grammar of the Edit*, ch. 4](https://www.oreilly.com/library/view/grammar-of-the/9781000914306/xhtml/chapter4.xhtml) ·
  [CineD: Tom Cross workflow](https://cined.com/?p=311838) · [MIT screening guide](https://web.mit.edu/techtv/videoprodguide/screening.html) ·
  [Kapwing: B-roll 5×5×5](https://kapwing.com/resources/how-to-shoot-and-edit-great-b-roll-footage) ·
  [No Film School: AI logging](https://nofilmschool.com/let-ai-log-organize-footage)
- Export and loudness: [CapCut: bitrate](https://www.capcut.com/resource/best-bitrate-for-instagram-reels) ·
  [Kinemaster](https://kinemaster.com/blog/optimize-for-instagram-reels) ·
  [Adobe community](https://community.adobe.com/questions-729/what-are-the-actual-best-video-sequence-export-settings-for-instagram-1413202) ·
  [DaVinci Resolve Club](https://davinciresolveclub.com/davinci-resolve-instagram-reels-export-settings.md)
