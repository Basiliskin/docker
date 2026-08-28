1. docker build -t depth-to-stl .
2. docker build -t image-to-depth .
3. mkdir data
4. docker run --rm -v "$(pwd)/data:/data" image-to-depth \
   /data/test.png /data/test_depth.png \
   -m large -r 2044 -d 0.9 --detail-sigma 1.2
5. docker run --rm -v "$(pwd)/data:/data" depth-to-stl \
   /data/owl_depth.png /data/owl_depth.stl \
   -w 1600 -s 0 -H 6 -b 3
