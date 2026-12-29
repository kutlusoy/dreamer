"""Film scenes drawn by the C++ renderers that ship with the samples."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
FPS = 24
# source, width, height, frame count
FILMS = {"duel": ("samples/crossfire/duel.cpp", 800, 450, 576),
         "chase": ("samples/switchback/city.cpp", 768, 432, 2880),
         "flyby": ("samples/meridian/ray/trace.cpp", 960, 540, 288)}

_lock = threading.Lock()
_cache = None


def _folder():
    global _cache
    if _cache is None:
        _cache = tempfile.TemporaryDirectory(prefix="dreamer-films-")
    return Path(_cache.name)


def compile_film(name, folder):
    compiler = os.environ.get("CXX") or shutil.which("g++")
    if not compiler:
        raise RuntimeError("Film scenes need g++. Install GCC or set CXX.")
    exe = folder / (name + (".exe" if sys.platform == "win32" else ""))
    cmd = [compiler, "-std=c++17", "-O3", str(ROOT / FILMS[name][0]), "-o", str(exe)]
    if name == "flyby":
        cmd.insert(1, "-fopenmp")
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode and "-fopenmp" in cmd:
        # Apple clang ships without OpenMP.
        cmd.remove("-fopenmp")
        result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError(f"Could not build the {name} renderer. " + result.stderr[:600])
    return exe


def make_textures(folder):
    """Write the planet and sky maps read by the flyby renderer."""
    W, H = 3072, 1536
    y, x = np.mgrid[:H, :W].astype("f")
    rng = np.random.default_rng(744)

    def sat(a):
        return np.clip(a, 0, 1)

    def color(a, c):
        return a[:, :, None] * np.array(c, "f")

    def sample(grid, y, x):
        x, y = x % 511, y % 511
        i, j = np.minimum(x.astype(int), 510), np.minimum(y.astype(int), 510)
        a, b = x - i, y - j
        return ((grid[j, i]*(1-a) + grid[j, i+1]*a)*(1-b)
                + (grid[j+1, i]*(1-a) + grid[j+1, i+1]*a)*b)

    def noise(x, y, n=8):
        total = 0
        for i in range(n):
            grid = rng.standard_normal((512, 512)).astype("f")
            total = total + sample(grid, y, x)*.62**i
            x, y = x*1.73-y*1.13, y*1.73+x*1.13
        return total

    def save(name, image):
        with open(Path(folder) / name, "wb") as out:
            out.write(f"P6\n{W} {H}\n255\n".encode())
            out.write(np.uint8(np.clip(image, 0, 255)).tobytes())

    u, v = x/124, y/124
    f = noise(u, v, 9)
    g = noise(3*u+f*.42, 3*v+f*.4, 8)
    h = noise(8*u+.64*g, 8*v+.72*g, 6)
    land = sat(7*f+1.6*h)
    sea = color(sat(1+f*2), [0, 98, 97]) + [3, 33, 81]
    soil = color(sat(.45+g*.23), [107, 72, 48]) + [26, 62, 47]
    cloud = sat(.74*noise(u*2+g*.3, v*3+h*.21)+h*.27-.12)
    surface = sea*(1-land[:, :, None]) + soil*land[:, :, None]
    save("ocean.ppm", surface*(1-cloud[:, :, None]*.87) + color(cloud, [218, 235, 255]))
    band = sat(1-abs(y-766+118*np.sin(x*.006)+f*65)/350)**2
    sky = (color(band*sat(.28+g*.47)**2, [41, 127, 201])
           + color(band*sat(.24-g*.39)**2, [178, 50, 123]) + [2, 4, 12])
    for _ in range(26000):
        a, b = rng.integers(6, W-6), rng.integers(6, H-6)
        j = rng.random()**5
        m = np.arange(-4, 5)
        sky[b-4:b+5, a-4:a+5] += color(j*np.exp(-(m[:, None]**2+m**2)/(.45+j**18*2)), [212, 231, 255])
    save("space.ppm", sky)


def prepare(name):
    """Return the renderer and its working directory, building them once."""
    built = os.environ.get("DREAMER_FILMS")
    if built:
        return Path(built) / name, Path(built)
    with _lock:
        folder = _folder()
        exe = folder / (name + (".exe" if sys.platform == "win32" else ""))
        if not exe.exists():
            compile_film(name, folder)
        if name == "flyby" and not (folder / "space.ppm").exists():
            make_textures(folder)
    return exe, folder


def fit(image, width, height):
    """Scale to cover the target and crop the overflow."""
    h, w = image.shape[:2]
    if (w, h) == (width, height):
        return image.copy()
    scale = max(width / w, height / h)

    def axis(size, source):
        p = np.clip((np.arange(size) + .5 - size/2) / scale + source/2 - .5, 0, source - 1)
        low = p.astype(int)
        return low, np.minimum(low + 1, source - 1), (p - low).astype("f")

    x0, x1, a = axis(width, w)
    y0, y1, b = axis(height, h)
    a, b = a[:, None], b[:, None, None]
    rows = image[y0]*(1-b) + image[y1]*b
    return (rows[:, x0]*(1-a) + rows[:, x1]*a + .5).astype("uint8")


def frame(name, seconds, width, height):
    """Picture at the given time of a film. Longer scenes loop."""
    _, w, h, count = FILMS[name]
    exe, folder = prepare(name)
    index = int(seconds*FPS + 1e-6) % count
    result = subprocess.run([str(exe), str(index)], cwd=folder, capture_output=True,
                            env={**os.environ, "OMP_NUM_THREADS": "1"})
    if result.returncode or len(result.stdout) != w*h*3:
        raise RuntimeError(f"The {name} renderer failed")
    return fit(np.frombuffer(result.stdout, "uint8").reshape(h, w, 3), width, height)


if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    target.mkdir(parents=True, exist_ok=True)
    for film in FILMS:
        compile_film(film, target)
    make_textures(target)
