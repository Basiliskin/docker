# AGENTS.md

## Overview

This repo is **not** one project — it is four independent Docker images: three CLI
tools that form a 3D-printing pipeline, plus a self-hosted HTTP API. The three pipeline
subdirectories `*-docker/` are each their own Docker build context containing exactly
one Python script, one Dockerfile, and a README; `stl-repair/` is a FastAPI service
with a Dockerfile and a pinned `requirements.txt`. There is no shared code between
projects, no test suite, no CI, and no Makefile. There is no Python environment on the
host; everything runs inside Docker.

Pipeline (each stage is optional, outputs feed the next):

```
flat photo/illustration
  → [image-to-depth-docker]  (Depth Anything V2, CPU)   → grayscale depth-map PNG
  → [depth-to-stl-docker]    (trimesh + OpenCV)          → watertight relief STL
  → [stl-hollow-docker]      (trimesh + manifold3d)      → hollowed shell STL
```

Depth-map convention across the first two tools: **brighter = nearer/higher**
(`-i/--invert` flips it, meaning "dark = near/high").

`stl-repair` sits **alongside** the pipeline (not in the chain): a stateless HTTP API
that repairs, simplifies, and wall-thickens any STL — including the pipeline's output.

## Images and commands

Build in each directory (image tag = dir name minus `-docker`; stl-repair's tag is
`stl-repair-api`):

```bash
cd image-to-depth-docker && docker build -t image-to-depth .
cd depth-to-stl-docker   && docker build -t depth-to-stl .
cd stl-hollow-docker     && docker build -t stl-hollow .
cd stl-repair            && docker build -t stl-repair-api .
```

Run convention: bind-mount a local `data/` dir to `/data` (the Dockerfile `WORKDIR`),
pass input/output paths **inside** the container:

```bash
docker run --rm -v "$(pwd)/data:/data" image-to-depth /data/in.jpg /data/out_depth.png
docker run --rm -v "$(pwd)/data:/data" depth-to-stl /data/in_depth.png /data/out.stl -H 10 -b 3 -w 800 -s 1.5
docker run --rm -v "$(pwd)/data:/data" stl-hollow /data/in.stl /data/out.stl -t 0.2 -r
```

`stl-repair` is an HTTP service, not a CLI: start it detached and hit port `8011`
(interactive docs at `/docs`):

```bash
docker run -d -p 8011:8011 stl-repair-api
curl -X POST -F "file=@./in.stl" "http://localhost:8011/repair?quality=true" -o repaired.stl
```

Verify an install without baking data (overrides ENTRYPOINT):

```bash
docker run --rm --entrypoint python depth-to-stl -c "import cv2, trimesh, numpy; print('OK')"
docker run --rm --entrypoint python image-to-depth -c "import torch, transformers; print('OK')"
docker run --rm --entrypoint python stl-hollow -c "import trimesh, manifold3d; print('OK')"
docker run --rm --entrypoint python3 stl-repair-api -c "import fastapi, uvicorn, numpy; print('OK')"
```

## Tool-specific gotchas

### image-to-depth-docker (`image_to_depth.py`)

- **Only the `small` model is baked into the image at build time** (a `RUN python -c`
  step downloads it into the layer). `base`/`large` download on first use at runtime and
  need network; they re-download on every `--rm` run unless you persist weights with a
  cache volume: `-v hf-cache:/root/.cache/huggingface`.
- CPU-only torch is installed from the pytorch CPU index **before** transformers so a GPU
  build isn't pulled in transitively. Keep that ordering if you touch the Dockerfile.
- **OOM auto-fallback**: each inference attempt runs in a forked child process
  (`mp.get_context("fork")`). A `MemoryError` is caught and exits with code `OOM_EXIT = 42`;
  a SIGKILL appears as a negative exit code. Either way the parent retries at successively
  lower resolutions (`size_ladder`: start → ×0.7 steps down to `--min-size` → model
  default) until one fits. Torch is only imported inside the worker; the pipeline import
  in `estimate_depth` is deferred deliberately to keep `--help` fast.
- Inference `-r/--size` is rounded down to a **multiple of 14** (Depth Anything
  requirement) via `pipe.image_processor.size` — deliberately not an `AutoImageProcessor`,
  which would pull in torchvision.
- `-d/--detail` re-injects source high-pass luminance (luma minus Gaussian blur) onto the
  depth map, renormalized to 0-255. Works well at 0.4–0.8 with small `--detail-sigma`
  (default 2.0) for engraving/fur/foliage.
- CPU inference is slow (tens of seconds to minutes); `small` is the default for a reason.
- The depth output is always a PIL `"L"` uint8 PNG; a flat map (range < 1) raises an error.

### depth-to-stl-docker (`depth_to_stl.py`)

- Downscaling uses `cv2.INTER_AREA` — never switch to cubic for downscales: cubic
  overshoot/ringing turns high-contrast art into a field of spikes. Cubic is only used
  when upscaling.
- `-s/--smooth` Gaussian blur is **on by default (1.0)** as a low-pass. Turn it off
  (`-s 0`) when the input is already a real depth map (e.g. piped from image-to-depth) or
  you erase the detail you just generated. Raise to 2–3 for busy artwork.
- `-w/--width` is the poly-count knob: `-w 1600` ≈ 10M faces / few-hundred-MB STL. Drop
  to ~1000 or 800 if a slicer chokes. Keep it near the depth map's width for detail.
- Mesh construction: top relief grid + flat z=0 bottom + 4 side walls (perimeter stitch),
  bottom winding reversed. Y is flipped so the model matches image orientation. Z is lifted
  by `--base` so even black pixels have a solid floor. `-p/--pixel-size` is mm-per-pixel
  for the XY footprint. A non-watertight result only warns (slicers may auto-repair).
- Height in mm is `-H`; base in mm is `-b` — don't confuse with image-to-depth's `-d/-r`.

### stl-hollow-docker (`stl_hollow.py`)

- `-t/--thickness` must be **less than half the model's bbox diagonal**; it is validated
  and raises a clear error with the exact limit for the input model.
- Hollowing = manifold boolean difference (`engine="manifold"`): outer mesh minus an
  inner copy scaled down about `center_mass`. Input must be watertight or the boolean can
  fail/leak (warns, doesn't abort).
- `-r/--repair` runs before hollowing: `merge_vertices`, drops degenerate faces,
  `fix_normals`.
- Multi-part STLs load as a `Scene` and are concatenated with
  `trimesh.util.concatenate(loaded.dump())` before processing.
- Prints a final warning to add 2–4mm drainage/vent holes in the slicer before printing —
  don't remove it; it is the intended UX.

### stl-repair (`main.py`)

- **FastAPI HTTP API, not a CLI.** Single `main.py` (~3000 lines): four POST endpoints
  (`/repair`, `/repair-enhanced`, `/thicken-walls`, `/simplify`) plus `GET /` landing.
  Blender 3.6 (headless) is the mesh engine: each request generates a Blender Python
  script and runs `blender --background --python <script>` via `subprocess.run`.
- Layout differs from the pipeline dirs: `stl-repair/` (no `-docker` suffix), with its
  own pinned `requirements.txt` (fastapi, uvicorn, python-multipart, numpy) and a
  Dockerfile on `ubuntu:20.04` + Blender 3.6 with `--platform=linux/amd64` — on Apple
  Silicon it runs under emulation. No `ENTRYPOINT`; `CMD` is uvicorn `main:app` on
  port `8011`. Image tag is `stl-repair-api`.
- **Stateless and fail-safe.** Each request writes to a unique `temp_<uuid>` dir,
  cleaned up by a `BackgroundTasks` `shutil.rmtree`. No DB, no accounts. If Blender
  fails or the output is empty/missing, the **original file is returned** as a download
  (FileResponse named `original_*`). Don't change this behavior.
- Per-request Blender timeouts: 300 s for `/repair`, `/repair-enhanced`,
  `/thicken-walls`; 180 s for `/simplify`. `BLENDER_PATH` env var overrides the
  default `/usr/local/blender`.
- Blender scripts are f-strings with `{{ }}`-escaped braces — when editing them keep
  the escaping correct or the generated script breaks.
- `/repair` takes exactly one of 8 boolean modes (aggressive, remesh, comprehensive,
  targeted, nuclear, ultra, quality, detail). `/repair-enhanced` iterates non-manifold
  fixing up to 10 passes and keeps the largest shell. `/thicken-walls` adds material
  **inward** (outer dimensions stay intact), thickness 0.1–10 mm, 5 methods.
  `/simplify` reduces to `target_faces` (1000–10M) in `fast` or `quality` mode.
- README declares the project open source, but **no LICENSE file exists yet**.
- `docs/readme.md` is scratch/dev notes (docker + curl snippets), not documentation —
  the real reference is `README.md`.

## Code conventions (shared across the three CLI scripts)

- Module-level one-line helpers: `print_info` → stdout `[INFO]`, `print_warn` →
  stderr `[WARN]`, `print_err` → stderr `[ERROR]`. Success messages use a `✅` emoji.
  Keep this logging style consistent.
- Validation lives in `main()` after `parse_args`: `os.path.exists` on input, then range
  checks, each followed by `print_err(...); sys.exit(1)`.
- CLI style: positional `input output` first, then short flags (`-H`, `-b`, `-w`, `-p`,
  `-s`, `-m`, `-r`, `-d`, `-t`, `-i`) plus long forms; defaults documented in help text.
  Scripts are executable (`#!/usr/bin/env python3`) and installed to `/usr/local/bin/`.
- Style: 4-space indent, single blank line between top-level defs, no type-checker
  config, no formatting config. The scripts are lint-free as-is.
- **`stl-repair` deliberately does not follow these conventions**: it logs with plain
  `print()` (no `print_info`/`print_warn`/`print_err`), takes options via FastAPI
  query params (no argparse), and uses no `✅` emoji.
- Ignore spurious "Pyright" / undefined-variable diagnostics that an LSP may report on
  the `*.md`/`*.gitignore`/`Dockerfile` files at repo root — they are parser noise, not
  real project errors; the Python sources themselves are clean.

## Adding a new tool

Follow the established pattern: new `<name>-docker/` dir with `Dockerfile`
(`python:3.11-slim-bookworm` base, `pip install --no-cache-dir ...`, script copied to
`/usr/local/bin/<name>`, `chmod +x`, `WORKDIR /data`, `ENTRYPOINT ["<name>"]`), a
single self-contained Python script, and a README documenting rebuild/run/options/
verify commands in the same style as the existing ones. There is no test harness or CI
to hook into.