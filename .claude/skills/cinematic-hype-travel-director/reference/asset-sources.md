# Asset and tool sources (GitHub first, free first)

**Status: NOT verified live.** This session could only read this repository, so stars, last push and licences below come from
general knowledge and may be outdated. Before using any item run the check at the end, read its licence, and log it in `licensing.md`.
If a licence is unclear, do not use the asset.

## Blender
| Need | Repo | Notes |
|---|---|---|
| Drive Blender from Claude | `ahujasid/blender-mcp` | MCP server + add-on; also the Higgsfield "use Blender" MCP (`/use-blender`, package `fnf-blender-mcp`) which needs no add-on |
| Official source / Python API | `blender/blender` | GPL; the `bpy` module is on PyPI (used by `motion_reference.py` tests) |
| Free HDRIs, textures, models | Poly Haven (polyhaven.com, API repo `Poly-Haven/Public-API`) | CC0: the safest asset source; site, not a repo |
| Depth maps for 2.5D parallax | `DepthAnything/Depth-Anything-V2` | check which model size: the small one is Apache-2.0, larger ones are non-commercial |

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
| Retro and UI blips generated locally | `chr15m/jsfxr` | generates sounds, so no download licence issue |
| Sound library API | `MTG/freesound` (Freesound.org) | licence is **per sound** (CC0 / CC-BY / non-commercial): log each one |
| Generative audio | `facebookresearch/audiocraft` | code is MIT but model weights are non-commercial: do not use for a monetised film |
| Free SFX/music sites (not GitHub) | Pixabay, Mixkit, Zapsplat, YouTube Audio Library, Uppbeat | read the licence page for each clip |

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
