FROM debian:bookworm-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 HOME=/tmp
COPY dreamer/ ./dreamer/
COPY native/player.c native/tracer.cpp ./native/
COPY LICENSE ./
COPY examples/ ./
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-numpy ffmpeg libfluidsynth3 timgm6mb-soundfont gcc g++ libc6-dev libsdl2-dev gcc-mingw-w64-x86-64-posix \
    && python3 -m dreamer.cpp /app/bin \
    && rm -rf /var/lib/apt/lists/* \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=rms -f null - \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=slt -f null -
ENV DREAMER_BIN=/app/bin
USER 1000:1000
ENTRYPOINT ["python3", "-m", "dreamer.produce"]
