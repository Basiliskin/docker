# Docker 3D-printing pipeline

Three independent Docker images that turn a flat photo or illustration into a
hollowed, print-ready STL. Each stage is optional — run just the piece you need.

```
flat photo/illustration
  → [image-to-depth]  (Depth Anything V2, CPU) → grayscale depth-map PNG
  → [depth-to-stl]    (trimesh + OpenCV)       → watertight relief STL
  → [stl-hollow]      (trimesh + manifold3d)   → hollowed shell STL
```

## Layout

| Directory | Image | What it does |
|---|---|---|
| `image-to-depth-docker/` | `image-to-depth` | Depth map from a flat image (brighter = nearer) |
| `depth-to-stl-docker/` | `depth-to-stl` | Watertight relief STL from a depth map |
| `stl-hollow-docker/` | `stl-hollow` | Hollowed shell STL to save material |

Each directory is its own build context: one Python script, one Dockerfile, and
a README with the full option reference.

## Build

```bash
cd image-to-depth-docker && docker build -t image-to-depth .
cd depth-to-stl-docker   && docker build -t depth-to-stl .
cd stl-hollow-docker     && docker build -t stl-hollow .
```

## Quick start (full pipeline)

Bind-mount a local `data/` dir to `/data` and use paths **inside** the container:

```bash
# 1. photo/illustration → depth map
docker run --rm -v "$(pwd)/data:/data" image-to-depth \
  /data/cover.png /data/cover_depth.png

# 2. depth map → watertight relief STL
docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
  /data/cover_depth.png /data/cover.stl -H 10 -b 3 -w 800 -s 0

# 3. relief STL → hollowed shell STL
docker run --rm -v "$(pwd)/data:/data" stl-hollow \
  /data/cover.stl /data/cover_hollow.stl -t 0.2 -r
```

## Options at a glance

- **image-to-depth**: `-m/--model` (small|base|large), `-i/--invert`,
  `-r/--size` (inference px), `-d/--detail` (re-inject fine detail),
  `--detail-sigma`, `--min-size`, `--no-fallback`
- **depth-to-stl**: `-H/--max-height` (mm), `-b/--base` (mm), `-w/--width`
  (poly-count knob), `-p/--pixel-size` (mm/px), `-s/--smooth`, `-i/--invert`
- **stl-hollow**: `-t/--thickness` (must be < half the model bbox diagonal),
  `-r/--repair`

See the README inside each directory for details and tuning tips.

## Depth-map convention

Across the first two stages, **brighter = nearer/higher**. `-i/--invert` flips it
(dark = near/high). When piping a depth map from `image-to-depth` into
`depth-to-stl`, pass `-s 0` to keep the detail you just generated.

## Verify an install

```bash
docker run --rm --entrypoint python image-to-depth -c "import torch, transformers; print('OK')"
docker run --rm --entrypoint python depth-to-stl -c "import cv2, trimesh, numpy; print('OK')"
docker run --rm --entrypoint python stl-hollow -c "import trimesh, manifold3d; print('OK')"
```

## Notes

- CPU-only inference in `image-to-depth` takes tens of seconds to minutes per
  image; the default `small` model is baked in so it works offline. `base`/`large`
  download on first use — persist with `-v hf-cache:/root/.cache/huggingface`.
- Hollowed models need 2-4 mm drainage/vent holes added in the slicer before
  printing.
