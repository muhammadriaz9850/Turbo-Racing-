"""CameraController: smooth third-person chase and a showroom orbit."""
import math
import random

from ursina import Vec3, camera


class CameraController:
    def __init__(self):
        self._position = Vec3(0, 8, -30)
        self._orbit = 200.0
        camera.fov = 80
        camera.clip_plane_far = 1500

    def snap(self, car):
        self._position = self._chase_target(car)
        self.follow(car, 1.0)

    def _chase_target(self, car):
        fx, fz = car.forward()
        back = 11.5 + max(0.0, car.speed) * 0.04
        return Vec3(car.x - fx * back, 5.2, car.z - fz * back)

    def follow(self, car, dt):
        blend = 1 - math.exp(-8 * dt)
        self._position += (self._chase_target(car) - self._position) * blend
        shake = car.impact * 0.25 + (0.05 if car.nitro.active else 0.0)
        jitter = Vec3(random.uniform(-shake, shake), random.uniform(-shake, shake), 0)
        fx, fz = car.forward()
        self._aim(self._position + jitter, Vec3(car.x + fx * 7, 1.4, car.z + fz * 7))
        wanted_fov = 94 if car.nitro.active else 80
        camera.fov += (wanted_fov - camera.fov) * min(1.0, 5 * dt)

    def showcase(self, car, dt, shift=0.0):
        """Orbit the car; `shift` moves it sideways on screen to leave room for menus."""
        self._orbit += 16 * dt
        angle = math.radians(self._orbit)
        position = Vec3(car.x + math.sin(angle) * 10, 4.0, car.z + math.cos(angle) * 10)
        side = Vec3(math.cos(angle), 0, -math.sin(angle)) * shift
        camera.fov = 70
        self._aim(position, Vec3(car.x, 1.0, car.z) + side)

    def _aim(self, position, target):
        camera.world_position = position
        camera.look_at(target)
        camera.rotation_z = 0
