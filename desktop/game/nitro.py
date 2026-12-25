"""NitroSystem: a rechargeable boost tank."""


class NitroSystem:
    CAPACITY = 100.0
    DRAIN = 34.0
    RECHARGE = 9.0
    RECHARGE_DELAY = 1.0
    MIN_TO_START = 10.0
    SPEED_BONUS = 1.32
    ACCEL_BONUS = 1.9

    def __init__(self):
        self.reset()

    def reset(self):
        self._amount = self.CAPACITY
        self._active = False
        self._cooldown = 0.0

    @property
    def fraction(self):
        return self._amount / self.CAPACITY

    @property
    def active(self):
        return self._active

    def update(self, dt, requested):
        can_run = self._amount > (0 if self._active else self.MIN_TO_START)
        self._active = requested and can_run
        if self._active:
            self._amount = max(0.0, self._amount - self.DRAIN * dt)
            self._cooldown = self.RECHARGE_DELAY
        elif self._cooldown > 0:
            self._cooldown -= dt
        else:
            self._amount = min(self.CAPACITY, self._amount + self.RECHARGE * dt)
