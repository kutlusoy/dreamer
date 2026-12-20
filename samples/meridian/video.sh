set -eu
g++ -O3 -ffast-math flight.cpp -o flight
./flight | ffmpeg -loglevel error -y -f rawvideo -s 1280x720 -pix_fmt rgb24 -r 24 -i - -c:v libx264 -preset veryfast -crf 16 -pix_fmt yuv420p flight.mp4
