"""Damage calculation and status effects (burn, slow, poison, bleed, stun)."""
import math


def compute_damage(base, crit_chance, crit_mult, dmg_mult=1.0, target_armor=0,
                   execute_mult=1.0, low_hp_mult=1.0, elemental=False, elemental_mult=1.0):
    """Returns (damage, is_crit)."""
    total = base * dmg_mult
    if elemental:
        total *= elemental_mult
    crit = False
    if crit_chance > 0 and _roll_crit(crit_chance):
        total *= crit_mult
        crit = True
    total *= execute_mult * low_hp_mult
    if target_armor > 0:
        total *= 100.0 / (100.0 + target_armor * 8.0)
    return max(1, int(round(total))), crit


def _roll_crit(chance):
    # deterministic-ish check done by caller math; use random here
    import random
    return random.random() < chance


class StatusEffect:
    """Timed effect on an entity: kind in burn/slow/poison/bleed/stun/shield_break."""
    def __init__(self, kind, duration, power):
        self.kind = kind
        self.duration = duration
        self.power = power

    def tick(self, dt):
        """Returns damage this tick (DoT) or None."""
        self.duration -= dt
        if self.kind in ("burn", "poison", "bleed"):
            return self.power  # damage per second
        return None


class StatusContainer:
    def __init__(self):
        self.effects = {}

    def apply(self, kind, duration, power):
        if kind == "stun":
            self.effects["stun"] = StatusEffect("stun", duration, power)
            return
        if kind in self.effects:
            e = self.effects[kind]
            e.duration = max(e.duration, duration)
            e.power = max(e.power, power)
        else:
            self.effects[kind] = StatusEffect(kind, duration, power)

    def has(self, kind):
        return kind in self.effects and self.effects[kind].duration > 0

    def get(self, kind):
        return self.effects.get(kind) if self.has(kind) else None

    def update(self, dt):
        """Advance effects and return damage for the portion of time they were active."""
        dots = []
        dt = max(0.0, float(dt))
        for k in list(self.effects):
            e = self.effects[k]
            active_dt = min(dt, max(0.0, e.duration))
            dmg = e.tick(dt)
            if dmg is not None and active_dt > 0:
                dots.append((k, dmg * active_dt))
            if e.duration <= 0:
                del self.effects[k]
        return dots  # list of (kind, damage_amount)

    def speed_mult(self):
        m = 1.0
        if self.has("slow"):
            m *= max(0.2, 1.0 - self.effects["slow"].power)
        return m

    def clear(self):
        self.effects.clear()


