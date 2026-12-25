"""AICar: follows the track, slows for corners, overtakes and uses nitro."""
import math

from .car import Car, Controls, angle_difference


class AICar(Car):
    CORNER_GRIP = 34.0  # lateral acceleration the driver is willing to take

    def __init__(self, name, track, paint, skill, lane):
        super().__init__(name, track, paint, 54 * skill + 3, 22 * skill + 2, 135, 8.0)
        self._skill, self._home_lane = skill, lane
        self._lane = lane
        self.rivals = []

    def reset(self, distance, lateral):
        super().reset(distance, lateral)
        self._lane = lateral
        self._stuck = self._reversing = 0.0

    def read_controls(self, dt):
        if self._reversing > 0:  # recover after getting wedged
            self._reversing -= dt
            return Controls(throttle=-1)
        here = self.distance
        blocked_speed = self._choose_lane(dt)
        look = 9 + abs(self._speed) * 0.3
        tx, tz = self.track.point_at(here + look, self._lane)
        error = angle_difference(math.degrees(math.atan2(tx - self.x, tz - self.z)), self.heading)
        target = min(self._safe_speed(here), blocked_speed)
        throttle = 1.0 if self._speed < target else 0.0
        brake = self._speed > target + 3
        straight = target >= self.top_speed and abs(error) < 6
        self._stuck = self._stuck + dt if abs(self._speed) < 2 else 0.0
        if self._stuck > 2.0:
            self._stuck, self._reversing = 0.0, 1.0
        return Controls(throttle, max(-1.0, min(1.0, error / 14)), brake,
                        straight and (self.nitro.active or self.nitro.fraction > 0.7))

    def _safe_speed(self, here):
        """Fastest speed from which every corner ahead can still be reached safely."""
        best = self.top_speed
        for ahead in range(0, 80, 8):
            bend = self.track.curvature(here + ahead)
            if bend > 1e-4:
                corner = math.sqrt(self.CORNER_GRIP * self._skill / bend)
                best = min(best, math.sqrt(corner * corner + 2 * 30 * ahead))
        return best

    def _choose_lane(self, dt):
        """Steer around slower cars; return a speed cap while still stuck behind one."""
        wanted, cap = self._home_lane, math.inf
        for rival in self.rivals:
            gap = rival.distance - self.distance
            gap = (gap + self.track.length / 2) % self.track.length - self.track.length / 2
            blocking = min(abs(rival.lateral - self.lateral),
                           abs(rival.lateral - self._home_lane)) < 3.5
            if 0 < gap < 6 and abs(rival.lateral - self.lateral) < 2.4:
                cap = min(cap, max(8.0, rival.speed + 3))
            if 0 < gap < 18 and blocking:  # pass on the side with more room
                wanted = rival.lateral + (-5.5 if rival.lateral > 0 else 5.5)
        self._lane += max(-10 * dt, min(10 * dt, wanted - self._lane))
        return cap
