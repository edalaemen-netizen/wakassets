"""Depth maps for the Blender 2.5D parallax scripts (Depth Anything V2 Small, Apache-2.0).

Writes depth/<photo stem>_depth.png (8-bit, white = near), the file name the parallax scripts in production/blender/ expect.
ONLY the Small model is Apache-2.0: Base and Large are CC-BY-NC-4.0 (non-commercial), so this script refuses them.

One-time setup (the weights come from Hugging Face; the sandbox needs that host allowed):
  git clone --depth 1 https://github.com/DepthAnything/Depth-Anything-V2 DA2
  pip install torch torchvision opencv-python-headless numpy
  curl -L -o DA2/checkpoints/depth_anything_v2_vits.pth \\
    "https://huggingface.co/depth-anything/Depth-Anything-V2-Small/resolve/main/depth_anything_v2_vits.pth?download=true"
Run:  python3 scripts/depth_map.py --repo DA2 --photos PHOTO_DIR --out production/depth [--only IMG_006.jpg ...]
CPU is fine: ~5 s per 720p photo on 4 cores. A depth map is a hint: check it by eye (subject separated from background).
"""
import argparse, glob, os, sys


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True, help="clone of DepthAnything/Depth-Anything-V2")
    ap.add_argument("--weights", help="default: REPO/checkpoints/depth_anything_v2_vits.pth")
    ap.add_argument("--photos", required=True)
    ap.add_argument("--out", default="depth")
    ap.add_argument("--only", nargs="*", help="file names to process (default: every jpg/png)")
    ap.add_argument("--size", type=int, default=518)
    a = ap.parse_args()
    w = a.weights or os.path.join(a.repo, "checkpoints", "depth_anything_v2_vits.pth")
    if "vitb" in w or "vitl" in w or "vitg" in w:
        sys.exit("Base/Large/Giant are CC-BY-NC-4.0 (non-commercial). Use the Small model (vits), Apache-2.0.")
    if not os.path.exists(w):
        sys.exit(f"weights not found: {w}\nsee the setup lines at the top of this file")
    sys.path.insert(0, a.repo)
    import cv2, numpy as np, torch
    from depth_anything_v2.dpt import DepthAnythingV2
    m = DepthAnythingV2(encoder="vits", features=64, out_channels=[48, 96, 192, 384])
    m.load_state_dict(torch.load(w, map_location="cpu"))
    m.eval()
    files = sorted(f for ext in ("jpg", "jpeg", "png") for f in glob.glob(os.path.join(a.photos, "*." + ext)))
    if a.only:
        files = [f for f in files if os.path.basename(f) in a.only]
    os.makedirs(a.out, exist_ok=True)
    for f in files:
        d = m.infer_image(cv2.imread(f), a.size)
        d = (255 * (d - d.min()) / max(1e-6, d.max() - d.min())).astype(np.uint8)  # relative, white = near
        out = os.path.join(a.out, os.path.splitext(os.path.basename(f))[0] + "_depth.png")
        cv2.imwrite(out, d)
        print(out, d.shape)


if __name__ == "__main__":
    main()
