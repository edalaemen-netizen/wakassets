# Sound map

Master: **−14 LUFS integrated, −1 dBTP**, 48 kHz (loudnorm in sound_design.py; verify with qc_check.py or the Fairlight loudness meter).

| Scene | Time | Ambience | Foley | Whooshes/swells | Risers | Impacts | Other SFX | Music ducking |
|---|---|---|---|---|---|---|---|---|
| 1. HOOK | 0.00–1.03 | gentle waves lapping + distant surf | water splashes, wet footsteps, laughs and breaths from the people on screen | 1 | 0 | 0 | heartbeat×2 | music −6 dB under natural-sound J-cuts (if --natsound) |
| 2. JOURNEY | 1.03–5.97 | underwater room tone + slow bubbles | bubbles, fin kicks | 5 | 0 | 0 | - | music muted 5.72–5.97 s (the gap); music −6 dB under natural-sound J-cuts (if --natsound) |
| 3. CLIMAX | 5.97–17.50 | underwater room tone + slow bubbles | bubbles, fin kicks | 3 | 1 | 1 | click×2 | music −6 dB under natural-sound J-cuts (if --natsound) |
| 4. PAYOFF | 17.50–20.00 | gentle waves lapping + distant surf | water splashes, wet footsteps, laughs and breaths from the people on screen | 0 | 0 | 0 | - | music −6 dB under natural-sound J-cuts (if --natsound) |

**Levels (relative to music):** whoosh -9 dB, riser -8 dB, impact -4 dB, splash -8 dB, swell -10 dB, click -12 dB, heartbeat -3 dB, tapestop -8 dB, rewind -12 dB

**Sources (in preference order):**
1. Synthesised SFX (sound_design.py, original) [FREE]
2. Your own clips' natural sound (`--natsound` J-cuts) [FREE]
3. Freesound (check each sound's CC licence; CC-BY needs credit), Pixabay, Mixkit, Zapsplat (free tier needs attribution) [FREE]: record every file in licensing.md
4. Higgsfield sound-effect search (search_sound_effects / download_sound_effect) [PAID/plan: check before use]

Ambience and foley beds are not synthesised: pick them from the free sources above and place them at −18 to −24 dB under the music.
