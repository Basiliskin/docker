# Product Facts

> Single source of truth for all downstream marketing skills. No promotional material may claim more
> than this document supports.

## Verified facts

Every fact traced to a repository file, the README, or the user. The `source:` field is restricted to
`<repo-relative path>` | `README` | `user`.

### The product

- Three independent Docker command-line tools forming a local 3D-printing pipeline: flat image → depth map → relief STL → hollowed STL — source: AGENTS.md
- Each tool is a single self-contained Python script packaged as a Docker image on `python:3.11-slim-bookworm` — source: image-to-depth-docker/Dockerfile:1, depth-to-stl-docker/Dockerfile:1, stl-hollow-docker/Dockerfile:1
- Tools are invoked from the command line inside a container, with a bind-mounted data directory and container-relative input/output paths — source: image-to-depth-docker/README.md, depth-to-stl-docker/README.md, stl-hollow-docker/README.md
- No web app, no server, no account system; everything runs locally in Docker — source: repo scan (no web/backend modules present)

### image-to-depth

- Generates a grayscale depth map from a flat photo or illustration using Depth Anything V2 (monocular depth estimation) — source: image-to-depth-docker/image_to_depth.py:41-50
- Runs on CPU only — source: image-to-depth-docker/image_to_depth.py:43, image-to-depth-docker/Dockerfile:5
- Offers three model sizes (small/base/large); the default `small` is baked into the image at build time so default runs work offline, while base/large download on first use and need network — source: image-to-depth-docker/image_to_depth.py:25-29, image-to-depth-docker/Dockerfile:12
- Output convention: brighter = nearer; a flag inverts to dark = nearer — source: image-to-depth-docker/image_to_depth.py:50,97-98
- Survives out-of-memory by running each inference attempt in a forked child process and auto-retrying at successively lower resolutions — source: image-to-depth-docker/image_to_depth.py:145-173
- Can re-inject the source's fine detail (high-pass luminance) back onto the smooth depth map for crisp lines like engraving, fur, or foliage — source: image-to-depth-docker/image_to_depth.py:56-71
- Writes a grayscale PNG depth map — source: image-to-depth-docker/image_to_depth.py:102
- CPU inference takes tens of seconds to a few minutes per image depending on model size — source: image-to-depth-docker/README.md

### depth-to-stl

- Converts a grayscale depth map into a solid STL relief with a flat base, built as a top relief grid plus flat bottom and four side walls — source: depth-to-stl-docker/depth_to_stl.py:47-99
- Physical dimensions are in millimetres: peak height, base thickness, and mm-per-pixel footprint — source: depth-to-stl-docker/depth_to_stl.py:107-114
- Downscales with INTER_AREA interpolation (avoids ringing spikes) and only uses cubic when upscaling — source: depth-to-stl-docker/depth_to_stl.py:35
- Gaussian low-pass smoothing is on by default and can be disabled or raised for busy artwork — source: depth-to-stl-docker/depth_to_stl.py:40-41,115-117
- Flips the Y axis so the printed model matches the image orientation — source: depth-to-stl-docker/depth_to_stl.py:60
- Reports watertightness and warns, without aborting, if the output mesh is not watertight — source: depth-to-stl-docker/depth_to_stl.py:97-98

### stl-hollow

- Hollows a watertight STL via manifold boolean difference: outer mesh minus a copy scaled down about its center of mass — source: stl-hollow-docker/stl_hollow.py:26-47
- Validates wall thickness against half the model's bounding-box diagonal and raises a clear error with the exact limit otherwise — source: stl-hollow-docker/stl_hollow.py:27-31
- Optional repair step before hollowing: merges vertices, drops degenerate faces, fixes normals — source: stl-hollow-docker/stl_hollow.py:20-24
- Handles multi-part STLs by concatenating scene components — source: stl-hollow-docker/stl_hollow.py:70
- Reports the percentage of material removed when both input and output are watertight — source: stl-hollow-docker/stl_hollow.py:93-97
- Advises adding 2-4 mm drainage/vent holes in the slicer before printing — source: stl-hollow-docker/stl_hollow.py:106

## Repository evidence

Concrete file paths in this repository that back the Verified facts.

- `AGENTS.md`
- `image-to-depth-docker/image_to_depth.py`
- `image-to-depth-docker/Dockerfile`
- `image-to-depth-docker/README.md`
- `depth-to-stl-docker/depth_to_stl.py`
- `depth-to-stl-docker/Dockerfile`
- `depth-to-stl-docker/README.md`
- `stl-hollow-docker/stl_hollow.py`
- `stl-hollow-docker/Dockerfile`
- `stl-hollow-docker/README.md`

## User-provided facts

Only the four non-derivable categories: production URL, primary goal, open-source status, features
not visible in the repository.

- Production URL: none
- Primary goal: portfolio / engineering visibility
- Open-source status: public — to be published with a chosen license
- Features not visible in the repository: none

## Unknown

Gaps recorded as open. Never invent an answer here.

- Active users or usage data (no analytics or telemetry in the repo)
- Quantitative performance benchmarks on specific hardware (the README only gives a qualitative range)
- Which specific open-source license will be applied
- Automated test suite: none present in the repository
- Target audience validation beyond the repo's own framing (3D-printing hobbyists/makers)

## Forbidden assumptions

Never claim the following without explicit evidence. Un-evidenced occurrences are parked here, not in
Verified facts.

- fastest
- most secure
- better than competitors
- privacy-preserving
