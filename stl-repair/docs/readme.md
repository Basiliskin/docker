timestamp=$(date +%Y-%m-%d) && git archive --format=zip --output="../stl-repair-$timestamp.zip" HEAD

docker builder prune # Remove build cache
docker system prune -a # Remove all unused data
docker image prune -a # Remove unused images

docker stop $(docker ps -q --filter ancestor=stl-repair-api)

docker rmi stl-repair-api

docker build -t stl-repair-api . && docker run -d -p 8011:8011 stl-repair-api

docker ps -q --filter "publish=8011" | xargs -r docker stop && \
docker ps -aq --filter "publish=8011" | xargs -r docker rm && \
docker build -t stl-repair-api . && \
docker run -d --name stl-repair-api-container -p 8011:8011 stl-repair-api

<!-- docker stop stl-repair-api-container 2>/dev/null || true && \
docker rm stl-repair-api-container 2>/dev/null || true && \
docker build -t stl-repair-api . && \
docker run -d --name stl-repair-api-container -p 8011:8011 stl-repair-api

docker rm -f $(docker ps -aq --filter "name=stl-repair-api-container") 2>/dev/null || true && \
docker build -t stl-repair-api . && \
docker run -d --name stl-repair-api-container -p 8011:8011 stl-repair-api -->

docker build --no-cache -t stl-repair-api .

docker run -d -p 8011:8011 stl-repair-api

<!-- curl -X POST -F "file=@./test.stl" "http://localhost:8011/repair?remesh=true" -o repaired_model.stl
curl -X POST -F "file=@./test.stl" "http://localhost:8011/repair?aggressive=true" -o repaired_model.stl
curl -X POST -F "file=@./test.stl" "http://localhost:8011/repair?nuclear=true" -o repaired_model.stl
curl -X POST -F "file=@./fish.stl" "http://localhost:8011/repair?ultra=true" -o repaired_fish.stl -->

<!-- curl -X POST -F "file=@./wolf.stl" "http://localhost:8011/repair?quality=true" -o repaired_wolf_quality.stl
curl -X POST -F "file=@./fish.stl" "http://localhost:8011/repair?details=true" -o repaired_fish_quality.stl -->

Repair:
curl -X POST -F "file=@./wolf.stl" "http://localhost:8011/repair-enhanced" -o repaired_wolf_quality.stl
curl -X POST -F "file=@./fish.stl" "http://localhost:8011/repair-enhanced" -o repaired_fish_quality.stl
curl -X POST -F "file=@/Users/dimitrykatz/Downloads/phone_chirurg.stl" "http://localhost:8011/repair-enhanced" -o /Users/dimitrykatz/Downloads/phone_chirurg_quality.stl

Wall:
curl -X POST -F "file=@./repaired_fish_quality.stl" "http://localhost:8011/thicken-walls?method=ultra_high_quality" -o repaired_fish_quality_walls.stl

curl -X POST -F "file=@./golden.stl" "http://localhost:8011/thicken-walls?method=ultra_high_quality" -o golden_walls.stl

Simplify:
curl -X POST "http://localhost:8011/simplify?target_faces=300000" \
 -H "Content-Type: multipart/form-data" \
 -F "file=@./boy.stl" \
 --output simplified_boy.stl

ms.meshing_isotropic_explicit_remeshing(
iterations=5,
targetlen=pymeshlab.PercentageValue(1) # Target edge length is 1% of bounding box
)
