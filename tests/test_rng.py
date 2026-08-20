from core.rng import Rng


def test_lockstep_deterministic():
    a, b = Rng(20260818), Rng(20260818)
    for _ in range(50):
        assert a.next_u32() == b.next_u32()
        assert a.next_float() == b.next_float()


def test_serialization_continuation():
    a = Rng(42)
    for _ in range(5):
        a.next_u32()
    snap = a.to_dict()
    assert snap["algo"] == "mulberry32"
    b = Rng.from_dict(snap)
    for _ in range(25):
        assert a.next_u32() == b.next_u32()


def test_ranges():
    r = Rng(7)
    for _ in range(200):
        v = r.next_float()
        assert 0.0 <= v < 1.0
        u = r.next_u32()
        assert 0 <= u < 2**32
        i = r.randint(3, 9)
        assert 3 <= i <= 9
        assert r.choice(["w", "x", "y"]) in ["w", "x", "y"]


def test_chance_edges():
    r = Rng(1)
    assert r.chance(1.0) is True
    r2 = Rng(1)
    assert r2.chance(0.0) is False