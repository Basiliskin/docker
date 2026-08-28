#!/usr/bin/env python3
"""
Depth-Map → STL Relief Tool for 3D Printing
Converts a grayscale depth map into a watertight solid relief mesh (flat base),
ready for a slicer. Brightest pixels = highest peaks; darkest = base level.
"""
import argparse
import sys
import os

import cv2
import numpy as np
import trimesh

def print_info(msg): print(f"[INFO] {msg}")
def print_warn(msg): print(f"[WARN] {msg}", file=sys.stderr)
def print_err(msg): print(f"[ERROR] {msg}", file=sys.stderr)

def load_depth_map(
    path: str,
    target_width: int,
    smooth_sigma: float = 1.0,
    invert: bool = False,
) -> np.ndarray:
    img = cv2.imread(path, cv2.IMREAD_GRAYSCALE)
    if img is None:
        raise ValueError(f"Could not decode image (unsupported format or corrupt): {path}")
    if target_width < 2:
        raise ValueError("Target width must be >= 2 pixels")

    # INTER_AREA for downscaling avoids the cubic overshoot / ringing that turns a
    # high-contrast illustration into a field of vertical spikes; cubic only upscales.
    aspect_ratio = img.shape[0] / img.shape[1]
    target_height = max(2, int(round(target_width * aspect_ratio)))
    interp = cv2.INTER_AREA if target_width < img.shape[1] else cv2.INTER_CUBIC
    img = cv2.resize(img, (target_width, target_height), interpolation=interp)

    # Low-pass the heightmap so pixel-level detail (fur, hatching, JPEG noise) becomes
    # smooth relief contours instead of needles. 0 disables (use for true depth maps).
    if smooth_sigma > 0:
        img = cv2.GaussianBlur(img, ksize=(0, 0), sigmaX=smooth_sigma)

    if invert:
        img = 255 - img
    return img

def build_relief_solid(
    img: np.ndarray,
    max_height_mm: float,
    base_thickness_mm: float,
    pixel_size_mm: float,
) -> trimesh.Trimesh:
    """Build a closed, watertight solid: top relief grid + flat z=0 bottom + side walls."""
    h, w = img.shape

    # X/Y grid scaled to real millimetres; flip Y so the model matches image orientation.
    x = np.arange(w) * pixel_size_mm
    y = np.arange(h) * pixel_size_mm
    xv, yv = np.meshgrid(x, y)
    yv = np.max(yv) - yv

    # Top Z: lift every point above the base so even black (0) pixels have solid floor.
    z_top = base_thickness_mm + (img.astype(np.float64) / 255.0) * max_height_mm

    n = h * w
    top_vertices = np.stack((xv.ravel(), yv.ravel(), z_top.ravel()), axis=-1)
    bottom_vertices = np.stack((xv.ravel(), yv.ravel(), np.zeros(n)), axis=-1)
    vertices = np.vstack((top_vertices, bottom_vertices))

    # Top-surface tessellation (two triangles per quad).
    idx = np.arange(n).reshape(h, w)
    tl = np.stack((idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, :-1].ravel()), axis=-1)
    br = np.stack((idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()), axis=-1)
    top_faces = np.vstack((tl, br))

    # Bottom faces: same tessellation over the offset bottom grid, winding reversed
    # (so their normals point down).
    bottom_faces = (top_faces + n)[:, ::-1]

    # Side walls: stitch each perimeter edge of the top grid to its bottom counterpart.
    def wall(top_ids: np.ndarray) -> np.ndarray:
        bot_ids = top_ids + n
        a, b = top_ids[:-1], top_ids[1:]
        c, d = bot_ids[:-1], bot_ids[1:]
        return np.vstack((np.stack((a, b, d), axis=-1), np.stack((a, d, c), axis=-1)))

    top_row = idx[0, :]
    bottom_row = idx[-1, :][::-1]
    left_col = idx[:, 0][::-1]
    right_col = idx[:, -1]
    walls = np.vstack((wall(top_row), wall(right_col), wall(bottom_row), wall(left_col)))

    faces = np.vstack((top_faces, bottom_faces, walls))

    mesh = trimesh.Trimesh(vertices=vertices, faces=faces)
    mesh.fix_normals()
    if not mesh.is_watertight:
        print_warn("Output mesh is not watertight — a slicer may still auto-repair it")
    return mesh

def main():
    parser = argparse.ArgumentParser(
        description="Convert a grayscale depth map into a watertight solid STL relief"
    )
    parser.add_argument("input", help="Input grayscale depth-map image path")
    parser.add_argument("output", help="Output STL path")
    parser.add_argument("-H", "--max-height", type=float, default=15.0,
                        help="Peak relief height in mm (default: 15.0)")
    parser.add_argument("-b", "--base", type=float, default=2.0,
                        help="Flat base thickness in mm below the lowest point (default: 2.0)")
    parser.add_argument("-w", "--width", type=int, default=1000,
                        help="Resize width in px — poly-count knob (default: 1000)")
    parser.add_argument("-p", "--pixel-size", type=float, default=0.1,
                        help="mm per pixel — controls XY footprint (default: 0.1)")
    parser.add_argument("-s", "--smooth", type=float, default=1.0,
                        help="Gaussian blur sigma in px — smooths relief (0 = off; "
                             "raise to 2-3 for busy artwork) (default: 1.0)")
    parser.add_argument("-i", "--invert", action="store_true",
                        help="Invert heights (use when dark = near / high)")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print_err(f"Input not found: {args.input}"); sys.exit(1)
    if args.max_height <= 0:
        print_err("Max height must be > 0"); sys.exit(1)
    if args.base < 0:
        print_err("Base thickness must be >= 0"); sys.exit(1)
    if args.width < 2:
        print_err("Width must be >= 2"); sys.exit(1)
    if args.pixel_size <= 0:
        print_err("Pixel size must be > 0"); sys.exit(1)
    if args.smooth < 0:
        print_err("Smooth sigma must be >= 0"); sys.exit(1)

    print_info(f"Loading depth map: {args.input}")
    try:
        img = load_depth_map(args.input, args.width, args.smooth, args.invert)
    except Exception as e:
        print_err(f"Load failed: {e}")
        print_err("Tips:")
        print_err("  • Input must be a readable image (PNG/JPG/etc.)")
        print_err("  • It is read as grayscale — brightest = highest peak")
        sys.exit(1)

    h, w = img.shape
    print_info(f"Resolution: {w}x{h} px ({(h - 1) * (w - 1) * 2} top-surface triangles)")

    print_info(f"Building solid: max_height={args.max_height}mm base={args.base}mm "
               f"pixel_size={args.pixel_size}mm")
    try:
        mesh = build_relief_solid(img, args.max_height, args.base, args.pixel_size)
    except Exception as e:
        print_err(f"Mesh build failed: {e}")
        print_err("Tips:")
        print_err("  • Lower --width if you run out of memory")
        print_err("  • Ensure the image has at least 2x2 pixels")
        sys.exit(1)

    dims = mesh.bounds[1] - mesh.bounds[0]
    print_info(f"Dimensions: {dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm")
    print_info(f"Faces: {len(mesh.faces)}, watertight: {mesh.is_watertight}")

    print_info(f"Saving: {args.output}")
    try:
        mesh.export(args.output)
    except Exception as e:
        print_err(f"Save failed: {e}"); sys.exit(1)

    print_info("✅ Done! Watertight relief STL saved — ready for your slicer.")

if __name__ == "__main__":
    main()
