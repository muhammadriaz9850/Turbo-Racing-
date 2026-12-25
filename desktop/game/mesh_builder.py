"""Builds vertex-coloured low-poly meshes (one draw call, no asset files needed)."""
import math

from ursina import Mesh, Vec3, color

LIGHT = Vec3(0.4, 0.85, -0.35).normalized()


class MeshBuilder:
    def __init__(self):
        self.vertices, self.colors = [], []

    def triangle(self, a, b, c, rgb):
        self.vertices += [Vec3(*a), Vec3(*b), Vec3(*c)]
        self.colors += [color.rgb32(*(int(min(255, v)) for v in rgb))] * 3

    def quad(self, a, b, c, d, rgb):
        self.triangle(a, b, c, rgb)
        self.triangle(a, c, d, rgb)

    def box(self, center, size, rgb, yaw=0.0):
        """Axis box rotated by yaw, with baked directional shading."""
        cx, cy, cz = center
        hx, hy, hz = (s / 2 for s in size)
        sin, cos = math.sin(math.radians(yaw)), math.cos(math.radians(yaw))

        def rotate(x, y, z):
            return (x * cos + z * sin, y, -x * sin + z * cos)

        def point(x, y, z):
            rx, ry, rz = rotate(x * hx, y * hy, z * hz)
            return (cx + rx, cy + ry, cz + rz)

        faces = [
            ((0, 1, 0), [(-1, 1, -1), (-1, 1, 1), (1, 1, 1), (1, 1, -1)]),
            ((0, -1, 0), [(-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)]),
            ((1, 0, 0), [(1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)]),
            ((-1, 0, 0), [(-1, -1, -1), (-1, -1, 1), (-1, 1, 1), (-1, 1, -1)]),
            ((0, 0, 1), [(-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)]),
            ((0, 0, -1), [(-1, -1, -1), (-1, 1, -1), (1, 1, -1), (1, -1, -1)]),
        ]
        for normal, corners in faces:
            shade = 0.62 + 0.45 * max(0.0, Vec3(*rotate(*normal)).dot(LIGHT))
            self.quad(*(point(*c) for c in corners), [v * shade for v in rgb])

    def cone(self, center, radius, height, rgb, sides=7):
        cx, cy, cz = center
        ring = [(cx + radius * math.cos(math.tau * i / sides), cy,
                 cz + radius * math.sin(math.tau * i / sides)) for i in range(sides)]
        for i in range(sides):
            shade = 0.75 + 0.3 * (i % 3) / 2
            self.triangle(ring[i], (cx, cy + height, cz), ring[(i + 1) % sides],
                          [v * shade for v in rgb])

    def mesh(self):
        return Mesh(vertices=self.vertices, colors=self.colors, mode="triangle")
