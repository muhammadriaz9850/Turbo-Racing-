"""Turbo Racing 3D - run with: python main.py"""
from pathlib import Path

from ursina import Ursina, application, window

from game.config import SKY
from game.game_manager import GameManager


def create_app():
    application.asset_folder = Path(__file__).resolve().parent
    app = Ursina(title="Turbo Racing 3D", size=(1280, 720), borderless=False,
                 fullscreen=False, development_mode=False, vsync=True)
    window.color = SKY
    window.exit_button.visible = False
    window.exit_button.enabled = False
    window.fps_counter.enabled = False
    return app


if __name__ == "__main__":
    application_instance = create_app()
    GameManager()
    application_instance.run()
