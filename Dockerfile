FROM debian:bookworm-slim
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 HOME=/tmp
COPY dreamer/ ./dreamer/
COPY native/player.c native/tracer.cpp ./native/
COPY samples/crossfire/*.cpp samples/crossfire/*.h samples/crossfire/cues.inc ./samples/crossfire/
COPY samples/switchback/*.cpp samples/switchback/*.h ./samples/switchback/
COPY samples/meridian/ray/*.cpp samples/meridian/ray/*.h ./samples/meridian/ray/
COPY LICENSE ./
COPY examples/ ./
COPY modernization/wz3/ ./modernization/wz3/
RUN apt-get update && apt-get install -y --no-install-recommends \
    python3 python3-numpy ffmpeg libfluidsynth3 timgm6mb-soundfont gcc g++ libc6-dev libsdl2-dev gcc-mingw-w64-x86-64-posix \
    && g++ -std=c++20 -O2 modernization/wz3/connect.cpp -o wz3-connect \
    && python3 -m dreamer.films /app/films \
    && rm -rf /var/lib/apt/lists/* \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=rms -f null - \
    && ffmpeg -v error -f lavfi -i flite=text=Dreamer:voice=slt -f null -
ENV DREAMER_FILMS=/app/films
USER 1000:1000
ENTRYPOINT ["python3", "-m", "dreamer.produce"]
