"""Original creative concepts for travel edits: the creative-director layer.

The reference reels taught the craft (flash bursts, drops, white flashes, muffled underwater music...). These
concepts are ORIGINAL story devices built on that craft, so every trip can get its own idea instead of a copy:

  colour   - COLOUR JOURNEY: the reel travels through the colour wheel (deep blue -> turquoise -> green -> gold ->
             sunset pink). It opens with a rainbow "palette sweep" burst; inside each colour band the cuts follow a
             hue gradient (graphic match cuts by colour); colour names appear as chapter titles.
  rewind   - REWIND: opens on the ENDING, freezes ("how did we get here?"), the tape rewinds through the whole day
             backwards (reversed, stuttered shots, newest to oldest), then the day plays forward to the drop and
             returns full circle to the opening shot.
  countdown- COUNTDOWN: a heartbeat intro, then giant numerals 10 -> 2 that accelerate into the beat, and the
             drop IS number 1.
  filmroll - FILM ROLL: the first act is a roll of 35 mm exposures (film rails, sprocket holes, frame counter,
             a shutter click on every beat, light leaks), then the roll burns out to white and the drop explodes into
             full-frame living footage: "from memories to living it".
  onetake  - ONE TAKE: every cut keeps the movement flowing in the same direction, as if the whole trip were one
             continuous camera move; direction changes only through a whip-spin; no flashes, pure flow.
  characters - THE CREW: freeze-frame name cards introduce each person (cast "char:NAME" in review), then
             everyone together on the drop, ending on the group.
(+ the two engines measured from the references: pulse, day; see build_edit.py.)

Each concept: plan(P, music, pool, length, rng, opts) -> (drop, end_t), roles it consumes, whether it orders shots by
capture time, its default grade, and fit(stats) -> (score 0..1, reasons) used by concept_pitch.py.
"""

# ---------------------------------------------------------------- helpers


def on_beat(beats, x):
    return min(beats, key=lambda b: abs(b - x))


def hue_dist(h, target):
    if h is None or h < 0:
        return 90.0
    d = abs(h - target) % 180
    return min(d, 180 - d)


def lerp_hue(h0, h1, f):
    d = ((h1 - h0 + 90) % 180) - 90
    return (h0 + d * max(0.0, min(1.0, f))) % 180


def hue_bias(target, weight=1 / 15):
    return lambda c: hue_dist(c.get("hue", -1), target) * weight


def setup(music, length, min_tail=10.0):
    beats, period, drop = music["beats"], music["period"], music["drop"]
    end_t = min(length, music["total"])
    if drop > end_t - min_tail:
        drop = on_beat(beats, end_t * 0.3)
    return beats, period, drop, end_t


def drop_hit(P, drop, period, gap=True):
    P.events += [(drop, "riser"), (drop, "impact")]
    if gap:
        P.gap = (drop - period * 0.5, drop)
    P.add(drop, drop + 2 * period, ("action",), fx=["punch", "popflash", "shake"], kind="body", role="drop")


# ---------------------------------------------------------------- COLOUR JOURNEY
BANDS = [("deep blue", 112), ("turquoise", 90), ("jungle green", 55), ("gold", 22), ("sunset pink", 165)]


def plan_colour(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length)
    bands = [b for b in BANDS if sum(1 for c in pool.clips if hue_dist(c.get("hue", -1), b[1]) <= 14) >= 3]
    if len(bands) < 2:
        bands = BANDS[:3]
    # 1. palette sweep: a rainbow of 2-frame flashes through every band (the hook)
    n = 14
    sweep = [lerp_hue(bands[0][1], bands[-1][1], k / (n - 1)) for k in range(n)]
    P.burst(n, (), bias_for=lambda k: hue_bias(sweep[k], 1 / 10))
    t_open = on_beat(beats, max(P.t + 2 * period, 2.0))
    P.add(P.t, t_open, ("place",), fx=["pushin"], kind="hold", role="opener", middle=True,
          bias=hue_bias(bands[0][1]))
    P.title_at = P.segs[-1]["t"]
    # 2. bands: a third before the drop (slow, building), the rest after (on the beat)
    k_pre = max(1, len(bands) // 3)
    order = list(range(len(bands)))
    labels = opts.get("labels", True)

    def band(i, start, end, pattern, burst_every):
        name, h = bands[i]
        h_next = bands[i + 1][1] if i + 1 < len(bands) else h
        if labels:
            P.text(start + 0.05, min(end, start + 1.3), name, "chapter")
        P.grid_cuts(start, end, beats, (), pattern, burst_every=burst_every,
                    bias_at=lambda t, a=start, b=end, h0=h, h1=h_next: hue_bias(lerp_hue(h0, h1, (t - a) / max(b - a, 1e-3))))

    span = drop - P.t
    for j, i in enumerate(order[:k_pre]):
        end = drop if j == k_pre - 1 else on_beat(beats, P.t + span / k_pre)
        band(i, P.t, end, [4, 4, 2, 4, 3], 0)
    drop_hit(P, drop, period)
    post = order[k_pre:]
    outro = min(max(4 * period, 2.0), 3.0)
    span = end_t - outro - P.t
    for j, i in enumerate(post):
        end = end_t - outro if j == len(post) - 1 else on_beat(beats, P.t + span / len(post))
        if j > 0:  # colour-to-colour zoom-through
            P.events.append((P.t, "whoosh"))
            P.add(P.t, P.t + 2 * period, (), fx=["zoomthru"], kind="body", bias=hue_bias(bands[i][1]))
        band(i, P.t, end, [2, 2, 1, 2, 3, 2], 24)
    P.add(P.t, end_t, (), fx=["pushin", "fadeout_white"], kind="outro", middle=True, role="outro",
          bias=hue_bias(bands[post[-1] if post else 0][1]))
    return drop, end_t


def fit_colour(st):
    bands = st["hue_bands"]
    score = 0.65 * bands / 5 + 0.2 * min(1.0, st["usable"] / 60) + 0.15 * min(1.0, st["photos"] / 20)
    return score, [f"{bands} colour bands with 3+ shots each (needs 3+, ideal 4-5)",
                   "works with any mix of photos and videos"]


# ---------------------------------------------------------------- REWIND
def plan_rewind(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length, min_tail=12.0)
    fps = P.fps
    # 1. the ending first, frozen
    hook_end = on_beat(beats, max(1.6, 3 * period))
    seg = P.add(0, hook_end, ("people",), fx=["freeze"], kind="hook", role="finale", middle=True)
    freeze_t = seg["t"] + seg["frames"] / fps * 0.6
    P.events.append((freeze_t, "tapestop"))
    P.text(freeze_t, hook_end, opts.get("hook_text") or "how did we get here?", "caption")
    # 2. rewind: newest -> oldest, backwards, 3-4 frames each, tape-rewind sound, muffled music
    order = sorted([c for c in pool.clips if not c["image"] and c is not seg["clip"] and c["dur"] >= 0.4
                    and c["role"] in ("flash", "body", "reserve")],  # never spend the drop/finale shots here
                   key=lambda c: -c["taken"])
    rw_end = on_beat(beats, hook_end + max(1.6, min(3.0, 0.15 * drop)))
    if rw_end <= hook_end + 0.5:
        rw_end = hook_end + 1.6
    P.events.append((P.t, "rewind"))
    i = 0
    while order and P.t < rw_end - 4 / fps:
        c = order[i % len(order)]
        i += 1
        fr = 4 if i <= 4 else 3
        src = max(0.0, min(c.get("best_t") or 0.0, c["dur"] - 0.4))
        fx = ["reverse", "stutter"] + (["rgbsplit"] if i % 6 == 0 else [])
        P.add(P.t, min(rw_end, P.t + fr / fps), (), fx=fx, kind="flash", clip=c, src=round(src, 3))
    if P.t < rw_end - 0.5 / fps:
        P.add(P.t, rw_end, (), fx=["reverse"], kind="flash")
    P.muffle.append((hook_end, P.t))
    P.white_flash(2, sfx=("click", "swell"))
    # 3. play: the day from the start, in order, to the drop and beyond
    P.title_at = P.t
    if drop - P.t > period:
        P.grid_cuts(P.t, drop, beats, ("arrival",), [2, 2, 2, 3, 1], burst_every=0)
    drop_hit(P, drop, period)
    outro = min(max(5 * period, 2.5), 3.5)
    P.grid_cuts(P.t, end_t - outro, beats, (), [2, 2, 1, 2, 3, 2], burst_every=16)
    # 4. full circle: back to the opening shot, which now plays on
    c = seg["clip"]
    rest = end_t - P.t
    src = seg["src"] + seg["frames"] / fps * 0.6
    src = max(0.0, min(src, c["dur"] - rest - 0.05)) if not c["image"] else 0.0
    P.add(P.t, end_t, (), fx=["fadeout_white"], kind="outro", clip=c, src=round(src, 3))
    return drop, end_t


def fit_rewind(st):
    s = (0.35 * (st["span_hours"] >= 2) + 0.25 * min(1, st["videos"] / 25) + 0.25 * (st["group"] or st["faces"] >= 3)
         + 0.15 * (st["time_known"] > 0.5)) * min(1.0, st["videos"] / 8)  # the rewind montage needs video clips
    return s, [f"footage spans {st['span_hours']:.1f} h (a long day rewinds best)",
               f"{st['videos']} videos (the rewind uses video, not photos)",
               "needs a strong ending shot (group or smile) to open on"]


# ---------------------------------------------------------------- COUNTDOWN
COUNT_THEMES = ["place", "ocean", "people", "underwater", "action", "golden", "place", "people", "ocean"]


def plan_countdown(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length)
    fps = P.fps
    N = max(3, min(10, int(opts.get("count") or 10)))
    intro_end = on_beat(beats, max(2 * period, 1.0))
    P.add(0, intro_end, ("people",), fx=["dim"], kind="hook", role="hook", middle=True)
    P.events += [(0.05, "heartbeat"), (min(intro_end - 0.3, period), "heartbeat")]
    if opts.get("hook_text"):
        P.text(0.1, intro_end, opts["hook_text"], "caption")
    span = drop - P.t
    w = [0.86 ** k for k in range(N - 1)]
    scale = span / sum(w)
    for k in range(N - 1):
        num = N - k
        start = P.t
        if k == N - 2:
            t_end = drop
        else:
            t_end = on_beat(beats, start + w[k] * scale)
            if t_end <= start + 4 / fps:
                t_end = start + w[k] * scale
        theme = COUNT_THEMES[k % len(COUNT_THEMES)]
        P.events.append((start, "whoosh"))
        first_end = min(t_end, start + max(0.45, min(1.0, (t_end - start) * 0.55)))
        P.add(start, first_end, (theme,), fx=["dim"], kind="hold", middle=True)
        P.text(start, first_end, str(num), "count")
        if t_end - P.t > 1.5 / fps:
            P.grid_cuts(P.t, t_end, beats, (theme,), [2, 1, 2], burst_every=0)
    drop_hit(P, drop, period)
    P.text(drop, drop + 2 * period, "1", "count")
    outro = min(max(5 * period, 2.5), 3.5)
    P.grid_cuts(P.t, end_t - outro, beats, (), [2, 2, 1, 2, 3, 2], burst_every=16)
    P.add(P.t, end_t, ("people",), fx=["fadeout_black"], kind="outro", middle=True, role="finale")
    if opts.get("title"):
        P.text(end_t - outro + 0.3, end_t - 0.4, opts["title"], "caption")
    return drop, end_t


def fit_countdown(st):
    themes = sum(1 for t in ("place", "ocean", "people", "underwater", "action", "golden") if st["tags"].get(t, 0) >= 3)
    s = 0.5 * themes / 6 + 0.25 * min(1, st["usable"] / 60) + 0.25 * min(1, st["action"] / 10)
    return s, [f"{themes} distinct moment types (5+ makes 10 different numbers)",
               "best for 'top 10 moments' energy with a strong drop shot"]


# ---------------------------------------------------------------- FILM ROLL
def plan_filmroll(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length)
    fps = P.fps
    step = 1 if period >= 0.42 else 2
    grid = [b for b in beats if b < drop - 0.2][::step]
    if not grid or grid[0] > 0.01:
        grid = [0.0] + grid
    photo_first = lambda c: 0.0 if c["image"] else 0.7
    k = 0
    pts = grid + [drop - 3 / fps]
    for a, b in zip(pts, pts[1:]):
        if b - P.t < 3 / fps:
            continue
        k += 1
        fx = ["filmroll"] + (["leak"] if k % 5 == 0 else [])
        P.add(P.t, b, (), fx=fx, kind="flash", bias=photo_first)
        P.events.append((a, "click"))
        P.text(a, b, f"{k:02d}A", "counter")
        if k == 1:
            P.title_at = a
    P.white_flash(max(1, int(round((drop - P.t) * fps))), sfx=("swell",))  # the roll burns out
    drop_hit(P, drop, period, gap=False)
    outro = min(max(5 * period, 2.5), 3.5)
    P.grid_cuts(P.t, end_t - outro, beats, (), [2, 2, 1, 2, 3, 2], burst_every=16,
                bias=lambda c: 0.8 if c["image"] else 0.0)
    P.add(P.t, end_t, ("people",), fx=["filmroll", "freeze", "fadeout_white"], kind="outro", role="outro", middle=True)
    P.events.append((P.segs[-1]["t"], "click"))
    P.text(P.segs[-1]["t"], end_t, f"{k + 1:02d}A", "counter")
    return drop, end_t


def fit_filmroll(st):
    s = 0.6 * min(1, st["photos"] / 20) + 0.25 * min(1, st["videos"] / 20) + 0.15 * min(1, st["golden"] / 6)
    return s, [f"{st['photos']} photos (the roll wants 10-20 stills)",
               f"{st['videos']} videos for the full-frame second act"]


# ---------------------------------------------------------------- ONE TAKE
def plan_onetake(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length)
    moving = lambda c: 0.0 if c.get("dir", "static") != "static" else 2.0
    hook_end = on_beat(beats, max(2 * period, 1.2))
    seg = P.add(0, hook_end, (), kind="hook", middle=True, bias=moving)
    P.title_at = 0.3
    state = {"dir": seg["clip"].get("dir", "static") if seg else "static"}

    def flow(start, end, pattern):
        grid = [b for b in beats if start - 1e-3 <= b <= end + 1e-3]
        half = sorted(set([round(b, 4) for b in grid] + [round((a + b) / 2, 4) for a, b in zip(grid, grid[1:])]))
        if not half or half[0] > start + 1e-3:
            half = [start] + half
        if half[-1] < end - 1e-3:
            half.append(end)
        i = 0
        while i < len(half) - 1:
            j = min(i + rng.choice(pattern), len(half) - 1)
            cur = state["dir"]
            fresh = [c for c in pool.clips if c.get("dir") == cur and len(c["used"]) < 2 and not c["image"]]
            fx = []
            if cur == "static" or not fresh:  # change direction through a whip-spin
                counts = {}
                for c in pool.clips:
                    if c.get("dir", "static") != "static" and len(c["used"]) < 2 and not c["image"]:
                        counts[c["dir"]] = counts.get(c["dir"], 0) + 1
                if counts:
                    state["dir"] = max(counts, key=counts.get)
                    if cur != "static":
                        fx = ["spin"]
                        P.events.append((P.t, "whoosh"))
            d = state["dir"]
            P.add(P.t, half[j], (), fx=fx, kind="body",
                  bias=lambda c, d=d: (0.0 if c.get("dir") == d else 1.8) + (0.6 if c["image"] else 0.0))
            i = j

    flow(P.t, drop, [3, 4, 2, 4])  # long, gliding takes before the drop
    drop_hit(P, drop, period)
    outro = min(max(5 * period, 2.5), 3.5)
    flow(P.t, end_t - outro, [2, 2, 3, 2, 1])
    d = state["dir"]
    P.add(P.t, end_t, (), fx=["fadeout_white"], kind="outro", middle=True,
          bias=lambda c: (0.0 if c.get("dir") == d else 1.0))
    return drop, end_t


def fit_onetake(st):
    share = st["moving"] / max(1, st["usable"])
    s = 0.4 * min(1, st["moving"] / 35) + 0.25 * st["dir_types"] / 4 + 0.35 * share
    return s, [f"{st['moving']} clips with clear camera movement (needs ~20; drone, walking POV, boat, gimbal)",
               f"{st['dir_types']} movement directions available"]


# ---------------------------------------------------------------- THE CREW
def plan_characters(P, music, pool, length, rng, opts):
    beats, period, drop, end_t = setup(music, length)
    fps = P.fps
    chars = [c for c in pool.clips if c["role"] == "char"]
    if len(chars) < 2:
        raise SystemExit("the 'characters' concept needs 2+ clips cast as char:NAME in the review, e.g. "
                         "curate.py --out casting --set \"CLIP_005.mp4=char:Lea\"")
    chars = chars[:6]
    hook_end = on_beat(beats, max(2 * period, 1.2))
    P.add(0, hook_end, ("people",), kind="hook", role="hook", middle=True)
    P.text(0.15, hook_end, opts.get("hook_text") or "meet the crew", "caption")
    slot = max(1.2, min(2.8, (drop - P.t) / len(chars)))
    for k, c in enumerate(chars):
        if P.t >= drop - 0.6:
            break
        end = drop if k == len(chars) - 1 else min(drop - 0.6, on_beat(beats, P.t + slot))
        ctx_end = P.t + max(0.0, (end - P.t) - 2 * period)
        if ctx_end - P.t > 0.3:  # a bit of their world first
            P.grid_cuts(P.t, ctx_end, beats, ("people",), [1, 2], burst_every=0)
        seg = P.add(P.t, end, (), fx=["freeze"], kind="hold", clip=c, src=round(max(0.0, c.get("best_t") or 0.0), 3))
        if seg:
            ft = seg["t"] + seg["frames"] / fps * 0.6
            P.events += [(ft, "click"), (seg["t"], "whoosh")]
            P.text(ft, end, (c.get("char") or "").upper(), "name")
    if P.t < drop - 0.5 / fps:
        P.grid_cuts(P.t, drop, beats, ("people",), [1, 2], burst_every=0)
    drop_hit(P, drop, period)
    outro = min(max(5 * period, 2.5), 3.5)
    P.grid_cuts(P.t, end_t - outro, beats, (), [2, 2, 1, 2, 3, 2], burst_every=16)
    P.add(P.t, end_t, ("people",), fx=["fadeout_black"], kind="outro", role="finale", middle=True)
    if opts.get("title"):
        P.text(end_t - outro + 0.3, end_t - 0.4, opts["title"], "caption")
    P.title_at = None
    return drop, end_t


def fit_characters(st):
    s = 0.7 * min(1, st["chars"] / 3) + 0.3 * (st["faces"] >= 6)
    return s, [f"{st['chars']} people cast with names (cast 3-6 with char:NAME)",
               f"{st['faces']} face shots available"]


CONCEPTS = {
    "colour": {"own_hook": False, "plan": plan_colour, "fit": fit_colour, "grade": "natural", "chrono": False,
               "roles": {"opener", "drop", "outro"},
               "pitch": "COLOUR JOURNEY: the trip told through the colour wheel. It opens with a rainbow palette-sweep "
                        "burst, travels deep blue → turquoise → green → gold → sunset pink, cuts by matching colour, "
                        "and puts colour names on screen as chapters.",
               "sound": "whoosh on each colour change, riser → impact on the drop"},
    "rewind": {"own_hook": True, "plan": plan_rewind, "fit": fit_rewind, "grade": "day", "chrono": True,
               "roles": {"finale", "drop"},
               "pitch": "REWIND: open on the ending, freeze ('how did we get here?'), the tape rewinds the whole day "
                        "backwards, then it plays forward and closes full circle on the opening shot.",
               "sound": "tape-stop on the freeze, tape-rewind chatter with the music muffled, a click back to play"},
    "countdown": {"own_hook": True, "plan": plan_countdown, "fit": fit_countdown, "grade": "pulse", "chrono": False,
                  "roles": {"hook", "drop", "finale"},
                  "pitch": "COUNTDOWN: a heartbeat in the dark, then giant numerals 10 → 2 accelerating into the beat. "
                           "The drop is number 1.",
                  "sound": "heartbeat intro, a whoosh on every number, the gap, then riser → impact on #1"},
    "filmroll": {"own_hook": False, "plan": plan_filmroll, "fit": fit_filmroll, "grade": "day", "chrono": True,
                 "roles": {"drop", "outro"},
                 "pitch": "FILM ROLL: act one is a roll of 35 mm exposures (sprocket holes, frame counter, a shutter "
                          "click on every beat, light leaks). The roll burns out to white and the drop explodes into "
                          "full-frame living footage.",
                 "sound": "a shutter click on every beat, a swell into the burn-out, impact on the drop"},
    "onetake": {"own_hook": False, "plan": plan_onetake, "fit": fit_onetake, "grade": "teal-orange", "chrono": False,
                "roles": {"drop"},
                "pitch": "ONE TAKE: every cut keeps the motion flowing the same way, so the trip feels like one continuous "
                         "camera move. The direction only turns through a whip-spin. No flashes, pure flow.",
                "sound": "whooshes only on direction changes; let the music breathe"},
    "characters": {"own_hook": True, "plan": plan_characters, "fit": fit_characters, "grade": "day", "chrono": True,
                   "roles": {"hook", "drop", "finale", "char"},
                   "pitch": "THE CREW: freeze-frame name cards introduce each person, everyone comes together on the "
                            "drop, and it ends on the group.",
                   "sound": "a whoosh into each person, a camera click on each freeze, impact on the drop"},
}
