#!/usr/bin/env python3
"""Delivery QC for a finished reel (analysis only, writes nothing but the report).

Checks against the playbook (reference/pro-playbook.md section 7-8):
  * format: 9:16, 1080x1920, ~30 fps, H.264, 8-16 Mbps video, AAC 48 kHz
  * sync: picture and audio durations match (no drift)
  * loudness: -14 +/-1 LUFS integrated, true peak <= -1 dBTP
  * no unintended black frames or frozen (stuck) frames, first frame not black or white
  * hook: a cut or a face within the first 1.5-3 s, cut rate per quarter
  * with --plan (the .plan.json written by build_edit.py): shot reuse and back-to-back repeats

Usage: python3 qc_check.py reel.mp4 [--plan reel.plan.json] [--out qc_report.md]
Exit code 0 = deliverable, 1 = at least one FAIL (warnings do not fail).
"""
import argparse, json, re, subprocess, sys
from collections import Counter

RES = []


def rec(level, name, detail):
    RES.append((level, name, detail))


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True)


def probe(path):
    r = run(["ffprobe", "-v", "error", "-show_entries",
             "format=duration,bit_rate:stream=codec_type,codec_name,profile,width,height,avg_frame_rate,sample_rate,"
             "duration,bit_rate", "-of", "json", path])
    return json.loads(r.stdout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video")
    ap.add_argument("--plan")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    j = probe(a.video)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    au = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    if not v:
        print("no video stream")
        return 1
    n, d = v["avg_frame_rate"].split("/")
    fps = float(n) / float(d) if float(d) else 0
    w, h = v["width"], v["height"]
    rec("PASS" if (w, h) == (1080, 1920) else ("WARN" if abs(w / h - 9 / 16) < 0.01 else "FAIL"),
        "resolution", f"{w}x{h} (target 1080x1920, 9:16)")
    rec("PASS" if 23 <= fps <= 60 else "WARN", "frame rate", f"{fps:.2f} fps")
    rec("PASS" if v["codec_name"] == "h264" else "WARN", "codec", f"{v['codec_name']} {v.get('profile', '')}")
    vbr = int(v.get("bit_rate") or j["format"].get("bit_rate") or 0) / 1e6
    rec("PASS" if 6 <= vbr <= 18 else "WARN", "video bitrate", f"{vbr:.1f} Mbps (target 8-15)")
    if not au:
        rec("FAIL", "audio", "no audio stream")
    else:
        rec("PASS" if au.get("codec_name") == "aac" and au.get("sample_rate") == "48000" else "WARN", "audio format",
            f"{au.get('codec_name')} {au.get('sample_rate')} Hz")
        dv, da = float(v.get("duration") or 0), float(au.get("duration") or 0)
        rec("PASS" if abs(dv - da) < 0.1 else "FAIL", "picture/audio sync", f"video {dv:.2f}s, audio {da:.2f}s")
        r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-vn", "-af", "ebur128=peak=true", "-f", "null", "-"])
        I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
        TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r.stderr)
        if I:
            li = float(I[-1])
            rec("PASS" if abs(li + 14) <= 1 else ("WARN" if abs(li + 14) <= 3 else "FAIL"), "loudness",
                f"{li:.1f} LUFS integrated (target -14)")
        if TP:
            tp = float(TP[-1])
            rec("PASS" if tp <= -0.9 else "WARN", "true peak", f"{tp:.1f} dBTP (target <= -1)")
    dur = float(j["format"]["duration"])
    r = run(["ffmpeg", "-hide_banner", "-nostats", "-i", a.video, "-vf",
             "blackdetect=d=0.12:pix_th=0.06,freezedetect=n=0.002:d=1.6", "-an", "-f", "null", "-"])
    blacks = [(float(s), float(e)) for s, e in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", r.stderr)]
    blacks = [b for b in blacks if b[0] < dur - 1.3]  # the ending fade to black is intended
    rec("PASS" if not blacks else "FAIL", "unintended black frames", str(blacks[:5]) if blacks else "none")
    freezes = re.findall(r"freeze_start: ([\d.]+)", r.stderr)
    rec("PASS" if not freezes else "WARN", "frozen frames (>1.6 s)", ", ".join(freezes[:6]) if freezes else "none")
    r = run(["ffmpeg", "-hide_banner", "-i", a.video, "-vf", "signalstats,metadata=print:key=lavfi.signalstats.YAVG",
             "-frames:v", "1", "-f", "null", "-"])
    y = re.findall(r"YAVG=([\d.]+)", r.stderr)
    if y:
        yv = float(y[0])
        rec("PASS" if 20 < yv < 235 else "WARN", "first frame", f"mean luma {yv:.0f} (a black or white first frame "
            f"wastes the hook; fine only for a deliberate white-fade open)")
    r = run(["ffmpeg", "-hide_banner", "-i", a.video, "-vf", "select='gt(scene,0.25)',showinfo", "-an", "-f", "null", "-"])
    cuts = [float(x) for x in re.findall(r"pts_time:([\d.]+)", r.stderr)]
    first = cuts[0] if cuts else dur
    q = [sum(1 for c in cuts if dur * k / 4 <= c < dur * (k + 1) / 4) / (dur / 4) for k in range(4)]
    rec("PASS" if first <= 3.0 else "WARN", "hook pace", f"first cut at {first:.2f}s (keep something changing in 0-3 s)")
    rec("PASS" if min(q) >= 0.6 else "WARN", "cut rate per quarter", " / ".join(f"{x:.1f}/s" for x in q))
    try:
        import cv2
        cap = cv2.VideoCapture(a.video)
        cap.set(cv2.CAP_PROP_POS_MSEC, 700)
        okf, fr = cap.read()
        if okf:
            fd = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
            g = cv2.cvtColor(cv2.resize(fr, (540, int(540 * fr.shape[0] / fr.shape[1]))), cv2.COLOR_BGR2GRAY)
            faces = len(fd.detectMultiScale(g, 1.12, 6, minSize=(24, 24)))
            rec("PASS" if faces else "INFO", "face in the hook", f"{faces} face(s) at 0.7 s (faces stop the scroll)")
    except Exception:
        pass
    if a.plan:
        p = json.load(open(a.plan))
        segs = [s for s in p["segments"] if s["clip"] != "WHITE"]
        cnt = Counter(s["clip"] for s in segs)
        top = cnt.most_common(3)
        rec("PASS" if top and top[0][1] <= 5 else "WARN", "shot reuse", ", ".join(f"{c} x{n}" for c, n in top))
        b2b = sum(1 for x, y in zip(segs, segs[1:]) if x["clip"] == y["clip"] and x["kind"] != "body"
                  and y.get("speed", 1) == 1 and x.get("speed", 1) == 1)
        rec("PASS" if b2b == 0 else "WARN", "back-to-back repeats", f"{b2b}")
        t = 0.0
        holes = 0
        for s in p["segments"]:
            holes += abs(s["t"] - t) > 0.02
            t = s["t"] + s["frames"] / fps
        rec("PASS" if holes == 0 else "FAIL", "timeline continuity (plan)", f"{holes} gaps")
    lines = [f"# QC report: {a.video}", "", "| Result | Check | Detail |", "|---|---|---|"]
    lines += [f"| {lv} | {n} | {d} |" for lv, n, d in RES]
    fails = [r for r in RES if r[0] == "FAIL"]
    lines += ["", "**DELIVERABLE**" if not fails else f"**NOT DELIVERABLE**: {len(fails)} failure(s)"]
    txt = "\n".join(lines)
    print(txt)
    if a.out:
        open(a.out, "w").write(txt + "\n")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
