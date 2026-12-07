"""DUNGEON BREAKERS - entry point."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def main():
    from engine.game import Game
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
