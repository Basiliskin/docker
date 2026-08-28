FROM --platform=linux/amd64 ubuntu:20.04

# Prevent interactive prompts during package installation
ENV DEBIAN_FRONTEND=noninteractive

# Install system dependencies and Blender
RUN apt-get update && apt-get install -y \
    wget \
    python3 \
    python3-pip \
    python3-dev \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libxi6 \
    libxrandr2 \
    libxss1 \
    libxtst6 \
    libx11-xcb1 \
    libxcb-dri3-0 \
    libdrm2 \
    libgbm1 \
    libasound2 \
    libpulse0 \
    libxcursor1 \
    libxinerama1 \
    libxfixes3 \
    libxdamage1 \
    libxcomposite1 \
    libxkbcommon0 \
    libxkbcommon-x11-0 \
    libxcb-keysyms1 \
    libxcb-image0 \
    libxcb-shm0 \
    libxcb-icccm4 \
    libxcb-sync1 \
    libxcb-render-util0 \
    libxcb-randr0 \
    libxcb-shape0 \
    libxcb-xfixes0 \
    libxcb-xinerama0 \
    libxcb-xkb1 \
    libxcb-xv0 \
    libxcb-glx0 \
    libxcb-dri2-0 \
    libxcb-present0 \
    libxcb-xf86dri0 \
    libxcb-util1 \
    xvfb \
    && rm -rf /var/lib/apt/lists/*

# Download and install Blender
RUN wget https://download.blender.org/release/Blender3.6/blender-3.6.0-linux-x64.tar.xz \
    && tar -xf blender-3.6.0-linux-x64.tar.xz \
    && mv blender-3.6.0-linux-x64 /usr/local/blender \
    && rm blender-3.6.0-linux-x64.tar.xz

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip3 install --no-cache-dir -r requirements.txt

# Copy application code
COPY main.py .

# Expose port
EXPOSE 8011

# Set environment variables for Blender
ENV BLENDER_PATH=/usr/local/blender
ENV DISPLAY=:99

# Run the application with system Python
CMD ["python3", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8011"]