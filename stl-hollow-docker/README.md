# Rebuild
docker build -t stl-hollow .

# Run (thickness in model units; must be < half the model size)
docker run --rm -v "$(pwd)/data:/data" stl-hollow \
  /data/takca-01_fixed.stl /data/takca-01_hollow.stl -t 0.2 -r

# Verify install
docker run --rm --entrypoint python stl-hollow -c "import trimesh, manifold3d; print('OK')"
