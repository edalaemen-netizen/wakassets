"""Colour grading presets for Pulse edits, measured from the reference reels.

Measured (analyze_reference.py "Colour grade"):
  Maldives reel  - cool overall (R-B -0.14), saturation 0.47, LIFTED blacks (5th pct 0.14),
                   ROLLED-OFF whites (95th pct ~0.75): a teal, matte, "ocean film" look. Stays constant.
  Mamon reel     - a TIME-OF-DAY ARC: it opens cool and saturated (sat 0.55, R-B -0.19) and ends
                   neutral-warm, bright and airy (sat 0.30, luma 0.54, whites 0.90, R-B ~0). Blacks stay lifted (~0.14).

Presets:
  pulse  - constant teal matte look (Maldives)
  day    - interpolates morning (cool, punchy) -> golden afternoon (warm, airy, softer saturation) over the edit
  teal-orange - classic travel blockbuster look (teal shadows/water, warm skin/highlights)
  natural- light clean-up only
  + the creative-direction LOOKS menu below (golden-film, blue-hour, noir, pastel-dream, vintage-16mm, sun-bleached,
    neon-night, warm-earth, scandi-cool, kodak-warm, fuji-cool, warm-to-cool)
  none
A custom look can also be derived from any reference's report.json (grade_from_report).
"""
import json


def _look(lift, white, sat, contrast, shadows_b, highs_r, mids_b=0.0, gamma=1.0):
    lift, white = max(0.0, min(0.25, lift)), max(0.75, min(1.0, white))
    mid_lo = lift + (white - lift) * 0.22
    mid_hi = lift + (white - lift) * 0.76
    return (f"curves=all='0/{lift:.3f} 0.25/{mid_lo:.3f} 0.75/{mid_hi:.3f} 1/{white:.3f}',"
            f"eq=saturation={sat:.3f}:contrast={contrast:.3f}:gamma={gamma:.3f},"
            f"colorbalance=bs={shadows_b:.3f}:bm={mids_b:.3f}:rh={highs_r:.3f}:bh={-highs_r * 0.6:.3f}")


def grade_filter(preset, arc=0.0):
    """arc = position in the edit 0..1 (used by 'day')."""
    if preset in (None, "none"):
        return None
    if preset == "natural":
        return "eq=contrast=1.04:saturation=1.08"
    if preset == "pulse":
        return _look(lift=0.06, white=0.93, sat=1.2, contrast=1.05, shadows_b=0.07, highs_r=0.02, mids_b=0.03)
    if preset == "teal-orange":
        # shadows/cool areas to teal, highlights + skin to orange, but gently so people don't turn orange
        return (_look(lift=0.04, white=0.95, sat=1.15, contrast=1.07, shadows_b=0.10, highs_r=0.07, mids_b=0.0)
                + ",colorbalance=gs=0.04:rm=0.03:gm=0.0")
    if preset == "day":
        a = max(0.0, min(1.0, arc))
        return _look(lift=0.05 + 0.03 * a, white=0.94 + 0.05 * a, sat=1.25 - 0.3 * a, contrast=1.06 - 0.05 * a,
                     shadows_b=0.06 - 0.07 * a, highs_r=0.0 + 0.07 * a, mids_b=0.03 - 0.05 * a,
                     gamma=1.0 + 0.06 * a)
    if preset in LOOKS:
        lk = LOOKS[preset]
        a = max(0.0, min(1.0, arc))
        f = _look(**lk["look"])
        if lk.get("arc"):  # light that changes with the emotional beat across the film
            end = dict(lk["look"], **lk["arc"])
            f = _look(**{k: lk["look"][k] + (end[k] - lk["look"][k]) * a for k in lk["look"]})
        return f + (("," + lk["extra"]) if lk.get("extra") else "")
    raise SystemExit(f"unknown grade preset {preset}")


# Creative-direction look menu. Each: an ffmpeg recipe + the human description used in proposals.
# Skin protection everywhere: highlights warm at most +0.07, saturation <= 1.25, no green push in mids.
LOOKS = {
    "golden-film": {"desc": "golden-hour warm film: low warm sun, soft directional light, ~3800K feel, medium contrast, fine grain",
                    "look": dict(lift=0.05, white=0.95, sat=1.12, contrast=1.04, shadows_b=0.0, highs_r=0.07, mids_b=-0.03),
                    "grain": "fine", "light": "warm, soft, low side light", "kelvin": "3500-4200K"},
    "blue-hour": {"desc": "moody blue hour: soft ambient light, cool 7000K+ shadows, low contrast, lifted blacks",
                  "look": dict(lift=0.08, white=0.9, sat=0.95, contrast=0.98, shadows_b=0.12, highs_r=0.02, mids_b=0.06),
                  "grain": "medium", "light": "soft, sourceless, after sunset", "kelvin": "7000-9000K"},
    "noir": {"desc": "high-contrast noir: hard light, deep blacks, near-monochrome, heavy grain",
             "look": dict(lift=0.0, white=1.0, sat=0.25, contrast=1.25, shadows_b=0.02, highs_r=0.0, mids_b=0.0),
             "grain": "heavy", "light": "hard, single-direction, strong shadows", "kelvin": "neutral"},
    "pastel-dream": {"desc": "soft pastel dream: bright, low contrast, gentle saturation, airy highlights",
                     "look": dict(lift=0.12, white=0.97, sat=0.85, contrast=0.9, shadows_b=0.04, highs_r=0.04, mids_b=0.02,
                                  gamma=1.08), "grain": "none", "light": "soft, diffused, overexposed feel", "kelvin": "5500K"},
    "vintage-16mm": {"desc": "vintage 16mm: faded blacks, warm mids, gate weave feel, strong grain and halation",
                     "look": dict(lift=0.1, white=0.9, sat=0.9, contrast=1.02, shadows_b=0.03, highs_r=0.06, mids_b=-0.02),
                     "grain": "heavy", "light": "natural, slightly warm", "kelvin": "4500K", "film": True},
    "sun-bleached": {"desc": "sun-bleached summer: bright, warm-neutral, soft saturation, blown but rolled highlights",
                     "look": dict(lift=0.08, white=0.99, sat=0.8, contrast=0.97, shadows_b=-0.01, highs_r=0.05, mids_b=-0.02,
                                  gamma=1.06), "grain": "fine", "light": "hard midday sun, bounced fill", "kelvin": "5800K"},
    "neon-night": {"desc": "neon night: deep blacks, saturated magenta/cyan practicals, high contrast",
                   "look": dict(lift=0.02, white=0.96, sat=1.25, contrast=1.15, shadows_b=0.1, highs_r=0.05, mids_b=0.05),
                   "grain": "medium", "light": "practical neon sources, hard", "kelvin": "mixed"},
    "warm-earth": {"desc": "warm earth tones: terracotta, ochre and sand; warm mids, muted greens, soft contrast",
                   "look": dict(lift=0.06, white=0.94, sat=0.95, contrast=1.03, shadows_b=-0.02, highs_r=0.07, mids_b=-0.06),
                   "grain": "fine", "light": "warm late-afternoon side light", "kelvin": "4000K"},
    "scandi-cool": {"desc": "crisp Scandinavian cool: clean whites, cool neutral shadows, low saturation, precise contrast",
                    "look": dict(lift=0.04, white=0.98, sat=0.82, contrast=1.06, shadows_b=0.07, highs_r=-0.01, mids_b=0.03),
                    "grain": "none", "light": "soft overcast daylight", "kelvin": "6500K"},
    "kodak-warm": {"desc": "analog Kodak emulation: warm skin, golden highlights, rich reds, gentle roll-off",
                   "look": dict(lift=0.05, white=0.94, sat=1.1, contrast=1.06, shadows_b=0.02, highs_r=0.06, mids_b=-0.03),
                   "grain": "fine", "light": "natural, warm", "kelvin": "4800K", "film": True},
    "fuji-cool": {"desc": "analog Fuji emulation: cool greens, cyan sky, neutral skin, clean blacks",
                  "look": dict(lift=0.04, white=0.95, sat=1.05, contrast=1.05, shadows_b=0.08, highs_r=0.02, mids_b=0.03),
                  "grain": "fine", "light": "natural, cool", "kelvin": "5800K", "film": True},
    "warm-to-cool": {"desc": "emotional arc: warm golden start cooling to blue-hour by the end",
                     "look": dict(lift=0.05, white=0.95, sat=1.12, contrast=1.04, shadows_b=0.0, highs_r=0.07, mids_b=-0.03),
                     "arc": dict(lift=0.08, white=0.9, sat=0.95, contrast=0.98, shadows_b=0.12, highs_r=0.02, mids_b=0.06),
                     "grain": "fine", "light": "sunset into dusk", "kelvin": "3800K -> 8000K"},
}


def grade_from_report(path):
    """Turn a reference's measured grade (report.json from analyze_reference.py) into a filter."""
    g = json.load(open(path))["visual"]["grade_overall"]
    typical_sat = 0.42  # typical ungraded phone/action-cam footage
    return _look(lift=g["p5"] * 0.6, white=min(1.0, g["p95"] + 0.12), sat=max(0.75, min(1.35, g["sat"] / typical_sat)),
                 contrast=1.03, shadows_b=-g["shadow_tint"] * 0.5, highs_r=g["high_tint"] * 0.5,
                 gamma=1.0 + (g["luma"] - 0.46) * 0.6)
