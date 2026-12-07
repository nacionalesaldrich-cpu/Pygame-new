"""DUNGEON BREAKERS - global settings and constants."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# Rendering
INTERNAL_W, INTERNAL_H = 640, 360
SCALE = 2
WINDOW_W, WINDOW_H = INTERNAL_W * SCALE, INTERNAL_H * SCALE
FPS = 60
TILE = 16

# Colors
COL_BG = (10, 10, 14)
COL_WHITE = (235, 235, 225)
COL_GREY = (130, 130, 140)
COL_DARK = (40, 40, 48)
COL_HP = (200, 50, 60)
COL_HP_BACK = (60, 18, 22)
COL_ARMOR = (90, 140, 200)
COL_MANA = (90, 120, 220)
COL_XP = (160, 200, 90)
COL_GOLD = (240, 190, 70)
COL_UI = (24, 26, 34)
COL_UI_LIGHT = (52, 56, 70)
COL_OUTLINE = (15, 15, 20)

RARITY_COLORS = {
    0: (180, 180, 180),  # Common
    1: (90, 200, 110),   # Uncommon
    2: (80, 150, 240),   # Rare
    3: (190, 90, 230),   # Epic
    4: (255, 180, 40),   # Legendary
}
RARITY_NAMES = ["Common", "Uncommon", "Rare", "Epic", "Legendary"]

# Gameplay
PLAYER_RADIUS = 5
DODGE_SPEED = 190
DODGE_TIME = 0.22
DODGE_COOLDOWN = 0.9
DODGE_IFRAMES = 0.30
HURT_IFRAMES = 0.6
MAX_RELICS = 6
MAX_WEAPON_UPGRADES = 5

REGIONS = [
    {"id": 0, "name": "The Forgotten Entrance", "biome": "entrance", "enemy_tier": 0},
    {"id": 1, "name": "The Hollow Forest", "biome": "forest", "enemy_tier": 1},
    {"id": 2, "name": "The Sunken Catacombs", "biome": "catacombs", "enemy_tier": 2},
    {"id": 3, "name": "The Crimson Caverns", "biome": "caverns", "enemy_tier": 3},
    {"id": 4, "name": "The Frozen Citadel", "biome": "citadel", "enemy_tier": 4},
    {"id": 5, "name": "The Ashen Fortress", "biome": "fortress", "enemy_tier": 5},
    {"id": 6, "name": "The Abyssal Core", "biome": "abyss", "enemy_tier": 6},
]

# Paths
SAVE_DIR = os.path.join(BASE_DIR, "saves")
SAVE_PATH = os.path.join(SAVE_DIR, "player_save.json")
DATA_DIR = os.path.join(BASE_DIR, "data")

FONT_NAME = "consolas"


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(v, lo, hi):
    return max(lo, min(hi, v))
