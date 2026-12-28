#!/bin/sh
# telepit.sh : a cloud container (or any Linux) gets ready to make 3D films.   sh gep/telepit.sh        Blender as a Python module, drawing, ffmpeg
#                                                                              sh gep/telepit.sh hang   also Grandpa's voice (4 GB to download, needs 9 GB of memory)
set -e
python3 -c 'import sys; assert sys.version_info[:2] == (3, 13), "bpy 5.3.1 needs Python 3.13"'
python3 -c 'import bpy, skia, cv2, scipy, PIL' 2>/dev/null || pip install -q bpy==5.3.1 skia-python==144.1 opencv-python-headless==5.1.0.95 numpy scipy pillow
command -v ffmpeg >/dev/null || { apt-get update -qq && apt-get install -y -qq ffmpeg; }
echo "OK    rajzolas: $(python3 -c 'import bpy; print("Blender", bpy.app.version_string)' | tail -1)"
[ "$1" = hang ] || exit 0
V=${VOICEVENV:-/tmp/q}
[ -x "$V/bin/python" ] || python3 -m venv "$V"
"$V/bin/python" -c 'import qwen_tts' 2>/dev/null || "$V/bin/pip" install -q qwen-tts==0.1.1 torch==2.16.0 torchaudio==2.11.1 transformers==4.57.3 accelerate==1.12.0 soundfile librosa
"$V/bin/python" - <<'P'
from huggingface_hub import snapshot_download
print("OK    hang:", snapshot_download("Qwen/Qwen3-TTS-12Hz-1.7B-Base"))
P
