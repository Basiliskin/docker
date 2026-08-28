# Product Facts

> Single source of truth for all downstream marketing skills. No promotional material may claim more
> than this document supports.

## Verified facts

Every fact traced to a repository file, the README, or the user. The `source:` field is restricted to
`<repo-relative path>` | `README` | `user`.

### The repository

- Four independent Docker products: three command-line tools forming a relief-printing pipeline (flat image → depth map → relief STL → hollowed STL) plus one self-hosted HTTP API — source: README.md, AGENTS.md
- Each pipeline tool is a single Python script packaged as a Docker image on `python:3.11-slim-bookworm` and invoked from the command line inside a container with a bind-mounted data directory — source: image-to-depth-docker/Dockerfile:1,15, depth-to-stl-docker/Dockerfile:1,9, stl-hollow-docker/Dockerfile:1,9
- Three of the four tools are command-line utilities with no web UI; the repository's HTTP service is the stl-repair API — source: image-to-depth-docker/Dockerfile:15, depth-to-stl-docker/Dockerfile:9, stl-hollow-docker/Dockerfile:9, stl-repair/main.py
- Depth-map convention across the first two pipeline stages: brighter = nearer/higher; `-i/--invert` flips it — source: image-to-depth-docker/image_to_depth.py:50, depth-to-stl-docker/depth_to_stl.py:4-5

### image-to-depth

- Generates a grayscale depth map from a flat photo or illustration using Depth Anything V2 (monocular depth estimation) — source: image-to-depth-docker/image_to_depth.py:3,43
- Runs on CPU — source: image-to-depth-docker/image_to_depth.py:43 (device="cpu"), image-to-depth-docker/Dockerfile:5 (CPU-only torch index)
- Offers three model sizes (small/base/large); the default `small` is baked into the image at build time so default runs work offline, while base/large download on first use and need network — source: image-to-depth-docker/image_to_depth.py:120, image-to-depth-docker/Dockerfile:12
- Output convention: brighter = nearer; the invert flag flips to dark = nearer — source: image-to-depth-docker/image_to_depth.py:50,97-98
- Survives out-of-memory by running each inference attempt in a forked child process and auto-retrying at successively lower resolutions — source: image-to-depth-docker/image_to_depth.py:145-173
- Can re-inject the source's fine detail (high-pass luminance) back onto the smooth depth map for crisp lines like engraving, fur, or foliage — source: image-to-depth-docker/image_to_depth.py:56-71
- Writes a grayscale PNG depth map — source: image-to-depth-docker/image_to_depth.py:102
- CPU inference takes tens of seconds to a few minutes per image depending on model size (README's qualitative estimate) — source: image-to-depth-docker/README.md

### depth-to-stl

- Converts a grayscale depth map into a solid STL relief with a flat base, built as a top relief grid plus flat z=0 bottom and four side walls — source: depth-to-stl-docker/depth_to_stl.py:49-95
- Physical dimensions are in millimetres: peak height, base thickness, and mm-per-pixel footprint — source: depth-to-stl-docker/depth_to_stl.py:49-51,109-110
- Downscales with INTER_AREA interpolation (avoids ringing spikes) and only uses cubic when upscaling — source: depth-to-stl-docker/depth_to_stl.py:31-35
- Gaussian low-pass smoothing is on by default (sigma 1.0) and can be disabled or raised — source: depth-to-stl-docker/depth_to_stl.py:22,40-41,115-116
- Flips the Y axis so the printed model matches the image orientation — source: depth-to-stl-docker/depth_to_stl.py:56
- Reports watertightness and warns, without aborting, if the output mesh is not watertight — source: depth-to-stl-docker/depth_to_stl.py:97-98
- Mesh density scales with `-w/--width`: `-w 1600` is reported as roughly 10M faces / a few-hundred-MB STL (README's estimate) — source: depth-to-stl-docker/README.md

### stl-hollow

- Hollows a watertight STL via manifold boolean difference: outer mesh minus a copy scaled down about its center of mass — source: stl-hollow-docker/stl_hollow.py:26-41
- Validates wall thickness against half the model's bounding-box diagonal and raises a clear error with the exact limit — source: stl-hollow-docker/stl_hollow.py:27-31
- Optional repair step before hollowing: merges vertices, drops degenerate faces, fixes normals — source: stl-hollow-docker/stl_hollow.py:20-24
- Handles multi-part STLs by concatenating scene components — source: stl-hollow-docker/stl_hollow.py:70
- Reports the percentage of material removed when both input and output are watertight — source: stl-hollow-docker/stl_hollow.py:80-96
- Advises adding 2-4 mm drainage/vent holes in the slicer before printing — source: stl-hollow-docker/stl_hollow.py:106

### stl-repair (HTTP API)

- Self-hosted HTTP API that repairs, simplifies, and wall-thickens STL files, using Blender (headless) as the mesh engine — source: stl-repair/README.md, stl-repair/main.py:2740-2744
- Four processing endpoints — `POST /repair`, `POST /repair-enhanced`, `POST /thicken-walls`, `POST /simplify` — plus a `GET /` landing route — source: stl-repair/main.py:2699,2767,2808,2904,2961
- `/repair` offers eight modes: aggressive, remesh, comprehensive, targeted, nuclear, ultra, quality, detail — source: stl-repair/main.py:2812-2819
- `/repair-enhanced` runs iterative non-manifold fixing with up to 10 passes and separates loose parts, keeping the largest shell — source: stl-repair/main.py:1455,1472-1475
- `/thicken-walls` adds material inward so outer dimensions stay intact; thickness 0.1-10.0 mm, five methods (fast, manual, improved_manual, high_quality, ultra_high_quality) — source: stl-repair/main.py:2703-2704,2722-2731
- `/simplify` reduces a mesh to a target triangle count (1000-10,000,000) in `fast` or `quality` mode — source: stl-repair/main.py:2908-2909
- If processing fails, the original file is returned as a download instead — source: stl-repair/main.py:2749,2761,2765,2802,2806,2883,2897,2902,2945,2955,2959
- Stateless: each request runs in a unique temp directory removed by a background task; no database and no user accounts — source: stl-repair/main.py:2710-2712
- Runs in Docker on port 8011 with interactive API docs at `/docs` — source: stl-repair/Dockerfile:72, stl-repair/main.py:9
- Tech stack: FastAPI + Uvicorn + NumPy, Blender 3.6 headless, Ubuntu 20.04 base image — source: stl-repair/requirements.txt, stl-repair/Dockerfile:1,56-59

## Repository evidence

Concrete file paths in this repository that back the Verified facts.

- `README.md`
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
- `stl-repair/main.py`
- `stl-repair/Dockerfile`
- `stl-repair/requirements.txt`
- `stl-repair/README.md`

## User-provided facts

Only the four non-derivable categories: production URL, primary goal, open-source status, features
not visible in the repository.

- Production URL: none — all four tools are self-hosted/local (source: user)
- Primary goal: portfolio / engineering visibility (source: user)
- Open-source status: public, to be published with a chosen license; `stl-repair/README.md` declares open source with a license file still to be added — source: user, stl-repair/README.md
- Features not visible in the repository: none (source: user)

## Unknown

Gaps recorded as open. Never invent an answer here.

- Active users or usage data (no analytics or telemetry in the repo)
- Quantitative performance benchmarks on specific hardware (the READMEs give only qualitative ranges)
- Which specific open-source license will be applied (no LICENSE file present)
- Automated test suite: none present in the repository
- Real-world API latency and throughput for stl-repair (code sets per-request timeouts of 180-300 s, but no measured numbers)
- Browser/OS support for the stl-repair `/docs` interface (FastAPI-generated, not documented)
- Target-audience validation beyond the repo's own framing (3D-printing hobbyists/makers)

## Forbidden assumptions

Never claim the following without explicit evidence. Un-evidenced occurrences are parked here, not in
Verified facts.

- fastest
- most secure
- better than competitors
- privacy-preserving
- Parked: `image-to-depth-docker/README.md` describes the `small` model as "the fastest" — a scoped intra-product claim (small vs base/large models) with no benchmark numbers; not emitted as a Verified fact — source: image-to-depth-docker/README.md
