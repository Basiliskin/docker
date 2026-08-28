# Docker 3D-Printing Pipeline

Turn a flat photo or illustration into a hollowed, print-ready STL using
nothing but Docker. Four self-contained images cover the whole journey —
three command-line tools and one self-hosted HTTP API. Each stage is
optional: run just the piece you need.

```
flat photo/illustration
  → [image-to-depth]  (Depth Anything V2, CPU) → grayscale depth-map PNG
  → [depth-to-stl]    (trimesh + OpenCV)       → watertight relief STL
  → [stl-hollow]      (trimesh + manifold3d)   → hollowed shell STL
```

`stl-repair` sits alongside the pipeline: a self-hosted HTTP API that repairs,
simplifies, and wall-thickens any STL — including the pipeline's output.

# Why This Pipeline?

Most AI/3D generators are designed to create **traditional 3D objects**. They are very good at producing models that have volume in all directions, but that is not always what you want for 3D printing.

For applications such as **door signs, wall plaques, logos, ornaments, jewelry, badges, and decorative panels**, you often want a model that is:

- Based on a **flat 2D image**
- Highly detailed on the front surface
- Flat on the back
- Thin rather than fully volumetric
- Hollow when possible to reduce material usage
- Valid and printable by a standard slicer

This project provides a Docker-based pipeline specifically for that use case.

---

## The Problem with Regular 3D Generators

A typical image-to-3D generator tries to reconstruct a complete 3D object from a single image.

For example, given a picture of a wolf, logo, face, or decorative pattern, a 3D generator may create something resembling a **rounded or spherical object**:

```text
                  Regular 3D generator

                       ______
                   .-'      `-.
                 .'            `.
                /                \
               |      MODEL       |
                \                /
                 `.            .'
                   `-.______.-'

              Volume in all directions
```

This can be useful for figurines and objects that need to be viewed from multiple directions.

However, it is not ideal for something such as a **door sign**:

```text
                  Flat 3D-print model

        ┌───────────────────────────┐
        │                           │
        │       YOUR DESIGN         │
        │                           │
        │     raised 3D detail     │
        │                           │
        └───────────────────────────┘
                 ↑
              flat back
```

For a sign or plaque, the important information is primarily on the **front surface**. Creating unnecessary depth behind it increases the amount of material, printing time, and model complexity without adding useful detail.

### `image-to-depth` + `depth-to-stl`

The first two stages solve this problem by treating the image as a **height/depth field** instead of trying to invent a complete 3D object.

```text
2D image
   │
   ▼
image-to-depth
   │
   │ grayscale depth map
   │ brighter = higher
   ▼
depth-to-stl
   │
   ▼
flat relief STL
```

Fine variations in the image become variations in the surface height.

This makes it possible to create a **flat-backed relief model** while preserving much more of the original image's surface detail.

This approach is particularly useful for:

- Door signs
- Wall plaques
- Logos
- Company signs
- Name plates
- Decorative panels
- Badges
- Medallions
- Relief artwork
- Low-profile ornaments
- Lithophane-style or embossed designs

The result is not intended to replace a full 3D object generator. It solves a different problem: **turning a 2D design into a detailed, printable 3D relief**.

---

## Why Hollow the STL?

Most 3D generators produce **solid meshes**.

For many objects, that is unnecessary.

Consider a jewelry pendant or decorative object:

```text
Solid model                    Hollow model

┌───────────────┐              ┌───────────────┐
│███████████████│              │███████████████│
│███████████████│              │██           ██│
│███████████████│              │██    void   ██│
│███████████████│              │██           ██│
│███████████████│              │███████████████│
└───────────────┘              └───────────────┘

Lots of material               Much less material
```

A solid mesh means the printer fills the entire interior according to the slicer's infill settings. For some applications this provides no meaningful benefit.

`stl-hollow` creates a **watertight hollow shell** with a configurable wall thickness.

This can significantly reduce:

- Filament/resin consumption
- Printing cost
- Printing time
- Object weight

This is especially useful for:

- Jewelry
- Pendants
- Decorative objects
- Figurines
- Large ornaments
- Cosplay parts
- Lightweight prototypes

The tool uses a manifold boolean operation to subtract the interior volume while preserving a defined wall thickness.

The resulting model should normally be provided with suitable **drainage/vent holes** when printing hollow objects, especially with resin printers.

---

## Why STL Repair?

Even when an AI-generated STL looks correct in a 3D viewer, it may not actually be suitable for 3D printing.

AI-generated meshes can contain problems such as:

- Non-manifold edges
- Internal geometry
- Intersecting faces
- Holes
- Self-intersections
- Degenerate geometry
- Extremely dense meshes
- Thin or invalid walls
- Multiple disconnected shells

A slicer may then:

- Refuse to import the model
- Produce warnings
- Generate unexpected geometry
- Create missing sections
- Produce incorrect toolpaths
- Fail during slicing

There are free online STL repair services that can often fix these problems. For example, **Formware Online STL Repair** provides an online repair service:

[Formware Online STL Repair](https://www.formware.co/onlinestlrepair?utm_source=chatgpt.com)

However, online repair has practical limitations. Large or popular services can have processing queues, and uploading/downloading models adds another step to an otherwise automated workflow.

### `stl-repair`

This project therefore includes a **self-hosted STL repair API**.

```text
                    STL
                     │
                     ▼
              stl-repair-api
                     │
          ┌──────────┼──────────┐
          ▼          ▼          ▼
        Repair     Simplify   Thicken
          │          │          │
          └──────────┼──────────┘
                     ▼
              printable STL
```

The service runs locally in Docker and provides HTTP endpoints for:

- Repairing broken/non-manifold geometry
- Enhanced iterative repair
- Simplifying overly dense meshes
- Increasing wall thickness
- Preparing generated models for downstream slicing

Because it is **stateless**, there is no database or account system. Upload an STL, process it, and receive the resulting file.

If processing fails, the service can return the original file instead of silently replacing it with a potentially unusable result.

---

## Complete Workflow

The four tools can be combined into a complete image-to-print workflow:

```text
┌──────────────────────────┐
│ Flat photo / illustration│
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│     image-to-depth       │
│                          │
│ Depth Anything V2        │
│ Monocular depth          │
│ estimation               │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│     Grayscale depth map  │
│                          │
│ Dark  = lower            │
│ Bright = higher          │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│      depth-to-stl        │
│                          │
│ Converts height field    │
│ into a flat relief mesh  │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│       Relief STL         │
│                          │
│ Flat back + detailed     │
│ raised front surface     │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│       stl-hollow         │
│                          │
│ Removes unnecessary      │
│ internal material        │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│       Hollow STL         │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│      stl-repair          │
│                          │
│ Optional final repair /  │
│ simplify / wall thicken  │
└────────────┬─────────────┘
             │
             ▼
┌──────────────────────────┐
│       3D Slicer          │
│                          │
│ Cura / PrusaSlicer /     │
│ OrcaSlicer / etc.        │
└────────────┬─────────────┘
             │
             ▼
        🖨️ 3D Print
```

Not every project needs every stage.

For example:

**Flat sign:**

```text
Image → image-to-depth → depth-to-stl → Slicer
```

**Lightweight jewelry:**

```text
Image → image-to-depth → depth-to-stl → stl-hollow → Slicer
```

**AI-generated STL that cannot be sliced:**

```text
3D Generator → stl-repair → Slicer
```

**Complex generated model requiring repair and material reduction:**

```text
3D Generator
     ↓
stl-repair
     ↓
stl-hollow
     ↓
Slicer
```

---

## Design Philosophy

The project intentionally separates the workflow into small, independent Docker images.

Each tool solves **one specific problem**:

| Tool             | Problem it solves                                           |
| ---------------- | ----------------------------------------------------------- |
| `image-to-depth` | Convert a 2D image into useful depth information            |
| `depth-to-stl`   | Convert depth information into a flat, detailed 3D relief   |
| `stl-hollow`     | Remove unnecessary internal material                        |
| `stl-repair`     | Make problematic STL geometry more suitable for 3D printing |

This makes the pipeline easy to automate and integrate into larger systems.

You can use a single stage, combine several stages, or run the complete pipeline depending on the type of model you are creating.

## Highlights

- **`image-to-depth` — preserve 2D image detail as 3D surface detail.** Uses Depth Anything V2 monocular depth estimation on CPU to convert a photograph or illustration into a grayscale height/depth map. This is the first step for creating flat-backed relief models instead of fully volumetric 3D objects. The default `small` model is baked into the image, so it works offline; `base`/`large` download on first use. Each inference runs in a forked child process, and an out-of-memory run automatically retries at successively lower resolutions until one fits.

- **`depth-to-stl` — turn a depth map into a flat, printable relief.** Converts grayscale depth information into a watertight STL with a flat solid base and four side walls. Unlike typical image-to-3D approaches that create a rounded or spherical model, this stage preserves the image as a detailed surface relief while keeping the back flat — making it particularly useful for signs, plaques, logos, badges, and other low-profile prints. Downscaling uses `INTER_AREA` to avoid ringing spikes, and `-w/--width` controls polygon count so you can tune the STL for your slicer.

- **`stl-hollow` — reduce material, weight, and printing cost.** Most 3D generators produce fully solid models, even when the interior provides no useful function. This stage creates a watertight hollow shell with configurable wall thickness using a manifold boolean difference. It is particularly useful for jewelry, pendants, ornaments, figurines, and other objects where a solid interior would mostly be wasted material. The tool also reports how much material was removed. Wall thickness is validated up front against the model's bounding box, so bad inputs fail with a clear message instead of producing a broken mesh.

- **`stl-repair` — turn problematic generated geometry into a slicer-friendly STL.** AI-generated and converted meshes can contain non-manifold edges, holes, intersecting geometry, excessive triangle counts, or other problems that prevent reliable slicing. This self-hosted HTTP API uses FastAPI + Blender headless to repair, simplify, and wall-thicken STL files without relying on an external online service or waiting in an external processing queue. It is stateless and requires no database or accounts; if processing fails, the original file is returned untouched.

## Layout

| Directory                | Image            | What it does                                                                  |
| ------------------------ | ---------------- | ----------------------------------------------------------------------------- |
| `image-to-depth-docker/` | `image-to-depth` | Depth map from a flat image (brighter = nearer)                               |
| `depth-to-stl-docker/`   | `depth-to-stl`   | Watertight relief STL from a depth map                                        |
| `stl-hollow-docker/`     | `stl-hollow`     | Hollowed shell STL to save material                                           |
| `stl-repair/`            | `stl-repair-api` | Self-hosted HTTP API: repair / simplify / thicken STL files (Blender-powered) |

Each directory is its own build context: one Python script, one Dockerfile,
and a README with the full option reference.

## Requirements

Docker with a working `docker build` / `docker run` setup. No Python
environment is needed on the host — everything runs inside containers.

## Build

```bash
cd image-to-depth-docker && docker build -t image-to-depth .
cd depth-to-stl-docker   && docker build -t depth-to-stl .
cd stl-hollow-docker     && docker build -t stl-hollow .
cd stl-repair            && docker build -t stl-repair-api .
```

## Quick start (full pipeline)

Bind-mount a local `data/` dir to `/data` and use paths **inside** the
container:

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

## STL Repair API

A self-hosted, stateless HTTP service (FastAPI + Blender headless) that takes
an uploaded STL and returns a repaired, simplified, or wall-thickened one. No
accounts, no database; if processing fails, the original file is returned.

```bash
docker run -d -p 8011:8011 stl-repair-api
# API:  http://localhost:8011
# Docs: http://localhost:8011/docs  (interactive Swagger UI)
```

| Endpoint                | What it does                                                                                 |
| ----------------------- | -------------------------------------------------------------------------------------------- |
| `POST /repair`          | 8 repair modes: aggressive, remesh, comprehensive, targeted, nuclear, ultra, quality, detail |
| `POST /repair-enhanced` | Iterative non-manifold fixing (up to 10 passes), keeps the largest shell                     |
| `POST /thicken-walls`   | Adds material inward, thickness 0.1–10 mm, 5 methods                                         |
| `POST /simplify`        | Reduces to a target triangle count (1000–10M), fast or quality mode                          |

```bash
curl -X POST -F "file=@./wolf.stl" "http://localhost:8011/repair?quality=true" -o repaired_wolf.stl
```

See `stl-repair/README.md` for the full API reference and rebuild
instructions.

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

Across the first two stages, **brighter = nearer/higher**. `-i/--invert` flips
it (dark = near/high). When piping a depth map from `image-to-depth` into
`depth-to-stl`, pass `-s 0` to keep the detail you just generated.

## Verify an install

```bash
docker run --rm --entrypoint python image-to-depth -c "import torch, transformers; print('OK')"
docker run --rm --entrypoint python depth-to-stl -c "import cv2, trimesh, numpy; print('OK')"
docker run --rm --entrypoint python stl-hollow -c "import trimesh, manifold3d; print('OK')"
docker run --rm --entrypoint python3 stl-repair-api -c "import fastapi, uvicorn, numpy; print('OK')"
```

## Notes

- CPU-only inference in `image-to-depth` takes tens of seconds to minutes per
  image; the default `small` model is baked in so it works offline. `base`/`large`
  download on first use — persist with `-v hf-cache:/root/.cache/huggingface`.
- Hollowed models need 2–4 mm drainage/vent holes added in the slicer before
  printing.
- `stl-repair-api` is built on `ubuntu:20.04` with Blender 3.6 and targets
  `linux/amd64`; on Apple Silicon it runs under Docker's emulation.
