# Asset and tool sources (GitHub first, free first)

**Status:** the 4 repos marked ✔ were cloned and read on 2026-12-02 (licence file, README, last commit). Everything else is from
general knowledge and may be outdated. Before using any item run the check at the end, read its licence, and log it in `licensing.md`.
If a licence is unclear, do not use the asset.

## Blender
| Need | Repo | Notes |
|---|---|---|
| Drive Blender from Claude ✔ | `ahujasid/blender-mcp` (renamed **mcp-for-blender**; PyPI `mcp-for-blender`, `uvx blender-mcp` still works; last commit 2026-12-01) | GPL-3.0. Needs the Blender add-on running; 12 tools incl. Poly Haven / Sketchfab / Poly Pizza search+import (Poly Haven is CC0). Its README says the only official repo is `ahujasid/mcp-for-blender` and warns against ZIPs from other accounts. AI 3D generators (Meshy, Tripo, Hyper3D, Hunyuan3D) and its "premium" mode are PAID: estimate first. Alternative: Higgsfield `/use-blender` (`fnf-blender-mcp`), no add-on |
| Official source / Python API | `blender/blender` | GPL; the `bpy` module is on PyPI (used by `motion_reference.py` tests) |
| Free HDRIs, textures, models | Poly Haven (polyhaven.com, API repo `Poly-Haven/Public-API`) | CC0: the safest asset source; site, not a repo |
| Depth maps for 2.5D parallax ✔ | `DepthAnything/Depth-Anything-V2` (code Apache-2.0; last commit 2026-03-24) | **Only the Small model (24.8M) is Apache-2.0; Base and Large are CC-BY-NC-4.0 (non-commercial)**; weights are downloaded from Hugging Face. Use Small for anything monetised. **Tested 2026-12-02 on CPU (4 cores, ~5 s per 720p photo): face, turtle and painted plate separated cleanly; `scripts/depth_map.py` wraps it** and writes `depth/<stem>_depth.png` (white = near) for the Blender parallax scripts `run.py` makes a depth map from an image, `run_video.py` from a video |

## Video AI, upscaling, interpolation
| Need | Repo | Notes |
|---|---|---|
| Local node-based generation | `comfyanonymous/ComfyUI` | GPL; runs Wan and LTX models |
| Open video models | `Wan-Video/Wan2.1`, `Lightricks/LTX-Video` | check each model's licence and commercial terms |
| Image upscaling | `xinntao/Real-ESRGAN`, `upscayl/upscayl` | Upscayl is AGPL (fine as a tool, not as embedded code) |
| Smooth slow motion | `nihui/rife-ncnn-vulkan`, `n00mkrad/flowframes` | RIFE frame interpolation |
| Face restore (only when the person agreed and the level allows) | `TencentARC/GFPGAN` | never changes identity; log the level |

## Editing, timeline and interchange
| Need | Repo | Notes |
|---|---|---|
| Timeline interchange (Resolve, Premiere, others) | `AcademySoftwareFoundation/OpenTimelineIO` | Apache-2.0; complements our CMX3600 EDL |
| Python video editing | `Zulko/moviepy` | MIT; our engine uses FFmpeg directly |
| HTML-to-video compositions | `heygen-com/hyperframes` | check licence before use |
| Beat and tempo analysis | `librosa/librosa`, `CPJKU/madmom` | used by `build_edit.py` (librosa) |

## Sound
| Need | Repo / source | Notes |
|---|---|---|
| Subtitles, speech spans | `openai/whisper`, `SYSTRAN/faster-whisper` | MIT |
| UI blips, pops, clicks generated locally ✔ | `chr15m/jsfxr` (UNLICENSE = public domain; last commit 2026-05-05) | `sfxr.js` + `sfxr-to-wav` (Node) turn parameters into WAV: sounds you generate carry no download licence. Retro/game flavour: good for text pops and UI ticks, not for whooshes or ambience |
| Sound library ✔ | Freesound.org (its website source is `MTG/freesound`, AGPL-3.0) | The repo is the website code, **not the sounds**. Sounds and the API live on freesound.org (API key needed); licence is **per sound** (CC0 / CC-BY / non-commercial): log each one |
| Generative audio | `facebookresearch/audiocraft` | code is MIT but model weights are non-commercial: do not use for a monetised film |
| Free SFX/music sites (not GitHub) | Pixabay, Mixkit, Zapsplat, YouTube Audio Library, Uppbeat | read the licence page for each clip |

## VFX, transitions, overlays, LUTs (searched 2026-12-02)
GitHub has little ready-made footage for VFX: overlays, light leaks and grain are mostly on websites with their own terms. What is on GitHub:
| Need | Source | Licence / status |
|---|---|---|
| Transitions ✔ | `gre/gl-transitions` (121 GLSL transitions; last commit 2026-06-10) | MIT; per-file `// License:` header: 118 MIT, `InvertedPageCurl` BSD-3, `StereoViewer` BSD-2: all fine to use, keep the notice. Needs a GL renderer: the `ffmpeg-gl-transition` filter (no licence stated: do not rely on it) or `ffmpeg-concat` (MIT, Node). Our FFmpeg has 59 built-in `xfade` transitions and no GL filter, so use gl-transitions as a **reference to rebuild looks** in xfade, Resolve Fusion or Blender, not as a drop-in |
| Light leaks, film grain, overlays | not on GitHub: PremiumBeat free grain set, Motion Array / VFX Footage free light leaks, Uppbeat overlays, Mixkit, Pexels, Pixabay | each site has its own terms (most are royalty-free, not CC0, some need attribution): log the page URL and licence per file. Our engine already makes procedural light leaks, grain, flashes and glitch with FFmpeg (no licence issue): prefer those |
| LUTs | Q-DDL 800 free 3D LUTs (CC-BY, commercial use, attribution), G'MIC colour presets (`.cube`, licence not confirmed), FreeVisuals | not GitHub-hosted; confirm the licence on the page. `grading.py` has 16 built-in looks, no licence issue |
| SFX ✔ | `arnofaure/free-sfx` | CC-BY 4.0 (credit the author), 2017, author says "more for experimenting than production". The repo is only the preview site: the sounds are a zip on studionora.ca (a host not allowed in this sandbox). Folders: Alert, Input, Music, SciFi, Voice, Woosh. Good for quick whooshes and UI sounds, not hero sounds |
| CC0 SFX packs | OpenGameArt (opengameart.org CC0 sound collections) | CC0 per pack: check each pack's page |

Not found on GitHub despite searching: an "awesome" list of CC0 video overlays or a CC0 LUT repository. Do not trust a repo that claims one without reading its LICENSE file.

## Fonts, LUTs, stock
| Need | Source | Notes |
|---|---|---|
| Fonts | `google/fonts` | OFL / Apache: safe for titles |
| LUTs | free LUT packs from the colourist's own site | licences vary a lot; prefer our built-in `grading.py` looks (no licence issue) |
| Stock B-roll | Pexels, Pixabay, Coverr | generic textures only: never a landmark you did not visit |

## Connected here (no GitHub needed)
Higgsfield (generation, motion control, SFX search, upscale), Adobe (Express, Firefly, Stock), Canva, Figma.

## Verify before use (run on your machine)
```bash
gh api repos/OWNER/REPO --jq '{name: .full_name, licence: .license.spdx_id, stars: .stargazers_count, pushed: .pushed_at, archived: .archived}'
```
Use only repos that are not archived, were pushed in the last year, and have a licence that allows your use (commercial if you monetise).
