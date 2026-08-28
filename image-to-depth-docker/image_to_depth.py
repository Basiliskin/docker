#!/usr/bin/env python3
"""
Image → Depth Map generator (monocular depth estimation).
Runs Depth Anything V2 on a flat photo/illustration and writes a grayscale PNG depth
map where brighter = nearer. The output is ready to feed straight into depth-to-stl.

Each inference attempt runs in a forked child process so that an out-of-memory kill
(SIGKILL, uncatchable in-process) at a high --size is survived by the parent, which
automatically retries at a lower resolution.
"""
import argparse
import sys
import os
import multiprocessing as mp

import numpy as np
from PIL import Image, ImageFilter

def print_info(msg): print(f"[INFO] {msg}")
def print_warn(msg): print(f"[WARN] {msg}", file=sys.stderr)
def print_err(msg): print(f"[ERROR] {msg}", file=sys.stderr)

# Only "small" is baked into the image at build time; "base"/"large" download on first
# use and therefore need network access.
MODELS = {
    "small": "depth-anything/Depth-Anything-V2-Small-hf",
    "base": "depth-anything/Depth-Anything-V2-Base-hf",
    "large": "depth-anything/Depth-Anything-V2-Large-hf",
}

# Exit code the child uses to signal a catchable MemoryError (distinct from a SIGKILL,
# which shows up as a negative exit code in the parent).
OOM_EXIT = 42

def estimate_depth(image_path: str, model_id: str, size: int = 0) -> np.ndarray:
    """Return a uint8 grayscale depth map (brighter = nearer), matching input size.

    size>0 overrides the model's internal inference resolution (rounded to a multiple
    of 14, which Depth Anything requires) — larger = more detail, slower.
    """
    from transformers import pipeline  # deferred: keeps --help fast

    pipe = pipeline("depth-estimation", model=model_id, device="cpu")
    if size > 0:
        # Override the (already-built, torchvision-free) processor's target size rather
        # than constructing an AutoImageProcessor, which is gated behind torchvision.
        s = max(14, (size // 14) * 14)
        pipe.image_processor.size = {"height": s, "width": s}
    image = Image.open(image_path).convert("RGB")
    depth = pipe(image)["depth"].convert("L")  # PIL "L", normalized 0-255, near=bright
    arr = np.array(depth)
    if int(arr.max()) - int(arr.min()) < 1:
        raise RuntimeError("Model produced a flat depth map (no usable variation)")
    return arr

def add_detail(depth: np.ndarray, image_path: str, weight: float, sigma: float) -> np.ndarray:
    """Re-inject the source's fine detail (high-pass luminance) onto the smooth depth.

    The model gives overall form; this adds the crisp lines/texture (engraving, fur,
    foliage) that monocular depth washes out. Result is renormalized to 0-255.
    """
    h, w = depth.shape
    src = Image.open(image_path).convert("L").resize((w, h))
    gray = np.asarray(src, dtype=np.float64)
    blur = np.asarray(src.filter(ImageFilter.GaussianBlur(sigma)), dtype=np.float64)
    high_pass = gray - blur  # zero-mean fine detail
    out = depth.astype(np.float64) + weight * high_pass
    lo, hi = float(out.min()), float(out.max())
    if hi - lo < 1e-9:
        return depth
    return ((out - lo) / (hi - lo) * 255.0).astype(np.uint8)

def size_ladder(start: int, floor: int) -> list:
    """Descending list of inference sizes to try, ending with 0 (model default ~518)."""
    if start <= 0:
        return [0]
    ladder, s = [], start
    while s >= floor:
        ladder.append((s // 14) * 14)
        s = int(s * 0.7)
    ladder.append(0)  # model default as the final, lightest fallback
    seen, out = set(), []
    for x in ladder:
        if x not in seen:
            seen.add(x)
            out.append(x)
    return out

def render_worker(image_path, output_path, model_id, size, detail, sigma, invert):
    """Full compute + save for one resolution. Runs in a forked child; communicates
    outcome purely via exit code (0 ok, OOM_EXIT catchable-OOM, 1 other error)."""
    try:
        depth = estimate_depth(image_path, model_id, size)
        if detail > 0:
            print_info(f"Re-injecting source detail: weight={detail} sigma={sigma}")
            depth = add_detail(depth, image_path, detail, sigma)
        if invert:
            depth = 255 - depth
        h, w = depth.shape
        print_info(f"Depth map: {w}x{h} px, range {int(depth.min())}-{int(depth.max())}")
        print_info(f"Saving: {output_path}")
        Image.fromarray(depth, mode="L").save(output_path)
        print_info("✅ Done! Depth map saved — feed it into depth-to-stl.")
        sys.exit(0)
    except MemoryError:
        sys.exit(OOM_EXIT)
    except Exception as e:
        print_err(f"Depth estimation failed: {e}")
        print_err("Tips:")
        print_err("  • Input must be a readable image (PNG/JPG/etc.)")
        print_err("  • base/large models need network on first run to download weights")
        sys.exit(1)

def main():
    parser = argparse.ArgumentParser(
        description="Generate a grayscale depth map from an image via Depth Anything V2"
    )
    parser.add_argument("input", help="Input image path (photo/illustration)")
    parser.add_argument("output", help="Output depth-map PNG path")
    parser.add_argument("-m", "--model", choices=list(MODELS), default="small",
                        help="Model size — bigger = better + slower (default: small; "
                             "base/large download on first use, need network)")
    parser.add_argument("-i", "--invert", action="store_true",
                        help="Invert so far = bright (default: near = bright)")
    parser.add_argument("-r", "--size", type=int, default=0,
                        help="Inference resolution in px (0 = model default ~518; "
                             "raise e.g. 1036 for more detail, slower)")
    parser.add_argument("-d", "--detail", type=float, default=0.0,
                        help="Re-inject source fine detail (0 = off; try 0.4-0.8 for "
                             "engraving/fur/foliage crispness)")
    parser.add_argument("--detail-sigma", type=float, default=2.0,
                        help="Blur radius for detail high-pass in px (default: 2.0)")
    parser.add_argument("--min-size", type=int, default=518,
                        help="Lowest resolution the auto-fallback will drop to before "
                             "using the model default (default: 518)")
    parser.add_argument("--no-fallback", action="store_true",
                        help="Disable auto-retry at lower resolution on out-of-memory")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print_err(f"Input not found: {args.input}"); sys.exit(1)
    if args.detail < 0:
        print_err("Detail weight must be >= 0"); sys.exit(1)

    ladder = [args.size] if args.no_fallback else size_ladder(args.size, args.min_size)
    ctx = mp.get_context("fork")  # fork isolates memory; torch is only imported in child

    for i, s in enumerate(ladder):
        label = f"{(s // 14) * 14}px" if s > 0 else "model default (~518px)"
        print_info(f"Loading model: {MODELS[args.model]} (CPU), inference size {label}")
        print_info(f"Estimating depth for: {args.input}")

        p = ctx.Process(target=render_worker, args=(
            args.input, args.output, MODELS[args.model], s,
            args.detail, args.detail_sigma, args.invert))
        p.start()
        p.join()
        rc = p.exitcode

        if rc == 0:
            return
        is_oom = rc == OOM_EXIT or (rc is not None and rc < 0)
        if is_oom:
            reason = "MemoryError" if rc == OOM_EXIT else f"killed by signal {-rc}"
            if i + 1 < len(ladder):
                print_warn(f"Out of memory at {label} ({reason}); "
                           f"retrying at a lower resolution…")
                continue
            print_err(f"Out of memory even at the smallest resolution ({reason}).")
            print_err("Tips:")
            print_err("  • Use a smaller model: -m base or -m small")
            print_err("  • Give Docker more RAM (Docker Desktop → Settings → Resources)")
            sys.exit(1)
        # Non-memory failure — the child already printed the reason and tips.
        sys.exit(1)

if __name__ == "__main__":
    main()
