# Titles and subtitles

Platform 9:16: safe zone centre 1080×1420 (keep 250 px clear at the top, 250 px at the bottom; the right 120 px hold the like/comment buttons).

| In | Out | Text | Style | Font | Size | Animation | Position |
|---|---|---|---|---|---|---|---|

## Subtitles (Whisper)

1. Export the dialogue/voiceover stem (or the final mix) as WAV.
2. Whisper (free, local): `whisper mix.wav --model small --language <lang> --output_format srt` (or faster-whisper). Not installed in this cloud session: run it on your PC.
3. Accuracy check: read every line against the audio; fix names, places and numbers by hand; never auto-translate names; keep 1-2 lines, ≤ the max characters per line, 1-6 s per subtitle, ≥ 2 frames gap.
4. Style: Inter SemiBold/ExtraBold, white, 2-3 px dark outline or 60 % black box; position per platform below.

| Platform | Size | Position | Max chars per line |
|---|---|---|---|
| 9:16 | 52 px | bottom of the safe zone (y ≈ 1520) | 32 |
| 1:1 | 44 px | y ≈ 940 | 36 |
| 16:9 | 54 px | y ≈ 950 | 42 |
