"""Weapon instance: wraps weapon data with upgrade level and runtime state."""
import math

from engine.asset_manager import AssetManager
import settings as S


class Weapon:
    UPGRADES = ["dmg", "rate", "mag", "reload", "proj"]

    def __init__(self, wid):
        am = AssetManager.get()
        self.wid = wid
        d = am.data["weapons"].get(wid)
        if not d:
            raise ValueError("Unknown weapon id: %s" % wid)
        self.data = d
        self.level = 0  # upgrade level 0..5
        self.upgrades = []  # list of upgrade keys applied
        self.ammo = self.mag_size
        self.reload_timer = 0.0
        self.cooldown = 0.0
        self.twin_flip = False  # for twin weapons

    # ---------- derived stats ----------
    def _bonus(self, key, per=0.12):
        return self.level * per

    @property
    def name(self):
        return self.data["name"]

    @property
    def cat(self):
        return self.data["cat"]

    @property
    def rarity(self):
        return self.data.get("rarity", 0)

    @property
    def dmg(self):
        return self.data["dmg"] * (1 + 0.15 * self.level)

    @property
    def rate(self):
        base = self.data["rate"] * (1 + 0.10 * self.level)
        return base

    @property
    def mag_size(self):
        m = self.data.get("mag", 0)
        return int(m * (1 + 0.20 * self.level)) if m else 0

    @property
    def reload_time(self):
        return self.data.get("reload", 0) * (1 - 0.08 * self.level)

    @property
    def pcount(self):
        extra = 1 if (self.level >= 4 and "proj" in self.upgrades) else 0
        return self.data.get("pcount", 1) + extra

    @property
    def effect(self):
        return self.data.get("effect", "none")

    def description(self):
        d = self.data["desc"]
        if self.level:
            d += " [Upgraded +%d]" % self.level
        return d

    # ---------- upgrades ----------
    def available_upgrades(self):
        return [u for u in self.UPGRADES if u not in self.upgrades]

    def apply_upgrade(self, key):
        if key in self.UPGRADES and key not in self.upgrades and self.level < S.MAX_WEAPON_UPGRADES:
            self.upgrades.append(key)
            self.level += 1
            self.ammo = self.mag_size
            return True
        return False

    # ---------- firing ----------
    def try_fire(self, dt):
        """Advance cooldowns; returns True if can fire this frame."""
        self.cooldown -= dt
        if self.reload_timer > 0:
            self.reload_timer -= dt
            if self.reload_timer <= 0:
                self.ammo = self.mag_size
            return False
        if self.cooldown > 0:
            return False
        if self.mag_size and self.ammo <= 0:
            return False
        return True

    def consume(self, fire_rate_mult=1.0):
        interval = 1.0 / max(0.05, self.rate * fire_rate_mult)
        self.cooldown = interval
        if self.mag_size:
            self.ammo -= 1

    def start_reload(self, mult=1.0):
        if self.mag_size and self.ammo < self.mag_size and self.reload_timer <= 0:
            self.reload_timer = self.reload_time * mult
            return True
        return False

    @property
    def reloading(self):
        return self.reload_timer > 0

    def spread_dirs(self, aim, spread_mult=1.0):
        """Return list of (angle, speed) for projectiles this shot."""
        spread = math.radians(self.data.get("spread", 0) * spread_mult)
        n = self.pcount
        angles = []
        base = aim
        if n == 1:
            angles.append(base)
        else:
            for i in range(n):
                t = (i / (n - 1)) - 0.5 if n > 1 else 0
                angles.append(base + t * spread * 2)
        return angles
