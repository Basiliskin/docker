FROM python:3.11-slim-bookworm

RUN pip install --no-cache-dir "trimesh[easy]" numpy opencv-python-headless

COPY depth_to_stl.py /usr/local/bin/depth_to_stl
RUN chmod +x /usr/local/bin/depth_to_stl

WORKDIR /data
ENTRYPOINT ["depth_to_stl"]
