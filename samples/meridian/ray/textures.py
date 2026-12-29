import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
from dreamer.films import make_textures

make_textures('.')
