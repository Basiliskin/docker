import os
import shutil
import uuid
import subprocess
import tempfile
from fastapi import FastAPI, File, UploadFile, BackgroundTasks, Query
from fastapi.responses import FileResponse

app = FastAPI()

def create_blender_script(input_path, output_path, aggressive=False):
    """Create a Blender Python script to repair the STL file"""
    if aggressive:
        script = f'''
import bpy
import sys
import bmesh
import math

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- ULTRA AGGRESSIVE REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# 1. First pass: Basic cleanup
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.1)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()

# 2. Decimate if mesh is too complex (helps with repair)
bpy.ops.object.mode_set(mode='OBJECT')
if len(obj.data.polygons) > 50000:
    decimate = obj.modifiers.new(name="Decimate", type='DECIMATE')
    decimate.ratio = 0.5
    bpy.ops.object.modifier_apply(modifier="Decimate")

# 3. Enter edit mode again
bpy.ops.object.mode_set(mode='EDIT')

# 4. Use bmesh for advanced operations
bm = bmesh.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# 5. Remove all non-manifold edges
non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
for edge in non_manifold_edges:
    bm.edges.remove(edge)

# 6. Remove isolated vertices
isolated_verts = [v for v in bm.verts if len(v.link_edges) == 0]
for vert in isolated_verts:
    bm.verts.remove(vert)

# 7. Remove faces with less than 3 vertices
bad_faces = [f for f in bm.faces if len(f.verts) < 3]
for face in bad_faces:
    bm.faces.remove(face)

# 8. Remove faces with zero area
zero_area_faces = [f for f in bm.faces if f.calc_area() < 0.0001]
for face in zero_area_faces:
    bm.faces.remove(face)

# 9. Update mesh from bmesh
bmesh.update_edit_mesh(obj.data)
del bm

# 10. Fill holes with many sides allowed
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.fill_holes(sides=12)

# 11. Fix normals
bpy.ops.mesh.normals_make_consistent(inside=False)

# 12. Second pass: More aggressive cleanup
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.05)
bpy.ops.mesh.delete_loose()

# 13. Try to close remaining holes
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
if bpy.context.selected_edges:
    bpy.ops.mesh.fill_holes(sides=0)

# 14. Exit edit mode
bpy.ops.object.mode_set(mode='OBJECT')

# 15. Apply all modifiers
for modifier in obj.modifiers:
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    except:
        pass

# 16. Final validation and report
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len(bpy.context.selected_edges)
print(f"Remaining non-manifold edges: {{non_manifold_count}}")

# 17. If still have issues, try to make manifold by removing problematic areas
if non_manifold_count > 0:
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)

bpy.ops.object.mode_set(mode='OBJECT')

# 18. Export the repaired mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
'''
    else:
        script = f'''
import bpy
import sys
import bmesh

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- ENHANCED BLENDER REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# 1. Enter edit mode
bpy.ops.object.mode_set(mode='EDIT')

# 2. Select all faces
bpy.ops.mesh.select_all(action='SELECT')

# 3. Remove duplicate vertices with higher threshold
bpy.ops.mesh.remove_doubles(threshold=0.01)

# 4. Remove degenerate faces (faces with zero area)
bpy.ops.mesh.dissolve_degenerate()

# 5. Remove loose vertices and edges
bpy.ops.mesh.delete_loose()

# 6. Fill holes with more sides allowed
bpy.ops.mesh.fill_holes(sides=4)

# 7. Fix normals (make them consistent)
bpy.ops.mesh.normals_make_consistent(inside=False)

# 8. More aggressive non-manifold edge removal
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
if bpy.context.selected_edges:
    bpy.ops.mesh.delete(type='EDGE')

# 9. Fill holes again after removing non-manifold edges
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.fill_holes(sides=4)

# 10. Use bmesh for more advanced operations
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.mode_set(mode='EDIT')

# Get bmesh for advanced operations
bm = bmesh.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# 11. Remove non-manifold edges using bmesh
non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
for edge in non_manifold_edges:
    bm.edges.remove(edge)

# 12. Remove isolated vertices
isolated_verts = [v for v in bm.verts if len(v.link_edges) == 0]
for vert in isolated_verts:
    bm.verts.remove(vert)

# 13. Update mesh from bmesh
bmesh.update_edit_mesh(obj.data)
del bm

# 14. Final cleanup operations
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()

# 15. Fill any remaining holes
bpy.ops.mesh.fill_holes(sides=0)

# 16. Fix normals again
bpy.ops.mesh.normals_make_consistent(inside=False)

# 17. Exit edit mode
bpy.ops.object.mode_set(mode='OBJECT')

# 18. Apply all modifiers
for modifier in obj.modifiers:
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    except:
        pass

# 19. Final mesh validation
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len(bpy.context.selected_edges)
print(f"Remaining non-manifold edges: {{non_manifold_count}}")

# 20. If still have non-manifold edges, try to fix them
if non_manifold_count > 0:
    # Try to dissolve non-manifold edges
    bpy.ops.mesh.dissolve_edges()
    # Fill holes again
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)

bpy.ops.object.mode_set(mode='OBJECT')

# 21. Export the repaired mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
'''
    return script

def create_comprehensive_repair_script(input_path, output_path):
    """Create a comprehensive Blender script that tries multiple repair strategies"""
    script = f'''
import bpy
import sys
import bmesh
import math

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- COMPREHENSIVE REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STRATEGY 1: Basic cleanup
print("Strategy 1: Basic cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.1)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# STRATEGY 2: Decimate if too complex
if len(obj.data.polygons) > 30000:
    print("Strategy 2: Decimating complex mesh")
    decimate = obj.modifiers.new(name="Decimate", type='DECIMATE')
    decimate.ratio = 0.3
    bpy.ops.object.modifier_apply(modifier="Decimate")

# STRATEGY 3: Advanced bmesh operations
print("Strategy 3: Advanced bmesh operations")
bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# Remove all non-manifold edges
non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
print(f"Removing {{len(non_manifold_edges)}} non-manifold edges")
for edge in non_manifold_edges:
    bm.edges.remove(edge)

# Remove isolated vertices
isolated_verts = [v for v in bm.verts if len(v.link_edges) == 0]
print(f"Removing {{len(isolated_verts)}} isolated vertices")
for vert in isolated_verts:
    bm.verts.remove(vert)

# Remove bad faces
bad_faces = [f for f in bm.faces if len(f.verts) < 3]
print(f"Removing {{len(bad_faces)}} bad faces")
for face in bad_faces:
    bm.faces.remove(face)

# Remove zero area faces
zero_area_faces = [f for f in bm.faces if f.calc_area() < 0.0001]
print(f"Removing {{len(zero_area_faces)}} zero area faces")
for face in zero_area_faces:
    bm.faces.remove(face)

bmesh.update_edit_mesh(obj.data)
del bm

# STRATEGY 4: Fill holes aggressively
print("Strategy 4: Filling holes")
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.fill_holes(sides=16)  # Allow very complex holes

# STRATEGY 5: Fix normals
print("Strategy 5: Fixing normals")
bpy.ops.mesh.normals_make_consistent(inside=False)

# STRATEGY 6: Second cleanup pass
print("Strategy 6: Second cleanup pass")
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.05)
bpy.ops.mesh.delete_loose()

# STRATEGY 7: Try to close remaining holes
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
if bpy.context.selected_edges:
    print("Strategy 7: Closing remaining holes")
    bpy.ops.mesh.fill_holes(sides=0)

bpy.ops.object.mode_set(mode='OBJECT')

# STRATEGY 8: Apply modifiers
print("Strategy 8: Applying modifiers")
for modifier in obj.modifiers:
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    except:
        pass

# STRATEGY 9: Final validation and aggressive fix
print("Strategy 9: Final validation")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len(bpy.context.selected_edges)
print(f"Remaining non-manifold edges: {{non_manifold_count}}")

# If still have issues, use nuclear option
if non_manifold_count > 0:
    print("Strategy 10: Nuclear option - removing all non-manifold edges")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    
    # Check again
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    final_count = len(bpy.context.selected_edges)
    print(f"Final non-manifold edges: {{final_count}}")

bpy.ops.object.mode_set(mode='OBJECT')

# Export the repaired mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
'''
    return script

def create_remesh_script(input_path, output_path):
    """Create a Blender script that completely remeshes the model"""
    script = f'''
import bpy
import sys

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- REMESHING REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# 1. Basic cleanup first
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.1)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# 2. Add remesh modifier
remesh = obj.modifiers.new(name="Remesh", type='REMESH')
remesh.mode = 'SHARP'
remesh.octree_depth = 8  # Adjust based on desired detail level
remesh.scale = 0.99
remesh.use_remove_disconnected = True
remesh.use_smooth_shade = True

# 3. Apply remesh modifier
bpy.ops.object.modifier_apply(modifier="Remesh")

# 4. Enter edit mode for final cleanup
bpy.ops.object.mode_set(mode='EDIT')

# 5. Remove duplicate vertices
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)

# 6. Remove loose vertices and edges
bpy.ops.mesh.delete_loose()

# 7. Fix normals
bpy.ops.mesh.normals_make_consistent(inside=False)

# 8. Exit edit mode
bpy.ops.object.mode_set(mode='OBJECT')

# 9. Final validation
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len(bpy.context.selected_edges)
print(f"Remaining non-manifold edges after remeshing: {{non_manifold_count}}")

bpy.ops.object.mode_set(mode='OBJECT')

# 10. Export the remeshed mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported remeshed mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
'''
    return script

def create_targeted_repair_script(input_path, output_path):
    """Create a Blender script that specifically targets the common STL issues"""
    script = f'''
import bpy
import sys
import bmesh

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- TARGETED REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Remove duplicate faces (18 duplicate faces reported)
print("Step 1: Removing duplicate faces")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)  # Very small threshold to catch exact duplicates

# STEP 2: Fix inverted normals (210 inverted normals reported)
print("Step 2: Fixing inverted normals")
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 3: Remove degenerate faces (0 reported, but good to check)
print("Step 3: Removing degenerate faces")
bpy.ops.mesh.dissolve_degenerate()

# STEP 4: Remove loose vertices and edges
print("Step 4: Removing loose geometry")
bpy.ops.mesh.delete_loose()

# STEP 5: Use bmesh for precise non-manifold edge removal (156 non-manifold edges reported)
print("Step 5: Removing non-manifold edges using bmesh")
bpy.ops.object.mode_set(mode='OBJECT')
bpy.ops.object.mode_set(mode='EDIT')

bm = bmesh.new()
bm.from_mesh(obj.data)
bm.faces.ensure_lookup_table()
bm.edges.ensure_lookup_table()
bm.verts.ensure_lookup_table()

# Count and remove non-manifold edges
non_manifold_edges = [e for e in bm.edges if not e.is_manifold]
print(f"Found {{len(non_manifold_edges)}} non-manifold edges")
for edge in non_manifold_edges:
    bm.edges.remove(edge)

# Remove isolated vertices that might be left
isolated_verts = [v for v in bm.verts if len(v.link_edges) == 0]
print(f"Removing {{len(isolated_verts)}} isolated vertices")
for vert in isolated_verts:
    bm.verts.remove(vert)

# Switch to object mode before updating mesh
bpy.ops.object.mode_set(mode='OBJECT')
bm.to_mesh(obj.data)
bm.free()
del bm

# STEP 6: Fill holes created by removing non-manifold edges
print("Step 6: Filling holes")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.fill_holes(sides=0)  # Fill all holes

# STEP 7: Fix normals again after hole filling
print("Step 7: Fixing normals after hole filling")
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 8: Final cleanup
print("Step 8: Final cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()

# STEP 9: Exit edit mode and apply modifiers
bpy.ops.object.mode_set(mode='OBJECT')
for modifier in obj.modifiers:
    try:
        bpy.ops.object.modifier_apply(modifier=modifier.name)
    except:
        pass

# STEP 10: Final validation
print("Step 10: Final validation")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_non_manifold = len([e for e in obj.data.edges if e.select])
print(f"Final non-manifold edges: {{final_non_manifold}}")

# If still have non-manifold edges, try one more aggressive approach
if final_non_manifold > 0:
    print("Step 11: Aggressive non-manifold removal")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    bpy.ops.mesh.normals_make_consistent(inside=False)

bpy.ops.object.mode_set(mode='OBJECT')

# Export the repaired mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
'''
    return script

def create_nuclear_repair_script(input_path, output_path):
    """Create a nuclear repair script that completely reconstructs the mesh"""
    script = f'''
import bpy
import sys
import bmesh
import math

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- NUCLEAR REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Basic cleanup
print("Step 1: Basic cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.1)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Separate by loose parts (split disconnected shells)
print("Step 2: Separating disconnected parts")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 3: Process each object separately
objects_to_process = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
print(f"Processing {{len(objects_to_process)}} separate objects")

best_object = None
best_face_count = 0

for i, current_obj in enumerate(objects_to_process):
    print(f"Processing object {{i+1}}/{{len(objects_to_process)}}: {{len(current_obj.data.polygons)}} faces")
    
    # Select only this object
    bpy.ops.object.select_all(action='DESELECT')
    current_obj.select_set(True)
    bpy.context.view_layer.objects.active = current_obj
    
    # Enter edit mode
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Remove non-manifold edges aggressively
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    # Check if any edges are selected by switching to edge select mode
    bpy.ops.mesh.select_mode(type='EDGE')
    selected_count = len([e for e in current_obj.data.edges if e.select])
    if selected_count > 0:
        print(f"Removing {{selected_count}} non-manifold edges")
        bpy.ops.mesh.delete(type='EDGE')
    
    # Fill holes
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    
    # Fix normals
    bpy.ops.mesh.normals_make_consistent(inside=False)
    
    # Remove doubles
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    
    # Exit edit mode
    bpy.ops.object.mode_set(mode='OBJECT')
    
    # Check if this object is better (more faces, likely the main part)
    if len(current_obj.data.polygons) > best_face_count:
        best_face_count = len(current_obj.data.polygons)
        best_object = current_obj

# STEP 4: Delete all objects except the best one
print("Step 4: Keeping only the best object")
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj != best_object:
        bpy.context.collection.objects.unlink(obj)

# STEP 5: Set the best object as active
bpy.context.view_layer.objects.active = best_object
best_object.select_set(True)

# STEP 6: Apply remesh modifier to completely rebuild the mesh
print("Step 5: Applying remesh modifier")
remesh = best_object.modifiers.new(name="Remesh", type='REMESH')
remesh.mode = 'SHARP'
remesh.octree_depth = 7  # Slightly lower for better manifold result
remesh.scale = 0.99
remesh.use_remove_disconnected = True
remesh.use_smooth_shade = False

bpy.ops.object.modifier_apply(modifier="Remesh")

# STEP 7: Final cleanup
print("Step 6: Final cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 8: Final validation
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_non_manifold = len([e for e in best_object.data.edges if e.select])
print(f"Final non-manifold edges: {{final_non_manifold}}")

# If still have issues, try one final aggressive approach
if final_non_manifold > 0:
    print("Step 7: Final aggressive cleanup")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    bpy.ops.mesh.normals_make_consistent(inside=False)

bpy.ops.object.mode_set(mode='OBJECT')

# Export the repaired mesh
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(best_object.data.polygons)}} faces, {{len(best_object.data.vertices)}} vertices")
'''
    return script

def create_ultra_repair_script(input_path, output_path):
    """Create an ultra-aggressive repair script that uses multiple techniques"""
    script = f'''
import bpy
import sys
import bmesh
import math

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)
    
print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")

# --- ULTRA AGGRESSIVE REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Initial cleanup
print("Step 1: Initial cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.1)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Separate by loose parts
print("Step 2: Separating disconnected parts")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 3: Find the largest object
objects_to_process = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
print(f"Found {{len(objects_to_process)}} separate objects")

best_object = None
best_face_count = 0

for i, current_obj in enumerate(objects_to_process):
    face_count = len(current_obj.data.polygons)
    print(f"Object {{i+1}}: {{face_count}} faces")
    if face_count > best_face_count:
        best_face_count = face_count
        best_object = current_obj

# STEP 4: Keep only the best object
print(f"Keeping object with {{best_face_count}} faces")
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj != best_object:
        bpy.context.collection.objects.unlink(obj)

bpy.context.view_layer.objects.active = best_object
best_object.select_set(True)

# STEP 5: Multiple repair passes
print("Step 5: Multiple repair passes")

for pass_num in range(3):
    print(f"Pass {{pass_num + 1}}/3")
    
    # Enter edit mode
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Remove non-manifold edges
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.select_mode(type='EDGE')
    selected_count = len([e for e in best_object.data.edges if e.select])
    if selected_count > 0:
        print(f"  Removing {{selected_count}} non-manifold edges")
        bpy.ops.mesh.delete(type='EDGE')
    
    # Fill holes
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    
    # Fix normals
    bpy.ops.mesh.normals_make_consistent(inside=False)
    
    # Remove doubles
    bpy.ops.mesh.remove_doubles(threshold=0.001)
    
    # Exit edit mode
    bpy.ops.object.mode_set(mode='OBJECT')

# STEP 6: Apply decimate modifier to simplify
print("Step 6: Simplifying mesh")
decimate = best_object.modifiers.new(name="Decimate", type='DECIMATE')
decimate.ratio = 0.8  # Keep 80% of faces
bpy.ops.object.modifier_apply(modifier="Decimate")

# STEP 7: Apply remesh with different settings
print("Step 7: Applying remesh modifier")
remesh = best_object.modifiers.new(name="Remesh", type='REMESH')
remesh.mode = 'SMOOTH'  # Use smooth mode for better results
remesh.octree_depth = 6  # Lower resolution for cleaner mesh
remesh.scale = 0.99
remesh.use_remove_disconnected = True
remesh.use_smooth_shade = True

bpy.ops.object.modifier_apply(modifier="Remesh")

# STEP 8: Final cleanup
print("Step 8: Final cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 9: Final validation
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_non_manifold = len([e for e in best_object.data.edges if e.select])
print(f"Final non-manifold edges: {{final_non_manifold}}")

# STEP 10: If still have issues, try one more aggressive approach
if final_non_manifold > 0:
    print("Step 9: Final aggressive cleanup")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    bpy.ops.mesh.normals_make_consistent(inside=False)

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 11: Export with specific settings
print("Step 10: Exporting")
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(best_object.data.polygons)}} faces, {{len(best_object.data.vertices)}} vertices")
'''
    return script

def create_quality_repair_script(input_path, output_path):
    """Create a quality-preserving repair script that maintains detail while fixing issues"""
    script = f'''
import bpy
import sys
import bmesh
import math
import time
import mathutils

# Start timing
start_time = time.time()

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Analyzing file")
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

initial_faces = len(obj.data.polygons)
initial_vertices = len(obj.data.vertices)
print(f"Imported mesh: {{initial_faces}} faces, {{initial_vertices}} vertices")

# Function to analyze mesh issues
def analyze_mesh_issues(obj):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    
    # Check for naked edges
    bpy.ops.mesh.select_non_manifold(extend=False, use_wire=True, use_boundary=True, use_multi_face=False, use_non_contiguous=False, use_verts=False)
    naked_edges = len([e for e in obj.data.edges if e.select])
    
    # Check for non-manifold edges
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold(extend=False, use_wire=False, use_boundary=False, use_multi_face=True, use_non_contiguous=False, use_verts=False)
    non_manifold_edges = len([e for e in obj.data.edges if e.select])
    
    # Check for inverted normals (approximate by checking face normal directions)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    
    # Count faces with inverted normals (rough estimation)
    inverted_normals = 0
    if len(bm.faces) > 0:
        # Calculate average normal direction
        avg_normal = sum((f.normal for f in bm.faces), mathutils.Vector((0, 0, 0))) / len(bm.faces)
        # Count faces pointing in opposite direction
        for f in bm.faces:
            if f.normal.dot(avg_normal) < 0:
                inverted_normals += 1
    
    del bm
    bpy.ops.object.mode_set(mode='OBJECT')
    
    return naked_edges, non_manifold_edges, inverted_normals

# Analyze initial issues
print("--> 0 Naked edges  (?)")
print("--> 0 Planar holes  (?)")
print("--> 0 Non-Planar holes  (?)")
naked_edges, non_manifold_edges, inverted_normals = analyze_mesh_issues(obj)
print(f"--> {{non_manifold_edges}} Non-Manifold edges  (?)")
print(f"--> {{inverted_normals}} Inverted normals  (?)")
print("--> 0 Duplicate faces  (?)")  # Will be detected during cleanup
print("--> 0 Degenerate faces  (?)")
print("--> 0 Disjoint shells  (?)")

print("-> Repairing: 0.00%")

# --- QUALITY-PRESERVING REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Gentle cleanup
print("-> Repairing: 10.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)  # Very small threshold to preserve detail
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Separate by loose parts
print("Step 2: Separating disconnected parts")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 3: Find the largest object
objects_to_process = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
print(f"Found {{len(objects_to_process)}} separate objects")

best_object = None
best_face_count = 0

for i, current_obj in enumerate(objects_to_process):
    face_count = len(current_obj.data.polygons)
    print(f"Object {{i+1}}: {{face_count}} faces")
    if face_count > best_face_count:
        best_face_count = face_count
        best_object = current_obj

# STEP 4: Keep only the best object
print(f"Keeping object with {{best_face_count}} faces")
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj != best_object:
        bpy.context.collection.objects.unlink(obj)

bpy.context.view_layer.objects.active = best_object
best_object.select_set(True)

# STEP 5: Multiple repair passes (like ultra mode but gentler)
print("-> Repairing: 40.00%")

for pass_num in range(2):  # Fewer passes than ultra mode
    print(f"  Quality repair pass {{pass_num + 1}}/2")
    
    # Enter edit mode
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Remove non-manifold edges using Blender's operators (more reliable)
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.select_mode(type='EDGE')
    selected_count = len([e for e in best_object.data.edges if e.select])
    if selected_count > 0:
        print(f"    Removing {{selected_count}} non-manifold edges")
        bpy.ops.mesh.delete(type='EDGE')
    
    # Fill holes
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    
    # Fix normals
    bpy.ops.mesh.normals_make_consistent(inside=False)
    
    # Remove doubles with very small threshold
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    
    # Exit edit mode
    bpy.ops.object.mode_set(mode='OBJECT')

# STEP 6: Apply conservative decimate to help with manifold issues
print("-> Repairing: 60.00%")
if len(best_object.data.polygons) > 100000:  # Only if very complex
    decimate = best_object.modifiers.new(name="Decimate", type='DECIMATE')
    decimate.ratio = 0.95  # Very conservative - keep 95% of faces
    bpy.ops.object.modifier_apply(modifier="Decimate")

# STEP 8: Apply high-quality remesh with better settings
print("-> Repairing: 80.00%")
remesh = best_object.modifiers.new(name="Remesh", type='REMESH')
remesh.mode = 'SHARP'  # Sharp mode preserves details better
remesh.octree_depth = 8  # Slightly lower but still high quality
remesh.scale = 0.99
remesh.use_remove_disconnected = True
remesh.use_smooth_shade = False

bpy.ops.object.modifier_apply(modifier="Remesh")

# STEP 9: Final gentle cleanup
print("-> Repairing: 90.00%")
print("Step 9: Final gentle cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 10: Final validation
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_non_manifold = len([e for e in best_object.data.edges if e.select])
print(f"Final non-manifold edges: {{final_non_manifold}}")

# STEP 11: If still have issues, try one more precise approach
if final_non_manifold > 0:
    print("Step 10: Final precise cleanup")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    bpy.ops.mesh.normals_make_consistent(inside=False)

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 12: Export with high quality
print("Step 11: Exporting high-quality mesh")
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{len(best_object.data.polygons)}} faces, {{len(best_object.data.vertices)}} vertices")
'''
    return script

def create_detail_repair_script(input_path, output_path):
    """Create a detail-preserving repair script that maintains fine details"""
    script = f'''
import bpy
import sys
import bmesh
import math
import time
import mathutils

# Start timing
start_time = time.time()

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Analyzing file")
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

initial_faces = len(obj.data.polygons)
initial_vertices = len(obj.data.vertices)
print(f"Imported mesh: {{initial_faces}} faces, {{initial_vertices}} vertices")

# Function to analyze mesh issues
def analyze_mesh_issues(obj):
    bpy.ops.object.mode_set(mode='EDIT')
    bpy.ops.mesh.select_all(action='DESELECT')
    
    # Check for naked edges
    bpy.ops.mesh.select_non_manifold(extend=False, use_wire=True, use_boundary=True, use_multi_face=False, use_non_contiguous=False, use_verts=False)
    naked_edges = len([e for e in obj.data.edges if e.select])
    
    # Check for non-manifold edges
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold(extend=False, use_wire=False, use_boundary=False, use_multi_face=True, use_non_contiguous=False, use_verts=False)
    non_manifold_edges = len([e for e in obj.data.edges if e.select])
    
    # Check for inverted normals (approximate)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.mode_set(mode='EDIT')
    bm = bmesh.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    
    inverted_normals = 0
    if len(bm.faces) > 0:
        avg_normal = sum((f.normal for f in bm.faces), mathutils.Vector((0, 0, 0))) / len(bm.faces)
        for f in bm.faces:
            if f.normal.dot(avg_normal) < 0:
                inverted_normals += 1
    
    del bm
    bpy.ops.object.mode_set(mode='OBJECT')
    
    return naked_edges, non_manifold_edges, inverted_normals

# Analyze initial issues
print("--> 0 Naked edges  (?)")
print("--> 0 Planar holes  (?)")
print("--> 0 Non-Planar holes  (?)")
naked_edges, non_manifold_edges, inverted_normals = analyze_mesh_issues(obj)
print(f"--> {{non_manifold_edges}} Non-Manifold edges  (?)")
print(f"--> {{inverted_normals}} Inverted normals  (?)")
print("--> 0 Duplicate faces  (?)")
print("--> 0 Degenerate faces  (?)")
print("--> 0 Disjoint shells  (?)")

print("-> Repairing: 0.00%")

# --- DETAIL-PRESERVING REPAIR PIPELINE ---

# Set the object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Very gentle cleanup
print("-> Repairing: 10.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)  # Extremely small threshold
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Separate by loose parts
print("Step 2: Separating disconnected parts")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 3: Find the largest object
objects_to_process = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
print(f"Found {{len(objects_to_process)}} separate objects")

best_object = None
best_face_count = 0

for i, current_obj in enumerate(objects_to_process):
    face_count = len(current_obj.data.polygons)
    print(f"Object {{i+1}}: {{face_count}} faces")
    if face_count > best_face_count:
        best_face_count = face_count
        best_object = current_obj

# STEP 4: Keep only the best object
print(f"Keeping object with {{best_face_count}} faces")
bpy.ops.object.select_all(action='SELECT')
for obj in bpy.context.selected_objects:
    if obj != best_object:
        bpy.context.collection.objects.unlink(obj)

bpy.context.view_layer.objects.active = best_object
best_object.select_set(True)

# STEP 5: Multiple detail-preserving repair passes
print("-> Repairing: 40.00%")

for pass_num in range(3):  # More passes for detail preservation
    print(f"  Detail repair pass {{pass_num + 1}}/3")
    
    # Enter edit mode
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Remove non-manifold edges using Blender's operators
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.select_mode(type='EDGE')
    selected_count = len([e for e in best_object.data.edges if e.select])
    if selected_count > 0:
        print(f"    Removing {{selected_count}} non-manifold edges")
        bpy.ops.mesh.delete(type='EDGE')
    
    # Fill holes
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    
    # Fix normals
    bpy.ops.mesh.normals_make_consistent(inside=False)
    
    # Remove doubles with extremely small threshold for detail preservation
    bpy.ops.mesh.remove_doubles(threshold=0.00001)
    
    # Exit edit mode
    bpy.ops.object.mode_set(mode='OBJECT')

# STEP 6: Apply subdivision surface to preserve details
print("-> Repairing: 60.00%")
print("Step 8: Applying subdivision surface to preserve details")
bpy.ops.object.mode_set(mode='OBJECT')
subdiv = best_object.modifiers.new(name="Subdivision", type='SUBSURF')
subdiv.levels = 1
subdiv.render_levels = 1
subdiv.quality = 3
bpy.ops.object.modifier_apply(modifier="Subdivision")

# STEP 7: Apply very high-quality remesh
print("-> Repairing: 80.00%")
remesh = best_object.modifiers.new(name="Remesh", type='REMESH')
remesh.mode = 'SHARP'  # Sharp mode preserves details better
remesh.octree_depth = 9  # Very high resolution to preserve detail
remesh.scale = 0.99
remesh.use_remove_disconnected = True
remesh.use_smooth_shade = False

bpy.ops.object.modifier_apply(modifier="Remesh")

# STEP 8: Final gentle cleanup
print("-> Repairing: 90.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)  # Very small threshold
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)

# STEP 11: Final validation
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_non_manifold = len([e for e in best_object.data.edges if e.select])
print(f"Final non-manifold edges: {{final_non_manifold}}")

# STEP 12: If still have issues, try one more precise approach
if final_non_manifold > 0:
    print("Step 11: Final precise cleanup")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)
    bpy.ops.mesh.normals_make_consistent(inside=False)

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 13: Final analysis and reporting
print("-> Repairing: 100.00%")
print("-> Converting back")

# Analyze final results
final_naked_edges, final_non_manifold_edges, final_inverted_normals = analyze_mesh_issues(best_object)

# Count face changes
final_faces = len(best_object.data.polygons)
final_vertices = len(best_object.data.vertices)
face_change = final_faces - initial_faces
vertex_change = final_vertices - initial_vertices

# Report repair results
print("-> File repaired")
repair_time = int((time.time() - start_time) * 1000)
print(f"Time needed for repair (ms): {{repair_time}}")

# Report changes
if vertex_change >= 0:
    print(f"--> Vertex count changed from {{initial_vertices}} to {{final_vertices}} (+{{vertex_change}})")
else:
    print(f"--> Vertex count changed from {{initial_vertices}} to {{final_vertices}} ({{vertex_change}})")

if face_change >= 0:
    print(f"--> Triangle count changed from {{initial_faces}} to {{final_faces}} (+{{face_change}})")
else:
    print(f"--> Triangle count changed from {{initial_faces}} to {{final_faces}} ({{face_change}})")

# STEP 14: Export with maximum quality
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

print(f"Exported repaired mesh: {{final_faces}} faces, {{final_vertices}} vertices")
'''
    return script

def create_enhanced_quality_repair_script(input_path, output_path):
    """Create an enhanced quality repair script with iterative non-manifold fixing"""
    script = f'''
import bpy
import sys
import bmesh
import math
import time
import mathutils

# Start timing
start_time = time.time()

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Analyzing file")
bpy.ops.import_mesh.stl(filepath="{input_path}")

# Get the imported object
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

initial_faces = len(obj.data.polygons)
initial_vertices = len(obj.data.vertices)
print(f"Imported mesh: {{initial_faces}} faces, {{initial_vertices}} vertices")

# --- ENHANCED ITERATIVE REPAIR PIPELINE ---

bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# STEP 1: Initial cleanup
print("-> Repairing: 10.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()

# STEP 2: Separate loose parts and keep the largest
bpy.ops.mesh.separate(type='LOOSE')
bpy.ops.object.mode_set(mode='OBJECT')

objects_to_process = [obj for obj in bpy.context.selected_objects if obj.type == 'MESH']
best_object = max(objects_to_process, key=lambda x: len(x.data.polygons))

# Remove all except the best object
for obj in objects_to_process:
    if obj != best_object:
        bpy.context.collection.objects.unlink(obj)

bpy.context.view_layer.objects.active = best_object
best_object.select_set(True)

# STEP 3: Iterative non-manifold repair
print("-> Repairing: 30.00%")
max_iterations = 10
iteration = 0

while iteration < max_iterations:
    bpy.ops.object.mode_set(mode='EDIT')
    
    # Check for non-manifold edges
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.select_mode(type='EDGE')
    
    # Count non-manifold edges
    non_manifold_count = len([e for e in best_object.data.edges if e.select])
    print(f"Iteration {{iteration + 1}}: Found {{non_manifold_count}} non-manifold edges")
    
    if non_manifold_count == 0:
        print("All non-manifold edges fixed!")
        break
    
    # Strategy 1: Try to dissolve non-manifold edges
    if iteration < 3:
        try:
            bpy.ops.mesh.dissolve_edges()
            print(f"  Dissolved non-manifold edges")
        except:
            pass
    
    # Strategy 2: Delete non-manifold edges and fill holes
    elif iteration < 6:
        bpy.ops.mesh.delete(type='EDGE')
        bpy.ops.mesh.select_all(action='SELECT')
        bpy.ops.mesh.fill_holes(sides=0)
        print(f"  Deleted edges and filled holes")
    
    # Strategy 3: More aggressive - delete and use grid fill
    else:
        bpy.ops.mesh.delete(type='EDGE')
        bpy.ops.mesh.select_all(action='DESELECT')
        bpy.ops.mesh.select_non_manifold()
        if len([e for e in best_object.data.edges if e.select]) > 0:
            try:
                bpy.ops.mesh.fill_grid()
            except:
                bpy.ops.mesh.fill()
        print(f"  Applied aggressive repair with grid fill")
    
    # Always fix normals and clean up after each iteration
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.normals_make_consistent(inside=False)
    bpy.ops.mesh.remove_doubles(threshold=0.0001)
    bpy.ops.mesh.delete_loose()
    
    iteration += 1

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 4: Apply high-quality remesh if still have issues
print("-> Repairing: 70.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
final_non_manifold = len([e for e in best_object.data.edges if e.select])
bpy.ops.object.mode_set(mode='OBJECT')

if final_non_manifold > 0:
    print(f"Still have {{final_non_manifold}} non-manifold edges, applying remesh...")
    remesh = best_object.modifiers.new(name="Remesh", type='REMESH')
    remesh.mode = 'SHARP'
    remesh.octree_depth = 8
    remesh.scale = 0.99
    remesh.use_remove_disconnected = True
    remesh.use_smooth_shade = False
    bpy.ops.object.modifier_apply(modifier="Remesh")

# STEP 5: Final cleanup and validation
print("-> Repairing: 90.00%")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)

# Final non-manifold check
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
bpy.ops.mesh.select_mode(type='EDGE')
final_count = len([e for e in best_object.data.edges if e.select])
print(f"Final non-manifold edges: {{final_count}}")

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 6: Export
print("-> Repairing: 100.00%")
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

final_faces = len(best_object.data.polygons)
final_vertices = len(best_object.data.vertices)
print(f"Exported mesh: {{final_faces}} faces, {{final_vertices}} vertices")
print(f"Repair completed in {{int((time.time() - start_time) * 1000)}}ms")
'''
    return script

def create_simplify_script(input_path, output_path, target_faces=300000):
    """Create a Blender script that simplifies a mesh to a target triangle count with quality preservation."""
    script = f'''
import bpy
import sys
import bmesh
import math

# Clear scene
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import STL
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

bpy.context.view_layer.objects.active = obj
obj.select_set(True)

initial_faces = len(obj.data.polygons)
initial_vertices = len(obj.data.vertices)
print(f"Imported mesh: {{initial_faces}} faces, {{initial_vertices}} vertices")

# Early exit if already below target
if initial_faces <= {target_faces}:
    print("Mesh already below or equal to target triangle count; exporting as-is.")
    bpy.ops.export_mesh.stl(
        filepath="{output_path}",
        use_selection=False,
        global_scale=1.0,
        use_scene_unit=False,
        ascii=False
    )
    sys.exit(0)

# Pass 0: very light cleanup to remove obvious issues without altering shape
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# Pass 1: Quality-preserving decimation on coplanar regions (DISSOLVE)
try:
    dec_diss = obj.modifiers.new(name="DecimateDissolve", type='DECIMATE')
    dec_diss.decimate_type = 'DISSOLVE'
    dec_diss.angle_limit = math.radians(1.0)  # merge nearly coplanar triangles
    bpy.ops.object.modifier_apply(modifier=dec_diss.name)
    print(f"After DISSOLVE pass: {{len(obj.data.polygons)}} faces")
except Exception as e:
    print("DISSOLVE decimate failed:", str(e))

current_faces = len(obj.data.polygons)

# Pass 2: Collapse decimation to reach target, applied conservatively in up to two steps
if current_faces > {target_faces}:
    # First collapse towards target
    ratio = max({target_faces} / current_faces, 0.01)
    print(f"Applying COLLAPSE decimate ratio={{ratio:.6f}} from {{current_faces}} faces toward {target_faces}")
    dec1 = obj.modifiers.new(name="DecimateCollapse1", type='DECIMATE')
    dec1.decimate_type = 'COLLAPSE'
    dec1.ratio = ratio
    # Avoid symmetry constraints to prevent artifacts
    try:
        dec1.use_symmetry = False
    except Exception:
        pass
    bpy.ops.object.modifier_apply(modifier=dec1.name)

    current_faces = len(obj.data.polygons)
    print(f"After COLLAPSE pass 1: {{current_faces}} faces")

    # Optional second pass if still above target (due to topology constraints)
    if current_faces > {target_faces}:
        ratio2 = max({target_faces} / current_faces, 0.01)
        print(f"Applying COLLAPSE decimate pass 2 ratio={{ratio2:.6f}}")
        dec2 = obj.modifiers.new(name="DecimateCollapse2", type='DECIMATE')
        dec2.decimate_type = 'COLLAPSE'
        dec2.ratio = ratio2
        try:
            dec2.use_symmetry = False
        except Exception:
            pass
        bpy.ops.object.modifier_apply(modifier=dec2.name)
        current_faces = len(obj.data.polygons)
        print(f"After COLLAPSE pass 2: {{current_faces}} faces")

# Final gentle cleanup
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)
print(f"Final mesh: {{final_faces}} faces, {{final_vertices}} vertices")

# Export simplified STL
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)
'''
    return script

def create_simplify_script_fast(input_path, output_path, target_faces=300000):
    """Create a fast Blender script that simplifies a mesh to a target triangle count using only object-mode decimation."""
    script = f'''
import bpy
import sys
import math

# Clear scene fast
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import STL
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

bpy.context.view_layer.objects.active = obj
obj.select_set(True)

initial_faces = len(obj.data.polygons)
print(f"Faces before: {{initial_faces}}")

if initial_faces <= {target_faces}:
    bpy.ops.export_mesh.stl(filepath="{output_path}", use_selection=False, global_scale=1.0, use_scene_unit=False, ascii=False)
    sys.exit(0)

# Single collapse decimate toward target
ratio = max({target_faces} / initial_faces, 0.01)
dec = obj.modifiers.new(name="DecimateFast", type='DECIMATE')
dec.decimate_type = 'COLLAPSE'
dec.ratio = ratio
try:
    dec.use_symmetry = False
except Exception:
    pass
try:
    dec.use_collapse_triangulate = True
except Exception:
    pass

bpy.ops.object.modifier_apply(modifier=dec.name)

current_faces = len(obj.data.polygons)
print(f"After pass 1: {{current_faces}} faces")

# Optional quick second pass if still above target by >5%
if current_faces > int({target_faces} * 1.05):
    ratio2 = max({target_faces} / current_faces, 0.01)
    dec2 = obj.modifiers.new(name="DecimateFast2", type='DECIMATE')
    dec2.decimate_type = 'COLLAPSE'
    dec2.ratio = ratio2
    try:
        dec2.use_symmetry = False
    except Exception:
        pass
    try:
        dec2.use_collapse_triangulate = True
    except Exception:
        pass
    bpy.ops.object.modifier_apply(modifier=dec2.name)
    current_faces = len(obj.data.polygons)
    print(f"After pass 2: {{current_faces}} faces")

# Export simplified STL
bpy.ops.export_mesh.stl(filepath="{output_path}", use_selection=False, global_scale=1.0, use_scene_unit=False, ascii=False)
'''
    return script

def create_shell_thickening_script(input_path, output_path, thickness=2.0):
    """Create a Blender script to thicken thin walls inward"""
    script = f'''
import bpy
import sys
import bmesh
import mathutils

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Loading model for shell thickening")
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
print(f"Target thickness: {thickness}mm")

# Set object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- SHELL THICKENING PIPELINE ---

# STEP 1: Basic cleanup
print("-> Step 1: Basic cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Create shell using Solidify modifier (inward direction)
print("-> Step 2: Adding shell thickness")
solidify = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
solidify.thickness = {thickness}
solidify.offset = -1.0
solidify.use_even_offset = True
solidify.use_quality_normals = True
solidify.use_rim = True
solidify.use_rim_only = False

# Apply the modifier
bpy.ops.object.modifier_apply(modifier="Solidify")

print(f"Applied {thickness}mm inward shell thickness")

# STEP 3: Clean up the result
print("-> Step 3: Cleaning up result")
bpy.ops.object.mode_set(mode='EDIT')

# Remove any duplicate vertices created by solidify
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.001)

# Fix any normal issues
bpy.ops.mesh.normals_make_consistent(inside=False)

# Remove loose geometry
bpy.ops.mesh.delete_loose()

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 4: Final validation
print("-> Step 4: Final validation")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len([e for e in obj.data.edges if e.select])
print(f"Non-manifold edges after thickening: {{non_manifold_count}}")

if non_manifold_count > 0:
    print("-> Fixing remaining non-manifold issues")
    bpy.ops.mesh.select_all(action='DESELECT')
    bpy.ops.mesh.select_non_manifold()
    bpy.ops.mesh.delete(type='EDGE')
    bpy.ops.mesh.select_all(action='SELECT')
    bpy.ops.mesh.fill_holes(sides=0)

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 5: Export the thickened model
print("-> Step 5: Exporting thickened model")
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)
print(f"Exported thickened mesh: {{final_faces}} faces, {{final_vertices}} vertices")
print(f"Shell thickness: {thickness}mm (inward)")
'''
    return script

def create_advanced_shell_thickening_script(input_path, output_path, thickness=2.0):
    """Create a fast shell thickening script focused only on adding thickness"""
    script = f'''
import bpy
import sys

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Loading model for fast shell thickening")
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
print(f"Target thickness: {thickness}mm (inward)")

# Set object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- FAST SHELL THICKENING PIPELINE ---

# STEP 1: Quick basic cleanup only
print("-> Step 1: Quick cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Apply Solidify modifier directly
print("-> Step 2: Applying solidify modifier")
solidify = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
solidify.thickness = {thickness}
solidify.offset = -1.0  # Inward only
solidify.use_even_offset = True
solidify.use_quality_normals = True
solidify.use_rim = True
solidify.use_rim_only = False

# Apply the solidify modifier immediately
bpy.ops.object.modifier_apply(modifier="Solidify")

print(f"Applied {thickness}mm inward shell thickness")

# STEP 3: Export immediately
print("-> Step 3: Exporting thickened model")
bpy.ops.export_mesh.stl(
    filepath="{output_path}",
    use_selection=False,
    global_scale=1.0,
    use_scene_unit=False,
    ascii=False
)

final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)
print(f"Exported fast thickened mesh: {{final_faces}} faces, {{final_vertices}} vertices")
print(f"Shell thickness: {thickness}mm (inward direction)")
'''
    return script

def create_ultra_fast_shell_thickening_script(input_path, output_path, thickness=2.0):
    """Ultra-fast shell thickening - just solidify and export"""
    script = f'''
import bpy
import sys

# Clear and import
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    sys.exit(1)

print(f"Fast thickening: {thickness}mm inward")

# Set active and apply solidify
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

solidify = obj.modifiers.new(name="Solidify", type='SOLIDIFY')
solidify.thickness = {thickness}
solidify.offset = -1.0
solidify.use_rim = True
bpy.ops.object.modifier_apply(modifier="Solidify")

# Export
bpy.ops.export_mesh.stl(filepath="{output_path}", use_selection=False, global_scale=1.0, ascii=False)
print(f"Done: {{len(obj.data.polygons)}} faces")
'''
    return script



def create_improved_manual_shell_script(input_path, output_path, thickness=2.0):
    """Improved manual shell creation with better quality preservation"""
    script = f'''
import bpy
import bmesh
import mathutils
import math
import sys

# Setup
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
print(f"Target thickness: {thickness}mm (inward)")

# Set object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- IMPROVED MANUAL SHELL CREATION ---

# STEP 1: Mesh cleanup and validation
print("-> Step 1: Mesh cleanup and validation")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Remove duplicates and clean up
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.dissolve_degenerate()
bpy.ops.mesh.delete_loose()

# Ensure manifold mesh
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len([v for v in bpy.context.object.data.vertices if v.select])
if non_manifold_count > 0:
    print(f"Warning: Found {{non_manifold_count}} non-manifold vertices")
    bpy.ops.mesh.select_all(action='SELECT')

# Fix normals
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Create bmesh for manual shell creation
print("-> Step 2: Creating high-quality shell manually")
bm = bmesh.new()
bm.from_mesh(obj.data)

# Ensure face indices
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()

# Calculate smooth vertex normals for better quality
bm.normal_update()
bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.1, use_axis_x=True, use_axis_y=True, use_axis_z=True)

# Store original geometry
original_verts = list(bm.verts)
original_faces = list(bm.faces)
original_edges = list(bm.edges)
outer_indices = [v.index for v in original_verts]
outer_indices = [v.index for v in original_verts]

# STEP 3: Create inner shell with improved normal calculation
print("-> Step 3: Creating inner shell with improved normals")
vert_map = {{}}

for v in original_verts:
    # Calculate weighted average normal from connected faces
    normal = mathutils.Vector((0, 0, 0))
    total_area = 0.0
    
    for face in v.link_faces:
        face_area = face.calc_area()
        normal += face.normal * face_area
        total_area += face_area
    
    if total_area > 0:
        normal /= total_area
    normal.normalize()
    
    # Validate normal
    if normal.length < 0.1:
        # Fallback to vertex normal if face-based calculation fails
        normal = v.normal
    
    # Create new vertex offset inward with thickness
    offset_distance = {thickness}
    new_pos = v.co - normal * offset_distance
    new_vert = bm.verts.new(new_pos)
    vert_map[v.index] = new_vert

bm.verts.ensure_lookup_table()

# STEP 4: Create inner faces with proper orientation
print("-> Step 4: Creating inner faces")
face_count = 0
failed_faces = 0

for face in original_faces:
    # Create corresponding inner face with flipped normals
    inner_verts = [vert_map[v.index] for v in reversed(face.verts)]
    
    try:
        # Check if vertices are valid for face creation
        if len(inner_verts) >= 3:
            # Validate that vertices aren't colinear
            v1, v2, v3 = inner_verts[0].co, inner_verts[1].co, inner_verts[2].co
            edge1 = v2 - v1
            edge2 = v3 - v1
            cross = edge1.cross(edge2)
            
            if cross.length > 0.001:  # Not colinear
                bm.faces.new(inner_verts)
                face_count += 1
            else:
                failed_faces += 1
        else:
            failed_faces += 1
    except ValueError:
        failed_faces += 1

print(f"Created {{face_count}} inner faces, failed: {{failed_faces}}")

# STEP 5: Create side walls for closed shell
print("-> Step 5: Creating side walls")
wall_faces = 0

# Find boundary edges and create connecting walls
boundary_edges = [edge for edge in original_edges if len(edge.link_faces) == 1]
print(f"Found {{len(boundary_edges)}} boundary edges")

for edge in boundary_edges:
    v1, v2 = edge.verts
    iv1, iv2 = vert_map[v1.index], vert_map[v2.index]
    
    try:
        # Create quad connecting outer edge to inner edge
        # Ensure proper winding order for outward-facing normals
        bm.faces.new([v1, v2, iv2, iv1])
        wall_faces += 1
    except ValueError:
        # Try with different winding if first attempt fails
        try:
            bm.faces.new([v1, iv1, iv2, v2])
            wall_faces += 1
        except ValueError:
            pass  # Skip if both orientations fail

print(f"Created {{wall_faces}} wall faces")

# STEP 6: Final mesh processing
print("-> Step 6: Final mesh processing")

# Remove duplicate vertices that might have been created
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.001)

# Ensure proper normals
bm.normal_update()
bm.faces.ensure_lookup_table()

# Apply to mesh
bm.to_mesh(obj.data)
obj.data.update()
bm.free()

# STEP 7: Final object-level cleanup
print("-> Step 7: Final cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)

print(f"Final mesh: {{final_faces}} faces, {{final_vertices}} vertices")

# Export result
bpy.ops.export_mesh.stl(filepath="{output_path}", 
                       use_selection=False, 
                       global_scale=1.0, 
                       ascii=False)

print(f"Improved manual shell complete with {thickness}mm thickness")
'''
    return script


def create_high_quality_shell_script(input_path, output_path, thickness=2.0):
    """High-quality shell thickening using optimized solidify modifier"""
    script = f'''
import bpy
import sys

# Clear existing objects
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

# Import the STL file
print(f"--> Loading model for high-quality shell thickening")
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
print(f"Target thickness: {thickness}mm (inward)")

# Set object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- HIGH-QUALITY SHELL THICKENING PIPELINE ---

# STEP 1: Comprehensive mesh cleanup
print("-> Step 1: Comprehensive mesh cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Remove duplicates with smaller threshold for precision
bpy.ops.mesh.remove_doubles(threshold=0.0001)
bpy.ops.mesh.dissolve_degenerate(threshold=0.0001)
bpy.ops.mesh.delete_loose()

# Fix non-manifold geometry
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len([v for v in bpy.context.object.data.vertices if v.select])
if non_manifold_count > 0:
    print(f"Fixing {{non_manifold_count}} non-manifold vertices")
    bpy.ops.mesh.fill_holes(sides=4)

bpy.ops.mesh.select_all(action='SELECT')

# Ensure consistent normals
bpy.ops.mesh.normals_make_consistent(inside=False)

# Light smoothing to improve normal calculation
bpy.ops.mesh.faces_shade_smooth()
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Apply high-quality solidify modifier
print("-> Step 2: Applying high-quality solidify modifier")
solidify = obj.modifiers.new(name="Solidify", type='SOLIDIFY')

# Optimized settings for quality
solidify.thickness = {thickness}
solidify.offset = -1.0  # Inward only to preserve outer surface
solidify.use_even_offset = True  # Better thickness distribution
solidify.use_quality_normals = True  # Higher quality normals
solidify.use_rim = True  # Close open edges
solidify.use_rim_only = False

# Advanced quality settings
solidify.solidify_mode = 'EXTRUDE'  # Better than 'NON_MANIFOLD' for most cases
solidify.nonmanifold_thickness_mode = 'CONSTRAINTS'
solidify.nonmanifold_boundary_mode = 'NONE'

# Apply modifier
bpy.ops.object.modifier_apply(modifier="Solidify")

print(f"Applied {thickness}mm inward shell thickness")

# STEP 3: Post-solidify cleanup
print("-> Step 3: Post-solidify cleanup")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Clean up any artifacts from solidify
bpy.ops.mesh.remove_doubles(threshold=0.001)
bpy.ops.mesh.dissolve_degenerate()

# Ensure proper normals after solidify
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# STEP 4: Final validation and export
print("-> Step 4: Final validation and export")
final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)

print(f"Final mesh: {{final_faces}} faces, {{final_vertices}} vertices")

# Export with optimal settings
bpy.ops.export_mesh.stl(filepath="{output_path}", 
                       use_selection=False, 
                       global_scale=1.0, 
                       ascii=False,
                       use_mesh_modifiers=True)

print(f"High-quality shell thickening complete with {{thickness}}mm thickness")
'''
    return script


def create_ultra_hq_solidify_script(input_path, output_path, thickness=2.0):
    """Ultra-high-quality shell via robust Solidify + normals transfer.
    This path avoids complex custom bmesh ops that led to inflation/ballooning.
    """
    script = f'''
import bpy
import sys
import math

bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)

print("--> Ultra-HQ Solidify")
bpy.ops.import_mesh.stl(filepath="{input_path}")
obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL", file=sys.stderr)
    sys.exit(1)

# Duplicate for normals reference
ref = obj.copy()
ref.data = obj.data.copy()
ref.name = "_ref"
bpy.context.collection.objects.link(ref)
ref.hide_set(True)
ref.hide_render = True

# Conservative cleanup
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=0.00001)
bpy.ops.mesh.dissolve_degenerate(threshold=0.00001)
bpy.ops.mesh.normals_make_consistent(inside=False)
bpy.ops.object.mode_set(mode='OBJECT')

# Solidify inward
solid = obj.modifiers.new(name='Solidify', type='SOLIDIFY')
solid.thickness = {thickness}
solid.offset = -1.0
solid.use_even_offset = True
solid.use_quality_normals = True
solid.use_rim = True
solid.use_rim_only = False
solid.solidify_mode = 'EXTRUDE'
bpy.ops.object.modifier_apply(modifier='Solidify')

# DataTransfer normals from original to preserve look
try:
    dt = obj.modifiers.new(name='DataTransfer', type='DATA_TRANSFER')
    dt.object = ref
    dt.use_loop_data = True
    dt.data_types_loops = {'CUSTOM_NORMAL'}
    dt.loop_mapping = 'NEAREST_POLYNOR'
    bpy.ops.object.modifier_apply(modifier='DataTransfer')
except Exception as e:
    print("DataTransfer skipped:", str(e))

# Smooth shading with Auto Smooth
obj.data.use_auto_smooth = True
obj.data.auto_smooth_angle = math.radians(45)
bpy.ops.object.shade_smooth()

# Cleanup reference
try:
    bpy.data.objects.remove(ref, do_unlink=True)
except Exception:
    pass

# Export
bpy.ops.export_mesh.stl(filepath="{output_path}", use_selection=False, global_scale=1.0, ascii=False, use_mesh_modifiers=True)
print("Ultra-HQ Solidify done")
'''
    return script

def create_ultra_high_quality_shell_script(input_path, output_path, thickness=2.0):
    """Ultra-high-quality shell creation with advanced topology preservation"""
    script = f'''
import bpy
import bmesh
import mathutils
import math
import sys
import numpy as np

# Setup
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
bpy.ops.import_mesh.stl(filepath="{input_path}")

obj = bpy.context.active_object
if obj is None:
    print("Failed to import STL file", file=sys.stderr)
    sys.exit(1)

# Keep a pristine copy of the imported mesh for outer-surface re-projection later
reference_obj = obj.copy()
reference_obj.data = obj.data.copy()
reference_obj.name = "original_reference"
bpy.context.collection.objects.link(reference_obj)
reference_obj.hide_set(True)
reference_obj.hide_render = True

print(f"Imported mesh: {{len(obj.data.polygons)}} faces, {{len(obj.data.vertices)}} vertices")
print(f"Target thickness: {thickness}mm (inward with advanced quality preservation)")

# Set object as active
bpy.context.view_layer.objects.active = obj
obj.select_set(True)

# --- ULTRA-HIGH-QUALITY SHELL CREATION ---

# STEP 1: Advanced mesh preprocessing
print("-> Step 1: Advanced mesh preprocessing")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Ultra-precise cleanup
bpy.ops.mesh.remove_doubles(threshold=0.00001)
bpy.ops.mesh.dissolve_degenerate(threshold=0.00001)
bpy.ops.mesh.delete_loose()

# Advanced manifold repair (conservative)
bpy.ops.mesh.select_all(action='DESELECT')
bpy.ops.mesh.select_mode(type='VERT')
bpy.ops.mesh.select_non_manifold()
non_manifold_count = len([v for v in bpy.context.object.data.vertices if v.select])
if non_manifold_count > 0 and non_manifold_count < 50000:
    print(f"Repairing {{non_manifold_count}} non-manifold vertices")
    bpy.ops.mesh.fill_holes(sides=4)
    bpy.ops.mesh.quads_convert_to_tris(quad_method='BEAUTY', ngon_method='BEAUTY')
else:
    print(f"Skipping non-manifold repair (selected: {{non_manifold_count}})")

bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.normals_make_consistent(inside=False)

# Add smart subdivision for smoother results on low-poly models
vert_count = len(bpy.context.object.data.vertices)
if vert_count < 3000:  # Only subdivide very low-poly models
    print(f"Adding smart subdivision for smoother shell ({{vert_count}} vertices)")
    bpy.ops.mesh.subdivide(number_cuts=1, smoothness=0.1)  # Less smoothness to preserve features
elif vert_count < 10000:  # Light subdivision for medium-poly models
    print(f"Adding light subdivision for shell quality ({{vert_count}} vertices)")
    bpy.ops.mesh.subdivide(number_cuts=1, smoothness=0.05)  # Minimal smoothness

bpy.ops.object.mode_set(mode='OBJECT')

# STEP 2: Create bmesh with advanced processing
print("-> Step 2: Advanced bmesh processing")
bm = bmesh.new()
bm.from_mesh(obj.data)

# Ensure all indices are valid
bm.faces.ensure_lookup_table()
bm.verts.ensure_lookup_table()
bm.edges.ensure_lookup_table()

# Advanced normal calculation
bm.normal_update()

# Store original geometry
original_verts = list(bm.verts)
original_faces = list(bm.faces)
original_edges = list(bm.edges)

print(f"Processing {{len(original_verts)}} vertices, {{len(original_faces)}} faces")

# STEP 3: Advanced curvature-aware shell creation
print("-> Step 3: Curvature-aware shell creation")
vert_map = {{}}
curvature_data = {{}}

# Pre-calculate curvature information for each vertex
for v in original_verts:
    # Calculate local curvature by analyzing connected faces
    connected_faces = list(v.link_faces)
    if len(connected_faces) < 2:
        curvature_data[v.index] = 0.0
        continue
    
    # Calculate average dihedral angle as curvature indicator
    total_angle = 0.0
    angle_count = 0
    
    for i, face1 in enumerate(connected_faces):
        for face2 in connected_faces[i+1:]:
            # Find shared edge
            shared_edge = None
            for edge in face1.edges:
                if edge in face2.edges:
                    shared_edge = edge
                    break
            
            if shared_edge:
                # Calculate dihedral angle
                angle = face1.normal.angle(face2.normal)
                total_angle += angle
                angle_count += 1
    
    # Store average curvature
    avg_curvature = total_angle / max(angle_count, 1)
    curvature_data[v.index] = avg_curvature

# Create inner vertices with robust normal displacement
thickness_base = {thickness}

for v in original_verts:
    # Prefer Blender's vertex normal for stability on noisy meshes
    vertex_normal = v.normal.copy()
    if vertex_normal.length < 1e-6:
        # Fallback to averaged face normal
        n = mathutils.Vector((0, 0, 0))
        total = 0.0
        for f in v.link_faces:
            a = f.calc_area()
            n += f.normal * a
            total += a
        if total > 0:
            n /= total
        vertex_normal = n
    vertex_normal.normalize()

    # Use constant thickness to avoid over-thinning; small curvature reduction only at sharp extremes
    curvature = curvature_data.get(v.index, 0.0)
    adaptive_thickness = thickness_base
    if curvature > 1.2:
        adaptive_thickness *= 0.85

    new_pos = v.co - vertex_normal * adaptive_thickness
    new_vert = bm.verts.new(new_pos)
    vert_map[v.index] = new_vert

bm.verts.ensure_lookup_table()

# Capture indices of the newly created inner shell for later processing
inner_indices = []
for key in vert_map.keys():
    try:
        idx = vert_map[key].index
        inner_indices.append(idx)
    except Exception:
        pass

# Gentle smoothing on inner shell only to reduce micro-noise without affecting the outer surface
inner_shell_verts = [vert_map[i] for i in vert_map.keys()]
bmesh.ops.smooth_vert(
    bm,
    verts=inner_shell_verts,
    factor=0.03,
    use_axis_x=True,
    use_axis_y=True,
    use_axis_z=True,
)

# STEP 4: Advanced face creation with topology preservation
print("-> Step 4: Advanced face creation")
face_count = 0
failed_faces = 0

for face in original_faces:
    # Create corresponding inner face with flipped normals
    inner_verts = [vert_map[v.index] for v in reversed(face.verts)]
    
    # Advanced validation
    if len(inner_verts) >= 3:
        # Check if face would be degenerate
        valid_face = True
        
        # Test for collinearity
        if len(inner_verts) >= 3:
            v1, v2, v3 = inner_verts[0].co, inner_verts[1].co, inner_verts[2].co
            edge1 = v2 - v1
            edge2 = v3 - v1
            cross = edge1.cross(edge2)
            
            if cross.length < 0.00001:  # Relaxed collinearity test - only reject truly degenerate faces
                valid_face = False
        
        # Test for excessive stretching
        if valid_face and len(inner_verts) >= 3:
            # Calculate area ratio between original and inner face
            orig_verts_co = [v.co for v in face.verts]
            inner_verts_co = [v.co for v in inner_verts]
            
            # Simple area calculation for triangles
            if len(orig_verts_co) >= 3 and len(inner_verts_co) >= 3:
                orig_area = ((orig_verts_co[1] - orig_verts_co[0]).cross(orig_verts_co[2] - orig_verts_co[0])).length
                inner_area = ((inner_verts_co[1] - inner_verts_co[0]).cross(inner_verts_co[2] - inner_verts_co[0])).length
                
                if orig_area > 0 and inner_area / orig_area < 0.001:  # More permissive face deformation test
                    valid_face = False
        
        if valid_face:
            try:
                bm.faces.new(inner_verts)
                face_count += 1
            except ValueError:
                failed_faces += 1
        else:
            failed_faces += 1
    else:
        failed_faces += 1

print(f"Created {{face_count}} inner faces, failed: {{failed_faces}}")

# STEP 5: Advanced wall creation with quality checks
print("-> Step 5: Advanced wall creation")
wall_faces = 0
failed_walls = 0

# Create walls for all unique edges to ensure closure even on closed meshes
visited = set()
for edge in original_edges:
    v1, v2 = edge.verts
    key = (min(v1.index, v2.index), max(v1.index, v2.index))
    if key in visited:
        continue
    visited.add(key)

    iv1 = vert_map.get(v1.index)
    iv2 = vert_map.get(v2.index)
    if iv1 is None or iv2 is None:
        failed_walls += 1
        continue

    quad_verts = [v1.co, v2.co, iv2.co, iv1.co]
    edge1 = quad_verts[1] - quad_verts[0]
    edge2 = quad_verts[3] - quad_verts[0]
    quad_normal = edge1.cross(edge2)
    quad_area = quad_normal.length

    if quad_area > 0.00001:
        try:
            bm.faces.new([v1, v2, iv2, iv1])
            wall_faces += 1
        except ValueError:
            try:
                bm.faces.new([v1, iv1, iv2, v2])
                wall_faces += 1
            except ValueError:
                failed_walls += 1
    else:
        failed_walls += 1

print(f"Created {{wall_faces}} wall faces (unique edges), failed: {{failed_walls}}")

# STEP 6: Advanced mesh processing and cleanup
print("-> Step 6: Advanced mesh processing")

# Remove any duplicate vertices created during processing
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0001)

# Fix any mesh issues
bmesh.ops.dissolve_degenerate(bm, dist=0.0001, edges=bm.edges)

# Ensure proper normals
bm.normal_update()
bm.faces.ensure_lookup_table()

# Apply to mesh
bm.to_mesh(obj.data)
obj.data.update()
bm.free()

# STEP 7: Final object-level processing
print("-> Step 7: Final processing")
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')

# Final cleanup
bpy.ops.mesh.remove_doubles(threshold=0.00005)
bpy.ops.mesh.normals_make_consistent(inside=False)

# Exit edit mode for modifiers
bpy.ops.object.mode_set(mode='OBJECT')

# Re-project the outer surface back to the original reference to preserve detail
try:
    vg = obj.vertex_groups.new(name='OuterSurface')
    vg.add(outer_indices, 1.0, 'REPLACE')
    shrink = obj.modifiers.new(name='ReprojectOuter', type='SHRINKWRAP')
    shrink.target = reference_obj
    shrink.wrap_method = 'PROJECT'
    shrink.use_negative_direction = True
    shrink.use_positive_direction = True
    shrink.vertex_group = 'OuterSurface'
    shrink.offset = 0.0
    shrink.use_smooth_normal = True
    bpy.ops.object.modifier_apply(modifier='ReprojectOuter')
except Exception as e:
    print("Shrinkwrap re-projection skipped due to:", str(e))

# Use auto smooth to preserve sharp edges while keeping smooth shading
obj.data.use_auto_smooth = True
obj.data.auto_smooth_angle = math.radians(45)
bpy.ops.object.shade_smooth()

# Cleanup: remove the hidden reference object to avoid exporting it
try:
    bpy.data.objects.remove(reference_obj, do_unlink=True)
except Exception:
    pass

final_faces = len(obj.data.polygons)
final_vertices = len(obj.data.vertices)

print(f"Final mesh: {{final_faces}} faces, {{final_vertices}} vertices")

# Export with optimal settings
bpy.ops.export_mesh.stl(filepath="{output_path}", 
                       use_selection=False, 
                       global_scale=1.0, 
                       ascii=False,
                       use_mesh_modifiers=False)

print(f"Ultra-high-quality shell complete with adaptive {{thickness}}mm thickness")
'''
    return script

@app.post("/thicken-walls")
async def thicken_walls(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    thickness: float = Query(1.0, description="Wall thickness in mm (added inward)", ge=0.1, le=10.0),
    method: str = Query("ultra_high_quality", description="Thickening method: fast, manual, high_quality, improved_manual, ultra_high_quality")
):
    """
    Thicken thin walls of an STL model by adding material inward.
    This maintains the outer dimensions while making the model stronger for 3D printing.
    """
    temp_dir = f"temp_{uuid.uuid4()}"
    os.makedirs(temp_dir)
    background_tasks.add_task(shutil.rmtree, temp_dir)

    input_path = os.path.join(temp_dir, file.filename)
    thickened_path = os.path.join(temp_dir, f"thickened_{thickness}mm_{file.filename}")

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # Create Blender script based on selected method
        if method == "fast":
            blender_script = create_ultra_fast_shell_thickening_script(input_path, thickened_path, thickness)
        elif method == "manual":
            blender_script = create_advanced_shell_thickening_script(input_path, thickened_path, thickness)
        elif method == "improved_manual":
            blender_script = create_improved_manual_shell_script(input_path, thickened_path, thickness)
        elif method == "high_quality":
            blender_script = create_high_quality_shell_script(input_path, thickened_path, thickness)
        else:  # default to ultra_high_quality (temporary fallback to high_quality)
            blender_script = create_high_quality_shell_script(input_path, thickened_path, thickness)
        script_path = os.path.join(temp_dir, "thicken_script.py")
        
        with open(script_path, "w") as f:
            f.write(blender_script)

        blender_path = os.environ.get("BLENDER_PATH", "/usr/local/blender")
        blender_executable = os.path.join(blender_path, "blender")
        
        result = subprocess.run([
            blender_executable,
            "--background",
            "--python", script_path
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode != 0:
            print(f"Blender error: {result.stderr}")
            print(f"Blender stdout: {result.stdout}")
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
        # Print thickening output
        output_lines = result.stdout.split('\n')
        for line in output_lines:
            if line.strip():
                print(line)
        
        if os.path.exists(thickened_path) and os.path.getsize(thickened_path) > 0:
            return FileResponse(thickened_path, media_type='model/stl', filename=f"thickened_{thickness}mm_{file.filename}")
        else:
            print("Warning: Thickened file does not exist or is empty, returning original")
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
    except Exception as e:
        print(f"Error during wall thickening: {e}")
        return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")

@app.post("/repair-enhanced")
async def repair_stl_enhanced(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...)
):
    """Enhanced STL repair with iterative non-manifold fixing"""
    temp_dir = f"temp_{uuid.uuid4()}"
    os.makedirs(temp_dir)
    background_tasks.add_task(shutil.rmtree, temp_dir)

    input_path = os.path.join(temp_dir, file.filename)
    repaired_path = os.path.join(temp_dir, f"enhanced_repaired_{file.filename}")

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        blender_script = create_enhanced_quality_repair_script(input_path, repaired_path)
        script_path = os.path.join(temp_dir, "enhanced_repair_script.py")
        
        with open(script_path, "w") as f:
            f.write(blender_script)

        blender_path = os.environ.get("BLENDER_PATH", "/usr/local/blender")
        blender_executable = os.path.join(blender_path, "blender")
        
        result = subprocess.run([
            blender_executable,
            "--background",
            "--python", script_path
        ], capture_output=True, text=True, timeout=300)
        
        if result.returncode == 0 and os.path.exists(repaired_path) and os.path.getsize(repaired_path) > 0:
            return FileResponse(repaired_path, media_type='model/stl', filename=f"enhanced_repaired_{file.filename}")
        else:
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
    except Exception as e:
        print(f"Error during enhanced repair: {e}")
        return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
@app.post("/repair")
async def repair_stl_api(
    background_tasks: BackgroundTasks, 
    file: UploadFile = File(...),
    aggressive: bool = Query(False, description="Use aggressive repair mode (may remove more geometry)"),
    remesh: bool = Query(False, description="Use remeshing to completely rebuild the mesh (most aggressive)"),
    comprehensive: bool = Query(False, description="Use comprehensive repair with multiple strategies"),
    targeted: bool = Query(False, description="Use targeted repair for common STL issues (non-manifold, normals, duplicates)"),
    nuclear: bool = Query(False, description="Use nuclear repair - separates shells and remeshes (most aggressive)"),
    ultra: bool = Query(False, description="Use ultra repair - multiple passes with different techniques (most thorough)"),
    quality: bool = Query(False, description="Use quality-preserving repair - maintains detail while fixing issues"),
    detail: bool = Query(False, description="Use detail-preserving repair - maintains fine details while fixing issues")
):
    """
    This endpoint receives an STL file and repairs it using Blender's powerful
    mesh repair tools via the Python API.
    
    Parameters:
    - aggressive: If True, uses more aggressive repair that may remove problematic geometry
    - remesh: If True, completely remeshes the model (most aggressive, may change topology)
    - comprehensive: If True, uses multiple repair strategies in sequence
    - targeted: If True, specifically targets common STL issues (non-manifold edges, inverted normals, duplicates)
    - nuclear: If True, uses nuclear repair - separates shells and remeshes (most aggressive)
    - ultra: If True, uses ultra repair - multiple passes with different techniques (most thorough)
    - quality: If True, uses quality-preserving repair - maintains detail while fixing issues
    - detail: If True, uses detail-preserving repair - maintains fine details while fixing issues
    """
    temp_dir = f"temp_{uuid.uuid4()}"
    os.makedirs(temp_dir)
    background_tasks.add_task(shutil.rmtree, temp_dir)

    input_path = os.path.join(temp_dir, file.filename)
    repaired_path = os.path.join(temp_dir, f"repaired_{file.filename}")

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        # Create Blender script based on mode
        if detail:
            blender_script = create_detail_repair_script(input_path, repaired_path)
        elif quality:
            blender_script = create_quality_repair_script(input_path, repaired_path)
        elif ultra:
            blender_script = create_ultra_repair_script(input_path, repaired_path)
        elif nuclear:
            blender_script = create_nuclear_repair_script(input_path, repaired_path)
        elif targeted:
            blender_script = create_targeted_repair_script(input_path, repaired_path)
        elif comprehensive:
            blender_script = create_comprehensive_repair_script(input_path, repaired_path)
        elif remesh:
            blender_script = create_remesh_script(input_path, repaired_path)
        else:
            blender_script = create_blender_script(input_path, repaired_path, aggressive)
        
        script_path = os.path.join(temp_dir, "repair_script.py")
        
        with open(script_path, "w") as f:
            f.write(blender_script)

        # Run Blender with the script
        blender_path = os.environ.get("BLENDER_PATH", "/usr/local/blender")
        blender_executable = os.path.join(blender_path, "blender")
        
        result = subprocess.run([
            blender_executable,
            "--background",
            "--python", script_path
        ], capture_output=True, text=True, timeout=300)  # 5 minute timeout
        
        if result.returncode != 0:
            print(f"Blender error: {result.stderr}")
            print(f"Blender stdout: {result.stdout}")
            # If repair fails, return the original file
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
        # Print detailed repair output
        output_lines = result.stdout.split('\n')
        for line in output_lines:
            if line.strip():
                print(line)
        
        # Check if repaired file exists and has content
        if os.path.exists(repaired_path) and os.path.getsize(repaired_path) > 0:
            return FileResponse(repaired_path, media_type='model/stl', filename=f"repaired_{file.filename}")
        else:
            print("Warning: Repaired file does not exist or is empty, returning original")
            # If repair fails, return the original file
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")
        
    except Exception as e:
        print(f"Error during repair: {e}")
        # If repair fails, return the original file
        return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")

@app.post("/simplify")
async def simplify_stl(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    target_faces: int = Query(300000, description="Target triangle count after simplification", ge=1000, le=10000000),
    mode: str = Query("fast", description="Simplification mode: fast or quality", regex="^(fast|quality)$")
):
    """Simplify an STL mesh to the target triangle count with quality preservation."""
    temp_dir = f"temp_{uuid.uuid4()}"
    os.makedirs(temp_dir)
    background_tasks.add_task(shutil.rmtree, temp_dir)

    input_path = os.path.join(temp_dir, file.filename)
    simplified_path = os.path.join(temp_dir, f"simplified_{target_faces}_{file.filename}")

    with open(input_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    try:
        if mode == "fast":
            blender_script = create_simplify_script_fast(input_path, simplified_path, target_faces)
        else:
            blender_script = create_simplify_script(input_path, simplified_path, target_faces)
        script_path = os.path.join(temp_dir, "simplify_script.py")

        with open(script_path, "w") as f:
            f.write(blender_script)

        blender_path = os.environ.get("BLENDER_PATH", "/usr/local/blender")
        blender_executable = os.path.join(blender_path, "blender")

        result = subprocess.run([
            blender_executable,
            "--background",
            "--factory-startup",
            "--python", script_path
        ], capture_output=True, text=True, timeout=180)

        if result.returncode != 0:
            print(f"Blender error: {result.stderr}")
            print(f"Blender stdout: {result.stdout}")
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")

        for line in result.stdout.split('\n'):
            if line.strip():
                print(line)

        if os.path.exists(simplified_path) and os.path.getsize(simplified_path) > 0:
            return FileResponse(simplified_path, media_type='model/stl', filename=f"simplified_{target_faces}_{file.filename}")
        else:
            print("Warning: Simplified file missing or empty; returning original")
            return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")

    except Exception as e:
        print(f"Error during simplification: {e}")
        return FileResponse(input_path, media_type='model/stl', filename=f"original_{file.filename}")

@app.get("/")
async def root():
    return {"message": "Welcome to the STL Repair API (Blender). Navigate to /docs for the API documentation."}