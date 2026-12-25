"""HUD: speedometer, nitro bar, race info, minimap and countdown."""
import math

from ursina import Entity, Mesh, Vec3, camera, color, destroy

from .config import ACCENT, BAD, KMH_PER_UNIT, MUTED, NITRO, TEXT
from .ui import format_time, half_width, label, ordinal, panel

DIAL_MAX = 300


class HUD:
    def __init__(self, race):
        self._race = race
        self.root = Entity(parent=camera.ui)
        edge = half_width()
        self._build_info(edge)
        self._build_speedometer(edge)
        self._build_nitro()
        self._build_minimap(edge)
        self._countdown = label(self.root, "", (0, 0.12), 6, ACCENT)
        self._notice = label(self.root, "", (0, 0.27), 2, BAD)
        label(self.root, "W/S drive   A/D steer   SPACE brake   SHIFT nitro   ESC pause",
              (0, -0.475), 0.75, MUTED)

    def _build_info(self, edge):
        x = -edge + 0.15
        panel(self.root, (x, 0.39), (0.26, 0.17))
        self._position = label(self.root, "", (x, 0.425), 2.6, ACCENT)
        self._lap = label(self.root, "", (x, 0.355), 1.2)
        x = edge - 0.17
        panel(self.root, (x, 0.39), (0.3, 0.17))
        self._time = label(self.root, "", (x, 0.43), 1.8)
        self._lap_time = label(self.root, "", (x, 0.375), 0.9, MUTED)
        self._best = label(self.root, "", (x, 0.34), 0.9, MUTED)

    def _build_speedometer(self, edge):
        dial = Entity(parent=self.root, position=(edge - 0.19, -0.29))
        Entity(parent=dial, model="circle", color=color.rgba32(12, 16, 28, 215), scale=0.34, z=1)
        for i in range(11):
            angle = math.radians(-135 + i * 27)
            Entity(parent=dial, model="quad", scale=(0.005, 0.02), rotation_z=-135 + i * 27,
                   position=(math.sin(angle) * 0.148, math.cos(angle) * 0.148),
                   color=BAD if i >= 8 else TEXT)
        self._needle = Entity(parent=dial, z=-0.5)
        Entity(parent=self._needle, model="quad", scale=(0.006, 0.05), y=0.11, color=ACCENT)
        self._speed = label(dial, "0", (0, 0.005), 2.4)
        label(dial, "KM/H", (0, -0.055), 0.8, MUTED)

    def _build_nitro(self):
        panel(self.root, (0, -0.415), (0.5, 0.055))
        self._nitro = Entity(parent=self.root, model="quad", origin=(-0.5, 0),
                             position=(-0.16, -0.415), scale=(0.39, 0.022), color=NITRO)
        label(self.root, "NITRO", (-0.205, -0.415), 0.8, NITRO)

    def _build_minimap(self, edge):
        points = self._race.track.points
        xs, zs = [p[0] for p in points], [p[1] for p in points]
        self._map_center = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
        self._map_scale = 0.22 / max(max(xs) - min(xs), max(zs) - min(zs))
        origin = Entity(parent=self.root, position=(-edge + 0.16, -0.31))
        panel(origin, (0, 0), (0.26, 0.28))
        line = [Vec3(*self._map_point(*p), 0) for p in points + points[:1]]
        Entity(parent=origin, model=Mesh(vertices=line, mode="line", thickness=4), color=MUTED)
        self._dots = [
            (car, Entity(parent=origin, model="circle", z=-0.5 - (car is self._race.player) * 0.1,
                         scale=0.018 if car is self._race.player else 0.013,
                         color=color.rgb32(*car.paint)))
            for car in self._race.cars
        ]

    def _map_point(self, x, z):
        return ((x - self._map_center[0]) * self._map_scale,
                (z - self._map_center[1]) * self._map_scale)

    def update(self):
        race, player = self._race, self._race.player
        self._position.text = f"{ordinal(race.position())} / {len(race.cars)}"
        self._lap.text = f"LAP {race.current_lap()} / {race.laps}"
        self._time.text = format_time(race.time)
        self._lap_time.text = f"LAP   {format_time(race.current_lap_time)}"
        self._best.text = f"BEST  {format_time(race.best_lap)}"
        kmh = abs(player.speed) * KMH_PER_UNIT
        self._speed.text = str(int(kmh))
        self._needle.rotation_z = -135 + 270 * min(1.0, kmh / DIAL_MAX)
        self._nitro.scale_x = max(0.001, 0.39 * player.nitro.fraction)
        for car, dot in self._dots:
            dot.x, dot.y = self._map_point(car.x, car.z)
        if race.countdown > 0:
            self._countdown.text = str(math.ceil(race.countdown))
        else:
            self._countdown.text = "GO!" if race.time < 0.9 else ""
        self._notice.text = "WRONG WAY!" if player.wrong_way and race.time > 1 else ""

    def set_visible(self, visible):
        self.root.enabled = visible

    def destroy(self):
        destroy(self.root)
