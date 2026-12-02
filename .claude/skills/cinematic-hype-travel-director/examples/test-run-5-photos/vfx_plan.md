# VFX plan

Rules: subtle and motivated; ≤ 2 heavy effects per shot; no effect more than 3 times; no colour-changing compositing on faces.

| Shot | Timecode | Effect | Tool | Layers | Parameters | Intensity | Duration | Fallback | Why |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 00:00:00–00:01:02 | 2.5D parallax (heavy) | Blender script (blender/*.py) + Depth Anything depth map | photo plane displaced by depth, camera dolly | displace 0.18, dolly 0.45 units, 35 mm | 5/10 | shot length | FFmpeg push-in 1.0 → 1.05 (built in) | a still photo held on screen needs depth, not a flat zoom |
| 2 | 00:01:02–00:03:23 | glitch | built in (glitch) | RGB channel split + noise burst | 18 px, noise 40, 3 frames | 5/10 | 3 frames | shutter flash | built into the edit (transition / accent) |
| 3 | 00:03:23–00:05:00 | 2.5D parallax (heavy) | Blender script (blender/*.py) + Depth Anything depth map | photo plane displaced by depth, camera dolly | displace 0.18, dolly 0.45 units, 35 mm | 5/10 | shot length | FFmpeg push-in 1.0 → 1.05 (built in) | a still photo held on screen needs depth, not a flat zoom |
| 4 | 00:05:00–00:05:29 | aspect-ratio change | built in (bars) | black bars top/bottom | 12 % each | 3/10 | the pause | none | built into the edit (transition / accent) |
| 5 | 00:05:29–00:06:28 | camera shake | built in (shake) | decaying offset | 6 % → 0 in 0.2 s | 4/10 | 0.2 s | none | built into the edit (transition / accent) |
| 5 | 00:05:29–00:06:28 | 2.5D parallax (heavy) | Blender script (blender/*.py) + Depth Anything depth map | photo plane displaced by depth, camera dolly | displace 0.18, dolly 0.45 units, 35 mm | 5/10 | shot length | FFmpeg push-in 1.0 → 1.05 (built in) | a still photo held on screen needs depth, not a flat zoom |
| 14 | 00:11:16–00:11:28 | glitch | built in (glitch) | RGB channel split + noise burst | 18 px, noise 40, 3 frames | 5/10 | 3 frames | shutter flash | built into the edit (transition / accent) |
| 17 | 00:13:06–00:13:27 | whip with motion blur | built in (spin) / Resolve Transform + Motion Blur | rotation 0.7π → 0 + 3-frame blend | 8 frames | 6/10 | 8 frames | zoom through | built into the edit (transition / accent) |
| 21 | 00:17:13–00:17:27 | glitch | built in (glitch) | RGB channel split + noise burst | 18 px, noise 40, 3 frames | 5/10 | 3 frames | shutter flash | built into the edit (transition / accent) |
| all | whole film | film grain | built in (--film) / Resolve Film Grain | grain layer | 35 mm fine, opacity 10 % | 2/10 | whole film | none | film texture (--film): one consistent layer |
| all | whole film | halation | built in (--film) / Resolve Halation | red-orange glow around highlights | 15-22 % | 3/10 | whole film | bloom | film texture (--film): one consistent layer |
| all | whole film | vignette | built in (--film) / Resolve Vignette | radial darkening | ≈ 15 % corners | 2/10 | whole film | none | film texture (--film): one consistent layer |

**Rule check:** all VFX rules met
