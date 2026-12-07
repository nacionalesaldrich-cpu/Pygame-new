"""Achievement system with persistent tracking and rewards."""
import settings as S
from systems.save_manager import SaveManager

ACHIEVEMENTS = {
    "first_victory": {"name": "First Victory", "desc": "Complete a full run.", "reward": 3},
    "weapon_collector": {"name": "Weapon Collector", "desc": "Discover 10 different weapons.", "reward": 2},
    "boss_slayer": {"name": "Boss Slayer", "desc": "Defeat 3 bosses.", "reward": 2},
    "treasure_hunter": {"name": "Treasure Hunter", "desc": "Discover 8 relics.", "reward": 2},
    "perfect_explorer": {"name": "Perfect Explorer", "desc": "Clear every room in a region without dying.", "reward": 2},
    "legendary_arsenal": {"name": "Legendary Arsenal", "desc": "Discover 3 legendary weapons.", "reward": 3},
    "dungeon_master": {"name": "Dungeon Master", "desc": "Defeat the Abyssal Monarch.", "reward": 5},
    "guild_veteran": {"name": "Guild Veteran", "desc": "Complete 10 runs.", "reward": 2},
    "executioner": {"name": "Executioner", "desc": "Defeat 500 enemies in total.", "reward": 3},
    "untouchable": {"name": "Untouchable", "desc": "Defeat a boss without taking damage.", "reward": 3},
}

LEGENDARY_WEAPONS = {"sunfork", "judgment_deagle", "abyss_ripper", "twin_hells", "void_cannon", "starfall_codex"}


class AchievementSystem:
    def __init__(self, save_manager):
        self.save = save_manager

    def unlocked(self, aid):
        return aid in self.save.get("achievements", [])

    def check_all(self, run_context=None):
        """Evaluate conditions; returns list of newly unlocked ids."""
        d = self.save.data
        new = []
        conds = {
            "first_victory": d["victories"] >= 1,
            "weapon_collector": len(d["weapons_discovered"]) >= 10,
            "boss_slayer": d["bosses_defeated"] >= 3,
            "treasure_hunter": len(d["relics_discovered"]) >= 8,
            "guild_veteran": d["total_runs"] >= 10,
            "executioner": d["enemies_defeated"] >= 500,
            "dungeon_master": "abyssal_monarch" in d["bosses_discovered"],
            "legendary_arsenal": len([w for w in d["weapons_discovered"] if w in LEGENDARY_WEAPONS]) >= 3,
        }
        if run_context:
            if run_context.get("perfect_run"):
                conds["perfect_explorer"] = True
            if run_context.get("no_hit_boss"):
                conds["untouchable"] = True
        for aid, ok in conds.items():
            if ok and not self.unlocked(aid):
                new.append(aid)
        for aid in new:
            self.save.data["achievements"].append(aid)
            self.save.data["talent_points"] += ACHIEVEMENTS[aid]["reward"]
        return new
