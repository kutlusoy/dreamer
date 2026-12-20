"""Build and initialize the pinned V2 C++ synth core in a disposable directory."""
from pathlib import Path
import subprocess
import sys
import tempfile

from audit import REV

repo = Path(sys.argv[1])
with tempfile.TemporaryDirectory() as tmp:
    for name in ("synth_core.cpp", "types.h", "synth.h"):
        data = subprocess.check_output(["git", "-C", repo, "show", f"{REV}:v2/{name}"])
        text = data.decode("latin1").replace("__stdcall", "").replace("__cdecl", "")
        text = text.replace("__int64", "long long").replace("long     sS32", "int      sS32")
        text = text.replace("long     sU32", "int      sU32").replace("lerp(", "v2_lerp(")
        text = text.replace("vsprintf_s(buf, fmt, arg)", "vsnprintf(buf, sizeof buf, fmt, arg)")
        Path(tmp, name).write_bytes(text.encode("latin1"))
    Path(tmp, "probe.cpp").write_text("""
#include "synth_core.cpp"
static_assert(sizeof(sS32)==4 && sizeof(sU32)==4);
extern "C" void OutputDebugStringA(const char *text) { fputs(text, stderr); }
int main() {
    static V2Synth state;
    if (synthGetSize()!=sizeof(state)) return 1;
    synthInit(&state, nullptr, 48000);
    long frame = synthGetFrameSize(&state);
    printf("V2 core: %u bytes, %ld samples/frame at 48 kHz\\n", synthGetSize(), frame);
    return frame <= 0;
}
""")
    subprocess.run(["c++", "-std=c++20", "probe.cpp", "-o", "probe"], cwd=tmp, check=True)
    subprocess.run([Path(tmp, "probe")], check=True)
