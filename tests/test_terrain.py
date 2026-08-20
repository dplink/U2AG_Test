from core.rng import Rng
from core.terrain import TERRAIN_KINDS, generate_terrain


def test_deterministic_generation(seed):
    a = generate_terrain(10, Rng(seed))
    b = generate_terrain(10, Rng(seed))
    assert a == b


def test_all_valid_kinds(seed):
    grid = generate_terrain(10, Rng(seed))
    flat = [g for row in grid for g in row]
    assert len(flat) == 100
    assert set(flat) <= set(TERRAIN_KINDS)


def test_start_quadrant_has_farm(seed):
    grid = generate_terrain(10, Rng(seed))
    farm = sum(1 for y in range(5) for x in range(5) if grid[y][x] == "farm")
    assert farm >= 4