"""RaceManager: countdown, simulation order, laps, timing, positions, result."""
from .config import TOTAL_LAPS

COUNTDOWN = 3.0
MAX_STEP = 1 / 60


class RaceManager:
    def __init__(self, track, player, opponents, laps=TOTAL_LAPS):
        self.track, self.laps = track, laps
        self.player = player
        self.cars = [player, *opponents]
        for car in opponents:
            car.rivals = [c for c in self.cars if c is not car]
        self.start()

    def start(self):
        """Grid: opponents ahead, player at the back."""
        grid = [(-22, 4.0), (-6, -4.0), (-10, 4.0), (-16, -4.0)]
        for car, (distance, lateral) in zip(self.cars, grid):
            car.reset(distance, lateral)
        self.countdown = COUNTDOWN
        self.time = 0.0
        self.lap_times = []
        self._lap_started = 0.0

    @property
    def racing(self):
        return self.countdown <= 0

    @property
    def finished(self):
        return self.player.finish_time is not None

    def update(self, dt):
        while dt > 1e-9:
            step = min(dt, MAX_STEP)
            dt -= step
            self._step(step)
        for car in self.cars:
            car.sync_model()

    def _step(self, dt):
        if self.countdown > 0:
            self.countdown -= dt
            return
        self.time += dt
        for car in self.cars:
            car.update(dt)
        for i, car in enumerate(self.cars):
            for other in self.cars[i + 1:]:
                car.collide(other)
        for car in self.cars:
            if car.finish_time is None and car.distance >= self.laps * self.track.length:
                car.finish_time = self.time
        self._record_laps()

    def _record_laps(self):
        completed = min(self.laps, int(max(0.0, self.player.distance) // self.track.length))
        if completed > len(self.lap_times):
            self.lap_times.append(self.time - self._lap_started)
            self._lap_started = self.time

    # ---------- queries ----------
    def current_lap(self):
        return min(self.laps, int(max(0.0, self.player.distance) // self.track.length) + 1)

    @property
    def current_lap_time(self):
        return self.time - self._lap_started

    @property
    def best_lap(self):
        return min(self.lap_times, default=None)

    def standings(self):
        return sorted(self.cars, key=lambda c: (c.finish_time is None,
                                                c.finish_time or 0.0, -c.distance))

    def position(self, car=None):
        return self.standings().index(car or self.player) + 1

    @property
    def player_won(self):
        return self.finished and self.position() == 1
