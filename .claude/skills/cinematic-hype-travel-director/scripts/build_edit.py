#!/usr/bin/env python3
"""Build a cinematic travel hype edit from a casting (curate.py) or tagged clips, plus a song.

Two story engines, both measured from real reference reels:

  --story pulse  (Maldives reel)  "the teaser"
      OPEN (white fade, push-in) -> 3 PULSE BURSTS ocean/people/place (2-frame flashes easing out onto
      hero holds) -> BARS-IN PAUSE -> DROP (hard cut, punch, impact) -> BODY on the beat grid (mini bursts,
      spin, underwater low-pass) -> OUTRO + fade to white.

  --story day    (Mamon Island reel)  "a day in the life, told in order"
      COLD-OPEN HOOK (a face in the lens) -> ARRIVAL montage (1 cut per beat, in shooting order) -> the
      PLUNGE (jump, white flash, splash) -> UNDERWATER sequence (slow 2-beat cuts, music muffled) -> the
      filter OPENS as we surface -> DROP -> CHAPTERS the gang / the island / the water / golden hour, split
      by WHITE FLASH frames + whooshes (one whip-spin) -> FINALE group shot + fade to black. The colour
      warms and airs out through the day.

Sound design (sound_design.py): synthesised whooshes, riser, impact, splash; muffled/opening filters.
Grading (grading.py): presets 'pulse', 'day' (time-of-day arc), 'natural', 'none', or --grade-ref report.json.

Usage:
  python3 build_edit.py --casting casting/casting.json --music song.mp3 --out reel.mp4 [--story pulse|day]
        [--size 1080x1920] [--fps 30] [--length 60] [--drop SEC] [--bpm N] [--music-offset SEC]
        [--grade pulse|day|natural|none] [--grade-ref report.json] [--no-sfx] [--bug "@handle"]
        [--seed 1] [--plan-only]
  (--clips DIR with filename-tagged clips still works: ocean_ people_ place_ action_ hero_ underwater_)
"""
import argparse, json, math, os, random, shutil, subprocess, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import grading, sound_design, concepts, editing  # noqa: E402

# platform delivery: H.264 High, CRF 18 capped at 16 Mbps (Reels/TikTok sweet spot 8-15 Mbps)
ENC = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-maxrate", "16M", "-bufsize", "32M",
       "-profile:v", "high", "-pix_fmt", "yuv420p"]
FONT_CANDIDATES = ["/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf", "/usr/share/fonts/opentype/inter/Inter-Bold.otf",
                   "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
VIDEO_EXT = (".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm")
IMAGE_EXT = (".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff")
TAGS = ("ocean", "people", "place", "action", "hero", "underwater")


def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.stderr.write(" ".join(cmd) + "\n" + r.stderr[-2000:])
        raise SystemExit(f"command failed: {cmd[0]}")
    return r


def duration(path):
    return float(sh(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1",
                     path]).stdout.strip())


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
    rms = None
    if librosa is None:
        if not bpm:
            raise SystemExit("librosa is not installed: pip install librosa, or pass --bpm (and --drop)")
        beats = np.arange(0, total, 60.0 / bpm)
    else:
        wav = tempfile.mktemp(suffix=".wav")
        sh(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "22050", wav])
        y, sr = librosa.load(wav, sr=22050, mono=True)
        os.remove(wav)
        _, b = librosa.beat.beat_track(y=y, sr=sr, bpm=bpm) if bpm else librosa.beat.beat_track(y=y, sr=sr)
        beats = librosa.frames_to_time(b, sr=sr)
        rms = librosa.feature.rms(y=y, hop_length=sr // 2)[0]
        rms = rms / (rms.max() or 1)
    if len(beats) < 8:
        beats = np.arange(0, total, 60.0 / (bpm or 120))
    period = float(np.median(np.diff(beats)))
    while beats[-1] + period < total:
        beats = np.append(beats, beats[-1] + period)
    while beats[0] - period > -0.05:  # extend the grid back to the start of the song
        beats = np.insert(beats, 0, max(0.0, beats[0] - period))
    if drop is None and rms is not None and len(rms) > 24:
        best, di = -1, 12
        for i in range(12, len(rms) - 8):  # not before 6 s
            s = rms[i:i + 8].mean() - rms[i - 8:i].mean()
            if s > best:
                best, drop, di = s, i * 0.5, i
        level = rms[di:di + 8].mean()  # walk back to the first loud hit of the drop
        for k in range(di - 1, max(0, di - 8), -1):
            if rms[k] >= 0.85 * level:
                drop = k * 0.5
    if drop is None:
        drop = min(32 * period, total / 3)
    drop = float(beats[np.argmin(abs(beats - drop))])
    return {"beats": [float(x) for x in beats], "period": period, "drop": drop, "total": total,
            "energy": [round(float(x), 3) for x in rms] if rms is not None else [],
            "bpm": round(60 / period, 1)}


# ---------------------------------------------------------------- clip pool
SLOT_ROLES = {"flash": ("flash", "body", "reserve"), "ease": ("flash", "body", "reserve"),
              "breath": ("body", "flash", "reserve"), "body": ("body", "flash", "reserve")}
# roles each story actually places; the others go back to the body pool
STORY_ROLES = {"pulse": {"opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro"},
               "day": {"hook", "opener", "drop", "finale", "hero_people", "hero_place", "hero_ocean"}}


STORY_ROLES.update({k: v["roles"] for k, v in concepts.CONCEPTS.items()})
ALL_CAST_ROLES = {"opener", "hero_ocean", "hero_people", "hero_place", "pause", "drop", "outro", "hook", "finale",
                  "char"}


def purity(tags, want):
    """How cleanly a shot belongs to a theme (2 = pure, 1 = shared, 0 = off-theme)."""
    if not want:
        return 0
    w = want[0]
    if w in ("ocean", "underwater"):
        return 2 if "underwater" in tags else (1 if "ocean" in tags and "people" not in tags else 0)
    if w == "surface":  # ocean life above water (water play, boats)
        return 2 if "ocean" in tags and "underwater" not in tags else 0
    if w == "arrival":
        return 2 if ("place" in tags or "ocean" in tags) and "underwater" not in tags else (
            1 if "underwater" not in tags else 0)
    if w == "people":
        return 2 if "people" in tags and "underwater" not in tags else 0
    if w == "place":
        return 2 if "place" in tags and "people" not in tags else (1 if "place" in tags else 0)
    if w == "golden":
        return 2 if "golden" in tags else 0
    return 1 if w in tags else 0


class Pool:
    def __init__(self, folder, rng, casting=None, story="pulse"):
        self.rng, self.story, self.clips = rng, story, []
        if casting:
            for r in json.load(open(casting))["items"]:
                if r["role"] == "reject" or not os.path.exists(r["path"]):
                    continue
                img = r["type"] == "photo"
                tags = set(r["tags"])
                if "underwater" in tags:
                    tags.add("ocean")
                role = r["role"]
                keep = STORY_ROLES.get(story, ALL_CAST_ROLES)
                if role not in keep and role not in ("flash", "body", "reserve"):
                    role = "flash" if img or r["duration"] < 1 else "body"
                self.clips.append({"path": r["path"], "dur": 3600.0 if img else r["duration"], "tags": tags,
                                   "used": [], "role": role, "image": img, "best_t": r.get("best_t", 0),
                                   "peak_t": r.get("peak_motion_t", 0), "taken": r.get("taken", 0),
                                   "dir": r.get("move_dir", "static"), "hue": r.get("hue", -1),
                                   "nat": "natsound" in tags, "face": r.get("face_area", 0),
                                   "size": editing.shot_size(r),
                                   "char": r.get("char_name")})
            if not self.clips:
                raise SystemExit("casting has no usable items")
            return
        for f in sorted(os.listdir(folder)):
            p = os.path.join(folder, f)
            low = f.lower()
            if not (low.endswith(VIDEO_EXT) and has_video(p)):
                continue
            d = duration(p)
            if d < 0.3:
                continue
            tags = {t for t in TAGS if low.startswith(t + "_") or f"_{t}_" in low or low.startswith(t + "-")}
            if "underwater" in tags:
                tags.add("ocean")
            self.clips.append({"path": p, "dur": d, "tags": tags, "used": [], "role": None, "image": False,
                               "best_t": None, "peak_t": None, "taken": os.path.getmtime(p),
                               "dir": "static", "hue": -1, "nat": False, "face": 0, "char": None, "size": "wide"})
        if not self.clips:
            raise SystemExit(f"no video clips found in {folder}")

    def count(self, theme):
        return sum(1 for c in self.clips if purity(c["tags"], (theme,)) == 2)

    match_cuts = False
    chrono_stories = {"day"} | {k for k, v in concepts.CONCEPTS.items() if v["chrono"]}

    @property
    def chrono(self):
        return self.story in self.chrono_stories

    def pick(self, want=(), avoid_last=None, role=None, kind=None, need=0.0, bias=None):
        """bias: optional f(clip) -> float added to the sort key (lower = preferred), used by creative concepts
        to steer by colour, time order, motion direction, faces..."""
        b = bias or (lambda c: 0.0)
        if role:
            rc = [c for c in self.clips if c["role"] == role and not c["used"]]
            if rc:
                return rc[0]
        chrono = self.chrono
        if kind in SLOT_ROLES and any(c["role"] for c in self.clips):
            roles = SLOT_ROLES[kind]
            rc = [c for c in self.clips if c["role"] in roles and c is not avoid_last]
            rc = [c for c in rc if c["dur"] >= need] or rc  # long enough for the slot
            if kind in ("body", "breath"):
                rc = [c for c in rc if not c["image"]] or rc
            if rc:
                pur = (lambda c: purity(c["tags"], want)) if want else (lambda c: 0)
                tail = (lambda c: c["taken"]) if chrono else (lambda c: self.rng.random())
                # theme purity matters, but a shot used 3+ times loses to a fresh near-theme one
                def match(c):  # match on action: keep the movement flowing the same way across the cut
                    if not (self.match_cuts and kind == "body" and avoid_last) or avoid_last.get("dir") in (None, "static"):
                        return 0
                    return 0.9 if c.get("dir") == avoid_last.get("dir") else 0
                return sorted(rc, key=lambda c: (0.8 * len(c["used"]) - pur(c) - match(c) + b(c),
                                                 roles.index(c["role"]), tail(c)))[0]
        cands = [c for c in self.clips if purity(c["tags"], want) > 0] if want else []
        cands = cands or self.clips
        # a slot without a role must not spend a clip cast for a role (drop, finale, hook...) before its moment
        cands = [c for c in cands if c["role"] in (None, "flash", "body", "reserve")] or cands
        cands = [c for c in cands if c["dur"] >= need] or cands
        cands = sorted(cands, key=lambda c: (-purity(c["tags"], want) + 0.8 * len(c["used"]) + b(c), self.rng.random()))
        for c in cands:
            if c is not avoid_last:
                return c
        return cands[0]

    def window(self, clip, length, prefer_middle=False, moment=None):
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


# ---------------------------------------------------------------- planning helpers
def ease_out_frames(n_steps, start=3, growth=1.2):
    out, f = [], float(start)
    for _ in range(n_steps):
        out.append(int(round(f)))
        f *= growth
    return out


class Planner:
    extras = True  # speed ramps + zoom-throughs in the body (pro mode); --simple turns them off
    def __init__(self, pool, fps, rng):
        self.pool, self.fps, self.rng, self.segs, self.events = pool, fps, rng, [], []
        self.muffle, self.opening = [], []
        self.texts = []      # (start, end, text, style)
        self.gap = None      # music silence before the drop
        self.title_at = None  # where a concept wants the --title card (None: none / default rule)
        self.notes = []       # pacing decisions the documents must report
        self.breath = None    # the real breath window the engine built

    @property
    def t(self):
        return self.segs[-1]["t"] + self.segs[-1]["frames"] / self.fps if self.segs else 0.0

    def text(self, a, b, text, style):
        self.texts.append((round(a, 3), round(b, 3), text, style))

    def add(self, t0, t1, want=(), fx=(), kind="shot", middle=False, role=None, speed=1.0, clip=None, src=None,
            bias=None):
        F = lambda x: int(round(x * self.fps))
        f0, f1 = F(t0), F(t1)
        if f1 - f0 < 1:
            return None
        last = self.segs[-1]["clip"] if self.segs else None
        n = f1 - f0
        c = clip or self.pool.pick(want, avoid_last=last, role=role, kind=kind, need=n / self.fps * speed, bias=bias)
        moment = None
        if role and c.get("role") == role:
            moment = max(0.0, (c["peak_t"] or 0) - 0.12) if role == "drop" else c["best_t"]
        elif c.get("best_t") is not None and kind in ("hold", "breath", "body"):
            moment = c["best_t"]
        if src is None:
            src = self.pool.window(c, n / self.fps * speed, prefer_middle=middle, moment=moment)
        else:
            c["used"].append((src, src + n / self.fps * speed))
        fx = list(fx)
        if c["image"] and kind not in ("flash", "ease") and "pushin" not in fx:
            fx.append("pushin")
        seg = {"t": f0 / self.fps, "frames": n, "clip": c, "src": round(src, 3), "fx": fx, "kind": kind,
               "tags": sorted(c["tags"]), "role": role, "speed": speed}
        self.segs.append(seg)
        return seg

    def ramp(self, t0, t1, want=()):
        """Speed ramp: fast (2.5x) into a slow-motion peak (0.5x) that lands on t1's beat."""
        fast_end = t0 + (t1 - t0) * 0.45
        last = self.segs[-1]["clip"] if self.segs else None
        c = self.pool.pick(("slowmo",) + tuple(want), avoid_last=last, kind="body", need=(t1 - t0) * 1.6)
        a = self.add(t0, fast_end, want, kind="body", speed=2.5, clip=c, fx=["rampblur"])
        if a:
            src2 = a["src"] + a["frames"] / self.fps * 2.5
            self.add(fast_end, t1, want, kind="body", speed=0.5, clip=c, src=round(src2, 3))

    def white_flash(self, frames=2, sfx=("whoosh", "swell")):
        t0 = self.t
        self.segs.append({"t": t0, "frames": frames, "clip": None, "src": 0, "fx": [], "kind": "whiteflash",
                          "tags": [], "role": None})
        for s in sfx:
            self.events.append((t0, s))

    def burst(self, n, want=(), sfx=True, bias=None, fx=(), bias_for=None):
        """n 2-frame flashes. bias: one steering function for all; bias_for(k): a steering function per flash."""
        t0 = self.t
        if sfx:
            self.events.append((t0, "whoosh"))
        photos = 0
        for k in range(n):
            f = (["rgbsplit"] if k == n // 2 else []) + list(fx)  # one glitch frame per burst: sparingly
            seg = self.add(self.t, self.t + 2 / self.fps, want, kind="flash", fx=f,
                           bias=bias_for(k) if bias_for else bias)
            photos += bool(seg and seg["clip"]["image"])
        if sfx and photos >= max(2, n // 4):
            self.events.append((t0, "click"))  # shutter click only when the burst is really photos

    def grid_cuts(self, start, end, beats, want, pattern, burst_every=16, fx_at=None, bias=None, fx_all=(),
                  bias_at=None):
        """Cut from start to end on the half-beat grid; optional mini bursts every N half-beats.
        bias: steering for every cut; bias_at(t): steering that depends on the cut's time (gradients)."""
        grid = [b for b in beats if start - 1e-3 <= b <= end + 1e-3]
        half = sorted(set([round(b, 4) for b in grid] + [round((a + b) / 2, 4) for a, b in zip(grid, grid[1:])]))
        if not half or half[0] > start + 1e-3:
            half = [start] + half
        if half[-1] < end - 1e-3:
            half.append(end)
        i, since = 0, 0
        while i < len(half) - 1:
            t0 = self.t if self.segs else half[i]  # contiguous: never leave a hole after a burst
            if burst_every and since >= burst_every and self.rng.random() < 0.7:
                self.burst(self.rng.choice([6, 7, 8]), want)
                while i < len(half) - 1 and half[i] <= self.t + 0.05:
                    i += 1
                since = 0
                continue
            j = min(i + self.rng.choice(pattern), len(half) - 1)
            while j < len(half) - 1 and half[j] - t0 < editing.HYPE_RANGE[0]:  # pacing: never under 0.3 s
                j += 1
            if j < len(half) - 1 and half[-1] - half[j] < editing.HYPE_RANGE[0]:  # no sliver before a boundary
                j = len(half) - 1
            fx = fx_at.pop(0) if fx_at else []
            if "spin" in fx:
                self.events.append((t0, "whoosh"))
            if not fx and self.extras and not fx_all and j - i >= 3 and half[j] - t0 > 0.9 and self.rng.random() < 0.18:
                self.ramp(t0, half[j], want)  # slow-mo peak lands on the beat at half[j]
                since += j - i
                i = j
                continue
            if not fx and self.extras and self.rng.random() < 0.08:
                fx = ["zoomthru"]
                self.events.append((t0, "whoosh"))
            self.add(t0, half[j], want, fx=list(fx) + list(fx_all), kind="body",
                     bias=bias_at(t0) if bias_at else bias)
            since += j - i
            i = j


# ---------------------------------------------------------------- story: pulse (Maldives)
def plan_pulse(music, pool, fps, length, rng):
    beats, period, drop = music["beats"], music["period"], music["drop"]
    end_t = min(length, music["total"])
    if drop > end_t - 6:
        drop = beats[max(0, len([b for b in beats if b < end_t * 0.3]) - 1)]
    P = Planner(pool, fps, rng)
    themes = [("ocean", "underwater"), ("people",), ("place",)]
    open_end = max(0.6, min(drop * 0.08 + 0.6, 1.6))
    P.add(0, open_end, ("place",), fx=("fadein_white", "pushin"), kind="open", middle=True, role="opener")
    pause_len = min(max(2 * period, 0.8), 1.6)
    usable = drop - pause_len - open_end
    n_bursts = 3 if usable > 7 else (2 if usable > 4 else 1)
    slot = usable / n_bursts
    for i in range(n_bursts):
        want = themes[i % 3]
        slot_end = open_end + slot * (i + 1)
        ease = ease_out_frames(6)
        ease_t = sum(ease) / fps
        flash_t = max(0.4, min(1.8, slot - 1.2 - ease_t))
        n_flash = max(4, int(flash_t * fps / 2))
        hold_t = slot - n_flash * 2 / fps - ease_t
        extra_end = P.t + n_flash * 2 / fps + ease_t + (hold_t - 1.6) if hold_t > 2.4 else None
        P.burst(n_flash, want)
        for fr in ease:
            P.add(P.t, P.t + fr / fps, want, kind="ease")
        if extra_end and extra_end > P.t + 0.3:
            P.add(P.t, extra_end, want, kind="breath", middle=True)
        P.add(P.t, slot_end, ("hero",) + want, fx=("pushin",), kind="hold", middle=True, role=f"hero_{want[0]}")
    P.add(P.t, drop, ("people",), fx=("bars",), kind="pause", middle=True, role="pause")
    P.events += [(drop, "riser"), (drop, "impact")]
    outro_len = min(max(4 * period, 2.0), 3.0)
    body_end = end_t - outro_len
    P.add(drop, drop + 2 * period, ("action",), fx=["punch", "popflash", "shake"], kind="body", role="drop")
    P.gap = (drop - period * 0.5, drop)
    spin_at = drop + (body_end - drop) * 0.6
    P.grid_cuts(P.t, spin_at, beats, ("action",), [2, 2, 1, 2, 3, 2, 4, 1, 2, 2])
    P.grid_cuts(P.t, body_end, beats, ("action",), [2, 2, 1, 2, 3, 2, 4, 1, 2, 2], fx_at=[["spin"]])
    for s in P.segs:
        if s["kind"] == "body" and "underwater" in s["tags"]:
            P.muffle.append((s["t"], s["t"] + s["frames"] / fps))
    P.add(P.t, end_t, ("people",), fx=("fadeout_white",), kind="outro", middle=True, role="outro")
    return P, drop, end_t


# ---------------------------------------------------------------- story: day (Mamon Island)
def plan_day(music, pool, fps, length, rng):
    beats, period, drop = music["beats"], music["period"], music["drop"]
    end_t = min(length, music["total"])
    if drop > end_t - 15:
        drop = beats[max(0, len([b for b in beats if b < end_t * 0.33]) - 1)]
    P = Planner(pool, fps, rng)
    on_beat = lambda x: min(beats, key=lambda b: abs(b - x))
    # 1. cold-open hook: a face in the lens, ~2 beats
    hook_end = on_beat(max(0.8, 2 * period))
    P.add(0, hook_end, ("people",), kind="hook", middle=True, role="hook")
    # 2. arrival montage, then the plunge; the underwater sequence fills the run-up to the drop
    has_uw = pool.count("underwater") >= 2
    under_len = min(max(0.42 * (drop - hook_end), 3.0), 9.0) if has_uw else 0.0
    plunge_at = on_beat(drop - under_len) if has_uw else drop
    P.add(P.t, P.t + period, ("arrival",), kind="body", role="opener")
    if plunge_at - P.t > period * 1.5:
        P.grid_cuts(P.t, plunge_at - period, beats, ("arrival",), [2, 2, 2, 1, 3], burst_every=0)
        P.add(P.t, plunge_at, ("action",), kind="body")  # the jump into the water
    if has_uw:
        P.white_flash(2, sfx=("whoosh", "splash"))
        uw_start = P.t
        P.grid_cuts(P.t, drop, beats, ("underwater",), [4, 4, 3, 4], burst_every=0)  # slow, dreamy
        open_len = min(1.6, 3 * period)
        P.muffle.append((uw_start, drop - open_len))
        P.opening.append((drop - open_len, drop))
    P.events += [(drop, "riser"), (drop, "impact")]
    # 3. DROP
    P.add(drop, drop + 2 * period, ("action",), fx=["punch", "popflash", "shake"], kind="body", role="drop")
    P.gap = (drop - period * 0.5, drop) if not P.opening else None
    # 4. chapters split by white flashes; one whip-spin into the island chapter
    finale_len = min(max(5 * period, 2.5), 3.5)
    chapters = [("people", "hero_people"), ("place", "hero_place"), ("surface", "hero_ocean")]
    if pool.count("golden") >= 6:  # only a real chapter if there is enough golden-hour footage
        chapters.append(("golden", None))
    avail = drop + 2 * period, end_t - finale_len
    weights = [max(3, min(12, pool.count(th))) for th, _ in chapters]
    span = avail[1] - avail[0]
    t_chap = avail[0]
    for k, ((theme, hero), w) in enumerate(zip(chapters, weights)):
        c_end = on_beat(t_chap + span * w / sum(weights)) if k < len(chapters) - 1 else avail[1]
        if k > 0:
            if theme == "place":
                P.events.append((P.t, "whoosh"))
                P.add(P.t, P.t + 2 * period, (theme,), fx=["spin"], kind="body", role=hero)
            elif theme == "golden":
                P.events.append((P.t, "swell"))
                P.add(P.t, P.t + 2 * period, (theme,), fx=["leak"], kind="hold", role=hero)
            else:
                P.white_flash(2)
                P.add(P.t, P.t + 2 * period, (theme,), kind="hold", role=hero)
        elif hero:
            P.add(P.t, P.t + 2 * period, (theme,), kind="hold", role=hero)
        P.grid_cuts(P.t, c_end, beats, (theme,), [2, 2, 1, 2, 2, 3, 2], burst_every=20)
        t_chap = c_end
    # 5. finale: the whole gang, fade to black
    P.white_flash(2)
    P.add(P.t, end_t, ("people",), fx=("fadeout_black",), kind="outro", middle=True, role="finale")
    return P, drop, end_t


def pseudo_plan(P, music, drop, end_t):
    return {"length": end_t, "drop": drop, "period": music["period"], "beats": music["beats"],
            "energy": music.get("energy", []),
            "segments": [{"t": s["t"], "role": s["role"]} for s in P.segs]}


def breath_pass(P, pool, music, drop, end_t):
    """Pacing: the breath section gets 2-5 s holds (emotional), aligned to beats, calm clips first."""
    secs = editing.music_sections(pseudo_plan(P, music, drop, end_t))
    br = next((x for x in secs if x["name"] == "breath"), None)
    if not br:
        return None
    idx = [i for i, s in enumerate(P.segs) if s["t"] >= br["start"] - 1e-3 and s["t"] + s["frames"] / P.fps <= br["end"] + 1e-3
           and not s["role"]]
    if len(idx) < 2 or idx != list(range(idx[0], idx[-1] + 1)):
        return None
    a = P.segs[idx[0]]["t"]
    b = P.segs[idx[-1]]["t"] + P.segs[idx[-1]]["frames"] / P.fps
    if b - a < editing.EMO_RANGE[0]:
        return None
    pool_ok = [c for c in pool.clips if c["role"] in ("flash", "body", "reserve")]
    longest = max([c["dur"] for c in pool_ok if not c["image"]] or [0])
    has_photos = any(c["image"] for c in pool_ok)
    hold = 3.0 if has_photos else min(3.0, longest - 0.1)
    if hold < editing.EMO_RANGE[0]:  # nothing can hold 2 s without freezing: keep the cuts, report it
        P.notes.append(f"breath section {a:.2f}-{b:.2f} s kept as cuts: no clip or photo long enough for a 2-5 s hold")
        return None
    cap = 5.0 if has_photos else min(5.0, longest - 0.05)  # emotional holds: 2-5 s, never longer than the footage
    chunks, rem = [], b - a
    while rem > 1e-6:
        if rem <= cap:
            chunks.append(rem)
            break
        c = cap if rem - cap >= editing.EMO_RANGE[0] else rem - editing.EMO_RANGE[0]
        if c < editing.EMO_RANGE[0]:
            c = cap  # the remainder will be a normal (shorter) cut
        chunks.append(c)
        rem -= c
    bounds = [a]
    for c in chunks:
        bounds.append(bounds[-1] + c)
    bounds[-1] = b
    n = sum(1 for c in chunks if c >= editing.EMO_RANGE[0])
    del P.segs[idx[0]:idx[-1] + 1]
    P.events = [e for e in P.events if not (a + 0.05 < e[0] < b - 0.05 and e[1] in ("whoosh", "click"))]
    tail = P.segs[idx[0]:]
    P.segs = P.segs[:idx[0]]
    for x, y in zip(bounds, bounds[1:]):
        P.add(x, y, ("golden", "place", "ocean"), fx=["pushin"] if y - x >= editing.EMO_RANGE[0] else [],
              kind="breath" if y - x >= editing.EMO_RANGE[0] else "body", middle=True)
        c = P.segs[-1]["clip"]
        if not c["image"] and c["dur"] < (y - x) - 0.05:  # never freeze: a photo (Ken Burns) or the longest clip
            photos = [p_ for p_ in pool_ok if p_["image"]]
            if photos:
                ph = min(photos, key=lambda p_: len(p_["used"]))
                ph["used"].append((0, y - x))
                P.segs[-1].update(clip=ph, src=0.0, tags=sorted(ph["tags"]))
            else:
                lg = max((p_ for p_ in pool_ok if not p_["image"]), key=lambda p_: p_["dur"])
                P.segs[-1].update(clip=lg, src=0.0, tags=sorted(lg["tags"]))
                if lg["dur"] < (y - x) - 0.05:
                    P.notes.append(f"breath hold at {x:.2f} s is {y - x:.1f} s but the longest clip is {lg['dur']:.1f} s")
    P.segs += tail
    holds = [x for x in P.segs if x["kind"] == "breath" and a - 1e-3 <= x["t"] < b]
    end_hold = holds[-1]["t"] + holds[-1]["frames"] / P.fps if holds else b
    P.breath = (round(a, 3), round(end_hold, 3))  # a short remainder after the last hold is a normal cut
    return (round(a, 2), round(b, 2), n)


def variety_pass(P, pool):
    """No two consecutive shots with the same framing or the same (non-static) direction: swap the second one."""
    swaps = 0
    real = [i for i, s in enumerate(P.segs) if s["clip"] is not None and s["kind"] in ("body", "breath", "hold")]
    for i0, i1 in zip(real, real[1:]):
        a, b = P.segs[i0], P.segs[i1]
        if i1 != i0 + 1:
            continue
        if b["role"] and not a["role"] and i0 > 0:  # the second is a cast shot (e.g. the drop): swap the first instead
            prev = P.segs[i0 - 1]["clip"]
            ca, cb = b["clip"], a["clip"]
            same = ca.get("size") == cb.get("size") or (ca.get("dir") not in (None, "static") and ca.get("dir") == cb.get("dir"))
            if same:
                need = a["frames"] / P.fps * a.get("speed", 1.0)
                cands = [c for c in pool.clips if c["role"] in ("flash", "body", "reserve") and not c["image"]
                         and c["dur"] >= need and c.get("size") != ca.get("size") and c is not ca and c is not prev
                         and (prev is None or c.get("size") != prev.get("size"))]
                if cands:
                    c = min(cands, key=lambda c: (len(c["used"]), pool.rng.random()))
                    a["clip"], a["tags"] = c, sorted(c["tags"])
                    a["src"] = round(pool.window(c, need, prefer_middle=True, moment=c.get("best_t")), 3)
                    swaps += 1
            continue
        if b["role"]:
            continue
        ca, cb = a["clip"], b["clip"]
        same = ca.get("size") == cb.get("size") or (ca.get("dir") not in (None, "static") and ca.get("dir") == cb.get("dir"))
        if not same:
            continue
        need = b["frames"] / P.fps * b.get("speed", 1.0)
        nxt = P.segs[i1 + 1]["clip"] if i1 + 1 < len(P.segs) else None
        cands = [c for c in pool.clips if c["role"] in ("flash", "body", "reserve") and not c["image"] and c["dur"] >= need
                 and c.get("size") != ca.get("size") and not (c.get("dir") not in (None, "static") and c.get("dir") == ca.get("dir"))
                 and c is not ca and c is not nxt]
        if not cands:
            continue
        c = min(cands, key=lambda c: (len(c["used"]), c.get("size") == (nxt or {}).get("size"), pool.rng.random()))
        b["clip"], b["tags"] = c, sorted(c["tags"])
        b["src"] = round(pool.window(c, need, prefer_middle=True, moment=c.get("best_t")), 3)
        swaps += 1
    return swaps


TRANSITION_FX = ("whiteflash", "spin", "zoomthru", "leak", "glitch", "shutter", "colorfade")


def enforce_transitions(P, palette, max_uses=3):
    """Variety rule: no transition type more than `max_uses` times in a film, never 3 of the same in a row.
    Over-used ones are swapped for the least-used allowed type of the direction's palette (cuts stay contiguous:
    a removed white flash hands its frames to the next shot)."""
    palette = [t for t in (palette or []) if t in TRANSITION_FX] or ["zoomthru", "spin", "leak", "glitch", "shutter",
                                                                       "colorfade"]
    counts, history, changed = {}, [], 0
    i = 0
    while i < len(P.segs):
        s = P.segs[i]
        t = "whiteflash" if s["kind"] == "whiteflash" else next((f for f in s["fx"] if f in TRANSITION_FX), None)
        if not t:
            i += 1
            continue
        bad = counts.get(t, 0) >= max_uses or (len(history) >= 2 and history[-1] == history[-2] == t)
        if bad:
            opts = [x for x in palette if x != "whiteflash" and counts.get(x, 0) < max_uses
                    and not (len(history) >= 2 and history[-1] == history[-2] == x)]
            new = min(opts, key=lambda x: (counts.get(x, 0), palette.index(x))) if opts else None
            if t == "whiteflash" and i + 1 < len(P.segs) and P.segs[i + 1]["clip"] is not None:
                # hand the white frames to the next shot, which carries the new transition (or none: a plain cut)
                nxt = P.segs[i + 1]
                nxt["t"], nxt["frames"] = s["t"], nxt["frames"] + s["frames"]
                nxt["src"] = round(max(0.0, nxt["src"] - s["frames"] / P.fps * nxt.get("speed", 1.0)), 3)
                nxt["fx"] = [f for f in nxt["fx"] if f not in TRANSITION_FX] + ([new] if new else [])
                del P.segs[i]
                changed += 1
            elif t != "whiteflash":
                s["fx"] = [f for f in s["fx"] if f not in TRANSITION_FX] + ([new] if new else [])
                changed += 1
            else:  # a white flash with nothing after it: leave it (end of film)
                new = t
            t = new
            if not t:  # palette exhausted: it became a plain beat cut, which is not a transition type
                i += 1
                continue
        counts[t] = counts.get(t, 0) + 1
        history.append(t)
        i += 1
    return changed


def run_story(name, music, pool, fps, length, rng, opts=None):
    """pulse/day engines, or any creative concept from concepts.py."""
    if name == "pulse":
        return plan_pulse(music, pool, fps, length, rng)
    if name == "day":
        return plan_day(music, pool, fps, length, rng)
    P = Planner(pool, fps, rng)
    drop, end_t = concepts.CONCEPTS[name]["plan"](P, music, pool, length, rng, opts or {})
    return P, drop, end_t


# ---------------------------------------------------------------- rendering
def vf_for(seg, W, H, fps, grade_f, bug):
    n = seg["frames"]
    sp = seg.get("speed", 1.0)
    pre = []
    if "reverse" in seg["fx"]:  # play the moment backwards (rewind device): bounded trim, then reverse
        pre += [f"trim=duration={n / fps * sp + 0.1:.3f}", "setpts=PTS-STARTPTS", "reverse"]
    base = pre + ([f"setpts=PTS/{sp}"] if sp != 1.0 else []) + [
        f"scale={W}:{H}:force_original_aspect_ratio=increase", f"crop={W}:{H}", "setsar=1", f"fps={fps}",
        "tpad=stop_mode=clone:stop=-1"]  # never deliver fewer frames than planned (keeps music sync)
    fx = seg["fx"]
    if "rampblur" in fx:
        base.append("tmix=frames=3")  # motion blur on the fast part of a speed ramp
    if "zoomthru" in fx:
        base += [f"zoompan=z='max(1,1.35-0.07*on)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}",
                 "gblur=sigma=10:enable='lt(n,3)'"]
    if "pushin" in fx:
        base.append(f"zoompan=z='1+0.0016*on':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}")
    if "punch" in fx:
        base.append(f"zoompan=z='max(1.0,1.18-0.03*on)':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}")
    if "spin" in fx:
        k = min(8, n)
        base += [f"scale={int(W * 1.6) // 2 * 2}:{int(H * 1.6) // 2 * 2}",
                 f"rotate=a='if(lt(n,{k}),({k}-n)/{k}*PI*0.7,0)':fillcolor=black", f"crop={W}:{H}", "tmix=frames=3"]
    if grade_f:
        base.append(grade_f)
    if "bars" in fx:
        bh = int(H * 0.12)
        base += [f"drawbox=x=0:y=0:w={W}:h={bh}:color=black:t=fill",
                 f"drawbox=x=0:y={H - bh}:w={W}:h={bh}:color=black:t=fill"]
    if "stutter" in fx:  # stop-motion feel: 8 fps held frames inside a 30 fps timeline
        base += ["fps=8", f"fps={fps}"]
    if "freeze" in fx:  # freeze-frame on the last ~40 % (character card, rewind stop)
        k = max(1, int(n * 0.6))
        # trim ENDS the (already padded, endless) stream at frame k, then tpad holds that frame. A select here
        # would discard an endless stream forever and never finish (caught by selftest).
        base += [f"trim=end_frame={k + 1}", "tpad=stop_mode=clone:stop=-1",
                 f"zoompan=z='1+0.002*max(0,on-{k})':d=1:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s={W}x{H}:fps={fps}"]
    if "mono" in fx:  # black and white (memory/flashback)
        base.append("hue=s=0")
    if "dim" in fx:  # darken the first frames so a big numeral or card reads
        base.append("eq=brightness=-0.18:saturation=0.8:enable='lt(n,18)'")
    if "shake" in fx:  # decaying camera shake on impact
        base += ["crop=w=iw*0.94:h=ih*0.94:x='(iw-ow)/2+(iw-ow)/2*sin(n*2.7)*exp(-n/5)':"
                 "y='(ih-oh)/2+(ih-oh)/2*cos(n*3.3)*exp(-n/5)'", f"scale={W}:{H}"]
    if "rgbsplit" in fx:
        base.append("rgbashift=rh=-14:bh=14:gv=6")
    if "leak" in fx:  # warm light leak that burns in and fades over ~0.5 s
        g = f"exp(-((X-W*0.78)*(X-W*0.78)+(Y-H*0.28)*(Y-H*0.28))/(2*{W * 0.38:.0f}*{W * 0.38:.0f}))"
        base.append(f"split[a][b];[b]geq=r='255*{g}':g='150*{g}':b='50*{g}'[l];"
                    f"[a][l]blend=all_expr='min(255,A+B*max(0,1-N/15))'")
    if "postcard" in fx:  # the shot becomes a tilted postcard with a white border on warm paper
        bw, ang = W // 30, 0.035
        cw, ch = int(W * 0.78) // 2 * 2, int(H * 0.62) // 2 * 2
        pw, ph = cw + 2 * bw, ch + 4 * bw
        rw = int(pw * math.cos(ang) + ph * math.sin(ang)) // 2 * 2 + 2  # rotated bounding box, computed here
        rh = int(pw * math.sin(ang) + ph * math.cos(ang)) // 2 * 2 + 2
        base += [f"scale={cw}:{ch}:force_original_aspect_ratio=increase", f"crop={cw}:{ch}",
                 f"pad={pw}:{ph}:{bw}:{bw}:white",
                 f"rotate=a=-{ang}:fillcolor=0xEFE6D8:ow={rw}:oh={rh}",
                 f"scale={W}:{H}:force_original_aspect_ratio=decrease",
                 f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:0xEFE6D8", "setsar=1"]
    if "filmroll" in fx:  # 35 mm strip: black side rails with sprocket holes
        rail, hole_w, hole_h = W // 11, W // 22, H // 40
        base += [f"drawbox=x=0:y=0:w={rail}:h={H}:color=black:t=fill",
                 f"drawbox=x={W - rail}:y=0:w={rail}:h={H}:color=black:t=fill"]
        for i in range(12):
            y = int(i * H / 12 + H / 48)
            base += [f"drawbox=x={(rail - hole_w) // 2}:y={y}:w={hole_w}:h={hole_h}:color=0xEEEEEE:t=fill",
                     f"drawbox=x={W - rail + (rail - hole_w) // 2}:y={y}:w={hole_w}:h={hole_h}:color=0xEEEEEE:t=fill"]
    if "glitch" in fx:  # 3-frame digital glitch: channel split + noise burst
        base += ["rgbashift=rh=-18:bh=18:rv=6:enable='lt(n,3)'", "noise=alls=40:allf=t:enable='lt(n,3)'"]
    if "shutter" in fx:  # camera-shutter flash: 1 white-ish frame, 1 dark frame
        base += ["eq=brightness=0.5:enable='eq(n,0)'", "eq=brightness=-0.35:enable='eq(n,1)'"]
    if "colorfade" in fx:  # crossfade through a colour (warm sand), 6 frames in
        base.append(f"fade=t=in:s=0:n={max(2, min(n - 1, 6))}:color=0xE8C9A0")
    if "popflash" in fx:
        base.append("eq=brightness=0.35:enable='lt(n,2)'")
    k = max(2, min(n - 1, int(fps * 0.7)))
    if "fadein_white" in fx:  # short (0.35 s): the hook must read within the first 2 seconds
        base.append(f"fade=t=in:s=0:n={max(2, min(n - 1, int(fps * 0.35)))}:color=white")
    if "fadeout_white" in fx:
        base.append(f"fade=t=out:s={n - k}:n={k}:color=white")
    if "fadeout_black" in fx:
        k = max(2, min(n - 1, int(fps * 1.0)))
        base.append(f"fade=t=out:s={n - k}:n={k}:color=black")
    if bug:
        txt = bug.replace(":", "\\:").replace("'", "")
        base.append(f"drawtext=text='{txt}':fontcolor=white@0.6:fontsize={max(14, H // 70)}:"
                    f"x=w-tw-{W // 30}:y=(h-th)/2")
    return ",".join(base)


# on-screen text styles (all inside the Reels safe zone). size = fraction of width, y = fraction of height
TEXT_STYLES = {
    "hook":    {"size": 0.080, "y": 0.04, "anchor": "top", "x": "(w-tw)/2", "wrap": 18},
    "title":   {"size": 0.059, "y": 0.45, "anchor": "mid", "x": "(w-tw)/2", "wrap": 40},
    "count":   {"size": 0.34, "y": 0.47, "anchor": "mid", "x": "(w-tw)/2", "wrap": 4},      # countdown numerals
    "chapter": {"size": 0.042, "y": 0.70, "anchor": "mid", "x": "(w-tw)/2", "wrap": 40},    # chapter / colour names
    "name":    {"size": 0.075, "y": 0.66, "anchor": "mid", "x": "w*0.12", "wrap": 20},      # character name cards
    "counter": {"size": 0.036, "y": 0.02, "anchor": "top", "x": "w*0.14", "wrap": 12},      # film frame counter
    "caption": {"size": 0.050, "y": 0.62, "anchor": "mid", "x": "(w-tw)/2", "wrap": 26},
}


def font_path(user=None):
    for f in ([user] if user else []) + FONT_CANDIDATES:
        if f and os.path.exists(f):
            return f
    r = subprocess.run(["fc-match", "-f", "%{file}", "sans:bold"], capture_output=True, text=True)
    return r.stdout.strip() or None


def wrap(text, width=18):
    words, lines, cur = text.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > width and cur:
            lines.append(cur)
            cur = w
        else:
            cur = (cur + " " + w).strip()
    return lines + ([cur] if cur else [])


def finishing_pass(video, P, args, W, H, tmp):
    """One re-encode over the whole timeline: film texture + kinetic text (inside the Reels safe zone)."""
    vf = finishing_vf(P, args, W, H, tmp)
    if not vf:
        return video
    out = os.path.join(tmp, "finished.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-i", video, "-vf", ",".join(vf)] + ENC + [out])
    return out


def finishing_vf(P, args, W, H, tmp):
    vf = []
    if getattr(args, "bug", None):  # creator watermark over the whole timeline (white flashes included)
        txt = args.bug.replace("\\", "").replace(":", "\\:").replace("'", "")
        vf.append(f"drawtext=text='{txt}':fontcolor=white@0.6:fontsize={max(14, H // 70)}:x=w-tw-{W // 30}:y=(h-th)/2")
    if args.film:
        vf.append("split[a][b];[b]curves=all='0/0 0.72/0 1/1',gblur=sigma=14,"
                  "colorchannelmixer=rr=1:gg=0.35:bb=0.12[h];[a][h]blend=all_mode=screen:all_opacity=0.22")
        vf += ["noise=alls=7:allf=t", "vignette=PI/5"]
    font = font_path(args.font)
    texts = list(P.texts)
    if args.hook_text:
        texts.append((0.15, min(3.0, P.t), args.hook_text, "hook"))
    if args.title:
        if getattr(P, "title_at", None) is not None:
            t0 = P.title_at
        elif args.story in ("pulse", "day"):
            t0 = 0.4 if args.story == "pulse" else next((s["t"] for s in P.segs if s["role"] == "opener"), 1.0)
        else:
            t0 = None  # the concept places its own title (or none)
        if t0 is not None:
            texts.append((t0, t0 + 1.8, " ".join(args.title.upper()), "title"))
    for k, (a, b, text, style) in enumerate(texts):
        if not font:
            print("no font found: skipping on-screen text")
            break
        st = TEXT_STYLES.get(style, TEXT_STYLES["title"])
        lines = wrap(text, st["wrap"])
        size = int(W * st["size"])
        safe_top = (H - 1420 * H / 1920) / 2  # centred 1080x1420 safe zone
        y0 = safe_top + H * st["y"] if st["anchor"] == "top" else H * st["y"] - len(lines) * size * 0.56
        alpha = f"if(lt(t,{a}),0,if(lt(t,{a + 0.2}),(t-{a})/0.2,if(lt(t,{b - 0.25}),1,max(0,({b}-t)/0.25))))"
        for li, line in enumerate(lines):
            tf = os.path.join(tmp, f"text_{k}_{li}.txt")
            open(tf, "w").write(line)
            vf.append(f"drawtext=fontfile='{font}':textfile='{tf}':fontsize={size}:fontcolor=white:"
                      f"borderw={max(2, size // 18)}:bordercolor=black@0.35:shadowx=0:shadowy={max(2, size // 14)}:"
                      f"shadowcolor=black@0.45:x={st['x']}:y={y0 + li * size * 1.12:.0f}:alpha='{alpha}':"
                      f"enable='between(t,{a},{b})'")
    return vf


def natsound_inserts(P, args, lead=0.25, limit=14):
    """J-cut natural sound: real laughter/splash/cheers from 'natsound' clips, leading their picture by 0.25 s."""
    out = []
    for s in P.segs:
        c = s["clip"]
        if not c or c["image"] or not c.get("nat") or s.get("speed", 1) != 1 or s["frames"] < args.fps * 0.4:
            continue
        gain = -4 if s["role"] in ("hook", "finale") else -12  # the hook's "cheers!" can be heard properly
        ld = min(lead, s["t"], s["src"])  # cannot lead before the timeline or the clip starts
        dur = s["frames"] / args.fps + ld
        out.append((c["path"], s["src"] - ld, s["t"] - ld, dur, gain))
        if len(out) >= limit:
            break
    return out


def render(P, args, W, H, drop, end_t):
    tmp = tempfile.mkdtemp(prefix="pulse_")
    listing = []
    for k, s in enumerate(P.segs):
        out = os.path.join(tmp, f"s{k:04d}.mp4")
        if s["clip"] is None:  # white flash frame
            inp, vf = ["-f", "lavfi", "-i", f"color=c=white:s={W}x{H}:r={args.fps}"], "setsar=1"
        else:
            inp = (["-loop", "1", "-framerate", str(args.fps), "-i", s["clip"]["path"]] if s["clip"]["image"]
                   else ["-ss", str(s["src"]), "-i", s["clip"]["path"]])
            if args.grade_ref:
                gf = grading.grade_from_report(args.grade_ref)
            else:
                gf = grading.grade_filter(args.grade, arc=s["t"] / max(end_t, 1e-6))
            vf = vf_for(s, W, H, args.fps, gf, None)  # watermark goes on in the finishing pass
        sh(["ffmpeg", "-v", "error", "-y"] + inp + ["-an", "-vf", vf, "-frames:v", str(s["frames"])] + ENC +
           ["-r", str(args.fps), out])
        listing.append(f"file '{out}'")
        if k % 25 == 0:
            print(f"  rendered {k + 1}/{len(P.segs)} segments", flush=True)
    lst = os.path.join(tmp, "list.txt")
    open(lst, "w").write("\n".join(listing) + "\n")
    video = os.path.join(tmp, "video.mp4")
    sh(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", video])
    got = int(sh(["ffprobe", "-v", "error", "-select_streams", "v", "-count_packets", "-show_entries",
                  "stream=nb_read_packets", "-of", "csv=p=0", video]).stdout.strip().split(",")[0])
    want_n = sum(s["frames"] for s in P.segs)
    if got != want_n:
        print(f"WARNING: video has {got} frames, plan has {want_n}: picture and music may drift", flush=True)
    end_t = want_n / args.fps  # the mix ends exactly with the picture
    video = finishing_pass(video, P, args, W, H, tmp)
    nat = natsound_inserts(P, args) if args.natsound else None
    duck = [(st, st + d) for _, _, st, d, _ in (nat or [])]
    vo = None
    if args.voiceover:  # voiceover first: music ducked under every spoken phrase
        vo = args.voiceover
        duck += sound_design.speech_spans(vo, args.voiceover_at)
    af = sound_design.music_filters(P.muffle, P.opening, end_t, gap=P.gap if not args.no_gap else None,
                                    duck=duck, duck_db=args.duck_db)
    sound_design.mix(video, args.music, args.music_offset, end_t, af, sorted(P.events), args.out, tmp,
                     sfx=not args.no_sfx, nat=nat, vo=(vo, args.voiceover_at) if vo else None)
    shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--clips", help="folder of tagged clips (or use --casting)")
    ap.add_argument("--casting", help="casting.json from curate.py (roles, best moments, photos)")
    ap.add_argument("--music", required=True)
    ap.add_argument("--out", default="pulse_edit.mp4")
    ap.add_argument("--story", "--concept", dest="story", default="pulse",
                    choices=["pulse", "day"] + list(concepts.CONCEPTS),
                    help="story engine / creative concept (see concepts.py; concept_pitch.py recommends one)")
    ap.add_argument("--count", type=int, default=10, help="countdown: start number (3-10)")
    ap.add_argument("--no-labels", action="store_true", help="colour: no colour-name chapter titles")
    ap.add_argument("--size", default="1080x1920")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--length", type=float, default=60.0)
    ap.add_argument("--drop", type=float, help="drop time in the song (s); auto-detected if omitted")
    ap.add_argument("--bpm", type=float)
    ap.add_argument("--music-offset", type=float, default=0.0)
    ap.add_argument("--grade", help="pulse | day | teal-orange | natural | none | any creative look in grading.LOOKS")
    ap.add_argument("--film", action="store_true", help="film texture: halation, grain, vignette")
    ap.add_argument("--hook-text", help="on-screen hook for the first ~2.8 s, e.g. 'Maldives is just for resorts?'")
    ap.add_argument("--title", help="location title on the opener, e.g. RASDHOO")
    ap.add_argument("--font", help="font file for text (default Inter ExtraBold / DejaVu Bold)")
    ap.add_argument("--natsound", action="store_true", help="mix the clips' own sound (laughs, splashes) as J-cuts")
    ap.add_argument("--match-cuts", action="store_true", help="order body cuts so movement flows the same way")
    ap.add_argument("--simple", action="store_true", help="no speed ramps / zoom-throughs in the body")
    ap.add_argument("--no-gap", action="store_true", help="no half-beat of silence before the drop")
    ap.add_argument("--voiceover", help="voiceover WAV/MP3: mixed first, music ducked under speech")
    ap.add_argument("--voiceover-at", type=float, default=0.0, help="where the voiceover starts in the film (s)")
    ap.add_argument("--duck-db", type=float, default=6.0, help="music ducking under voice/natural sound (4-8 dB)")
    ap.add_argument("--grade-ref", help="report.json of a reference reel: copy its measured grade")
    ap.add_argument("--no-grade", action="store_true", help="same as --grade none")
    ap.add_argument("--no-sfx", action="store_true", help="music only, no synthesised SFX")
    ap.add_argument("--bug", help="small creator watermark text, e.g. @yourhandle")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--plan-only", action="store_true")
    ap.add_argument("--direction", help="chosen.json from creative_engine.py pick: sets concept, grade, film, transitions")
    args = ap.parse_args()
    direction = json.load(open(args.direction)) if args.direction else None
    if direction:  # the chosen creative direction drives the engine, the look and the transition palette
        b = direction["build"]
        args.story = b["concept"] if b["concept"] in (["pulse", "day"] + list(concepts.CONCEPTS)) else args.story
        args.grade = args.grade or b["grade"]
        args.film = args.film or b.get("film", False)
    if args.no_grade:
        args.grade = "none"
    args.grade = args.grade or (args.story if args.story in ("pulse", "day")
                                else concepts.CONCEPTS[args.story]["grade"])
    if args.grade not in ("pulse", "day", "teal-orange", "natural", "none") and args.grade not in grading.LOOKS:
        raise SystemExit(f"unknown grade {args.grade}")
    W, H = (int(x) for x in args.size.lower().split("x"))
    rng = random.Random(args.seed)
    music_path = args.music
    if args.music_offset:
        music_path = tempfile.mktemp(suffix=".wav")
        sh(["ffmpeg", "-v", "error", "-y", "-ss", str(args.music_offset), "-i", args.music, music_path])
    music = analyse_music(music_path, args.bpm, args.drop - args.music_offset if args.drop else None)
    if not (args.clips or args.casting):
        ap.error("give --casting casting/casting.json (recommended) or --clips DIR")
    pool = Pool(args.clips, rng, casting=args.casting, story=args.story)
    Pool.match_cuts = args.match_cuts
    Planner.extras = not args.simple
    P, drop, end_t = run_story(args.story, music, pool, args.fps, args.length, rng,
                               {"hook_text": args.hook_text, "title": args.title, "count": args.count,
                                "labels": not args.no_labels})
    br = breath_pass(P, pool, music, drop, end_t)
    if br:
        print(f"pacing: breath section {br[0]}-{br[1]} s rebuilt as {br[2]} hold(s) of 2-5 s")
    for s_ in P.segs:  # a segment longer than its source clip would freeze on the last frame
        c_ = s_["clip"]
        if c_ and not c_["image"] and s_["src"] + s_["frames"] / P.fps * s_.get("speed", 1.0) > c_["dur"] + 0.1:
            P.notes.append(f"{os.path.basename(c_['path'])} at {s_['t']:.2f} s needs "
                           f"{s_['frames'] / P.fps * s_.get('speed', 1.0):.2f} s from {s_['src']:.2f} s but the clip is "
                           f"{c_['dur']:.2f} s: last frame will hold")
    for n_ in P.notes:
        print(f"pacing note: {n_}")
    nv = variety_pass(P, pool)
    if nv:
        print(f"pacing: {nv} shots swapped so no two consecutive shots share framing or direction")
    n_swapped = enforce_transitions(P, direction["build"]["transitions"] if direction else None)
    if n_swapped:
        print(f"variety rule: {n_swapped} over-used transitions swapped for the direction's palette")
    if args.story in concepts.CONCEPTS and concepts.CONCEPTS[args.story]["own_hook"]:
        args.hook_text = None  # this concept already placed the hook text itself (caption over its freeze/intro)
    print(f"story {args.story}: {music['bpm']} BPM, drop at {drop:.2f}s, length {end_t:.2f}s, "
          f"{len(P.segs)} segments from {len(pool.clips)} items, {len(P.events)} SFX, grade {args.grade_ref or args.grade}")
    summary = [{"t": round(s["t"], 3), "frames": s["frames"], "kind": s["kind"], "fx": s["fx"], "role": s["role"],
                "image": bool(s["clip"] and s["clip"]["image"]), "speed": s.get("speed", 1.0),
                "clip": os.path.basename(s["clip"]["path"]) if s["clip"] else "WHITE", "src": s["src"]} for s in P.segs]
    plan_path = os.path.splitext(args.out)[0] + ".plan.json"
    json.dump({"story": args.story, "direction": (direction or {}).get("title"), "bpm": music["bpm"], "drop": drop, "length": end_t,
               "sfx": [[round(t, 3), n] for t, n in sorted(P.events)], "muffled": P.muffle, "filter_open": P.opening,
               "texts": [list(x) for x in P.texts], "gap": P.gap,
               "beats": [round(b, 3) for b in music["beats"] if b <= end_t + 1], "period": music["period"],
               "energy": music.get("energy", []), "notes": P.notes, "breath": P.breath,
               "size": args.size, "fps": args.fps, "grade": args.grade_ref or args.grade, "film": args.film,
               "segments": summary}, open(plan_path, "w"), indent=1)
    print(f"plan written to {plan_path}")
    t = 0.0
    for s in P.segs:  # the timeline must be gap-free, or picture and music drift
        if abs(s["t"] - t) > 0.5 / args.fps:
            print(f"WARNING: timeline gap/overlap at {t:.2f}s -> {s['t']:.2f}s", flush=True)
        t = s["t"] + s["frames"] / args.fps
    if args.plan_only:
        return
    render(P, args, W, H, drop, end_t)
    print(f"done: {args.out}")


if __name__ == "__main__":
    main()
