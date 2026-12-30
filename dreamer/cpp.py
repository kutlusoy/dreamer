"""Build the C++ path tracer on first use."""
import os
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

SOURCE = Path(__file__).resolve().parents[1] / "native/tracer.cpp"
NAME = "tracer.exe" if sys.platform == "win32" else "tracer"

_lock = threading.Lock()
_cache = None


def build(folder):
    compiler = os.environ.get("CXX") or shutil.which("g++")
    if not compiler:
        raise RuntimeError("3D scenes need g++. Install GCC or set CXX.")
    exe = Path(folder) / NAME
    # A static Windows binary runs without the compiler's libraries on PATH.
    extra = ["-static"] if sys.platform == "win32" else []
    result = subprocess.run([compiler, "-std=c++17", "-O3", "-ffast-math", "-pthread", *extra,
                             str(SOURCE), "-o", str(exe)], capture_output=True, text=True)
    if result.returncode:
        raise RuntimeError("Could not build the path tracer. " + result.stderr[:600])
    return exe


def tracer():
    """Path of the compiled tracer, taken from DREAMER_BIN if that is set."""
    global _cache
    built = os.environ.get("DREAMER_BIN")
    if built:
        return Path(built) / NAME
    with _lock:
        if _cache is None:
            folder = tempfile.TemporaryDirectory(prefix="dreamer-tracer-")
            build(folder.name)
            _cache = folder
    return Path(_cache.name) / NAME


if __name__ == "__main__":
    target = Path(sys.argv[1])
    target.mkdir(parents=True, exist_ok=True)
    build(target)
