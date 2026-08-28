# image-to-depth

Generates a grayscale **depth map** from a flat photo or illustration using
Depth Anything V2 (monocular depth estimation, CPU). Output is a PNG where
brighter = nearer — ready to feed into `depth-to-stl`.

The default `small` model is baked into the image, so runs work offline.

# Build
docker build -t image-to-depth .

# Run
docker run --rm -v "$(pwd)/data:/data" image-to-depth \
  /data/photo.jpg /data/depth.png

# Options
#   -m / --model     small | base | large   (default: small; base/large download on first use)
#   -i / --invert    invert so far = bright  (default: near = bright)
#   -r / --size      inference resolution px (0 = model default ~518; raise e.g. 1036 for more detail)
#   -d / --detail    re-inject source fine detail (0 = off; try 0.4-0.8 for engraving/fur/foliage)
#   --detail-sigma   blur radius for the detail high-pass in px (default: 2.0)
#   --min-size       lowest resolution the auto-fallback drops to before model default (default: 518)
#   --no-fallback    disable auto-retry at lower resolution on out-of-memory

# Auto-fallback: each attempt runs in a child process, so if a high --size is OOM-killed
# (SIGKILL), the parent survives and automatically retries at successively lower
# resolutions (e.g. 2044 -> 1428 -> 994 -> 700 -> model default) until one fits in RAM.
# You'll see a [WARN] "Out of memory ... retrying at a lower resolution" line when it kicks in.

# Want a MORE DETAILED depth map?
# Monocular depth is smooth by design (it infers form, not surface texture). Three levers:
#   1. bigger model:      -m large        (sharper depth, slower, downloads on first use)
#   2. higher resolution: -r 1036         (recovers structure lost at the default ~518px)
#   3. detail re-inject:  -d 0.6          (adds the artwork's crisp lines back on top of the form)
docker run --rm -v "$(pwd)/data:/data" image-to-depth \
  /data/cover.png /data/cover_depth.png -m large -r 1036 -d 0.6

# base/large re-download every --rm run. Persist weights with a cache volume:
docker run --rm -v "$(pwd)/data:/data" -v hf-cache:/root/.cache/huggingface \
  image-to-depth /data/cover.png /data/cover_depth.png -m large -r 2044 -d 0.9 --detail-sigma 1.2

# Verify install
docker run --rm --entrypoint python image-to-depth -c "import torch, transformers; print('OK')"

---

## Full pipeline: flat image → printable STL

`depth-to-stl` needs a real depth map, not a raw illustration. Chain the two tools:

```bash
# 1. photo/illustration -> depth map
docker run --rm -v "$(pwd)/data:/data" image-to-depth \
  /data/cover.png /data/cover_depth.png

# 2. depth map -> watertight solid STL
docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
  /data/cover_depth.png /data/cover.stl -H 10 -b 3 -w 800 -s 1.5
```

Note: CPU inference is slow (tens of seconds to a few minutes per image depending on
model size); `small` is the fastest and usually plenty for relief work.
