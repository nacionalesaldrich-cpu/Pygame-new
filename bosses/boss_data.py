"""Boss factory: creates bosses from data by region, with fallbacks covered."""
from engine.asset_manager import AssetManager
from bosses.boss_base import Boss

REGION_BOSS = {
    0: "rootbound_king", 1: "rootbound_king", 2: "bone_sovereign",
    3: "crimson_maw", 4: "frost_colossus", 5: "ashen_tyrant", 6: "abyssal_monarch",
}


def create_boss(region_id, x, y, scene, tier_scale=1.0):
    am = AssetManager.get()
    bid = REGION_BOSS.get(region_id)
    if region_id == 0:
        # entrance region gets the Hollow Architect as its guardian
        bid = "hollow_architect"
    data = am.data["bosses"].get(bid)
    if not data:
        # fallback: first boss in data
        bid = next(iter(am.data["bosses"]))
        data = am.data["bosses"][bid]
    return Boss(bid, data, x, y, scene, tier_scale)
