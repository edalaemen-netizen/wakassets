"""Sound design for Pulse edits: synthesised SFX + the music treatment, mixed with ffmpeg.

Measured from the two reference reels:
  * The Maldives reel muffles the music (low-pass) on underwater shots.
  * The Mamon Island reel muffles the music for a whole ~8 s underwater sequence, then OPENS the filter
    in steps as the camera breaks the surface, with noisy transients (splash/whoosh/impact) at the drop,
    on whip pans and on the white flash frames between chapters.

Every SFX is generated with ffmpeg (no sample packs needed), so the skill works offline:
  whoosh  - band-passed pink noise swell (whips, spins, white flashes, burst starts)
  riser   - noise + rising tone, ~2 s into the drop
  impact  - sub boom + click on the drop
  splash  - bright noise burst when the camera plunges into the water
"""
import os, subprocess

SFX_SPECS = {
    "whoosh": ("anoisesrc=d=0.45:c=pink:a=0.9,highpass=f=500,lowpass=f=5000,"
               "afade=t=in:d=0.28:curve=exp,afade=t=out:st=0.28:d=0.17", 0.45),
    "riser": ("anoisesrc=d=2.0:c=white:a=0.5,highpass=f=1500[n];"
              "aevalsrc='0.35*sin(2*PI*(220+380*t*t)*t)':d=2.0[s];[n][s]amix=inputs=2:normalize=0,"
              "afade=t=in:d=1.9:curve=exp", 2.0),
    "impact": ("aevalsrc='0.95*sin(2*PI*52*t)*exp(-3.2*t)+0.4*sin(2*PI*104*t)*exp(-6*t)':d=1.4[b];"
               "anoisesrc=d=0.08:c=white:a=0.6[c];[b][c]amix=inputs=2:normalize=0,lowpass=f=6000", 1.4),
    # reverse swell: a whoosh played backwards, so it GROWS into the cut (white flashes, light leaks)
    "swell": ("anoisesrc=d=0.9:c=pink:a=0.9,highpass=f=300,lowpass=f=7000,"
              "afade=t=in:d=0.12,afade=t=out:st=0.15:d=0.75:curve=exp,areverse", 0.9),
    # camera shutter click: the start of a photo-flash burst
    "click": ("anoisesrc=d=0.06:c=white:a=1,highpass=f=2500,afade=t=out:st=0.004:d=0.05[a];"
              "aevalsrc='0.5*sin(2*PI*1800*t)*exp(-90*t)':d=0.06[b];[a][b]amix=inputs=2:normalize=0", 0.06),
    # heartbeat: lub-dub (countdown / tension intros)
    "heartbeat": ("aevalsrc='0.9*sin(2*PI*55*t)*exp(-28*t)+0.7*sin(2*PI*50*max(0,t-0.2))*exp(-30*max(0,t-0.2))"
                  "*gte(t,0.2)':d=0.7,lowpass=f=180", 0.7),
    # tape stop: the world slows down and dies (freeze-frames, the rewind start)
    "tapestop": ("aevalsrc='0.5*sin(2*PI*(420*(1-t/0.6)^2+30)*t)*(1-t/0.6)':d=0.6,lowpass=f=1500", 0.6),
    # tape rewind: fast chattering, wobbling noise (under a reverse montage)
    "rewind": ("anoisesrc=d=2.0:c=pink:a=0.6,bandpass=f=1800:w=1400,tremolo=f=14:d=0.8,"
               "afade=t=in:d=0.1,afade=t=out:st=1.8:d=0.2", 2.0),
    "splash": ("anoisesrc=d=0.7:c=white:a=0.8,lowpass=f=3500,highpass=f=300,"
               "afade=t=in:d=0.03,afade=t=out:st=0.05:d=0.65:curve=exp", 0.7),
}

# relative loudness (dB) under the music
SFX_GAIN = {"whoosh": -9, "riser": -8, "impact": -4, "splash": -8, "swell": -10, "click": -12,
            "heartbeat": -3, "tapestop": -8, "rewind": -12}
END_ALIGNED = {"riser", "swell"}  # these END on their event time


def make_sfx(tmp):
    paths = {}
    for name, (graph, d) in SFX_SPECS.items():
        out = os.path.join(tmp, f"sfx_{name}.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-filter_complex", graph + f",atrim=0:{d}",
                        "-ar", "44100", "-ac", "2", out], check=True)
        paths[name] = out
    return paths


def speech_spans(path, offset=0.0, noise_db=-35, min_silence=0.35):
    """Where someone is speaking in a voiceover file (complement of silencedetect), shifted to film time."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", f"silencedetect=n={noise_db}dB:d={min_silence}",
                        "-f", "null", "-"], capture_output=True, text=True)
    import re
    starts = [float(x) for x in re.findall(r"silence_start: (-?[\d.]+)", r.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", r.stderr)]
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of",
                                "default=nw=1:nk=1", path], capture_output=True, text=True).stdout.strip() or 0)
    spans, cur = [], 0.0
    for s0, e0 in zip(starts, ends + [dur] * (len(starts) - len(ends))):
        if s0 - cur > 0.2:
            spans.append((cur + offset, max(cur, s0) + offset))
        cur = e0
    if dur - cur > 0.2:
        spans.append((cur + offset, dur + offset))
    return [(round(a, 3), round(b, 3)) for a, b in spans]


def music_filters(muffle_spans, open_spans, end_t, fade_out=2.5, gap=None, duck=None, duck_db=6.0):
    """Low-pass windows for underwater shots, plus a stepped 'filter opening' sweep into the drop."""
    af = []
    for a, b in muffle_spans:
        af.append(f"lowpass=f=450:enable='between(t,{a:.3f},{b:.3f})'")
    for a, b in open_spans:  # 4 steps 600 -> 5000 Hz
        step = (b - a) / 4
        for k, f in enumerate((600, 1200, 2400, 5000)):
            af.append(f"lowpass=f={f}:enable='between(t,{a + k * step:.3f},{a + (k + 1) * step:.3f})'")
    duck_db = max(4.0, min(8.0, duck_db))  # mix rule: duck 4-8 dB under voice / natural sound
    for a, b in duck or []:
        af.append(f"volume={-duck_db}dB:enable='between(t,{max(0, a - 0.1):.3f},{b + 0.15:.3f})'")
    if gap:  # "the gap": a half-beat of silence right before the drop makes it hit harder
        af.append(f"volume=0:enable='between(t,{gap[0]:.3f},{gap[1] - 0.01:.3f})'")
    fade = min(fade_out, end_t * 0.1)
    af += ["afade=t=in:d=0.3", f"afade=t=out:st={end_t - fade:.3f}:d={fade:.3f}"]
    return ",".join(af)


def mix(video, music, music_offset, end_t, music_af, events, out, tmp, sfx=True, nat=None, master=True, vo=None):
    """events: list of (time_sec, sfx_name). Risers/swells END at their time; whooshes peak on it."""
    cmd = mix_cmd(["-i", video], music, music_offset, end_t, music_af, events, tmp, sfx, nat, master, vo)
    subprocess.run(cmd + ["-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                          out], check=True)


def mix_cmd(video_input, music, music_offset, end_t, music_af, events, tmp, sfx=True, nat=None, master=True, vo=None):
    """The ffmpeg command (without output options) - separate so selftest.py can validate it with -f null."""
    inputs = list(video_input) + ["-ss", str(music_offset), "-i", music]
    graph = [f"[1:a]{music_af},aresample=44100,aformat=channel_layouts=stereo[m]"]
    labels = ["[m]"]
    if sfx and events:
        paths = make_sfx(tmp)
        for k, (t, name) in enumerate(events):
            d = SFX_SPECS[name][1]
            start = t - d if name in END_ALIGNED else (t - 0.18 if name == "whoosh" else t)
            start = max(0.0, start)
            if start >= end_t:
                continue
            inputs += ["-i", paths[name]]
            idx = inputs.count("-i") - 1
            ms = int(start * 1000)
            graph.append(f"[{idx}:a]volume={SFX_GAIN[name]}dB,adelay={ms}|{ms}[s{k}]")
            labels.append(f"[s{k}]")
    # natural sound from the clips themselves (J-cut: it starts a little before its picture)
    for k, (path, src, start, dur, gain) in enumerate(nat or []):
        inputs += ["-ss", f"{max(0, src):.3f}", "-t", f"{dur:.3f}", "-i", path]
        idx = inputs.count("-i") - 1
        ms = int(max(0, start) * 1000)
        graph.append(f"[{idx}:a]aformat=channel_layouts=stereo,aresample=44100,highpass=f=120,volume={gain}dB,"
                     f"afade=t=in:d=0.12,afade=t=out:st={max(0, dur - 0.2):.3f}:d=0.2,adelay={ms}|{ms}[n{k}]")
        labels.append(f"[n{k}]")
    if vo:  # voiceover first: full level, light clean-up; the music is already ducked under it
        path, at = vo
        inputs += ["-i", path]
        idx = inputs.count("-i") - 1
        ms = int(max(0, at) * 1000)
        graph.append(f"[{idx}:a]aformat=channel_layouts=stereo,aresample=44100,highpass=f=80,"
                     f"acompressor=threshold=-18dB:ratio=3:attack=10:release=200,adelay={ms}|{ms}[vo]")
        labels.append("[vo]")
    tail = (",loudnorm=I=-14:TP=-1:LRA=11,aresample=48000" if master else "")
    graph.append("".join(labels) + f"amix=inputs={len(labels)}:normalize=0:duration=first,"
                 f"alimiter=limit=0.95{tail},atrim=0:{end_t:.3f}[a]")
    return (["ffmpeg", "-v", "error", "-y"] + inputs +
            ["-filter_complex", ";".join(graph), "-map", "0:v", "-map", "[a]", "-t", f"{end_t:.3f}"])
