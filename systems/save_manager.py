"""Save manager: versioned JSON persistence with validation and defaults."""
import os
import json
import copy

import settings as S

SAVE_VERSION = 3


def default_save():
    return {
        "version": SAVE_VERSION,
        "unlocked_characters": ["vanguard", "gunslinger"],
        "talents": {},           # talent_id -> rank
        "talent_points": 0,
        "total_runs": 0,
        "victories": 0,
        "best_time": None,
        "enemies_defeated": 0,
        "bosses_defeated": 0,
        "total_gold_earned": 0,
        "weapons_discovered": [],
        "relics_discovered": [],
        "bosses_discovered": [],
        "achievements": [],
        "completed_with": [],
        "mastery": {},           # char_id -> {talent_name: rank}
        "settings": {"sfx_volume": 0.5, "music_volume": 0.4, "screen_shake": True},
        "stats": {"deaths": 0, "damage_dealt": 0, "damage_taken": 0, "coins_spent": 0,
                  "runs_finished": 0, "playtime": 0.0},
    }


class SaveManager:
    def __init__(self):
        self.data = default_save()
        self.load()

    def load(self):
        try:
            with open(S.SAVE_PATH, "r", encoding="utf-8") as f:
                loaded = json.load(f)
            if not isinstance(loaded, dict) or loaded.get("version", 0) > SAVE_VERSION:
                raise ValueError("incompatible save")
            base = default_save()
            # merge: keep defaults for missing keys, take loaded for known keys
            for key, val in loaded.items():
                if key in base:
                    if isinstance(base[key], dict) and isinstance(val, dict):
                        base[key].update(val)
                    else:
                        base[key] = val
            self.data = base
        except (OSError, ValueError):
            self.data = default_save()

    def save(self):
        try:
            os.makedirs(S.SAVE_DIR, exist_ok=True)
            with open(S.SAVE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.data, f, indent=2)
            return True
        except OSError:
            return False

    def get(self, key, default=None):
        return self.data.get(key, default)

    def set(self, key, value):
        self.data[key] = value

    def record_run(self, result):
        """result: dict with victory, time, gold, kills, boss, character, weapons, relics."""
        self.data["total_runs"] += 1
        self.data["stats"]["runs_finished"] += 1
        if result.get("victory"):
            self.data["victories"] += 1
            t = result.get("time")
            if t is not None and (self.data["best_time"] is None or t < self.data["best_time"]):
                self.data["best_time"] = t
            ch = result.get("character")
            if ch and ch not in self.data["completed_with"]:
                self.data["completed_with"].append(ch)
        self.data["enemies_defeated"] += result.get("kills", 0)
        self.data["total_gold_earned"] += result.get("gold", 0)
        for w in result.get("weapons", []):
            if w not in self.data["weapons_discovered"]:
                self.data["weapons_discovered"].append(w)
        for r in result.get("relics", []):
            if r not in self.data["relics_discovered"]:
                self.data["relics_discovered"].append(r)
        b = result.get("boss")
        if b and b not in self.data["bosses_discovered"]:
            self.data["bosses_discovered"].append(b)
            self.data["bosses_defeated"] += 1
        if not result.get("victory"):
            self.data["stats"]["deaths"] += 1
