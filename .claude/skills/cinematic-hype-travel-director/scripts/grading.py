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
    raise SystemExit(f"unknown grade preset {preset}")


def grade_from_report(path):
    """Turn a reference's measured grade (report.json from analyze_reference.py) into a filter."""
    g = json.load(open(path))["visual"]["grade_overall"]
    typical_sat = 0.42  # typical ungraded phone/action-cam footage
    return _look(lift=g["p5"] * 0.6, white=min(1.0, g["p95"] + 0.12), sat=max(0.75, min(1.35, g["sat"] / typical_sat)),
                 contrast=1.03, shadows_b=-g["shadow_tint"] * 0.5, highs_r=g["high_tint"] * 0.5,
                 gamma=1.0 + (g["luma"] - 0.46) * 0.6)
