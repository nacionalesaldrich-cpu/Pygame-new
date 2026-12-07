"""Character unlock conditions, evaluated against persistent save data."""


UNLOCK_CONDITIONS = {
    "arcanist": ("Defeat the Bone Sovereign", lambda d: "bone_sovereign" in d["bosses_discovered"]),
    "shadow": ("Defeat 150 enemies in total", lambda d: d["enemies_defeated"] >= 150),
    "engineer": ("Defeat the Rootbound King", lambda d: "rootbound_king" in d["bosses_discovered"]),
    "warden": ("Complete a run with 3 different characters", lambda d: len(d["completed_with"]) >= 3),
}


def is_unlocked(char_id, save_data):
    if char_id in save_data.get("unlocked_characters", []):
        return True
    cond = UNLOCK_CONDITIONS.get(char_id)
    if cond is None:
        return True
    return cond[1](save_data)


def unlock_text(char_id):
    if char_id in UNLOCK_CONDITIONS:
        return UNLOCK_CONDITIONS[char_id][0]
    return ""


def check_unlocks(save_manager, notify=None):
    """Evaluate all unlock conditions; newly unlocked chars are appended. Returns new unlocks."""
    new = []
    d = save_manager.data
    for char_id, (_, cond) in UNLOCK_CONDITIONS.items():
        if char_id not in d["unlocked_characters"] and cond(d):
            d["unlocked_characters"].append(char_id)
            new.append(char_id)
    return new
