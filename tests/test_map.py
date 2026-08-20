from core.rng import Rng
from core.terrain import generate_terrain
from core.map_ import Map, quadrant_of, quadrant_coords, in_bounds


def make_map():
    m = Map(10, generate_terrain(10, Rng(20260818)))
    m.reveal_quadrant("top_left")
    return m


def test_quadrant_mapping():
    assert quadrant_of(0, 0) == "top_left"
    assert quadrant_of(9, 0) == "top_right"
    assert quadrant_of(0, 9) == "bottom_left"
    assert quadrant_of(9, 9) == "bottom_right"


def test_quadrant_coords_cover():
    tl = set(quadrant_coords("top_left", 10))
    assert tl == {(x, y) for y in range(5) for x in range(5)}


def test_fog_start():
    m = make_map()
    assert m.is_revealed(0, 0) is True
    assert m.is_revealed(6, 6) is False


def test_reveal_quadrant():
    m = make_map()
    assert "top_right" not in m.revealed_quadrants
    m.reveal_quadrant("top_right")
    assert m.is_revealed(5, 0) is True
    assert "top_right" in m.revealed_quadrants


def test_in_bounds_and_nearest():
    m = make_map()
    assert in_bounds(9, 9, 10) is True
    assert in_bounds(10, 0, 10) is False
    near = m.nearest_revealed(5, 5, lambda t: t.terrain == "farm")
    assert near is not None