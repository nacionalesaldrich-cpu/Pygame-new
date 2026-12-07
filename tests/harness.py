"""Shared test harness: headless pygame init and temp save isolation."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

import settings as S


def init():
    pygame.init()
    pygame.display.set_mode((1, 1))


def fresh_save(tmpdir):
    """Point the save manager at a temp file and return it."""
    from systems.save_manager import SaveManager
    S.SAVE_DIR = tmpdir
    S.SAVE_PATH = os.path.join(tmpdir, "player_save.json")
    return SaveManager()


def fresh_talents(save):
    from progression.talent_tree import TalentTree
    return TalentTree(save)
