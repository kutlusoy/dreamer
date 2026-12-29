"""Arrange shapes as blocks of a .dreamer page."""
from dreamer import document


class Page:
    def __init__(self):
        self.groups = []

    def add(self, material, shapes, move=None):
        """Shapes are (type, params) pairs sharing one material and an optional move."""
        for i in range(0, len(shapes), 64):
            self.groups.append((material, shapes[i:i+64], move))

    def blocks(self, extra, **render):
        """Rows: shapes, material, up to two levels of merging, render, timeline."""
        blocks, column, spans = [], 0, []
        for material, shapes, move in self.groups:
            for n, (kind, params) in enumerate(shapes):
                blocks.append(dict(type=kind, x=column+n, y=0, width=1, params=params))
            blocks.append(dict(type="material", x=column, y=1, width=len(shapes), params=material))
            spans.append((column, len(shapes), move))
            column += len(shapes)
        for row in (2, 3):
            merged, i = [], 0
            while i < len(spans):
                move = spans[i][2]
                part = [spans[i]]
                while len(part) < 8 and i + len(part) < len(spans) and spans[i+len(part)][2] == move:
                    part.append(spans[i+len(part)])
                i += len(part)
                x, width = part[0][0], sum(p[1] for p in part)
                blocks.append(dict(type="move", x=x, y=row, width=width, params=move or {}))
                merged.append((x, width, None))
            spans = merged
        for x, (kind, params) in enumerate(extra):
            blocks.append(dict(type=kind, x=column+x, y=3, width=1, params=params))
        width = column + len(extra)
        blocks.append(dict(type="render", x=0, y=4, width=width, params=render))
        blocks.append(dict(type="timeline", x=0, y=5, width=width))
        return blocks


def save(path, blocks, **settings):
    document.save(dict(format=1, blocks=blocks, **settings), path, overwrite=True)
