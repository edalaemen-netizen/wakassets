# SFX cue map (timecoded)

Mix: voice first · music ducked 4-8 dB under voice / natural sound · SFX peaks never above music peaks · −14 LUFS integrated, −1 dBTP. Levels are relative to the music (0 dB).

| Timecode | Layer | Sound | Source | Level | EQ | Reverb | Syncs with |
|---|---|---|---|---|---|---|---|
| 00:00:00–00:01:01 | ambience | place ambience bed (hook) | Freesound: 'tropical birds morning ambience', Pixabay: 'island wind palms' | -22 dB | HPF 120 Hz, gentle high shelf −2 dB | none | hook section |
| 00:00:00 | foley | leaves / wind detail | Freesound: 'palm leaves rustle wind' | -24 dB | HPF 100 Hz | match the space (outdoor: none) | shot 1 |
| 00:01:01–00:05:29 | ambience | ocean ambience bed (build) | Freesound / Pixabay: 'gentle ocean waves shore close' | -22 dB | HPF 120 Hz, gentle high shelf −2 dB | none | build section |
| 00:01:02 | design | camera shutter click | generated | -12 dB | HPF 1.5 kHz | none | event at 1.07 s |
| 00:01:02 | design | whoosh peaking on the cut | generated (sound_design.py) | -9 dB | HPF 300 Hz, LPF 7 kHz | short plate, 10 % wet | event at 1.07 s |
| 00:03:23 | foley | bubbles + muffled movement | Freesound: 'underwater bubbles diver' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 3 |
| 00:05:00 | design | reverse cymbal into the drop | Freesound: 'reverse cymbal' (or generated swell) | -12 dB | HPF 500 Hz | none | 1 bar before the drop |
| 00:05:00 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 4 |
| 00:05:22–00:05:29 | silence | the gap: music muted half a beat | edit | −∞ dB | - | - | right before the drop |
| 00:05:29–00:06:28 | music transition | underwater low-pass 450 Hz | edit | 0 dB | LPF 450 Hz | - | underwater shots |
| 00:05:29 | foley | bubbles + muffled movement | Freesound: 'underwater bubbles diver' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 5 |
| 00:05:29–00:09:26 | ambience | ocean ambience bed (peak) | Freesound / Pixabay: 'gentle ocean waves shore close' | -22 dB | HPF 120 Hz, gentle high shelf −2 dB | none | peak section |
| 00:05:29 | design | impact + sub on the drop | generated | -4 dB | boost 50-60 Hz +2 dB, LPF 8 kHz | short room 15 % | event at 5.97 s |
| 00:05:29 | design | riser ending exactly on the drop | generated | -8 dB | HPF 200 Hz | none (dry) | event at 5.97 s |
| 00:05:29 | music transition | DROP: full mix in | music | 0 dB | - | - | DROP at 5.97 s: accent, punch, impact |
| 00:07:12 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 7 |
| 00:09:26–00:13:27 | ambience | ocean ambience bed (climax) | Freesound / Pixabay: 'gentle ocean waves shore close' | -22 dB | HPF 120 Hz, gentle high shelf −2 dB | none | climax section |
| 00:10:02 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 12 |
| 00:11:16 | design | camera shutter click | generated | -12 dB | HPF 1.5 kHz | none | event at 11.53 s |
| 00:11:16 | design | whoosh peaking on the cut | generated (sound_design.py) | -9 dB | HPF 300 Hz, LPF 7 kHz | short plate, 10 % wet | event at 11.53 s |
| 00:11:28 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 15 |
| 00:13:06 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 17 |
| 00:13:06 | design | whoosh peaking on the cut | generated (sound_design.py) | -9 dB | HPF 300 Hz, LPF 7 kHz | short plate, 10 % wet | event at 13.20 s |
| 00:13:27–00:16:13 | ambience | ocean ambience bed (breath) | Freesound / Pixabay: 'gentle ocean waves shore close' | -18 dB | HPF 120 Hz, gentle high shelf −2 dB | none | breath section |
| 00:13:27 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 18 |
| 00:13:27 | music transition | breath: music −4 dB, room for ambience | music | -4 dB | - | - | breath held 13.90–16.43 s (planned: music −4 dB) |
| 00:16:13–00:17:27 | ambience | ocean ambience bed (climax) | Freesound / Pixabay: 'gentle ocean waves shore close' | -22 dB | HPF 120 Hz, gentle high shelf −2 dB | none | climax section |
| 00:17:13 | design | camera shutter click | generated | -12 dB | HPF 1.5 kHz | none | event at 17.43 s |
| 00:17:13 | design | whoosh peaking on the cut | generated (sound_design.py) | -9 dB | HPF 300 Hz, LPF 7 kHz | short plate, 10 % wet | event at 17.43 s |
| 00:17:27–00:20:00 | ambience | ocean ambience bed (outro) | Freesound / Pixabay: 'gentle ocean waves shore close' | -18 dB | HPF 120 Hz, gentle high shelf −2 dB | none | outro section |
| 00:17:27 | foley | water movement around the body | Freesound: 'wading water movement' | -20 dB | HPF 100 Hz | match the space (outdoor: none) | shot 22 |

**Mix check:** all SFX sit below the music; ducking and loudness built in
