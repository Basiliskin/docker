FROM python:3.11-slim-bookworm

RUN pip install --no-cache-dir trimesh manifold3d numpy scipy

COPY stl_hollow.py /usr/local/bin/stl_hollow
RUN chmod +x /usr/local/bin/stl_hollow

WORKDIR /data
ENTRYPOINT ["stl_hollow"]
