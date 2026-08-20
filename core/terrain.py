"""Seed-based terrain generation. Deterministic given the rng call order."""
TERRAIN_KINDS = ("farm", "mine", "water", "foundation", "void")
_WEIGHTS = (0.34, 0.20, 0.18, 0.10, 0.18)
_COMPENSATE_Q = "top_left"


def generate_terrain(size, rng, force_start_farms=4):
    """Return size x size row-major grid [y][x] of terrain kind strs."""
    total = sum(_WEIGHTS)
    grid = []
    for _y in range(size):
        row = []
        for _x in range(size):
            r = rng.next_float()
            cum = 0.0
            kind = TERRAIN_KINDS[-1]
            for k, w in zip(TERRAIN_KINDS, _WEIGHTS):
                cum += w / total
                if r < cum:
                    kind = k
                    break
            row.append(kind)
        grid.append(row)
    _ensure_start_farm(grid, size, force_start_farms)
    return grid


def _ensure_start_farm(grid, size, target):
    """Force 'target' farm tiles inside the top-left 5x5 quadrant (deterministic
    scan order, no extra rng)."""
    half = max(size // 2, 1)
    count = sum(1 for y in range(half) for x in range(half) if grid[y][x] == "farm")
    for y in range(half):
        for x in range(half):
            if count >= target:
                return
            if grid[y][x] != "farm":
                grid[y][x] = "farm"
                count += 1