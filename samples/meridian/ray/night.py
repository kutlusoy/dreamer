"""Generate a faint, dust-obscured stellar disk and magnitude-weighted stars."""
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

rng = np.random.default_rng(945)
height, width = 1536, 3072
y, x = np.indices((height, width), dtype=np.float32)
latitude = (y - 767) / 487
longitude = (x - 1535) / 488
offset = latitude - .29 + .31 * np.sin(longitude * 1.55 + .3)
dust = np.zeros_like(offset)
for scale, weight in [(37, .45), (13, .32), (5, .24), (2, .17), (.8, .12)]:
    layer = gaussian_filter(rng.standard_normal(offset.shape, dtype=np.float32), scale, mode='wrap')
    dust += weight * layer / layer.std()
band = np.exp(-.5 * (offset / .085)**2)
lane = np.exp(-.5 * ((offset + dust * .029) / .025)**2)
light = band * np.exp(.5 * dust - 1.8 * lane)
sky = light[..., None] * np.array([10, 10.5, 12], 'f') + np.array([2, 3, 6], 'f')
# Two populations, with more faint points near the disk.
for count, density, peak in [(29000, np.ones_like(light), 228), (76000, light, 65)]:
    rows = rng.integers(5, height-5, count)
    cols = rng.integers(5, width-5, count)
    keep = rng.random(count) < density[rows, cols] * np.cos(latitude[rows, cols])
    m = np.arange(-4, 5)
    for i, j in zip(rows[keep], cols[keep]):
        k = rng.random()**6
        tint = rng.uniform(-1, 1)
        rgb = np.array([.92+.15*tint, .93, .95-.22*tint])
        radius = .43 + .26*k
        profile = np.exp(-(m[:, None]**2+m**2)/(2*radius**2))
        sky[i-4:i+5,j-4:j+5] += profile[..., None] * (19 + peak*k) * rgb
Image.fromarray(np.uint8(np.clip(sky, 0, 255))).save('night.ppm')
