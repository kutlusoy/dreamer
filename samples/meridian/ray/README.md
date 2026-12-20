# Meridian • CPU ray tracing study

[Download the 12-second camera test](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/meridian/ray/Meridian-ray.mp4)

Run `bash render.sh` on Linux with GCC, OpenMP, Python, NumPy, SciPy, Pillow and FFmpeg with libx264. The script regenerates missing textures, compiles the renderer and replaces the preview. It uses the final 12 seconds of the original overture. Remove both generated PPM files after changing textures.py to refresh them.

## Controls

- `FOG=0 BLOOM=0 bash render.sh` disables the gas cloud and glow. The planetary limb still has its own atmospheric shading.
- `FOG=0.07 BLOOM=0.9 OMP_NUM_THREADS=4 bash render.sh` increases both effects and selects four CPU threads.
- After compilation use `./trace 120 0.016 0.38 | ffmpeg -f rawvideo -pix_fmt rgb24 -s 960x540 -i - -frames:v 1 still.png` to check a single frame. Frame numbers run from 0 to 287.

The camera uses a 688 pixel focal length at 960 × 540 and looks toward a fixed point on the moving vessel. All geometry is in the ship's reference frame. The planet and gas drift along negative X as the ship travels forward. The distant sky is sampled by direction. The ship overtakes the camera as the camera retreats one unit along X. Change eye and forward in frame() to adjust the shot.

Two primary samples per pixel intersect ellipsoids. Direct sunlight uses hard shadow rays and a single reflection bounce. A Gaussian gas volume uses integrated optical depth along the view ray, and bright pixels feed a separable bloom filter. The atmosphere is an artistic rim approximation. The ship still uses simplified shapes. This standalone experiment covers one flyby and does not replace the original film or add these controls to Studio.

## Ascend • alternate vessel and fanfare

[Watch Ascend](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/meridian/ray/Ascend.mp4) · [MP3](Ascend.mp3) · [Stereo WAV](Ascend.wav) · [Editable score](Ascend.json)

Run these commands in this directory after installing Dreamer's SoundFont dependencies.

    PYTHONPATH=../../.. python fanfare.py
    ffmpeg -y -i Ascend.wav -b:a 256k Ascend.mp3
    bash ascend.sh

The composer replaces the JSON and WAV. The score contains the orchestration. The stereo room simulation runs in fanfare.py after synthesis. It adds delayed lateral reflections and a diffuse tail with shorter high-frequency decay. The film uses the separate ASCEND build of trace.cpp with two hollow swept drives in ascend.h. To score the film yourself, replace Ascend.wav with your own 12-second mix and run only ascend.sh.

## Ascend under a darker sky

[Watch the night version](https://raw.githubusercontent.com/kutlusoy/dreamer/modernization/werkkzeug3/samples/meridian/ray/Ascend-night.mp4)

Run `bash ascend.sh night` to generate a dim procedural star field with two stellar populations, a faint dust lane and no foreground fog. The star distribution is fictional. The planet texture, camera path, ship geometry and music are shared with Ascend. Run `bash ascend.sh` for the colorful nebula version.
