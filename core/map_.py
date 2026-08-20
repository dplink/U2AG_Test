"""Grid, coordinates, and fog layer (independent of terrain values)."""
from dataclasses import dataclass
from typing import Optional

QUADRANTS = ("top_left", "top_right", "bottom_left", "bottom_right")


@dataclass(eq=False)
class Tile:
    x: int
    y: int
    terrain: str
    revealed: bool = False
    crop: Optional["Crop"] = None  # set by farm.py; avoids import cycle

    def to_dict(self):
        d = {"x": self.x, "y": self.y, "terrain": self.terrain, "revealed": self.revealed}
        if self.crop is not None:
            d["crop"] = self.crop.to_dict()
        return d


def quadrant_of(x, y, size=10):
    half = max(size // 2, 1)
    lr = "top" if y < half else "bottom"
    bt = "left" if x < half else "right"
    return f"{lr}_{bt}"


def quadrant_coords(name, size=10):
    half = max(size // 2, 1)
    y0 = 0 if name.startswith("top") else half
    x0 = 0 if name.endswith("left") else half
    return [(x, y) for y in range(y0, min(y0 + half, size))
            for x in range(x0, min(x0 + half, size))]


def in_bounds(x, y, size):
    return 0 <= x < size and 0 <= y < size


class Map:
    def __init__(self, size, terrain_grid):
        self.size = size
        self._tiles = [[Tile(x, y, terrain_grid[y][x])
                        for x in range(size)] for y in range(size)]
        self.revealed_quadrants = set()

    def tile(self, x, y):
        return self._tiles[y][x]

    def is_revealed(self, x, y):
        return self.tile(x, y).revealed

    def reveal(self, x, y):
        self.tile(x, y).revealed = True

    def reveal_quadrant(self, name):
        for x, y in quadrant_coords(name, self.size):
            self.reveal(x, y)
        self.revealed_quadrants.add(name)

    def revealed_tiles(self):
        return [t for row in self._tiles for t in row if t.revealed]

    def nearest_revealed(self, x, y, predicate):
        best, bd = None, None
        for t in self.revealed_tiles():
            if predicate(t):
                d = abs(t.x - x) + abs(t.y - y)
                if bd is None or d < bd:
                    best, bd = (t.x, t.y), d
        return best

    def to_dict(self):
        return {"size": self.size,
                "revealed_quadrants": sorted(self.revealed_quadrants),
                "tiles": [t.to_dict() for t in self.revealed_tiles()]}