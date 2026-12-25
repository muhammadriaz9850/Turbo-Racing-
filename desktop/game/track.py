"""RaceTrack: centreline geometry (used by physics and AI) plus its 3D scenery."""
import math
import random

from ursina import Entity, color, destroy

from .config import ROAD_HALF_WIDTH
from .mesh_builder import MeshBuilder

# Closed loop control points (x, z). The start line is at the first point.
CONTROL_POINTS = [(0, 0), (0, 70), (20, 125), (75, 150), (140, 140), (165, 95),
                  (130, 55), (145, 5), (195, -25), (190, -90), (130, -115),
                  (50, -100), (8, -60)]
SCALE = 1.25
SPACING = 2.0


def _catmull_rom(p0, p1, p2, p3, t):
    return tuple(0.5 * (2 * b + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t
                        + (-a + 3 * b - 3 * c + d) * t ** 3)
                 for a, b, c, d in zip(p0, p1, p2, p3))


class RaceTrack:
    def __init__(self, half_width=ROAD_HALF_WIDTH):
        self.half_width = half_width
        self.points = self._resample(self._spline())
        self.count = len(self.points)
        self.segment = self.length / self.count
        self._entities = []

    # ---------- geometry ----------
    def _spline(self):
        pts = [(x * SCALE, z * SCALE) for x, z in CONTROL_POINTS]
        n = len(pts)
        return [_catmull_rom(*(pts[(i + k - 1) % n] for k in range(4)), step / 40)
                for i in range(n) for step in range(40)]

    def _resample(self, dense):
        dense = dense + [dense[0]]
        distances = [0.0]
        for a, b in zip(dense, dense[1:]):
            distances.append(distances[-1] + math.dist(a, b))
        self.length = distances[-1]
        count = int(self.length / SPACING)
        result, j = [], 0
        for i in range(count):
            target = i * self.length / count
            while distances[j + 1] < target:
                j += 1
            t = (target - distances[j]) / (distances[j + 1] - distances[j])
            result.append(tuple(a + (b - a) * t for a, b in zip(dense[j], dense[j + 1])))
        return result

    def tangent(self, index):
        a, b = self.points[(index - 1) % self.count], self.points[(index + 1) % self.count]
        dx, dz = b[0] - a[0], b[1] - a[1]
        size = math.hypot(dx, dz)
        return dx / size, dz / size

    def right(self, index):
        tx, tz = self.tangent(index)
        return tz, -tx

    def heading(self, index):
        tx, tz = self.tangent(index)
        return math.degrees(math.atan2(tx, tz))

    def point_at(self, distance, lateral=0.0):
        """World (x, z) at arc length `distance`, shifted sideways by `lateral`."""
        exact = (distance % self.length) / self.segment
        i = int(exact) % self.count
        t = exact - int(exact)
        a, b = self.points[i], self.points[(i + 1) % self.count]
        rx, rz = self.right(i)
        return (a[0] + (b[0] - a[0]) * t + rx * lateral,
                a[1] + (b[1] - a[1]) * t + rz * lateral)

    def project(self, x, z, hint=None):
        """Return (index, arc_length, lateral). A hint limits the search to nearby points."""
        indices = range(self.count) if hint is None else \
            ((hint + k) % self.count for k in range(-12, 13))
        i = min(indices, key=lambda n: (self.points[n][0] - x) ** 2 + (self.points[n][1] - z) ** 2)
        tx, tz = self.tangent(i)
        dx, dz = x - self.points[i][0], z - self.points[i][1]
        return i, (i * self.segment + dx * tx + dz * tz) % self.length, dx * tz - dz * tx

    def curvature(self, distance, span=8.0):
        i = int((distance % self.length) / self.segment)
        step = max(1, int(span / self.segment))
        turn = (self.heading((i + step) % self.count) - self.heading(i) + 180) % 360 - 180
        return abs(math.radians(turn)) / (step * self.segment)

    # ---------- scenery ----------
    def build(self):
        """Create the visuals once; physics works without calling this."""
        if self._entities:
            return
        builder = MeshBuilder()
        self._build_road(builder)
        self._build_start(builder)
        self._build_scenery(builder)
        self._entities = [
            Entity(model="plane", scale=1400, color=color.rgb32(62, 135, 62),
                   position=(120, -0.05, 20)),
            Entity(model=builder.mesh(), double_sided=True),
        ]

    def destroy(self):
        for entity in self._entities:
            destroy(entity)
        self._entities = []

    def _edge(self, index, lateral, height):
        x, z = self.points[index]
        rx, rz = self.right(index)
        return x + rx * lateral, height, z + rz * lateral

    def _strip(self, builder, i, j, inner, outer, y, rgb):
        builder.quad(self._edge(i, inner, y), self._edge(j, inner, y),
                     self._edge(j, outer, y), self._edge(i, outer, y), rgb)

    def _build_road(self, builder):
        half = self.half_width
        for i in range(self.count):
            j = (i + 1) % self.count
            self._strip(builder, i, j, -half, half, 0.02,
                        (58, 60, 68) if i % 8 < 4 else (63, 65, 73))
            if i % 6 < 3:
                self._strip(builder, i, j, -0.2, 0.2, 0.04, (235, 235, 235))
            stripe = (220, 45, 45) if i % 4 < 2 else (240, 240, 240)
            for side in (-1, 1):
                self._strip(builder, i, j, side * (half - 1.0), side * half, 0.05, stripe)
                wall = side * (half + 0.3)
                builder.quad(self._edge(i, wall, 0), self._edge(j, wall, 0),
                             self._edge(j, wall, 1.1), self._edge(i, wall, 1.1), stripe)

    def _build_start(self, builder):
        half = self.half_width
        heading = self.heading(0)
        cell = half * 2 / 12
        for row in range(2):
            for col in range(12):
                x, z = self.point_at(row * 1.5, -half + cell * (col + 0.5))
                shade = 245 if (row + col) % 2 else 20
                builder.box((x, 0.06, z), (cell, 0.02, 1.5), (shade,) * 3, heading)
        for side in (-1, 1):
            x, z = self.point_at(0, side * (half + 1.2))
            builder.box((x, 4, z), (0.9, 8, 0.9), (200, 200, 210), heading)
        x, z = self.point_at(0)
        builder.box((x, 8.4, z), (half * 2 + 3.3, 1.6, 0.8), (25, 30, 50), heading)
        for k in range(10):
            x, z = self.point_at(-0.5, -half + 1 + k * (half * 2 - 2) / 9)
            builder.box((x, 8.4, z), (0.9, 0.9, 0.2), (255, 184, 0), heading)
        # Grandstand with crowd beside the start straight
        rng = random.Random(3)
        for tier in range(5):
            x, z = self.point_at(22, -(half + 7 + tier * 2.2))
            builder.box((x, 0.6 + tier * 0.6, z), (2.2, 1.2 + tier * 1.2, 34), (150, 155, 170), heading)
            for seat in range(26):
                sx, sz = self.point_at(7 + seat * 1.25, -(half + 7 + tier * 2.2))
                builder.box((sx, 1.7 + tier * 1.2, sz), (0.6, 0.9, 0.6),
                            rng.choice([(230, 60, 60), (60, 120, 230), (240, 200, 50), (240, 240, 240)]))

    def _build_scenery(self, builder):
        rng = random.Random(7)
        placed = 0
        while placed < 260:
            x, z = rng.uniform(-80, 320), rng.uniform(-220, 260)
            nearest = min(math.dist((x, z), p) for p in self.points[::2])
            if nearest < self.half_width + 7 or (-30 < x < -5 and -5 < z < 50):
                continue
            size = rng.uniform(0.8, 1.6)
            builder.box((x, size, z), (0.6, 2 * size, 0.6), (105, 70, 40))
            builder.cone((x, 1.5 * size, z), 2.2 * size, 3.5 * size, (30, 105, 55))
            builder.cone((x, 3.0 * size, z), 1.6 * size, 3.0 * size, (40, 125, 62))
            placed += 1
        for i in range(18):  # distant mountains
            angle = math.tau * i / 18
            builder.cone((120 + 420 * math.cos(angle), -2, 20 + 420 * math.sin(angle)),
                         rng.uniform(75, 120), rng.uniform(40, 85), (95, 115, 150), sides=9)

