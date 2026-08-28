# Product Facts

> Single source of truth for all downstream marketing skills. No promotional material may claim more
> than this document supports.

## Verified facts

Every fact traced to a repository file, the README, or the user. The `source:` field is restricted to
`<repo-relative path>` | `README` | `user`.

- A self-hosted HTTP API written in Python with the FastAPI web framework — source: `main.py` (imports, `app = FastAPI()`, `requirements.txt`)
- Repairs STL mesh files for 3D printing using Blender headless as the mesh engine, driven through the Blender Python API via `subprocess` — source: `main.py` (Blender script builders, `subprocess.run` calls), `Dockerfile` (Blender 3.6.0 install)
- Accepts uploaded STL files (multipart file upload) — source: `main.py` (`File`, `UploadFile`, `File(...)`)
- `POST /repair` repairs a mesh in one of eight selectable modes: aggressive, remesh, comprehensive, targeted, nuclear, ultra, quality, detail — source: `main.py`
- `POST /repair-enhanced` runs an enhanced repair pipeline with iterative non-manifold fixing over up to 10 passes — source: `main.py`
- `POST /thicken-walls` thickens thin walls inward so outer dimensions are preserved while the model gets stronger for printing; accepts thickness in mm and five methods (fast, manual, improved_manual, high_quality, ultra_high_quality) — source: `main.py`
- `POST /simplify` reduces a mesh to a target triangle count (default 300,000; range 1,000–10,000,000) with fast and quality modes — source: `main.py`
- Repair operations performed on the mesh include removing duplicate vertices, dissolving degenerate geometry, deleting loose geometry, removing non-manifold edges, recomputing consistent normals, separating loose parts, and keeping the largest shell — source: `main.py`
- Simplification uses Blender's DECIMATE modifier in COLLAPSE mode (fast) and a DISSOLVE-then-COLLAPSE sequence (quality) — source: `main.py`
- Wall thickening builds an inner shell by displacing vertices along their normals, with adaptive thickness on sharp geometry in the quality variant — source: `main.py`
- Runs on port 8011 — source: `Dockerfile` (`EXPOSE 8011`, uvicorn `--port 8011`), `readme.md` (curl examples use `localhost:8011`)
- Containerized with Docker on Ubuntu 20.04 with Blender 3.6.0; image named `stl-repair-api` — source: `Dockerfile`
- No authentication on any endpoint — source: `main.py` (no auth middleware or modules present)
- No persistent database; each request is processed in a temp directory that is removed after the response — source: `main.py` (`temp_dir = f"temp_{uuid.uuid4()}"`, `background_tasks.add_task(shutil.rmtree, ...)`)
- On success the processed file is returned as a download; on failure the original uploaded file is returned — source: `main.py`
- Python dependencies are fastapi, uvicorn, python-multipart, and numpy — source: `requirements.txt`
- Sample STL models (boy, fish, sphere, tenis, wolf) and repaired outputs sit in the working tree for exercising the API — source: `readme.md` (curl examples reference these files), `.gitignore` (`*.stl`)
- `readme.md` documents how to build, run, and call the API (Docker commands and curl examples) rather than descriptive prose — source: `README`

## Repository evidence

Concrete file paths in this repository that back the Verified facts.

- `main.py` — the entire application: endpoint handlers, Blender script builders, repair/simplify/thicken logic
- `Dockerfile` — container image, Blender 3.6.0, port 8011, uvicorn command
- `requirements.txt` — pinned Python dependencies
- `readme.md` — operational runbook (Docker + curl), names the four endpoints
- `.gitignore` — ignores `*.stl` and `.DS_Store`

## User-provided facts

Only the four non-derivable categories: production URL, primary goal, open-source status, features
not visible in the repository.

- Production URL: `https://github.com/Basiliskin/stl-repair` — the public home of the project; no evidence of a separately deployed running API instance was provided
- Primary goal: a combination — a real product for users, portfolio/job visibility, and a personal/internal tool
- Open-source status: public with an open-source license (specific license type not stated)
- Features not visible in the repository: none — the repository is the full feature set

## Unknown

Gaps recorded as open. Never invent an answer here.

- Number of active users or usage levels
- Performance benchmarks (processing time, maximum mesh size handled, memory use)
- Whether there is a deployed API instance reachable by the public (only the GitHub repository was given)
- The specific open-source license type
- Automated tests (none present in the repo)
- Supported client types / browsers (no web UI; API is consumed programmatically)

## Forbidden assumptions

Never claim the following without explicit evidence. Un-evidenced occurrences are parked here, not in
Verified facts.

- fastest
- most secure
- better than competitors
- privacy-preserving
