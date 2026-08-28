# STL Repair API

A self-hosted HTTP API that **repairs, simplifies, and wall-thickens STL 3D-print files**. It uses Blender (headless) as the mesh engine, so meshes are fixed with real mesh-editing operations — non-manifold edge removal, normal recomputation, degenerate-geometry cleanup, decimation, and inward shell thickening. No accounts, no database: upload a file, get a repaired one back.

- FastAPI + Python service, Blender-powered mesh processing
- Runs in Docker on port `8011`
- Interactive API docs at `http://localhost:8011/docs`

## Features

| Capability | Endpoint | Highlights |
|---|---|---|
| **Repair** | `POST /repair` | 8 modes: `aggressive`, `remesh`, `comprehensive`, `targeted`, `nuclear`, `ultra`, `quality`, `detail` |
| **Enhanced repair** | `POST /repair-enhanced` | Iterative non-manifold fixing (up to 10 passes), keeps the largest shell |
| **Thicken walls** | `POST /thicken-walls` | Adds material inward so outer dimensions stay intact; 5 methods, thickness in mm |
| **Simplify** | `POST /simplify` | Reduce to a target triangle count; `fast` and `quality` modes |

## Quick start (Docker)

```bash
docker build -t stl-repair-api .
docker run -d -p 8011:8011 stl-repair-api
```

The API is now available at `http://localhost:8011`. Open `http://localhost:8011/docs` for the interactive Swagger UI.

To rebuild and restart after code changes:

```bash
docker ps -q --filter "publish=8011" | xargs -r docker stop && \
docker ps -aq --filter "publish=8011" | xargs -r docker rm && \
docker build -t stl-repair-api . && \
docker run -d --name stl-repair-api-container -p 8011:8011 stl-repair-api
```

## Usage examples

Repair a mesh (quality-preserving mode):

```bash
curl -X POST -F "file=@./wolf.stl" "http://localhost:8011/repair?quality=true" -o repaired_wolf.stl
```

Enhanced iterative repair:

```bash
curl -X POST -F "file=@./fish.stl" "http://localhost:8011/repair-enhanced" -o repaired_fish.stl
```

Thicken thin walls by 2 mm (inward), keeping outer dimensions:

```bash
curl -X POST -F "file=@./fish.stl" \
  "http://localhost:8011/thicken-walls?method=ultra_high_quality&thickness=2.0" \
  -o thickened_fish.stl
```

Simplify a mesh to 300k faces:

```bash
curl -X POST "http://localhost:8011/simplify?target_faces=300000" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@./boy.stl" \
  --output simplified_boy.stl
```

## API reference

All endpoints return the processed STL as a download. If processing fails, the **original** file is returned instead.

### `POST /repair`

Upload an STL; select exactly one repair mode via a boolean query param:

| Param | Default | Effect |
|---|---|---|
| `aggressive` | `false` | More aggressive repair; may remove problematic geometry |
| `remesh` | `false` | Completely rebuilds the mesh (most aggressive, changes topology) |
| `comprehensive` | `false` | Multiple repair strategies in sequence |
| `targeted` | `false` | Targets common STL issues: non-manifold edges, inverted normals, duplicate vertices |
| `nuclear` | `false` | Separates shells and remeshes |
| `ultra` | `false` | Multiple passes with different techniques |
| `quality` | `false` | Quality-preserving repair; maintains detail |
| `detail` | `false` | Detail-preserving repair; keeps fine details |

### `POST /repair-enhanced`

Iterative non-manifold repair with up to 10 passes. Separates loose parts and keeps the largest shell.

### `POST /thicken-walls`

| Param | Default | Notes |
|---|---|---|
| `thickness` | `1.0` | Wall thickness in mm, added inward. Range `0.1`–`10.0` |
| `method` | `ultra_high_quality` | One of `fast`, `manual`, `improved_manual`, `high_quality`, `ultra_high_quality` |

### `POST /simplify`

| Param | Default | Notes |
|---|---|---|
| `target_faces` | `300000` | Target triangle count. Range `1000`–`10000000` |
| `mode` | `fast` | `fast` (single collapse pass) or `quality` (coplanar-dissolve then collapse) |

### `GET /`

Health/landing endpoint — returns a welcome message pointing to `/docs`.

## How it works

1. The uploaded STL is written to a temporary directory.
2. The API generates a Blender Python script for the selected mode (repair / enhance / thicken / simplify).
3. Blender runs headless (`--background`) on that script, importing the mesh and applying the mesh operations.
4. The processed STL is returned as a download; the temp directory is cleaned up afterwards.

Because each request is processed in an isolated temp directory, the service holds **no state** between requests and needs **no database** or user accounts.

## Tech stack

- Python 3 · FastAPI · Uvicorn · NumPy
- Blender 3.6 (headless mesh engine)
- Docker (Ubuntu 20.04 base image)

## Project structure

```
.
├── main.py            # FastAPI app: endpoints + Blender script builders
├── Dockerfile         # Image with Blender 3.6, exposes port 8011
├── requirements.txt   # Pinned Python dependencies
└── docs/marketing/    # Product facts and marketing materials
```

## Local development (without Docker)

Set `BLENDER_PATH` to a Blender 3.6 installation and run Uvicorn directly:

```bash
pip install -r requirements.txt
export BLENDER_PATH=/usr/local/blender   # or wherever Blender 3.6 lives
uvicorn main:app --host 0.0.0.0 --port 8011
```

## License

This project is open source. A license file is not present in the repository yet — one will be added.
