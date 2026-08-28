# depth-to-stl

Converts a grayscale depth map into a **watertight solid** STL relief (flat base),
ready for a 3D-printing slicer. Brightest pixels = highest peaks; darkest = base level.

# Rebuild
docker build -t depth-to-stl .

# Run (heights in mm; produces a watertight solid for 3D printing)
docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
  /data/your_depth_map.png /data/relief.stl -H 15 -b 2 -w 1000

# Options
#   -H / --max-height   peak relief height in mm        (default 15.0)
#   -b / --base         flat base thickness in mm       (default 2.0)
#   -w / --width        resize width in px (poly count)  (default 1000; lower to ~800 if a slicer chokes)
#   -p / --pixel-size   mm per pixel (XY footprint)      (default 0.1)
#   -s / --smooth       Gaussian blur sigma in px        (default 1.0; 0 = off for true depth maps,
#                                                         raise to 2-3 for busy artwork to avoid spiky noise)
#   -i / --invert       invert heights (dark = near/high)

# Feeding a detailed illustration (not a real depth map)?
# Downscaling uses INTER_AREA (no ringing spikes) and --smooth low-passes the heightmap,
# so busy art becomes smooth relief instead of a field of needles. Bump -s to 2-3 if still noisy.
docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
  /data/artwork.png /data/relief.stl -H 8 -b 3 -w 800 -s 2.5

# Verify install
docker run --rm --entrypoint python depth-to-stl -c "import cv2, trimesh, numpy; print('OK')"


Usage:
  cd docker/depth-to-stl-docker && docker build -t depth-to-stl .
  docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
    /data/test.png /data/test.stl -H 8 -b 3 -w 800 -s 2.5


  cd docker/depth-to-stl-docker && docker build -t depth-to-stl .
  docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
    /data/cover.png /data/cover.stl -H 8 -b 3 -w 800 -s 2.5



  # 1. photo/illustration -> real depth map
  docker run --rm -v "$(pwd)/data:/data" image-to-depth \
    /data/test.png /data/test_depth.png


Step 1 — push every lever on image-to-depth

  docker run --rm -v "$(pwd)/data:/data" image-to-depth \
    /data/test.png /data/test_depth.png \
    -m large -r 2044 -d 0.9 --detail-sigma 1.2

  - -m large — already the best model; keep it.
  - -r 2044 — highest useful inference resolution (multiple of 14). This is the biggest quality jump but also the heaviest on CPU/RAM. If it OOMs or takes too long, 
  step down: 1540 → 1036.
  - -d 0.9 — strong detail re-injection (engraving/fur lines). Go up to 1.0 for maximum bite; back off if it starts looking noisy.
  - --detail-sigma 1.2 — smaller sigma = finer, sharper detail (hatching). Raise it (2–3) only if you want broader, softer relief instead of fine lines.

  Step 2 — don't throw the detail away in depth-to-stl

  docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
    /data/test_depth.png /data/test.stl \
    -w 1600 -s 0 -H 6 -b 3

  - -w 1600 — mesh resolution. Match it near the depth map's width so fine detail becomes actual triangles. This is the file-size/detail tradeoff: -w 1600 ≈ ~10M faces
  / a few-hundred-MB STL. If your slicer chokes, drop to -w 1000.
  - -s 0 — turn smoothing off. The detail now lives in the depth map; depth-to-stl's blur would erase exactly what you just added.
  - -H 6 — keep relief height modest. Fine detail on a tall relief becomes exaggerated spikes; a shallow relief reads crisper.

  docker run --rm -v "$(pwd)/data:/data" image-to-depth \
    /data/test.png /data/test_depth.png -m large -r 1036 -d 0.6


 docker run --rm -v "$(pwd)/data:/data" -v hf-cache:/root/.cache/huggingface \
    image-to-depth /data/tablichka-v2.jpeg /data/tablichka-v2_depth.png \
    -m large -r 2044 -d 0.9 --detail-sigma 1.2

  # 2. depth map -> watertight solid STL
  docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
    /data/tablichka-v2_depth.png /data/tablichka-v2_depth_depth.stl -H 10 -b 3 -w 800 -s 1.5