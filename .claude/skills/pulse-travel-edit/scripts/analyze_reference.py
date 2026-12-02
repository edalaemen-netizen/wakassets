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
    rep["sheets"] = sheets(a.video, a.out, dur)
    json.dump(rep, open(os.path.join(a.out, "report.json"), "w"), indent=1)
    au = rep["audio"]
    md = [f"# Analysis of {os.path.basename(a.video)}", "",
          f"- Duration {rep['duration']} s, {rep['size']} @ {fps:g} fps",
          f"- {rep['cuts']} cuts ({rep['cuts_per_sec']}/s), median shot {rep['median_shot_sec']} s, shortest {rep['shortest_shot_frames']} frames",
          f"- Tempo {au.get('tempo_bpm')} BPM, drop at {au.get('drop_sec')} s, half-beat sync {au.get('halfbeat_sync')} (random {au.get('halfbeat_sync_random_baseline')})",
          "", "## Flash bursts", ""]
    md += [f"- {b['start']}–{b['end']} s: {b['flashes']} flashes, ~{b['frames_per_flash']} frames each" for b in rep["bursts"]]
    md += ["", "Contact sheets: " + ", ".join(os.path.basename(p) for p in rep["sheets"]),
           "", "Next: open the sheets, label each burst's theme, note transitions (bars, spins, whips, fades)."]
    open(os.path.join(a.out, "report.md"), "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    sys.exit(main())
