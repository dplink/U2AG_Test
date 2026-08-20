"""Farm loop: plant -> grow -> mature -> harvest; mature crops retain N turns."""


class Crop:
    def __init__(self, kind, planted_turn, grows_turns):
        self.kind = kind
        self.planted_turn = planted_turn
        self.grown_at = planted_turn
        self.matures_at = planted_turn + grows_turns

    def mature(self):
        return self.grown_at >= self.matures_at

    def wilted(self, retain_turns):
        return self.grown_at > self.matures_at + retain_turns

    def to_dict(self):
        return {
            "kind": self.kind,
            "planted_turn": self.planted_turn,
            "grown_at": self.grown_at,
            "matures_at": self.matures_at,
        }

    @classmethod
    def from_dict(cls, d):
        c = cls(d["kind"], d["planted_turn"], 0)
        c.grown_at = d["grown_at"]
        c.matures_at = d["matures_at"]
        return c


def _seed(kind):
    return f"{kind}_seed"


def plant(game, x, y, crop_kind):
    crop_def = game.content.crops[crop_kind]
    game.inventory[_seed(crop_kind)] -= 1
    if game.inventory[_seed(crop_kind)] <= 0:
        del game.inventory[_seed(crop_kind)]
    tile = game.map.tile(x, y)
    tile.crop = Crop(crop_kind, game.turn, crop_def["grows_turns"])
    game.events.record(game.turn, "plant", x=x, y=y, crop=crop_kind)


def harvest(game, x, y):
    tile = game.map.tile(x, y)
    kind = tile.crop.kind
    game.inventory[kind] = game.inventory.get(kind, 0) + 1
    game.events.record(game.turn, "harvest", x=x, y=y, crop=kind, gain={kind: 1})
    tile.crop = None


def advance_growth(game):
    retain = game.content.crops_meta.get("retain_turns_default", 3)
    for t in game.map.revealed_tiles():
        c = t.crop
        if c is None:
            continue
        c.grown_at += 1
        if c.wilted(retain):
            game.events.record(game.turn, "wilt", x=t.x, y=t.y, crop=c.kind)
            t.crop = None