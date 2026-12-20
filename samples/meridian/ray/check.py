"""Run after render.sh to verify the standalone film and its effect controls."""
import json
import subprocess
import numpy as np


def still(fog, bloom):
    data = subprocess.check_output(["./trace", "120", str(fog), str(bloom)])
    return np.frombuffer(data, np.uint8).reshape(540, 960, 3).astype(float)


base = still(0, 0)
assert np.mean(abs(still(.08, 0) - base)) > 1
assert np.mean(still(0, 1) - base) > .01
streams = json.loads(subprocess.check_output([
    "ffprobe", "-v", "error", "-count_frames", "-show_streams", "-of", "json",
    "Meridian-ray.mp4"
]))["streams"]
video, audio = streams
assert video["codec_name"] == "h264" and video["nb_read_frames"] == "288"
assert audio["codec_name"] == "aac"
assert all(abs(float(s["duration"]) - 12) < .05 for s in streams)
print("Fog, bloom, frame count and audio duration verified.")
