FROM python:3.11-slim-bookworm

# CPU-only torch keeps the image far smaller (no CUDA); install it first from the
# pytorch cpu index so transformers won't pull a heavier GPU build.
RUN pip install --no-cache-dir --index-url https://download.pytorch.org/whl/cpu torch
RUN pip install --no-cache-dir transformers pillow numpy

COPY image_to_depth.py /usr/local/bin/image_to_depth
RUN chmod +x /usr/local/bin/image_to_depth

# Bake the default (small) model into the image so runtime is offline-capable.
RUN python -c "from transformers import pipeline; pipeline('depth-estimation', model='depth-anything/Depth-Anything-V2-Small-hf')"

WORKDIR /data
ENTRYPOINT ["image_to_depth"]
