"""mulberry32 PRNG (single 32-bit state, period 2^32).

Authoritative reference (both agree exactly):
  - https://github.com/fbuireu/contribKit/wiki/Mulberry32 (ContribKit wiki)
  - https://emanueleferonato.com/understanding-how-to-use-mulberry32-...
Determinism contract: same seed + same call order -> identical sequence.
State {seed, state} is serialized into the save file.
"""
_U32MASK = 0xFFFFFFFF
_WEYL = 0x6D2B79F5
_U32RANGE = 4294967296  # 2**32


def _u32(x):
    return int(x) & _U32MASK


class Rng:
    def __init__(self, seed):
        self.seed = _u32(seed)
        self.state = self.seed

    def next_u32(self):
        """Advance and return a uint32 in [0, 2**32)."""
        self.state = _u32(self.state + _WEYL)
        t = self.state
        t = _u32((t ^ (t >> 15)) * (t | 1))
        t = _u32(t ^ _u32(t + _u32((t ^ (t >> 7)) * (t | 61))))
        return _u32(t ^ (t >> 14))

    def next_float(self):
        """Uniform float in [0, 1)."""
        return self.next_u32() / _U32RANGE

    def randint(self, lo, hi):
        """Inclusive integer in [lo, hi]."""
        return lo + (self.next_u32() % (hi - lo + 1))

    def choice(self, seq):
        return seq[self.randint(0, len(seq) - 1)]

    def shuffle(self, seq):
        out = list(seq)
        for i in range(len(out) - 1, 0, -1):
            j = self.randint(0, i)
            out[i], out[j] = out[j], out[i]
        return out

    def chance(self, p):
        return self.next_float() < p

    def to_dict(self):
        return {"algo": "mulberry32", "seed": self.seed, "state": self.state}

    @classmethod
    def from_dict(cls, d):
        obj = cls(d.get("seed", 0))
        obj.state = _u32(d.get("state", obj.seed))
        return obj