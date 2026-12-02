# Creative directions: Rasdhoo

Footage: 5 assets (5 photos, 0 videos), 3 people shots, 1 underwater, 0 golden hour, span 0.0 h.

## DIRECTION A: I Didn't Expect Rasdhoo

**In 5 lines**
1. Story: 'What I did not expect' reveal: expectation (calm, ordinary) … the reveal shot, held
2. Camera: whip pan, FPV dive, handheld shake, rack focus (+3 more)
3. Light & colour: analog Kodak emulation; moody opening that opens into sunlight
4. Rhythm: smash cut, crossfade through a colour; hype 0.25-0.5 s / emotional 1.5-2.5 s
5. VFX & sound: film burn, a whisper of natural sound in total sile…; tropical house (100-115 BPM)

**Mood keywords:** flat, raisedeyebrow, sunny, marimba, analog, Kodak

- **Story:** 'What I did not expect' reveal. Structure: expectation (calm, ordinary) → small surprises → the big reveal on the drop → new normal. Emotional curve: flat → raised eyebrow → wow → grin. Hook: on-screen line 'I didn't expect this…' (lands within 2 s). Ending image: the reveal shot, held. Text style: one line per surprise.
- **Camera style (7 moves, never twice in a row):** whip pan (fast, FFmpeg (built in spin) / Resolve); FPV dive (fast, AI generation); handheld shake (fast, FFmpeg (built in shake)); rack focus (slow, Resolve (blur keyframes) / AI generation); top-down (slow, real overhead/drone shot / AI generation); slow-motion float (slow, FFmpeg speed ramp / RIFE interpolation); reveal from behind an object (medium, AI generation / Resolve mask)
- **Light & colour:** analog Kodak emulation: warm skin, golden highlights, rich reds, gentle roll-off. Light: natural, warm, 4800K, grain fine. Arc: moody opening that opens into sunlight. skin protected: hue qualifier on skin, highlights warm ≤ +7, no orange push. Recipe: `--grade kodak-warm` + `--film`
- **Edit rhythm:** cuts beat-synced hard cut, smash cut, cut on action, jump cut; transitions crossfade through a colour, shutter flash, light leak flash, split screen (each ≤ 3 times, never 3 in a row); durations hype 0.25-0.5 s / emotional 1.5-2.5 s
- **VFX ideas:** film burn; light streaks; freeze-frame with sound drop; double exposure; colour pop on a single object. **Surprise:** a whisper of natural sound in total silence before the drop
- **Sound:** tropical house (100-115 BPM; music from Uppbeat / Pixabay Music (tropical house), licence logged). Layers: ambience bed (place) · foley (actions) · whooshes on transitions · riser → impact on the drop · music ducked −6 dB under natural sound / voice
- **Why this works for your trip:** For Rasdhoo: 5 assets with 3 people shots and 1 place shots; tropical house gives it a different heartbeat.

## DIRECTION B: Dear Rasdhoo

**In 5 lines**
1. Story: A letter to someone: 'Dear …' opening … the sign-off line over the final still
2. Camera: handheld shake, pull-out, slow-motion float, rack focus (+3 more)
3. Light & colour: soft pastel dream; warm start cooling toward blue at the end
4. Rhythm: L cut, glitch; mostly 1.5-3 s, one 0.3 s burst at the peak
5. VFX & sound: sky replacement (only on request, sun direction matched), a freeze-frame where the music drops to …; orchestral (60-100 BPM)

**Mood keywords:** intimate, open, strings, swell, soft, pastel

- **Story:** A letter to someone. Structure: 'Dear …' opening → what I saw → what I felt (drop) → what I'll keep → signature. Emotional curve: intimate → open → overwhelming → tender. Hook: handwritten-style line 'Dear …' over the first image (lands within 2 s). Ending image: the sign-off line over the final still. Text style: letter lines, lowercase, one per scene. Needs from you: the user writes 4-6 letter lines (or records them as voiceover).
- **Camera style (7 moves, never twice in a row):** handheld shake (fast, FFmpeg (built in shake)); pull-out (slow, FFmpeg zoom / Resolve); slow-motion float (slow, FFmpeg speed ramp / RIFE interpolation); rack focus (slow, Resolve (blur keyframes) / AI generation); orbit (slow, AI generation / Blender); 2.5D parallax (slow, Blender (scripts) / FFmpeg push-in fallback); drone-style rise (slow, AI generation / real drone footage)
- **Light & colour:** soft pastel dream: bright, low contrast, gentle saturation, airy highlights. Light: soft, diffused, overexposed feel, 5500K, grain none. Arc: warm start cooling toward blue at the end. skin protected: hue qualifier on skin, highlights warm ≤ +7, no orange push. Recipe: `--grade pastel-dream`
- **Edit rhythm:** cuts beat-synced hard cut, L cut, J cut, contrast cut; transitions glitch, white flash, zoom through, time warp (each ≤ 3 times, never 3 in a row); durations mostly 1.5-3 s, one 0.3 s burst at the peak
- **VFX ideas:** sky replacement (only on request, sun direction matched); map animation between places; speed lines on action; particles (dust, sand, petals); lens flare sweep. **Surprise:** a freeze-frame where the music drops to silence for one beat
- **Sound:** orchestral (60-100 BPM; music from YouTube Audio Library (orchestral), licence logged). Layers: ambience bed (place) · foley (actions) · whooshes on transitions · riser → impact on the drop · music ducked −6 dB under natural sound / voice
- **Why this works for your trip:** For Rasdhoo: faces and voices carry the emotion; orchestral gives it a different heartbeat.

## DIRECTION C: Rasdhoo Diary

**In 5 lines**
1. Story: Voiceover diary: Day 1 … a quiet last line over the final image
2. Camera: whip pan, Dutch tilt, 2.5D parallax, drone-style rise (+3 more)
3. Light & colour: vintage 16mm; cool daylight warming into golden payoff
4. Rhythm: match cut (shape), whip pan; mostly 1.5-3 s, one 0.3 s burst at the peak
5. VFX & sound: ghost trail, time-warp: the world speeds up while one…; ambient field recording (free BPM)

**Mood keywords:** intimate, curious, raw, waves, vintage, 16mm

- **Story:** Voiceover diary. Structure: Day 1 → small discoveries → the moment it changed (drop) → last day → what I'm taking home. Emotional curve: intimate → curious → euphoric → reflective. Hook: the first spoken line over a face (lands within 2 s). Ending image: a quiet last line over the final image. Text style: subtitles of the voiceover (Whisper). Needs from you: record a 30-45 s voiceover (phone is fine); Whisper subtitles.
- **Camera style (7 moves, never twice in a row):** whip pan (fast, FFmpeg (built in spin) / Resolve); Dutch tilt (medium, Resolve (rotation 8-12°)); 2.5D parallax (slow, Blender (scripts) / FFmpeg push-in fallback); drone-style rise (slow, AI generation / real drone footage); slider move (slow, FFmpeg (crop pan) / Resolve); orbit (slow, AI generation / Blender); gimbal glide (slow, AI generation / real clip)
- **Light & colour:** vintage 16mm: faded blacks, warm mids, gate weave feel, strong grain and halation. Light: natural, slightly warm, 4500K, grain heavy. Arc: cool daylight warming into golden payoff. skin protected: hue qualifier on skin, highlights warm ≤ +7, no orange push. Recipe: `--grade vintage-16mm` + `--film`
- **Edit rhythm:** cuts beat-synced hard cut, match cut (shape), invisible cut with a wipe, L cut; transitions whip pan, white flash, zoom through, mask reveal (each ≤ 3 times, never 3 in a row); durations mostly 1.5-3 s, one 0.3 s burst at the peak
- **VFX ideas:** ghost trail; screen replacement; floating text in 3D space; 2.5D photo depth; time-lapse blend. **Surprise:** time-warp: the world speeds up while one person stays real-time
- **Sound:** ambient field recording (free BPM; music from your own clips + Freesound beds, licence logged). Layers: ambience bed (place) · foley (actions) · whooshes on transitions · riser → impact on the drop · music ducked −6 dB under natural sound / voice
- **Why this works for your trip:** For Rasdhoo: faces and voices carry the emotion; ambient field recording gives it a different heartbeat.

## My pick and why

**Direction A: I Didn't Expect Rasdhoo**: For Rasdhoo: 5 assets with 3 people shots and 1 place shots; tropical house gives it a different heartbeat. It needs nothing extra from you.

**Which one should I build: A, B or C? Or should I blend them (e.g. story from A, look from B, sound from C), or propose 3 new ones?**
