"""PlayerCar: keyboard driven."""
from ursina import held_keys

from .car import Car, Controls


class PlayerCar(Car):
    def __init__(self, track, spec):
        super().__init__("You", track, spec["color"], spec["top"], spec["accel"],
                         spec["turn"], spec["grip"])

    def read_controls(self, dt):
        if self.finish_time is not None:
            return Controls(brake=True)
        shift = held_keys["shift"] or held_keys["left shift"] or held_keys["right shift"]
        return Controls(throttle=held_keys["w"] - held_keys["s"],
                        steer=held_keys["d"] - held_keys["a"],
                        brake=bool(held_keys["space"]),
                        nitro=bool(shift))
