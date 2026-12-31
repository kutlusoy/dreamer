"""A small stroke font, so that text needs no font files."""
from functools import lru_cache

import numpy as np

# Polylines on a grid 4 wide and 6 high, y up. A space separates points, | strokes.
GLYPHS = {
    "A": "00 04 26 44 40|02 42", "B": "00 06 36 45 44 33 03|33 42 41 30 00",
    "C": "45 36 16 05 01 10 30 41", "D": "00 06 26 44 42 20 00", "E": "46 06 00 40|03 33",
    "F": "46 06 00|03 33", "G": "45 36 16 05 01 10 30 41 43 23", "H": "00 06|40 46|03 43",
    "I": "10 30|16 36|20 26", "J": "46 41 30 10 01", "K": "00 06|46 02|13 40", "L": "06 00 40",
    "M": "00 06 23 46 40", "N": "00 06 40 46", "O": "10 01 05 16 36 45 41 30 10",
    "P": "00 06 36 45 44 33 03", "Q": "10 01 05 16 36 45 41 30 10|22 40",
    "R": "00 06 36 45 44 33 03|23 40", "S": "45 36 16 05 04 13 33 42 41 30 10 01",
    "T": "06 46|26 20", "U": "06 01 10 30 41 46", "V": "06 20 46", "W": "06 10 23 30 46",
    "X": "00 46|06 40", "Y": "06 23 46|23 20", "Z": "06 46 00 40",
    "0": "10 01 05 16 36 45 41 30 10|11 35", "1": "15 26 20|10 30", "2": "05 16 36 45 44 00 40",
    "3": "05 16 36 45 44 33 13|33 42 41 30 10 01", "4": "30 36 02 42", "5": "46 06 03 33 42 41 30 00",
    "6": "45 36 16 05 01 10 30 41 42 33 03", "7": "06 46 20", "8": "13 04 05 16 36 45 44 33 13 02 01 10 30 41 42 33",
    "9": "43 13 04 05 16 36 45 41 30 10 01", ".": "20 20", ",": "21 10", "!": "26 22|20 20",
    "?": "05 16 36 45 44 23 22|20 20", "-": "13 33", "+": "13 33|22 24 22", ":": "24 24|21 21",
    "'": "26 24", "/": "00 46", "*": "11 35|15 31|03 43", "=": "12 32|14 34", "<": "35 13 31",
    ">": "15 33 11", "(": "36 24 22 30", ")": "16 24 22 10", "&": "40 14 15 26 35 34 01 10 20 42",
}


@lru_cache(maxsize=None)
def segments(letter):
    result = []
    for stroke in GLYPHS.get(letter, "").split("|"):
        points = [(int(p[0]), int(p[1])) for p in stroke.split()]
        result += list(zip(points, points[1:]))
    return result


def coverage(text, width, height, size, x, y, weight, reveal):
    """How much of each pixel the letters cover, centered at x, y."""
    result = np.zeros((height, width), np.float32)
    lines = text.upper().split("|")
    unit = size/6
    radius = max(.5, unit*.45*weight)
    shown = int(round(reveal*sum(map(len, lines))))
    top = y - (len(lines)*9 - 3)*unit/2
    for row, line in enumerate(lines):
        left = x - (len(line)*6 - 2)*unit/2
        base = top + row*9*unit + 6*unit
        for column, letter in enumerate(line):
            if shown <= 0:
                return result
            shown -= 1
            origin = left + column*6*unit
            x0 = max(0, int(origin - radius - 1))
            x1 = min(width, int(origin + 4*unit + radius + 2))
            y0 = max(0, int(base - 6*unit - radius - 1))
            y1 = min(height, int(base + radius + 2))
            if x0 >= x1 or y0 >= y1 or not segments(letter):
                continue
            px = np.arange(x0, x1, dtype=np.float32) + .5
            py = np.arange(y0, y1, dtype=np.float32)[:, None] + .5
            nearest = np.full((y1 - y0, x1 - x0), np.inf, np.float32)
            for (ax, ay), (bx, by) in segments(letter):
                sx, sy = origin + ax*unit, base - ay*unit
                dx, dy = (bx - ax)*unit, -(by - ay)*unit
                length = max(dx*dx + dy*dy, 1e-6)
                along = np.clip(((px - sx)*dx + (py - sy)*dy)/length, 0, 1)
                nearest = np.minimum(nearest, np.hypot(px - sx - along*dx, py - sy - along*dy))
            part = result[y0:y1, x0:x1]
            np.maximum(part, np.clip(radius - nearest + .5, 0, 1), out=part)
    return result
