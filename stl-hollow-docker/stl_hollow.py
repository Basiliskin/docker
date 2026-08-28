#!/usr/bin/env python3
"""
STL Hollow/Shell Tool for 3D Printing
Creates a watertight shell via manifold boolean difference (outer minus scaled inner).
"""
import argparse
import sys
import os

import numpy as np
import trimesh

def print_info(msg): print(f"[INFO] {msg}")
def print_warn(msg): print(f"[WARN] {msg}", file=sys.stderr)
def print_err(msg): print(f"[ERROR] {msg}", file=sys.stderr)

def bbox_diagonal(mesh: trimesh.Trimesh) -> float:
    return float(np.linalg.norm(mesh.bounds[1] - mesh.bounds[0]))

def repair_mesh(mesh: trimesh.Trimesh) -> trimesh.Trimesh:
    mesh.merge_vertices(merge_tex=True, merge_norm=True)
    mesh.update_faces(mesh.nondegenerate_faces())
    mesh.fix_normals()
    return mesh

def hollow_mesh(mesh: trimesh.Trimesh, thickness: float) -> trimesh.Trimesh:
    diag = bbox_diagonal(mesh)
    if thickness >= diag / 2:
        raise ValueError(
            f"Thickness {thickness} exceeds half the model size ({diag / 2:.4f})"
        )

    scale = 1.0 - (2 * thickness) / diag
    center = mesh.center_mass
    inner = mesh.copy()
    inner.vertices = (inner.vertices - center) * scale + center

    if not mesh.is_watertight:
        print_warn("Input mesh is not watertight — boolean may fail or produce gaps")

    shell = mesh.difference(inner, engine="manifold")
    if shell.is_empty or len(shell.faces) == 0:
        raise RuntimeError("Hollowing produced an empty mesh")
    if not shell.is_watertight:
        print_warn("Output shell is not watertight — repair mesh or reduce thickness")

    return shell

def main():
    parser = argparse.ArgumentParser(description="Hollow STL for 3D printing")
    parser.add_argument("input", help="Input STL path")
    parser.add_argument("output", help="Output hollowed STL path")
    parser.add_argument("-t", "--thickness", type=float, required=True,
                        help="Wall thickness in model units (e.g., mm)")
    parser.add_argument("-r", "--repair", action="store_true",
                        help="Attempt mesh repair before hollowing")
    args = parser.parse_args()

    if not os.path.exists(args.input):
        print_err(f"Input not found: {args.input}"); sys.exit(1)
    if args.thickness <= 0:
        print_err("Thickness must be > 0"); sys.exit(1)

    print_info(f"Loading: {args.input}")
    try:
        loaded = trimesh.load(args.input, force="mesh")
    except Exception as e:
        print_err(f"Load failed: {e}"); sys.exit(1)

    mesh = loaded if isinstance(loaded, trimesh.Trimesh) else trimesh.util.concatenate(loaded.dump())
    print_info(f"Faces: {len(mesh.faces)}, watertight: {mesh.is_watertight}")

    if args.repair:
        print_info("Repairing mesh...")
        try:
            mesh = repair_mesh(mesh)
        except Exception as e:
            print_warn(f"Repair step skipped: {e}")

    orig_volume = mesh.volume if mesh.is_watertight else None
    print_info(f"Hollowing: thickness={args.thickness}")

    try:
        shell = hollow_mesh(mesh, args.thickness)
    except Exception as e:
        print_err(f"Hollowing failed: {e}")
        print_err("Tips:")
        print_err("  • Input must be watertight (no holes/non-manifold edges)")
        print_err(f"  • Use thickness < {bbox_diagonal(mesh) / 2:.4f} for this model")
        print_err("  • Repair in Blender/FreeCAD if mesh is severely broken")
        sys.exit(1)

    if orig_volume and shell.is_watertight:
        pct = (1 - shell.volume / orig_volume) * 100
        print_info(
            f"Volume: {orig_volume:.4f} → {shell.volume:.4f} ({pct:.1f}% material removed)"
        )

    print_info(f"Saving: {args.output}")
    try:
        shell.export(args.output)
    except Exception as e:
        print_err(f"Save failed: {e}"); sys.exit(1)

    print_info("✅ Done! Hollowed STL saved.")
    print_warn("⚠️  Add 2-4 drainage/vent holes (≥2mm) in your slicer before printing!")

if __name__ == "__main__":
    main()
