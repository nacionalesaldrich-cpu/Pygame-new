"""Talent tree: permanent progression with prerequisites and rank limits."""
import json
import os

import settings as S
from engine.asset_manager import AssetManager


class TalentTree:
    def __init__(self, save_manager):
        self.save = save_manager
        data = AssetManager.get().data.get("talents", {})
        self.talents = data.get("talents", {})
        self.branches = data.get("branches", [])

    def rank(self, tid):
        return self.save.get("talents", {}).get(tid, 0)

    def points(self):
        return self.save.get("talent_points", 0)

    def can_purchase(self, tid):
        t = self.talents.get(tid)
        if not t:
            return False, "Unknown talent"
        if self.rank(tid) >= t["max"]:
            return False, "Max rank reached"
        # prerequisites: at least rank 1 in each requirement
        for req in t["req"]:
            if req not in self.talents or self.rank(req) < 1:
                return False, "Requires %s" % self.talents[req]["name"] if req in self.talents else "Missing requirement"
        cost = self.cost_for(self.rank(tid) + 1)
        if self.points() < cost:
            return False, "Not enough points (%d needed)" % cost
        return True, ""

    def cost_for(self, next_rank):
        if next_rank <= 3:
            return 1
        return 2

    def purchase(self, tid):
        ok, _ = self.can_purchase(tid)
        if not ok:
            return False
        cost = self.cost_for(self.rank(tid) + 1)
        talents = self.save.get("talents", {})
        talents[tid] = self.rank(tid) + 1
        self.save.set("talents", talents)
        self.save.set("talent_points", self.points() - cost)
        return True

    def bonus_for(self, stat):
        """Sum a stat effect across all purchased talents."""
        total = 0.0
        for tid, rank in self.save.get("talents", {}).items():
            t = self.talents.get(tid)
            if t and stat in t["effect"]:
                total += t["effect"][stat] * rank
        return total
