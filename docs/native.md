# Build a native demo

In Studio choose **This OS** or **Windows x64**, then **Build executable**. The first compilation may take a minute. You can also build directly from a saved project.

| Target | Build requirements | Playback requirements |
| --- | --- | --- |
| Windows x64 | Zig 0.13 or x86_64-w64-mingw32-gcc on the build host | Windows 10/11 x64 system libraries |
| Linux | C compiler and SDL2 headers (Ubuntu packages build-essential and libsdl2-dev) | Compatible Linux with SDL2, libc and libm |
| macOS (experimental) | Xcode command line tools and Homebrew sdl2 | Compatible Mac with SDL2 |

```sh
python -m pip install ziglang==0.13.0
python -m dreamer.native examples/song.json dreamer.exe --target windows
```

On Linux or macOS build for the current machine with `python -m dreamer.native examples/example.json demo` and launch with `./demo`. Press Escape to quit. The demo exits after one playthrough. Builds are unsigned. Keep the original JSON for edits.

The player generates 384×216 frames and stereo instruments at runtime. It scales the image to the window and uses short audio buffers. Speech and singing require Flite at build time only. The player embeds 8 kHz mono vocal samples with 4-bit quantization and a scale per 32 samples, skipping silent seconds. Muting voice removes this data. Expect differences from MP4 in sharpness, percussion, vocal fidelity and frame rate. No Python, FFmpeg or AI model is needed for playback.

Measured file sizes in bytes for the bundled examples (Zig 0.13 Windows cross-build and Linux x64 GCC). These exclude shared system libraries and do not measure RAM use.

| Project | Windows x64 | Linux x64 |
| --- | ---: | ---: |
| example.json | 43,520 | 18,816 |
| song.json | 65,024 | 39,296 |

The Linux player was tested with SDL dummy drivers. Windows binaries were cross-compiled and inspected. Windows playback and macOS builds remain unverified. More vocal material and different compilers can increase the file size beyond 64 KiB.
