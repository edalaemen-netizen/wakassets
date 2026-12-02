#!/usr/bin/env python3
"""Analyse a reference edit: cuts, shot lengths, flash bursts, tempo, drop, cut/beat sync.

Usage:
  python3 analyze_reference.py VIDEO [--out DIR] [--scene 0.25]

Writes DIR/report.json, DIR/report.md and DIR/sheet_*.jpg contact sheets.
Requires ffmpeg/ffprobe; librosa is optional (enables tempo/drop/beat-sync metrics).
"""
import argparse, json, os, re, subprocess, sys


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height,r_frame_rate",
             "-of", "json", path])
    j = json.loads(r.stdout)
    v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = v["r_frame_rate"].split("/")
    return float(j["format"]["duration"]), int(v["width"]), int(v["height"]), float(n) / float(d)


def detect_cuts(path, thr):
    r = run(["ffmpeg", "-hide_banner", "-i", path, "-vf", f"select='gt(scene,{thr})',showinfo",
             "-vsync", "vfr", "-f", "null", "-"])
    return [float(x) for x in re.findall(r"pts_time:([0-9.]+)", r.stderr)]


def find_bursts(cuts, fps, max_gap_frames=3, min_len=5):
    """Runs of cuts spaced <= max_gap_frames apart = flash bursts."""
    bursts, cur = [], [cuts[0]] if cuts else []
    for a, b in zip(cuts, cuts[1:]):
        if (b - a) * fps <= max_gap_frames + 0.5:
            cur.append(b)
        else:
            if len(cur) >= min_len:
                bursts.append(cur)
            cur = [b]
    if len(cur) >= min_len:
        bursts.append(cur)
    out = []
    for b in bursts:
        # ease-out tail: following cuts whose gaps grow
        out.append({"start": round(b[0], 2), "end": round(b[-1], 2), "flashes": len(b),
                    "frames_per_flash": round((b[-1] - b[0]) / max(1, len(b) - 1) * fps, 1)})
    return out


def audio_metrics(path, cuts):
    try:
        import numpy as np, librosa
    except ImportError:
        return {"note": "librosa not installed; pip install librosa for tempo/drop/beat-sync"}
    import tempfile
    wav = tempfile.mktemp(suffix=".wav")
    if run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "22050", wav]).returncode != 0:
        return {"note": "no audio track"}
    y, sr = librosa.load(wav, sr=22050, mono=True)
    os.remove(wav)
    tempo, b = librosa.beat.beat_track(y=y, sr=sr)
    bt = librosa.frames_to_time(b, sr=sr)
    half = np.sort(np.concatenate([bt, (bt[:-1] + bt[1:]) / 2])) if len(bt) > 1 else bt
    hop = sr // 2
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    rms = rms / (rms.max() or 1)
    # drop = biggest loudness step (mean of next 4 s minus previous 4 s)
    best, drop = -1, None
    for i in range(8, len(rms) - 8):
        s = rms[i:i + 8].mean() - rms[i - 8:i].mean()
        if s > best:
            best, drop, di = s, i * 0.5, i
    if drop is not None:
        level = rms[di:di + 8].mean()
        for k in range(di - 1, max(0, di - 8), -1):
            if rms[k] >= 0.85 * level:
                drop = k * 0.5
    if drop is not None and len(bt):
        drop = float(bt[np.argmin(abs(bt - drop))])
    iso = [c for i, c in enumerate(cuts) if i == 0 or c - cuts[i - 1] > 0.2]
    sync = float(np.mean([min(abs(half - c)) <= 0.08 for c in iso])) if iso and len(half) else None
    rnd = np.random.default_rng(0).uniform(0, len(y) / sr, 2000)
    base = float(np.mean([min(abs(half - c)) <= 0.08 for c in rnd])) if len(half) else None
    return {"tempo_bpm": round(float(np.atleast_1d(tempo)[0]), 1), "beats": len(bt), "drop_sec": drop,
            "halfbeat_sync": round(sync, 2) if sync is not None else None,
            "halfbeat_sync_random_baseline": round(base, 2) if base is not None else None,
            "loudness_per_half_sec": [round(float(x), 2) for x in rms]}


def visual_profile(path, step=0.5):
    """Flash frames (white/black), whip/blur frames, colour-grade profile per section, vignette."""
    try:
        import numpy as np, cv2
    except ImportError:
        return {"note": "pip install numpy opencv-python-headless for colour/flash analysis"}
    cap = cv2.VideoCapture(path)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25
    flashes, rows, i = [], [], 0
    prev_white = prev_black = False
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        t = i / fps
        small = cv2.resize(fr, (160, int(160 * fr.shape[0] / fr.shape[1])))
        g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY).astype(np.float32)
        m = g.mean()
        white, black = m > 225 and g.std() < 30, m < 14
        if white and not prev_white:
            flashes.append({"t": round(t, 2), "type": "white"})
        if black and not prev_black and t > 0.2:
            flashes.append({"t": round(t, 2), "type": "black"})
        prev_white, prev_black = white, black
        if i % max(1, int(fps * step)) == 0 and not white and not black:
            hsv = cv2.cvtColor(small, cv2.COLOR_BGR2HSV).astype(np.float32)
            b, gg, r = [small[..., k].astype(np.float32) for k in range(3)]
            lo, hi = g < np.percentile(g, 20), g > np.percentile(g, 80)
            h, w = g.shape
            cy, cx = slice(h // 4, 3 * h // 4), slice(w // 4, 3 * w // 4)
            corners = np.concatenate([g[:h // 6, :w // 6].ravel(), g[:h // 6, -w // 6:].ravel(),
                                      g[-h // 6:, :w // 6].ravel(), g[-h // 6:, -w // 6:].ravel()])
            lap = cv2.Laplacian(g, cv2.CV_32F).var()
            rows.append({"t": t, "sat": float(hsv[..., 1].mean()) / 255, "luma": float(m) / 255,
                         "p5": float(np.percentile(g, 5)) / 255, "p95": float(np.percentile(g, 95)) / 255,
                         "warm": float((r.mean() - b.mean()) / 255),
                         "shadow_tint": float((r[lo].mean() - b[lo].mean()) / 255) if lo.any() else 0,
                         "high_tint": float((r[hi].mean() - b[hi].mean()) / 255) if hi.any() else 0,
                         "vignette": float(1 - corners.mean() / (g[cy, cx].mean() + 1e-6)), "blur": float(lap)})
        i += 1
    cap.release()
    if not rows:
        return {}
    import statistics as st
    blur_med = st.median(r["blur"] for r in rows)
    whips = [round(r["t"], 2) for r in rows if r["blur"] < blur_med * 0.15]
    dur = rows[-1]["t"]
    secs = []
    for k in range(4):
        a, b = dur * k / 4, dur * (k + 1) / 4
        rr = [r for r in rows if a <= r["t"] < b] or rows
        secs.append({"from": round(a, 1), "to": round(b, 1),
                     **{key: round(sum(r[key] for r in rr) / len(rr), 3)
                        for key in ("sat", "luma", "p5", "p95", "warm", "shadow_tint", "high_tint", "vignette")}})
    overall = {key: round(sum(r[key] for r in rows) / len(rows), 3)
               for key in ("sat", "luma", "p5", "p95", "warm", "shadow_tint", "high_tint", "vignette")}
    return {"flash_frames": flashes, "blur_whip_frames": whips[:40], "grade_overall": overall, "grade_by_quarter": secs}


def audio_texture(path):
    """Muffled (low-pass) stretches and sharp broadband transients (likely SFX: whooshes, impacts, risers)."""
    try:
        import numpy as np, librosa, tempfile
    except ImportError:
        return {}
    wav = tempfile.mktemp(suffix=".wav")
    if run(["ffmpeg", "-v", "error", "-y", "-i", path, "-vn", "-ac", "1", "-ar", "22050", wav]).returncode != 0:
        return {}
    y, sr = librosa.load(wav, sr=22050)
    os.remove(wav)
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=512))
    f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    hi = S[f > 4000].sum(0) / (S.sum(0) + 1e-9)
    t = librosa.frames_to_time(np.arange(S.shape[1]), sr=sr, hop_length=512)
    med = np.median(hi)
    muffled, start = [], None
    smooth = np.convolve(hi, np.ones(20) / 20, mode="same")
    for ti, v in zip(t, smooth):
        if v < med * 0.25 and start is None:
            start = ti
        elif v >= med * 0.25 and start is not None:
            if ti - start > 0.8:
                muffled.append([round(float(start), 2), round(float(ti), 2)])
            start = None
    flat = librosa.feature.spectral_flatness(S=S)[0]
    on = librosa.onset.onset_strength(S=librosa.amplitude_to_db(S), sr=sr)
    z = (on - on.mean()) / (on.std() + 1e-9)
    peaks = [round(float(t[k]), 2) for k in range(1, len(z) - 1)
             if z[k] > 3.5 and z[k] >= z[k - 1] and z[k] >= z[k + 1] and flat[k] > np.percentile(flat, 80)]
    return {"muffled_lowpass_sections": muffled, "noisy_transients_likely_sfx": peaks[:40]}


def sheets(path, out, dur):
    paths = []
    step = 20.0
    t, k = 0.0, 0
    while t < dur:
        p = os.path.join(out, f"sheet_{k:02d}.jpg")
        run(["ffmpeg", "-v", "error", "-y", "-ss", str(t), "-t", str(step), "-i", path, "-vf",
             "fps=5,scale=144:-2,drawtext=text='%{pts\\:hms}':x=4:y=4:fontsize=14:fontcolor=yellow:box=1:boxcolor=black,tile=10x10",
             "-frames:v", "1", p])
        paths.append(p)
        t += step
        k += 1
    return paths


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--out", default="analysis")
    ap.add_argument("--scene", type=float, default=0.25)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    dur, w, h, fps = probe(a.video)
    cuts = detect_cuts(a.video, a.scene)
    edges = [0.0] + cuts + [dur]
    shots = sorted(b - a_ for a_, b in zip(edges, edges[1:]))
    med = shots[len(shots) // 2] if shots else 0
    rep = {"duration": round(dur, 2), "size": f"{w}x{h}", "fps": fps, "cuts": len(cuts),
           "cuts_per_sec": round(len(cuts) / dur, 2), "median_shot_sec": round(med, 2),
           "shortest_shot_frames": round(shots[0] * fps) if shots else None,
           "bursts": find_bursts(cuts, fps) if cuts else [], "cut_times": [round(c, 2) for c in cuts]}
    rep["audio"] = audio_metrics(a.video, cuts)
    rep["audio_texture"] = audio_texture(a.video)
    rep["visual"] = visual_profile(a.video)
    rep["sheets"] = sheets(a.video, a.out, dur)
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1, default=float)
    au = rep["audio"]
    md = [f"# Analysis of {os.path.basename(a.video)}", "",
          f"- Duration {rep['duration']} s, {rep['size']} @ {fps:g} fps",
          f"- {rep['cuts']} cuts ({rep['cuts_per_sec']}/s), median shot {rep['median_shot_sec']} s, shortest {rep['shortest_shot_frames']} frames",
          f"- Tempo {au.get('tempo_bpm')} BPM, drop at {au.get('drop_sec')} s, half-beat sync {au.get('halfbeat_sync')} (random {au.get('halfbeat_sync_random_baseline')})",
          "", "## Flash bursts", ""]
    vis, tex = rep.get("visual", {}), rep.get("audio_texture", {})
    md += [f"- {b['start']}–{b['end']} s: {b['flashes']} flashes, ~{b['frames_per_flash']} frames each" for b in rep["bursts"]]
    md += ["", "## Transitions & sound design", "",
           f"- White/black flash frames: {[(x['t'], x['type']) for x in vis.get('flash_frames', [])]}",
           f"- Blur/whip frames: {vis.get('blur_whip_frames')}",
           f"- Muffled (low-pass) stretches: {tex.get('muffled_lowpass_sections')}",
           f"- Noisy transients (likely SFX hits/whooshes): {tex.get('noisy_transients_likely_sfx')}",
           "", "## Colour grade", "",
           f"- Overall: {vis.get('grade_overall')}"]
    md += [f"- {q['from']}–{q['to']} s: sat {q['sat']} luma {q['luma']} warm {q['warm']} "
           f"shadows {q['shadow_tint']} highlights {q['high_tint']} black {q['p5']} white {q['p95']}"
           for q in vis.get("grade_by_quarter", [])]
    md += ["", "Contact sheets: " + ", ".join(os.path.basename(p) for p in rep["sheets"]),
           "", "Next: open the sheets, label each burst's theme, note transitions (bars, spins, whips, fades)."]
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
