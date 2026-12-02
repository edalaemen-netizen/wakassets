#!/usr/bin/env python3
"""Build a "Pulse travel edit" from a folder of clips and a music track.

Structure (scaled to the song's tempo and drop):
  OPEN (fade from white + push-in)  ->  3 PULSE BURSTS (2-frame flashes that ease out
  onto a hero hold)  ->  BARS-IN PAUSE  ->  DROP (hard cut + punch zoom on the beat)
  ->  BODY (cuts on the beat grid, mini flash bursts every few bars, one spin
  transition, low-pass audio on underwater shots)  ->  OUTRO hold + fade to white.

Clip tags come from the filename prefix (case-insensitive):
  ocean_*  people_*  place_*  action_*  hero_*  underwater_* (also counts as ocean, adds audio dip)
Untagged clips are used anywhere.

Usage:
  python3 build_edit.py --clips DIR --music song.mp3 --out edit.mp4
        [--size 1080x1920] [--fps 30] [--length 60] [--drop SEC] [--bpm N]
        [--seed 1] [--no-grade] [--plan-only]
"""
import argparse, json, os, random, shutil, subprocess, sys, tempfile

VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm")
TAGS = ("ocean", "people", "place", "action", "hero", "underwater")
GRADE = "eq=contrast=1.06:saturation=1.22:gamma=1.02,colorbalance=bs=0.05:bm=0.03:rh=0.04:rm=0.02"


def sh(cmd, quiet=True):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(" ".join(cmd) + "\n" + r.stderr[-2000:])
        raise SystemExit(f"command failed: {cmd[0]}")
    return r


def duration(path):
    r = sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", path])
    return float(r.stdout.strip())


def has_video(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_type",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return "video" in r.stdout


# ---------------------------------------------------------------- music analysis
def analyse_music(path, bpm=None, drop=None):
    import numpy as np
    try:
        import librosa
    except ImportError:
        librosa = None
    total = duration(path)
    if librosa is None:
        if not bpm:
            raise SystemExit("librosa is not installed: pip install librosa, or pass --bpm (and --drop)")
        beats = np.arange(0, total, 60.0 / bpm)
        rms = None
    else:
        wav = tempfile.mktemp(suffix=".wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "22050", wav])
        y, sr = librosa.load(wav, sr=22050, mono=True)
        os.remove(wav)
        if bpm:
            _, b = librosa.beat.beat_track(y=y, sr=sr, bpm=bpm)
        else:
            _, b = librosa.beat.beat_track(y=y, sr=sr)
        beats = librosa.frames_to_time(b, sr=sr)
        rms = librosa.feature.rms(y=y, hop_length=sr // 2)[0]
        rms = rms / (rms.max() or 1)
    if len(beats) < 8:
        bp = bpm or 120
        beats = np.arange(0, total, 60.0 / bp)
    period = float(np.median(np.diff(beats)))
    # extend the grid evenly past the last detected beat
    while beats[-1] + period < total:
        beats = np.append(beats, beats[-1] + period)
    if drop is None and rms is not None:
        best = -1
        for i in range(12, len(rms) - 8):  # drop not before 6 s
            s = rms[i:i + 8].mean() - rms[i - 8:i].mean()
            if s > best:
                best, drop, di = s, i * 0.5, i
        # the drop's first hit often comes a bit before the sustained loud part: walk back to it
        level = rms[di:di + 8].mean()
        for k in range(di - 1, max(0, di - 8), -1):
            if rms[k] >= 0.85 * level:
                drop = k * 0.5
    if drop is None:
        drop = min(16 * period * 2, total / 3)  # fallback: after 8 bars
    drop = float(beats[np.argmin(abs(beats - drop))])
    return {"beats": [float(x) for x in beats], "period": period, "drop": drop, "total": total,
            "bpm": round(60 / period, 1)}


# ---------------------------------------------------------------- clip pool
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
# which casting roles may fill each kind of slot, best first
SLOT_ROLES = {"flash": ("flash", "body", "reserve"), "ease": ("flash", "body", "reserve"),
              "breath": ("body", "flash", "reserve"), "body": ("body", "flash", "reserve")}


def purity(tags, want):
    """How cleanly a shot belongs to the burst theme (2 = pure, 1 = shared, 0 = off-theme)."""
    if not want:
        return 0
    w = want[0]
    if w in ("ocean", "underwater"):
        return 2 if "underwater" in tags else (1 if "ocean" in tags and "people" not in tags else 0)
    if w == "people":
        return 2 if "people" in tags and "underwater" not in tags else 0
    if w == "place":
        return 2 if "place" in tags and "people" not in tags else (1 if "place" in tags else 0)
    return 1 if w in tags else 0


class Pool:
    def __init__(self, folder, rng, casting=None):
        self.rng = rng
        self.clips = []
        if casting:
            for r in json.load(open(casting))["items"]:
                if r["role"] == "reject" or not os.path.exists(r["path"]):
                    continue
                img = r["type"] == "photo"
                tags = set(r["tags"])
                if "underwater" in tags:
                    tags.add("ocean")
                self.clips.append({"path": r["path"], "dur": 3600.0 if img else r["duration"], "tags": tags,
                                   "used": [], "role": r["role"], "image": img, "best_t": r.get("best_t", 0),
                                   "peak_t": r.get("peak_motion_t", 0)})
            if not self.clips:
                raise SystemExit("casting has no usable items")
            return
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            if f.lower().endswith(VIDEO_EXT) and has_video(p):
                d = duration(p)
                if d < 0.3:
                    continue
                low = f.lower()
                tags = {t for t in TAGS if low.startswith(t + "_") or f"_{t}_" in low or low.startswith(t + "-")}
                if "underwater" in tags:
                    tags.add("ocean")
                self.clips.append({"path": p, "dur": d, "tags": tags, "used": [], "role": None, "image": False,
                                   "best_t": None, "peak_t": None})
        if not self.clips:
            raise SystemExit(f"no video clips found in {folder}")
        self.order = {}

    def pick(self, want=(), avoid_last=None, role=None, kind=None):
        if role:  # a role the curator (and review) cast: use it once, then fall back
            rc = [c for c in self.clips if c["role"] == role and not c["used"]]
            if rc:
                return rc[0]
        if kind in SLOT_ROLES and any(c["role"] for c in self.clips):
            roles = SLOT_ROLES[kind]
            rc = [c for c in self.clips if c["role"] in roles and c is not avoid_last
                  and (not want or c["tags"] & set(want))]
            if kind in ("body", "breath"):
                rc = [c for c in rc if not c["image"]] or rc
            if rc:
                # theme purity first (a burst stays on one theme, like the reference), then role, then freshness
                pur = (lambda c: purity(c["tags"], want)) if kind in ("flash", "ease", "breath") else (lambda c: 0)
                return sorted(rc, key=lambda c: (-pur(c), roles.index(c["role"]),
                                                 len(c["used"]), self.rng.random()))[0]
        cands = [c for c in self.clips if c["tags"] & set(want)] if want else []
        if not cands:
            cands = [c for c in self.clips if not c["tags"]] or self.clips
            if want:
                # fall back to any clip if nothing is tagged that way
                cands = self.clips
        cands = sorted(cands, key=lambda c: (len(c["used"]), self.rng.random()))
        for c in cands:
            if c is not avoid_last:
                return c
        return cands[0]

    def window(self, clip, length, prefer_middle=False, moment=None):
        """Pick a source start that avoids windows already used in this clip."""
        if clip["image"]:
            clip["used"].append((0, length))
            return 0.0
        if moment is not None and not clip["used"]:
            s = max(0.0, min(moment, clip["dur"] - length - 0.05))
            clip["used"].append((s, s + length))
            return s
        span = max(0.0, clip["dur"] - length - 0.05)
        tries = []
        for _ in range(12):
            if prefer_middle:
                s = max(0.0, min(span, clip["dur"] * 0.5 - length / 2 + self.rng.uniform(-0.3, 0.3) * clip["dur"] * 0.3))
            else:
                s = self.rng.uniform(0, span) if span > 0 else 0.0
            overlap = sum(1 for a, b in clip["used"] if s < b and s + length > a)
            tries.append((overlap, s))
            if overlap == 0:
                break
        s = min(tries)[1]
        clip["used"].append((s, s + length))
        return s


# ---------------------------------------------------------------- planning
def ease_out_frames(n_steps, start=3, growth=1.2):
    out, f = [], float(start)
    for _ in range(n_steps):
        out.append(int(round(f)))
        f *= growth
    return out


def plan(music, pool, fps, length, rng):
    beats, period, drop = music["beats"], music["period"], music["drop"]
    end_t = min(length, music["total"])
    if drop > end_t - 6:
        drop = beats[max(0, len([b for b in beats if b < end_t * 0.3]) - 1)]
    segs = []  # (start_sec, dur_frames, clip, fx, kind)
    F = lambda t: int(round(t * fps))

    def add(t0, t1, want, fx=(), kind="shot", middle=False, role=None):
        f0, f1 = F(t0), F(t1)
        if f1 - f0 < 1:
            return
        last = segs[-1]["clip"] if segs else None
        c = pool.pick(want, avoid_last=last, role=role, kind=kind)
        n = f1 - f0
        moment = None
        if c.get("role") == role and role:
            moment = max(0.0, c["peak_t"] - 0.12) if role == "drop" else c["best_t"]
        elif c.get("best_t") is not None and kind in ("hold", "breath", "body"):
            moment = c["best_t"]
        src = pool.window(c, n / fps, prefer_middle=middle, moment=moment)
        fx = list(fx)
        if c["image"] and kind not in ("flash", "ease") and "pushin" not in fx:
            fx.append("pushin")  # Ken Burns so stills breathe
        segs.append({"t": f0 / fps, "frames": n, "clip": c, "src": round(src, 3), "fx": fx, "kind": kind,
                     "tags": sorted(c["tags"]), "role": role})

    # ---- intro: open, 3 bursts, bars pause, all before the drop
    themes = [("ocean", "underwater"), ("people",), ("place",)]
    open_end = min(drop * 0.08 + 0.6, 1.6)
    open_end = max(open_end, 0.6)
    add(0, open_end, ("hero", "place"), fx=("fadein_white", "pushin"), kind="open", middle=True, role="opener")
    pause_len = min(max(2 * period, 0.8), 1.6)
    pause_start = drop - pause_len
    usable = pause_start - open_end
    n_bursts = 3 if usable > 7 else (2 if usable > 4 else 1)
    slot = usable / n_bursts
    t = open_end
    for i in range(n_bursts):
        want = themes[i % 3]
        slot_end = open_end + slot * (i + 1)
        ease = ease_out_frames(6)
        ease_t = sum(ease) / fps
        # reference: ~1.7 s of 2-frame flashes, ~0.9 s ease-out, ~1.5 s hero hold
        flash_t = max(0.4, min(1.8, slot - 1.2 - ease_t))
        n_flash = max(4, int(flash_t * fps / 2))
        hold_t = slot - n_flash * 2 / fps - ease_t
        if hold_t > 2.4:  # too long for one hold: add a breathing shot first
            extra_end = t + n_flash * 2 / fps + ease_t + (hold_t - 1.6)
        else:
            extra_end = None
        for _ in range(n_flash):
            add(t, t + 2 / fps, want, kind="flash")
            t = segs[-1]["t"] + segs[-1]["frames"] / fps
        for fr in ease:
            add(t, t + fr / fps, want, kind="ease")
            t = segs[-1]["t"] + segs[-1]["frames"] / fps
        if extra_end and extra_end > t + 0.3:
            add(t, extra_end, want, kind="breath", middle=True)
            t = segs[-1]["t"] + segs[-1]["frames"] / fps
        add(t, slot_end, ("hero",) + want, fx=("pushin",), kind="hold", middle=True, role=f"hero_{want[0]}")
        t = slot_end
    add(t, drop, ("people", "action", "hero"), fx=("bars",), kind="pause", middle=True, role="pause")

    # ---- body on the beat grid
    outro_len = min(max(4 * period, 2.0), 3.0)
    body_end = end_t - outro_len
    grid = [b for b in beats if drop <= b <= body_end]
    half = sorted(set([round(b, 4) for b in grid] + [round((a + b) / 2, 4) for a, b in zip(grid, grid[1:])]))
    i = 0
    beats_since_burst = 0
    spin_done = False
    first = True
    pattern = [2, 2, 1, 2, 3, 2, 4, 1, 2, 2]  # in half-beats: mostly 1 beat, some fast, some long
    while i < len(half) - 1:
        t0 = half[i]
        if not first and beats_since_burst >= 16 and rng.random() < 0.7:  # mini burst every ~4 bars
            n = rng.choice([6, 7, 8])
            for _ in range(n):
                add(t0, t0 + 2 / fps, (), kind="flash")
                t0 = segs[-1]["t"] + segs[-1]["frames"] / fps
            # land the burst on the next grid point
            while i < len(half) - 1 and half[i] <= t0 + 0.05:
                i += 1
            beats_since_burst = 0
            continue
        step = rng.choice(pattern)
        j = min(i + step, len(half) - 1)
        t1 = half[j]
        fx = []
        want = ("action", "ocean", "place", "people")
        if first:
            fx, want = ["punch", "popflash"], ("action",)
            first = False
        elif not spin_done and t0 > drop + (body_end - drop) * 0.6:
            fx, spin_done = ["spin"], True
        add(t0, t1, want, fx=fx, kind="body", role="drop" if "punch" in fx else None)
        beats_since_burst += (j - i) / 2
        i = j
    t = segs[-1]["t"] + segs[-1]["frames"] / fps
    add(t, end_t, ("hero", "people"), fx=("fadeout_white",), kind="outro", middle=True, role="outro")
    return segs, drop, end_t


# ---------------------------------------------------------------- rendering
def vf_for(seg, W, H, fps, grade):
    n = seg["frames"]
    base = [f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1", f"fps={fps}"]
    fx = seg["fx"]
    if "pushin" in fx:
        base.append(f"zoompan=z='1+0.0016*on':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}")
    if "punch" in fx:
        base.append(f"zoompan=z='max(1.0,1.18-0.03*on)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}")
    if "spin" in fx:
        k = min(8, n)
        base += [f"scale={int(W*1.6)//2*2}:{int(H*1.6)//2*2}",
                 f"rotate=a='if(lt(n,{k}),({k}-n)/{k}*PI*0.7,0)':fillcolor=black",
                 f"crop={W}:{H}", f"tmix=frames=3"]
    if grade:
        base.append(GRADE)
    if "bars" in fx:
        bh = int(H * 0.12)
        base += [f"drawbox=x=0:y=0:w={W}:h={bh}:color=black:t=fill",
                 f"drawbox=x=0:y={H-bh}:w={W}:h={bh}:color=black:t=fill"]
    if "popflash" in fx:
        base.append("eq=brightness=0.35:enable='lt(n,2)'")
    if "fadein_white" in fx:
        base.append(f"fade=t=in:s=0:n={max(2, min(n - 1, int(fps * 0.7)))}:color=white")
    if "fadeout_white" in fx:
        k = max(2, min(n - 1, int(fps * 0.7)))
        base.append(f"fade=t=out:s={n - k}:n={k}:color=white")
    return ",".join(base)


def render(segs, music, args, W, H, drop, end_t):
    tmp = tempfile.mkdtemp(prefix="pulse_")
    listing = []
    for k, s in enumerate(segs):
        out = os.path.join(tmp, f"s{k:04d}.mp4")
        inp = (["-loop", "1", "-framerate", str(args.fps), "-i", s["clip"]["path"]] if s["clip"]["image"]
               else ["-ss", str(s["src"]), "-i", s["clip"]["path"]])
        sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-an",
            "-vf", vf_for(s, W, H, args.fps, not args.no_grade), "-frames:v", str(s["frames"]),
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-r", str(args.fps), out])
        listing.append(f"file '{out}'")
        if k % 25 == 0:
            print(f"  rendered {k + 1}/{len(segs)} segments", flush=True)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("\n".join(listing) + "\n")
    video = os.path.join(tmp, "video.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])
    # audio: music trimmed, low-pass on underwater body shots, fade out at the end
    af = []
    for s in segs:
        if s["kind"] == "body" and "underwater" in s["tags"]:
            a, b = s["t"], s["t"] + s["frames"] / args.fps
            af.append(f"lowpass=f=500:enable='between(t,{a:.3f},{b:.3f})'")
    fade = min(2.5, end_t * 0.1)
    af += ["afade=t=in:d=0.3", f"afade=t=out:st={end_t - fade:.3f}:d={fade:.3f}"]
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-ss", str(args.music_offset), "-i", args.music,
        "-map", "0:v", "-map", "1:a", "-af", ",".join(af), "-t", f"{end_t:.3f}",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", args.out])
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", help="folder of tagged clips (or use --casting)")
    ap.add_argument("--casting", help="casting.json from curate.py (roles, best moments, photos)")
    ap.add_argument("--music", required=True)
    ap.add_argument("--out", default="pulse_edit.mp4")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--length", type=float, default=60.0, help="max edit length in seconds")
    ap.add_argument("--drop", type=float, help="drop time in the music (seconds); auto-detected if omitted")
    ap.add_argument("--bpm", type=float, help="tempo hint (required without librosa)")
    ap.add_argument("--music-offset", type=float, default=0.0, help="start the song at this second")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--no-grade", action="store_true")
    ap.add_argument("--plan-only", action="store_true", help="print the edit plan, render nothing")
    args = ap.parse_args()
    W, H = (int(x) for x in args.size.lower().split("x"))
    rng = random.Random(args.seed)
    music_path = args.music
    if args.music_offset:
        cut = tempfile.mktemp(suffix=".wav")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(args.music_offset), "-i", args.music, cut])
        music_path = cut
    music = analyse_music(music_path, args.bpm, args.drop - args.music_offset if args.drop else None)
    if not (args.clips or args.casting):
        ap.error("give --casting casting/casting.json (recommended) or --clips DIR")
    pool = Pool(args.clips, rng, casting=args.casting)
    segs, drop, end_t = plan(music, pool, args.fps, args.length, rng)
    print(f"music: {music['bpm']} BPM, drop at {drop:.2f}s, edit length {end_t:.2f}s, "
          f"{len(segs)} segments from {len(pool.clips)} clips")
    summary = [{"t": round(s["t"], 3), "frames": s["frames"], "kind": s["kind"], "fx": s["fx"], "role": s["role"],
                "clip": os.path.basename(s["clip"]["path"]), "src": s["src"]} for s in segs]
    plan_path = os.path.splitext(args.out)[0] + ".plan.json"
    json.dump({"bpm": music["bpm"], "drop": drop, "length": end_t, "segments": summary}, open(plan_path, "w"), indent=1)
    print(f"plan written to {plan_path}")
    if args.plan_only:
        return
    render(segs, music, args, W, H, drop, end_t)
    print(f"done: {args.out}")


if __name__ == "__main__":
    main()
