"""Car: abstract base with shared physics, collisions, progress and 3D model."""
import math
from abc import ABC, abstractmethod
from typing import NamedTuple

from ursina import Entity, destroy

from .config import CAR_RADIUS
from .mesh_builder import MeshBuilder
from .nitro import NitroSystem


class Controls(NamedTuple):
    throttle: float = 0.0   # +1 accelerate, -1 reverse
    steer: float = 0.0      # +1 right, -1 left
    brake: bool = False
    nitro: bool = False


def angle_difference(target, current):
    return (target - current + 180) % 360 - 180


class Car(ABC):
    REVERSE_SPEED = 15.0
    BRAKE_FORCE = 45.0
    DRAG = 6.0
    SCRAPE_SPEED = 0.55  # share of top speed kept while touching a barrier
    SCRAPE_DRAG = 40.0
    AXLE = 1.15  # distance of the collision circles from the centre

    def __init__(self, name, track, paint, top_speed, accel, turn_rate, grip):
        self.name = name
        self.track = track
        self.paint = paint
        self._top_speed, self._accel = top_speed, accel
        self._turn_rate, self._grip = turn_rate, grip
        self.nitro = NitroSystem()
        self._entity = self._flames = None
        self.reset(0.0, 0.0)

    # ---------- polymorphic hook ----------
    @abstractmethod
    def read_controls(self, dt) -> Controls:
        """Each driver type decides its own inputs."""

    # ---------- state ----------
    @property
    def speed(self):
        return self._speed

    @property
    def top_speed(self):
        return self._top_speed

    def forward(self, angle=None):
        rad = math.radians(self.heading if angle is None else angle)
        return math.sin(rad), math.cos(rad)

    def reset(self, distance, lateral):
        """Place the car on the grid; `distance` <= 0 means behind the start line."""
        self.x, self.z = self.track.point_at(distance, lateral)
        self._index, self._last_s, self.lateral = self.track.project(self.x, self.z)
        self.heading = self._travel = self.track.heading(self._index)
        self._speed = 0.0
        self._steer = 0.0
        self.distance = distance
        self.finish_time = None
        self.impact = 0.0
        self.nitro.reset()
        self.sync_model()

    # ---------- simulation ----------
    def update(self, dt):
        controls = self.read_controls(dt)
        self.impact = max(0.0, self.impact - 3 * dt)
        self.nitro.update(dt, controls.nitro and controls.throttle > 0)
        self._apply_engine(controls, dt)
        self._apply_steering(controls, dt)
        dx, dz = self.forward(self._travel)
        self.x += dx * self._speed * dt
        self.z += dz * self._speed * dt
        self._collide_walls(dt)
        self._update_progress()

    def _apply_engine(self, controls, dt):
        boost = self.nitro.active
        limit = self._top_speed * (NitroSystem.SPEED_BONUS if boost else 1.0)
        v = self._speed
        if controls.brake:
            v = _approach(v, 0.0, self.BRAKE_FORCE * dt)
        elif controls.throttle > 0:
            if v < 0:
                v = _approach(v, 0.0, self.BRAKE_FORCE * dt)
            elif v < limit:
                power = self._accel * (NitroSystem.ACCEL_BONUS if boost else 1.0)
                v = min(limit, v + power * (1 - 0.65 * v / limit) * controls.throttle * dt)
        elif controls.throttle < 0:
            if v > 0:
                v = _approach(v, 0.0, self.BRAKE_FORCE * 0.8 * dt)
            else:
                v = max(-self.REVERSE_SPEED, v - self._accel * 0.6 * dt)
        else:
            v = _approach(v, 0.0, self.DRAG * dt)
        if v > limit:  # bleed off speed after nitro ends
            v = _approach(v, limit, 16 * dt)
        self._speed = v

    def _apply_steering(self, controls, dt):
        self._steer += (controls.steer - self._steer) * min(1.0, 9 * dt)
        v = self._speed
        authority = min(1.0, abs(v) / 9) * (1 - 0.35 * min(1.0, abs(v) / self._top_speed))
        self.heading += self._steer * self._turn_rate * authority * math.copysign(1, v) * dt
        # Velocity direction lags the nose slightly: a light, controllable drift.
        self._travel += angle_difference(self.heading, self._travel) * min(1.0, self._grip * dt)

    def _collide_walls(self, dt):
        limit = self.track.half_width - CAR_RADIUS
        for offset in (self.AXLE, -self.AXLE):
            fx, fz = self.forward()
            px, pz = self.x + fx * offset, self.z + fz * offset
            index, _, lateral = self.track.project(px, pz, self._index)
            overlap = abs(lateral) - limit
            if overlap <= 0:
                continue
            side = math.copysign(1, lateral)
            rx, rz = self.track.right(index)
            self.x -= rx * side * overlap
            self.z -= rz * side * overlap
            dx, dz = self.forward(self._travel)
            into = (dx * rx + dz * rz) * side * math.copysign(1, self._speed)
            scrape_limit = self.SCRAPE_SPEED * self._top_speed
            if abs(self._speed) > scrape_limit:  # rubbing a barrier always costs speed
                self._speed = math.copysign(
                    max(scrape_limit, abs(self._speed) - self.SCRAPE_DRAG * dt), self._speed)
            if into > 0:
                if into > 0.25 and self.impact <= 0 and abs(self._speed) > 8:
                    self._speed *= 1 - 0.6 * into
                    self.impact = 1.0
                self._speed *= 1 - min(1.0, 1.2 * into * dt)
                # Deflect along the wall so the car slides instead of sticking.
                along = self.track.heading(index)
                if abs(angle_difference(along, self.heading)) > 90:
                    along += 180
                turn = angle_difference(along, self.heading) * min(1.0, 5 * dt)
                self.heading += turn
                self._travel += angle_difference(along, self._travel) * min(1.0, 8 * dt)

    def collide(self, other):
        """Push two overlapping cars apart and exchange momentum."""
        if math.hypot(other.x - self.x, other.z - self.z) > 2 * (self.AXLE + CAR_RADIUS):
            return False
        best = None
        for a in (self.AXLE, -self.AXLE):
            for b in (other.AXLE, -other.AXLE):
                (ax, az), (bx, bz) = self.forward(), other.forward()
                dx = other.x + bx * b - self.x - ax * a
                dz = other.z + bz * b - self.z - az * a
                gap = math.hypot(dx, dz)
                if best is None or gap < best[0]:
                    best = gap, dx, dz
        gap, dx, dz = best
        if gap >= 2 * CAR_RADIUS:
            return False
        nx, nz = (dx / gap, dz / gap) if gap > 1e-6 else (1.0, 0.0)
        push = (2 * CAR_RADIUS - gap) / 2
        self.x, self.z = self.x - nx * push, self.z - nz * push
        other.x, other.z = other.x + nx * push, other.z + nz * push
        (ax, az), (bx, bz) = self.forward(self._travel), other.forward(other._travel)
        a_n, b_n = ax * nx + az * nz, bx * nx + bz * nz
        closing = self._speed * a_n - other._speed * b_n
        if closing > 0:
            self._speed -= 0.6 * closing * a_n
            other._speed += 0.6 * closing * b_n
            if closing > 5:
                self.impact = other.impact = 1.0
        return True

    def _update_progress(self):
        self._index, s, self.lateral = self.track.project(self.x, self.z, self._index)
        half = self.track.length / 2
        self.distance += (s - self._last_s + half) % self.track.length - half
        self._last_s = s

    @property
    def wrong_way(self):
        return abs(angle_difference(self.track.heading(self._index), self.heading)) > 110

    # ---------- visuals ----------
    def build_model(self):
        body, flames = MeshBuilder(), MeshBuilder()
        paint = self.paint
        body.box((0, 0.65, 0), (2.1, 0.55, 4.2), paint)
        body.box((0, 0.95, 1.45), (1.9, 0.2, 1.2), paint)
        body.box((0, 1.15, -0.35), (1.6, 0.55, 1.8), (35, 45, 70))        # glass
        body.box((0, 1.47, -0.45), (1.62, 0.12, 1.2), paint)              # roof
        body.box((0, 1.0, 1.2), (0.45, 0.14, 1.75), (245, 245, 245))      # stripe
        body.box((0, 1.42, -1.95), (2.2, 0.12, 0.55), (25, 25, 30))       # spoiler
        for x in (-0.75, 0.75):
            body.box((x, 1.15, -1.95), (0.12, 0.5, 0.25), (25, 25, 30))
            body.box((x, 0.72, 2.12), (0.45, 0.18, 0.06), (255, 250, 190))
            body.box((x, 0.72, -2.12), (0.45, 0.18, 0.06), (255, 30, 30))
            flames.box((x * 0.6, 0.55, -2.7), (0.3, 0.25, 1.1), (0, 210, 255))
            flames.box((x * 0.6, 0.55, -2.4), (0.18, 0.18, 0.8), (255, 255, 255))
            for z in (-1.35, 1.4):
                body.box((x * 1.45, 0.45, z), (0.45, 0.9, 0.9), (22, 22, 26))
                body.box((x * 1.76, 0.45, z), (0.06, 0.45, 0.45), (190, 195, 205))
        self._entity = Entity(model=body.mesh(), double_sided=True)
        Entity(parent=self._entity, model="quad", rotation_x=90, scale=(2.7, 4.8),
               y=0.08, color=(0, 0, 0, 0.35), double_sided=True)
        self._flames = Entity(parent=self._entity, model=flames.mesh(),
                              double_sided=True, enabled=False)
        self.sync_model()

    def sync_model(self):
        if self._entity is None:
            return
        self._entity.position = (self.x, 0, self.z)
        self._entity.rotation_y = self.heading
        self._flames.enabled = self.nitro.active

    def destroy(self):
        if self._entity is not None:
            destroy(self._entity)
            self._entity = self._flames = None


def _approach(value, target, step):
    return max(target, value - step) if value > target else min(target, value + step)
