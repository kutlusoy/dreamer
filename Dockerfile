FROM debian:bookworm-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 HOME=/tmp
COPY dreamer.py score.py native.py player.c produce.py example.json song.json ./
COPY wz3grid.py grid.json ./
COPY modernization/wz3/ ./modernization/wz3/
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-numpy ffmpeg gcc g++ libc6-dev libsdl2-dev gcc-mingw-w64-x86-64-posix \
    && g++ -std=c++20 -O2 modernization/wz3/connect.cpp -o wz3-connect \
    && rm -rf /var/lib/apt/lists/* \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=rms -f null - \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=slt -f null -
USER 1000:1000
ENTRYPOINT ["python3", "/app/produce.py"]
