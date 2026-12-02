#!/usr/bin/env python3
"""Creative director: read a casting and PITCH the best original concepts for THIS footage.

Every trip deserves its own idea. This scores all concepts (the 6 original ones in concepts.py plus the
reference-derived 'pulse' and 'day') against what was actually shot, then writes a pitch for the top 3 with:
logline, why it fits, original hook lines, signature moves, sound motif, grade, creative twists and the exact
build command.

Usage: python3 concept_pitch.py casting/casting.json [--place "Mamon Island"] [--music song.mp3] [--seed 1]
Writes casting/pitch.md next to the casting.
"""
import argparse, json, os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import concepts  # noqa: E402


def stats(items):
    use = [r for r in items if r["role"] not in ("reject",)]
    tag = {}
    for r in use:
        for t in r["tags"]:
            tag[t] = tag.get(t, 0) + 1
    bands = sum(1 for _, h in concepts.BANDS if sum(1 for r in use if concepts.hue_dist(r.get("hue", -1), h) <= 14) >= 3)
    known = [r for r in use if r.get("taken_src") in ("exif", "metadata")]
    span = (max(r["taken"] for r in known) - min(r["taken"] for r in known)) / 3600 if len(known) >= 2 else 0.0
    dirs = {r.get("move_dir") for r in use if r.get("move_dir") not in (None, "static")}
    return {"usable": len(use), "photos": sum(r["type"] == "photo" for r in use),
            "videos": sum(r["type"] == "video" for r in use), "tags": tag, "hue_bands": bands,
            "span_hours": span, "time_known": len(known) / max(1, len(use)),
            "faces": sum(1 for r in use if r.get("faces", 0) > 0), "group": tag.get("group", 0),
            "golden": tag.get("golden", 0), "action": tag.get("action", 0),
            "moving": sum(1 for r in use if r.get("move_dir") not in (None, "static")), "dir_types": len(dirs),
            "chars": sum(1 for r in use if r["role"] == "char"), "underwater": tag.get("underwater", 0),
            "natsound": tag.get("natsound", 0), "slowmo": tag.get("slowmo", 0)}


def fit_pulse(st):
    themes = sum(1 for t in ("ocean", "people", "place") if st["tags"].get(t, 0) >= 6)
    s = 0.5 * themes / 3 + 0.25 * min(1, st["usable"] / 60) + 0.25 * min(1, st["action"] / 10)
    return s, [f"{themes}/3 burst themes with 6+ shots (ocean, people, place)", "a fast, punchy teaser"]


def fit_day(st):
    s = 0.3 * (st["span_hours"] >= 3) + 0.25 * (st["underwater"] >= 3) + 0.2 * (st["golden"] >= 4) \
        + 0.25 * (st["group"] >= 1 or st["faces"] >= 6)
    return s, [f"spans {st['span_hours']:.1f} h, {st['underwater']} underwater, {st['golden']} golden-hour shots",
               "best when the footage covers morning to sunset with people"]


ALL = dict({k: {"fit": v["fit"], "pitch": v["pitch"], "sound": v["sound"], "grade": v["grade"]}
            for k, v in concepts.CONCEPTS.items()},
           pulse={"fit": fit_pulse, "grade": "pulse",
                  "pitch": "PULSE: three themed flash-bursts (ocean, people, place) that ease out onto hero shots, a "
                           "bars-in breath, a hard drop, then pure beat energy.",
                  "sound": "whoosh into bursts, the gap, riser → impact, underwater dips"},
           day={"fit": fit_day, "grade": "day",
                "pitch": "DAY: one day told in order. A face hook, the arrival, a plunge into a muffled underwater world "
                         "that opens into the drop, chapters split by white flashes, the colour warming toward sunset, "
                         "and the group at the end.",
                "sound": "splash and swell on the plunge, muffled music opening into the drop, whooshes on chapters"})

HOOKS = {
    "colour": ["Every colour of {place}.", "{place}, one colour at a time.", "I didn't edit these colours."],
    "rewind": ["How did we get here?", "Wait. Let me rewind.", "This is how the day ended. Here's how it started."],
    "countdown": ["10 moments from {place} I'll never forget", "Ranking the best moments of {place}",
                  "Counting down the best day of the trip"],
    "filmroll": ["36 exposures of {place}", "Shot on memories. Lived in real life.", "One roll. One island."],
    "onetake": ["One day. One move.", "Don't blink, it's all one motion.", "{place} in one breath"],
    "characters": ["Meet the crew", "Strangers on Monday. Family by sunset.", "Everyone you meet in {place}"],
    "pulse": ["{place} is not what you think", "POV: you finally booked {place}", "Save this before you go to {place}"],
    "day": ["A whole day in {place} in 60 seconds", "From sunrise to the last boat home", "We came as strangers"],
}

TWISTS = [
    (lambda st: st["natsound"] >= 3, "Add `--natsound`: {n} clips have real laughs and splashes; let them breathe under the music."),
    (lambda st: st["golden"] >= 4, "Add `--film`: {g} golden-hour shots will glow with halation and grain."),
    (lambda st: st["slowmo"] >= 2, "{s} slow-motion (≥50 fps) clips: the body speed ramps will use them; keep `--simple` off."),
    (lambda st: st["moving"] >= 12, "Add `--match-cuts`: {m} clips have clear camera movement for match-on-action."),
    (lambda st: st["photos"] >= 12, "{p} photos: perfect flash material. Try the film-roll act or pulse bursts."),
    (lambda st: st["underwater"] >= 3, "{u} underwater shots: the muffled-music trick is available (day, or pulse dips)."),
    (lambda st: st["usable"] < 25, "Only {usable} usable files: keep it short (`--length 30`) so nothing repeats."),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("casting")
    ap.add_argument("--place", default="this place")
    ap.add_argument("--music", default="song.mp3")
    ap.add_argument("--seed", type=int, default=1)
    a = ap.parse_args()
    items = json.load(open(a.casting))["items"]
    st = stats(items)
    rng = random.Random(a.seed)
    # the user asked for originality: original concepts get a small edge over the reference-derived engines
    def scored(k):
        s, why = ALL[k]["fit"](st)
        return (round(min(1.0, s + (0.06 if k in concepts.CONCEPTS else 0.0)), 3), why)
    ranked = sorted(((scored(k), k) for k in ALL), key=lambda x: (-x[0][0], x[1] not in concepts.CONCEPTS))
    L = [f"# Creative pitch for {a.place}", "",
         f"Footage: {st['usable']} usable ({st['photos']} photos, {st['videos']} videos); {st['faces']} with faces; "
         f"{st['underwater']} underwater; {st['golden']} golden-hour; {st['moving']} moving-camera; "
         f"{st['hue_bands']} colour bands; spans {st['span_hours']:.1f} h ({int(st['time_known'] * 100)} % with real timestamps).",
         "", "## All concepts by fit", ""]
    L += [f"- **{k}**: {s:.2f}" for (s, _), k in ranked]
    casting_dir = os.path.dirname(os.path.abspath(a.casting))
    for n, ((score, why), k) in enumerate(ranked[:3], 1):
        c = ALL[k]
        hooks = [h.format(place=a.place) for h in HOOKS[k]]
        rng.shuffle(hooks)
        twists = [t.format(n=st["natsound"], g=st["golden"], s=st["slowmo"], m=st["moving"], p=st["photos"],
                           u=st["underwater"], usable=st["usable"]) for cond, t in TWISTS if cond(st)]
        flags = []
        if st["natsound"] >= 3:
            flags.append("--natsound")
        if st["golden"] >= 4 and k in ("day", "filmroll", "rewind", "characters"):
            flags.append("--film")
        if st["moving"] >= 12 and k in ("onetake", "pulse", "day"):
            flags.append("--match-cuts")
        hook_flag = f'--hook-text "{hooks[0]}"' if k not in ("countdown",) else ""
        L += ["", f"## Pitch {n}: {k.upper()}  (fit {score:.2f})", "", c["pitch"], "",
              "**Why it fits this footage:** " + "; ".join(why), "",
              "**Hook lines (original, pick one or write your own):** " + " / ".join(f"“{h}”" for h in hooks), "",
              f"**Sound motif:** {c['sound']}.  **Grade:** `{c['grade']}`", ""]
        if k == "characters" and st["chars"] < 2:
            L += ["**Before rendering:** cast 3–6 people in the review, e.g. "
                  "`curate.py --out casting --set \"CLIP_005.mp4=char:Lea\"`.", ""]
        if twists:
            L += ["**Creative twists:**"] + [f"- {t}" for t in twists[:4]] + [""]
        cmd = (f"python3 scripts/build_edit.py --casting {os.path.join(casting_dir, 'casting.json')} --music {a.music} "
               f"--concept {k} {hook_flag} --title \"{a.place}\" {' '.join(flags)} --out {k}.mp4 --plan-only")
        L += ["**Build (plan first):**", "```", " ".join(cmd.split()), "```"]
    L += ["", "_Scores are a starting point. Combine ideas, ignore them, or invent a new concept: "
          "concepts.py shows how to add one._"]
    out = os.path.join(casting_dir, "pitch.md")
    open(out, "w").write("\n".join(L) + "\n")
    print("\n".join(L))
    print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
