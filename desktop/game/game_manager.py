"""GameManager: owns the objects and switches between menu, race, pause and result."""
from ursina import Entity, application, camera, color, destroy, time

from . import ui
from .ai_car import AICar
from .camera import CameraController
from .config import ACCENT, AI_DRIVERS, BAD, CAR_MODELS, GOOD, MUTED
from .hud import HUD
from .player_car import PlayerCar
from .race_manager import RaceManager
from .track import RaceTrack

STAT_ROWS = [("TOP SPEED", "top"), ("ACCELERATION", "accel"), ("HANDLING", "turn"), ("GRIP", "grip")]


class GameManager(Entity):
    """An Entity so that Ursina calls update() and input() on it."""

    def __init__(self):
        super().__init__()
        self._track = RaceTrack()
        self._track.build()
        self._camera = CameraController()
        self._choice = 0
        self._screen = None
        self._player = None
        self._race = None
        self._hud = None
        self._state = None
        self._pending = False
        self._rows = []
        self._opponents = [AICar(name, self._track, paint, skill, lane)
                           for name, paint, skill, lane in AI_DRIVERS]
        for car in self._opponents:
            car.build_model()
        self._fade = Entity(parent=camera.ui, model="quad", scale=(4, 2), z=-20,
                            color=color.rgba(0, 0, 0, 1))
        self._fade_alpha = 1.0
        self._spawn_player()
        self.show_menu()

    # ---------- setup ----------
    def _spawn_player(self):
        if self._player:
            self._player.destroy()
        self._player = PlayerCar(self._track, CAR_MODELS[self._choice])
        self._player.build_model()
        self._race = RaceManager(self._track, self._player, self._opponents)

    def _switch(self, state, screen=None):
        if self._screen:
            destroy(self._screen)
        self._state, self._screen = state, screen
        if self._hud:
            self._hud.set_visible(state == "race")

    def _transition(self):
        self._fade_alpha = 1.0

    def _remove_hud(self):
        if self._hud:
            self._hud.destroy()
            self._hud = None

    # ---------- screens ----------
    def show_menu(self):
        self._remove_hud()
        self._race.start()
        screen = ui.new_screen()
        x = -ui.half_width() + 0.36
        ui.panel(screen, (x, 0), (0.6, 0.86))
        ui.label(screen, "TURBO", (x, 0.3), 5, ACCENT)
        ui.label(screen, "R A C I N G   3 D", (x, 0.2), 1.6)
        ui.button(screen, "PLAY", (x, 0.04), self.start_race, primary=True)
        ui.button(screen, "CAR SELECTION", (x, -0.06), self.show_car_select)
        ui.button(screen, "EXIT", (x, -0.16), application.quit)
        ui.label(screen, f"Selected: {CAR_MODELS[self._choice]['name']}", (x, -0.3), 1, MUTED)
        self._switch("menu", screen)

    def show_car_select(self):
        spec = CAR_MODELS[self._choice]
        screen = ui.new_screen()
        x = -ui.half_width() + 0.36
        ui.panel(screen, (x, 0), (0.6, 0.9))
        ui.label(screen, "CHOOSE YOUR CAR", (x, 0.38), 1.7, ACCENT)
        ui.button(screen, "PREV", (x - 0.23, 0.27), lambda: self._cycle(-1), width=0.09)
        ui.button(screen, "NEXT", (x + 0.23, 0.27), lambda: self._cycle(1), width=0.09)
        ui.label(screen, spec["name"], (x, 0.27), 1.8)
        for row, (title, key) in enumerate(STAT_ROWS):
            y = 0.17 - row * 0.085
            share = spec[key] / max(m[key] for m in CAR_MODELS)
            ui.label(screen, title, (x - 0.23, y), 0.9, MUTED, origin=(-0.5, 0))
            ui.panel(screen, (x, y - 0.035), (0.46, 0.014), color.rgb32(40, 50, 78), z=0.5)
            fill = ui.panel(screen, (x - 0.23, y - 0.035), (0.46 * share, 0.014), ACCENT, z=0)
            fill.origin_x = -0.5
        ui.button(screen, "RACE", (x, -0.23), self.start_race, primary=True)
        ui.button(screen, "BACK", (x, -0.33), self.show_menu)
        self._switch("select", screen)

    def _cycle(self, step):
        self._choice = (self._choice + step) % len(CAR_MODELS)
        # Rebuild next frame so we never destroy a button inside its own click.
        self._pending = True

    def start_race(self):
        self._remove_hud()
        self._race.start()
        self._hud = HUD(self._race)
        self._camera.snap(self._player)
        self._transition()
        self._switch("race")

    def pause(self):
        screen = ui.new_screen()
        ui.panel(screen, (0, 0), (0.5, 0.52))
        ui.label(screen, "PAUSED", (0, 0.18), 2.5, ACCENT)
        ui.button(screen, "RESUME", (0, 0.05), self.resume, primary=True)
        ui.button(screen, "RESTART", (0, -0.05), self.start_race)
        ui.button(screen, "MAIN MENU", (0, -0.15), self._back_to_menu)
        self._switch("paused", screen)

    def resume(self):
        self._switch("race")

    def _back_to_menu(self):
        self._transition()
        self.show_menu()

    def show_result(self):
        race = self._race
        won = race.player_won
        screen = ui.new_screen()
        ui.panel(screen, (0, 0), (0.8, 0.82))
        ui.label(screen, "YOU WIN!" if won else "YOU LOSE", (0, 0.31), 4, GOOD if won else BAD)
        ui.label(screen, f"You finished {ui.ordinal(race.position())}   |   Time "
                 f"{ui.format_time(race.player.finish_time)}   |   Best lap "
                 f"{ui.format_time(race.best_lap)}", (0, 0.21), 0.9)
        self._rows = [ui.label(screen, "", (-0.28, 0.11 - i * 0.055), 1.2, origin=(-0.5, 0))
                      for i in range(len(race.cars))]
        ui.button(screen, "RESTART", (0, -0.2), self.start_race, primary=True)
        ui.button(screen, "MAIN MENU", (0, -0.3), self._back_to_menu)
        self._switch("result", screen)
        self._fill_standings()

    def _fill_standings(self):
        for i, (row, car) in enumerate(zip(self._rows, self._race.standings())):
            result = ui.format_time(car.finish_time) if car.finish_time else "still racing"
            row.text = f"{i + 1}.   {car.name:<8}      {result}"
            row.color = ACCENT if car is self._race.player else MUTED

    # ---------- engine callbacks ----------
    def input(self, key):
        if key == "escape":
            if self._state == "race":
                self.pause()
            elif self._state == "paused":
                self.resume()
            elif self._state == "select":
                self.show_menu()

    def update(self):
        dt = min(time.dt, 0.1)
        if self._fade_alpha > 0:
            self._fade_alpha = max(0.0, self._fade_alpha - 2.5 * dt)
            self._fade.color = color.rgba(0, 0, 0, self._fade_alpha)
        if self._pending:
            self._pending = False
            self._spawn_player()
            self.show_car_select()
        if self._state in ("menu", "select"):
            self._camera.showcase(self._player, dt, shift=3.0)
        elif self._state in ("race", "result"):
            self._race.update(dt)
            self._camera.follow(self._player, dt)
            if self._state == "race":
                self._hud.update()
                if self._race.finished:
                    self.show_result()
            else:
                self._fill_standings()
